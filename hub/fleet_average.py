"""The fleet's average for each history metric over a time window, for the machine page's
"vs fleet avg" badges (hub 1.195.0). Flask-free: pure functions over a SQLite connection.

**Why a sample and not AVG().** The obvious query, ``SELECT AVG(col) FROM readings WHERE
ts_epoch BETWEEN ? AND ?``, reads every reading every PC sent in the window. On a live hub
the readings table is tens of GB, and a 30 d window is most of it: that is minutes of disk
reads behind a badge, on every page load. So each PC is *sampled* instead: the window is cut
into ``samples`` equal slots, and for each slot one seek on ``idx_readings_machine_ts`` fetches
the first reading in it. The cost is (PCs x samples) index seeks whatever the window's length
or the table's size, and nothing here writes, copies or rebuilds anything.

**Every PC counts once.** The fleet average is the mean of each PC's own (sampled) average,
not the mean of all readings. A PC whose page is open reports every second while the rest
report every 5 s (docs/monitoring.md), and a per-reading average would drift towards
whichever PC somebody happened to be looking at. Sampling by time slot has the same
property inside one PC: a minute watched at 1 Hz is still one sample per slot.

**A PC that has no value for a metric is left out of that metric** (a desktop has no
battery, a PC without a GPU no GPU temperature), rather than counted as 0. Each metric
says how many PCs it was taken over, so the page can tell "the fleet" from "this PC alone".
"""

DEFAULT_SAMPLES = 32


def known_machines(conn):
    """Every machine name that has readings, in name order.

    A loose index scan on ``idx_readings_machine_ts``: each step is one seek for the next
    name after the last, so the cost is the number of PCs, not the number of readings.
    ``SELECT DISTINCT machine`` would walk the whole index, which on a big table is the
    slow full scan this module exists to avoid."""
    names = []
    row = conn.execute("SELECT MIN(machine) FROM readings").fetchone()
    name = row[0] if row else None
    while name is not None:
        names.append(name)
        row = conn.execute(
            "SELECT MIN(machine) FROM readings WHERE machine > ?", (name,)).fetchone()
        name = row[0] if row else None
    return names


def _edge(conn, machine, start_epoch, end_epoch, newest):
    """The machine's first (or newest) reading time inside the window, or None."""
    order = "DESC" if newest else "ASC"
    row = conn.execute(
        "SELECT ts_epoch FROM readings WHERE machine = ? AND ts_epoch >= ? AND ts_epoch <= ? "
        f"ORDER BY ts_epoch {order} LIMIT 1",
        (machine, start_epoch, end_epoch)).fetchone()
    return None if row is None else int(row[0])


def machine_sample_means(conn, machine, start_epoch, end_epoch, columns,
                         samples=DEFAULT_SAMPLES):
    """{column: mean of the sampled values} for one machine over the window, leaving out a
    column the machine never had a value for. Empty when it sent nothing in the window.

    The slots span from the machine's first reading in the window to its last, not the
    whole window: a PC switched on halfway through is sampled as often as one that was on
    throughout, instead of spending half its slots on time it has no readings for.

    ``columns`` must already be validated names (the caller's whitelist): they are
    interpolated into the SELECT."""
    first = _edge(conn, machine, start_epoch, end_epoch, newest=False)
    if first is None:
        return {}
    last = _edge(conn, machine, start_epoch, end_epoch, newest=True)
    cols = ", ".join(columns)
    sql = (f"SELECT {cols} FROM readings WHERE machine = ? AND ts_epoch >= ? "
           "AND ts_epoch < ? ORDER BY ts_epoch LIMIT 1")
    span = max(0, last - first)
    slots = max(1, min(int(samples), span + 1))
    width = (span + 1) / slots
    sums = dict.fromkeys(columns, 0.0)
    counts = dict.fromkeys(columns, 0)
    for i in range(slots):
        lo = first + int(i * width)
        # Each slot is half-open, so one reading is never counted in two slots; the last
        # one reaches one second past `last` so the newest reading can be its sample.
        hi = last + 1 if i == slots - 1 else first + int((i + 1) * width)
        if hi <= lo:
            continue
        row = conn.execute(sql, (machine, lo, hi)).fetchone()
        if row is None:
            continue
        for col, value in zip(columns, row):
            if value is None:
                continue
            sums[col] += float(value)
            counts[col] += 1
    return {col: sums[col] / counts[col] for col in columns if counts[col]}


def fleet_averages(conn, machines, start_epoch, end_epoch, columns,
                   samples=DEFAULT_SAMPLES):
    """{column: {"avg": mean of the per-PC means or None, "machines": PCs it covers}}.

    ``machines`` is the set to average over -- already narrowed to the caller's scope by the
    web layer, so an operator's fleet average is the average of the PCs they can see."""
    per_column = {col: [] for col in columns}
    for machine in machines:
        means = machine_sample_means(conn, machine, start_epoch, end_epoch, columns, samples)
        for col, value in means.items():
            per_column[col].append(value)
    out = {}
    for col, values in per_column.items():
        avg = sum(values) / len(values) if values else None
        out[col] = {"avg": None if avg is None else round(avg, 2), "machines": len(values)}
    return out
