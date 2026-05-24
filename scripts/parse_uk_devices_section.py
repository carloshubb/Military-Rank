import json
import re
import urllib.parse
import urllib.request

UA = "MedalBot/1.0"
page = "Awards and decorations of the British Armed Forces"
q = urllib.parse.urlencode({"action": "parse", "page": page, "prop": "text", "format": "json"})
html = json.loads(
    urllib.request.urlopen(
        urllib.request.Request(f"https://en.wikipedia.org/w/api.php?{q}", headers={"User-Agent": UA}),
        timeout=90,
    ).read()
)["parse"]["text"]["*"]

i = html.find('id="Devices"')
block = html[i : i + 12000] if i >= 0 else ""
print("block len", len(block))
for m in re.finditer(r"(?:File:|src=\"[^\"]*)/([^\"]+\.(?:png|PNG|svg|jpg))", block, re.I):
    print(m.group(1)[:100])
# full table rows text
for row in re.findall(r"<tr>.*?</tr>", block, re.S):
    text = re.sub(r"<[^>]+>", " ", row)
    text = re.sub(r"\s+", " ", text).strip()
    if text and len(text) < 200:
        print("ROW:", text[:180])
