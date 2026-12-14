import html
import os
import re
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
import xml.etree.ElementTree as ET

SITE_TITLE = "Self Determination Advocates"
SITE_URL = "https://selfdeterminationadvocates.com"
SITE_DESCRIPTION = "Advancing individual sovereignty, exit readiness, voluntary systems, and digital autonomy."
HTML_DIRS = ["archive", "projects"]
INDEX_FILE = "index.html"
OUTPUT_FILE = "rss.xml"

START_MARKER = "<!-- SUBSTACK-FEED:START -->"
END_MARKER = "<!-- SUBSTACK-FEED:END -->"


def strip_tags(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_html)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def extract_meta_description(content: str) -> str | None:
    patterns = [
        r'<meta[^>]+name=["\']description["\'][^>]+content="([^"]*)"',
        r'<meta[^>]+content="([^"]*)"[^>]+name=["\']description["\']',
        r"<meta[^>]+name=[\"']description[\"'][^>]+content='([^']*)'",
        r"<meta[^>]+content='([^']*)'[^>]+name=[\"']description[\"']",
    ]
    for pattern in patterns:
        match = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
        if match:
            return strip_tags(match.group(1))
    return None


def extract_html_metadata(filepath: str) -> dict | None:
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    title_match = re.search(r"<title[^>]*>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
    if not title_match:
        return None
    title = strip_tags(title_match.group(1))
    title = re.sub(r"\s*[|\-–—]\s*Self[\s\-]Determination Advocates.*$", "", title, flags=re.IGNORECASE).strip()

    description = extract_meta_description(content)
    if not description:
        p_match = re.search(r"<p[^>]*>(.*?)</p>", content, re.IGNORECASE | re.DOTALL)
        description = strip_tags(p_match.group(1))[:240] if p_match else title

    rel_path = filepath.replace(os.sep, "/").lstrip("./")
    clean_path = re.sub(r"\.html$", "", rel_path, flags=re.IGNORECASE)
    link = f"{SITE_URL}/{clean_path}"
    mtime = os.path.getmtime(filepath)
    pub_date = datetime.fromtimestamp(mtime, tz=timezone.utc)

    return {
        "title": title,
        "link": link,
        "pub_date": pub_date,
        "description": description,
    }


def collect_local_pages() -> list[dict]:
    items = []
    for folder in HTML_DIRS:
        if not os.path.isdir(folder):
            continue
        for root, _, files in os.walk(folder):
            for fname in files:
                if not fname.endswith(".html") or fname.lower() == "index.html":
                    continue
                entry = extract_html_metadata(os.path.join(root, fname))
                if entry:
                    items.append(entry)
    return items


def collect_substack_from_index() -> list[dict]:
    if not os.path.exists(INDEX_FILE):
        return []
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        re.escape(START_MARKER) + r"(.*?)" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    block_match = pattern.search(content)
    if not block_match:
        return []

    block = block_match.group(1)
    items = []
    for li in re.findall(r"<li>(.*?)</li>", block, flags=re.DOTALL):
        a_match = re.search(r'<a\s+href=["\'](.*?)["\']>(.*?)</a>', li, flags=re.DOTALL)
        if not a_match:
            continue
        link = html.unescape(a_match.group(1)).strip()
        title = strip_tags(a_match.group(2))
        time_match = re.search(r"<time[^>]*>(.*?)</time>", li, flags=re.DOTALL)
        pub_date = datetime.now(timezone.utc)
        if time_match:
            raw_date = strip_tags(time_match.group(1))
            try:
                pub_date = parsedate_to_datetime(raw_date)
                if pub_date.tzinfo is None:
                    pub_date = pub_date.replace(tzinfo=timezone.utc)
            except Exception:
                pass
        items.append({
            "title": title,
            "link": link,
            "pub_date": pub_date,
            "description": f"Substack Dispatch: {title}",
        })
    return items


def build_rss() -> None:
    all_items = collect_local_pages() + collect_substack_from_index()
    all_items.sort(key=lambda x: x["pub_date"], reverse=True)

    rss = ET.Element("rss", version="2.0", attrib={"xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = SITE_TITLE
    ET.SubElement(channel, "link").text = SITE_URL
    ET.SubElement(channel, "description").text = SITE_DESCRIPTION
    ET.SubElement(channel, "language").text = "en-us"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))
    ET.SubElement(channel, "atom:link", href=f"{SITE_URL}/{OUTPUT_FILE}", rel="self", type="application/rss+xml")

    seen_links = set()
    for entry in all_items[:50]:
        if entry["link"] in seen_links:
            continue
        seen_links.add(entry["link"])
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = entry["title"]
        ET.SubElement(item, "link").text = entry["link"]
        ET.SubElement(item, "guid", isPermaLink="true").text = entry["link"]
        ET.SubElement(item, "pubDate").text = format_datetime(entry["pub_date"])
        ET.SubElement(item, "description").text = entry["description"]

    ET.indent(rss, space="  ")
    tree = ET.ElementTree(rss)
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True)
    print(f"Generated {OUTPUT_FILE} with {len(seen_links)} items.")


if __name__ == "__main__":
    build_rss()
