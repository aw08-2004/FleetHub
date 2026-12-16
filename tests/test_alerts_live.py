"""The Alerts tab's live refresh (hub/static/js/alerts.js, loadAlerts).

The silent failure this file exists to catch is **a refresh that is correct once it has
settled and wrong on the way there**. Every API test passes while the list sits empty between
two fetches, while unchanged cards are torn down on every change notice, and while an older
response paints a dismissed alert back in -- all three shipped, and all three looked to an
operator like the page flickering.

The real file is run under node against a stub DOM with hand-resolved fetches, so the order
in which responses land is the test's to choose rather than a timer's.
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALERTS_JS = os.path.join(ROOT, "hub", "static", "js", "alerts.js")

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [ok] {name}")
    else:
        FAIL += 1
        print(f"  [!!] {name}")


NODE_DRIVER = r"""
const fs = require('fs'), vm = require('vm');

// Only what loadAlerts and showList touch.
class El {
    constructor(html) { this.outerHTML = html; this.children = []; this.parent = null; this.style = {}; this.dataset = {}; }
    remove() {
        if (!this.parent) return;
        this.parent.children.splice(this.parent.children.indexOf(this), 1);
        this.parent = null;
    }
    insertBefore(node, ref) {
        node.remove();
        this.children.splice(ref ? this.children.indexOf(ref) : this.children.length, 0, node);
        node.parent = this;
    }
    // The real DOM's before()/append(): showList uses these, not insertBefore,
    // and both relocate a node that is already in the list.
    before(node) { this.parent.insertBefore(node, this); }
    append(node) { this.insertBefore(node, null); }
    replaceChildren(...nodes) {
        for (const c of [...this.children]) c.remove();
        for (const n of nodes) this.insertBefore(n, null);
    }
    querySelector() { return this.children.find((c) => c.outerHTML) || null; }
}
const list = new El(), empty = new El();
const pending = [];
const ctx = {
    El,
    document: {
        getElementById: (id) => (id === 'alerts-list' ? list : empty),
        createElement: () => new El(''),
    },
    window: { FleetLive: { watch() {} } },
    t: (k) => k, setAlertBadge() {},
    fetch: (url) => new Promise((resolve, reject) => pending.push({ url, resolve, reject })),
};
vm.createContext(ctx);
// The renderers are not under test: an alert renders as its id and text.
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8')
    + '\nrenderAlert = (a) => new El(a.id + ":" + a.text);'
    + '\nrenderBundle = (b, byId) => renderAlert(byId[b.alert_ids[0]]);', ctx);

const tick = () => new Promise((r) => setTimeout(r, 5));
async function answer(url, body) {
    const i = pending.findIndex((p) => p.url === url);
    if (i < 0) throw new Error('nothing is waiting on ' + url);
    pending.splice(i, 1)[0].resolve({ ok: true, json: async () => body });
    await tick();
}
const rows = (...ids) => ids.map((id) => ({ id, text: 'x' }));
const grouped = (alerts) => ({ bundles: alerts.map((a) => ({ anchor: a.id, alert_ids: [a.id] })) });
async function load(alerts) {
    ctx.loadAlerts();
    await answer('/api/alerts', alerts);
    await answer('/api/alerts/bundles', grouped(alerts));
}
const shown = () => list.children.map((c) => c.outerHTML);

(async () => {
    const out = {};
    // The load the script starts by itself.
    await answer('/api/alerts', rows(1, 2, 3));
    await answer('/api/alerts/bundles', grouped(rows(1, 2, 3)));
    out.initial = shown();

    ctx.loadAlerts();
    await answer('/api/alerts', rows(1, 3));
    out.whileGroupingLoads = shown();
    const [first, , third] = list.children;
    await answer('/api/alerts/bundles', grouped(rows(1, 3)));
    out.afterDismiss = shown();
    out.survivorsKept = list.children[0] === first && list.children[1] === third;

    await load(rows(1, 3));
    out.unchangedKept = list.children[0] === first && list.children[1] === third;

    await load([{ id: 1, text: 'y' }, ...rows(3)]);
    out.changed = shown();
    out.neighbourKept = list.children[1] === third;

    // An older load still waiting on its grouping when a newer one starts and finishes.
    ctx.loadAlerts();
    await answer('/api/alerts', rows(1, 3));
    const stale = pending.pop();
    await load(rows(1));
    stale.resolve({ ok: true, json: async () => grouped(rows(1, 3)) });
    await tick();
    out.afterStale = shown();

    ctx.loadAlerts();
    pending.pop().reject(new Error('offline'));
    await tick();
    out.afterFailure = shown();

    console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def main():
    print("Alerts tab live refresh")
    node = shutil.which("node")
    if not node:
        print("  [--] node not on PATH: SKIPPED")
        print(f"==== {PASS} passed, {FAIL} failed ====")
        return 0
    proc = subprocess.run([node, "-e", NODE_DRIVER, "--", ALERTS_JS],
                          capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        print(proc.stderr)
    check("node driver ran", proc.returncode == 0)
    if proc.returncode == 0:
        r = json.loads(proc.stdout.strip().splitlines()[-1])
        check("the first load renders every alert", r["initial"] == ["1:x", "2:x", "3:x"])
        check("the list is untouched while the grouping is still loading",
              r["whileGroupingLoads"] == ["1:x", "2:x", "3:x"])
        check("a dismissed alert goes", r["afterDismiss"] == ["1:x", "3:x"])
        check("the alerts around it keep their nodes", r["survivorsKept"])
        check("a refresh with nothing new replaces nothing", r["unchangedKept"])
        check("an alert whose content changed is re-rendered", r["changed"] == ["1:y", "3:x"])
        check("and only that one", r["neighbourKept"])
        check("an older response cannot paint a dismissed alert back in",
              r["afterStale"] == ["1:x"])
        check("a failed refresh leaves the last good list up", r["afterFailure"] == ["1:x"])
    print(f"==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
