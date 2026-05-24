import json
import re
import urllib.parse
import urllib.request

api = "https://en.wikipedia.org/w/api.php?action=parse&page=United_States_military_award_devices&prop=text&format=json"
req = urllib.request.Request(api, headers={"User-Agent": "MedalBot/1.0"})
html = json.loads(urllib.request.urlopen(req, timeout=60).read())["parse"]["text"]["*"]

# /wiki/File:Name.ext -> upload URL in same HTML chunk
files = {}
for m in re.finditer(r'/wiki/File:([^"#]+?\.(?:svg|png|gif|jpg|JPG))', html):
    name = urllib.parse.unquote(m.group(1).replace("_", " "))
    if name not in files:
        files[name] = None

# find upload URL for each file mention (first thumb after file link)
for name in list(files.keys()):
    esc = re.escape(name.replace(" ", "_"))
    pat = rf'/wiki/File:{esc}.*?upload\.wikimedia\.org([^"\s]+)'
    m = re.search(pat, html, re.I | re.S)
    if m:
        path = m.group(1).split('"')[0]
        if path.startswith("/"):
            files[name] = "https://upload.wikimedia.org" + path.replace("/thumb", "").split("/thumb")[0]
    # simpler: find //upload...filename in page
    short = name.split("/")[-1][:20]
    for um in re.finditer(r"(//upload\.wikimedia\.org/wikipedia/commons/[^\s\"']+?)" + re.escape(name.replace(" ", "_")[:15]), html):
        url = "https:" + um.group(1).split('"')[0]
        if "/thumb/" in url:
            # get full image not thumb
            parts = url.split("/thumb/")
            if len(parts) == 2:
                rest = parts[1].split("/")
                if len(rest) >= 2:
                    url = f"https://upload.wikimedia.org/wikipedia/commons/{rest[0]}/{rest[1]}"
        files[name] = url

# brute: all upload urls with commons path
all_urls = re.findall(
    r"//upload\.wikimedia\.org/wikipedia/commons/([a-f0-9]/[a-f0-9]{2}/[^\"\s]+)",
    html,
)
by_tail = {}
for path in all_urls:
    tail = path.split("/")[-1]
    by_tail[tail.lower()] = "https://upload.wikimedia.org/wikipedia/commons/" + path.split("/thumb/")[0]

for name in files:
    key = name.replace(" ", "_").lower()
    for tail, url in by_tail.items():
        if key in tail or tail in key.replace(" ", "_").lower():
            files[name] = url
            break

out = {k: v for k, v in files.items() if v}
Path = __import__("pathlib").Path
Path(r"e:\1freelancer\medal3\data\commons_urls.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
)
print("mapped", len(out), "of", len(files))
