#!/usr/bin/env python3
"""To run these tests just execute this script."""

import json
import re
import unittest

from bs4 import BeautifulSoup

from robots import (
    consolidate,
    existing_key,
    default_value,
    default_values,
    get_agent_soups,
    json_to_caddy,
    json_to_haproxy,
    json_to_htaccess,
    json_to_lighttpd,
    json_to_nginx,
    json_to_table,
    json_to_txt,
    list_to_pcre,
    updated_robots_json,
)

class RobotsUnittestExtensions:
    def loadJson(self, pathname):
        with open(pathname, "rt") as f:
            return json.load(f)

    def assertEqualsFile(self, f, s):
        with open(f, "rt") as f:
            f_contents = f.read()

        return self.assertMultiLineEqual(f_contents.rstrip("\r\n"), s.rstrip("\r\n"))


class TestRobotsTXTGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_robots_txt_generation(self):
        robots_txt = json_to_txt(self.robots_dict)
        self.assertEqualsFile("test_files/robots.txt", robots_txt)


class TestTableMetricsGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 32768

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_table_generation(self):
        robots_table = json_to_table(self.robots_dict)
        self.assertEqualsFile("test_files/table-of-bot-metrics.md", robots_table)


class TestHtaccessGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_htaccess_generation(self):
        robots_htaccess = json_to_htaccess(self.robots_dict)
        self.assertEqualsFile("test_files/.htaccess", robots_htaccess)


class TestUserAgentPatternGeneration(unittest.TestCase):
    def test_agents_match_user_agents_by_prefix_or_substring(self):
        pattern = re.compile(
            list_to_pcre({"Spider": {}, "ExampleBot": {}}), re.IGNORECASE
        )

        self.assertIsNotNone(pattern.search("Spider"))
        self.assertIsNotNone(pattern.search("spider"))
        self.assertIsNotNone(pattern.search("Mozilla/5.0 ExampleBot/1.0"))

    def test_generated_regex_against_real_user_agents(self):
        from pathlib import Path
        robots_json_path = Path(__file__).parent.parent / "robots.json"
        if robots_json_path.exists():
            with open(robots_json_path, "rt", encoding="utf-8") as f:
                robots_dict = json.load(f)
        else:
            robots_dict = self.loadJson("test_files/robots.json")

        pattern = re.compile(list_to_pcre(robots_dict), re.IGNORECASE)

        user_agents = [
            "CCBot/2.0 (https://commoncrawl.org/faq/)",
            "Claude-User (claude-code/2.1.220; +https://support.anthropic.com/)",
            "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
            "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)",
            "Scrapy/2.16.0 (+https://scrapy.org)",
        ]

        for ua in user_agents:
            with self.subTest(user_agent=ua):
                self.assertIsNotNone(pattern.search(ua))

    def test_generated_regex_does_not_match_non_ai_user_agents(self):
        from pathlib import Path
        robots_json_path = Path(__file__).parent.parent / "robots.json"
        if robots_json_path.exists():
            with open(robots_json_path, "rt", encoding="utf-8") as f:
                robots_dict = json.load(f)
        else:
            robots_dict = self.loadJson("test_files/robots.json")

        pattern = re.compile(list_to_pcre(robots_dict), re.IGNORECASE)

        non_ai_user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
            "Mozilla/5.0 (compatible; Bingbot/2.0; +http://www.bing.com/bingbot.htm)",
            "curl/7.68.0",
            "Wget/1.20.3 (linux-gnu)",
            "NotCursor/1.0",
            "CursorNot/1.0",
            "NotScrapy/2.0",
            "ScrapyNot/2.0",
            "NotClaude/1.0",
            "ClaudeNot/1.0",
            "NotPerplexity/1.0",
            "NotAmazonbot/1.0",
            "NotApplebot/1.0",
            "NotBytespider/1.0",
            # Real-world user agents that embed a listed bot name mid-string.
            # These older Internet Explorer / Trident agents contain "SLCC1" or
            # "SLCC2" (a Windows licensing component), which spans the listed
            # agent "LCC". Reported in #208 and fixed by the word boundaries
            # added in #260; pinned here so the specific report cannot regress.
            "Mozilla/4.0 (compatible; MSIE 7.0; Windows NT 6.0; SLCC1; .NET CLR 2.0.50727; Media Center PC 5.0; .NET CLR 3.0.30729)",
            "Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1; Trident/4.0; SLCC2; .NET CLR 2.0.50727; Media Center PC 6.0)",
        ]

        for ua in non_ai_user_agents:
            with self.subTest(user_agent=ua):
                self.assertIsNone(pattern.search(ua))


class TestNginxConfigGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_nginx_generation(self):
        robots_nginx = json_to_nginx(self.robots_dict)
        self.assertEqualsFile("test_files/nginx-block-ai-bots.conf", robots_nginx)

class TestHaproxyConfigGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_haproxy_generation(self):
        robots_haproxy = json_to_haproxy(self.robots_dict)
        self.assertEqualsFile("test_files/haproxy-block-ai-bots.txt", robots_haproxy)

class TestRobotsNameCleaning(unittest.TestCase):
    def test_clean_name(self):
        from robots import clean_robot_name

        self.assertEqual(clean_robot_name("Perplexity‑User"), "Perplexity-User")

class TestCaddyfileGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_caddyfile_generation(self):
        robots_caddyfile = json_to_caddy(self.robots_dict)
        self.assertEqualsFile("test_files/Caddyfile", robots_caddyfile)

class TestLighttpdConfigGeneration(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def setUp(self):
        self.robots_dict = self.loadJson("test_files/robots.json")

    def test_lighttpd_generation(self):
        robots_lighttpd = json_to_lighttpd(self.robots_dict)
        self.assertEqualsFile("test_files/lighttpd-block-ai-bots.conf", robots_lighttpd)


class TestConsolidate(unittest.TestCase, RobotsUnittestExtensions):
    maxDiff = 8192

    def test_new_item(self):
        existing = {}
        self.assertEqual("George Jetson", consolidate(existing, "rosie", "operator", "George Jetson"))
        
    def test_ignores_defaults(self):
        existing = {"rosie": { "operator": "George Jetson"}}
        self.assertEqual("George Jetson", consolidate(existing, "rosie", "operator", default_value))
        
    def test_new_description(self):
        existing = {"rosie": { "description": default_value}}
        self.assertEqual("Rosie is the robot maid from The Jetsons, an American animated sitcom", 
                         consolidate(existing, "rosie", "description", "Rosie is the robot maid from The Jetsons, an American animated sitcom"))

class TestKnownAgentsUpdate(unittest.TestCase):
    def test_updates_curated_entries_and_skips_other_categories(self):
        existing = {
            "zBot": {"operator": "Unlisted operator"},
            "ExampleBot": {
                "operator": "Curated operator",
                "respect": "Yes",
                "frequency": "Daily",
                "has_name_and_version": True,
            },
        }
        soup = BeautifulSoup(
            """
            <div class="agent-links-section">
              <h2>AI Search Crawlers</h2>
              <a href="/agents/examplebot">
                <div class="agent-name">examplebot</div>
                <div class="description">Example crawler.</div>
              </a>
              <a href="/agents/alphabot">
                <div class="agent-name">AlphaBot</div>
                <div class="description">A crawler operated by Alpha Inc.</div>
              </a>
            </div>
            <div class="agent-links-section">
              <h2>Archivers</h2>
              <a href="/agents/archivebot"><div class="agent-name">ArchiveBot</div></a>
            </div>
            """,
            "html.parser",
        )

        updated = updated_robots_json(soup, existing)

        self.assertEqual(list(updated), ["AlphaBot", "ExampleBot", "zBot"])
        self.assertEqual(updated["AlphaBot"]["operator"], "Alpha Inc")
        self.assertEqual(updated["ExampleBot"], {
            "operator": "Curated operator",
            "respect": "Yes",
            "frequency": "Daily",
            "function": "AI Search Crawlers",
            "description": "Example crawler. More info can be found at https://knownagents.com/agents/examplebot",
            "has_name_and_version": True,
        })
        self.assertEqual(updated["zBot"], existing["zBot"])
        self.assertNotIn("function", existing["ExampleBot"])

    def test_follows_pagination_across_categories_and_updates_amazonbot(self):
        pages = {
            "https://knownagents.com/agents/?agent_type_url_slug=ai-data-scraper": """
                <div class="agent-links-section">
                  <h2>AI Data Scrapers</h2>
                  <a href="/agents/pageonebot">
                    <div class="agent-name">PageOneBot</div>
                    <div class="description">Page one crawler.</div>
                  </a>
                </div>
                <div class="pagination-control">
                  Page 1 of 2
                  <a href="/agents?page=2&amp;agent_type_url_slug=ai-data-scraper">Next →</a>
                </div>
            """,
            "https://knownagents.com/agents?page=2&agent_type_url_slug=ai-data-scraper": """
                <div class="agent-links-section">
                  <h2>AI Data Scrapers</h2>
                  <a href="/agents/amazonbot">
                    <div class="agent-name">Amazonbot</div>
                    <div class="description">Amazonbot is used for model training and service improvement.</div>
                  </a>
                </div>
                <div class="pagination-control">
                  <a href="/agents?agent_type_url_slug=ai-data-scraper">← Previous</a>
                  Page 2 of 2
                </div>
            """,
        }
        requested = []

        class FakeResponse:
            def __init__(self, text):
                self.text = text

            def raise_for_status(self):
                return None

        class FakeSession:
            def get(self, url, timeout=30):
                requested.append(url)
                return FakeResponse(pages.get(url, ""))

        soups = get_agent_soups(session=FakeSession())
        updated = updated_robots_json(
            soups,
            {
                "Amazonbot": {
                    "operator": "Amazon",
                    "respect": "Yes",
                    "function": "Assistant",
                    "frequency": "No explicit frequency provided.",
                    "description": "Service improvement and enabling answers for Alexa users.",
                }
            },
        )

        self.assertIn(
            "https://knownagents.com/agents/?agent_type_url_slug=ai-data-scraper",
            requested,
        )
        self.assertIn(
            "https://knownagents.com/agents?page=2&agent_type_url_slug=ai-data-scraper",
            requested,
        )
        self.assertIn("PageOneBot", updated)
        self.assertEqual(
            updated["Amazonbot"]["description"],
            "Amazonbot is used for model training and service improvement. More info can be found at https://knownagents.com/agents/amazonbot",
        )


class TestExistingKey(unittest.TestCase):
    def test_exact_match_wins(self):
        existing = {"Rosie": {}, "rosie": {}}
        self.assertEqual("rosie", existing_key(existing, "rosie"))

    def test_matches_ignoring_case(self):
        existing = {"Rosie": {"operator": "George Jetson"}}
        self.assertEqual("Rosie", existing_key(existing, "rosie"))

    def test_unknown_name_is_returned_unchanged(self):
        self.assertEqual("rosie", existing_key({}, "rosie"))


class TestPolicyTokenFiltering(unittest.TestCase):
    def test_usage_tokens_excluded_outside_robots_txt_and_table(self):
        sample = {
            "__usage_ai-training": {
                "operator": "Not applicable.",
                "respect": "Yes",
                "function": "AI Data Scrapers",
                "frequency": "Not applicable.",
                "description": "Policy token.",
            },
            "ExampleBot": {
                "operator": "Example",
                "respect": "Yes",
                "function": "Search",
                "frequency": "Daily",
                "description": "Bot.",
            },
        }
        self.assertIn("__usage_ai-training", json_to_txt(sample))
        # Markdown table cells escape punctuation in the policy token.
        self.assertIn(r"\_\_usage\_ai\-training", json_to_table(sample))
        for fn in (json_to_htaccess, json_to_nginx, json_to_lighttpd, json_to_caddy, json_to_haproxy):
            out = fn(sample)
            self.assertNotIn("__usage_ai-training", out)
            self.assertIn("ExampleBot", out)


if __name__ == "__main__":
    import os
    os.chdir(os.path.dirname(__file__))

    unittest.main(verbosity=2)
