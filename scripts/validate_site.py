from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
base_url = "https://aashifrizwan.github.io/"
errors = []


class SiteParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.canonical = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        element_id = attrs.get("id")

        if element_id:
            if element_id in self.ids:
                errors.append(f"Duplicate ID: {element_id}")
            self.ids.add(element_id)

        for attribute in ("href", "src"):
            if attrs.get(attribute):
                self.links.append(attrs[attribute])

        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")


required_files = [
    "index.html",
    "assets/css/styles.css",
    "sitemap.xml",
    "robots.txt",
]

for filename in required_files:
    if not (root / filename).is_file():
        errors.append(f"Missing file: {filename}")

if errors:
    print("\n".join(errors))
    sys.exit(1)

html = (root / "index.html").read_text(encoding="utf-8")

if html.lower().count("<!doctype html>") != 1:
    errors.append("Invalid or duplicated HTML document")

if html.lower().count("</html>") != 1:
    errors.append("Invalid closing HTML tag")

parser = SiteParser()
parser.feed(html)

if parser.canonical != base_url:
    errors.append("Incorrect canonical URL")

for link in parser.links:

    parsed = urlsplit(link)

    if parsed.scheme or parsed.netloc:
        continue

    if not parsed.path:
        if parsed.fragment and parsed.fragment not in parser.ids:
            errors.append(f"Broken anchor: {link}")
        continue

    target = root / unquote(parsed.path.lstrip("/"))

    if target.is_dir():
        target = target / "index.html"

    if not target.is_file():
        errors.append(f"Broken local link: {link}")

try:
    sitemap = ET.parse(root / "sitemap.xml").getroot()

    namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

    urls = [
        loc.text
        for loc in sitemap.findall("sm:url/sm:loc", namespace)
    ]

    if base_url not in urls:
        errors.append("Homepage missing from sitemap")

except ET.ParseError as exc:
    errors.append(f"Invalid sitemap XML: {exc}")

robots = (root / "robots.txt").read_text()

if f"Sitemap: {base_url}sitemap.xml" not in robots:
    errors.append("Sitemap missing from robots.txt")

if errors:
    for error in errors:
        print(f"FAIL | {error}")
    sys.exit(1)

print("PASS | Required website files")
print("PASS | Basic HTML structure")
print("PASS | Internal links and assets")
print("PASS | Canonical URL")
print("PASS | XML sitemap")
print("PASS | Robots.txt")
print("All website validation checks passed.")
