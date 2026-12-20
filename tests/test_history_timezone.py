"""The machine page's History cards when the hub and the browser keep different clocks.

**The silent failure this file exists to catch is a chart that asks for the wrong hours and
draws them as the right ones.** The Docker image runs in UTC; an operator in Paraguay is three
hours behind it. The page used to send its window as bare local wall-clock text ("the last
hour" = "19:44 to 20:44"), the hub read that text as ITS local time, and so:

  - the 1 h, 6 h and 24 h pills fetched a window from three hours earlier, and the browser
    drew those old points where the last hour should be, beside live points at the real time;
  - after 9 PM in Paraguay, the `date` the page also sent was already yesterday on the hub,
    and the day clamp cut the window to nothing -- the cards filled only from the live feed.

Nothing errored and every response was a 200. So this runs the hub in UTC and asks for the
last hour the way the page does now -- UTC with a zone -- and asserts it gets exactly the last
hour, by epoch, on every point. The static checks pin the page to that request shape.

Imports app the way test_history_window.py does (env + cwd set before import).
"""
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

# The hub's clock, set before app is imported so every datetime.now() and fromtimestamp()
# in it runs on UTC -- what a hub in the published Docker image keeps.
os.environ["TZ"] = "UTC"
if hasattr(time, "tzset"):
    time.tzset()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))

_TMPDIR = tempfile.mkdtemp(prefix="hub-histtz-test-")
os.environ["HUB_LOG_DIR"] = os.path.join(_TMPDIR, "logs")
os.chdir(_TMPDIR)
os.environ["ALLOWED_EMAILS"] = "tester@example.com"

import app  # noqa: E402
import console_session  # noqa: E402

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


MACHINE = "TZ-PC"
NOW = int(time.time())
STEP = 60


def _utc(epoch):
    """A moment as the page sends it since hub 1.194.2: UTC, with its Z."""
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _paraguay_wall_clock(epoch):
    """A moment as the page USED to send it from Paraguay: bare local text, UTC-3."""
    return datetime.fromtimestamp(epoch - 3 * 3600, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _seed():
    """One reading a minute for the last eight hours, straight into the table on this
    thread (test_dedup.py says why the writer thread is avoided)."""
    rows = []
    for epoch in range(NOW - 8 * 3600, NOW + 1, STEP):
        ts = datetime.fromtimestamp(epoch)
        rows.append((app.to_timestamp_str(ts), epoch, MACHINE, 50.0, None)
                    + app._metric_values_tuple({"cpu_load_pct": 10.0}))
    app.write_readings_batch(rows)


def _client():
    client = app.app.test_client()
    console_session.sign_in(client, "tester@example.com")
    return client


def _history(client, frm, to, resolution):
    resp = client.get(f"/api/machines/{MACHINE}/history", query_string={
        "from": frm, "to": to, "resolution": resolution, "limit": "all",
        "metrics": "temp,cpu_load",
    })
    return resp.status_code, (resp.get_json() or {}).get("metrics") or {}


def test_last_hour_is_the_last_hour():
    print("\n-- a UTC hub answers a zoned 'last hour' with the last hour --")
    client = _client()
    status, metrics = _history(client, _utc(NOW - 3600), _utc(NOW), "raw")
    temps = metrics.get("temp") or []
    check("history answers 200", status == 200)
    check("every point carries an epoch `ts`", temps and all(isinstance(p.get("ts"), int) for p in temps))
    check("all sixty-one minutes came back", len(temps) == 61)
    check("no point is older than an hour",
          temps and min(p["ts"] for p in temps) >= NOW - 3600)
    check("the newest point is now", temps and max(p["ts"] for p in temps) == NOW)
    check("cpu_load came back for the same hour", len(metrics.get("cpu_load") or []) == 61)


def test_offset_and_z_mean_the_same_instant():
    print("\n-- '-03:00' and 'Z' name one instant, whatever the hub's clock --")
    client = _client()
    offset = lambda e: datetime.fromtimestamp(e, tz=timezone.utc).astimezone(  # noqa: E731
        timezone(timedelta(hours=-3))).isoformat()
    _, by_z = _history(client, _utc(NOW - 3600), _utc(NOW), "raw")
    _, by_offset = _history(client, offset(NOW - 3600), offset(NOW), "raw")
    check("same points either way",
          [p["ts"] for p in by_z.get("temp") or []] == [p["ts"] for p in by_offset.get("temp") or []])


def test_bucketed_points_carry_epochs():
    print("\n-- the 6 h pill's buckets are placed by epoch too --")
    client = _client()
    status, metrics = _history(client, _utc(NOW - 6 * 3600), _utc(NOW), "10s")
    temps = metrics.get("temp") or []
    check("history answers 200", status == 200)
    check("every bucket carries an epoch `ts`", temps and all(isinstance(p.get("ts"), int) for p in temps))
    check("the buckets cover the six hours, not three hours earlier",
          temps and min(p["ts"] for p in temps) >= NOW - 6 * 3600 - 10
          and max(p["ts"] for p in temps) >= NOW - 10)


def test_the_old_request_shape_was_wrong():
    print("\n-- the control: bare Paraguay wall-clock text fetched three hours earlier --")
    client = _client()
    _, metrics = _history(client, _paraguay_wall_clock(NOW - 3600), _paraguay_wall_clock(NOW), "raw")
    temps = metrics.get("temp") or []
    check("the old shape's newest point is about three hours old",
          temps and max(p["ts"] for p in temps) <= NOW - 3 * 3600 + 1)


def test_page_sends_zoned_undated_windows():
    print("\n-- machine.js asks in UTC, never with `date`, and charts by `ts` --")
    with open(os.path.join(ROOT, "hub", "static", "js", "machine.js"), encoding="utf-8") as f:
        js = f.read()
    check("no request sets `date`", not re.search(r"params\.set\(\s*['\"]date['\"]", js))
    check("from/to are formatted with toISOString", "toISOString()" in js
          and "params.set('from', formatDateForApi(" in js)
    check("points are placed by `ts` first", "toChartTimestamp(point.ts ??" in js)


def main():
    _seed()
    test_last_hour_is_the_last_hour()
    test_offset_and_z_mean_the_same_instant()
    test_bucketed_points_carry_epochs()
    test_the_old_request_shape_was_wrong()
    test_page_sends_zoned_undated_windows()
    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
