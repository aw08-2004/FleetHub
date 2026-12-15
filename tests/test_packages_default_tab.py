"""The Packages page opens on its Packages tab (hub/static/js/tabs.js, data-tabs-remember).

The silent failure this file exists to catch is **a remembered tab**: Deploy switches the page
to Deployments by clicking that tab, tabs.js persists a clicked tab by default, and so one
deploy made every later visit open on the history. Nothing errors when that comes back.

The real tabs.js is run under node against two stub tabs.
"""
import json
import os
import shutil
import subprocess
import sys

HUB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub")
TABS_JS = os.path.join(HUB, "static", "js", "tabs.js")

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
function run(dataset, hash, stored) {
    const panels = {};
    const tabs = ['packages', 'deployments'].map((n) => {
        panels[n + '-pane'] = { id: n + '-pane', hidden: false, dispatchEvent() {} };
        return { id: n, dataset: {}, classList: { toggle() {}, contains: () => n === 'packages' },
                 setAttribute() {}, getAttribute: () => n + '-pane' };
    });
    let click, ready;
    const store = { value: stored };
    const list = { dataset, querySelectorAll: () => tabs,
                   addEventListener: (type, fn) => { if (type === 'click') click = fn; } };
    vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {
        document: { addEventListener: (type, fn) => { ready = fn; },
                    querySelectorAll: () => [list], getElementById: (id) => panels[id] },
        window: { addEventListener() {} }, location: { hash, search: '' },
        localStorage: { getItem: () => store.value, setItem: (k, v) => { store.value = v; } },
        CustomEvent: function () {}, URLSearchParams,
    });
    ready();
    const opened = tabs.find((t) => !panels[t.id + '-pane'].hidden).id;
    click({ target: { closest: () => tabs[1] } });
    return { opened, storedAfterDeploy: store.value };
}
const off = { tabsRemember: 'off' };
console.log(JSON.stringify({
    stale: run(off, '', 'deployments'),
    fresh: run(off, '', null),
    link: run(off, '#deployments-pane', null),
    other: run({}, '', 'deployments'),
}));
"""


def main():
    print("Packages page default tab")
    with open(os.path.join(HUB, "templates", "packages.html"), encoding="utf-8") as f:
        check("the Packages tablist opts out of remembering", 'data-tabs-remember="off"' in f.read())
    node = shutil.which("node")
    if not node:
        print("  [--] node not on PATH: behaviour half SKIPPED")
    else:
        proc = subprocess.run([node, "-e", NODE_DRIVER, "--", TABS_JS],
                              capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            print(proc.stderr)
        check("node driver ran", proc.returncode == 0)
        if proc.returncode == 0:
            r = json.loads(proc.stdout.strip().splitlines()[-1])
            check("a tab remembered by an older hub is ignored", r["stale"]["opened"] == "packages")
            check("switching to Deployments is not remembered", r["fresh"]["storedAfterDeploy"] is None)
            check("a #deployments-pane link still opens Deployments", r["link"]["opened"] == "deployments")
            check("other pages still remember their tab", r["other"]["opened"] == "deployments")
    print(f"==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
