"""Unit tests for the Data Explorer MCP server.

Run from this directory with the project's virtual environment:
    python -m unittest -v

The network is never touched: `httpx.get` is replaced with a mock that returns a small
fixture dataset or raises the failure being tested. Set RUN_LIVE_TESTS=1 to also run one
smoke test against the real dataset on GitHub.
"""
import asyncio
import json
import os
import unittest
from unittest.mock import MagicMock, patch

import httpx
from mcp.server.fastmcp.exceptions import ToolError

import server

FIXTURE = [
    {
        "name": {"common": "Germany", "official": "Federal Republic of Germany"},
        "cca2": "DE", "cca3": "DEU",
        "altSpellings": ["DE", "Federal Republic of Germany", "Bundesrepublik Deutschland"],
        "capital": ["Berlin"], "region": "Europe", "subregion": "Western Europe",
        "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
        "languages": {"deu": "German"},
        "borders": ["AUT", "FRA"],
    },
    {
        "name": {"common": "Austria", "official": "Republic of Austria"},
        "cca2": "AT", "cca3": "AUT", "altSpellings": ["AT", "Österreich"],
        "capital": ["Vienna"], "region": "Europe", "subregion": "Central Europe",
        "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
        "languages": {"bar": "Austro-Bavarian German"},
        "borders": ["DEU"],
    },
    {
        "name": {"common": "France", "official": "French Republic"},
        "cca2": "FR", "cca3": "FRA", "altSpellings": ["FR"],
        "capital": ["Paris"], "region": "Europe", "subregion": "Western Europe",
        "currencies": {"EUR": {"name": "Euro", "symbol": "€"}},
        "languages": {"fra": "French"},
        "borders": ["DEU", "XXX"],  # XXX: unknown code, must not crash
    },
    {
        "name": {"common": "Guinea", "official": "Republic of Guinea"},
        "cca2": "GN", "cca3": "GIN", "altSpellings": ["GN"],
        "capital": ["Conakry"], "region": "Africa", "subregion": "Western Africa",
        "currencies": {"GNF": {"name": "Guinean franc", "symbol": "Fr"}},
        "languages": {"fra": "French"},
        "borders": [],
    },
    {
        "name": {"common": "Guinea-Bissau", "official": "Republic of Guinea-Bissau"},
        "cca2": "GW", "cca3": "GNB", "altSpellings": ["GW"],
        "capital": ["Bissau"], "region": "Africa", "subregion": "Western Africa",
        "currencies": {"XOF": {"name": "West African CFA franc", "symbol": "Fr"}},
        "languages": {"por": "Portuguese"},
        "borders": ["GIN"],
    },
    {
        "name": {"common": "Iceland", "official": "Iceland"},
        "cca2": "IS", "cca3": "ISL", "altSpellings": ["IS", "Ísland"],
        "capital": ["Reykjavik"], "region": "Europe", "subregion": "Northern Europe",
        "currencies": {"ISK": {"name": "Icelandic króna", "symbol": "kr"}},
        "languages": {"isl": "Icelandic"},
        "borders": [],
    },
    {
        # Like the real record: no capital, currencies, languages, or borders.
        "name": {"common": "Antarctica", "official": "Antarctica"},
        "cca2": "AQ", "cca3": "ATA", "altSpellings": ["AQ"],
        "capital": [], "region": "Antarctic", "subregion": "",
        "currencies": {}, "languages": {}, "borders": [],
    },
    {"name": "not a dict"},  # malformed record: must be skipped, not crash
    "not even a dict",
]


def fake_response(payload=None, status=200, text=None):
    """Build a real httpx.Response so raise_for_status() and json() behave as in production."""
    request = httpx.Request("GET", server.DATA_URL)
    if text is None:
        text = json.dumps(payload)
    return httpx.Response(status, text=text, request=request)


class ServerTestCase(unittest.TestCase):
    """Resets the module cache and mocks httpx.get with the fixture dataset."""

    def setUp(self):
        server._countries = None
        patcher = patch("server.httpx.get", return_value=fake_response(FIXTURE))
        self.mock_get = patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(setattr, server, "_countries", None)

    def fail_with(self, side_effect=None, response=None):
        """Make the next download fail with an exception or a bad response."""
        self.mock_get.side_effect = side_effect  # None clears an earlier exception
        if response is not None:
            self.mock_get.return_value = response


class SearchCountriesTests(ServerTestCase):

    def test_returns_name_capital_region_subregion(self):
        self.assertEqual(
            server.search_countries("germany"),
            [{"name": "Germany", "capital": "Berlin", "region": "Europe",
              "subregion": "Western Europe"}],
        )

    def test_matches_official_name_case_insensitively(self):
        result = server.search_countries("  FRENCH REP  ")
        self.assertEqual([r["name"] for r in result], ["France"])

    def test_respects_limit(self):
        self.assertEqual(len(server.search_countries("a", limit=2)), 2)
        self.assertEqual(len(server.search_countries("a", limit=50)), 7)

    def test_missing_capital_is_none(self):
        self.assertIsNone(server.search_countries("antarctica")[0]["capital"])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(server.search_countries("atlantis"), [])

    def test_empty_query(self):
        self.assertEqual(server.search_countries(""), [{"error": "query must not be empty"}])

    def test_whitespace_only_query(self):
        self.assertEqual(server.search_countries(" \t\n "), [{"error": "query must not be empty"}])

    def test_query_too_long(self):
        result = server.search_countries("x" * 101)
        self.assertIn("at most 100 characters", result[0]["error"])

    def test_non_string_query(self):
        self.assertEqual(
            server.search_countries(None),
            [{"error": "query must be a string, got NoneType"}],
        )

    def test_invalid_limits(self):
        for limit, expected in [
            (0, "limit must be between 1 and 50, got 0"),
            (-1, "limit must be between 1 and 50, got -1"),
            (51, "limit must be between 1 and 50, got 51"),
            (True, "limit must be an integer, got bool"),
            ("5", "limit must be an integer, got str"),
            (2.5, "limit must be an integer, got float"),
        ]:
            with self.subTest(limit=limit):
                self.assertEqual(server.search_countries("a", limit=limit), [{"error": expected}])

    def test_invalid_input_does_not_touch_network(self):
        server.search_countries("")
        server.search_countries("a", limit=0)
        self.mock_get.assert_not_called()


class GetCountryDetailsTests(ServerTestCase):

    def test_returns_full_details(self):
        self.assertEqual(
            server.get_country_details("Germany"),
            {
                "name": "Germany",
                "official_name": "Federal Republic of Germany",
                "cca3": "DEU",
                "currencies": [{"code": "EUR", "name": "Euro", "symbol": "€"}],
                "languages": [{"code": "deu", "name": "German"}],
                "borders": [
                    {"code": "AUT", "name": "Austria"},
                    {"code": "FRA", "name": "France"},
                ],
                "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg",
            },
        )

    def test_flag_url_uses_lowercase_code(self):
        self.assertTrue(server.get_country_details("france")["flag_url"].endswith("/fra.svg"))

    def test_lookup_by_official_name_codes_and_alt_spelling(self):
        for name in ["federal republic of germany", "DEU", "de", "Bundesrepublik Deutschland",
                     "  germany  "]:
            with self.subTest(name=name):
                self.assertEqual(server.get_country_details(name)["name"], "Germany")

    def test_exact_match_wins_over_partial(self):
        # "Guinea" is also a substring of "Guinea-Bissau", but it is an exact name.
        self.assertEqual(server.get_country_details("guinea")["name"], "Guinea")

    def test_unique_partial_match(self):
        self.assertEqual(server.get_country_details("bissau")["name"], "Guinea-Bissau")

    def test_ambiguous_partial_match_lists_all_candidates(self):
        self.assertEqual(
            server.get_country_details("republic"),
            {"error": "'republic' matches 5 countries; call again with one of the candidates",
             "candidates": ["Germany", "Austria", "France", "Guinea", "Guinea-Bissau"]},
        )

    def test_truncated_candidates_say_so(self):
        with patch.object(server, "MAX_CANDIDATES", 2):
            result = server.get_country_details("republic")
        self.assertEqual(result["candidates"], ["Germany", "Austria"])
        self.assertIn("(showing 2 of 5; or use search_countries)", result["error"])

    def test_unknown_border_code_falls_back_to_code(self):
        borders = server.get_country_details("France")["borders"]
        self.assertIn({"code": "XXX", "name": "XXX"}, borders)

    def test_country_without_currencies_languages_or_borders(self):
        result = server.get_country_details("Antarctica")
        self.assertEqual(
            (result["currencies"], result["languages"], result["borders"]), ([], [], [])
        )

    def test_island_has_no_borders(self):
        self.assertEqual(server.get_country_details("Iceland")["borders"], [])

    def test_country_not_found(self):
        self.assertEqual(
            server.get_country_details("Atlantis"),
            {"error": "no country found matching 'Atlantis'",
             "hint": "use search_countries to find the exact country name"},
        )

    def test_empty_and_whitespace_name(self):
        for name in ["", "   "]:
            with self.subTest(name=repr(name)):
                self.assertEqual(server.get_country_details(name), {"error": "name must not be empty"})

    def test_invalid_name_type_and_length(self):
        self.assertEqual(server.get_country_details(42), {"error": "name must be a string, got int"})
        self.assertIn("at most 100", server.get_country_details("y" * 101)["error"])
        self.mock_get.assert_not_called()


class DataSourceFailureTests(ServerTestCase):
    """Every expected network/data failure becomes a structured error on both tools."""

    CASES = [
        ("http_404", None, fake_response(text="Not Found", status=404),
         "the country data source returned HTTP 404; try again later"),
        ("http_500", None, fake_response(text="boom", status=500),
         "the country data source returned HTTP 500; try again later"),
        ("connect_error", httpx.ConnectError("Name or service not known"), None,
         "could not connect to the country data source (ConnectError); "
         "check the network connection and try again"),
        ("read_timeout", httpx.ReadTimeout("timed out"), None,
         "the country data source timed out after 30s; try again later"),
        ("connect_timeout", httpx.ConnectTimeout("timed out"), None,
         "the country data source timed out after 30s; try again later"),
        ("invalid_json", None, fake_response(text="<html>not json</html>"),
         "the country data source returned invalid JSON"),
        ("not_a_list", None, fake_response({"countries": []}),
         "the country data source returned an unexpected format (expected a list)"),
    ]

    def test_both_tools_return_structured_errors(self):
        for label, exc, response, message in self.CASES:
            with self.subTest(case=label):
                server._countries = None
                self.fail_with(side_effect=exc, response=response)
                self.assertEqual(server.search_countries("germany"), [{"error": message}])
                self.assertEqual(server.get_country_details("germany"), {"error": message})

    def test_failure_is_not_cached_and_next_call_retries(self):
        self.mock_get.side_effect = [httpx.ReadTimeout("timed out"), fake_response(FIXTURE)]
        self.assertIn("timed out", server.search_countries("germany")[0]["error"])
        self.assertEqual(server.search_countries("germany")[0]["name"], "Germany")
        self.assertEqual(self.mock_get.call_count, 2)

    def test_success_is_cached(self):
        server.search_countries("germany")
        server.get_country_details("france")
        server.search_countries("guinea")
        self.mock_get.assert_called_once()

    def test_fetch_uses_https_timeout_and_redirects(self):
        server.search_countries("germany")
        args, kwargs = self.mock_get.call_args
        self.assertTrue(args[0].startswith("https://"))
        self.assertEqual(kwargs, {"timeout": 30, "follow_redirects": True})


class McpProtocolTests(ServerTestCase):
    """Calls the tools through FastMCP, the way an MCP client does."""

    def test_both_tools_are_registered_with_schemas(self):
        tools = {t.name: t for t in asyncio.run(server.mcp.list_tools())}
        self.assertEqual(set(tools), {"search_countries", "get_country_details"})
        self.assertEqual(tools["search_countries"].inputSchema["required"], ["query"])
        self.assertEqual(tools["get_country_details"].inputSchema["required"], ["name"])

    def test_call_tool_returns_structured_content(self):
        _, structured = asyncio.run(server.mcp.call_tool("get_country_details", {"name": "DEU"}))
        self.assertEqual(structured["name"], "Germany")
        _, structured = asyncio.run(server.mcp.call_tool("search_countries", {"query": "guinea"}))
        self.assertEqual([r["name"] for r in structured["result"]], ["Guinea", "Guinea-Bissau"])

    def test_wrong_argument_types_are_rejected_not_coerced(self):
        for args in [{"query": "a", "limit": True}, {"query": "a", "limit": "5"},
                     {"query": 123}, {}]:
            with self.subTest(args=args):
                with self.assertRaises(ToolError):
                    asyncio.run(server.mcp.call_tool("search_countries", args))
        self.mock_get.assert_not_called()


@unittest.skipUnless(os.environ.get("RUN_LIVE_TESTS") == "1", "set RUN_LIVE_TESTS=1 to run")
class LiveSmokeTest(unittest.TestCase):
    """Hits the real dataset on GitHub, including the flag URL."""

    def setUp(self):
        server._countries = None

    def test_real_dataset(self):
        self.assertEqual(server.search_countries("germany")[0]["capital"], "Berlin")
        details = server.get_country_details("Germany")
        self.assertIn({"code": "AUT", "name": "Austria"}, details["borders"])
        flag = httpx.head(details["flag_url"], timeout=30, follow_redirects=True)
        self.assertEqual(flag.status_code, 200)


if __name__ == "__main__":
    unittest.main()
