#!/usr/bin/env python3

import json
import re
import requests

from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin

to_include = [
    "AI Agents",
    "AI Assistants",
    "AI Coding Agents",
    "AI Data Providers",
    "AI Data Scrapers",
    "AI Search Crawlers",
    # "Archivers",
    # "Automated Agents",
    # "Developer Helpers",
    # "Fetchers",
    # "Intelligence Gatherers",
    # "Scrapers",
    # "Search Engine Crawlers",
    # "Security Scanners",
    # "SEO Crawlers",
    # "Uncategorized",
    "Undocumented AI Agents",
]
KNOWNAGENTS_AGENTS_URL = "https://knownagents.com/agents"
CATEGORY_SLUGS = {
    "AI Agents": "ai-agent",
    "AI Assistants": "ai-assistant",
    "AI Coding Agents": "ai-coding-agent",
    "AI Data Providers": "ai-data-provider",
    "AI Data Scrapers": "ai-data-scraper",
    "AI Search Crawlers": "ai-search-crawler",
    "Undocumented AI Agents": "undocumented-ai-agent",
}
default_values = {
    "Unclear at this time.",
    "No information provided.",
    "No information.",
    "No explicit frequency provided.",
}
default_value = "Unclear at this time."

def existing_key(existing_content, name: str) -> str:
    """Return the key robots.json already uses for this agent, ignoring case.

    robots.txt user-agent matching is case-insensitive, so two entries whose
    names differ only in case are the same crawler. knownagents.com has changed
    the capitalisation of a name before now, and keying off the scraped name
    added a second entry rather than updating the first, which both duplicated
    the User-agent line in every generated file and left the curated operator
    and respect values behind on the old key.
    """
    if name in existing_content:
        return name
    lowered = name.lower()
    for key in existing_content:
        if key.lower() == lowered:
            return key
    return name


def consolidate(existing_content, name: str, field: str, value: str) -> str:
    # New entry
    if name not in existing_content:
        return value
    # New field
    if field not in existing_content[name]:
        return value
    
    # Unclear value
    if ( value not in default_values ):
        return value
    
    # Existing value
    return existing_content[name][field]

def load_robots_json():
    """Load the robots.json contents into a dictionary."""
    return json.loads(Path("./robots.json").read_text(encoding="utf-8"))

def _next_page_url(soup):
    """Return the next pagination URL from knownagents.com, if any."""
    pagination = soup.find("div", {"class": "pagination-control"})
    if pagination is None:
        return None
    for link in pagination.find_all("a", href=True):
        if "next" in link.get_text().lower():
            return urljoin("https://knownagents.com", link["href"])
    return None


def get_agent_soups(session=None, max_pages_per_category=20):
    """Retrieve all paginated pages for included categories from knownagents.com."""
    client = session or requests.Session()
    soups = []
    visited = set()

    for category in to_include:
        slug = CATEGORY_SLUGS.get(category)
        next_url = (
            f"{KNOWNAGENTS_AGENTS_URL}/?agent_type_url_slug={slug}"
            if slug
            else KNOWNAGENTS_AGENTS_URL
        )
        pages_fetched = 0
        while next_url and next_url not in visited and pages_fetched < max_pages_per_category:
            visited.add(next_url)
            try:
                response = client.get(next_url, timeout=30)
                response.raise_for_status()
            except requests.exceptions.RequestException as exc:
                print(
                    f"ERROR: Could not gather the current agents from {next_url}: {exc}"
                )
                break
            soup = BeautifulSoup(response.text, "html.parser")
            soups.append(soup)
            pages_fetched += 1
            next_url = _next_page_url(soup)

    return soups


def get_agent_soup():
    """Retrieve current agent data from knownagents.com."""
    session = requests.Session()
    try:
        response = session.get(KNOWNAGENTS_AGENTS_URL)
    except requests.exceptions.ConnectionError:
        print(
            "ERROR: Could not gather the current agents from https://knownagents.com/agents"
        )
        return
    return BeautifulSoup(response.text, "html.parser")


def updated_robots_json(soup, existing_robots):
    """Update AI scraper information with data from knownagents.com."""
    existing_content = dict(existing_robots)
    pages = [soup] if isinstance(soup, BeautifulSoup) else soup

    for page in pages:
        for section in page.find_all("div", {"class": "agent-links-section"}):
            category = section.find("h2").get_text()
            if category not in to_include:
                continue
            for agent in section.find_all("a", href=True):
                name = agent.find("div", {"class": "agent-name"}).get_text().strip()
                name = clean_robot_name(name)
                name = existing_key(existing_content, name)

                desc_tag = agent.find("div", {"class": "description"})
                if desc_tag is not None:
                    desc = desc_tag.get_text().strip()
                else:
                    desc = "Description unavailable from knownagents.com"

                # Parse the operator information from the description if possible
                operator = default_value
                if "operated by " in desc:
                    try:
                        operator = desc.split("operated by ", 1)[1].split(".", 1)[0].strip()
                    except Exception as e:
                        print(f"Error: {e}")

                robot = {
                    "operator": consolidate(existing_content, name, "operator", operator),
                    "respect": consolidate(existing_content, name, "respect", default_value),
                    "function": consolidate(existing_content, name, "function", f"{category}"),
                    "frequency": consolidate(existing_content, name, "frequency", default_value),
                    "description": consolidate(
                        existing_content, name, 
                        "description",
                        "{desc} More info can be found at https://knownagents.com{path}".format(
                            desc = desc, 
                            path= agent['href'] if agent['href'].startswith('/') else "/".join("", "agents", agent["href"])
                        ),
                    ),
                }
                if "has_name_and_version" in existing_content.get(name, {}):
                    robot["has_name_and_version"] = existing_content[name][
                        "has_name_and_version"
                    ]
                existing_content[name] = robot

    print(f"Total: {len(existing_content)}")
    sorted_keys = sorted(existing_content, key=lambda k: k.lower())
    sorted_robots = {k: existing_content[k] for k in sorted_keys}
    return sorted_robots


def clean_robot_name(name):
    """ Clean the robot name by removing some characters that were mangled by html software once. """
    # This was specifically spotted in "Perplexity-User"
    # Looks like a non-breaking hyphen introduced by the HTML rendering software
    # Reading the source page for Perplexity: https://docs.perplexity.ai/guides/bots
    # You can see the bot is listed several times as "Perplexity-User" with a normal hyphen,
    # and it's only the Row-Heading that has the special hyphen
    #
    # Technically, there's no reason there wouldn't someday be a bot that
    # actually uses a non-breaking hyphen, but that seems unlikely,
    # so this solution should be fine for now.
    result = re.sub(r"\u2011", "-", name)
    if result != name:
        print(f"\tCleaned '{name}' to '{result}' - unicode/html mangled chars normalized.")
    return result


def ingest_known_agents():
    old_robots_json = load_robots_json()
    soups = get_agent_soups()
    if soups:
        robots_json = updated_robots_json(soups, old_robots_json)
        print(
            "robots.json is unchanged."
            if robots_json == old_robots_json
            else "robots.json got updates."
        )
        Path("./robots.json").write_text(
            json.dumps(robots_json, indent=4), encoding="utf-8"
        )


def json_to_txt(robots_json):
    """Compose the robots.txt from the robots.json file."""
    robots_txt = "\n".join(f"User-agent: {k}" for k in robots_json.keys())
    robots_txt += "\nDisallow: /\n"
    return robots_txt


def escape_md(s):
    return re.sub(r"([]*\\|`(){}<>#+-.!_[])", r"\\\1", s)


def json_to_table(robots_json):
    """Compose a markdown table with the information in robots.json"""
    table = "| Name | Operator | Respects `robots.txt` | Data use | Visit regularity | Description |\n"
    table += "|------|----------|-----------------------|----------|------------------|-------------|\n"

    for name, robot in robots_json.items():
        table += f'| {escape_md(name)} | {robot["operator"]} | {robot["respect"]} | {robot["function"]} | {robot["frequency"]} | {robot["description"]} |\n'

    return table


def _user_agent_entries(robots_json):
    """Exclude non-User-Agent policy tokens such as __usage_ai-training."""
    return {k: v for k, v in robots_json.items() if not k.startswith("__usage_")}


def list_to_pcre(robots_json):
    # Python re is not 100% identical to PCRE which is used by Apache, but it
    # should probably be close enough in the real world for re.escape to work.
    # We additionally un-escape '-' since it only requires escaping within
    # character classes (which are also escaped and prevented here) and '/'
    # since this is not used as the regexp delimeter in any server software.
    def escape(pattern):
        pattern = re.escape(pattern)
        for c in "-/":
            pattern = pattern.replace(fr"\{c}", c)
        return pattern

    exact_agents = "|".join(map(escape, _user_agent_entries(robots_json)))
    return f"\\b({exact_agents})\\b"


def json_to_htaccess(robot_json):
    # Creates a .htaccess filter file. It uses a regular expression to filter out
    # User agents that contain any of the blocked values.
    # The regular expression is wrapped in parenthesis, so a leading [-!=<>] does
    # not accidentally change which comparison type is used.
    htaccess = "RewriteEngine On\n"
    htaccess += f"RewriteCond %{{HTTP_USER_AGENT}} ({list_to_pcre(robot_json)}) [NC]\n"
    htaccess += "RewriteRule !^/?robots\\.txt$ - [F]\n"
    return htaccess

def json_to_nginx(robot_json):
    # Creates an Nginx config file. This config snippet can be included in
    # nginx server{} blocks to block AI bots.
    # Exact User-agent matching is case-insensitive (RFC 9309 2.2.1), so this uses
    # nginx's case-insensitive "~*" operator rather than "~".
    config = f"set $block 0;\n\nif ($http_user_agent ~* {list_to_pcre(robot_json)!r}) {{\n    set $block 1;\n}}\n\nif ($request_uri = '/robots.txt') {{\n    set $block 0;\n}}\n\nif ($block) {{\n    return 403;\n}}"
    return config


def json_to_lighttpd(robot_json):
    # Creates an Lighttpd config file. This config snippet can be included in
    # Lighttpd configuration global or in $HTTP conditionals to block AI bots.
    # single quotes (as returned by repr) are not valid string delimeters, so we
    # must manually quote it end ensure no unescaped quotes are inside.
    # Lighttpd's "=~" is case-sensitive by default; the inline (?i) flag makes it
    # match the case-insensitive exact matching robots.txt itself requires.
    escaped_quotes = ("(?i)" + list_to_pcre(robot_json)).replace('"', '\\"')
    config = f'$HTTP["url"] != "/robots.txt" {{ $HTTP["user-agent"] =~ "{escaped_quotes}" {{ url.access-deny = ( "" ) }} }}'
    return config


def json_to_caddy(robot_json):
    # single quotes (as returned by repr) are not valid string delimeters, so we
    # must manually quote it end ensure no unescaped quotes are inside.
    # Same case-insensitivity note as lighttpd; Caddy's RE2 engine also honours (?i).
    escaped_quotes = ("(?i)" + list_to_pcre(robot_json)).replace('"', '\\"')
    caddyfile = "@aibots {\n    "
    caddyfile += f'    header_regexp User-Agent "{escaped_quotes}"'
    caddyfile += "\n}"
    return caddyfile

def json_to_haproxy(robots_json):
    # Creates a source file for HAProxy. Follow instructions in the README to implement it.
    txt = "\n".join(_user_agent_entries(robots_json).keys())
    return txt



def update_file_if_changed(file_name, converter):
    """Update files if newer content is available and log the (in)actions."""
    new_content = converter(load_robots_json())
    filepath = Path(file_name)
    # "touch" will create the file if it doesn't exist yet
    filepath.touch()
    old_content = filepath.read_text(encoding="utf-8")
    if old_content == new_content:
        print(f"{file_name} is already up to date.")
    else:
        Path(file_name).write_text(new_content, encoding="utf-8")
        print(f"{file_name} has been updated.")


def conversions():
    """Triggers the conversions from the json file."""
    update_file_if_changed(file_name="./robots.txt", converter=json_to_txt)
    update_file_if_changed(
        file_name="./table-of-bot-metrics.md",
        converter=json_to_table,
    )
    update_file_if_changed(
        file_name="./.htaccess",
        converter=json_to_htaccess,
    )
    update_file_if_changed(
        file_name="./nginx-block-ai-bots.conf",
        converter=json_to_nginx,
    )
    update_file_if_changed(
        file_name="./lighttpd-block-ai-bots.conf",
        converter=json_to_lighttpd,
    )
    update_file_if_changed(
        file_name="./Caddyfile",
        converter=json_to_caddy,
    )

    update_file_if_changed(
        file_name="./haproxy-block-ai-bots.txt",
        converter=json_to_haproxy,
    )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        prog="ai-robots",
        description="Collects and updates information about web scrapers of AI companies.",
        epilog="One of the flags must be set.\n",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Update the robots.json file with data from knownagents.com/agents",
    )
    parser.add_argument(
        "--convert",
        action="store_true",
        help="Create the robots.txt and markdown table from robots.json",
    )
    args = parser.parse_args()

    if not (args.update or args.convert):
        print("ERROR: please provide one of the possible flags.")
        parser.print_help()

    if args.update:
        ingest_known_agents()
    if args.convert:
        conversions()
