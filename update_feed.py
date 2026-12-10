import html
import os
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

FEED_URL = os.environ.get(
    "SUBSTACK_FEED_URL",
    "https://selfdeterminationadvocates.substack.com/feed",
)
HTML_PATH = os.environ.get("TARGET_HTML", "index.html")
MAX_ITEMS = int(os.environ.get("MAX_FEED_ITEMS", "5"))

START_MARKER = "<!-- SUBSTACK-FEED:START -->"
END_MARKER = "<!-- SUBSTACK-FEED:END -->"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
}


def fetch_feed(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        print(f"Warning: HTTP {e.code} ({e.reason}) fetching {url}; skipping update.")
        raise SystemExit(0)
    except urllib.error.URLError as e:
        print(f"Warning: Network error fetching {url}: {e.reason}; skipping update.")
        raise SystemExit(0)


def parse_items(xml_bytes: bytes, limit: int) -> list[dict[str, str]]:
    root = ET.fromstring(xml_bytes)
    items: list[dict[str, str]] = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        if title and link:
            items.append({"title": title, "link": link, "pub_date": pub_date})
    return items


def render_items_html(items: list[dict[str, str]]) -> str:
    if not items:
        return "<p>No recent posts available.</p>"
    lines = ["<ul class=\"substack-feed\">"]
    for entry in items:
        safe_title = html.escape(entry["title"])
        safe_link = html.escape(entry["link"], quote=True)
        safe_date = html.escape(entry["pub_date"])
        date_part = f" <time>{safe_date}</time>" if safe_date else ""
        lines.append(f"  <li><a href=\"{safe_link}\">{safe_title}</a>{date_part}</li>")
    lines.append("</ul>")
    return "\n".join(lines)


def update_html_file(path: str, rendered_block: str) -> bool:
    if not os.path.exists(path):
        print(f"Warning: {path} not found; skipping update.")
        return False

    with open(path, "r", encoding="utf-8") as f:
        original = f.read()

    if START_MARKER not in original or END_MARKER not in original:
        print(f"Markers {START_MARKER} / {END_MARKER} not found in {path}; skipping update.")
        return False

    replacement = f"{START_MARKER}\n{rendered_block}\n{END_MARKER}"
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    updated = pattern.sub(lambda _: replacement, original, count=1)

    if updated == original:
        print("No feed changes detected.")
        return False

    with open(path, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"Updated {path} with latest Substack posts.")
    return True


def main() -> None:
    xml_bytes = fetch_feed(FEED_URL)
    items = parse_items(xml_bytes, MAX_ITEMS)
    rendered_block = render_items_html(items)
    update_html_file(HTML_PATH, rendered_block)


if __name__ == "__main__":
    main()
