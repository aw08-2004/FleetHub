"""The machine Overview's cards: each column stacks on its own, so no card is stretched by its neighbour.

**The silent failure this file exists to catch is a card drawn far taller than what it holds,
with an empty band under it.** Until hub 1.194.5 the live tiles and the profile shared one
grid row, and Storage, Cooling, Posture and Drive encryption were a second grid. A grid row is
as tall as its tallest cell, so on a PC with three unencrypted volumes the profile left an empty
band under GPU and Memory and Storage was stretched to the height of the encryption tile beside
it -- half of it empty card. Nothing errors and every reading is right; it only looks broken.

The layout is CSS, so these are static checks on the template and machine.css: which cards sit
in which column stack, that the columns are flex stacks that do not stretch each other, and that
the one-column order below the two-column width is still live, profile, Storage, Cooling,
Posture, encryption. Needs no hub import.
"""
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "hub", "templates", "machine.html")
CSS = os.path.join(ROOT, "hub", "static", "css", "machine.css")

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok   {name}")
    else:
        FAIL += 1
        print(f"  FAIL {name}")


class _Columns(HTMLParser):
    """Records, for each card of interest, the board column it sits in.

    Tracks open elements by tag so a card's column is the nearest open `ov-board__*`
    wrapper. Jinja tags and comments pass through as text, which the parser ignores."""

    CARDS = {"card-storage", "card-cooling", "card-posture", "card-bitlocker"}
    VOID = {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
            "track", "wbr", "circle", "path", "rect", "line"}

    def __init__(self):
        super().__init__()
        self.stack = []          # [(tag, classes)]
        self.column_of = {}      # card -> "main" | "side" | None
        self.order = []          # cards in markup order

    def _column(self):
        for _tag, classes in reversed(self.stack):
            if "ov-board__main" in classes:
                return "main"
            if "ov-board__side" in classes:
                return "side"
        return None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        key = attrs.get("id") if attrs.get("id") in self.CARDS else None
        if key is None and "bento__live" in classes:
            key = "live"
        if key is None and "bento__profile" in classes:
            key = "profile"
        if key is not None:
            self.column_of[key] = self._column()
            self.order.append(key)
        if tag not in self.VOID:
            self.stack.append((tag, classes))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


def _rule(css, selector):
    """Body of the first rule whose selector list is exactly `selector` (whitespace-folded)."""
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel = " ".join(m.group(1).split())
        if sel == selector:
            return m.group(2)
    return None


def _container_block(css, width):
    m = re.search(r"@container \(min-width: %dpx\) \{" % width, css)
    if not m:
        return ""
    depth, i = 1, m.end()
    while depth and i < len(css):
        depth += {"{": 1, "}": -1}.get(css[i], 0)
        i += 1
    return css[m.end():i - 1]


def test_cards_sit_in_their_columns():
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    p = _Columns()
    p.feed(html)
    col = p.column_of
    check("live tiles in the main column", col.get("live") == "main")
    check("Storage in the main column, right under the live tiles", col.get("card-storage") == "main")
    check("Posture in the main column", col.get("card-posture") == "main")
    check("profile in the side column", col.get("profile") == "side")
    check("Cooling in the side column", col.get("card-cooling") == "side")
    check("Drive encryption in the side column", col.get("card-bitlocker") == "side")
    main = [c for c in p.order if col.get(c) == "main"]
    side = [c for c in p.order if col.get(c) == "side"]
    check("main column reads live, Storage, Posture",
          main == ["live", "card-storage", "card-posture"])
    check("side column reads profile, Cooling, encryption",
          side == ["profile", "card-cooling", "card-bitlocker"])
    check("the old separate tile grid is gone", 'class="ov-tiles"' not in html
          and 'class="bento"' not in html)


def test_columns_are_independent_stacks():
    with open(CSS, encoding="utf-8") as f:
        css = f.read()
    wide = _container_block(css, 860)
    board = _rule(wide, ".ov-board")
    cols = _rule(wide, ".ov-board__main, .ov-board__side")
    check("board is two grid columns at 860px", board is not None
          and "display: grid" in board and "grid-template-columns" in board)
    check("columns do not stretch each other (align-items: start)",
          board is not None and "align-items: start" in board)
    check("each column is a flex stack", cols is not None
          and "display: flex" in cols and "flex-direction: column" in cols)
    narrow = _rule(css, ".ov-board__main, .ov-board__side")
    check("below 860px the wrappers dissolve into one column",
          narrow is not None and "display: contents" in narrow)
    check("no grid of tiles is left to couple rows", ".ov-tiles" not in re.sub(r"/\*.*?\*/", "", css, flags=re.S))


def test_one_column_order_is_unchanged():
    with open(CSS, encoding="utf-8") as f:
        css = f.read()
    want = [".bento__live", ".bento__profile", "#card-storage", "#card-cooling",
            "#card-posture", "#card-bitlocker"]
    got = []
    for sel in want:
        body = _rule(css, ".ov-board " + sel)
        m = re.search(r"order:\s*(\d+)", body or "")
        got.append(int(m.group(1)) if m else None)
    check("every card has an order", None not in got)
    check("order is live, profile, Storage, Cooling, Posture, encryption",
          None not in got and got == sorted(got) and len(set(got)) == len(got))


def main():
    test_cards_sit_in_their_columns()
    test_columns_are_independent_stacks()
    test_one_column_order_is_unchanged()
    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
