using System.Text.Json.Nodes;
using TempMonitorAgent.Localization;
using TempMonitorAgent.Tickets;

namespace TempMonitorAgent.Tests;

/// <summary>
/// The agent's own words in the person's language (roadmap #7, agent half).
///
/// **The silent failure is a window that falls back to English, or to a raw key, on a PC that
/// is set to German.** Nothing crashes when that happens: a catalog that was not embedded, a
/// Windows language written as "de-CH" instead of "de", or a key that one catalog spells
/// differently all end in a perfectly working English window. So these tests pin the choice
/// (the person's pick beats Windows, a regional tag finds its language, an unsupported one is
/// skipped rather than ending the search) and pin that every catalog ships inside the exe with
/// every key the English one has. tests/test_agent_i18n.py checks the same catalogs against
/// the hub's language list from the Python side.
/// </summary>
public class AgentTextTests
{
    [Fact]
    public void EveryHubLanguageIsEmbedded()
    {
        var codes = AgentText.Languages.Select(l => l.Code).ToArray();
        Assert.Equal("en", codes[0]);
        Assert.Contains("de", codes);
        Assert.Contains("es", codes);
    }

    [Theory]
    [InlineData("en", "English")]
    [InlineData("de", "Deutsch")]
    [InlineData("es", "Español")]
    public void EachLanguageIsListedUnderItsOwnName(string code, string name) =>
        Assert.Equal(name, AgentText.Endonym(code));

    [Fact]
    public void ThePersonsPickBeatsWindows() =>
        Assert.Equal("es", AgentText.Resolve("es", ["de-DE"]));

    [Theory]
    [InlineData("de-CH", "de")]
    [InlineData("es-419", "es")]
    [InlineData("EN-gb", "en")]
    public void ARegionalWindowsLanguageFindsItsLanguage(string windows, string expected) =>
        Assert.Equal(expected, AgentText.Resolve(null, [windows]));

    [Fact]
    public void AnUnsupportedWindowsLanguageIsSkippedNotFinal() =>
        Assert.Equal("de", AgentText.Resolve(null, ["pt-BR", "de-AT", "en-US"]));

    [Theory]
    [InlineData(AgentText.Auto)]
    [InlineData("fr")]
    [InlineData("")]
    [InlineData(null)]
    public void AutoOrAnUnknownPickFollowsWindows(string? choice) =>
        Assert.Equal("de", AgentText.Resolve(choice, ["de-DE"]));

    [Fact]
    public void NothingSupportedMeansEnglish()
    {
        Assert.Equal("en", AgentText.Resolve(null, ["fr-FR", "pt-BR"]));
        Assert.Equal("en", AgentText.Resolve(null, null));
    }

    [Fact]
    public void PlaceholdersAreFilled()
    {
        var de = AgentText.For("de");
        Assert.Equal("Antwort der IT: Drucker", de.T("tray.replied_one", ("subject", "Drucker")));
    }

    [Fact]
    public void AnUnknownKeyShowsTheKeyAndAnUnknownLanguageIsEnglish()
    {
        Assert.Equal("no.such.key", AgentText.For("de").T("no.such.key"));
        Assert.Equal("en", AgentText.For("xx").Language);
    }

    [Fact]
    public void PluralsPickOneOrOther()
    {
        var en = AgentText.For("en");
        Assert.Contains("1 second", en.Plural("remote.denied_in", 1));
        Assert.Contains("5 seconds", en.Plural("remote.denied_in", 5));
    }

    [Theory]
    [InlineData("de")]
    [InlineData("es")]
    public void EveryCatalogHasEveryEnglishKey(string language)
    {
        var english = AgentText.Read("en");
        var other = AgentText.Read(language);
        var missing = english.Keys.Where(k => !other.ContainsKey(k)).ToArray();
        Assert.Empty(missing);
        var extra = other.Keys.Where(k => !english.ContainsKey(k)).ToArray();
        Assert.Empty(extra);
    }

    [Fact]
    public void AKnownServiceCodeIsWordedInThePersonsLanguage()
    {
        var answer = new JsonObject { ["ok"] = false, ["error"] = "Please wait a moment.", ["code"] = "rate_limited" };
        Assert.Equal(AgentText.For("de").T("ticket.error.too_many"), TicketForm.ErrorText(AgentText.For("de"), answer));
    }

    [Fact]
    public void AnUnknownServiceCodeKeepsTheServiceSentenceOnlyInEnglish()
    {
        var answer = new JsonObject { ["ok"] = false, ["error"] = "The hub said no.", ["code"] = "something_new" };
        Assert.Equal("The hub said no.", MyTicketsForm.ErrorText(AgentText.For("en"), answer));
        Assert.Equal(AgentText.For("es").T("tickets.error.refused"), MyTicketsForm.ErrorText(AgentText.For("es"), answer));
    }
}
