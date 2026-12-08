import html
import re
import urllib.request
import xml.etree.ElementTree as ET

FEED_URL = "https://selfdeterminationadvocates.substack.com/feed"
req = urllib.request.Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0"})

with urllib.request.urlopen(req, timeout=15) as resp:
    xml_data = resp.read()

root = ET.fromstring(xml_data)
items = root.findall("./channel/item")[:5]

lines = []
for item in items:
    title = html.escape(item.findtext("title", "").strip())
    link = html.escape(item.findtext("link", "").strip())
    if title and link:
        lines.append(f'        <li><a href="{link}" target="_blank">{title}</a></li>')

if lines:
    with open("index.html", "r", encoding="utf-8") as f:
        content = f.read()

    replacement = "<!-- SUBSTACK-START -->\n" + "\n".join(lines) + "\n        <!-- SUBSTACK-END -->"
    updated = re.sub(
        r"<!-- SUBSTACK-START -->.*?<!-- SUBSTACK-END -->",
        replacement,
        content,
        flags=re.DOTALL,
    )

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(updated)
