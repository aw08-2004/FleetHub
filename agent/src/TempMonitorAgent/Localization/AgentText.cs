using System.Collections.Concurrent;
using System.Reflection;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace TempMonitorAgent.Localization;

/// <summary>
/// The words the agent puts on the screen of the person at the PC, in their language
/// (roadmap #7, agent half): the ticket tray and its two windows, the attended-consent
/// prompt, the recording badge and a rule message's countdown.
///
/// **The same design as the hub's i18n.py, on purpose.** One JSON catalog per language,
/// authored as nested objects and looked up by dotted key, `{name}` placeholders, `_`-prefixed
/// keys as authoring notes, a one/other plural split, and English as both the schema and the
/// fallback. The hub's operators already translate that format; a second format (.resx and
/// satellite assemblies) would have been a second thing to learn for the same three files.
/// The language list is the hub's too: `tests/test_agent_i18n.py` fails when the hub ships a
/// language the agent has no catalog for, so a PC can always be shown the language its
/// operator's console offers.
///
/// **Catalogs are embedded in the exe, not .resx satellites.** The agent is published as one
/// self-contained file and self-updates by swapping that file. A satellite assembly per
/// language would be a second file per language to ship, sign and swap, and a PC that updated
/// the exe but kept last month's satellites would show last month's words with nothing on
/// screen to say so -- the same stale-artifact trap i18n.py's docstring explains for `.mo`.
///
/// **No CultureInfo anywhere.** The csproj sets InvariantGlobalization, so CultureInfo cannot
/// name the person's language at all, and the Windows language is read from Windows itself
/// (<see cref="AgentLanguage"/>). This class is pure on purpose: it knows catalogs and codes,
/// nothing about registries or sessions, so its rules are testable on any machine.
///
/// **FALLBACK IS THE LOAD-BEARING PROPERTY**, exactly as on the hub. A key missing from
/// de.json renders the English string, never a raw `ticket.send` on a button; an unknown key
/// renders the key itself, which is a typo in the calling code and visibly wrong. Nothing here
/// throws: a consent prompt that cannot find its words must still be able to say Deny.
/// </summary>
public sealed class AgentText
{
    /// <summary>"No choice made -- follow Windows." Deliberately not a language, so it has no
    /// catalog and <see cref="IsSupported"/> is false for it, which is what makes
    /// <see cref="Resolve"/> fall past it. Same reason as the hub's AUTO: "unset" and
    /// "English" must be distinguishable, or a German PC whose user never opened the menu
    /// would be pinned to English.</summary>
    public const string Auto = "auto";

    /// <summary>The schema and the fallback: a key that is not in en.json does not exist.</summary>
    public const string DefaultLanguage = "en";

    /// <summary>The LogicalName prefix the csproj gives each embedded catalog.</summary>
    internal const string ResourcePrefix = "FleetHub.Locale.";

    private static readonly Regex Placeholder =
        new(@"\{(\w+)\}", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(100));
    private static readonly char[] SubtagSeparators = ['-', '_'];
    private static readonly ConcurrentDictionary<string, AgentText> Cache = new(StringComparer.Ordinal);
    private static readonly Lazy<IReadOnlyList<(string Code, string Name)>> AllLanguages = new(ListLanguages);
    private static volatile AgentText? _current;

    private readonly IReadOnlyDictionary<string, string> _strings;

    private AgentText(string language, IReadOnlyDictionary<string, string> strings)
    {
        Language = language;
        _strings = strings;
    }

    /// <summary>The language this catalog speaks, e.g. "de".</summary>
    public string Language { get; }

    /// <summary>The catalog every window in this process uses. English until
    /// <see cref="Use"/> says otherwise -- which is what a test, or a helper that could not
    /// read the person's language, gets.</summary>
    public static AgentText Current => _current ??= For(DefaultLanguage);

    /// <summary>Switch this process to <paramref name="language"/> (an unsupported code means
    /// English). Windows already on screen keep their words; the next one opened speaks the
    /// new language.</summary>
    public static void Use(string language) => _current = For(language);

    /// <summary>Every language there is a catalog for, English first, then by name. Read off
    /// the embedded resources rather than kept as a second list here: adding a language is
    /// adding its JSON file, and nothing else can fall out of step with it.</summary>
    public static IReadOnlyList<(string Code, string Name)> Languages => AllLanguages.Value;

    public static bool IsSupported(string? language) =>
        language is not null && Languages.Any(l => l.Code == language);

    /// <summary>
    /// Which language to show: the person's own choice if they made one that still exists,
    /// otherwise the first of Windows' display languages that has a catalog, otherwise
    /// English.
    ///
    /// Windows languages are BCP-47 tags ("de-DE", "es-419", "pt-BR") and are matched on the
    /// primary subtag, so a Swiss or Austrian German PC gets German and a Latin American
    /// Spanish one gets Spanish. The whole preference list is walked, not only its first
    /// entry: a person who reads Portuguese first and German second is better served in
    /// German than in English.
    /// </summary>
    public static string Resolve(string? choice, IEnumerable<string>? windowsLanguages)
    {
        var chosen = PrimarySubtag(choice);
        if (IsSupported(chosen)) return chosen!;
        foreach (var tag in windowsLanguages ?? [])
        {
            var primary = PrimarySubtag(tag);
            if (IsSupported(primary)) return primary!;
        }
        return DefaultLanguage;
    }

    /// <summary>"de-DE" -> "de", "ES_es" -> "es", "" -> null.</summary>
    internal static string? PrimarySubtag(string? tag)
    {
        if (string.IsNullOrWhiteSpace(tag)) return null;
        var primary = tag.Trim().Split(SubtagSeparators)[0].ToLowerInvariant();
        return primary.Length == 0 ? null : primary;
    }

    /// <summary>The catalog for <paramref name="language"/>: English overlaid with that
    /// language, merged once so a lookup never has to chain.</summary>
    public static AgentText For(string? language)
    {
        var code = IsSupported(language) ? language! : DefaultLanguage;
        return Cache.GetOrAdd(code, c =>
        {
            var merged = new Dictionary<string, string>(Read(DefaultLanguage), StringComparer.Ordinal);
            if (c != DefaultLanguage)
                foreach (var (key, value) in Read(c)) merged[key] = value;
            return new AgentText(c, merged);
        });
    }

    /// <summary>The string for <paramref name="key"/> with its placeholders filled in. An
    /// unmatched placeholder renders as itself rather than as nothing, so a translator's typo
    /// shows up as "{nmae}" instead of a sentence with a hole in it.</summary>
    public string T(string key, params (string Name, object? Value)[] args)
    {
        if (!_strings.TryGetValue(key, out var text)) return key;
        if (args.Length == 0) return text;
        try
        {
            return Placeholder.Replace(text, m =>
            {
                foreach (var (name, value) in args)
                    if (name == m.Groups[1].Value) return value?.ToString() ?? "";
                return m.Value;
            });
        }
        catch (RegexMatchTimeoutException)
        {
            // Cannot happen on a catalog string this short; if it ever does, a sentence with
            // its placeholders showing beats a window that throws.
            return text;
        }
    }

    /// <summary>One/other, split at exactly 1, with <c>{count}</c> filled in. Correct for
    /// en/es/de, like the hub's plural(); a language with more plural forms needs more than
    /// this before it gets a catalog.</summary>
    public string Plural(string key, int count, params (string Name, object? Value)[] args) =>
        T(key + (count == 1 ? ".one" : ".other"), [("count", count), .. args]);

    /// <summary>The language's own name for itself, e.g. "Deutsch".</summary>
    public static string Endonym(string language) =>
        Languages.FirstOrDefault(l => l.Code == language).Name ?? language;

    private static IReadOnlyList<(string Code, string Name)> ListLanguages()
    {
        var codes = typeof(AgentText).Assembly.GetManifestResourceNames()
            .Where(n => n.StartsWith(ResourcePrefix, StringComparison.Ordinal)
                        && n.EndsWith(".json", StringComparison.Ordinal))
            .Select(n => n[ResourcePrefix.Length..^".json".Length])
            .ToList();
        return codes
            .Select(c => (Code: c, Name: Read(c).GetValueOrDefault("language.name") ?? c))
            .OrderBy(l => l.Code == DefaultLanguage ? 0 : 1)
            .ThenBy(l => l.Name, StringComparer.OrdinalIgnoreCase)
            .ToList();
    }

    /// <summary>One catalog on its own, flattened to dotted keys. A missing or unreadable
    /// resource is an empty catalog -- the merge in <see cref="For"/> then shows English.</summary>
    internal static Dictionary<string, string> Read(string language)
    {
        var flat = new Dictionary<string, string>(StringComparer.Ordinal);
        try
        {
            using var stream = typeof(AgentText).Assembly
                .GetManifestResourceStream(ResourcePrefix + language + ".json");
            if (stream is null) return flat;
            using var doc = JsonDocument.Parse(stream);
            Flatten(doc.RootElement, "", flat);
        }
        catch (JsonException)
        {
            // A broken catalog must not take a window down with it: English fills the gap.
        }
        return flat;
    }

    private static void Flatten(JsonElement node, string prefix, Dictionary<string, string> into)
    {
        if (node.ValueKind != JsonValueKind.Object) return;
        foreach (var property in node.EnumerateObject())
        {
            // `_`-prefixed keys are notes for whoever opens the file (JSON has no comments).
            if (property.Name.StartsWith('_')) continue;
            var path = prefix + property.Name;
            if (property.Value.ValueKind == JsonValueKind.Object)
                Flatten(property.Value, path + ".", into);
            else if (property.Value.ValueKind == JsonValueKind.String)
                into[path] = property.Value.GetString() ?? "";
        }
    }
}
