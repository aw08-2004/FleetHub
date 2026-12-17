using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Principal;
using Microsoft.Win32;

namespace TempMonitorAgent.Localization;

/// <summary>
/// Which language the person at this PC reads, as Windows and the person themselves say.
/// The Windows half of <see cref="AgentText"/>: everything here touches the registry or a
/// Win32 call, and everything that decides is in AgentText.Resolve.
///
/// **Two kinds of process ask, and they must get the same answer.** The ticket tray runs AS
/// the signed-in user, so "the user" is simply HKCU and the process's own language list. The
/// remote helper (consent prompt, recording badge) and the rule-message helper run as SYSTEM
/// inside the user's session, where HKCU is SYSTEM's hive and the process's language list is
/// the machine's -- read naively, a German user on an English-installed PC would get a German
/// tray and an English consent prompt. So those helpers find the session's user and read
/// THEIR hive under HKEY_USERS: the same two values the tray reads through HKCU.
///
/// **The person's choice lives in their own registry hive** (HKCU\Software\FleetHub\Agent,
/// value Language), not in a file under %LOCALAPPDATA%. Both kinds of process can reach the
/// hive by one path (HKCU or HKU\&lt;sid&gt;); a file would need SYSTEM to work out the user's
/// profile folder first. It is per person, not per PC, because two people sharing a PC can
/// read different languages. *Rejected:* a hub setting per machine -- it would decide for the
/// person what language they read, and a shared PC has more than one person. Absent or
/// "auto" means "follow Windows".
///
/// **Nothing here throws.** Each read falls back to the next source and finally to English:
/// a consent prompt that cannot read the registry must still be able to say Deny.
/// </summary>
public static class AgentLanguage
{
    internal const string ChoiceKeyPath = @"Software\FleetHub\Agent";
    internal const string ChoiceValueName = "Language";

    /// <summary>For the tray, which runs as the signed-in user.</summary>
    public static void UseCurrentUserLanguage() => AgentText.Use(ForCurrentUser());

    /// <summary>For a SYSTEM helper inside a user's session. With nobody signed in (the logon
    /// screen, where the recording badge can still show) this is the PC's own language.</summary>
    public static void UseSessionUserLanguage() => AgentText.Use(ForSessionUser());

    public static string ForCurrentUser()
    {
        try
        {
            return AgentText.Resolve(ReadChoice(Registry.CurrentUser), ProcessUiLanguages());
        }
        catch (Exception e) when (e is not OutOfMemoryException)
        {
            return AgentText.DefaultLanguage;
        }
    }

    public static string ForSessionUser()
    {
        try
        {
            uint session;
            using (var self = Process.GetCurrentProcess()) session = (uint)self.SessionId;
            var sid = SessionUserSid(session);
            using var hive = sid is null ? null : Registry.Users.OpenSubKey(sid);
            var choice = hive is null ? null : ReadChoice(hive);
            IReadOnlyList<string> windows = hive is null ? [] : HiveUiLanguages(hive);
            // The process's own list last: as SYSTEM it is the machine's display language,
            // which is also what a user who never picked one is shown by Windows.
            return AgentText.Resolve(choice, [.. windows, .. ProcessUiLanguages()]);
        }
        catch (Exception e) when (e is not OutOfMemoryException)
        {
            return AgentText.DefaultLanguage;
        }
    }

    /// <summary>The person's own pick from the tray menu, or null for "follow Windows".</summary>
    public static string? ReadChoice(RegistryKey hive)
    {
        try
        {
            using var key = hive.OpenSubKey(ChoiceKeyPath);
            var value = key?.GetValue(ChoiceValueName) as string;
            return string.IsNullOrWhiteSpace(value) || value == AgentText.Auto ? null : value.Trim();
        }
        catch (Exception e) when (e is System.Security.SecurityException or UnauthorizedAccessException or IOException)
        {
            return null;
        }
    }

    /// <summary>The signed-in user's own pick, for the tray menu's tick.</summary>
    public static string? ReadCurrentUserChoice() => ReadChoice(Registry.CurrentUser);

    /// <summary>Save the signed-in user's pick (the tray's Language menu). <see cref="AgentText.Auto"/>
    /// removes it. Returns false if the hive refused, so the menu can leave its tick where it was.</summary>
    public static bool SaveChoice(string language)
    {
        try
        {
            if (language == AgentText.Auto)
            {
                using var existing = Registry.CurrentUser.OpenSubKey(ChoiceKeyPath, writable: true);
                existing?.DeleteValue(ChoiceValueName, throwOnMissingValue: false);
                return true;
            }
            if (!AgentText.IsSupported(language)) return false;
            using var key = Registry.CurrentUser.CreateSubKey(ChoiceKeyPath, writable: true);
            key.SetValue(ChoiceValueName, language, RegistryValueKind.String);
            return true;
        }
        catch (Exception e) when (e is System.Security.SecurityException or UnauthorizedAccessException or IOException)
        {
            return false;
        }
    }

    /// <summary>The display languages a user picked in Settings > Time &amp; language, read off
    /// their hive. PreferredUILanguages exists only once they changed it; MuiCached is what
    /// Windows itself resolved at sign-in and covers a user who never touched it.</summary>
    internal static IReadOnlyList<string> HiveUiLanguages(RegistryKey hive)
    {
        var found = new List<string>();
        foreach (var (path, name) in new[]
                 {
                     (@"Control Panel\Desktop", "PreferredUILanguages"),
                     (@"Control Panel\Desktop\MuiCached", "MachinePreferredUILanguages"),
                 })
        {
            try
            {
                using var key = hive.OpenSubKey(path);
                if (key?.GetValue(name) is string[] tags) found.AddRange(tags.Where(t => t.Length > 0));
                else if (key?.GetValue(name) is string one && one.Length > 0) found.Add(one);
            }
            catch (Exception e) when (e is System.Security.SecurityException or UnauthorizedAccessException or IOException)
            {
                // Try the next source.
            }
        }
        return found;
    }

    /// <summary>This process's display languages, best first, e.g. ["de-DE", "en-US"].
    /// GetUserPreferredUILanguages rather than CultureInfo.CurrentUICulture, which
    /// InvariantGlobalization pins to the invariant culture whatever Windows is set to.</summary>
    internal static IReadOnlyList<string> ProcessUiLanguages()
    {
        uint length = 0;
        if (!GetUserPreferredUILanguages(MUI_LANGUAGE_NAME, out _, null, ref length) || length == 0)
            return [];
        var buffer = new char[length];
        if (!GetUserPreferredUILanguages(MUI_LANGUAGE_NAME, out _, buffer, ref length))
            return [];
        return new string(buffer).Split('\0', StringSplitOptions.RemoveEmptyEntries);
    }

    /// <summary>The SID of the user signed in to <paramref name="sessionId"/>, or null. Their
    /// token first (a SYSTEM helper holds SeTcbPrivilege, which WTSQueryUserToken needs), then
    /// the session's account name, for a process that does not.</summary>
    internal static string? SessionUserSid(uint sessionId)
    {
        if (WTSQueryUserToken(sessionId, out var token))
        {
            try
            {
                using var identity = new WindowsIdentity(token);
                if (identity.User is { } user) return user.Value;
            }
            catch (Exception e) when (e is ArgumentException or System.Security.SecurityException)
            {
                // Fall through to the account name.
            }
            finally { CloseHandle(token); }
        }

        var name = SessionString(sessionId, WTSUserName);
        if (string.IsNullOrEmpty(name)) return null;
        var domain = SessionString(sessionId, WTSDomainName);
        try
        {
            var account = string.IsNullOrEmpty(domain) ? new NTAccount(name) : new NTAccount(domain, name);
            return ((SecurityIdentifier)account.Translate(typeof(SecurityIdentifier))).Value;
        }
        catch (SystemException)
        {
            // IdentityNotMappedException among them: an account the PC cannot look up.
            return null;
        }
    }

    private static string? SessionString(uint sessionId, int infoClass)
    {
        if (!WTSQuerySessionInformationW(IntPtr.Zero, sessionId, infoClass, out var buffer, out _))
            return null;
        try { return Marshal.PtrToStringUni(buffer); }
        finally { WTSFreeMemory(buffer); }
    }

    private const uint MUI_LANGUAGE_NAME = 0x8;
    private const int WTSUserName = 5;
    private const int WTSDomainName = 7;

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool GetUserPreferredUILanguages(
        uint flags, out uint numLanguages, char[]? languagesBuffer, ref uint languagesBufferLength);

    [DllImport("wtsapi32.dll", SetLastError = true)]
    private static extern bool WTSQueryUserToken(uint sessionId, out IntPtr token);

    [DllImport("wtsapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool WTSQuerySessionInformationW(
        IntPtr server, uint sessionId, int infoClass, out IntPtr buffer, out uint bytesReturned);

    [DllImport("wtsapi32.dll")]
    private static extern void WTSFreeMemory(IntPtr memory);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool CloseHandle(IntPtr handle);
}
