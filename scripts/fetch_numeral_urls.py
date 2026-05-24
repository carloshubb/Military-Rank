import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

api = "https://en.wikipedia.org/w/api.php?action=parse&page=Award_numerals&prop=text&format=json"
html = json.loads(
    urllib.request.urlopen(
        urllib.request.Request(api, headers={"User-Agent": "MedalBot/1.0"}), timeout=60
    ).read()
)["parse"]["text"]["*"]

uploads = {}
for m in re.finditer(
    r"//upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?([a-f0-9]/[a-f0-9]{2}/([^\"'\s]+))",
    html,
):
    path = m.group(1)
    tail = urllib.parse.unquote(path.split("/")[0] if "/thumb/" not in path else path.split("/")[-1])
    if "thumb" in m.group(0):
        parts = path.split("/")
        url = f"https://upload.wikimedia.org/wikipedia/commons/{parts[0]}/{parts[1]}/{parts[2]}"
    else:
        url = f"https://upload.wikimedia.org/wikipedia/commons/{path}"
    uploads[tail.lower()] = url

nums = {k: v for k, v in uploads.items() if "numeral" in k}
print("found", len(nums))
Path(r"e:\1freelancer\medal3\data\numeral_urls.json").write_text(
    json.dumps(nums, indent=2), encoding="utf-8"
)
