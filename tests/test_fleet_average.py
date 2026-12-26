"""Tests fleet_average.py, the fleet averages behind the machine page's "vs fleet avg"
badges (hub 1.195.0).

The silent failures this file exists to catch:
  - the fleet average turning into a per-READING average, so the one PC somebody has open
    (reporting every second while the rest report every 5 s) drags "the fleet" towards
    itself. test_every_pc_counts_once.
  - a PC with no value for a metric (no battery, no GPU) counted as 0, which pulls the
    fleet down and badges every laptop's battery "above average". test_missing_metric_left_out.
  - the work growing with the size of `readings` -- a full scan behind a badge on a
    tens-of-GB table. test_cost_is_bounded_by_samples and test_slot_query_uses_machine_index.

Flask-free like the module it tests: run from the repo root, `python tests/test_fleet_average.py`.
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub"))

import fleet_average

PASS = 0
FAIL = 0

COLUMNS = ["temp", "cpu_load_pct", "battery_pct"]
T0 = 1_766_000_000


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [ok] {name}")
    else:
        FAIL += 1
        print(f"  [XX] {name}")


def make_db():
    """An in-memory `readings` with the hub's own columns and indexes (app.init_db)."""
    conn = sqlite3.connect(":memory:")
    conn.execute("""
        CREATE TABLE readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts_text TEXT NOT NULL, ts_epoch INTEGER NOT NULL, machine TEXT NOT NULL,
            temp REAL, sensors_json TEXT, cpu_load_pct REAL, battery_pct REAL)""")
    conn.execute("CREATE INDEX idx_readings_ts_epoch ON readings(ts_epoch)")
    conn.execute("CREATE INDEX idx_readings_machine_ts ON readings(machine, ts_epoch)")
    conn.execute("CREATE UNIQUE INDEX idx_readings_unique ON readings(ts_epoch, machine, temp)")
    return conn


def add(conn, machine, start, end, step, temp, cpu=None, battery=None):
    conn.executemany(
        "INSERT INTO readings(ts_text, ts_epoch, machine, temp, cpu_load_pct, battery_pct) "
        "VALUES ('', ?, ?, ?, ?, ?)",
        [(ts, machine, temp, cpu, battery) for ts in range(start, end + 1, step)])


def test_every_pc_counts_once():
    print("test_every_pc_counts_once")
    conn = make_db()
    # HOT is watched: a reading every second. COOL reports every 5 s, as an unwatched PC does.
    add(conn, "HOT", T0, T0 + 3600, 1, 80.0, cpu=50.0)
    add(conn, "COOL", T0, T0 + 3600, 5, 40.0, cpu=10.0)
    out = fleet_average.fleet_averages(conn, ["HOT", "COOL"], T0, T0 + 3600, COLUMNS)
    check("temp is the mean of the two PCs (60), not of their readings (~73)",
          out["temp"]["avg"] == 60.0)
    check("taken over two PCs", out["temp"]["machines"] == 2)
    check("cpu likewise (30)", out["cpu_load_pct"]["avg"] == 30.0)


def test_missing_metric_left_out():
    print("test_missing_metric_left_out")
    conn = make_db()
    add(conn, "LAPTOP", T0, T0 + 600, 5, 50.0, battery=90.0)
    add(conn, "DESKTOP", T0, T0 + 600, 5, 60.0)
    out = fleet_average.fleet_averages(conn, ["LAPTOP", "DESKTOP"], T0, T0 + 600, COLUMNS)
    check("battery averages the laptop alone, not with a 0 for the desktop",
          out["battery_pct"]["avg"] == 90.0)
    check("and says it is one PC", out["battery_pct"]["machines"] == 1)
    check("no PC with cpu load: avg is None, not 0",
          out["cpu_load_pct"]["avg"] is None and out["cpu_load_pct"]["machines"] == 0)
    check("temp over both", out["temp"]["avg"] == 55.0 and out["temp"]["machines"] == 2)


def test_window_and_scope():
    print("test_window_and_scope")
    conn = make_db()
    add(conn, "A", T0, T0 + 600, 5, 50.0)
    add(conn, "B", T0, T0 + 600, 5, 70.0)
    add(conn, "OLD", T0 - 7200, T0 - 3600, 5, 99.0)   # nothing inside the window
    names = fleet_average.known_machines(conn)
    check("known_machines lists every PC with readings, in order", names == ["A", "B", "OLD"])
    out = fleet_average.fleet_averages(conn, names, T0, T0 + 600, COLUMNS)
    check("a PC silent in the window is not part of its average",
          out["temp"]["avg"] == 60.0 and out["temp"]["machines"] == 2)
    out = fleet_average.fleet_averages(conn, ["A"], T0, T0 + 600, COLUMNS)
    check("only the machines passed in (the caller's scope) are averaged",
          out["temp"]["avg"] == 50.0 and out["temp"]["machines"] == 1)
    check("an empty table has no machines", fleet_average.known_machines(make_db()) == [])


def test_partial_window_pc():
    print("test_partial_window_pc")
    conn = make_db()
    # On for the last 10 minutes of an hour only: sampled over those 10 minutes, so its
    # changing values all count rather than one slot's worth.
    add(conn, "LATE", T0 + 3000, T0 + 3299, 1, 40.0)
    add(conn, "LATE", T0 + 3300, T0 + 3600, 1, 60.0)
    means = fleet_average.machine_sample_means(conn, "LATE", T0, T0 + 3600, COLUMNS, 32)
    check("both halves of its 10 minutes are sampled", 45.0 <= means["temp"] <= 55.0)
    check("a column it never had is absent", "cpu_load_pct" not in means)


def test_cost_is_bounded_by_samples():
    print("test_cost_is_bounded_by_samples")
    conn = make_db()
    for i in range(5):
        add(conn, f"PC{i}", T0, T0 + 86400, 5, 40.0 + i)
    statements = []
    conn.set_trace_callback(statements.append)
    names = fleet_average.known_machines(conn)
    fleet_average.fleet_averages(conn, names, T0, T0 + 86400, COLUMNS, samples=16)
    conn.set_trace_callback(None)
    # One MIN per PC plus one for the end of the list, then two edges and at most one seek
    # per slot for each PC -- independent of the ~86,000 readings in the table.
    budget = (len(names) + 1) + len(names) * (2 + 16)
    check(f"{len(statements)} statements, within {budget}", len(statements) <= budget)


def test_slot_query_uses_machine_index():
    print("test_slot_query_uses_machine_index")
    conn = make_db()
    add(conn, "A", T0, T0 + 600, 5, 50.0)
    plan = " ".join(str(r) for r in conn.execute(
        "EXPLAIN QUERY PLAN SELECT temp FROM readings WHERE machine = ? AND ts_epoch >= ? "
        "AND ts_epoch < ? ORDER BY ts_epoch LIMIT 1", ("A", T0, T0 + 10)).fetchall())
    check("the per-slot seek uses idx_readings_machine_ts", "idx_readings_machine_ts" in plan)
    check("and needs no sort", "TEMP B-TREE" not in plan)
    plan = " ".join(str(r) for r in conn.execute(
        "EXPLAIN QUERY PLAN SELECT MIN(machine) FROM readings WHERE machine > ?",
        ("A",)).fetchall())
    check("the machine list seeks the index rather than scanning the table",
          "idx_readings_machine_ts" in plan and "SCAN readings" not in plan)


def main():
    test_every_pc_counts_once()
    test_missing_metric_left_out()
    test_window_and_scope()
    test_partial_window_pc()
    test_cost_is_bounded_by_samples()
    test_slot_query_uses_machine_index()
    print(f"==== {PASS} passed, {FAIL} failed ====")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
