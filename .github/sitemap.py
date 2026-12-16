"""Date the approved public URLs using the last commit of each page."""
from pathlib import Path
from subprocess import check_output
import xml.etree.ElementTree as ET

BASE = "https://miniaturepaperworlds.com/"
ROOT = Path(".")
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", NS)
ET.register_namespace("image", "http://www.google.com/schemas/sitemap-image/1.1")
ET.register_namespace("xhtml", "http://www.w3.org/1999/xhtml")
tag = "{%s}" % NS

# Keep the existing URL list as the publication boundary. Never scan private pages.
tree = ET.parse(ROOT / "sitemap.xml")
entries = tree.findall(tag + "url")
if not entries:
    raise ValueError("Empty sitemap")

seen = set()
for entry in entries:
    url = entry.findtext(tag + "loc", "")
    if not url.startswith(BASE) or url in seen:
        raise ValueError(f"Unexpected or duplicate URL: {url}")
    seen.add(url)
    route = url[len(BASE):]
    if ".." in route.split("/") or route.startswith("/"):
        raise ValueError(url)
    source = ROOT / (route + "index.html" if not route or route.endswith("/") else route + ".html")
    if not source.is_file():
        raise FileNotFoundError(f"Check sitemap entry {url} against {source}")
    date = check_output(["git", "log", "-1", "--format=%cs", "--", str(source)], text=True).strip()
    if not date:
        raise ValueError(f"No Git date for {source}")
    lastmod = entry.find(tag + "lastmod")
    if lastmod is None:
        lastmod = ET.Element(tag + "lastmod")
        entry.insert(1, lastmod)
    lastmod.text = date


def write_map(filename, prefix=""):
    result = ET.Element(tag + "urlset")
    for entry in entries:
        if entry.findtext(tag + "loc").startswith(BASE + prefix):
            result.append(entry)
    if not len(result):
        raise ValueError(f"Refusing empty sitemap: {filename}")
    ET.indent(result, space="  ")
    content = ET.tostring(result, encoding="utf-8", xml_declaration=True)
    Path(filename).write_bytes(content + b"\n")
    print(f"{filename}: {len(result)} public URLs")


write_map("sitemap.xml")
