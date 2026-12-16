"""The Packages page's Settings tab: the deploy.* settings, edited by `deploy_packages`.

**The silent failure this file exists to catch: a deploy.* setting with no editor anywhere.**
settings.js leaves the `deploy` section off the Settings page because "it is edited on its own
page", and until hub 1.194.0 the Packages page had no editor -- so the 512 MB upload cap an
operator hit first could only be raised by POSTing to /api/settings by hand. Nothing failed;
the knob was simply unreachable. These checks pin both halves: the endpoint that reads and
writes every deploy.* key, and the tab on packages.html that renders them.

The endpoint is also a write path into `settings`, so the other half of this file is the
allow-list: a `deploy_packages` holder must not be able to reach hub.auto_update or a
retention window through it, and a viewer must not reach it at all.

Wired like test_packages_web.py: a bare Flask app with the blueprint, no OAuth boot.
"""
import functools
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.join(os.path.dirname(HERE), "hub")
sys.path.insert(0, HUB)
import fleet
import packages
import permissions
import settings
from packages_web import create_packages_blueprint
from permissions_web import create_access
from flask import Flask

PASS = 0
FAIL = 0

CURRENT_USER = "root@x.com"


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [ok] {name}")
    else:
        FAIL += 1
        print(f"  [XX] {name}")


def fake_login_required(view):
    @functools.wraps(view)
    def wrapped(*a, **k):
        return view(*a, **k)
    return wrapped


def _audit(db_path):
    with fleet.get_conn(db_path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM audit_log ORDER BY id")]


def _field(body, key):
    for field in body["section"]["fields"]:
        if field["key"] == key:
            return field
    return None


def test_api(db_path, log_dir):
    global CURRENT_USER
    permissions.create_group(
        db_path, name="Deployers", capabilities=[permissions.VIEW, permissions.DEPLOY_PACKAGES],
        machines=["PC-1"], members=["deployer@x.com"], actor="root@x.com")
    permissions.create_group(
        db_path, name="Viewers", capabilities=[permissions.VIEW],
        machines=["PC-1"], members=["viewer@x.com"], actor="root@x.com")

    app = Flask(__name__)
    app.secret_key = "test"
    app.register_blueprint(create_packages_blueprint(
        db_path, log_dir, fake_login_required,
        create_access(db_path, {"root@x.com"}), hub_url="https://hub.example.com"))

    @app.before_request
    def _seed_session():
        from flask import session
        session["user"] = {"email": CURRENT_USER}

    c = app.test_client()

    print("\n== Reading ==")
    CURRENT_USER = "deployer@x.com"
    r = c.get("/api/packages/settings")
    check("a deploy_packages holder can read the deploy settings", r.status_code == 200)
    body = r.get_json()
    check("the section is the deploy section", body["section"]["name"] == "deploy")
    check("every deploy.* registry key is served, and nothing else",
          sorted(f["key"] for f in body["section"]["fields"])
          == sorted(settings.DEPLOY_SETTING_KEYS))
    check("the allow-list is non-empty and all deploy.*",
          settings.DEPLOY_SETTING_KEYS
          and all(k.startswith("deploy.") for k in settings.DEPLOY_SETTING_KEYS))
    cap = _field(body, "deploy.max_upload_mb")
    check("the upload cap arrives with its label, bounds and default",
          cap and cap["label"] == "Largest package file" and cap["min"] == 1
          and cap["max"] == 4096 and cap["default"] == 512 and cap["value"] == 512)

    print("\n== Writing ==")
    r = c.put("/api/packages/settings", json={"updates": {"deploy.max_upload_mb": 4096}})
    check("the cap can be raised to its maximum", r.status_code == 200)
    check("the response carries the new value",
          _field(r.get_json(), "deploy.max_upload_mb")["value"] == 4096)
    check("the hub reads the new cap",
          settings.get_int(db_path, "deploy.max_upload_mb") == 4096)
    check("the listing the upload form reads agrees",
          c.get("/api/packages").get_json()["max_upload_mb"] == 4096)
    rows = [a for a in _audit(db_path) if a["action"] == "deploy_settings_update"]
    check("the change is audited, with who and from/to",
          len(rows) == 1 and rows[0]["actor"] == "deployer@x.com"
          and rows[0]["target"] == "deploy.max_upload_mb"
          and '"from": 512' in rows[0]["detail"] and '"to": 4096' in rows[0]["detail"])

    r = c.put("/api/packages/settings", json={"updates": {"deploy.max_upload_mb": 4097}})
    check("a value over the registry maximum is refused", r.status_code == 400)
    check("a refused value writes nothing",
          settings.get_int(db_path, "deploy.max_upload_mb") == 4096)

    r = c.put("/api/packages/settings", json={"updates": {
        "deploy.default_max_attempts": 5, "deploy.max_upload_mb": 0}})
    check("one bad field rejects the whole batch", r.status_code == 400)
    check("including the good field beside it",
          settings.get_int(db_path, "deploy.default_max_attempts") == 3)

    print("\n== The allow-list ==")
    # The reason this endpoint is not a general settings-write path: deploy_packages must
    # not become a way to turn on hub.auto_update or shorten a retention window.
    for key, value in (("hub.auto_update", True), ("data.retention_days", 1),
                       ("backup.hub_enabled", True)):
        before = settings.get(db_path, key)
        r = c.put("/api/packages/settings", json={"updates": {key: value}})
        check(f"{key} is refused through the Packages page", r.status_code == 400)
        check(f"{key} is unchanged", settings.get(db_path, key) == before)
    r = c.put("/api/packages/settings", json={
        "updates": {"deploy.default_max_attempts": 4, "hub.auto_update": True}})
    check("one foreign key in a batch refuses the deploy key beside it too",
          r.status_code == 400
          and settings.get_int(db_path, "deploy.default_max_attempts") == 3)
    r = c.post("/api/packages/settings/reset", json={"keys": ["hub.auto_update"]})
    check("reset refuses a foreign key", r.status_code == 400)

    print("\n== Shape and CSRF ==")
    r = c.put("/api/packages/settings", json={"deploy.max_upload_mb": 100})
    check("a flat body (no `updates`) is a 400, as on /api/settings", r.status_code == 400)
    r = c.put("/api/packages/settings", data={"updates": "x"})
    check("a form-encoded body is refused", r.status_code == 400)
    check("and wrote nothing", settings.get_int(db_path, "deploy.max_upload_mb") == 4096)
    r = c.put("/api/packages/settings", json={"updates": {}})
    check("an empty update is a 400", r.status_code == 400)

    print("\n== Reset ==")
    r = c.post("/api/packages/settings/reset", json={"keys": ["deploy.max_upload_mb"]})
    check("reset 200", r.status_code == 200)
    field = _field(r.get_json(), "deploy.max_upload_mb")
    check("reset returns the shipped default, marked as default",
          field["value"] == 512 and field["is_default"])
    with settings.get_conn(db_path) as conn:
        row = conn.execute("SELECT 1 FROM settings WHERE key='deploy.max_upload_mb'").fetchone()
    check("reset deletes the override row rather than storing the default", row is None)
    check("the reset is audited",
          any(a["action"] == "deploy_settings_reset" for a in _audit(db_path)))

    print("\n== Who may ==")
    CURRENT_USER = "viewer@x.com"
    check("a viewer cannot read the deploy settings",
          c.get("/api/packages/settings").status_code == 403)
    r = c.put("/api/packages/settings", json={"updates": {"deploy.max_upload_mb": 4096}})
    check("a viewer cannot write them", r.status_code == 403)
    check("and nothing changed", settings.get_int(db_path, "deploy.max_upload_mb") == 512)
    r = c.post("/api/packages/settings/reset", json={"keys": ["deploy.max_upload_mb"]})
    check("a viewer cannot reset them", r.status_code == 403)

    print("\n== Audit levels ==")
    check("deploy setting changes have a level in ACTION_LEVELS",
          fleet.ACTION_LEVELS.get("deploy_settings_update") == fleet.LEVEL_NOTICE
          and fleet.ACTION_LEVELS.get("deploy_settings_reset") == fleet.LEVEL_NOTICE)


def test_page_has_the_tab():
    """Read as text, like test_settings.py's panel checks: there is no DOM here."""
    print("\n== The tab ==")
    with open(os.path.join(HUB, "templates", "packages.html"), encoding="utf-8") as handle:
        markup = handle.read()
    with open(os.path.join(HUB, "static", "js", "packages.js"), encoding="utf-8") as handle:
        script = handle.read()
    check("packages.html has the Settings tab button",
          'id="tab-btn-deploy-settings"' in markup)
    check("packages.html has the Settings panel", 'id="deploy-settings-pane"' in markup)
    check("packages.js loads the panel when it is shown",
          "deploySettingsPane.addEventListener('tab:shown'" in script)
    check("packages.js reads the settings endpoint", "'/api/packages/settings'" in script)


def main():
    workdir = tempfile.mkdtemp(prefix="pkgsettings-tests-")
    log_dir = os.path.join(workdir, "logs")
    os.makedirs(log_dir)
    db_path = os.path.join(log_dir, "hub.db")
    try:
        fleet.init_fleet_db(db_path)
        settings.init_settings_db(db_path)
        settings.invalidate()
        packages.init_packages_db(db_path)
        permissions.init_permissions_db(db_path)
        permissions.invalidate()
        test_api(db_path, log_dir)
        test_page_has_the_tab()
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
