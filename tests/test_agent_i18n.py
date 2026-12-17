"""Tests the Windows agent's own catalogs (agent/src/TempMonitorAgent/Localization/locales)
against the hub's language list and against each other.

THE POINT OF THIS FILE is that the agent's language support is silent when it breaks, and
the agent's own tests only run on Windows. A language the hub gains without an agent catalog
leaves that PC's consent prompt and ticket tray in English; a key missing from one catalog
shows the English sentence in the middle of a German window; a dropped {placeholder} shows a
sentence with a hole where the ticket number should be. None of those raise. This module
runs everywhere the hub's tests run, so they are caught before a build reaches a beta PC.

Run from the repo root so `import i18n` resolves.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))

import i18n

LOCALES = os.path.join(ROOT, "agent", "src", "TempMonitorAgent", "Localization", "locales")
PLACEHOLDER = re.compile(r"\{(\w+)\}")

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


def _flatten(node, prefix=""):
    """The same flattening AgentText.Read does: nested objects become dotted keys, and keys
    starting with "_" are comments for translators, not text."""
    out = {}
    for key, value in node.items():
        if key.startswith("_"):
            continue
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(_flatten(value, full))
        else:
            out[full] = value
    return out


def _catalog(lang):
    with open(os.path.join(LOCALES, f"{lang}.json"), encoding="utf-8") as f:
        return _flatten(json.load(f))


def _shipped():
    return sorted(name[:-5] for name in os.listdir(LOCALES) if name.endswith(".json"))


def test_agent_speaks_every_hub_language():
    shipped = _shipped()
    check("the agent has a catalog for every hub language",
          sorted(i18n.LANGUAGE_CODES) == shipped)


def test_names_match_the_hub():
    for code, name in i18n.LANGUAGES:
        check(f"{code}: the agent lists the language as the hub does ({name})",
              _catalog(code).get("language.name") == name)


def test_key_parity_with_english():
    english = set(_catalog("en"))
    for lang in _shipped():
        keys = set(_catalog(lang))
        check(f"{lang}: no English key is missing", not (english - keys))
        check(f"{lang}: no key that English lacks", not (keys - english))


def test_placeholder_parity():
    english = _catalog("en")
    for lang in _shipped():
        other = _catalog(lang)
        bad = [k for k, v in english.items()
               if k in other and set(PLACEHOLDER.findall(v)) != set(PLACEHOLDER.findall(other[k]))]
        check(f"{lang}: every placeholder matches English {bad or ''}", not bad)


def test_text_is_plain_and_present():
    for lang in _shipped():
        values = _catalog(lang).values()
        check(f"{lang}: every value is a non-empty string",
              all(isinstance(v, str) and v.strip() for v in values))


def test_plurals_have_both_forms():
    for lang in _shipped():
        keys = set(_catalog(lang))
        stems = {k.rsplit(".", 1)[0] for k in keys if k.endswith((".one", ".other"))}
        check(f"{lang}: every plural has .one and .other",
              all(f"{s}.one" in keys and f"{s}.other" in keys for s in stems))


if __name__ == "__main__":
    test_agent_speaks_every_hub_language()
    test_names_match_the_hub()
    test_key_parity_with_english()
    test_placeholder_parity()
    test_text_is_plain_and_present()
    test_plurals_have_both_forms()
    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    sys.exit(1 if FAIL else 0)
