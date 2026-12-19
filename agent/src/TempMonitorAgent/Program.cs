using Serilog;
using TempMonitorAgent;
using TempMonitorAgent.Backup;
using TempMonitorAgent.Bios;
using TempMonitorAgent.Fleet;
using TempMonitorAgent.Fleet.Executors;
using TempMonitorAgent.Fleet.Shell;
using FleetHub.Shared.Pty;
using TempMonitorAgent.Files;
using TempMonitorAgent.Localization;
using TempMonitorAgent.Network;
using TempMonitorAgent.Remote;
using TempMonitorAgent.State;
using TempMonitorAgent.Telemetry;
using TempMonitorAgent.Tickets;
using TempMonitorAgent.Update;
using TempMonitorAgent.UserMessage;
using TempMonitorAgent.Watchdog;

// Remote view/control (roadmap #2): the service session-injects THIS SAME BINARY with
// --remote-helper <session-file> into the interactive desktop. That process is not a service
// -- it must not build the Windows Service host or start the telemetry loop -- so branch to
// the helper before anything else touches the service's logger or host.
//
// Every process below that puts a window in front of a person picks its language first
// (Localization/AgentLanguage): the helpers run as SYSTEM, so they read the session USER's
// choice and Windows language, not SYSTEM's.
if (RemoteHelper.TryGetSessionFileArg(args) is { } remoteSessionFile)
{
    AgentLanguage.UseSessionUserLanguage();
    return RemoteHelper.Run(remoteSessionFile);
}

// A rule's message to the person at the PC. Same shape and same reason as the remote helper
// above: session 0 has no desktop, so a dialog created there is created onto nothing. The
// service session-injects this binary with --show-message <request-file>; this process shows
// the dialog and writes the answer beside the request.
if (MessageHelper.TryGetRequestFileArg(args) is { } messageRequestFile)
{
    AgentLanguage.UseSessionUserLanguage();
    return MessageHelper.Run(messageRequestFile);
}

// The ticket tray (roadmap #31). Started by the service AS THE SIGNED-IN USER, not injected,
// and it lives for the whole session -- see Tickets/TrayApp. Branched here, before the logger
// and the %ProgramData% hardening below, because a user can write neither and must not.
if (TrayApp.IsTrayLaunch(args))
{
    AgentLanguage.UseCurrentUserLanguage();
    return TrayApp.Run();
}

// Standalone capture+encode self-test (roadmap #2, phase 2): writes an Annex-B .h264 file so
// the DXGI/GDI capture and H.264 encoder can be validated on real hardware with no hub.
if (RemoteHelper.TryGetCaptureTestArgs(args) is { } captureTestArgs)
    return RemoteHelper.RunCaptureSelfTest(captureTestArgs);

// Desktop-tracking diagnostic: prints the input desktop as it changes, and whether this
// process can actually attach to it. Everything about capturing the lock screen rests on that
// working, so it gets a way to be tested on its own before a full session is involved.
if (RemoteHelper.IsDesktopProbe(args))
    return RemoteHelper.RunDesktopProbe(args);
if (RemoteHelper.IsRecordingBadgeTest(args))
    return RemoteHelper.RunRecordingBadgeTest(args);

// Rotating file log under %ProgramData% so field issues on client machines are
// diagnosable. Console sink too,
// useful when run interactively for testing.
// Created AND re-ACLed before the first write: the inherited ACL from C:\ProgramData lets
// any local user create files in here and in every subdirectory below it, which is a
// privilege-escalation primitive against the self-updater's staging dir. See StateDirectory.
Directory.CreateDirectory(AgentConfig.ProgramDataDir);
var aclNote = StateDirectory.Harden(AgentConfig.ProgramDataDir);
Log.Logger = new LoggerConfiguration()
    .MinimumLevel.Information()
    .WriteTo.File(
        AgentConfig.LogPath,
        rollOnFileSizeLimit: true,
        fileSizeLimitBytes: 1_000_000,
        retainedFileCountLimit: 4,
        shared: true,
        outputTemplate: "{Timestamp:yyyy-MM-dd HH:mm:ss} {Level:u3} {Message:lj}{NewLine}{Exception}")
    .CreateLogger();

// Resolved during the ProgramDataDir touch above, before the logger existed.
if (AgentConfig.TakeMigrationNote() is { Length: > 0 } note) Log.Information("{Note}", note);
if (aclNote is { Length: > 0 }) Log.Information("{Note}", aclNote);
// The enrollment token, readable by every local user on an agent installed before roadmap
// #29. Re-ACLed on every start rather than once, so there is no migration state to keep.
var identityNote = AgentState.HardenIdentityFile();
if (identityNote is { Length: > 0 }) Log.Warning("{Note}", identityNote);

try
{
    var builder = Host.CreateApplicationBuilder(args);

    // FleetHubAgent since the 2026-10-12 rename, but **this does not have to match the
    // registration**: for an own-process service the SCM ignores the name handed to
    // StartServiceCtrlDispatcher, so a PC still registered as TempMonitorAgent (not
    // re-installed since) runs this binary unchanged. It only names the event-log source.
    // The registration itself is agent-install.ps1's job -- see the note there for why
    // self-update does not migrate it.
    builder.Services.AddWindowsService(o => o.ServiceName = "FleetHubAgent");
    builder.Services.AddSerilog();

    // Core state + telemetry
    builder.Services.AddSingleton<AgentState>();
    builder.Services.AddSingleton<ISensorSource, SensorReader>();
    // Installs a missing PawnIO driver from the service, not the installer (roadmap #33).
    builder.Services.AddSingleton<PawnIoInstaller>();
    builder.Services.AddSingleton(sp =>
        SystemInfo.Read(sp.GetRequiredService<ILoggerFactory>().CreateLogger("SystemInfo")));
    builder.Services.AddSingleton<TelemetryReporter>();

    // Fleet command channel
    builder.Services.AddSingleton<FleetClient>();
    builder.Services.AddSingleton<TempMonitorAgent.Update.SelfUninstaller>();
    // DeployPackageExecutor takes the downloader as an interface (so its verify/run/detect
    // logic is testable without a hub); FleetClient is the real implementation, and must
    // resolve to the SAME singleton that holds this agent's enrollment token.
    builder.Services.AddSingleton<IPackageDownloader>(sp => sp.GetRequiredService<FleetClient>());
    builder.Services.AddSingleton<CommandDispatcher>();
    // Persistent interactive shells live here (singleton, disposed at host shutdown).
    builder.Services.AddSingleton<ShellSessionManager>();
    // ConPTY terminals (the interactive Terminal tab). Same lifetime reasoning as above --
    // a session outlives the command that opened it only in the sense that the command IS
    // the session, so the registry must be a singleton the host disposes.
    builder.Services.AddSingleton<PtySessionManager>();
    // ShellOpenExecutor takes the pty endpoints as an interface (testable without a hub);
    // it must resolve to the SAME FleetClient singleton that holds the enrollment token.
    builder.Services.AddSingleton<IPtyChannel>(sp => sp.GetRequiredService<FleetClient>());
    builder.Services.AddSingleton<ICommandExecutor, RestartExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, ShutdownExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, RenameExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, GpUpdateExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, InstallAppExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, RunScriptExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, DeployPackageExecutor>();
    // Per-PC file backups (roadmap #1b). Takes FleetClient directly rather than through an
    // interface: unlike the package downloader there is nothing to fake usefully — the
    // testable parts (path expansion, the envelope) are separate classes with their own
    // tests, and what remains here is I/O against a real filesystem.
    builder.Services.AddSingleton<ICommandExecutor, BackupFilesExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, RestoreFilesExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, ShellInputExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, ShellSignalExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, ShellResetExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, ShellOpenExecutor>();
    // Remote view/control (roadmap #2): session-injects the capture/control helper.
    builder.Services.AddSingleton<ICommandExecutor, StartRemoteSessionExecutor>();
    // Virtual display for headless machines: without a display output there is nothing for
    // Desktop Duplication to duplicate, so a monitorless box streams a black screen.
    builder.Services.AddSingleton<ICommandExecutor, InstallVirtualDisplayExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, UninstallVirtualDisplayExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, SetVirtualDisplayModeExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, RefreshRemoteInventoryExecutor>();
    // Firmware (roadmap #9), in three parts: re-read the settings inventory on demand, write
    // settings and verify them by re-reading, and flash the BIOS itself. update_bios is no
    // longer stubbed -- see UpdateBiosExecutor, which stages the manufacturer's own image and
    // deliberately does not reboot or claim success, because the flash happens during POST.
    builder.Services.AddSingleton<ICommandExecutor, RefreshBiosInventoryExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, SetBiosSettingsExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, UpdateBiosExecutor>();
    // Wake-on-LAN (roadmap #10). wake_machine is the odd one in this whole list: it is about
    // ANOTHER machine -- the hub hands it to an awake peer on a sleeping PC's subnet, because
    // a hub-sent broadcast reaches only the hub's own segment. prepare_wake is its
    // precondition half, turning this machine's own wake flags on and Fast Startup off.
    builder.Services.AddSingleton<ICommandExecutor, WakeMachineExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, PrepareWakeExecutor>();
    // Network discovery (roadmap #18), and the third command in this list whose subject is
    // not this machine: it ARPs one of the subnets this PC is already on and reports what
    // answered. ARP rather than ping because a Windows PC at default firewall settings does
    // not answer ICMP from an unknown host, so a ping sweep finds the printers and misses
    // exactly the machines a shadow-IT hunt is about.
    builder.Services.AddSingleton<ICommandExecutor, NetworkSweepExecutor>();
    // The machine Processes card. There is no list_processes executor to go with these:
    // reading the list is not a command at all, it rides the heartbeat while an operator has
    // the card open (see Telemetry/ProcessReporter). These two are the half that CHANGES the
    // machine, and both refuse a pid whose process no longer answers to the name the operator
    // clicked -- see ProcessGuard.
    builder.Services.AddSingleton<ICommandExecutor, KillProcessExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, RestartProcessExecutor>();
    // Messages to the person at the PC (rules engine). The only command whose subject is a
    // human: it session-injects a dialog and reports back which button was pressed, which the
    // hub maps onto follow-up actions. The agent deliberately never learns what a button
    // means -- see ShowMessageExecutor.
    builder.Services.AddSingleton<ICommandExecutor, ShowMessageExecutor>();
    // Probe collection for the rules engine: read one specific registry value, file version
    // or WMI property that no regular telemetry carries. Four of its five kinds cannot change
    // the machine; the fifth (script) is gated behind a hub setting that starts off.
    builder.Services.AddSingleton<ICommandExecutor, CollectProbeExecutor>();
    // The remote file explorer. Note that listing IS a command here, unlike the process
    // list above: browsing is human-paced (one click, one listing, no poll behind it), and
    // "who opened this folder, and when" is a question the hub's audit trail should be able
    // to answer -- see hub/files.py's FILE_COMMANDS. The listing itself is POSTed to the hub
    // rather than returned as command output, because a folder of two thousand entries does
    // not belong in a terminal transcript.
    builder.Services.AddSingleton<ICommandExecutor, ListDirectoryExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, FileOperationExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, FetchFileExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, PushFileExecutor>();
    // The live folder copy between two PCs (hub/folder_relay.py). A pair, because each end
    // is its own command on its own machine; the hub relays the bytes between them.
    builder.Services.AddSingleton<ICommandExecutor, StreamSendExecutor>();
    builder.Services.AddSingleton<ICommandExecutor, StreamReceiveExecutor>();
    // Opening is the one file command that does not touch the disk: it starts something,
    // either as the signed-in user on their own desktop or as SYSTEM with no desktop at all.
    // The operator names which; see OpenItemExecutor for why that is not a default.
    builder.Services.AddSingleton<ICommandExecutor, OpenItemExecutor>();
    // "Scan now" for the folder sizes (roadmap #27). It only moves the daily clock; the scan
    // itself runs on the inventory loop's schedule and reports by its own POST.
    builder.Services.AddSingleton<ICommandExecutor, TempMonitorAgent.DiskUsage.ScanDiskUsageExecutor>();
    // Patch installs (roadmap #14). Note what this executor does NOT do: it never reports an
    // update as installed. It stages what it can and asks for a restart; the hub decides the
    // outcome later by observing that the machine has stopped offering the update. See
    // InstallPatchesExecutor and hub/patches.py confirm_from_inventory.
    builder.Services.AddSingleton<ICommandExecutor, TempMonitorAgent.Patch.InstallPatchesExecutor>();
    // Who installs Windows updates here (issue #140): FleetHub alone, or Windows as usual.
    // Queued by the hub's reconcile loop, never by hand; a PC whose policy belongs to GPO or
    // Intune is left untouched and reported as managed_elsewhere. See UpdateControl.
    builder.Services.AddSingleton<ICommandExecutor, TempMonitorAgent.Patch.SetUpdateControlExecutor>();
    builder.Services.AddSingleton<ICommandExecutor>(_ => new StubExecutor("install_driver"));

    // Self-healing watchdogs (roadmap #20). Not an executor: nothing in the command queue
    // drives this. The runner holds a document the heartbeat delivers, evaluates it on its own
    // loop in Worker, and reports afterwards -- which is the whole point of the item, since a
    // command would put the hub back in the path of a machine that may not be able to reach it.
    builder.Services.AddSingleton<IServiceControl, WindowsServiceControl>();
    builder.Services.AddSingleton<WatchdogRunner>();
    // Group Policy registry values (roadmap #32), on the watchdog's shape: a document the
    // heartbeat delivers, reconciled on its own loop in Worker.
    builder.Services.AddSingleton<TempMonitorAgent.GroupPolicy.IRegistryValueStore,
                                  TempMonitorAgent.GroupPolicy.RegistryValueStore>();
    // Since 3.49 the values go into the PC's local GPO, which Windows applies (phase 2).
    builder.Services.AddSingleton<TempMonitorAgent.GroupPolicy.ILocalGroupPolicy>(
        _ => new TempMonitorAgent.GroupPolicy.LocalGroupPolicy());
    builder.Services.AddSingleton(TimeProvider.System);
    builder.Services.AddSingleton<TempMonitorAgent.GroupPolicy.GroupPolicyRunner>();
    // And this PC's Administrative Templates, hashed on the same loop and uploaded when asked.
    builder.Services.AddSingleton(_ => new TempMonitorAgent.GroupPolicy.PolicyDefinitionsReader());

    // Self-update
    builder.Services.AddSingleton<SelfUpdater>();

    builder.Services.AddHostedService<Worker>();
    // Remote view/control (roadmap #2): brings the capture helper back when its Windows session
    // is destroyed (i.e. the moment an operator signs in at the logon screen), and hosts the
    // secure-attention pipe -- SendSAS is only honoured for a real service, which this is and
    // the session-injected helper is not.
    builder.Services.AddHostedService<RemoteSessionSupervisor>();
    // The ticket tray (roadmap #31): the pipe the trays talk to, and the loop that keeps one
    // running in every signed-in session while the hub has the tray switched on. The pipe
    // server reaches the hub through the SAME FleetClient singleton that holds the token --
    // the tray never sees it. A singleton as well as a hosted service, because FleetClient
    // hands it the heartbeat's ticket marker (wired below).
    builder.Services.AddSingleton<ITicketUplink>(sp => sp.GetRequiredService<FleetClient>());
    builder.Services.AddSingleton<TicketPipeServer>();
    builder.Services.AddSingleton<TraySupervisor>();
    builder.Services.AddHostedService(sp => sp.GetRequiredService<TraySupervisor>());

    var host = builder.Build();
    // Hand the watchdog runner to the heartbeat, which is where documents arrive (roadmap #20).
    // Done here rather than through FleetClient's constructor because FleetClient is a
    // dependency of nearly everything above and the runner is not: taking it in the ctor would
    // close a cycle that only resolution order keeps open. See FleetClient.Watchdogs.
    host.Services.GetRequiredService<FleetClient>().Watchdogs =
        host.Services.GetRequiredService<WatchdogRunner>();
    // Group Policy (roadmap #32), handed over the same way and for the same reason.
    host.Services.GetRequiredService<FleetClient>().GroupPolicy =
        host.Services.GetRequiredService<TempMonitorAgent.GroupPolicy.GroupPolicyRunner>();
    host.Services.GetRequiredService<FleetClient>().PolicyDefinitions =
        host.Services.GetRequiredService<TempMonitorAgent.GroupPolicy.PolicyDefinitionsReader>();
    // The self-uninstall (roadmap #30), handed over the same way and for the same reason.
    host.Services.GetRequiredService<FleetClient>().Uninstaller =
        host.Services.GetRequiredService<TempMonitorAgent.Update.SelfUninstaller>();
    // And the tray supervisor (roadmap #31), which the heartbeat's ticket marker goes to.
    host.Services.GetRequiredService<FleetClient>().Tickets =
        host.Services.GetRequiredService<TraySupervisor>();
    host.Run();
}
catch (Exception ex)
{
    Log.Fatal(ex, "Agent terminated unexpectedly");
}
finally
{
    Log.CloseAndFlush();
}

// The helper branch above returns its own exit code; the service path ends here. (host.Run
// blocks until the service stops, so reaching this is the normal, clean shutdown.)
return 0;
