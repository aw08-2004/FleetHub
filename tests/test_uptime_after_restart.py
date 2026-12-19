"""A machine's uptime after a restart, as the rules engine and the hub's mirror see it (issue #237).

**The silent failure this file exists to catch is a restart the hub never notices.** The agent
sends its uptime once every ten minutes among reports every five seconds, and the hub mirrored
live status to SQLite at most once every 30 seconds per machine -- dropping whichever report
fell inside that window, uptime or not. So roughly five uptime reports in six never reached
machine_info.boot_epoch, the rules engine read that column first, and a "restart your PC" rule
told the person "up for 15.6 days" forty minutes after they had restarted, while the machine
page (which reads the in-memory uptime) showed the right number. Every piece looks healthy on
its own; only the two numbers side by side show it.

Imports app the way test_report_auth.py does (env + cwd set before import).
"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub"))

_TMPDIR = tempfile.mkdtemp(prefix="hub-uptime-restart-test-")
os.environ["HUB_LOG_DIR"] = os.path.join(_TMPDIR, "logs")
os.chdir(_TMPDIR)

import app  # noqa: E402

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [ok] {name}")
    else:
        FAIL += 1
        print(f"  [XX] {name}")


DAY = 86400


def row(machine):
    with app.get_db_conn() as conn:
        r = conn.execute("SELECT last_uptime_seconds, boot_epoch FROM machine_info "
                         "WHERE machine = ?", (machine,)).fetchone()
    return dict(r) if r else {}


def forget_live(machine):
    """What a hub restart does to the in-memory caches."""
    with app.latest_uptime_lock:
        app.latest_uptime.pop(machine, None)
        app.latest_boot_epoch.pop(machine, None)


def main():
    machine = "UPTIME-PC"

    print("\n-- the mirror keeps every uptime report --")
    # Before the restart: up 15.6 days.
    app.save_and_emit_temp(machine, 45.0, uptime_seconds=int(15.6 * DAY))
    before = row(machine)
    check("boot_epoch is stored from the first uptime report",
          abs(before["boot_epoch"] - (time.time() - 15.6 * DAY)) < 5)

    # A plain temperature report, a few seconds later, inside the 30s throttle window.
    app.save_and_emit_temp(machine, 46.0)
    # The PC restarted; its next uptime report lands inside the same window.
    app.save_and_emit_temp(machine, 40.0, uptime_seconds=38 * 60)
    after = row(machine)
    check("an uptime report inside the throttle window still moves boot_epoch",
          abs(after["boot_epoch"] - (time.time() - 38 * 60)) < 5)
    check("...and last_uptime_seconds", after["last_uptime_seconds"] == 38 * 60)

    # Reports without uptime must not blank what is known.
    app._last_live_status_persist.pop(machine, None)  # let the next plain report write
    app.save_and_emit_temp(machine, 41.0)
    plain = row(machine)
    check("a report with no uptime keeps last_uptime_seconds", plain["last_uptime_seconds"] == 38 * 60)
    check("a report with no uptime keeps boot_epoch", plain["boot_epoch"] == after["boot_epoch"])

    print("\n-- the rules engine reads the fresh boot time --")
    v = app.resolve_rule_vars(machine)
    check("sys.uptime_days reads the restart, not the boot before it",
          v["sys.uptime_days"].value < 0.1)

    # Even with a stale DB column, the in-memory boot time wins.
    stale = int(time.time() - 15.6 * DAY)
    with app.get_db_conn() as conn:
        conn.execute("UPDATE machine_info SET boot_epoch = ? WHERE machine = ?", (stale, machine))
    v = app.resolve_rule_vars(machine)
    check("a stale boot_epoch in the DB does not beat the live one",
          v["sys.uptime_days"].value < 0.1)

    # After a hub restart the DB is all there is, and it is still used.
    forget_live(machine)
    v = app.resolve_rule_vars(machine)
    check("with no live uptime the DB boot_epoch is the fallback",
          abs(v["sys.uptime_days"].value - 15.6) < 0.01)

    print("\n-- a backfilled report changes nothing live --")
    app.save_and_emit_temp(machine, 42.0, uptime_seconds=60)  # live again: up one minute
    old_ts = int(time.time()) - 600
    app.save_and_emit_temp(machine, 42.0, uptime_seconds=9 * DAY, timestamp_epoch=old_ts)
    check("a backfill's uptime does not reach the live boot time",
          app.get_latest_boot_epoch(machine) > time.time() - 120)

    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
