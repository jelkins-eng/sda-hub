import os, glob, html

os.makedirs("archive/posts", exist_ok=True)
md_files = sorted(glob.glob("archive/posts/*.md"))
links = []

for path in md_files:
    slug = os.path.splitext(os.path.basename(path))[0]
    lines = open(path, encoding="utf-8").read().splitlines()
    title = slug.replace("-", " ").title()
    body_lines = []
    for line in lines:
        s = line.strip()
        if s.startswith("# ") and title == slug.replace("-", " ").title():
            title = s[2:].strip()
        elif s.startswith("## "):
            body_lines.append(f"<h2>{html.escape(s[3:])}</h2>")
        elif s.startswith("- "):
            body_lines.append(f"<li>{html.escape(s[2:])}</li>")
        elif s:
            body_lines.append(f"<p>{html.escape(s)}</p>")
    body_html = "\n      ".join(body_lines)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} - Self Determination Advocates</title>
  <meta name="description" content="{html.escape(title)} — Dispatch from Self Determination Advocates.">
  <link rel="canonical" href="https://selfdeterminationadvocates.com/archive/{slug}">
  <link rel="stylesheet" href="../style.css">
</head>
<body>
  <header>
    <h1>{html.escape(title)}</h1>
  </header>
  <main>
    <section class="actions">
      <a href="index.html" class="btn secondary">&larr; Back to Archive</a>
      <a href="../index.html" class="btn secondary">Hub Home</a>
    </section>
    <section class="mission">
      {body_html}
    </section>
  </main>
  <footer>
    <p>&copy; 2026 Self Determination Advocates &bull; Contact: <a href="mailto:ElkinJohn@gmail.com">ElkinJohn@gmail.com</a></p>
  </footer>
</body>
</html>"""
    open(f"archive/{slug}.html", "w", encoding="utf-8").write(page)
    links.append(f'<li><a href="{slug}.html">{html.escape(title)}</a></li>')

list_html = "\n        ".join(links) if links else "<li><em>No archived posts built yet.</em></li>"
index_page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Legacy Archive - Self Determination Advocates</title>
  <meta name="description" content="Restored essays, dispatches, and voluntary governance frameworks from Self Determination Advocates.">
  <link rel="canonical" href="https://selfdeterminationadvocates.com/archive/">
  <link rel="stylesheet" href="../style.css">
</head>
<body>
  <header>
    <h1>Legacy Archive</h1>
    <p class="tagline">Foundational essays and frameworks from SelfDeterminationAdvocates.org.</p>
  </header>
  <main>
    <section class="actions">
      <a href="../index.html" class="btn secondary">&larr; Back to Hub</a>
      <a href="https://selfdeterminationadvocates.substack.com" class="btn primary" target="_blank" rel="noopener noreferrer">Current Substack</a>
    </section>
    <section class="mission">
      <h2>Restored Dispatches</h2>
      <ul>
        {list_html}
      </ul>
    </section>
  </main>
  <footer>
    <p>&copy; 2026 Self Determination Advocates &bull; <a href="../index.html">Home</a> &bull; Contact: <a href="mailto:ElkinJohn@gmail.com">ElkinJohn@gmail.com</a></p>
  </footer>
</body>
</html>"""

open("archive/index.html", "w", encoding="utf-8").write(index_page)
print(f"Built {len(links)} archive page(s) successfully!")


# --- Generate sitemap.xml & robots.txt ---
from datetime import date
from pathlib import Path

BASE_URL = "https://selfdeterminationadvocates.com"
TODAY = date.today().isoformat()
urls = [f"{BASE_URL}/"]

for html_file in sorted(Path(".").rglob("*.html")):
    rel = html_file.as_posix()
    if rel == "index.html":
        continue
    clean_path = rel[:-10] if rel.endswith("index.html") else rel[:-5]
    urls.append(f"{BASE_URL}/{clean_path.lstrip("/")}")

sitemap_entries = "\n".join(
    f"  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls
)

Path("sitemap.xml").write_text(
    f"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
    f"<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n"
    f"{sitemap_entries}\n"
    f"</urlset>\n",
    encoding="utf-8",
)

Path("robots.txt").write_text(
    f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n",
    encoding="utf-8",
)

print(f"Generated sitemap.xml ({len(urls)} URLs) and robots.txt")
