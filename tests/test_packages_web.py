"""HTTP-layer test for packages_web.py using a minimal Flask app + test client.
Avoids app.py's Google-OAuth boot requirement by wiring the blueprint directly,
exactly like test_fleet_web.py.

Unlike the other *_web modules, this one does NOT sign every operator in as a
break-glass superuser. Package deployment is the first feature whose whole point is
aiming code at a chosen set of machines, so "which machines may this operator deploy to"
is part of the endpoint contract, not an orthogonal concern covered elsewhere. The run
therefore switches between a superuser and a genuinely scoped operator.
"""
import functools
import io
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub"))
import fleet
import packages
import permissions
import settings
from packages_web import create_packages_blueprint
from permissions_web import create_access
from flask import Flask

PASS = 0
FAIL = 0

# Which operator the fake session gate reports. Mutable so a test can switch identity.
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


def main():
    global CURRENT_USER
    workdir = tempfile.mkdtemp(prefix="pkgweb-tests-")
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

        # A scoped operator: may deploy, but only to HOSPITAL-1.
        permissions.create_group(
            db_path, name="Hospital IT",
            capabilities=[permissions.VIEW, permissions.DEPLOY_PACKAGES],
            machines=["HOSPITAL-1"], members=["hospital@x.com"], actor="root@x.com")
        # An operator who can see the console but must not deploy at all.
        permissions.create_group(
            db_path, name="Viewers", capabilities=[permissions.VIEW],
            machines=["HOSPITAL-1", "HR-1"], members=["viewer@x.com"], actor="root@x.com")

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

        print("\n== Upload ==")
        payload = b"MZ pretend installer"
        r = c.post("/api/packages/upload",
                   data={"file": (io.BytesIO(payload), "seven-zip.msi")},
                   content_type="multipart/form-data")
        check("upload 201", r.status_code == 201)
        body = r.get_json()
        import hashlib
        sha = hashlib.sha256(payload).hexdigest()
        check("the hub returns the hash it computed", body["sha256"] == sha)
        check("upload reports the size", body["file_size"] == len(payload))
        check("upload keeps the base filename", body["file_name"] == "seven-zip.msi")
        check("the blob is on disk",
              os.path.exists(packages.blob_path(packages.blob_root(log_dir), sha)))
        check("uploading is audited",
              any(r_["action"] == "upload_package_file" for r_ in _audit(db_path)))
        # Uploading stores bytes and nothing else. That inertness is what lets this one
        # endpoint accept multipart (which a cross-site HTML form CAN produce) without
        # handing a CSRF a way to run anything -- see the module docstring.
        check("uploading creates no package", packages.list_packages(db_path) == [])
        r = c.post("/api/packages/upload", data={}, content_type="multipart/form-data")
        check("upload with no file 400", r.status_code == 400)

        print("\n== Package CRUD ==")
        r = c.post("/api/packages", json={
            "name": "7-Zip", "version": "24.09",
            "source": {"kind": "upload", "sha256": sha, "file_name": "seven-zip.msi",
                       "file_size": len(payload)},
            "install_command": "msiexec.exe",
            "install_args": '/i "{file}" /qn /norestart',
            "detection": {"kind": "file_exists", "path": "C:\\Program Files\\7-Zip\\7z.exe"},
        })
        check("create 201", r.status_code == 201)
        pkg = r.get_json()
        check("the created package comes back whole",
              pkg["name"] == "7-Zip" and pkg["source"]["sha256"] == sha)
        package_id = pkg["id"]

        r = c.post("/api/packages", json={"name": "Broken", "source": {"kind": "upload",
                   "sha256": sha}, "install_command": "setup.exe", "install_args": "/S"})
        check("a package that never references {file} is refused with 400",
              r.status_code == 400 and "{file}" in r.get_json()["error"])

        r = c.get("/api/packages")
        listing = r.get_json()
        check("list 200", r.status_code == 200)
        check("the list carries one package", len(listing["packages"]) == 1)
        # The form renders from these, so drift between server and JS is impossible.
        check("the list is self-describing about detection kinds",
              [k["name"] for k in listing["detection_kinds"]]
              == list(packages.DETECTION_KINDS))
        check("the list carries the upload limit", listing["max_upload_mb"] == 512)
        check("the list carries retry defaults",
              listing["defaults"]["max_attempts"] == 3)

        # The form renders the step palette from these, exactly like the detection kinds.
        check("the list is self-describing about step kinds",
              [k["name"] for k in listing["step_kinds"]] == list(packages.STEP_KINDS))
        check("every step kind arrives with text to show",
              all(k["label"] and k["description"] for k in listing["step_kinds"]))

        r = c.put(f"/api/packages/{package_id}", json={"version": "25.00"})
        check("update 200", r.status_code == 200 and r.get_json()["version"] == "25.00")

        check("unknown package 404", c.get("/api/packages/nope").status_code == 404)
        check("updating an unknown package 404",
              c.put("/api/packages/nope", json={"version": "1"}).status_code == 404)

        print("\n== CSRF: a form post cannot define a package ==")
        # get_json(silent=True) yields None for a form body, so `source` is missing and
        # the request dies in validation. This is what stops a cross-site form POST from
        # defining a package on a signed-in operator's behalf.
        r = c.post("/api/packages", data={"name": "Evil", "install_command": "{file}"})
        check("form-encoded package create rejected", r.status_code == 400)
        check("form-encoded create wrote nothing",
              len(packages.list_packages(db_path)) == 1)

        print("\n== Multi-step packages ==")
        r = c.post("/api/packages", json={
            "name": "Dock drivers",
            "sources": [{"name": "pack", "kind": "url",
                         "ref": "https://downloads.example.com/dock.zip"}],
            "steps": [{"kind": "extract", "archive": "{pack}", "save_as": "unpacked"},
                      {"kind": "pnputil", "path": "{unpacked}"}],
            "detection": {"kind": "none"},
        })
        check("a step-based package is created", r.status_code == 201)
        step_pkg = r.get_json()
        check("the steps come back in order",
              [s["kind"] for s in step_pkg["steps"]] == ["extract", "pnputil"])
        check("the payload keeps its slot name", step_pkg["sources"][0]["name"] == "pack")

        r = c.post("/api/packages", json={
            "name": "Broken steps",
            "sources": [{"name": "pack", "kind": "url", "ref": "https://x/a.zip"}],
            "steps": [{"kind": "pnputil", "path": "{nowhere}"}],
        })
        check("a step naming an unknown variable is a 400 that says which one",
              r.status_code == 400 and "nowhere" in r.get_json()["error"])
        r = c.post("/api/packages", json={
            "name": "Bad kind",
            "sources": [{"name": "pack", "kind": "url", "ref": "https://x/a.zip"}],
            "steps": [{"kind": "reboot", "path": "{pack}"}],
        })
        check("an unknown step kind is refused", r.status_code == 400)
        check("neither refused package was written",
              len(packages.list_packages(db_path)) == 2)

        print("\n== Deployments: scope enforcement ==")
        r = c.post("/api/deployments", json={"package_id": package_id,
                                             "machines": ["HOSPITAL-1", "HR-1"]})
        check("a superuser may deploy fleet-wide", r.status_code == 201)
        deployment_id = r.get_json()["id"]
        check("the deployment reports both targets",
              r.get_json()["target_total"] == 2)

        CURRENT_USER = "hospital@x.com"
        r = c.post("/api/deployments", json={"package_id": package_id,
                                             "machines": ["HOSPITAL-1"]})
        check("a scoped operator may deploy inside their scope", r.status_code == 201)
        scoped_deployment = r.get_json()["id"]

        # All-or-nothing: quietly installing on nine of the ten machines you asked for
        # is worse than refusing the request.
        before = len(packages.list_deployments(db_path))
        r = c.post("/api/deployments", json={"package_id": package_id,
                                             "machines": ["HOSPITAL-1", "HR-1"]})
        check("a partly out-of-scope deployment is refused entirely",
              r.status_code == 403)
        check("the refusal names the machine the operator cannot reach",
              "HR-1" in r.get_json()["error"])
        check("nothing was created by the refused request",
              len(packages.list_deployments(db_path)) == before)

        r = c.post("/api/deployments", json={"package_id": package_id, "machines": []})
        check("a deployment with no machines is a 400, not a 403", r.status_code == 400)

        # Reads are scoped too: a fleet-wide deploy must not leak hostnames the operator
        # is not allowed to see.
        r = c.get(f"/api/deployments/{deployment_id}")
        machines = [t["machine"] for t in r.get_json()["targets"]]
        check("a scoped operator sees only their own targets in a fleet-wide deploy",
              machines == ["HOSPITAL-1"])
        check("the untouched total still reflects reality",
              r.get_json()["target_total"] == 2)
        r = c.get("/api/deployments?machine=HR-1")
        check("filtering by an out-of-scope machine is refused", r.status_code == 403)

        CURRENT_USER = "viewer@x.com"
        r = c.get("/api/packages")
        check("view alone does not grant access to packages", r.status_code == 403)
        r = c.post("/api/deployments", json={"package_id": package_id,
                                             "machines": ["HOSPITAL-1"]})
        check("view alone cannot deploy even inside scope", r.status_code == 403)
        r = c.post("/api/packages/upload",
                   data={"file": (io.BytesIO(b"x"), "x.msi")},
                   content_type="multipart/form-data")
        check("view alone cannot upload a payload", r.status_code == 403)

        print("\n== Cancel & retry ==")
        CURRENT_USER = "root@x.com"
        r = c.post(f"/api/deployments/{scoped_deployment}/cancel")
        check("cancel 200", r.status_code == 200)
        check("the cancelled deployment reports its status",
              r.get_json()["status"] == packages.DEPLOY_CANCELLED)
        check("cancelling an unknown deployment 404",
              c.post("/api/deployments/nope/cancel").status_code == 404)
        r = c.post(f"/api/deployments/{scoped_deployment}/retry")
        check("retry 200 and reports what it requeued",
              r.status_code == 200 and r.get_json()["requeued"] == 1)

        print("\n== Agent payload download ==")
        agent_id, token = fleet.enroll_agent(db_path, "HOSPITAL-1", "s", "s")
        auth = {"Authorization": f"Bearer {agent_id}:{token}"}

        r = c.get(f"/api/agent/packages/{sha}")
        check("download without agent auth 401", r.status_code == 401)
        r = c.get(f"/api/agent/packages/{sha}", headers=auth)
        check("an enrolled agent gets the payload", r.status_code == 200)
        check("the bytes served are the bytes uploaded", r.data == payload)

        # The blob store must not be a general read primitive that happens to sit behind
        # agent auth: a hash no package references is simply not there.
        orphan = "b" * 64
        os.makedirs(os.path.dirname(
            packages.blob_path(packages.blob_root(log_dir), orphan)), exist_ok=True)
        with open(packages.blob_path(packages.blob_root(log_dir), orphan), "wb") as fh:
            fh.write(b"not a package")
        r = c.get(f"/api/agent/packages/{orphan}", headers=auth)
        check("a blob no package references is a 404 even when it exists on disk",
              r.status_code == 404)
        r = c.get("/api/agent/packages/not-a-hash", headers=auth)
        check("a malformed digest is a 404, not a 500", r.status_code == 404)
        r = c.get(f"/api/agent/packages/{sha}",
                  headers={"Authorization": "Bearer bogus:token"})
        check("a bad agent token 401", r.status_code == 401)

        # A row that survives its file (a half-restored backup) is a hub-side problem;
        # saying 410 rather than 404 is what tells the operator where to look.
        os.remove(packages.blob_path(packages.blob_root(log_dir), sha))
        r = c.get(f"/api/agent/packages/{sha}", headers=auth)
        check("a missing payload file reports 410, not 404", r.status_code == 410)

        _deploy_settings(c, db_path)
        _page_has_the_settings_tab()
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


def _audit(db_path):
    with fleet.get_conn(db_path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM audit_log ORDER BY id")]


_HUB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub")


def _setting_field(body, key):
    for field in body["section"]["fields"]:
        if field["key"] == key:
            return field
    return None


def _deploy_settings(c, db_path):
    """The Packages page's Settings tab: the deploy.* settings, edited by `deploy_packages`.

    **The silent failure: a deploy.* setting with no editor anywhere.** settings.js leaves
    the `deploy` section off the Settings page because it is edited on its own page, and
    until hub 1.194.0 the Packages page had none -- so the 512 MB upload cap could only be
    raised by POSTing to /api/settings by hand. The endpoint is also a write path into
    `settings`, so the other half is the allow-list: deploy_packages must not reach
    hub.auto_update or a retention window through it, and a viewer must not reach it at all.
    """
    global CURRENT_USER
    print("\n== Reading ==")
    CURRENT_USER = "hospital@x.com"
    r = c.get("/api/packages/settings")
    check("a scoped deploy_packages holder can read the deploy settings", r.status_code == 200)
    body = r.get_json()
    check("the section is the deploy section", body["section"]["name"] == "deploy")
    check("every deploy.* registry key is served, and nothing else",
          sorted(f["key"] for f in body["section"]["fields"])
          == sorted(settings.DEPLOY_SETTING_KEYS))
    check("the allow-list is non-empty and all deploy.*",
          settings.DEPLOY_SETTING_KEYS
          and all(k.startswith("deploy.") for k in settings.DEPLOY_SETTING_KEYS))
    cap = _setting_field(body, "deploy.max_upload_mb")
    check("the upload cap arrives with its label, bounds and default",
          cap and cap["label"] == "Largest package file" and cap["min"] == 1
          and cap["max"] == 4096 and cap["default"] == 512 and cap["value"] == 512)

    print("\n== Writing ==")
    r = c.put("/api/packages/settings", json={"updates": {"deploy.max_upload_mb": 4096}})
    check("the cap can be raised to its maximum", r.status_code == 200)
    check("the response carries the new value",
          _setting_field(r.get_json(), "deploy.max_upload_mb")["value"] == 4096)
    check("the hub reads the new cap",
          settings.get_int(db_path, "deploy.max_upload_mb") == 4096)
    check("the listing the upload form reads agrees",
          c.get("/api/packages").get_json()["max_upload_mb"] == 4096)
    rows = [a for a in _audit(db_path) if a["action"] == "deploy_settings_update"]
    check("the change is audited, with who and from/to",
          len(rows) == 1 and rows[0]["actor"] == "hospital@x.com"
          and rows[0]["target"] == "deploy.max_upload_mb"
          and '"from": 512' in rows[0]["detail_json"] and '"to": 4096' in rows[0]["detail_json"])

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
    field = _setting_field(r.get_json(), "deploy.max_upload_mb")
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


def _page_has_the_settings_tab():
    """Read as text, like test_settings.py's panel checks: there is no DOM here."""
    print("\n== The tab ==")
    with open(os.path.join(_HUB, "templates", "packages.html"), encoding="utf-8") as handle:
        markup = handle.read()
    with open(os.path.join(_HUB, "static", "js", "packages.js"), encoding="utf-8") as handle:
        script = handle.read()
    check("packages.html has the Settings tab button",
          'id="tab-btn-deploy-settings"' in markup)
    check("packages.html has the Settings panel", 'id="deploy-settings-pane"' in markup)
    check("packages.js loads the panel when it is shown",
          "deploySettingsPane.addEventListener('tab:shown'" in script)
    check("packages.js reads the settings endpoint", "'/api/packages/settings'" in script)


if __name__ == "__main__":
    sys.exit(main())
