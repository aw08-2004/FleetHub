"""Flask HTTP surface for the fleet averages behind the machine page's "vs fleet avg" badges
(hub 1.195.0) -- a thin layer over fleet_average.py.

``GET /api/fleet/history-average?from=...&to=...`` answers, for every history metric, the
average across the fleet over that window and how many PCs it was taken over:
``{"metrics": {"temp": {"avg": 47.3, "machines": 12}, ...}}``. The window is read exactly as
the machine history route reads it (same from/to, same CSV archive import), so a badge and
the chart beside it always describe the same stretch of time.

**`view`, and the average is over the caller's own scope.** A scoped operator's fleet is the
PCs they can see; an average that quietly included the rest would describe machines they
are not allowed to look at, and would not be the fleet they compare against either.

**Answers are cached for a short while.** The page asks again on every zoom, pan and range
change, and once a minute while it follows the live edge; a dashboard left open on a few
screens should not repeat the same few thousand index seeks each time.
"""
import threading
import time

from flask import Blueprint, jsonify, request

import fleet_average
import permissions
import refusals

CACHE_SECONDS = 30
CACHE_MAX_ENTRIES = 64


def create_fleet_average_blueprint(get_conn, login_required, access, metric_columns,
                                   resolve_window, samples=fleet_average.DEFAULT_SAMPLES):
    """Build the fleet-average Blueprint.

    `get_conn` opens a readings connection (app.get_db_conn). `metric_columns` is
    app.HISTORY_METRIC_COLUMNS -- {metric key: readings column}, the whitelist that makes it
    safe for fleet_average.py to put a column name in its SQL. `resolve_window(args)` turns
    the request's from/to into (start_epoch, end_epoch), raising ValueError on a bad value.
    """
    bp = Blueprint("fleet_average", __name__)
    can_view = access.require(permissions.VIEW)
    cache = {}
    lock = threading.Lock()

    def _cached(key):
        with lock:
            hit = cache.get(key)
            if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
                return hit[1]
        return None

    def _store(key, value):
        with lock:
            if len(cache) >= CACHE_MAX_ENTRIES:
                cutoff = time.monotonic() - CACHE_SECONDS
                for stale in [k for k, (at, _) in cache.items() if at < cutoff]:
                    del cache[stale]
                if len(cache) >= CACHE_MAX_ENTRIES:
                    cache.clear()
            cache[key] = (time.monotonic(), value)

    @bp.route("/api/fleet/history-average", methods=["GET"])
    @login_required
    @can_view
    def history_average():
        try:
            start_epoch, end_epoch = resolve_window(request.args)
        except ValueError as exc:
            return refusals.refuse(exc)
        keys = list(metric_columns.keys())
        columns = [metric_columns[k] for k in keys]
        with get_conn() as conn:
            machines = access.filter_machines(fleet_average.known_machines(conn))
            key = (start_epoch, end_epoch, tuple(machines))
            by_column = _cached(key)
            if by_column is None:
                by_column = fleet_average.fleet_averages(
                    conn, machines, start_epoch, end_epoch, columns, samples)
                _store(key, by_column)
        return jsonify({
            "from": start_epoch,
            "to": end_epoch,
            "metrics": {k: by_column[metric_columns[k]] for k in keys},
        })

    return bp
