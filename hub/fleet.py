"""Fleet management core -- agent enrollment, per-agent auth, the hub->agent
command queue, and online/offline status.

This is the foundation that turns Temp_Monitor from one-directional telemetry
(agent -> hub) into an RMM: the hub can now queue commands FOR a machine, and
an authenticated agent pulls and executes them. The moment that channel exists,
the open `/api/report` trust model is no longer enough -- anyone who can talk to
the command endpoints could restart or reprogram the whole fleet. Two controls
carry that weight:

  * Agents must ENROLL (presenting a shared enrollment secret) to get a
    per-agent bearer token; only the token's SHA-256 is stored, never the token.
  * Issuing a command requires an authenticated, allow-listed console session
    (ALLOWED_EMAILS). Every issue/claim/completion lands in the append-only
    audit_log, including the full params -- with no second gate, that trail is
    the accountability control, so it must never be allowed to go quiet.
    Operators read it back on the Audit Log tab (audit_web.py, list_audit below).
    Note audit_log is never pruned, by design -- if that ever needs bounding, add a
    `data.audit_retention_days` setting consumed by app.retention_pruner rather than
    deleting rows from anywhere else.

Commands are NOT signed. They used to be: high-risk types (run_script,
install_driver, update_bios) once required an Ed25519 signature made with an
offline private key, verified here and again on the agent. That model assumed a
single operator holding the key, and could not serve a helpdesk group -- no
teammate could run a script without the key holder signing it for them. It was
also never actually live (no key was ever configured on hub or agent, so every
high-risk command was refused outright). It is gone; ALLOWED_EMAILS is now the
whole perimeter for running code as SYSTEM across the fleet.

This does NOT touch the release/self-update trust root, which is a SEPARATE
Ed25519 key and is still fully enforced: see sign_release.py (--sign-agent) and
the agent's SignatureVerifier + SelfUpdater + AgentConfig.UpdatePublicKeyHex. A
compromised hub still cannot push a malicious binary to the fleet.

Kept deliberately free of Flask so it can be unit-tested in isolation; app.py
wires thin HTTP endpoints on top of these functions.
"""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
from collections import namedtuple
import uuid

# The only hub module this one imports, and it points one way on purpose: capabilities.py is
# storage over sqlite3 with no idea that commands exist, so there is nothing to cycle back.
# It is imported HERE, in the model half, rather than being checked by each caller, because
# create_command is the single funnel every command in the system goes through -- and the
# schedulers are exactly the callers that already forgot (see its docstring, and roadmap #23).
import capabilities

# ================================
# COMMAND TAXONOMY
# ================================
# Every type dispatches on an authenticated + allow-listed console session alone.
# There is deliberately no risk split any more: run_script runs arbitrary code as
# SYSTEM, but so does install_app (winget) and so, effectively, does a rename or a
# restart of the wrong box -- gating a subset behind an offline key bought little
# and cost the helpdesk group the ability to use the channel at all. The audit_log
# is what distinguishes these now, not a signature.
# Session-control types for the interactive terminal. Unlike the executable commands
# above, these carry no work of their own -- they steer an operator's persistent shell
# on the agent (see agent Fleet/Shell/ShellSessionManager): shell_input writes stdin to
# the running submission, shell_signal is Ctrl-C (kill the shell's children, keep the
# shell), shell_reset recycles the shell. They are transient, so they are deliberately
# NOT favoritable (see _validate_favorite) -- there's nothing reusable to save.
SESSION_CONTROL_COMMANDS = frozenset({
    "shell_input",
    "shell_signal",
    "shell_reset",
    # shell_open belongs to the ConPTY terminal (see terminal.py), which superseded the three
    # above: it tells the agent to attach a real pseudoconsole to a session id the hub
    # already created, after which keystrokes and VT output flow over the pty_* endpoints
    # rather than through this queue. The other three are kept for a fleet mid-rollout --
    # an agent too old for a pty still gets the line-oriented terminal.
    #
    # Unlike its siblings this one is NOT issuable by hand from /api/fleet/commands: its
    # params name a session row, so a hand-rolled copy would point the agent at a session
    # that does not exist (or, worse, at somebody else's). It is issued only by
    # fleet_web's POST /api/fleet/pty, which creates the session first.
    "shell_open",
})

# Issued by the deployment scheduler rather than by an operator's hand (see packages.py).
# Its params are a SNAPSHOT of one package recipe plus the deployment id the result rolls
# up to, so -- like the session-control types -- there is nothing reusable to save as a
# favorite: replaying yesterday's params would report progress against a finished deploy.
SCHEDULED_COMMANDS = frozenset({
    "deploy_package",
    # Per-PC file backups (roadmap #1b). Same reasoning as deploy_package: the params are
    # a SNAPSHOT of the backup policy plus a one-shot upload URL and this machine's
    # derived encryption key, so replaying yesterday's params as a favorite would upload
    # to a dead URL against a finished run.
    "backup_files",
    "restore_files",
    # Patch installs (roadmap #14). Same reasoning again, plus one of its own: the params
    # carry the run id AND the exact update ids resolved against that machine's inventory
    # at dispatch. Replayed a week later they would name updates that machine has since
    # installed, which Windows Update answers with a failure indistinguishable from a
    # broken patch.
    "install_patches",
    # Who installs Windows updates on this PC (issue #140): FleetHub, or Windows itself.
    # Issued by the patch scheduler's reconcile pass, never by hand -- the desired state is
    # a property of the maintenance windows covering the PC, and a favorite replaying
    # `own: false` would hand a PC back to Windows behind every window's back. The next
    # reconcile would undo it, but only after Windows had had its chance to install.
    "set_update_control",
})

# Remote view/control (roadmap #2). Like the session-control types these steer a live,
# one-shot session rather than carrying reusable work: the params hold a session id and
# short-lived, single-use TURN credentials, so a saved copy would point at a dead session.
# Not favoritable for the same reason. Issued by an operator's hand from the Remote tab,
# gated on the remote_control capability at the console session (see remote_web.py).
REMOTE_CONTROL_COMMANDS = frozenset({
    "start_remote_session",
    # Re-reports the machine's logon sessions and display outputs on its next heartbeat.
    # Cheap and read-only, but it belongs to the remote feature and its answer is only
    # meaningful to the Remote tab, so it is gated with the rest of it.
    "refresh_remote_inventory",
})

# Virtual display driver for headless machines (roadmap #2). A machine with no monitor has
# no display output, so Desktop Duplication has nothing to duplicate and the stream is a
# black screen -- an indirect display driver gives the desktop (and the logon screen)
# somewhere to be composited.
#
# install_ carries a SNAPSHOT of the payload pin (a sha256 + a hub URL) taken when the
# operator clicked, so like the deploy and remote types a saved favorite would pin a digest
# that may no longer be the current release. The other two carry only machine-independent
# settings, but they are kept together here because they share one capability gate and one
# audit story, and splitting them would invite issuing an uninstall through a channel that
# does not know what it is uninstalling.
VIRTUAL_DISPLAY_COMMANDS = frozenset({
    "install_virtual_display",
    "uninstall_virtual_display",
    "set_virtual_display_mode",
})

# BIOS/firmware management (roadmap #9).
#
# `refresh_bios_inventory` forces a re-read for the operator who is looking at the tab right
# now and does not want to wait for the next six-hourly scan. Machine-independent and
# empty-params, so unlike the remote and deploy types there is nothing stale a saved copy
# could carry -- it stays favoritable on purpose, because "re-read firmware on these twelve
# PCs" is exactly the shape a favorite is for.
#
# `set_bios_settings` carries only a CHANGE ID; the attribute list and any BIOS setup
# password are fetched from an authenticated agent endpoint at claim time (see
# bios.get_change_payload). That is the restore-plan precedent, and for the same two reasons:
# create_command audits params verbatim, so the password would otherwise sit in the audit log
# inside the database that is itself backed up.
FIRMWARE_COMMANDS = frozenset({
    "refresh_bios_inventory",
    "set_bios_settings",
})

# ...and the half of it that must NOT be favoritable. A change id names one machine's one
# pending set of attribute writes; replaying a saved copy would re-run a change that has
# already been applied, against a machine whose attribute names may not even match -- v1 maps
# no vendor vocabulary onto a common one, so a Dell's `WakeOnLan` means nothing on a Lenovo.
# `refresh_bios_inventory` stays favoritable; only this one is excluded.
UNSAVEABLE_FIRMWARE_COMMANDS = frozenset({
    "set_bios_settings",
})

# Wake-on-LAN (roadmap #10).
#
# `wake_machine` is the odd one in this whole taxonomy: it is the only command whose target
# machine is NOT the machine it is about. The hub issues it to an awake PEER on the sleeping
# machine's subnet, which sends the magic packet -- a hub-sent broadcast reaches the hub's
# own L2 segment and nothing else, which for a multi-site helpdesk is the wrong default (see
# wake.py). So its params name somebody ELSE's MAC and broadcast address, resolved by the
# scheduler from a NIC inventory at the moment it picked that relay.
#
# That is exactly why it is NOT favoritable. A saved copy would tell whichever machine the
# operator later picked to broadcast a MAC that is very likely on a different subnet
# entirely -- a packet that goes nowhere, reported as sent. The reusable thing here is "wake
# these PCs", which is a wake REQUEST, not a relay command, and the console offers that
# directly.
#
# `prepare_wake` is the remedy half, and it IS favoritable: it carries no machine-specific
# payload at all (it enables the NIC's own wake flags and turns Fast Startup off on whatever
# machine runs it), and "make these twelve PCs wakeable" is precisely the shape a favorite
# is for. Most of a WoL rollout is preconditions rather than code, so the fleet-wide verb is
# the one that matters.
WAKE_COMMANDS = frozenset({
    "wake_machine",
    "prepare_wake",
})

UNSAVEABLE_WAKE_COMMANDS = frozenset({
    "wake_machine",
})

# Network discovery (roadmap #18). One command, run by a machine that is already on the
# subnet in question -- the same peer-relay reasoning as `wake_machine`, because the hub is
# almost never on the network it is being asked about.
#
# **It is NOT favoritable, and for a sharper reason than `wake_machine`'s.** Its params
# carry a `scan_id`, which names one row that is already finished by the time anybody could
# replay it, so a saved copy would sweep and have nowhere to put the answer. But the subnet
# is the real objection: a saved "sweep 10.4.7.0/24" replayed against a machine at another
# site asks it to ARP a range it is not on, which returns nothing and reads as an empty
# network rather than as a question that could not be asked. discovery.request_scan refuses
# an off-segment subnet for exactly that reason, and a favorite would be a way around it.
DISCOVERY_COMMANDS = frozenset({
    "network_sweep",
})

UNSAVEABLE_DISCOVERY_COMMANDS = frozenset({
    "network_sweep",
})

# The machine Processes card -- the console's task manager (see processes.py).
#
# Both carry a PID, which is what makes them the least reusable params in this whole
# taxonomy: Windows recycles process ids within minutes, so yesterday's saved "end pid 4812"
# would end whatever inherited that id today. The name travels with the pid precisely so the
# agent can refuse that mismatch, and a favorite would be a stored invitation to test it.
# Neither is favoritable.
#
# Note what is NOT here: LISTING processes is not a command at all. The list rides the
# heartbeat while an operator has the card open (fleet_web's agent_heartbeat, gated on
# processes.is_watched), because a command per refresh would put a security-level audit row
# in the trail every few seconds for the crime of reading a list -- and that trail is never
# pruned, by design. Commands are for the two things that CHANGE the machine.
PROCESS_COMMANDS = frozenset({
    "kill_process",
    "restart_process",
})

# Messages to the person sitting at the PC (roadmap: rules engine).
#
# `show_message` is the only command in this whole catalog whose subject is a HUMAN rather
# than the machine. It puts a dialog on the logged-on user's desktop and reports back which
# button they pressed; the hub decides what that answer means (see rules.handle_message_result),
# which is why the agent is told button IDs and never button semantics -- changing what
# "Later" does must not require shipping a new agent.
#
# It IS favoritable, unlike most of the specialised sets above: its params carry no session
# id, no change id and no snapshot of anything that expires, and "send this notice to these
# twelve PCs" is precisely the shape a favorite is for. It is also deliberately NOT in
# fleet_web's refusal list -- an operator sending an ad-hoc notice by hand should not have to
# write a rule first.
USER_MESSAGE_COMMANDS = frozenset({
    "show_message",
})

# Probe collection for the rules engine: go and read one specific thing (a registry value, a
# file version, a WMI property) that no regular telemetry carries, and report it back.
#
# NOT favoritable, and not issuable by hand from /api/fleet/commands: its params are a
# snapshot of one probe definition and its answer is only meaningful when filed against that
# probe, so a hand-rolled copy would produce a value with nowhere to go. The probe scheduler
# is the only thing that should ever issue one.
PROBE_COMMANDS = frozenset({
    "collect_probe",
})

# Asking a device where it is (roadmap #23).
#
# **The only command type in this catalog gated on something other than ISSUE_COMMANDS**, and
# the only one refused outright by /api/fleet/commands for a reason that is not about its
# params. Every other refusal there is because a hand-rolled copy would carry a session id or a
# snapshot that has expired. This one is refused because the generic endpoint's gate is
# ISSUE_COMMANDS, and accepting a `locate_device` through it would hand location to everyone
# holding a reboot button -- silently, and past the capability that exists to stop exactly
# that. See permissions.LOCATE_DEVICE and location_web.py.
#
# NOT favoritable, for the same reason: a favorite is replayed through that endpoint.
#
# Its only param is a time budget (`timeout_seconds`, from location.default_timeout_seconds).
# WHICH provider to ask is deliberately not in it: the device is the only thing that knows what
# it actually has, and a hub that named a provider would be choosing on behalf of forty models
# it has never seen. The answer carries the provider that produced the fix and the accuracy it
# claims, so nothing has to be assumed at this end.
LOCATION_COMMANDS = frozenset({
    "locate_device",
})

# Locking a device's screen, and erasing it (roadmap #23 phase H).
#
# **Refused by /api/fleet/commands and not favoritable**, for the same reason `locate_device`
# is and with more at stake: that endpoint's gate is ISSUE_COMMANDS, and accepting a
# `wipe_device` through it would hand a factory reset to everyone holding a reboot button. See
# permissions.WIPE_DEVICE and wipe_web.py, which is the only door.
#
# The two are deliberately different in weight. `lock_device` locks the screen now; the person
# holding the phone unlocks it with their own PIN, and nothing is lost. `wipe_device` is a
# factory reset -- no undo, no dry run, and no partial version of itself -- which is why its
# route requires the machine's name typed out and writes an audit row before the command is
# created rather than after.
#
# `wipe_device`'s one param is `reset_protection`: whether to clear factory-reset protection as
# part of the erase. It is in the command rather than a hub setting because it is a decision
# about ONE device and its answer differs per device -- see wipe.py.
WIPE_COMMANDS = frozenset({
    "lock_device",
    "wipe_device",
})

# The remote file explorer (see files.py) -- browsing a machine's disk, moving files on it,
# and moving bytes between it and the operator's browser.
#
# Note what IS a command here, in contrast to the process card above: LISTING a directory is
# one. The argument that keeps process enumeration off this queue is that the console polls
# it every five seconds, so a security-level audit row per read would drown the trail that
# nothing prunes. Browsing is the opposite on both counts -- it is human-paced, one click and
# one listing with no poll behind it, and "who opened the payroll folder, and when" is
# precisely the question the trail should be able to answer.
#
# `list_directory` and the two transfer verbs carry a one-shot id (a request row, a transfer
# row) that the hub minted moments earlier, so a replayed copy answers into a row that is
# finished or gone.
FILE_COMMANDS = frozenset({
    "list_directory",
    "file_operation",
    "fetch_file",
    "push_file",
    "open_item",
    # The live folder copy between two PCs (folder_relay.py). A pair, one per end, and both
    # carry the relay's one-shot transfer id -- so, like the transfers above, they are only
    # ever queued by folder_relay_web.py's send route, which checks BOTH machines' scope.
    # Accepting them through /api/fleet/commands would skip the target's scope check.
    "stream_send",
    "stream_receive",
})

# Folder sizes (roadmap #27, see disk_usage.py). One command, and NOT a file command: it names
# no path and carries no one-shot id, it only moves the agent's daily scan clock forward. So
# it is free to be a favorite, a rule action ("when C: passes 90%, scan it"), or a raw command
# from the fleet channel -- none of the reasons FILE_COMMANDS are refused there apply. The
# console's button is disk_usage_web's /scan route; this set is what makes the type known.
DISK_USAGE_COMMANDS = frozenset({
    "scan_disk_usage",
})

ALL_COMMANDS = frozenset({
    "restart",
    "shutdown",
    "rename",
    "gpupdate",
    "install_app",
    "run_script",
    "install_driver",
    "update_bios",
}) | (SESSION_CONTROL_COMMANDS | SCHEDULED_COMMANDS | REMOTE_CONTROL_COMMANDS
      | VIRTUAL_DISPLAY_COMMANDS | FIRMWARE_COMMANDS | WAKE_COMMANDS
      | PROCESS_COMMANDS | USER_MESSAGE_COMMANDS | PROBE_COMMANDS
      | FILE_COMMANDS | LOCATION_COMMANDS | WIPE_COMMANDS
      | DISCOVERY_COMMANDS | DISK_USAGE_COMMANDS)

# ================================
# COMMAND PARAMETERS
# ================================
# What each command type actually takes. Until this existed the agent executors were the ONLY
# description of a command's parameters anywhere -- create_command checks that params is a
# dict and nothing more -- so the console could only offer a command it had been taught about
# by hand, in JavaScript. It had been taught seven of them, with no parameter editor at all,
# which is why picking `run_script` from a rule queued a command the agent rejected for having
# no script.
#
# The executors remain the authority on BEHAVIOUR; this is that contract restated where the
# hub can check it and the console can render it. Each entry cites the executor it mirrors, so
# the two can be diffed by eye when one changes.
#
# Deliberately NOT enforced inside create_command(): an operator driving the fleet API by hand
# is not the audience, the agent validates its own params anyway, and a hub-side schema that
# refused a command a NEWER agent understands would be the worst kind of drift. It is enforced
# where a human is choosing from a list -- rules._validate_action -- and served to the console
# so that list can be generated rather than typed.

Param = namedtuple("Param", [
    "name",       # the key in the command's params dict
    "kind",       # "int" | "bool" | "str" | "text" | "enum"
    "default",    # applied when the key is absent; None means "omit it entirely"
    "minimum",    # numeric bounds, None for non-numeric kinds
    "maximum",
    "choices",    # for "enum"
    "required",   # refuse the command if this is missing or blank
    "max_chars",  # for "str"/"text"
])


def _p(name, kind, default=None, *, minimum=None, maximum=None, choices=None,
       required=False, max_chars=None):
    return Param(name, kind, default, minimum, maximum, choices, required, max_chars)


# Matches packages.MAX_SCRIPT_CHARS rather than inventing a second ceiling for the same thing.
MAX_SCRIPT_CHARS = 10000

# Bounds are the executors' own clamps, restated so an operator is told "1 to 86400" while
# typing rather than having the value silently clamped later on the machine.
COMMAND_PARAMS = {
    # LowRiskExecutors.cs RestartExecutor/ShutdownExecutor: GetInt("delay_seconds", 60) and
    # GetBool("force"), where force adds /f -- see the agent 3.31.0 release note.
    "restart": (_p("delay_seconds", "int", 60, minimum=0, maximum=86400),
                _p("force", "bool", False)),
    "shutdown": (_p("delay_seconds", "int", 60, minimum=0, maximum=86400),
                 _p("force", "bool", False)),
    # RunScriptExecutor.cs:28-34. The timeout bounds are its own Math.Clamp(1, 24h).
    #
    # **The shell enum names four interpreters because the fleet now has two kinds of
    # machine.** It used to be ("powershell", "cmd"), which was true while every machine that
    # could receive a run_script was Windows. A Linux box has neither, so the agent-linux
    # RunScriptExecutor treats a Windows shell name as "the operator took the default", runs
    # the script under bash/sh and says so in the first line of the result -- refusing would
    # make run_script permanently unusable there, since this list is what the console offers
    # and nothing in it existed on the machine. That substitution stays (an old rule, or an
    # operator who never changed the default, still has to work); what these two add is the
    # ability to SAY bash, which a rule action could not express at all before -- rules
    # ._validate_action reads exactly this tuple and refused the value. Roadmap #22.
    #
    # The default stays "powershell": the fleet is overwhelmingly Windows, and a default
    # nothing there understands would be the same bug pointed the other way.
    "run_script": (_p("script", "text", required=True, max_chars=MAX_SCRIPT_CHARS),
                   _p("shell", "enum", "powershell",
                      choices=("powershell", "cmd", "bash", "sh")),
                   _p("timeout_seconds", "int", 600, minimum=1, maximum=86400)),
    # LowRiskExecutors.cs InstallAppExecutor: a winget id OR an msi path, tried in that order.
    "install_app": (_p("id", "str", max_chars=200),
                    _p("msi_path", "str", max_chars=400)),
    # Bios/UpdateBiosExecutor.cs: the id of a firmware update row on the hub.
    "update_bios": (_p("update_id", "str", required=True, max_chars=64),),
    "rename": (_p("new_name", "str", required=True, max_chars=63),),
    # No parameters at all. Empty tuples on purpose: "this command takes nothing" and "nobody
    # has described this command yet" are different facts, and only the first should render as
    # a command with no fields -- see command_param_schema.
    # Policy/WipeDeviceExecutor.cs. Described here even though this command can never be
    # chosen from a list -- rules._validate_action reads this table, and an entry that is
    # ABSENT reads as "nobody has described this yet" rather than as "this is not yours to
    # queue". The refusals that actually stop it are in _validate_favorite and in
    # /api/fleet/commands; this is what stops a rule quietly inventing its own params.
    "wipe_device": (_p("reset_protection", "bool", True),),
    "lock_device": (),
    "gpupdate": (),
    "prepare_wake": (),
    # Network/NetworkSweepExecutor.cs: the scan row to report against, and the subnet to
    # sweep. Both are resolved hub-side -- the subnet is one the machine has already told
    # the hub it is on, never a range an operator typed (see discovery.request_scan).
    "network_sweep": (_p("scan_id", "str", required=True, max_chars=64),
                      _p("subnet", "str", required=True, max_chars=64)),
    "refresh_bios_inventory": (),
    "uninstall_virtual_display": (),
    "set_virtual_display_mode": (),
}

# Commands where exactly one of a group of params must be supplied. A separate table rather
# than a flag on Param, because the constraint is about the SET; one general constraint
# expression would be a language nobody asked for.
COMMAND_ONE_OF = {
    "install_app": ("id", "msi_path"),
}

# Types the hub will queue and an agent will always refuse. `install_driver` is registered as
# `new StubExecutor("install_driver")` (agent Program.cs) and answers "install_driver is not
# implemented yet". It is offered to the console marked unavailable, WITH that reason, rather
# than quietly omitted: a command that vanishes from a list raises a support question, one
# that is greyed out with a reason answers it.
COMMAND_UNAVAILABLE = {
    "install_driver": "the agent has no implementation for this command yet",
}

_TRUE_TEXT = {"1", "true", "yes", "on"}
_FALSE_TEXT = {"0", "false", "no", "off"}


def command_param_schema(command_type):
    """The declared params for a command type, or None if the type is undescribed.

    None and () mean different things -- see the comment on the no-parameter entries above --
    so callers must not conflate them.
    """
    return COMMAND_PARAMS.get(command_type)


def validate_command_params(command_type, params):
    """Coerce and bounds-check one command's params. Returns (error, cleaned).

    Sloppy JSON types are coerced rather than refused, exactly as settings.coerce_and_validate
    does and for the same reason: "60" from a form field is the number the operator typed, and
    telling them otherwise is a transport detail leaking into their face.

    A command with no declared schema passes through untouched. That is the honest answer for
    a type this table has not described yet; refusing it would make adding a command to the
    agent a breaking change for the hub.
    """
    schema = command_param_schema(command_type)
    if schema is None:
        return None, dict(params or {})
    if params is None:
        params = {}
    if not isinstance(params, dict):
        return "command params must be an object", None

    declared = {param.name: param for param in schema}
    unknown = sorted(set(params) - set(declared))
    if unknown:
        return f"'{command_type}' takes no parameter named '{unknown[0]}'", None

    cleaned = {}
    for param in schema:
        raw = params.get(param.name)
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            if param.required:
                return f"'{command_type}' needs {param.name}", None
            # Defaults are NOT written into the stored params. Two reasons, both load-bearing:
            # the AGENT's default stays the single source of truth (baking delay_seconds=60
            # into two hundred saved rules would freeze a value the agent is still free to
            # change), and it preserves the property that opening a rule and saving it again
            # does not alter what was stored. `default` is carried in the catalog so the
            # console can show it as a placeholder, which is where a default belongs.
            continue

        if param.kind == "bool":
            if isinstance(raw, bool):
                cleaned[param.name] = raw
            else:
                text = str(raw).strip().lower()
                if text in _TRUE_TEXT:
                    cleaned[param.name] = True
                elif text in _FALSE_TEXT:
                    cleaned[param.name] = False
                else:
                    return f"{param.name} must be true or false", None

        elif param.kind == "int":
            try:
                value = int(raw)
            except (TypeError, ValueError):
                return f"{param.name} must be a whole number", None
            if param.minimum is not None and value < param.minimum:
                return f"{param.name} must be at least {param.minimum}", None
            if param.maximum is not None and value > param.maximum:
                return f"{param.name} must be at most {param.maximum}", None
            cleaned[param.name] = value

        elif param.kind == "enum":
            text = str(raw).strip()
            if param.choices and text not in param.choices:
                return f"{param.name} must be one of {', '.join(param.choices)}", None
            cleaned[param.name] = text

        else:
            # "str" and "text" differ only in how the console renders them -- one line versus
            # a textarea -- so a script keeps its leading whitespace and a name does not.
            text = str(raw).strip() if param.kind == "str" else str(raw)
            if param.max_chars and len(text) > param.max_chars:
                return f"{param.name} must be {param.max_chars} characters or fewer", None
            cleaned[param.name] = text

    one_of = COMMAND_ONE_OF.get(command_type)
    if one_of and not any(cleaned.get(name) for name in one_of):
        return f"'{command_type}' needs one of: {', '.join(one_of)}", None

    return None, cleaned


# Command lifecycle states.
STATUS_PENDING = "pending"    # queued, not yet handed to an agent
STATUS_CLAIMED = "claimed"    # delivered to the agent, awaiting a result
STATUS_DONE = "done"          # agent reported success
STATUS_FAILED = "failed"      # agent reported failure
STATUS_EXPIRED = "expired"    # TTL elapsed before an agent claimed it

DEFAULT_COMMAND_TTL_SECONDS = 15 * 60
# A machine is "online" if we've heard from it within this window. Heartbeats and
# ordinary temp reports both refresh last_seen, so this is really "seconds since
# any contact". Kept a bit above the agent's report cadence so a single missed
# report doesn't flap the status.
DEFAULT_OFFLINE_AFTER_SECONDS = 90


# ================================
# AUDIT LEVELS
# ================================
# Every audit row carries a level, and the level decides who may READ it: the Audit Log tab
# shows info + notice to anyone with `view_audit_log`, and security rows only to holders of
# `view_security_audit` as well (permissions.py). The split is about sensitivity of the
# RECORD, not about how much the action matters -- a failed hub backup is operationally
# louder than a permission-group edit, but only one of them tells you how to attack the hub.
LEVEL_INFO = "info"          # routine bookkeeping, mostly written by agents or the hub itself
LEVEL_NOTICE = "notice"      # an operator changed fleet state or configuration
LEVEL_SECURITY = "security"  # identity, authorization, secrets, code execution, remote access
AUDIT_LEVELS = (LEVEL_INFO, LEVEL_NOTICE, LEVEL_SECURITY)

# Fail CLOSED. An action added later without a mapping, or a caller passing something
# unrecognised, is treated as security-sensitive: briefly invisible to ordinary auditors is
# a much cheaper mistake than silently exposing the next backup-key operation to everyone.
DEFAULT_AUDIT_LEVEL = LEVEL_SECURITY

# The level for every action string the hub writes today. Call sites pass `level=`
# explicitly; this is the fallback that makes a levelless row impossible, and the map the
# one-time backfill of pre-level history is derived from -- so it must stay complete.
ACTION_LEVELS = {
    # -- security: grants or reveals credentials, runs code as SYSTEM, opens a session,
    # or changes who can do any of that.
    "enroll": LEVEL_SECURITY,
    "revoke_agent": LEVEL_SECURITY,
    # An enrolled agent reporting under a new hostname (roadmap #29). The credential's
    # identity moved, which is the same class of event as minting it.
    "agent.rename": LEVEL_SECURITY,
    # Deleting a machine with "uninstall the agent" ticked (roadmap #30): the hub will tell
    # that PC to remove its own agent, which is a remote action on a machine like any command.
    "agent.decommission": LEVEL_SECURITY,
    # Onboarding codes (roadmap #29). A code is a one-time right to mint an agent
    # credential, so creating, spending and revoking one sit with `enroll` itself.
    "onboarding.create": LEVEL_SECURITY,
    "onboarding.redeem": LEVEL_SECURITY,
    "onboarding.revoke": LEVEL_SECURITY,
    "issue_command": LEVEL_SECURITY,
    # Saving a script IS writing code that runs as SYSTEM on every machine a rule targets,
    # so it belongs with issue_command rather than with the rule edits it enables. Note that
    # a script is read afresh on every fire: editing one changes what existing rules do
    # WITHOUT touching those rules, which makes this row the only record that it happened.
    "save_script": LEVEL_SECURITY,
    "delete_script": LEVEL_SECURITY,
    # Device tokens (roadmap #11): the native client's credential. Pairing MINTS a
    # long-lived bearer credential that leaves the hub on somebody's laptop, which is the
    # same class of event as enrolling an agent. `device.first_use` is separate because
    # the gap between minting and collection is exactly where a leaked pairing code would
    # show up -- a mint with no matching first use, or a first use from a device nobody
    # paired, is the signal, and neither is visible if the two share one row.
    "device.pair": LEVEL_SECURITY,
    "device.first_use": LEVEL_SECURITY,
    "device.revoke": LEVEL_SECURITY,
    # Cross-hub sharing (roadmap #15). Every row here is security-level, including the two
    # that look like bookkeeping: `share.pair_offer` is a code that becomes another hub's
    # credential, and `share.link_add` is this hub deciding to send one somewhere. The
    # split between `share.peer_paired` and `share.peer_first_use` is apitokens' split and
    # exists for the same reason -- a pairing with no matching first use, or a first use
    # nobody paired, is the signal that a code leaked in transit, and neither is visible if
    # the two share one row.
    #
    # `share.create` / `.update` / `.revoke` are written by the OWNING hub and are the
    # authoritative trail: they name the machine as target, with the peer in details. The
    # link rows are written by the BORROWING hub about itself. A borrowed action appears in
    # both trails, and hub A's is the one that decides what happened.
    "share.pair_offer": LEVEL_SECURITY,
    "share.peer_paired": LEVEL_SECURITY,
    "share.peer_first_use": LEVEL_SECURITY,
    "share.peer_revoke": LEVEL_SECURITY,
    "share.create": LEVEL_SECURITY,
    "share.update": LEVEL_SECURITY,
    "share.revoke": LEVEL_SECURITY,
    "share.action": LEVEL_SECURITY,
    "share.link_add": LEVEL_SECURITY,
    "share.link_remove": LEVEL_SECURITY,
    "share.borrowed_action": LEVEL_SECURITY,
    "create_deployment": LEVEL_SECURITY,
    "retry_deployment": LEVEL_SECURITY,
    # Patch runs (roadmap #14), at the same level as a deployment and for the same reason:
    # both end with code running as SYSTEM on machines an operator picked. A patch run
    # additionally RESTARTS those machines, and an emergency one does it outside every
    # agreed maintenance window -- so the row that says who started it belongs where a
    # security auditor is already looking, not in the operational stream. The `emergency`
    # flag rides in details rather than splitting this into two actions: it is a property
    # of the run, and an auditor filtering for "who rebooted the fleet on Tuesday" wants
    # both kinds in one place.
    "create_patch_run": LEVEL_SECURITY,
    "retry_patch_run": LEVEL_SECURITY,
    "machine.update_channel": LEVEL_SECURITY,
    "remote_session_start": LEVEL_SECURITY,
    "remote_session_end": LEVEL_SECURITY,
    # A session switched onto the hub relay (remote_relay.py): from that point the hub carries
    # the picture in the clear rather than as SRTP it cannot read, so the switch is recorded
    # beside the start and end of the session it happened to.
    "remote_session_relay": LEVEL_SECURITY,
    # Session recordings (recordings.py, roadmap #19). Every step is security level: a
    # recording is a copy of somebody's screen, and the owner's decision is that who recorded
    # which PC, why, for how long, and who was later shown or handed the video are all on the
    # record.
    "recording_start": LEVEL_SECURITY,
    "recording_end": LEVEL_SECURITY,
    "recording_extend": LEVEL_SECURITY,
    "recording_share": LEVEL_SECURITY,
    "recording_download": LEVEL_SECURITY,
    "recording_view": LEVEL_SECURITY,
    "recording_delete": LEVEL_SECURITY,
    "remote_turn_secret_set": LEVEL_SECURITY,
    # The provided-relay credentials (remote_web.py): a pasted iceServers block and a Cloudflare
    # TURN key. Same level as the secret beside them -- each is a credential every remote
    # session is handed or minted from.
    "remote_ice_servers_set": LEVEL_SECURITY,
    "remote_cloudflare_turn_set": LEVEL_SECURITY,
    # Installing the virtual display puts a third-party driver into the DriverStore and its
    # publisher into this machine's certificate store. That is an expansion of what the
    # machine trusts, so it is recorded at the same level as running code as SYSTEM.
    "virtual_display_install": LEVEL_SECURITY,
    "virtual_display_uninstall": LEVEL_SECURITY,
    "virtual_display_payload_set": LEVEL_SECURITY,
    # Firmware. Recorded SEPARATELY from the `issue_command` row the same request writes,
    # because that one audits params verbatim and the params are just a change id -- the
    # attribute names and values an operator actually chose would appear nowhere. The BIOS
    # setup password is deliberately not part of either row; it never travels in params.
    "bios_settings_change": LEVEL_SECURITY,
    "bios_password_set": LEVEL_SECURITY,
    "bios_password_clear": LEVEL_SECURITY,
    # BitLocker recovery keys (roadmap #19). The read is the row that matters: escrow is only
    # worth having if taking a key back out of this hub leaves a record naming who did it and
    # which protector they asked for. The escrow write is recorded at the same level because
    # it is the moment a secret entered the hub, and the two together are the custody chain.
    "bitlocker_key_read": LEVEL_SECURITY,
    "bitlocker_key_escrow": LEVEL_SECURITY,
    # An existing escrow blob this hub cannot decrypt -- the master key changed underneath it.
    # Security level rather than notice: it means every recovery key stored before that change
    # is currently unreadable, which is the same class of event as losing a credential.
    "bitlocker_escrow_unreadable": LEVEL_SECURITY,
    "bitlocker_escrow_move_failed": LEVEL_SECURITY,
    "backup_key_create": LEVEL_SECURITY,
    "backup_key_reveal": LEVEL_SECURITY,
    "backup_key_escrowed": LEVEL_SECURITY,
    "backup_restore_start": LEVEL_SECURITY,
    "permission_group.create": LEVEL_SECURITY,
    "permission_group.update": LEVEL_SECURITY,
    "permission_group.delete": LEVEL_SECURITY,
    # Settings are security-level because hub.auto_update decides whether this hub pulls
    # and runs new code, and the retention keys decide how much history survives.
    "settings.update": LEVEL_SECURITY,
    "settings.reset": LEVEL_SECURITY,
    # -- notice: an operator changed fleet state or configuration.
    # A machine offering more protectors than the hub will hold. Notice rather than security:
    # nothing was revealed and nothing was lost, but the NEW key was refused, and a refusal
    # nobody ever reads is how a machine ends up with no escrowed key while looking fine.
    "bitlocker_escrow_full": LEVEL_NOTICE,
    # Changing modes only reconfigures an already-trusted driver; it grants nothing new.
    "virtual_display_mode": LEVEL_NOTICE,
    # The BORROWING hub noticing that a peer's catalogue changed -- a machine appeared or
    # stopped being lent. Notice rather than security, unlike the `share.*` rows above:
    # this hub did not grant or revoke anything, it observed that somebody else did, and the
    # authoritative security row is in the owning hub's trail. It exists so a machine
    # vanishing from this console has a reason an operator can find.
    "share.catalogue_change": LEVEL_NOTICE,
    "machine.merge": LEVEL_NOTICE,
    "machine.delete": LEVEL_NOTICE,
    "machine.primary_sensor": LEVEL_NOTICE,
    # Pinning a machine to a release channel (roadmap #21) is SECURITY, unlike the sensor pin
    # above: it decides which signed build runs as SYSTEM on that PC, which is the same class
    # of event as issue_command or create_deployment. Not in the notice block for that reason.
    "alert.dismiss": LEVEL_NOTICE,
    # The user directory is a profile list, not access -- permission groups grant that.
    "user.create": LEVEL_NOTICE,
    "user.update": LEVEL_NOTICE,
    "user.delete": LEVEL_NOTICE,
    "create_package": LEVEL_NOTICE,
    "update_package": LEVEL_NOTICE,
    "delete_package": LEVEL_NOTICE,
    "upload_package_file": LEVEL_NOTICE,
    # The deploy.* settings from the Packages page (hub 1.194.0). Notice, not the security
    # level settings.update carries: these four keys cannot turn on code execution or
    # delete history, which is what earns that one its level.
    "deploy_settings_update": LEVEL_NOTICE,
    "deploy_settings_reset": LEVEL_NOTICE,
    "cancel_deployment": LEVEL_NOTICE,
    # Cancelling and the approval/window edits are operational: none of them makes anything
    # new run. An approval DECIDES what a later run may install, which is why it is recorded
    # at all -- the run itself carries the security-level row.
    "cancel_patch_run": LEVEL_NOTICE,
    "set_patch_approval": LEVEL_NOTICE,
    "clear_patch_approval": LEVEL_NOTICE,
    "create_maintenance_window": LEVEL_NOTICE,
    "update_maintenance_window": LEVEL_NOTICE,
    "delete_maintenance_window": LEVEL_NOTICE,
    "backup_destination_create": LEVEL_NOTICE,
    "backup_destination_update": LEVEL_NOTICE,
    "backup_destination_delete": LEVEL_NOTICE,
    "backup_destination_test": LEVEL_NOTICE,
    "backup_machine_config": LEVEL_NOTICE,
    "backup_schedule_update": LEVEL_NOTICE,
    "backup_files_run": LEVEL_NOTICE,
    "backup_files_run_fleet": LEVEL_NOTICE,
    "backup_files_cancel": LEVEL_NOTICE,
    "backup_files_cancel_fleet": LEVEL_NOTICE,
    # A rule's follow-up that did NOT run -- most often because the fleet-wide command switch
    # is off, or because a variable the command needed was unresolvable on that machine.
    # Operational rather than security-sensitive: nothing happened, and the point of the row is
    # that a person pressed "Yes" and should be able to find out why nothing did.
    "rule_followup_skipped": LEVEL_NOTICE,
    # Wake-on-LAN (roadmap #10). Recorded SEPARATELY from the `issue_command` row the same
    # request eventually writes, because that row names the RELAY -- the awake peer that
    # sends the packet -- and an auditor reading "issued wake_machine to PC-3" would have to
    # decode its params to discover PC-14 was the machine being woken. This row names the
    # target. Notice rather than security: waking a PC is strictly less dangerous than the
    # shutdown the same capability already covers.
    "wake_request": LEVEL_NOTICE,
    "wake_request_fleet": LEVEL_NOTICE,
    "wake_cancel": LEVEL_NOTICE,
    # -- info: routine bookkeeping, the consequence of something already audited above.
    "claim_commands": LEVEL_INFO,
    "complete_command": LEVEL_INFO,
    "cancel_command": LEVEL_INFO,
    "create_favorite": LEVEL_INFO,
    "update_favorite": LEVEL_INFO,
    "delete_favorite": LEVEL_INFO,
    "backup_files": LEVEL_INFO,
    "backup_files_discard": LEVEL_INFO,
    "backup_hub_db": LEVEL_INFO,
    "backup_hub_db_failed": LEVEL_INFO,
    "backup_restore": LEVEL_INFO,
    "backup_restore_failed": LEVEL_INFO,
    # The console assistant (roadmap #26). A CONFIRMED action is security-level whatever it
    # was: the row exists to answer "did a person press the button that ran this", which is
    # the question an auditor has about anything a model proposed. The route the action ran
    # writes its own row too (issue_command, wipe_device ...), so this one does not have to
    # carry the detail. A low-risk tool the assistant ran by itself is notice, the level of
    # the operator change it stands in for; a declined action is notice because nothing ran.
    "assistant.action_confirmed": LEVEL_SECURITY,
    # Hub 1.135.5: an action that ran WITHOUT a click (Auto said routine, or Bypass), and the
    # operator's choice of mode that allowed it. Both security: together they answer "who let
    # the model act unasked, on what, and why did it think that was fine".
    "assistant.action_auto": LEVEL_SECURITY,
    "assistant.mode_changed": LEVEL_SECURITY,
    "assistant.action_rejected": LEVEL_NOTICE,
    "assistant.tool": LEVEL_NOTICE,
    # Package building (webfetch.py). A page read is info: the hub fetched public text and
    # nothing changed. A download is notice, the level of upload_package_file -- bytes that
    # could become a package arrived, and the URL they came from is the thing worth finding
    # later. Promoting one into the store is the same event as an upload; discarding is info.
    "webfetch.read": LEVEL_INFO,
    "webfetch.download": LEVEL_NOTICE,
    "webfetch.promote": LEVEL_NOTICE,
    "webfetch.discard": LEVEL_INFO,
}


# ================================
# DB SETUP
# ================================
def get_conn(db_path):
    conn = sqlite3.connect(db_path, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_fleet_db(db_path):
    """Create the fleet tables if absent. Idempotent -- safe to call next to
    app.init_db() on every hub start.

    It also creates the capability table, which belongs to another module and is created
    again from app.py. That is deliberate rather than sloppy: `create_command` reads it on
    every call now (roadmap #23), so a database with a command queue and no capability table
    is a database where queueing a command raises `no such table` -- and the failure would
    appear in whichever scheduler ran first, naming a module the reader has no reason to
    connect to it. A table this function guarantees cannot be missed by a caller that
    initialises the fleet and nothing else.
    """
    capabilities.init_capabilities_db(db_path)
    with get_conn(db_path) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS agents (
                agent_id     TEXT PRIMARY KEY,
                machine      TEXT NOT NULL,
                token_hash   TEXT NOT NULL,
                enrolled_at  INTEGER NOT NULL,
                last_seen    INTEGER,
                revoked      INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        # One machine can re-enroll (reinstall) and supersede its old agent row;
        # we look agents up by agent_id, but also want fast machine lookups.
        conn.execute("CREATE INDEX IF NOT EXISTS idx_agents_machine ON agents(machine)")
        # `last_auth`: when this row's token last actually authenticated. Written ONLY by
        # authenticate_agent, which is the point -- `last_seen` cannot answer "was this
        # credential ever used?", because touch_last_seen bumps every non-revoked row for a
        # machine on each unauthenticated /api/report. See prune_unauthenticated_enrollments.
        #
        # Backfill on migration is deliberately generous: a pre-existing row whose last_seen
        # ever moved past enrolled_at is assumed to have authenticated, since the two causes
        # cannot be told apart after the fact. That errs toward KEEPING a row -- a missed
        # orphan is a few bytes; a wrongly deleted live credential is a forced re-enroll.
        agent_columns = {r["name"] for r in conn.execute("PRAGMA table_info(agents)")}
        if "last_auth" not in agent_columns:
            conn.execute("ALTER TABLE agents ADD COLUMN last_auth INTEGER")
            conn.execute(
                "UPDATE agents SET last_auth = last_seen "
                "WHERE last_seen IS NOT NULL AND last_seen > enrolled_at"
            )
        # `last_report_auth`: when this row's token last signed a /api/report. Separate from
        # last_auth on purpose -- a heartbeat proves the agent holds its token, but NOT that it
        # is a build which signs its telemetry. The latch in `report_latched` asks the second
        # question: once a machine has proven it signs, an unsigned report under its name can
        # only be somebody else. No backfill: before this column existed nothing signed.
        if "last_report_auth" not in agent_columns:
            conn.execute("ALTER TABLE agents ADD COLUMN last_report_auth INTEGER")
        # Agents whose machine an operator deleted WITH "uninstall the agent" (roadmap #30).
        # A row here outlives the agents row it was copied from, on purpose: the machine may
        # be off for weeks, and the only way to tell it to uninstall is to still recognise its
        # token whenever it next calls. token_hash, never the token, the same as `agents`.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS decommissioned_agents (
                agent_id          TEXT PRIMARY KEY,
                machine           TEXT NOT NULL,
                token_hash        TEXT NOT NULL,
                decommissioned_at INTEGER NOT NULL,
                actor             TEXT NOT NULL DEFAULT 'unknown',
                last_told_at      INTEGER
            )
        """)
        # NOTE: databases created before command signing was removed also carry
        # `requires_signature INTEGER NOT NULL DEFAULT 0` and `signature TEXT`
        # here. They are deliberately left in place rather than migrated away:
        # the former has a DEFAULT and the latter is nullable, so the INSERT below
        # (which names its columns) works unchanged against both an old table and
        # a fresh one, and nothing reads them any more. Do NOT re-add them, and do
        # NOT reference them in a SELECT -- a fresh DB has no such columns.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS commands (
                id                TEXT PRIMARY KEY,
                machine           TEXT NOT NULL,
                type              TEXT NOT NULL,
                params_json       TEXT NOT NULL,
                issued_by         TEXT NOT NULL,
                created_at        INTEGER NOT NULL,
                expires_at        INTEGER NOT NULL,
                status            TEXT NOT NULL,
                claimed_at        INTEGER,
                claimed_by        TEXT
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_commands_machine_status "
            "ON commands(machine, status)"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS command_results (
                command_id   TEXT PRIMARY KEY,
                agent_id     TEXT NOT NULL,
                success      INTEGER NOT NULL,
                output       TEXT,
                completed_at INTEGER NOT NULL
            )
            """
        )
        # `cwd`: the working directory the agent's persistent shell was left in after a
        # run_script submission, so the terminal can render a real prompt (PS C:\foo>).
        # Added after command_results shipped, so migrate an existing table in place with
        # the PRAGMA-guard idiom used elsewhere (app.py). Nullable -- other command types
        # and pre-3.2 agents simply don't report one.
        result_columns = {r["name"] for r in conn.execute("PRAGMA table_info(command_results)")}
        if "cwd" not in result_columns:
            conn.execute("ALTER TABLE command_results ADD COLUMN cwd TEXT")
        # Live output, streamed by the agent while a command runs, so the console
        # terminal can show progress instead of a spinner. This is SCROLLBACK, not the
        # record: command_results.output remains the durable, complete copy that the
        # agent posts on completion, and these rows are pruned on a short horizon (see
        # prune_command_output).
        #
        # `seq` is a per-command counter owned by the agent. PRIMARY KEY (command_id,
        # seq) + INSERT OR IGNORE makes a retried POST a free no-op -- which is why the
        # agent must retry the SAME seq rather than allocating a new one. stdout and
        # stderr are deliberately not distinguished: ProcessRunner already merges them
        # into one buffer and the terminal renders them identically.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS command_output_chunks (
                command_id  TEXT NOT NULL,
                seq         INTEGER NOT NULL,
                chunk       TEXT NOT NULL,
                received_at INTEGER NOT NULL,
                PRIMARY KEY (command_id, seq)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_output_chunks_cmd "
            "ON command_output_chunks(command_id, seq)"
        )
        # Saved commands/scripts, per operator. Not machine-scoped: a favorite is a
        # reusable template ("fix the print spooler"), and scoping it to one machine
        # would defeat the point. `shared` opts a favorite into the whole team's list --
        # private by default, because a half-finished script shouldn't be fleet-visible
        # the moment it's saved.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS fleet_favorites (
                id           TEXT PRIMARY KEY,
                owner_email  TEXT NOT NULL,
                name         TEXT NOT NULL,
                command_type TEXT NOT NULL,
                params_json  TEXT NOT NULL,
                shared       INTEGER NOT NULL DEFAULT 0,
                created_at   INTEGER NOT NULL,
                updated_at   INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_favorites_owner ON fleet_favorites(owner_email)"
        )
        # Unique per OWNER, not globally: two operators may each keep their own
        # "Fix printer spooler" without colliding.
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_favorites_owner_name "
            "ON fleet_favorites(owner_email, name)"
        )
        # Append-only audit trail: every command issued/claimed/completed and every
        # enrollment. This is the record you reach for after "who restarted prod?".
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ts          INTEGER NOT NULL,
                actor       TEXT NOT NULL,
                action      TEXT NOT NULL,
                target      TEXT,
                detail_json TEXT
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts)")
        # `level` decides who may READ the row (see AUDIT_LEVELS). Nullable rather than
        # NOT NULL DEFAULT: a default would stamp every historic row with one level and
        # make it indistinguishable from a real classification. Readers COALESCE NULL to
        # the fail-closed default, so an unlevelled row is hidden, never leaked.
        audit_columns = {row["name"] for row in conn.execute("PRAGMA table_info(audit_log)")}
        if "level" not in audit_columns:
            conn.execute("ALTER TABLE audit_log ADD COLUMN level TEXT")
        # One-time backfill of history, from the same map new writes fall back to. Guarded
        # by a cheap EXISTS so a hub with a large audit_log doesn't rescan it every boot.
        if conn.execute("SELECT 1 FROM audit_log WHERE level IS NULL LIMIT 1").fetchone():
            for action, level in ACTION_LEVELS.items():
                conn.execute("UPDATE audit_log SET level=? WHERE level IS NULL AND action=?",
                             (level, action))
            conn.execute("UPDATE audit_log SET level=? WHERE level IS NULL",
                         (DEFAULT_AUDIT_LEVEL,))
        # (ts, id) is scanned in reverse to satisfy both "ORDER BY ts DESC, id DESC" and
        # the keyset cursor without a sort; the other two serve the actor filter and the
        # level perimeter, which is the predicate that rejects the most rows for an
        # operator without the security capability.
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_ts_id ON audit_log(ts, id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_actor_ts ON audit_log(actor, ts)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_level_ts ON audit_log(level, ts)")
        # One-off scrub of the TURN credentials pre-1.176.0 hubs wrote into issue_command rows
        # (issue #199). Its own savepoint and a swallowed error, because a hub that cannot
        # boot over a scrub is worse than one that still holds the rows -- read-time redaction
        # (redact_audit_detail) keeps them off the console either way.
        try:
            conn.execute("SAVEPOINT scrub_ice")
            scrubbed = scrub_audit_ice_credentials(conn)
            conn.execute("RELEASE scrub_ice")
            if scrubbed:
                print(f"[audit] Removed TURN credentials from {scrubbed} issue_command row(s) "
                      f"(issue #199)")
        except sqlite3.Error as e:
            try:
                conn.execute("ROLLBACK TO scrub_ice")
                conn.execute("RELEASE scrub_ice")
            except sqlite3.Error:
                pass
            print(f"[audit] TURN credential scrub skipped: {e}")


def _normalize_level(level, action):
    """The level to store: what the caller asked for, else what the action maps to.

    Never returns None or an unknown value -- a levelless row would be unreadable by
    everyone (readers COALESCE to security) or, worse, readable by the wrong people.
    """
    text = str(level or "").strip().lower()
    if text in AUDIT_LEVELS:
        return text
    return ACTION_LEVELS.get(str(action), DEFAULT_AUDIT_LEVEL)


#: Called with the stored level after every audit row is committed, so the open Audit Log
#: pages re-read (app.py points it at the change notifier). A hook rather than an import:
#: this module stays Flask-free and socket-free, and with nothing set -- a test, a script --
#: auditing simply notifies nobody. Rejected: marking `audit` from the after-request hook,
#: which misses every row a background writer adds (schedulers, sweeps, the rule
#: evaluator) -- the page would look live and skip exactly those lines.
_audit_listener = None


def set_audit_listener(listener):
    """Install the callable told `listener(level)` about each new audit row (None to clear)."""
    global _audit_listener
    _audit_listener = listener


def audit(db_path, actor, action, target=None, detail=None, level=None):
    """Record one line in the append-only audit trail. Never raises on a bad
    detail payload -- auditing must not be able to break the action it records.

    `level` is one of AUDIT_LEVELS and decides who can read the row back; omit it and
    ACTION_LEVELS decides, so adding an audit call can never produce an unclassified row.
    """
    try:
        detail_json = json.dumps(detail, sort_keys=True) if detail is not None else None
    except (TypeError, ValueError):
        detail_json = json.dumps({"_unserializable": str(detail)})
    stored_level = _normalize_level(level, action)
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO audit_log(ts, actor, action, target, detail_json, level) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (int(time.time()), str(actor), str(action), target, detail_json, stored_level),
        )
    # After the commit, so a page that re-reads on the notice finds the row. Swallowed for
    # the same reason as a bad payload: a notice must not be able to fail the action.
    listener = _audit_listener
    if listener is not None:
        try:
            listener(stored_level)
        except Exception as e:
            print(f"[audit] Change notice failed: {e}")


def _decode_audit_row(row):
    d = {"id": row["id"], "ts": row["ts"], "actor": row["actor"], "action": row["action"],
         "target": row["target"], "level": row["level"]}
    try:
        d["detail"] = json.loads(row["detail_json"]) if row["detail_json"] else None
    except (TypeError, ValueError):
        # A row written before a serialization fix, or hand-edited. The audit line itself
        # is still evidence; losing the whole page over its payload would not be.
        d["detail"] = None
    # Issue #199: a row written before 1.176.0 may still hold a TURN credential if the
    # startup scrub never ran on this DB. Every reader comes through here.
    d["detail"] = redact_audit_detail(d["action"], d["detail"])
    return d


def _audit_level_clause(levels):
    """(sql, params) restricting to `levels`, or (None, None) for no restriction.

    Returns the sentinel ("", None) when the allowed set is empty -- callers must treat
    that as "return nothing", never as "no filter".
    """
    if levels is None:
        return None, None
    allowed = [lv for lv in AUDIT_LEVELS if lv in set(levels)]
    if not allowed:
        return "", None
    placeholders = ",".join("?" for _ in allowed)
    return (f"COALESCE(level, ?) IN ({placeholders})", [DEFAULT_AUDIT_LEVEL] + allowed)


def _like_needle(text):
    """A LIKE pattern matching `text` literally. Without escaping, an operator searching
    for "100%" would match everything after "100"."""
    escaped = str(text).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def list_audit(db_path, q=None, actor=None, action=None, since=None, until=None,
               levels=None, before_ts=None, before_id=None, limit=50):
    """One page of the audit trail, newest first.

    `levels` is the set of levels the CALLER is allowed to read. It is the security
    perimeter, so it is applied HERE, in SQL -- never by the caller filtering the result,
    and never from anything the client sent. None means unrestricted and is for internal
    callers and tests only.

    `since`/`until` are inclusive epoch seconds. `before_ts`/`before_id` is the cursor from
    a previous page: paging is keyset rather than OFFSET because `ts` is whole seconds and
    bulk operations write many rows within one, so an OFFSET page would duplicate and skip
    rows as new lines land while an operator reads.

    Returns {"entries": [{id, ts, actor, action, target, level, detail}],
             "has_more": bool, "next_cursor": {"ts", "id"} or None}.
    """
    limit = max(1, min(200, int(limit or 50)))
    empty = {"entries": [], "has_more": False, "next_cursor": None}

    clauses, params = [], []
    level_sql, level_params = _audit_level_clause(levels)
    if level_sql == "":
        return empty                      # caller may read nothing at all
    if level_sql:
        clauses.append(level_sql)
        params.extend(level_params)
    if actor:
        clauses.append("actor = ? COLLATE NOCASE")
        params.append(str(actor).strip())
    if action:
        clauses.append("action = ?")
        params.append(str(action).strip())
    if since is not None:
        clauses.append("ts >= ?")
        params.append(int(since))
    if until is not None:
        clauses.append("ts <= ?")
        params.append(int(until))
    if q:
        needle = _like_needle(str(q).strip())
        clauses.append("(actor LIKE ? ESCAPE '\\' OR action LIKE ? ESCAPE '\\' "
                       "OR IFNULL(target, '') LIKE ? ESCAPE '\\')")
        params.extend([needle, needle, needle])
    if before_ts is not None and before_id is not None:
        clauses.append("(ts < ? OR (ts = ? AND id < ?))")
        params.extend([int(before_ts), int(before_ts), int(before_id)])

    sql = ("SELECT id, ts, actor, action, target, detail_json, "
           "COALESCE(level, ?) AS level FROM audit_log")
    head = [DEFAULT_AUDIT_LEVEL]
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY ts DESC, id DESC LIMIT ?"

    with get_conn(db_path) as conn:
        # One extra row answers "is there another page?" without a COUNT, which behind a
        # leading-wildcard LIKE would scan the whole table on every keystroke.
        rows = conn.execute(sql, head + params + [limit + 1]).fetchall()
    has_more = len(rows) > limit
    rows = rows[:limit]
    entries = [_decode_audit_row(r) for r in rows]
    cursor = ({"ts": entries[-1]["ts"], "id": entries[-1]["id"]}
              if entries and has_more else None)
    return {"entries": entries, "has_more": has_more, "next_cursor": cursor}


def list_audit_actors(db_path, levels=None, limit=200):
    """Distinct actors, for the tab's actor filter. Takes the SAME level perimeter as
    list_audit: an actor who only ever appears in security rows must not be enumerable by
    someone who cannot read those rows."""
    limit = max(1, min(1000, int(limit or 200)))
    level_sql, level_params = _audit_level_clause(levels)
    if level_sql == "":
        return []
    sql = "SELECT DISTINCT actor FROM audit_log"
    params = []
    if level_sql:
        sql += " WHERE " + level_sql
        params.extend(level_params)
    sql += " ORDER BY actor COLLATE NOCASE LIMIT ?"
    with get_conn(db_path) as conn:
        return [r["actor"] for r in conn.execute(sql, params + [limit]).fetchall()]


# ================================
# ENROLLMENT & AGENT AUTH
# ================================
def _hash_token(token):
    """Store only the hash, so a DB leak doesn't hand out live agent tokens."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def enroll_agent(db_path, machine, provided_secret, expected_secret):
    """Register an agent for `machine` and return (agent_id, token).

    The agent must present the shared enrollment secret (distributed at install
    time). Compared in constant time so a wrong secret can't be brute-forced by
    timing. The plaintext token is returned exactly once -- only its hash is
    persisted -- so the agent must store it locally after this call.
    """
    machine = str(machine or "").strip()
    if not machine:
        raise ValueError("machine is required to enroll")
    if not expected_secret:
        # Fail closed: an unset enrollment secret must not mean "anyone may enroll".
        raise PermissionError("enrollment is not configured on this hub")
    if not hmac.compare_digest(str(provided_secret or ""), str(expected_secret)):
        raise PermissionError("invalid enrollment secret")
    return issue_agent_identity(db_path, machine, actor=f"agent:{machine}")


def issue_agent_identity(db_path, machine, actor, detail=None):
    """Mint an agent credential for `machine` and return (agent_id, token).

    **The one place an agent row is created.** Split out of `enroll_agent` so onboarding
    codes (roadmap #29) mint exactly the credential the shared secret mints -- same token
    strength, same hash-only storage, same security-level `enroll` row -- rather than a
    second, slightly different shape of identity that every reader of `agents` would have
    to know about. Whoever calls this has already decided the caller is entitled to one;
    this function checks nothing but the machine name.
    """
    machine = str(machine or "").strip()
    if not machine:
        raise ValueError("machine is required to enroll")
    with get_conn(db_path) as conn:
        agent_id, token = insert_agent(conn, machine)
    audit_enroll(db_path, machine, agent_id, actor, detail)
    return agent_id, token


def insert_agent(conn, machine):
    """The agent-row INSERT, on a connection the caller holds. Returns (agent_id, token).

    Exposed for onboarding.redeem_code, which has to check "is this name already enrolled?"
    and create the row inside ONE immediate transaction -- two codes redeemed for the same
    name at the same moment would otherwise both pass the check. The caller audits with
    `audit_enroll` after committing; auditing here would open a second write connection
    while this one holds the lock.
    """
    agent_id = uuid.uuid4().hex
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    conn.execute(
        "INSERT INTO agents(agent_id, machine, token_hash, enrolled_at, last_seen, revoked) "
        "VALUES (?, ?, ?, ?, ?, 0)",
        (agent_id, machine, _hash_token(token), now, now),
    )
    return agent_id, token


def audit_enroll(db_path, machine, agent_id, actor, detail=None):
    audit(db_path, actor=actor, action="enroll",
          level=LEVEL_SECURITY, target=machine,
          detail=dict(detail or {}, agent_id=agent_id))


def live_agent_holds(conn, machine, except_agent=None):
    """Does a live (non-revoked) agent other than `except_agent` hold `machine`?
    Case-insensitive, because Windows hostnames are."""
    return conn.execute(
        "SELECT 1 FROM agents WHERE machine = ? COLLATE NOCASE AND revoked = 0 "
        "AND agent_id != ? LIMIT 1", (machine, str(except_agent or "")),
    ).fetchone() is not None


def proven_live_agent(conn, machine, agent_id, token):
    """`agent_id` if (agent_id, token) is a live credential for `machine`, else None.

    For onboarding.redeem_code: a PC re-running the installer sends the credential it already
    holds, and holding it is the proof that it IS the enrolled machine -- the one thing the
    serial and the other identifiers cannot prove, because they are not secrets. Same checks
    as authenticate_agent (constant-time, revoked refused) plus the name, on the caller's
    connection, and **without touching last_seen**: a credential used only to replace itself
    must not make the machine look alive for a moment.
    """
    if not agent_id or not token:
        return None
    row = conn.execute(
        "SELECT machine, token_hash, revoked FROM agents WHERE agent_id = ?",
        (str(agent_id),),
    ).fetchone()
    if row is None or row["revoked"]:
        return None
    if str(row["machine"]).lower() != str(machine).lower():
        return None
    if not hmac.compare_digest(row["token_hash"], _hash_token(str(token))):
        return None
    return str(agent_id)


def authenticate_agent(db_path, agent_id, token, touch=True):
    """Return the agent's machine name if (agent_id, token) is valid and not
    revoked, else None. Constant-time token comparison. When `touch`, refreshes
    last_seen so status derivation and heartbeating share one code path, and records
    last_auth -- the only proof prune_unauthenticated_enrollments accepts that a row's
    credential is held by something alive. Same statement, so no extra write."""
    if not agent_id or not token:
        return None
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT machine, token_hash, revoked FROM agents WHERE agent_id = ?",
            (str(agent_id),),
        ).fetchone()
        if row is None or row["revoked"]:
            return None
        if not hmac.compare_digest(row["token_hash"], _hash_token(token)):
            return None
        if touch:
            now = int(time.time())
            conn.execute(
                "UPDATE agents SET last_seen = ?, last_auth = ? WHERE agent_id = ?",
                (now, now, str(agent_id)),
            )
    return row["machine"]


#: Why an agent's bearer token was refused, sent in the 401 body so the agent can tell the
#: two cases apart. **The distinction is the whole point:** an agent whose row was DELETED
#: (an operator decommissioned the machine) should enroll again on its next tick, while an
#: agent that was REVOKED must stay down -- and both look identical from the agent's side
#: without this. See fleet_web.agent_auth.
AUTH_UNKNOWN = "unknown"
AUTH_REVOKED = "revoked"
#: The machine was deleted with "uninstall the agent" ticked (roadmap #30). An agent that
#: understands it removes itself; an older one reads it as "not revoked" and re-enrolls, which
#: is exactly what deleting a machine did before this existed.
AUTH_DECOMMISSIONED = "decommissioned"


def auth_failure_reason(db_path, agent_id, token):
    """Why `authenticate_agent` said no: AUTH_REVOKED or AUTH_UNKNOWN.

    **Only a caller that presents the row's real token is told "revoked."** Any other
    failure -- no such agent_id, or the wrong token for a real one -- reads as "unknown",
    deliberately. Answering truthfully for a wrong token would turn this into an oracle for
    which agent_ids exist, and an agent_id is the non-secret half of the credential; it is
    printed in the audit trail and in the hub's own logs. Requiring the token first means
    the answer only ever reaches somebody who already holds it, so it discloses nothing they
    could not already have learned by being refused.

    Consequence worth naming: a revoked agent that has ALSO lost its token file re-enrolls
    rather than staying down. That is the same machine an operator would have to re-image
    anyway, and the alternative -- an existence oracle open to anyone who can reach the
    hub -- buys less than it costs.
    """
    if not agent_id or not token:
        return AUTH_UNKNOWN
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT token_hash, revoked FROM agents WHERE agent_id = ?",
            (str(agent_id),),
        ).fetchone()
    if row is None:
        return _decommissioned_reason(db_path, agent_id, token)
    if not hmac.compare_digest(row["token_hash"], _hash_token(token)):
        return AUTH_UNKNOWN
    return AUTH_REVOKED if row["revoked"] else AUTH_UNKNOWN


def _decommissioned_reason(db_path, agent_id, token):
    """AUTH_DECOMMISSIONED for the holder of a deleted-with-uninstall agent's real token, else
    AUTH_UNKNOWN. Token first, for the reason auth_failure_reason gives: the answer only ever
    reaches somebody who already holds the credential. Records when it was last said, so the
    console can show that the PC has been told."""
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT token_hash FROM decommissioned_agents WHERE agent_id = ?",
            (str(agent_id),),
        ).fetchone()
        if row is None or not hmac.compare_digest(row["token_hash"], _hash_token(token)):
            return AUTH_UNKNOWN
        conn.execute("UPDATE decommissioned_agents SET last_told_at = ? WHERE agent_id = ?",
                     (int(time.time()), str(agent_id)))
    return AUTH_DECOMMISSIONED


def _decommission_rows(conn, machine, actor, now):
    """Record every agent enrolled as `machine` to be told to uninstall itself (roadmap #30),
    on the caller's connection, and return their ids. Only delete_machine calls it, inside the
    same transaction that deletes the agents rows -- see uninstall_actor there.

    Copies revoked rows too. A revoked agent stays down but keeps running; deleting its
    machine with the box ticked means the operator wants it gone as well.
    """
    rows = conn.execute(
        "SELECT agent_id, token_hash FROM agents WHERE machine = ? COLLATE NOCASE", (machine,)
    ).fetchall()
    for row in rows:
        conn.execute(
            "INSERT OR REPLACE INTO decommissioned_agents("
            "agent_id, machine, token_hash, decommissioned_at, actor) VALUES (?, ?, ?, ?, ?)",
            (row["agent_id"], machine, row["token_hash"], now, actor),
        )
    return [r["agent_id"] for r in rows]


#: A decommissioned agent that has been told and then fell silent this long has uninstalled
#: itself. It acts on its third refusal, about 30 seconds after the first, so a month is
#: slack enough for a PC switched off mid-uninstall to come back and hear it again.
DECOMMISSION_TOLD_KEEP_SECONDS = 30 * 86400
#: How long to wait for a decommissioned agent that has NEVER called since. The PC in a
#: cupboard: a year, after which it hears "unknown" and re-enrolls like any deleted machine.
DECOMMISSION_UNTOLD_KEEP_SECONDS = 365 * 86400


def prune_decommissioned(db_path, now=None):
    """Drop decommissioned_agents rows (roadmap #30) that have done their job, or never will.

    Each row keeps a token hash for as long as it exists, so the table must not grow for as
    long as the hub runs. **The row is what makes a deleted PC uninstall instead of
    re-enrolling**, though, so a row is dropped only when its question is settled:

      * told, and silent since for DECOMMISSION_TOLD_KEEP_SECONDS -- it heard the answer and
        stopped calling, which is what uninstalling looks like from here. An agent whose
        uninstall keeps failing keeps calling, keeps last_told_at fresh, and keeps its row;
      * never told, DECOMMISSION_UNTOLD_KEEP_SECONDS after the delete -- a PC that has been
        off for a year. Keeping that row forever was the alternative, and rejected: it is a
        credential record for a machine that may well have been scrapped.

    Not audited: the decommission itself is a security-level row, and this removes nothing an
    operator can see. Returns the number of rows dropped.
    """
    now = int(time.time()) if now is None else int(now)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM decommissioned_agents WHERE "
            "(last_told_at IS NOT NULL AND last_told_at < ?) OR "
            "(last_told_at IS NULL AND decommissioned_at < ?)",
            (now - DECOMMISSION_TOLD_KEEP_SECONDS, now - DECOMMISSION_UNTOLD_KEEP_SECONDS),
        )
        return cur.rowcount


#: Outcomes of `authorize_report`. SIGNED and UNSIGNED are accepted (UNSIGNED only when
#: the caller allows anonymous telemetry); the other three are refusals.
REPORT_SIGNED = "signed"
REPORT_UNSIGNED = "unsigned"
REPORT_BAD_TOKEN = "bad_token"
REPORT_NAME_TAKEN = "name_taken"
REPORT_LATCHED = "latched"


def authorize_report(db_path, agent_id, token, machine, name_has_history=None):
    """Decide who a /api/report is from (roadmap #29). Returns (outcome, reason).

    /api/report was the one agent route with no credential: anyone who could reach the hub
    could post telemetry under any machine name, and the console rendered it as that
    machine. Agents now sign it with the same `<agent_id>:<token>` bearer the fleet channel
    uses, and this is the decision the route makes with it:

      * **A token that does not authenticate is refused** (REPORT_BAD_TOKEN), with the same
        `reason` agent_auth gives, so the agent hears "revoked" or "unknown" exactly as it
        does on its heartbeat. A bad token is never downgraded to an anonymous report --
        that would make revoking an agent a no-op for its telemetry.
      * **A valid token reporting under its own name** is REPORT_SIGNED, and marks the row
        with `last_report_auth`: this machine now signs.
      * **A valid token under a DIFFERENT, FRESH name is a rename**, not a refusal. A
        hostname changes (a re-image, an operator renaming the PC, Windows re-casing it), the
        agent reads the new one at startup, and the credential has to follow it or the
        machine drops off the fleet channel until somebody re-enrols it -- which, for a PC
        onboarded with a code, means a new code. The row is re-pointed and audited as
        `agent.rename`.
      * **A name somebody else has already used is refused** (REPORT_NAME_TAKEN): any other
        agent row for it, live or revoked, or -- through `name_has_history`, app.py's view of
        machine_info -- any machine record at all. Only the agent's own current name, in any
        case, is exempt. The narrower first version refused only names held by a live agent,
        and review on PR #119 showed what that left open: one stolen token could re-point
        itself onto any machine that reports unsigned (every agent in the field today), any
        revoked one, and any name with history, and its reports would then be stored as that
        machine. Renaming onto a used name is rare and legitimate only when the old record is
        stale; an operator deletes that record first, which is the deliberate step it should be.
      * **No token at all** is REPORT_UNSIGNED, unless the name is latched (see
        `report_latched`), which is REPORT_LATCHED. Whether REPORT_UNSIGNED is then
        accepted is the caller's policy (`security.require_enrolled_telemetry`), not this
        function's.

    The check and the re-point run under BEGIN IMMEDIATE, so two agents renaming onto the
    same fresh name at once cannot both pass the check.
    """
    machine = str(machine or "").strip()
    if not agent_id and not token:
        if report_latched(db_path, machine):
            return REPORT_LATCHED, None
        return REPORT_UNSIGNED, None

    enrolled_as = authenticate_agent(db_path, agent_id, token)
    if enrolled_as is None:
        return REPORT_BAD_TOKEN, auth_failure_reason(db_path, agent_id, token)

    renaming = enrolled_as != machine
    own_name = enrolled_as.lower() == machine.lower()
    now = int(time.time())
    with get_conn(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        # Inside the transaction, so the history check and the re-point cannot be split by a
        # write in between. The callback reads on its own connection, which WAL allows while
        # this one holds the write lock.
        if renaming and not own_name and name_has_history is not None \
                and name_has_history(machine):
            return REPORT_NAME_TAKEN, None
        if renaming:
            used = conn.execute(
                "SELECT 1 FROM agents WHERE machine = ? COLLATE NOCASE AND agent_id != ? "
                "AND machine != ? LIMIT 1",
                (machine, str(agent_id), enrolled_as),
            ).fetchone()
            if used is not None:
                return REPORT_NAME_TAKEN, None
            conn.execute("UPDATE agents SET machine = ? WHERE agent_id = ?",
                         (machine, str(agent_id)))
        conn.execute("UPDATE agents SET last_report_auth = ? WHERE agent_id = ?",
                     (now, str(agent_id)))
    if renaming:
        audit(db_path, actor=f"agent:{machine}", action="agent.rename",
              level=LEVEL_SECURITY, target=machine,
              detail={"agent_id": str(agent_id), "previous": enrolled_as})
    return REPORT_SIGNED, None


def report_latched(db_path, machine):
    """Has `machine` an enrolled agent that has proven it signs its telemetry?

    **The latch is what protects a machine on a hub that still accepts anonymous reports.**
    Once a machine's agent has sent one signed report, an unsigned report under that name
    cannot be that agent -- an updated agent never goes back to unsigned -- so it is
    somebody else, and is refused whatever `security.require_enrolled_telemetry` says.
    Case-insensitive, because Windows hostnames are, and `pc-12` posting as `PC-12` would
    otherwise walk straight past it.
    """
    machine = str(machine or "").strip()
    if not machine:
        return False
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM agents WHERE machine = ? COLLATE NOCASE AND revoked = 0 "
            "AND last_report_auth IS NOT NULL LIMIT 1", (machine,)
        ).fetchone()
    return row is not None


def revoke_agent(db_path, agent_id, actor="system"):
    with get_conn(db_path) as conn:
        conn.execute("UPDATE agents SET revoked = 1 WHERE agent_id = ?", (str(agent_id),))
    audit(db_path, actor=actor, action="revoke_agent",
          level=LEVEL_SECURITY, target=agent_id)


#: How old a never-authenticated enrollment must be before it may be pruned. An agent
#: heartbeats within seconds of enrolling, so an hour is two orders of magnitude of slack;
#: it exists so a prune can never race an agent that has its token and simply has not used
#: it yet.
ENROLLMENT_PRUNE_GRACE_SECONDS = 3600


def prune_unauthenticated_enrollments(db_path, now=None, grace=ENROLLMENT_PRUNE_GRACE_SECONDS):
    """Delete agent rows whose token was never used, and that a newer enrollment supersedes.

    **The silent failure this bounds is an agent that enrolls and cannot keep what it was
    given** (roadmap #23). Android agents 0.2.1 and 0.2.2 could not persist their identity on
    a trimmed build, so each discarded every token and enrolled again every 30 seconds -- and every one
    of those enrollments succeeded, leaving ~2,900 rows a day under one machine name. None
    of them is visible (every console read is DISTINCT / GROUP BY / MAX), but each is a
    live, unrevoked credential row, every /api/report rewrites all of them through
    touch_last_seen, and revoking the real agent_id would leave the machine reading as
    enrolled through its orphans.

    A row is removed only when ALL of these hold, and each clause is what keeps a real
    agent safe:

      * `last_auth IS NULL` -- its token never authenticated. Not `last_seen = enrolled_at`,
        which is what this was first sketched as: touch_last_seen moves last_seen on every
        orphan the moment the device's telemetry works, so that test stops matching exactly
        the rows it was written for.
      * older than `grace` -- never race an agent that has not heartbeated yet.
      * `revoked = 0` -- a revoked row is the record that makes its holder hear "revoked"
        and stay down; deleting it would turn that into "unknown" and invite a re-enroll.
      * a STRICTLY newer non-revoked row exists for the same machine -- so the newest
        enrollment always survives, and is_enrolled / enrolled_machines / list_agent_status
        answer exactly as they did before the prune. The machine's visible state never
        changes; only dead rows behind it go.

    Not audited, deliberately: each row's creation is already a security-level `enroll`
    row, and a credential that never authenticated granted nothing whose removal needs a
    record. Returns the number of rows removed.
    """
    if now is None:
        now = time.time()
    cutoff = int(now) - int(grace)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM agents WHERE revoked = 0 AND last_auth IS NULL AND enrolled_at < ? "
            "AND EXISTS (SELECT 1 FROM agents n WHERE n.machine = agents.machine "
            "            AND n.revoked = 0 AND n.enrolled_at > agents.enrolled_at)",
            (cutoff,),
        )
        return cur.rowcount or 0


def touch_last_seen(db_path, machine):
    """Refresh every (non-revoked) agent row for a machine. Called from the legacy
    telemetry path so an already-reporting machine reads as online even before it
    adopts the new heartbeat endpoint."""
    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE agents SET last_seen = ? WHERE machine = ? AND revoked = 0",
            (int(time.time()), str(machine or "").strip()),
        )


# ================================
# ONLINE / OFFLINE STATUS
# ================================
def derive_status(last_seen, now=None, offline_after=DEFAULT_OFFLINE_AFTER_SECONDS):
    """'online' | 'offline' | 'unknown' from a last_seen epoch."""
    if last_seen is None:
        return "unknown"
    if now is None:
        now = time.time()
    return "online" if (now - int(last_seen)) <= offline_after else "offline"


def list_agent_status(db_path, now=None, offline_after=DEFAULT_OFFLINE_AFTER_SECONDS):
    """One row per machine: latest last_seen across its agents + derived status.
    Feeds the asset-inventory online/offline view and the offline-alert rule."""
    if now is None:
        now = time.time()
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT machine, MAX(last_seen) AS last_seen FROM agents "
            "WHERE revoked = 0 GROUP BY machine"
        ).fetchall()
    result = []
    for row in rows:
        result.append({
            "machine": row["machine"],
            "last_seen": row["last_seen"],
            "status": derive_status(row["last_seen"], now, offline_after),
        })
    result.sort(key=lambda r: r["machine"])
    return result


def is_enrolled(db_path, machine):
    """Does this hostname have a live (non-revoked) agent enrollment?

    The corroboration test for anything that acts on an identity claim made over the OPEN
    telemetry ingress. `/api/report` took unsigned reports by design until roadmap #29, and
    still does on a hub that switched `security.require_enrolled_telemetry` off, so the
    hostname and the BIOS serial in a report can be attacker-controlled: anyone who can
    reach such a hub can invent a machine, or claim another one's serial. Enrollment is the
    one thing they cannot forge without AGENT_ENROLLMENT_SECRET or a live onboarding code, so a destructive, irreversible action
    driven by a report -- today that means the duplicate-serial merge in
    app.resolve_serial_group -- must require it.

    Deliberately "has an enrollment", not "is online": a machine that is merely powered
    off is still a real machine, and requiring liveness would refuse exactly the merge the
    dedup exists for (the old hostname is offline by definition).
    """
    machine = str(machine or "").strip()
    if not machine:
        return False
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM agents WHERE machine = ? AND revoked = 0 LIMIT 1", (machine,)
        ).fetchone()
    return row is not None


def enrolled_machines(db_path):
    """The set of hostnames with a live enrollment. `is_enrolled` for a whole list.

    The Dashboard and the Asset Inventory ask this about every machine they render, and a
    fleet is hundreds of rows: asking per row would be hundreds of queries to answer one
    question. Same rule as `is_enrolled` -- enrolled means "has a non-revoked agent row",
    not "is online" -- so a machine that is merely switched off still reads as enrolled,
    which is the point. A machine MISSING from this set is one the hub can see (it posts
    telemetry, so it has a name, a temperature and a card) and cannot act on at all: no
    commands, no terminal, no processes, no backups.
    """
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT machine FROM agents WHERE revoked = 0"
        ).fetchall()
    return {row["machine"] for row in rows}


def delete_machine(db_path, machine, uninstall_actor=None):
    """Remove all fleet rows for a machine: its agent enrollments, its queued/past
    commands, and the command_results / command_output_chunks tied to those commands.
    The append-only audit_log is intentionally left intact (the hub audits the deletion
    itself). Called when an operator hard-deletes a decommissioned machine.

    **`uninstall_actor` also tells the machine's agents to uninstall themselves** (roadmap
    #30): their ids and token hashes are copied into decommissioned_agents in the SAME
    transaction that deletes their agents rows. It was a separate call before the delete
    first, and review found the gap: a delete that failed after the copy left the agent
    authenticating as normal with a decommission record behind it, so an operator who then
    retried with the box UNticked got an uninstall anyway. Only the operator's Delete with
    "uninstall the agent" ticked passes it -- never the duplicate-serial merge, which also
    deletes a machine but is folding one PC's old name into its new one: an uninstall there
    would remove the agent from a machine that is still in use.

    Returns the number of agents told to uninstall (0 without uninstall_actor).
    """
    machine = str(machine or "").strip()
    if not machine:
        return 0
    told = []
    with get_conn(db_path) as conn:
        if uninstall_actor is not None:
            told = _decommission_rows(conn, machine, uninstall_actor, int(time.time()))
        cmd_ids = [r["id"] for r in conn.execute(
            "SELECT id FROM commands WHERE machine = ?", (machine,)
        ).fetchall()]
        if cmd_ids:
            placeholders = ",".join("?" for _ in cmd_ids)
            conn.execute(
                f"DELETE FROM command_results WHERE command_id IN ({placeholders})", cmd_ids
            )
            conn.execute(
                f"DELETE FROM command_output_chunks WHERE command_id IN ({placeholders})", cmd_ids
            )
        conn.execute("DELETE FROM commands WHERE machine = ?", (machine,))
        # NOCASE to match live_agent_holds, which onboarding asks: an agent row stored as
        # `desktop-x` survived a delete of `DESKTOP-X` and kept answering "already enrolled".
        conn.execute("DELETE FROM agents WHERE machine = ? COLLATE NOCASE", (machine,))
    if told:
        audit(db_path, actor=uninstall_actor, action="agent.decommission", level=LEVEL_SECURITY,
              target=machine, detail={"agent_ids": told})
    return len(told)


# ================================
# COMMAND QUEUE
# ================================
# Cap on the params recorded in the audit trail. Big enough for any realistic
# script, bounded so one pasted megabyte can't bloat the log table.
AUDIT_PARAMS_MAX_CHARS = 4096


class UnsupportedCommand(ValueError):
    """A command the target machine has told us it cannot run (roadmap #23).

    A ValueError subclass rather than a new base, deliberately: every caller that already
    handles `create_command` refusing a bad type -- wake.py's dispatch, rules' probe loop,
    refusals.refuse in the web layer -- keeps working unchanged and reports a sentence that
    happens to be a much better one. Its own type so a scheduler that wants to retire a
    target with "this machine cannot answer" can tell that apart from a genuine bug.
    """


class UnknownMachine(ValueError):
    """A command an operator typed for a name no live agent enrollment answers to.

    A ValueError for the same reason as UnsupportedCommand: every web caller already turns one
    into a refusal with its sentence.
    """


def require_enrolled(db_path, machine):
    """Raise UnknownMachine unless `machine` has a live enrollment.

    Only an enrolled agent claims commands, so a command for anything else sits "pending"
    until it expires, looking exactly like a slow PC. Found on a Windows Sandbox: the operator
    queued a file listing for the 36-character GUID a ticket showed, the agent had enrolled
    under the 15 characters Windows truncates that to, and nothing said the two differ. A
    machine that is merely offline is still enrolled and still queues.

    **Called at the doors an operator types a name into -- the command channel and the Files
    tool -- and deliberately not from create_command.** The funnel was tried first and broke
    the schedulers: the package dispatcher claims a target before queueing, and the patch
    scheduler warns that a raise there "would raise out of this loop and cost every remaining
    target its pass". A target with no agent is ordinary for them (an AD-synced machine, a
    revoked one) and already ends through the command's TTL, which is the right outcome
    there.

    **Not every door is guarded, and that is a known gap, not a claim.** The other operator
    routes that queue a command -- processes, remote, wipe, location, BIOS, discovery, disk
    usage, a manual backup run -- are buttons on a machine page, and that page is now a 404
    for a name the hub does not know, which closes them to anyone navigating. It does not close
    them to a direct API call: a caller with the capability can still queue one of those for a
    name nobody enrolled under, and it sits pending until its TTL, as everything did before
    this check existed (review on PR #182). Adding this call to each of those routes is the fix
    when one of them is seen doing it.

    **Exact, not case-folded**, because claim_commands is: a command for `openclaw` is never
    claimed by the agent enrolled as `OPENCLAW`, so queueing it would be the same silent
    pending this exists to stop. The refusal names the enrolled spelling instead (review on
    PR #182), since the Inventory lists that machine and "no agent answers" would read as false.
    """
    if not is_enrolled(db_path, machine):
        typed = str(machine or "").strip()
        spelled = next((name for name in enrolled_machines(db_path)
                        if name.lower() == typed.lower()), None)
        if spelled:
            raise UnknownMachine(
                f"The agent is enrolled as '{spelled}', not '{typed}'. Machine names are "
                f"matched exactly -- use '{spelled}'.")
        raise UnknownMachine(
            f"No enrolled agent answers to '{typed}', so nothing would "
            f"ever run this command. Check the name against Inventory -- Windows shortens "
            f"computer names longer than 15 characters.")


def create_command(db_path, machine, command_type, params, issued_by,
                   ttl_seconds=DEFAULT_COMMAND_TTL_SECONDS):
    """Queue a command for a machine. Returns its id.

    Validates the type and params shape; authorization happened upstream, at the
    session gate (see fleet_web.create_fleet_blueprint / app.login_required).
    Every call is audited with the full params, because that record is the only
    thing standing behind "who ran this script?".

    **And it refuses a command the machine has said it cannot run.** That check is here, in
    the funnel, and not in each caller -- because the callers are the problem. The console's
    MIN_*_AGENT gates are JavaScript that decides which BUTTONS to render, and nothing
    evaluates them for the backup scheduler, the patch scheduler, the deployment scheduler or
    the rules engine, all of which target a machine set instead. The first Android device to
    enroll was inside a fleet-wide backup profile and had `backup_files` queued to it within a
    minute (roadmap #23). Those four now consult capabilities themselves before queueing --
    backups filters its candidate list, packages and patches retire the target with a real
    reason, rules records a skip -- because reaching this raise is already too late for a
    scheduler that has minted a run row first. This is what makes the guarantee hold for the
    fifth one somebody adds without reading this paragraph.

    It costs one indexed lookup per command and cannot refuse anything for a machine that has
    not reported -- which is every Windows agent in the field. See capabilities.py's
    absent-report rule; the asymmetry is the whole reason this is safe to put in the funnel.

    It does NOT refuse a machine with no enrollment -- see require_enrolled for why that check
    lives at the operator's doors instead.
    """
    machine = str(machine or "").strip()
    if not machine:
        raise ValueError("machine is required")
    if command_type not in ALL_COMMANDS:
        raise ValueError(f"unknown command type: {command_type!r}")
    refusal = capabilities.refusal_for(db_path, machine, command_type)
    if refusal:
        raise UnsupportedCommand(refusal)
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")

    command_id = uuid.uuid4().hex
    now = int(time.time())
    params_json = json.dumps(params, sort_keys=True)
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO commands(id, machine, type, params_json, "
            "issued_by, created_at, expires_at, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                command_id, machine, command_type, params_json, str(issued_by),
                now, now + int(ttl_seconds), STATUS_PENDING,
            ),
        )
    # Straight after the commit and BEFORE the audit write, which is a second transaction:
    # the row is durable by here, so any agent held open on this machine can claim it while
    # we are still writing the trail. See the COMMAND PUSH block below. Every command in the
    # system is created here -- the deploy scheduler, the wake relay and the terminal all
    # come through this function -- so this one call is what makes the doorbell complete.
    notify_commands(machine)
    # The trail gets the operator's view of the params, never the agent's: the Audit Log is
    # readable with view_audit_log alone, and a start_remote_session's params carry a working
    # TURN credential (issue #199, found in review after the command route was closed).
    audit_params = json.dumps(operator_view({"params": params})["params"], sort_keys=True)
    audit(db_path, actor=issued_by, action="issue_command",
          level=LEVEL_SECURITY, target=machine,
          detail={"command_id": command_id, "type": command_type,
                  "params": audit_params[:AUDIT_PARAMS_MAX_CHARS]})
    return command_id


def _expire_stale(conn, machine, now):
    """Mark still-pending commands past their TTL as expired, so an agent never
    executes a stale 'restart' that was queued hours ago while it was offline."""
    conn.execute(
        "UPDATE commands SET status = ? "
        "WHERE machine = ? AND status = ? AND expires_at < ?",
        (STATUS_EXPIRED, machine, STATUS_PENDING, now),
    )


def expire_stale_commands(db_path, now=None):
    """Sweep expired commands across EVERY machine. Returns how many were retired.

    _expire_stale above only runs when an agent polls, which means expiry is lazy: a
    command for a machine that never comes back stays `pending` forever, and the console
    shows a queued command that will never run. That was survivable while a human read
    the list, but the deployment scheduler (packages.py) waits on a command reaching a
    terminal state -- so a target aimed at an offline machine would never fail, never
    retry, and never give up. This gives expiry a heartbeat of its own.
    """
    if now is None:
        now = int(time.time())
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "UPDATE commands SET status = ? WHERE status = ? AND expires_at < ?",
            (STATUS_EXPIRED, STATUS_PENDING, int(now)),
        )
        return cur.rowcount or 0


def cancel_command_if_pending(db_path, command_id):
    """Retire a command, but ONLY while it is still pending (unclaimed). Returns True if
    it was pending and is now expired, False if an agent had already claimed it.

    This is the honest half of "cancel". Claiming is at-most-once and there is no channel
    to recall a command an agent already holds -- so a caller that wants to stop work must
    know whether it actually prevented the work or merely arrived too late. The conditional
    UPDATE is the whole point: it closes the race with claim_commands (which flips pending
    -> claimed in its own transaction) rather than reading-then-writing.
    """
    now = int(time.time())
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "UPDATE commands SET status = ? WHERE id = ? AND status = ?",
            (STATUS_EXPIRED, str(command_id), STATUS_PENDING),
        )
        pending = (cur.rowcount or 0) == 1
    if pending:
        audit(db_path, actor="hub", action="cancel_command",
              level=LEVEL_INFO, target=str(command_id))
    return pending


def claim_commands(db_path, agent_id, machine):
    """Atomically hand every currently-pending command for `machine` to the
    calling agent and mark them claimed. Returns a list of dicts the agent can
    execute (id, type, params).

    Expiry is enforced first so a long-offline agent coming back doesn't run a
    pile of stale actions. Marking claimed here (rather than on result) makes
    delivery at-most-once by default; a command with no result can be re-issued.
    """
    machine = str(machine or "").strip()
    now = int(time.time())
    claimed = []
    with get_conn(db_path) as conn:
        _expire_stale(conn, machine, now)
        rows = conn.execute(
            "SELECT id, type, params_json, issued_by "
            "FROM commands WHERE machine = ? AND status = ? ORDER BY created_at ASC",
            (machine, STATUS_PENDING),
        ).fetchall()
        for row in rows:
            conn.execute(
                "UPDATE commands SET status = ?, claimed_at = ?, claimed_by = ? WHERE id = ?",
                (STATUS_CLAIMED, now, str(agent_id), row["id"]),
            )
            claimed.append({
                "id": row["id"],
                "type": row["type"],
                "params": json.loads(row["params_json"]),
                # The agent keys each operator's persistent shell on this. It comes from
                # the trusted session (create_command's issued_by), never a client body,
                # which is what stops one operator reaching another's shell session.
                "issued_by": row["issued_by"],
            })
    if claimed:
        audit(db_path, actor=f"agent:{agent_id}", action="claim_commands",
              level=LEVEL_INFO, target=machine,
              detail={"command_ids": [c["id"] for c in claimed]})
    return claimed


# ================================
# COMMAND PUSH (the doorbell)
# ================================
# Claiming is a PULL: the agent asks every CommandPollSeconds and a command sits in the queue
# until it does, so an operator's click cost up to a full poll interval before anything began.
# This makes the hub able to PUSH instead -- without the agent ever opening an inbound port,
# which it cannot do (it lives behind a site's NAT; see wake.py on why the hub can't even
# reach its subnet). The agent's own request is held open, and create_command hands the
# command straight down it. Same one connection, same bearer auth, same direction: the only
# thing that changed is WHO is waiting on it.
#
# Claiming is unchanged and is the FALLBACK, not a second mechanism: a held request claims
# through exactly the code above, and an agent that is between holds -- or that could not get
# a slot, or is running an older build, or whose proxy dropped the connection -- picks the
# same row up on its next ordinary poll. Nothing is delivered twice (claim_commands flips
# pending -> claimed in one transaction) and nothing is delivered only by push.
#
# WHAT A HELD REQUEST COSTS. One waitress worker thread, for as long as it is held. That is
# the whole reason wait_for_commands takes a `max_waiting` and refuses past it: the hub serves
# Socket.IO in engineio's threading mode, where an open operator tab ALSO parks a worker
# (see app.py's socketio block), so the pool is already the scarce resource here. Past the
# cap, agents fall back to polling rather than queueing behind each other and taking the
# console's static assets down with them. Size the cap against `--threads` in install.ps1,
# never independently of it.
#
# Per-process, like settings.py's cache and for the same reason: one waitress process, many
# threads, one address space. Under multiple worker processes a command created in worker A
# would not ring a bell held in worker B -- delivery would silently degrade to the poll
# fallback rather than break, but the fix would be a shared bus, not a bigger dict.

# machine -> threading.Event. One entry per machine that has ever been waited on or issued
# to, which is bounded by the fleet; the events are a few dozen bytes each and are reused.
_command_bells = {}
_command_bells_lock = threading.Lock()

# How often a held request re-reads the queue even if no bell rang. Belt and braces: every
# command goes through create_command today, so the bell is complete -- but "complete" is a
# property of a call graph that people extend, and the cost of being wrong should be a few
# seconds of latency rather than a command that hangs for the whole hold.
COMMAND_WAIT_SLICE_SECONDS = 5.0


def _command_bell(machine):
    with _command_bells_lock:
        bell = _command_bells.get(machine)
        if bell is None:
            bell = _command_bells[machine] = threading.Event()
        return bell


def notify_commands(machine):
    """Ring `machine`'s doorbell: wake any held request so it claims immediately.

    Safe to call for a machine nobody is waiting on (the event is simply left set; the next
    waiter clears it before claiming, so a stale set costs one extra claim, never a missed
    one). Never raises -- delivery is an optimisation over the poll fallback, and a command
    that is safely in the queue must not fail to be ISSUED because waking somebody threw.
    """
    machine = str(machine or "").strip()
    if not machine:
        return
    try:
        _command_bell(machine).set()
    except Exception as e:                                   # pragma: no cover - defensive
        print(f"[fleet] Could not signal waiting agents for {machine}: {e}")


def wait_for_commands(db_path, agent_id, machine, timeout_seconds, max_waiting=0,
                      slice_seconds=COMMAND_WAIT_SLICE_SECONDS):
    """Claim now; failing that, hold up to `timeout_seconds` for a command to be issued.

    Returns (commands, held) -- `held` says whether the request was actually kept open, so
    the agent knows whether the wait has already happened and it can come straight back
    round, or whether it should fall back to its own poll delay.

    ORDER MATTERS and is the whole correctness argument. The bell is cleared BEFORE the first
    claim, so a command created in the gap between them is seen by the claim, and one created
    after it leaves the bell set and returns from wait() at once. Clearing after the claim
    instead is the classic lost wakeup: the command lands, rings, and is then un-rung by a
    waiter that already looked and saw nothing.

    Holds NO database connection while waiting -- claim, release, wait, claim again. A
    sqlite connection parked for 25 seconds is a writer other threads queue behind, which
    would trade the latency we just removed for a worse one somewhere else.
    """
    machine = str(machine or "").strip()
    bell = _command_bell(machine)
    bell.clear()

    claimed = claim_commands(db_path, agent_id, machine)
    if claimed or timeout_seconds <= 0:
        return claimed, False

    if not _take_wait_slot(max_waiting):
        return [], False
    try:
        deadline = time.monotonic() + float(timeout_seconds)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return [], True
            bell.wait(min(float(slice_seconds), remaining))
            bell.clear()
            claimed = claim_commands(db_path, agent_id, machine)
            if claimed:
                return claimed, True
    finally:
        _release_wait_slot()


# The cap on concurrently held requests, enforced here rather than in the HTTP layer so it
# cannot be bypassed by a second caller of wait_for_commands.
_wait_slots_lock = threading.Lock()
_wait_slots_used = 0


def _take_wait_slot(max_waiting):
    global _wait_slots_used
    limit = int(max_waiting or 0)
    if limit <= 0:
        return False
    with _wait_slots_lock:
        if _wait_slots_used >= limit:
            return False
        _wait_slots_used += 1
        return True


def _release_wait_slot():
    global _wait_slots_used
    with _wait_slots_lock:
        _wait_slots_used = max(0, _wait_slots_used - 1)


def waiting_agent_count():
    """How many requests are held right now. For tests and diagnostics."""
    with _wait_slots_lock:
        return _wait_slots_used


def complete_command(db_path, command_id, agent_id, success, output=None, cwd=None):
    """Record an agent's result for a command and move it to done/failed. Rejects
    a result for a command that wasn't claimed by this agent, so one agent can't
    close out another's command.

    `cwd` is the working directory the agent's persistent shell was left in (run_script
    only); other commands report None and the terminal falls back to its last known cwd.
    """
    command_id = str(command_id)
    now = int(time.time())
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT machine, status, claimed_by FROM commands WHERE id = ?",
            (command_id,),
        ).fetchone()
        if row is None:
            raise KeyError("unknown command")
        if row["claimed_by"] != str(agent_id):
            raise PermissionError("command was not claimed by this agent")
        conn.execute(
            "INSERT OR REPLACE INTO command_results"
            "(command_id, agent_id, success, output, completed_at, cwd) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (command_id, str(agent_id), 1 if success else 0,
             None if output is None else str(output), now,
             None if cwd is None else str(cwd)),
        )
        conn.execute(
            "UPDATE commands SET status = ? WHERE id = ?",
            (STATUS_DONE if success else STATUS_FAILED, command_id),
        )
        machine = row["machine"]
    audit(db_path, actor=f"agent:{agent_id}", action="complete_command",
          level=LEVEL_INFO, target=machine,
          detail={"command_id": command_id, "success": bool(success)})
    return machine


# ================================
# LIVE OUTPUT STREAMING
# ================================
# Caps. The per-chunk cap bounds one request; the per-command cap bounds a runaway
# script (a `while($true){ echo x }` would otherwise fill the disk). The agent flushes
# at the same per-chunk threshold so it splits before the hub has to reject anything.
STREAM_MAX_CHUNK_CHARS = 16_000
STREAM_MAX_COMMAND_CHARS = 256_000
STREAM_MAX_CHUNKS = 2000
STREAM_TRUNCATION_MARKER = "\n…(output cap reached — streaming stopped)\n"

# Scrollback horizon. command_results.output is the durable record, so chunks only need
# to outlive an operator watching the terminal. The live value is operator-settable
# (data.command_output_retention_seconds); this is the fallback default, kept here so
# fleet.py stays free of any settings dependency -- callers pass the cutoff in.
OUTPUT_RETENTION_SECONDS = 24 * 60 * 60


def append_command_output(db_path, command_id, agent_id, seq, chunk):
    """Append one streamed output chunk from the executing agent. Returns True if the
    per-command cap has been hit (the agent should stop streaming), else False.

    Idempotent on (command_id, seq): a retried POST for a chunk that already landed is
    a silent no-op, so the agent can retry a timed-out request without risking a
    duplicate or a gap. Refuses a command this agent didn't claim, mirroring
    complete_command -- one agent must not be able to inject output into another's.
    """
    command_id = str(command_id)
    try:
        seq = int(seq)
    except (TypeError, ValueError):
        raise ValueError("seq must be an integer")
    if seq < 0:
        raise ValueError("seq must be non-negative")
    if chunk is None:
        chunk = ""
    chunk = str(chunk)
    if len(chunk) > STREAM_MAX_CHUNK_CHARS:
        raise ValueError(
            f"chunk exceeds {STREAM_MAX_CHUNK_CHARS} chars; split it agent-side"
        )

    now = int(time.time())
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT status, claimed_by FROM commands WHERE id = ?", (command_id,)
        ).fetchone()
        if row is None:
            raise KeyError("unknown command")
        if row["claimed_by"] != str(agent_id):
            raise PermissionError("command was not claimed by this agent")
        if row["status"] != STATUS_CLAIMED:
            # Already done/failed/expired: the run is over, so late output is either a
            # retry racing the result or a confused agent. Either way, don't reopen it.
            raise PermissionError(f"command is {row['status']}, not accepting output")

        # The marker's presence IS the "capped" flag -- no extra column, and it survives
        # a hub restart because it's just another chunk row.
        stats = conn.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(LENGTH(chunk)), 0) AS total, "
            "       COALESCE(MAX(chunk = ?), 0) AS capped "
            "FROM command_output_chunks WHERE command_id = ?",
            (STREAM_TRUNCATION_MARKER, command_id),
        ).fetchone()
        if stats["capped"]:
            return True  # already capped; drop silently and keep telling the agent to stop

        cur = conn.execute(
            "INSERT OR IGNORE INTO command_output_chunks"
            "(command_id, seq, chunk, received_at) VALUES (?, ?, ?, ?)",
            (command_id, seq, chunk, now),
        )
        # OR IGNORE means a duplicate seq changes nothing, so don't count it toward the cap.
        inserted = (cur.rowcount or 0) > 0
        total = stats["total"] + (len(chunk) if inserted else 0)
        count = stats["n"] + (1 if inserted else 0)

        if total >= STREAM_MAX_COMMAND_CHARS or count >= STREAM_MAX_CHUNKS:
            # Write the marker in the SAME transaction as the chunk that crossed the cap,
            # so `truncated` is true for the console the moment it is true for the agent.
            # seq+1 is safe: the agent stops streaming on this return value, so it will
            # never post that number itself.
            conn.execute(
                "INSERT OR IGNORE INTO command_output_chunks"
                "(command_id, seq, chunk, received_at) VALUES (?, ?, ?, ?)",
                (command_id, seq + 1, STREAM_TRUNCATION_MARKER, now),
            )
            return True
        return False


def get_command_output(db_path, command_id, after_seq=-1):
    """Chunks with seq > after_seq, in order, plus the command's current status and
    result. Bundled so the terminal needs ONE request per poll rather than two.

    `next_seq` is the cursor to pass back as after_seq. It stays 0 for a command whose
    agent never streamed (a pre-3.1 agent), which is how the console tells "no output
    yet" from "this agent doesn't stream" -- see the render rule in fleet-terminal.js.
    """
    command_id = str(command_id)
    try:
        after_seq = int(after_seq)
    except (TypeError, ValueError):
        raise ValueError("after_seq must be an integer")

    with get_conn(db_path) as conn:
        command = conn.execute(
            "SELECT status FROM commands WHERE id = ?", (command_id,)
        ).fetchone()
        if command is None:
            raise KeyError("unknown command")
        rows = conn.execute(
            "SELECT seq, chunk FROM command_output_chunks "
            "WHERE command_id = ? AND seq > ? ORDER BY seq ASC",
            (command_id, after_seq),
        ).fetchall()
        highest = conn.execute(
            "SELECT COALESCE(MAX(seq), -1) AS m FROM command_output_chunks "
            "WHERE command_id = ?",
            (command_id,),
        ).fetchone()["m"]
        truncated = conn.execute(
            "SELECT 1 FROM command_output_chunks WHERE command_id = ? AND chunk = ? LIMIT 1",
            (command_id, STREAM_TRUNCATION_MARKER),
        ).fetchone() is not None
        result = conn.execute(
            "SELECT success, output, completed_at, cwd FROM command_results WHERE command_id = ?",
            (command_id,),
        ).fetchone()

    return {
        "chunks": [{"seq": r["seq"], "text": r["chunk"]} for r in rows],
        "next_seq": highest + 1,
        "status": command["status"],
        "truncated": truncated,
        "result": dict(result) if result else None,
    }


def prune_command_output(db_path, older_than):
    """Drop scrollback for commands whose last chunk predates `older_than` (epoch).
    Keeps the chunk table bounded; command_results.output is untouched, so history and
    the audit trail are unaffected. Returns rows removed."""
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM command_output_chunks WHERE command_id IN ("
            "  SELECT command_id FROM command_output_chunks"
            "  GROUP BY command_id HAVING MAX(received_at) < ?"
            ")",
            (int(older_than),),
        )
        return cur.rowcount or 0


def get_command(db_path, command_id):
    """Full command row + its result (if any), for the console command view."""
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM commands WHERE id = ?", (str(command_id),)).fetchone()
        if row is None:
            return None
        result = conn.execute(
            "SELECT success, output, completed_at, cwd FROM command_results WHERE command_id = ?",
            (str(command_id),),
        ).fetchone()
    command = dict(row)
    # SELECT * over a pre-1.10 DB also picks up the vestigial signing columns (see
    # init_fleet_db). Drop them so this response is identical whatever the DB's age,
    # and so nothing downstream reads a dead 'signature' field as meaningful.
    for legacy in ("requires_signature", "signature"):
        command.pop(legacy, None)
    command["params"] = json.loads(command.pop("params_json"))
    command["result"] = dict(result) if result else None
    return command


# Keys inside a command's params that are a credential for the AGENT, never for whoever reads
# the command back. Each entry of a start_remote_session's `ice_servers` carries a TURN
# username and credential -- minted per session, or a pasted provider block that lives for
# its whole TTL -- and the agent needs them to reach the relay.
_ICE_SECRET_KEYS = ("username", "credential")


def operator_view(command):
    """`command` as the console may show it: the TURN username and credential stripped out of
    any `ice_servers` in its params, URLs kept.

    **Found in issue #199.** GET /api/fleet/commands/<id> is gated on `view` plus scope, which
    is right for a command's status and output, and returned params verbatim -- so an operator
    holding only `view` and `view_audit_log` could read a remote session's command id off the Audit
    Log and fetch a working relay credential with it, one capability short of `remote_control`.
    Applied on the way out (this route, and create_command's `issue_command` audit row, which
    carried the same params and is readable with `view_audit_log` alone) rather than to the
    stored row, because the agent fetches that row and does need the credential. Rejected: refusing the whole command to non-`remote_control`
    callers -- its status and result are what the machine page's command list shows everyone
    with `view`, and only these two fields were ever the problem.

    Also applied by sharing_web's peer command status (a borrowing hub relays it to anyone
    with `issue_commands`) and, through redact_audit_detail, to every audit row read back.
    """
    params = command.get("params") if command else None
    servers = params.get("ice_servers") if isinstance(params, dict) else None
    if not isinstance(servers, list):
        return command
    redacted = []
    for server in servers:
        if isinstance(server, dict):
            server = {k: v for k, v in server.items() if k not in _ICE_SECRET_KEYS}
        redacted.append(server)
    return {**command, "params": {**params, "ice_servers": redacted}}


# A `"username": "..."` / `"credential": "..."` pair inside the params TEXT of an audit row, for
# the one case operator_view cannot reach: params cut at AUDIT_PARAMS_MAX_CHARS mid-object,
# which no longer parses. The closing quote is optional because the cut can land inside the
# value itself, and a half-credential is still most of one.
_ICE_SECRET_TEXT = re.compile(
    r'"(?:' + "|".join(_ICE_SECRET_KEYS) + r')":\s*"(?:[^"\\]|\\.)*(?:"\s*,?\s*|$)')


def redact_audit_detail(action, detail):
    """An audit row's decoded `detail` as the console may show it: an `issue_command` row's
    params put through operator_view, so a TURN username and credential never come back out.

    **Why this exists although create_command already redacts (issue #199).** Every
    `issue_command` row written before hub 1.176.0 holds a start_remote_session's params
    verbatim, credential included, and is readable by anyone holding `view_security_audit`.
    scrub_audit_ice_credentials rewrites those rows once at startup; this is the second
    layer, so that a DB the scrub never ran on -- a restored backup, a scrub that failed and
    was logged -- still never shows one. Applied in _decode_audit_row, the one place audit rows
    are turned into what a caller sees, rather than in audit_web, so the assistant's
    `audit_log` tool and any later reader inherit it without having to remember to.

    `detail["params"]` is a JSON *string*, cut at AUDIT_PARAMS_MAX_CHARS. Whole, it goes
    through operator_view and back to the same sorted text create_command writes today; cut,
    it falls back to _ICE_SECRET_TEXT over the part from `ice_servers` on, so a credential
    that happened to land before the cut is not let through just because the JSON broke.
    Only from `ice_servers` on: a `username` key elsewhere -- a user-management command's
    own params -- is not a TURN secret and an audit row that hid it would be lying.
    Returns `detail` itself (the same object) when there is nothing to redact, which is what
    lets the scrub tell "changed" from "already clean" without comparing text.
    """
    if action != "issue_command" or not isinstance(detail, dict):
        return detail
    raw = detail.get("params")
    if not isinstance(raw, str) or "ice_servers" not in raw:
        return detail
    try:
        parsed = json.loads(raw)
    except ValueError:
        parsed = None
    if isinstance(parsed, dict):
        servers = parsed.get("ice_servers")
        if not isinstance(servers, list) or not any(
                isinstance(s, dict) and any(k in s for k in _ICE_SECRET_KEYS) for s in servers):
            return detail
        cleaned = json.dumps(operator_view({"params": parsed})["params"], sort_keys=True)
    else:
        start = raw.index("ice_servers")
        tail = _ICE_SECRET_TEXT.sub("", raw[start:])
        if tail == raw[start:]:
            return detail
        # A pair removed from the end of an object leaves "..., }" behind; tidy it so what an
        # operator reads is still recognisably the shape that was stored.
        cleaned = raw[:start] + re.sub(r",\s*}", "}", tail)
    return {**detail, "params": cleaned}


def scrub_audit_ice_credentials(conn):
    """Strip TURN usernames and credentials out of the `issue_command` rows written before
    hub 1.176.0 (issue #199), in place. Returns how many rows were rewritten.

    **The audit log is append-only, and this is the one deliberate exception.** Nothing in it
    is hash-chained or signed -- there is no prev_hash, no tamper seal -- so rewriting a row's
    detail breaks no integrity check, and leaving a working relay credential in a table that
    every `view_security_audit` holder (and every DB backup) can read is the worse outcome.
    Only the two secret keys go: actor, ts, target, command id, type and the relay URLs all
    stay, which is the part of the row that is evidence. If the log ever gains a hash chain,
    this function has to go and redact_audit_detail alone carries the guarantee.

    Idempotent and cheap when there is nothing to do: the LIKE prefilter picks only rows that
    still mention both `ice_servers` and a secret key, and a scrubbed row no longer matches,
    so every boot after the first reads no row at all. Rejected: a migration-marker table to
    skip even the scan -- fleet.db has no such table, and inventing one for a single LIKE over
    one action was more schema than the problem.
    """
    rows = conn.execute(
        "SELECT id, action, detail_json FROM audit_log WHERE action = 'issue_command' "
        "AND detail_json LIKE '%ice\\_servers%' ESCAPE '\\' "
        "AND (detail_json LIKE '%credential%' OR detail_json LIKE '%username%')"
    ).fetchall()
    rewritten = 0
    for row in rows:
        try:
            detail = json.loads(row["detail_json"])
        except (TypeError, ValueError):
            continue
        cleaned = redact_audit_detail(row["action"], detail)
        if cleaned is detail:
            continue
        conn.execute("UPDATE audit_log SET detail_json = ? WHERE id = ?",
                     (json.dumps(cleaned, sort_keys=True), row["id"]))
        rewritten += 1
    return rewritten


# ================================
# FAVORITES (saved commands / scripts)
# ================================
FAVORITE_NAME_MAX_CHARS = 120


def _favorite_row(row):
    fav = dict(row)
    fav["params"] = json.loads(fav.pop("params_json"))
    fav["shared"] = bool(fav["shared"])
    return fav


def _validate_favorite(name, command_type, params):
    """Validate a favorite's command contract and reject commands that are unsafe to replay.

    Shared by create and update. The type and parameter checks mirror `create_command`; the
    replay checks are intentionally stricter because one-shot and machine-specific commands
    are valid to issue now but not to save for another target or time.
    """
    name = str(name or "").strip()
    if not name:
        raise ValueError("name is required")
    if len(name) > FAVORITE_NAME_MAX_CHARS:
        raise ValueError(f"name must be {FAVORITE_NAME_MAX_CHARS} characters or fewer")
    if command_type not in ALL_COMMANDS:
        raise ValueError(f"unknown command type: {command_type!r}")
    if command_type in SESSION_CONTROL_COMMANDS:
        # These steer a live shell session; there is nothing reusable to save.
        raise ValueError(f"{command_type!r} commands cannot be saved as a favorite")
    if command_type in SCHEDULED_COMMANDS:
        # The scheduler owns these -- a saved copy would carry a stale deployment id.
        raise ValueError(f"{command_type!r} commands are issued by the deployment "
                         f"scheduler and cannot be saved as a favorite")
    if command_type in REMOTE_CONTROL_COMMANDS:
        # These carry a one-shot session id + single-use TURN credentials; a saved copy
        # would point at a dead session.
        raise ValueError(f"{command_type!r} commands start a live remote session and "
                         f"cannot be saved as a favorite")
    if command_type in VIRTUAL_DISPLAY_COMMANDS:
        # install_virtual_display pins a payload DIGEST captured when the operator clicked;
        # a favorite saved today would still be pinning it after the driver is re-uploaded,
        # and would then fail the download's hash check on every machine it was replayed
        # against. The other two ride along so the Remote tab stays the single way in.
        raise ValueError(f"{command_type!r} commands are issued from the Remote tab and "
                         f"cannot be saved as a favorite")
    if command_type in UNSAVEABLE_FIRMWARE_COMMANDS:
        # Carries a change id belonging to one machine and one already-issued set of writes.
        raise ValueError(f"{command_type!r} commands are issued from the Firmware tab and "
                         f"cannot be saved as a favorite")
    if command_type in UNSAVEABLE_WAKE_COMMANDS:
        # Aimed at a RELAY and carrying somebody else's MAC and broadcast address, resolved
        # when the scheduler picked that peer. Replayed later against a different machine it
        # would broadcast onto the wrong subnet and report success. `prepare_wake` is
        # deliberately absent from this list -- it carries nothing machine-specific.
        raise ValueError(f"{command_type!r} commands carry another machine's address and "
                         f"cannot be saved as a favorite; wake machines from the console "
                         f"instead")
    if command_type in UNSAVEABLE_DISCOVERY_COMMANDS:
        # Carries a scan id that is finished before anybody could replay it, and a subnet
        # that belongs to the machine it was issued to. Replayed elsewhere it would ARP a
        # range that machine is not on -- which answers with nothing and reads as an empty
        # network rather than as a question that could not be asked.
        raise ValueError(f"{command_type!r} commands name one subnet the target machine is "
                         f"on and cannot be saved as a favorite; sweep from the machine's "
                         f"Network card instead")
    if command_type in PROCESS_COMMANDS:
        # Carries a PID, and Windows recycles those within minutes. A favorite replayed
        # tomorrow would not end the process the operator saved it for -- it would end
        # whichever process inherited that id, on whichever machine it was aimed at.
        raise ValueError(f"{command_type!r} commands name one process by id and cannot be "
                         f"saved as a favorite; end processes from the machine's Processes "
                         f"card instead")
    if command_type in FILE_COMMANDS:
        # Three of the five carry a one-shot id -- a listing request, a transfer row -- that
        # is finished or pruned by the time a favorite is replayed, so the machine would do
        # the work and have nowhere to report it. `file_operation` and `open_item` carry no
        # id, and are here for the other reason: they name absolute paths on ONE machine's
        # disk, and a saved "delete C:\\Temp\\build" replayed against whichever PC an
        # operator picked next is a deletion nobody looked at first. The explorer confirms every one of these against a
        # listing the operator is looking at, and that is where they belong.
        raise ValueError(f"{command_type!r} commands name paths on one machine's disk and "
                         f"cannot be saved as a favorite; use the Files tool instead")
    if command_type in LOCATION_COMMANDS:
        # The only entry in this list refused for a REASON THAT IS NOT ABOUT ITS PARAMS -- it
        # has none. A favorite is replayed through /api/fleet/commands, which is gated on
        # ISSUE_COMMANDS, so a saveable locate would be a way around the capability that
        # exists to keep "may reboot a PC" from meaning "may find out where an employee is".
        # See permissions.LOCATE_DEVICE.
        raise ValueError(f"{command_type!r} is gated on the 'locate_device' capability and "
                         f"cannot be saved as a favorite; locate a device from its own page "
                         f"instead")
    if command_type in WIPE_COMMANDS:
        # The same argument as location, at the other end of the blast-radius scale. A favorite
        # is a saved command replayed against whichever machine an operator picked next, and a
        # saved factory reset is precisely the shape of accident this feature must not make
        # possible. Wiping requires the machine's name typed out on its own page.
        raise ValueError(f"{command_type!r} is gated on the 'wipe_device' capability and "
                         f"cannot be saved as a favorite; lock or wipe a device from its own "
                         f"page instead")
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")
    return name, params


def list_favorites(db_path, email):
    """This operator's own favorites plus anything a teammate marked shared, newest
    first. `owned` tells the console which rows this user may edit or delete."""
    email = str(email or "").strip()
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, owner_email, name, command_type, params_json, shared, "
            "       created_at, updated_at "
            "FROM fleet_favorites WHERE owner_email = ? OR shared = 1 "
            "ORDER BY updated_at DESC",
            (email,),
        ).fetchall()
    favorites = []
    for row in rows:
        fav = _favorite_row(row)
        fav["owned"] = fav["owner_email"] == email
        favorites.append(fav)
    return favorites


def create_favorite(db_path, email, name, command_type, params, shared=False):
    """Save a command as a favorite for `email`. Returns its id."""
    email = str(email or "").strip()
    if not email:
        raise ValueError("owner email is required")
    name, params = _validate_favorite(name, command_type, params)

    favorite_id = uuid.uuid4().hex
    now = int(time.time())
    try:
        with get_conn(db_path) as conn:
            conn.execute(
                "INSERT INTO fleet_favorites(id, owner_email, name, command_type, "
                "params_json, shared, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (favorite_id, email, name, command_type,
                 json.dumps(params, sort_keys=True), 1 if shared else 0, now, now),
            )
    except sqlite3.IntegrityError:
        # The unique (owner, name) index. Surfaced as ValueError so the HTTP layer
        # answers 400 rather than leaking a driver error as a 500.
        raise ValueError(f"you already have a favorite named {name!r}")
    audit(db_path, actor=email, action="create_favorite", level=LEVEL_INFO, target=name,
          detail={"favorite_id": favorite_id, "type": command_type, "shared": bool(shared)})
    return favorite_id


def update_favorite(db_path, favorite_id, email, name=None, command_type=None,
                    params=None, shared=None):
    """Edit a favorite. Owner-only: a shared favorite is readable by the team but still
    belongs to whoever made it. Only the fields passed are changed."""
    favorite_id = str(favorite_id)
    email = str(email or "").strip()
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT owner_email, name, command_type, params_json, shared "
            "FROM fleet_favorites WHERE id = ?",
            (favorite_id,),
        ).fetchone()
        if row is None:
            raise KeyError("unknown favorite")
        if row["owner_email"] != email:
            raise PermissionError("only the owner can change this favorite")

        new_name = row["name"] if name is None else name
        new_type = row["command_type"] if command_type is None else command_type
        new_params = json.loads(row["params_json"]) if params is None else params
        new_name, new_params = _validate_favorite(new_name, new_type, new_params)
        new_shared = row["shared"] if shared is None else (1 if shared else 0)

        try:
            conn.execute(
                "UPDATE fleet_favorites SET name = ?, command_type = ?, params_json = ?, "
                "shared = ?, updated_at = ? WHERE id = ?",
                (new_name, new_type, json.dumps(new_params, sort_keys=True),
                 new_shared, int(time.time()), favorite_id),
            )
        except sqlite3.IntegrityError:
            raise ValueError(f"you already have a favorite named {new_name!r}")
    audit(db_path, actor=email, action="update_favorite", level=LEVEL_INFO, target=new_name,
          detail={"favorite_id": favorite_id, "shared": bool(new_shared)})


def delete_favorite(db_path, favorite_id, email):
    favorite_id = str(favorite_id)
    email = str(email or "").strip()
    with get_conn(db_path) as conn:
        row = conn.execute(
            "SELECT owner_email, name FROM fleet_favorites WHERE id = ?", (favorite_id,)
        ).fetchone()
        if row is None:
            raise KeyError("unknown favorite")
        if row["owner_email"] != email:
            raise PermissionError("only the owner can delete this favorite")
        conn.execute("DELETE FROM fleet_favorites WHERE id = ?", (favorite_id,))
    audit(db_path, actor=email, action="delete_favorite",
          level=LEVEL_INFO, target=row["name"],
          detail={"favorite_id": favorite_id})


def list_commands(db_path, machine=None, limit=100):
    """Recent commands, newest first, optionally scoped to one machine."""
    sql = "SELECT id, machine, type, issued_by, created_at, status FROM commands"
    params = []
    if machine:
        sql += " WHERE machine = ?"
        params.append(str(machine).strip())
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(int(limit))
    with get_conn(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]
