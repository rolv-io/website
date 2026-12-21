#!/usr/bin/env python3
"""Generate a deterministic website/sitemap.xml using only the Python stdlib."""

import html
import os
import re
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

SITE_ORIGIN = "https://rolv.io"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WEBSITE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

_LINK_TAG_RE = re.compile(r"""<link\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)
_ATTR_RE = re.compile(
    r"""([A-Za-z_:][A-Za-z0-9_.:-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?"""
)


def _get_external_canonical(html_path):
    """Return canonical href if it points outside SITE_ORIGIN, else None."""
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            content = f.read()
    except OSError:
        return None

    for tag_match in _LINK_TAG_RE.finditer(content):
        tag_inner = re.sub(r"^<\s*link", "", tag_match.group(0), flags=re.IGNORECASE).rstrip("/>").strip()
        attrs = {}
        for attr_match in _ATTR_RE.finditer(tag_inner):
            key = attr_match.group(1).lower()
            val = attr_match.group(2)
            if val is None:
                val = attr_match.group(3)
            if val is None:
                val = attr_match.group(4)
            attrs[key] = html.unescape(val).strip() if val is not None else ""

        rel_tokens = attrs.get("rel", "").lower().split()
        if "canonical" in rel_tokens and attrs.get("href"):
            href = attrs["href"]
            parsed = urlparse(href)
            if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
                normalized = href.rstrip("/")
                if normalized != SITE_ORIGIN and not href.startswith(SITE_ORIGIN + "/"):
                    return href
            return None

    return None


def collect_sitemap_entries(website_dir=WEBSITE_DIR):
    """Return deterministic list of (url, priority) entries for sitemap.xml."""
    entries = []

    core_pages = [
        ("index.html", f"{SITE_ORIGIN}/", "1.0"),
        ("plans.html", f"{SITE_ORIGIN}/plans.html", "0.9"),
        ("teams.html", f"{SITE_ORIGIN}/teams.html", "0.9"),
        (os.path.join("docs", "index.html"), f"{SITE_ORIGIN}/docs/index.html", "0.9"),
        (os.path.join("blog", "index.html"), f"{SITE_ORIGIN}/blog/index.html", "0.8"),
        ("about.html", f"{SITE_ORIGIN}/about.html", "0.7"),
        ("contact.html", f"{SITE_ORIGIN}/contact.html", "0.6"),
    ]
    for rel_path, url, priority in core_pages:
        if os.path.isfile(os.path.join(website_dir, rel_path)):
            entries.append((url, priority))

    docs_dir = os.path.join(website_dir, "docs")
    if os.path.isdir(docs_dir):
        for fname in sorted(os.listdir(docs_dir)):
            if fname.endswith(".html") and fname != "index.html":
                if os.path.isfile(os.path.join(docs_dir, fname)):
                    entries.append((f"{SITE_ORIGIN}/docs/{fname}", "0.8"))

    blog_dir = os.path.join(website_dir, "blog")
    if os.path.isdir(blog_dir):
        for fname in sorted(os.listdir(blog_dir)):
            if fname.endswith(".html") and fname != "index.html":
                fpath = os.path.join(blog_dir, fname)
                if os.path.isfile(fpath) and _get_external_canonical(fpath) is None:
                    entries.append((f"{SITE_ORIGIN}/blog/{fname}", "0.7"))

    return entries


def build_sitemap(website_dir=WEBSITE_DIR):
    """Write website_dir/sitemap.xml and return the generated XML string."""
    entries = collect_sitemap_entries(website_dir)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url, priority in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(url)}</loc>")
        lines.append(f"    <priority>{xml_escape(priority)}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    xml_content = "\n".join(lines) + "\n"

    sitemap_path = os.path.join(website_dir, "sitemap.xml")
    with open(sitemap_path, "w", encoding="utf-8") as f:
        f.write(xml_content)
    print(f"Generated {sitemap_path} ({len(entries)} URLs)")
    return xml_content


if __name__ == "__main__":
    build_sitemap()
