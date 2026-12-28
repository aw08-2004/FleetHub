"""A released agent version never carries an "(unreleased)" tag in its release notes.

**The silent failure this file exists to catch is a version that is signed, published and
installing on machines while its notes still call it unreleased.** Notes are drafted on main
ahead of the cut as `## X.Y.Z (unreleased)`, because the date is not known yet, and swapping
that for the date was a step somebody had to remember. For Windows agent 3.54.0, 3.55.0 and the
3.56.0 beta -- and Linux agent 0.6.0 -- nobody did: the files on main kept the tag after the
releases went out, and the GitHub release bodies had to be cleaned by hand. Nothing failed and
nothing looked wrong until the owner read "unreleased" beside a version the fleet was running.

Since then `agent/release.ps1` dates the heading itself and refuses to publish one that still
says unreleased. This file is the check after the fact, for every agent, because a release can
be cut by another script (the Linux and Android agents have their own `release.ps1`, which do
not date the heading) or by hand.

What counts as released is read from the repo alone, so the test needs no network: a version
with a signed manifest -- the channel manifests and the per-version copies under `manifests/` --
is released, and so is every version below the newest of those, because versions only ever go
up (VERSIONING.md) and a number that was skipped has no notes file to check.

Static checks over `release.ps1`, plus a parse of it under every PowerShell found. Running a
real cut needs the signing key and a Windows PC -- that stays with whoever releases.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASS = 0
FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [ok] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name}")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8-sig") as fh:
        return fh.read()


# (label, agent dir, channel manifest files). Each agent keeps its notes in release-notes/ and
# its per-version manifests in manifests/, beside the channel pair.
AGENTS = (
    ("Windows agent", "agent", ("agent.manifest.json", "agent.manifest.beta.json")),
    ("Linux agent", "agent-linux", ("agent-linux.manifest.json", "agent-linux.manifest.beta.json")),
    ("Android agent", "agent-android", ("agent-android.manifest.json", "agent-android.manifest.beta.json")),
)

VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
UNRELEASED_HEADING = re.compile(r"(?im)^#+[^\r\n]*\(unreleased\)")


def vkey(v):
    m = VERSION_RE.match(v)
    return tuple(int(x) for x in m.groups()) if m else None


def released_versions(agent_dir, channel_files):
    """Every version this repo holds a signed manifest for."""
    found = set()
    paths = [os.path.join(agent_dir, f) for f in channel_files]
    mdir = os.path.join(agent_dir, "manifests")
    if os.path.isdir(mdir):
        paths += [os.path.join(mdir, f) for f in os.listdir(mdir) if f.endswith(".json")]
    for path in paths:
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8-sig") as fh:
            v = str(json.load(fh).get("version", ""))
        if vkey(v):
            found.add(v)
    return found


def problems(agent_dir, channel_files):
    """(version, reason) for every released notes file that is not dated."""
    released = released_versions(agent_dir, channel_files)
    if not released:
        return [], released
    newest = max(vkey(v) for v in released)
    out = []
    ndir = os.path.join(agent_dir, "release-notes")
    for name in sorted(os.listdir(ndir)) if os.path.isdir(ndir) else ():
        version = name[:-3] if name.endswith(".md") else ""
        if not vkey(version) or vkey(version) > newest:
            continue  # README.md, or notes drafted ahead of a cut -- those may say unreleased
        with open(os.path.join(ndir, name), encoding="utf-8-sig") as fh:
            text = fh.read()
        hit = UNRELEASED_HEADING.search(text)
        if hit:
            out.append((version, f"heading says unreleased: {hit.group(0).strip()!r}"))
            continue
        # Files up to Windows 3.42.0 (and some Linux ones) are prose with no version heading;
        # the release-please layout is checked only where the file uses it.
        first = text.lstrip().splitlines()[0] if text.strip() else ""
        if first.startswith(f"## {version}") and not re.fullmatch(
                rf"## {re.escape(version)} \(\d{{4}}-\d{{2}}-\d{{2}}\)", first.strip()):
            out.append((version, f"heading is not '## {version} (YYYY-MM-DD)': {first.strip()!r}"))
    return out, released


def test_released_notes_are_dated():
    print("\n== released versions' notes carry a date, never (unreleased) ==")
    for label, sub, channel_files in AGENTS:
        found, released = problems(os.path.join(ROOT, sub), channel_files)
        check(f"{label}: found released versions to check ({len(released)})", bool(released))
        for version, reason in found:
            print(f"     {label} {version}: {reason}")
        check(f"{label}: every released version's notes are dated", not found)


def test_the_check_itself():
    """The check above passes on main only if it can fail. Plant the very file that went out
    for 3.55.0 and make sure it is caught -- and that a draft for the next version is not."""
    print("\n== the check catches a released (unreleased) heading ==")
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "release-notes"))
        os.makedirs(os.path.join(tmp, "manifests"))
        with open(os.path.join(tmp, "manifests", "3.55.0.json"), "w") as fh:
            json.dump({"version": "3.55.0"}, fh)
        notes = {"3.54.0.md": "## 3.54.0 (2026-11-26)\n",
                 "3.55.0.md": "## 3.55.0 (unreleased)\n\n### Features\n",
                 "3.56.0.md": "## 3.56.0 (unreleased)\n"}
        for name, body in notes.items():
            with open(os.path.join(tmp, "release-notes", name), "w") as fh:
                fh.write(body)
        found, _ = problems(tmp, ())
        versions = [v for v, _ in found]
        check("a signed version whose heading says unreleased is caught", "3.55.0" in versions)
        check("a dated one passes", "3.54.0" not in versions)
        check("notes drafted ahead of the next cut may still say unreleased", "3.56.0" not in versions)
        with open(os.path.join(tmp, "release-notes", "3.54.0.md"), "w") as fh:
            fh.write("## 3.54.0\n")
        found, _ = problems(tmp, ())
        check("a released heading with no date at all is caught too",
              "3.54.0" in [v for v, _ in found])


def test_release_script():
    print("\n== agent/release.ps1 dates the notes before it publishes ==")
    script = read("agent", "release.ps1")
    check("it swaps '(unreleased)' for the date of the cut",
          "function Set-NotesDate" in script and "\\(unreleased\\)" in script
          and 'ToString("yyyy-MM-dd")' in script)
    a = script.find('Step "Dating the release notes"')
    publish = script.find('Step "Publishing self-contained single-file exe"')
    release = script.find('gh release create')
    check("...before the build and before the GitHub release is created",
          a != -1 and publish != -1 and release != -1 and a < publish < release)
    dating = script[a:publish] if a != -1 and publish != -1 else ""
    check("...writes the dated file, so gh --notes-file reads the dated text",
          "WriteAllText($NotesFile" in dating)
    check("...and refuses to go on when a heading still says unreleased",
          "$UnreleasedHeading" in dating and "Die (" in dating)
    check("...including a -Notes one-liner", "$Notes -match '(?i)\\(unreleased\\)'" in dating)
    commit = script[script.find('Step "Committing manifest"'):]
    check("the dated notes file is committed with the manifest", "$toStage += $NotesFile" in commit
          and "git add @toStage" in commit)
    check("the dry-run preview shows the dated heading",
          "$notesBody = Set-NotesDate $notesBody $NotesDate" in script)
    # A Python mirror of the script's two patterns, so a regex typo shows here and not halfway
    # through a real release. Kept literal to the script's strings -- the static checks above
    # fail first if those change.
    swap = re.compile(r"(?m)^(##\s+3\.55\.0)\s+\(unreleased\)", re.IGNORECASE)
    dated = swap.sub(r"\1 (2026-11-28)", "## 3.55.0 (unreleased)\r\n\r\n### Features\r\n")
    check("the swap turns the 3.55.0 heading into a dated one, line endings kept",
          dated == "## 3.55.0 (2026-11-28)\r\n\r\n### Features\r\n")
    check("...and the guard then has nothing to refuse", not UNRELEASED_HEADING.search(dated))
    check("...but would refuse another version's undated heading",
          bool(UNRELEASED_HEADING.search(swap.sub(r"\1 (x)", "## 3.56.0 (unreleased)\n"))))
    check("the script's guard pattern is the one mirrored here",
          "$UnreleasedHeading = '(?im)^#+[^\\r\\n]*\\(unreleased\\)'" in script)


def shells():
    return [s for s in ("powershell", "pwsh") if shutil.which(s)]


def test_parse():
    print("\n== release.ps1 parses ==")
    found = shells()
    if not found:
        print("  [--] SKIPPED the parse check: no powershell or pwsh on PATH")
        return
    path = os.path.join(ROOT, "agent", "release.ps1")
    for shell in found:
        cmd = ("$e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile("
               f"'{path}', [ref]$null, [ref]$e); if ($e) {{ $e | % {{ $_.ToString() }}; exit 1 }}")
        out = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", cmd],
                             capture_output=True, text=True, timeout=120)
        check(f"release.ps1 parses under {shell}", out.returncode == 0)
        if out.returncode:
            print(out.stdout + out.stderr)


def main():
    test_released_notes_are_dated()
    test_the_check_itself()
    test_release_script()
    test_parse()
    print(f"\n==== {PASS} passed, {FAIL} failed ====")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
