"""History for a PC that reports no CPU temperature (hub 1.194.3).

**The silent failure this file exists to catch is a machine page whose past hours stay empty
while its live cards look healthy.** `readings.temp` was NOT NULL and every metric rides the
same row, so a PC with no temperature sensor -- a VM, or a desktop whose sensor driver is
missing -- stored no CPU load, memory, disk or network history at all. Its cards moved while
somebody had the page open and the 1 h, 6 h and 24 h ranges came back empty, with every
response a 200. Asserted here:

- an existing hub's `temp` becomes nullable **in place** -- the same table b-tree, nothing
  copied -- keeping every row and id, and only once (1.194.3 copied the whole table before
  the web server started, and a hub with gigabytes of sensor blobs did not come back up);
- a table definition it does not recognise is left alone, without raising, so the hub starts;
- a sensorless report with a sensor block is stored with temp NULL and its metrics, and the
  history endpoint serves those metrics for the past hour;
- a report with neither a temperature nor a sensor block still writes nothing;
- starting on an existing hub creates no new index, because SQLite builds one by scanning the
  whole table -- tens of gigabytes of sensor blobs before the web server starts.

Imports app the way test_history_window.py does (env + cwd set before import).
"""
import os
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub"))

_TMPDIR = tempfile.mkdtemp(prefix="hub-sensorless-history-test-")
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


def s(name, value, stype, hardware_id, hardware="Device"):
    return {"name": name, "value": value, "type": stype,
            "hardware_id": hardware_id, "hardware": hardware}


# What a sensorless PC still reports: load and memory, no temperature sensor at all.
BLOCK = [
    s("CPU Total", 23.0, "Load", "/amdcpu/0", "Ryzen 5"),
    s("Memory", 47.0, "Load", "/ram", "Generic Memory"),
]


def _utc(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rows(machine):
    with app.get_db_conn() as conn:
        return conn.execute(
            "SELECT ts_epoch, temp, cpu_load_pct, memory_load_pct FROM readings "
            "WHERE machine = ? ORDER BY ts_epoch", (machine,)).fetchall()


def _wait_for_rows(machine, count, timeout=10):
    """db_writer flushes on its own thread; poll rather than sleep a guessed amount."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        rows = _rows(machine)
        if len(rows) >= count:
            return rows
        time.sleep(0.1)
    return _rows(machine)


def _temp_notnull(conn):
    return next(col["notnull"] for col in conn.execute("PRAGMA table_info(readings)")
                if col["name"] == "temp")


def test_existing_table_is_rebuilt():
    print("\n-- a hub created before 1.194.3 gets a nullable temp in place, every row kept --")
    old_path = os.path.join(_TMPDIR, "old_hub.db")
    conn = sqlite3.connect(old_path)
    conn.row_factory = sqlite3.Row
    # The schema as init_db built it before this release.
    conn.execute("""CREATE TABLE readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts_text TEXT NOT NULL,
        ts_epoch INTEGER NOT NULL, machine TEXT NOT NULL, temp REAL NOT NULL)""")
    conn.execute("CREATE UNIQUE INDEX idx_readings_unique ON readings(ts_epoch, machine, temp)")
    conn.execute("ALTER TABLE readings ADD COLUMN sensors_json TEXT")
    for column in app.READING_METRIC_COLUMNS:
        conn.execute(f"ALTER TABLE readings ADD COLUMN {column} REAL")
    for i in range(500):
        conn.execute("INSERT INTO readings(ts_text, ts_epoch, machine, temp, cpu_load_pct) "
                     "VALUES (?, ?, 'OLD-PC', 50.0, ?)", (f"t{i}", 1_700_000_000 + i, float(i % 100)))
    conn.execute("DELETE FROM readings WHERE id = 7")   # a gap a copy would be tempted to renumber
    conn.commit()
    rootpage = conn.execute(
        "SELECT rootpage FROM sqlite_master WHERE type = 'table' AND name = 'readings'").fetchone()[0]
    conn.close()

    # Through init_db itself, so the indexes around the change are covered too.
    # mock.patch.object rather than pytest's monkeypatch, as in test_sensorless_agents.py:
    # the house runner executes this file as a script, where there are no fixtures.
    with mock.patch.object(app, "DB_PATH", old_path):
        app.init_db()

    conn = sqlite3.connect(old_path)
    conn.row_factory = sqlite3.Row
    check("temp is no longer NOT NULL", _temp_notnull(conn) == 0)
    check("every row survived", conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0] == 499)
    check("ids were kept, gap included",
          conn.execute("SELECT id FROM readings WHERE id = 7").fetchone() is None
          and conn.execute("SELECT MAX(id) FROM readings").fetchone()[0] == 500)
    check("metric values were kept",
          conn.execute("SELECT cpu_load_pct FROM readings WHERE id = 42").fetchone()[0] == 41.0)
    indexes = {row["name"] for row in conn.execute("PRAGMA index_list(readings)")}
    check("the indexes the hub needs are there",
          {"idx_readings_ts_epoch", "idx_readings_machine_ts", "idx_readings_unique"} <= indexes)
    check("no index was built that the old table did not have, beyond the hub's own three",
          indexes - {"idx_readings_unique", "idx_readings_ts_epoch",
                     "idx_readings_machine_ts"} == set())
    check("the table was changed in place, not copied (same root page)",
          conn.execute("SELECT rootpage FROM sqlite_master WHERE type = 'table' "
                       "AND name = 'readings'").fetchone()[0] == rootpage)
    check("the database is sound after the schema edit",
          conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
    conn.execute("INSERT INTO readings(ts_text, ts_epoch, machine, temp) VALUES ('x', 1, 'VM', NULL)")
    check("a row with no temperature now fits", True)
    conn.row_factory = sqlite3.Row
    check("a second start changes nothing", app.make_readings_temp_nullable(conn) is False)
    conn.close()

    print("\n-- a table definition it does not recognise is left alone, and nothing raises --")
    odd_path = os.path.join(_TMPDIR, "odd_hub.db")
    conn = sqlite3.connect(odd_path)
    conn.row_factory = sqlite3.Row
    # NOT NULL written as a table constraint the pattern cannot see: a column-level
    # NOT NULL on `temp` that is not spelled "temp REAL NOT NULL".
    conn.execute("""CREATE TABLE readings (id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts_text TEXT NOT NULL, ts_epoch INTEGER NOT NULL, machine TEXT NOT NULL,
        temp DOUBLE NOT NULL)""")
    conn.commit()
    try:
        changed = app.make_readings_temp_nullable(conn)
        raised = False
    except Exception:
        changed, raised = None, True
    check("it does not raise", not raised)
    check("it reports no change", changed is False)
    check("temp is still NOT NULL there", _temp_notnull(conn) == 1)
    check("no transaction is left open", not conn.in_transaction)
    conn.close()

    with app.get_db_conn() as fresh:
        check("a new hub's table starts nullable", _temp_notnull(fresh) == 0)


def test_sensorless_report_keeps_history():
    print("\n-- a sensorless report with a sensor block is stored, temp empty --")
    machine = "NO-TEMP-PC"
    now = int(time.time())
    for offset in (3000, 1800, 600):
        app.save_and_emit_temp(machine, None, sensors=BLOCK, timestamp_epoch=now - offset)
    rows = _wait_for_rows(machine, 3)
    check("three readings were stored", len(rows) == 3)
    check("...with no temperature", all(r["temp"] is None for r in rows))
    check("...and their CPU load and memory",
          all(r["cpu_load_pct"] == 23.0 and r["memory_load_pct"] == 47.0 for r in rows))

    client = app.app.test_client()
    console_session.sign_in(client, "tester@example.com")
    resp = client.get(f"/api/machines/{machine}/history", query_string={
        "from": _utc(now - 3600), "to": _utc(now), "resolution": "raw", "limit": "all",
        "metrics": "temp,cpu_load,memory"})
    metrics = (resp.get_json() or {}).get("metrics") or {}
    check("history answers 200", resp.status_code == 200)
    check("the last hour has its CPU load", len(metrics.get("cpu_load") or []) == 3)
    check("...and its memory", len(metrics.get("memory") or []) == 3)
    check("...and no temperature line, not a flat 0", metrics.get("temp") == [])


def test_empty_report_writes_nothing():
    print("\n-- no temperature and no sensor block: nothing to keep --")
    machine = "BARE-PC"
    app.save_and_emit_temp(machine, None, sensors=None)
    app.save_and_emit_temp(machine, 44.0, sensors=None)   # a marker that the writer ran
    rows = _wait_for_rows(machine, 1)
    check("only the reading with a temperature was stored",
          len(rows) == 1 and rows[0]["temp"] == 44.0)


def test_start_builds_no_index_on_an_existing_hub():
    print("\n-- a hub that already has its indexes builds none at start --")
    with app.get_db_conn() as conn:
        before = {row["name"] for row in conn.execute("PRAGMA index_list(readings)")}
    app.init_db()
    with app.get_db_conn() as conn:
        after = {row["name"] for row in conn.execute("PRAGMA index_list(readings)")}
    check("the same indexes before and after a start", before == after)
    check("no partial index for temp-less rows (it would scan the whole table)",
          "idx_readings_unique_notemp" not in after)


def main():
    test_existing_table_is_rebuilt()
    test_sensorless_report_keeps_history()
    test_empty_report_writes_nothing()
    test_start_builds_no_index_on_an_existing_hub()
    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
