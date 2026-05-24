"""Build exact File:name -> full upload URL map from saved Wikipedia HTML."""
import json
import re
import urllib.parse
from pathlib import Path

HTML_PATH = Path(__file__).resolve().parent.parent / "data" / "wiki_page.html"
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "commons_urls.json"


def main():
    html = HTML_PATH.read_text(encoding="utf-8")
    mapping = {}

    # Correct full file paths only: hash/hash/Filename.ext
    for m in re.finditer(
        r"//upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?"
        r"([a-f0-9]/[a-f0-9]{2}/[^/\"'\s]+\.(?:svg|png|gif|jpg|JPG))",
        html,
        re.I,
    ):
        rel = m.group(1)
        filename = rel.split("/")[-1]
        url = f"https://upload.wikimedia.org/wikipedia/commons/{rel}"
        mapping[filename] = url
        mapping[filename.replace("_", " ")] = url

    # Link File: names to paths from nearby thumb URLs
    for m in re.finditer(r'href="/wiki/File:([^"]+)"', html):
        raw = urllib.parse.unquote(m.group(1))
        display = raw.replace("_", " ")
        chunk = html[m.end() : m.end() + 3000]
        tm = re.search(
            r"//upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?"
            r"([a-f0-9]/[a-f0-9]{2}/[^/\"'\s]+\.(?:svg|png|gif|jpg|JPG))",
            chunk,
            re.I,
        )
        if tm:
            rel = tm.group(1)
            url = f"https://upload.wikimedia.org/wikipedia/commons/{rel}"
            mapping[raw] = url
            mapping[display] = url

    OUT_PATH.write_text(json.dumps(mapping, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Exact full URLs: {len(mapping)} keys -> {OUT_PATH}")


if __name__ == "__main__":
    main()
