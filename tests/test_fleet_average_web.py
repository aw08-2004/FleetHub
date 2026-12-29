"""GET /api/fleet/history-average, the route behind the machine page's "vs fleet avg" badges
(hub 1.195.0).

Wires the blueprint onto a minimal Flask app, the test_posture_web approach.

**The silent failure this file exists to catch is a fleet average taken over machines the
caller cannot see.** A scoped operator's badges must compare against their own PCs; an
average that quietly took in the rest would describe machines they are not allowed to look
at, and nothing on the page would show it. The cache makes it worse: a key without the
machine list would hand one operator another's average for the same window. Both are
pinned below, as is the refusal of a bad window and the `view` gate itself.
"""
import functools
import os
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub"))
import fleet
import permissions
import settings
from flask import Flask, session as flask_session
from fleet_average_web import create_fleet_average_blueprint
from permissions_web import create_access

PASS = 0
FAIL = 0
CURRENT_USER = "super@x.com"
T0 = 1_766_000_000
COLUMNS = {"temp": "temp", "cpu_load": "cpu_load_pct"}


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


def epoch_window(args):
    """A stand-in for app.py's parser: plain epochs, ValueError on anything else."""
    try:
        return int(args.get("from")), int(args.get("to"))
    except (TypeError, ValueError):
        raise ValueError("Invalid window.")


def main():
    global CURRENT_USER
    tmp = tempfile.mkdtemp()
    db_path = os.path.join(tmp, "fleet.db")
    try:
        fleet.init_fleet_db(db_path)
        permissions.init_permissions_db(db_path)
        settings.init_settings_db(db_path)
        settings.invalidate()
        conn = sqlite3.connect(db_path)
        conn.execute("""CREATE TABLE readings (id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts_text TEXT NOT NULL, ts_epoch INTEGER NOT NULL, machine TEXT NOT NULL,
            temp REAL, cpu_load_pct REAL)""")
        conn.execute("CREATE INDEX idx_readings_machine_ts ON readings(machine, ts_epoch)")
        for machine, temp in (("PC-01", 40.0), ("PC-02", 60.0), ("PC-03", 80.0)):
            conn.executemany(
                "INSERT INTO readings(ts_text, ts_epoch, machine, temp, cpu_load_pct) "
                "VALUES ('', ?, ?, ?, 20.0)",
                [(ts, machine, temp) for ts in range(T0, T0 + 601, 5)])
        conn.commit()
        conn.close()

        def get_conn():
            c = sqlite3.connect(db_path)
            c.row_factory = sqlite3.Row
            return c

        app = Flask(__name__)
        app.secret_key = "test"
        access = create_access(db_path, {"super@x.com"})
        permissions.create_group(db_path, "Techs", capabilities=[permissions.VIEW],
                                 machines=["PC-01", "PC-02"], members=["tech@x.com"])
        app.register_blueprint(create_fleet_average_blueprint(
            get_conn, fake_login_required, access, COLUMNS, epoch_window))

        @app.before_request
        def _seed_session():
            flask_session["user"] = {"email": CURRENT_USER}

        c = app.test_client()
        url = f"/api/fleet/history-average?from={T0}&to={T0 + 600}"

        print("== Unrestricted ==")
        r = c.get(url)
        body = r.get_json()
        check("200", r.status_code == 200)
        check("every history metric is answered", set(body["metrics"]) == set(COLUMNS))
        check("temp averages all three PCs (60) over three",
              body["metrics"]["temp"] == {"avg": 60.0, "machines": 3})
        check("the window comes back as asked", body["from"] == T0 and body["to"] == T0 + 600)

        print("\n== Scope, straight after the same window was cached ==")
        CURRENT_USER = "tech@x.com"
        body = c.get(url).get_json()
        check("a scoped operator's average is over their two PCs (50), not the cached 60",
              body["metrics"]["temp"] == {"avg": 50.0, "machines": 2})
        CURRENT_USER = "super@x.com"
        body = c.get(url).get_json()
        check("...and the unrestricted answer is still the whole fleet's",
              body["metrics"]["temp"] == {"avg": 60.0, "machines": 3})

        print("\n== Refusals ==")
        r = c.get("/api/fleet/history-average?from=yesterday&to=now")
        check("a bad window is refused with 400", r.status_code == 400)
        CURRENT_USER = "nobody@x.com"
        check("an identity with no group gets nothing",
              c.get(url).status_code in (401, 403))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
