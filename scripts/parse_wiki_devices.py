"""Parse US military award devices from Wikipedia."""
import json
import re
import urllib.request
from bs4 import BeautifulSoup

USER_AGENT = "MedalBot/1.0 (medal3 project; contact: local)"
WIKI_PAGE = "United_States_military_award_devices"


def fetch_html():
    api = (
        "https://en.wikipedia.org/w/api.php"
        f"?action=parse&page={WIKI_PAGE}&prop=text&format=json"
    )
    req = urllib.request.Request(api, headers={"User-Agent": USER_AGENT})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return data["parse"]["text"]["*"]


def main():
    html = fetch_html()
    soup = BeautifulSoup(html, "lxml")

    # Main device list: first large ul after intro (32+ items)
    devices = []
    for ul in soup.find_all("ul"):
        items = []
        for li in ul.find_all("li", recursive=False):
            text = li.get_text(" ", strip=True)
            if not text or len(text) < 3:
                continue
            link = li.find("a", href=re.compile(r"^/wiki/"))
            wiki_title = None
            if link and link.get("href", "").startswith("/wiki/"):
                wiki_title = urllib.parse.unquote(link["href"].split("/wiki/", 1)[1])
            items.append({"text": text, "wiki_title": wiki_title, "li": li})
        if len(items) >= 10:
            devices.extend(items)

    # Deduplicate by text
    seen = set()
    unique = []
    for d in devices:
        key = d["text"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(d)

    print(f"Found {len(unique)} list items")
    for d in unique[:40]:
        print(f"  {d['wiki_title'] or '?':40} | {d['text'][:70]}")
    if len(unique) > 40:
        print(f"  ... +{len(unique)-40} more")

    # Table 0 - might be device authorization table
    tables = soup.find_all("table")
    if tables:
        t0 = tables[0]
        rows = t0.find_all("tr")
        print(f"\nTable 0: {len(rows)} rows")
        for tr in rows[:8]:
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            print("  ", cells[:6])


if __name__ == "__main__":
    import urllib.parse

    main()
