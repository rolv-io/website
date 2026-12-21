#!/usr/bin/env python3
"""
Syncs posts tagged with 'rolv' from Substack (biodatahacks.substack.com)
and generates static HTML pages:
- website/blog/index.html (Article index / grid)
- website/blog/{slug}.html (Individual article pages with full text, images, and captions)
- website/blog.html (Redirect helper)
"""

import os
import sys
import json
import urllib.request
import urllib.error
import re
from datetime import datetime
import html
from urllib.parse import urlparse, unquote

SUBSTACK_POSTS_URL = "https://biodatahacks.substack.com/api/v1/posts?limit=50"
DEFAULT_SUBSTACK_ORIGIN = "https://biodatahacks.substack.com"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36 (rolv.io blog sync)"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WEBSITE_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
BLOG_DIR = os.path.join(WEBSITE_DIR, "blog")
CACHE_FILE = os.path.join(SCRIPT_DIR, "posts_cache.json")
VIDEO_CACHE_FILE = os.path.join(SCRIPT_DIR, "video_cache.json")

CLOUDFLARE_ANALYTICS = """<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "22956b3c44774125b79b1c456a44252e"}'></script><!-- End Cloudflare Web Analytics -->"""

LOGO_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" fill-rule="evenodd" clip-rule="evenodd" stroke-linejoin="round" stroke-miterlimit="2" height="32" preserveAspectRatio="xMidYMid meet">
    <g transform="matrix(1.6794,0,0,2.27631,188.384,-1051.21)">
        <ellipse cx="192.698" cy="686.728" rx="304.871" ry="224.925" fill="none"/>
    </g>
    <g transform="matrix(7.99889,0,0,7.99889,112,64.3929)">
        <path d="M99.7,76.4L59.9,7.5C59.5,6.8 58.7,6.4 57.9,6.4L42,6.4C41.2,6.4 40.4,6.8 40,7.5L0.3,76.4C-0.1,77.1 -0.1,78 0.3,78.7L8.3,92.5C8.7,93.2 9.5,93.6 10.3,93.6L89.8,93.6C90.6,93.6 91.4,93.2 91.8,92.5L99.8,78.7C100.1,78 100.1,77.1 99.7,76.4ZM43.4,11L54,11L24.2,62.6C23.8,63.3 23.8,64.2 24.2,64.9C24.6,65.6 25.4,66 26.2,66L56.7,66L62,75.2L6.3,75.2L43.4,11ZM50,54.6L54,61.5L46,61.5L50,54.6ZM6.3,79.8L65.9,79.8C66.7,79.8 67.5,79.4 67.9,78.7C68.3,78 68.3,77.1 67.9,76.4L52.7,50L58,40.8L85.8,89L11.6,89L6.3,79.8ZM89.8,86.7L59.9,35.1C59.5,34.4 58.7,34 57.9,34C57.1,34 56.3,34.4 55.9,35.1L40.7,61.5L30.1,61.5L58,13.3L95.1,77.6L89.8,86.7Z" fill="#f8fafc" fill-rule="nonzero"/>
    </g>
</svg>'''


def fetch_posts():
    """Fetch posts from Substack API, falling back to cache if offline."""
    req = urllib.request.Request(
        SUBSTACK_POSTS_URL,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        print(f"Fetching posts from {SUBSTACK_POSTS_URL}...")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            # Save cache
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            print("Successfully fetched live posts from Substack.")
            return data.get("posts", [])
    except Exception as e:
        print(f"Warning: Could not fetch from Substack API ({e}).")
        if os.path.exists(CACHE_FILE):
            print(f"Falling back to local cache: {CACHE_FILE}")
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("posts", [])
        else:
            print("Error: No cache file available.")
            return []


def format_date(date_str, long_format=False):
    """Format ISO date string to human-readable format."""
    if not date_str:
        return ""
    try:
        # Strip trailing Z and parse
        clean_date = date_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean_date)
        if long_format:
            return dt.strftime("%B %d, %Y")
        return dt.strftime("%b %d, %Y")
    except Exception:
        return date_str[:10]


_OPEN_DIV_RE = re.compile(r"""<div\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)
_DIV_TOKEN_RE = re.compile(r"""</div\s*>|<div\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)
_ATTR_RE = re.compile(
    r"""([A-Za-z_:][A-Za-z0-9_.:-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?"""
)
_FILE_ICON_SVG = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
    '<polyline points="14 2 14 8 20 8"/>'
    '<line x1="16" y1="13" x2="8" y2="13"/>'
    '<line x1="16" y1="17" x2="8" y2="17"/>'
    '<polyline points="10 9 9 9 8 9"/>'
    "</svg>"
)


def _get_publication_origin(canonical_url):
    """Extract https://scheme+host origin from canonical_url, falling back to Substack origin."""
    if isinstance(canonical_url, str) and canonical_url.strip():
        parsed = urlparse(canonical_url.strip())
        if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
            return f"{parsed.scheme.lower()}://{parsed.netloc}"
    return DEFAULT_SUBSTACK_ORIGIN


def _parse_tag_attrs(open_tag):
    """Parse HTML attributes from an opening tag into a lowercase dict."""
    attrs = {}
    # Skip '<tagname' prefix and trailing '>'
    tag_inner = re.sub(r"^<\s*[A-Za-z0-9_:-]+", "", open_tag).rstrip(">").strip()
    for match in _ATTR_RE.finditer(tag_inner):
        key = match.group(1).lower()
        val = match.group(2)
        if val is None:
            val = match.group(3)
        if val is None:
            val = match.group(4)
        attrs[key] = html.unescape(val) if val is not None else ""
    return attrs


def _parse_data_attrs(raw):
    """Safely parse Substack JSON-encoded data-attrs string."""
    if not raw or not isinstance(raw, str):
        return {}
    try:
        parsed = json.loads(html.unescape(raw))
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def _is_safe_http_url(url):
    """Return True if url is an http(s) URL with a non-empty network host."""
    if not isinstance(url, str) or not url.strip():
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.netloc)


def _format_file_size(size):
    """Format byte counts or preserve descriptive size strings."""
    if size is None or isinstance(size, bool):
        return ""
    if isinstance(size, str):
        stripped = size.strip()
        if not stripped:
            return ""
        if re.fullmatch(r"\d+(?:\.\d+)?", stripped):
            size = float(stripped)
        else:
            return stripped
    if isinstance(size, (int, float)):
        if size <= 0:
            return ""
        if size < 1024:
            return f"{int(size)} B"
        kb = size / 1024.0
        if kb < 1024:
            return f"{kb:.1f} KB" if kb < 10 else f"{kb:.0f} KB"
        mb = kb / 1024.0
        if mb < 1024:
            return f"{mb:.1f} MB"
        gb = mb / 1024.0
        return f"{gb:.1f} GB"
    return ""


def _find_balanced_div_end(markup, open_tag_end):
    """Find (close_start, close_end) for the closing </div> matching an open <div>."""
    depth = 1
    for match in _DIV_TOKEN_RE.finditer(markup, open_tag_end):
        if match.group(0).lower().startswith("</div"):
            depth -= 1
            if depth == 0:
                return match.start(), match.end()
        else:
            depth += 1
    return -1, -1


def _load_video_cache(cache_path=VIDEO_CACHE_FILE):
    """Load cached Substack video metadata (upload_id -> {'thumbnail_url': ...})."""
    if not os.path.exists(cache_path):
        return {}
    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _save_video_cache(cache, cache_path=VIDEO_CACHE_FILE):
    """Persist cached Substack video metadata deterministically."""
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, sort_keys=True)
        f.write("\n")


def fetch_video_thumbnail(
    media_upload_id,
    publication_origin=DEFAULT_SUBSTACK_ORIGIN,
    video_cache=None,
    allow_network=True,
):
    """Fetch and cache the public S3 thumbnail_url for a native Substack video upload."""
    if not isinstance(media_upload_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", media_upload_id):
        return None

    if isinstance(video_cache, dict):
        cached = video_cache.get(media_upload_id)
        if isinstance(cached, dict) and _is_safe_http_url(cached.get("thumbnail_url")):
            return cached["thumbnail_url"].strip()

    if not allow_network:
        return None

    meta_url = f"{publication_origin.rstrip('/')}/api/v1/video/upload/{media_upload_id}"
    req = urllib.request.Request(
        meta_url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            thumb_url = data.get("thumbnail_url") if isinstance(data, dict) else None
            if _is_safe_http_url(thumb_url):
                clean_thumb = thumb_url.strip()
                if isinstance(video_cache, dict):
                    video_cache[media_upload_id] = {"thumbnail_url": clean_thumb}
                return clean_thumb
    except Exception as e:
        print(f"Warning: Could not fetch thumbnail metadata for video {media_upload_id} ({e}).")
    return None


def _render_native_video_html(media_upload_id, publication_origin, canonical_url=None, poster_url=None):
    """Render a native Substack video upload as a responsive HTML5 <video> block."""
    if not isinstance(media_upload_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", media_upload_id):
        return ""
    mp4_url = f"{publication_origin.rstrip('/')}/api/v1/video/upload/{media_upload_id}/src?type=mp4"
    fallback_url = canonical_url.strip() if _is_safe_http_url(canonical_url) else mp4_url
    escaped_mp4 = html.escape(mp4_url, quote=True)
    escaped_fallback = html.escape(fallback_url, quote=True)
    poster_attr = ""
    if _is_safe_http_url(poster_url):
        poster_attr = f' poster="{html.escape(poster_url.strip(), quote=True)}"'
    return (
        '<figure class="blog-video-embed">\n'
        '    <div class="blog-video-player">\n'
        f'        <video controls playsinline preload="metadata"{poster_attr}>\n'
        f'            <source src="{escaped_mp4}" type="video/mp4">\n'
        f'            Your browser does not support embedded videos. '
        f'<a href="{escaped_fallback}" target="_blank" rel="noopener">Watch video on Substack</a>.\n'
        '        </video>\n'
        '    </div>\n'
        '</figure>'
    )


def _render_iframe_embed_html(embed_url, title):
    """Render a responsive 16:9 iframe container for YouTube or Vimeo embeds."""
    escaped_url = html.escape(embed_url, quote=True)
    escaped_title = html.escape(title, quote=True)
    return (
        '<div class="blog-iframe-embed">\n'
        f'    <iframe src="{escaped_url}" title="{escaped_title}" loading="lazy" '
        'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
        'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>\n'
        '</div>'
    )


def _render_file_embed_html(url, title, file_type="", size_label=""):
    """Render a document/file attachment placeholder as a dark-themed download card."""
    escaped_url = html.escape(url, quote=True)
    escaped_title = html.escape(title)
    meta_parts = []
    if file_type:
        cleaned_type = file_type.strip().lstrip(".").upper()
        if cleaned_type:
            meta_parts.append(cleaned_type)
    if size_label:
        meta_parts.append(size_label.strip())
    meta_html = ""
    if meta_parts:
        meta_text = html.escape(" \u2022 ".join(meta_parts))
        meta_html = f'\n        <div class="file-embed-meta">{meta_text}</div>'
    return (
        '<div class="file-embed-wrapper blog-file-embed">\n'
        f'    <div class="file-embed-icon" aria-hidden="true">{_FILE_ICON_SVG}</div>\n'
        '    <div class="file-embed-details">\n'
        f'        <div class="file-embed-title">{escaped_title}</div>{meta_html}\n'
        '    </div>\n'
        f'    <a class="file-embed-button" href="{escaped_url}" target="_blank" rel="noopener">Download</a>\n'
        '</div>'
    )


def _cover_image_in_body(cover_image, body_html):
    """Return True if cover_image (or its underlying Substack asset ID) is already in body_html."""
    if not cover_image or not body_html:
        return False
    if cover_image in body_html:
        return True
    decoded_cover = unquote(cover_image)
    match = re.search(
        r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_[^/?\"'&\s]+)",
        decoded_cover,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).lower() in unquote(body_html).lower()
    return False


def _dedupe_substack_file_buttons(block_html):
    """Drop Substack's duplicate .file-embed-button.narrow link when a .wide button is present."""
    anchor_re = re.compile(
        r"""<a\b(?:[^>"']|"[^"]*"|'[^']*')*>.*?</a>""",
        re.IGNORECASE | re.DOTALL,
    )
    has_wide = False
    has_narrow = False
    for m in anchor_re.finditer(block_html):
        open_tag = m.group(0).split(">", 1)[0] + ">"
        classes = set(_parse_tag_attrs(open_tag).get("class", "").split())
        if "file-embed-button" in classes:
            if "wide" in classes:
                has_wide = True
            if "narrow" in classes:
                has_narrow = True
    if not (has_wide and has_narrow):
        return block_html

    def _drop_narrow(match):
        open_tag = match.group(0).split(">", 1)[0] + ">"
        classes = set(_parse_tag_attrs(open_tag).get("class", "").split())
        if "file-embed-button" in classes and "narrow" in classes:
            return ""
        return match.group(0)

    return anchor_re.sub(_drop_narrow, block_html)


def _ensure_external_links_safe(block_html):
    """Ensure <a> tags inside pre-rendered attachment blocks include target=_blank and rel=noopener."""
    def _patch_anchor(match):
        tag = match.group(0)
        attrs = _parse_tag_attrs(tag)
        if "href" not in attrs:
            return tag
        updated = tag
        if "target" not in attrs:
            updated = updated[:-1] + ' target="_blank">'
        if "rel" not in attrs:
            updated = updated[:-1] + ' rel="noopener">'
        else:
            rel_tokens = attrs["rel"].split()
            if "noopener" not in [t.lower() for t in rel_tokens]:
                new_rel = html.escape(" ".join(rel_tokens + ["noopener"]), quote=True)
                updated = re.sub(
                    r"""\brel\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+)""",
                    f'rel="{new_rel}"',
                    updated,
                    count=1,
                    flags=re.IGNORECASE,
                )
        return updated

    return re.sub(r"""<a\b(?:[^>"']|"[^"]*"|'[^']*')*>""", _patch_anchor, block_html, flags=re.IGNORECASE)


def _infer_file_type(raw_type, title, url):
    """Determine a short uppercase-ready file extension/type label."""
    if isinstance(raw_type, str) and raw_type.strip():
        cleaned = raw_type.strip()
        if "/" in cleaned:
            cleaned = cleaned.rsplit("/", 1)[-1]
        if ";" in cleaned:
            cleaned = cleaned.split(";", 1)[0]
        return cleaned.strip().lstrip(".")
    for candidate in (title, urlparse(url).path):
        if isinstance(candidate, str) and "." in candidate.rsplit("/", 1)[-1]:
            ext = candidate.rsplit("/", 1)[-1].rsplit(".", 1)[-1]
            if re.fullmatch(r"[A-Za-z0-9]{1,8}", ext):
                return ext
    return ""


def sanitize_body_html(body_html, canonical_url=None, poster_resolver=None):
    """Rewrite Substack JS-hydrated video/embed/file placeholders into static HTML."""
    if not body_html:
        return ""

    origin = _get_publication_origin(canonical_url)
    output = []
    pos = 0

    while pos < len(body_html):
        match = _OPEN_DIV_RE.search(body_html, pos)
        if not match:
            output.append(body_html[pos:])
            break

        open_tag = match.group(0)
        attrs = _parse_tag_attrs(open_tag)
        comp = attrs.get("data-component-name", "")
        classes = set(attrs.get("class", "").split())

        is_native_video = comp in {"VideoPlaceholder", "VideoEmbedPlayer"} or "native-video-embed" in classes
        is_youtube = comp in {"Youtube2ToDOM", "YoutubeToDOM"} or "youtube-wrap" in classes
        is_vimeo = comp in {"VimeoToDOM", "Vimeo2ToDOM"} or "vimeo-wrap" in classes
        is_file_embed = comp in {"FileEmbed", "FileEmbedToDOM", "FileToDOM"} or bool(
            classes & {"file-embed-wrapper", "file-embed"}
        )

        if not (is_native_video or is_youtube or is_vimeo or is_file_embed):
            output.append(body_html[pos:match.end()])
            pos = match.end()
            continue

        close_start, close_end = _find_balanced_div_end(body_html, match.end())
        if close_end == -1:
            output.append(body_html[pos:match.end()])
            pos = match.end()
            continue

        inner_html = body_html[match.end():close_start]
        data_attrs = _parse_data_attrs(attrs.get("data-attrs"))
        replacement = None

        if is_native_video:
            upload_id = (
                data_attrs.get("mediaUploadId")
                or data_attrs.get("media_upload_id")
                or data_attrs.get("uploadId")
            )
            if isinstance(upload_id, str) and re.fullmatch(r"[A-Za-z0-9_-]+", upload_id):
                poster_url = (
                    data_attrs.get("thumbnail_url")
                    or data_attrs.get("poster_url")
                    or data_attrs.get("poster")
                )
                if not _is_safe_http_url(poster_url) and callable(poster_resolver):
                    poster_url = poster_resolver(upload_id, origin)
                replacement = _render_native_video_html(
                    upload_id, origin, canonical_url, poster_url=poster_url
                )

        elif is_youtube:
            if not re.search(r"<iframe\b", inner_html, re.IGNORECASE):
                video_id = data_attrs.get("videoId")
                if video_id is not None and re.fullmatch(r"[A-Za-z0-9_-]{6,20}", str(video_id)):
                    start_time = data_attrs.get("startTime")
                    query = "?rel=0"
                    if (
                        (isinstance(start_time, (int, float)) and not isinstance(start_time, bool))
                        or (isinstance(start_time, str) and start_time.isdigit())
                    ) and int(start_time) > 0:
                        query = f"?start={int(start_time)}&rel=0"
                    replacement = _render_iframe_embed_html(
                        f"https://www.youtube-nocookie.com/embed/{video_id}{query}",
                        "YouTube video",
                    )

        elif is_vimeo:
            if not re.search(r"<iframe\b", inner_html, re.IGNORECASE):
                video_id = data_attrs.get("videoId")
                if video_id is not None and re.fullmatch(r"\d+", str(video_id)):
                    replacement = _render_iframe_embed_html(
                        f"https://player.vimeo.com/video/{video_id}",
                        "Vimeo video",
                    )

        elif is_file_embed:
            if re.search(r"<a\b[^>]*\bhref\s*=", inner_html, re.IGNORECASE):
                deduped = _dedupe_substack_file_buttons(body_html[match.start():close_end])
                replacement = _ensure_external_links_safe(deduped)
            else:
                file_url = (
                    data_attrs.get("url")
                    or data_attrs.get("href")
                    or data_attrs.get("fileUrl")
                    or data_attrs.get("src")
                )
                if _is_safe_http_url(file_url):
                    clean_url = file_url.strip()
                    raw_title = (
                        data_attrs.get("title")
                        or data_attrs.get("name")
                        or data_attrs.get("filename")
                    )
                    if not raw_title or not str(raw_title).strip():
                        path_name = unquote(urlparse(clean_url).path.rsplit("/", 1)[-1])
                        raw_title = path_name or "Attached Document"
                    raw_title = str(raw_title).strip()
                    size_label = _format_file_size(
                        data_attrs.get("size")
                        or data_attrs.get("fileSize")
                        or data_attrs.get("file_size")
                    )
                    raw_type = (
                        data_attrs.get("extension")
                        or data_attrs.get("type")
                        or data_attrs.get("mimeType")
                    )
                    file_type = _infer_file_type(raw_type, raw_title, clean_url)
                    replacement = _render_file_embed_html(clean_url, raw_title, file_type, size_label)

        output.append(body_html[pos:match.start()])
        if replacement is not None:
            output.append(replacement)
        else:
            output.append(body_html[match.start():close_end])
        pos = close_end

    return "".join(output)


def generate_index_html(posts):
    """Generate website/blog/index.html."""
    cards_html = []
    for post in posts:
        slug = post.get("slug", "")
        title = html.escape(post.get("title", "Untitled"))
        subtitle = html.escape(post.get("subtitle") or post.get("description") or "")
        date_formatted = format_date(post.get("post_date", ""))
        cover_image = post.get("cover_image")
        wordcount = post.get("wordcount", 0)
        read_time = max(1, round(wordcount / 200)) if wordcount else 3

        if cover_image:
            img_html = f'<img src="{html.escape(cover_image)}" alt="{title}" class="blog-card-img" loading="lazy">'
        else:
            img_html = f'<div class="blog-card-placeholder">{LOGO_SVG}</div>'

        card = f'''            <a href="{slug}.html" class="blog-card">
                <div class="blog-card-img-wrap">
                    {img_html}
                </div>
                <div class="blog-card-body">
                    <div class="blog-card-meta">
                        <span class="blog-tag">rolv</span>
                        <span>&bull;</span>
                        <span>{date_formatted}</span>
                        <span>&bull;</span>
                        <span>{read_time} min read</span>
                    </div>
                    <h2 class="blog-card-title">{title}</h2>
                    <p class="blog-card-desc">{subtitle}</p>
                    <div class="blog-card-footer">
                        <span>Read article</span>
                        <span>&rarr;</span>
                    </div>
                </div>
            </a>'''
        cards_html.append(card)

    cards_block = "\n".join(cards_html) if cards_html else "<p>No articles found yet.</p>"

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Blog - rolv</title>
    <meta name="description" content="Articles, guides, and workflows for reproducible AI-assisted biomedical data science.">
    <meta property="og:title" content="rolv Blog - AI-assisted data analysis for science">
    <meta property="og:description" content="Articles, guides, and workflows for reproducible AI-assisted biomedical data science.">
    <meta property="og:type" content="website">
    <link rel="canonical" href="https://rolv.io/blog/index.html">
    <meta property="og:url" content="https://rolv.io/blog/index.html">
    <meta property="og:image" content="https://rolv.io/og-image.png">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="rolv Blog - AI-assisted data analysis for science">
    <meta name="twitter:description" content="Articles, guides, and workflows for reproducible AI-assisted biomedical data science.">
    <meta name="twitter:image" content="https://rolv.io/og-image.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <link rel="icon" type="image/x-icon" href="../favicon.ico">
    <link rel="icon" type="image/svg+xml" href="../favicon.svg">
    <link rel="apple-touch-icon" href="../apple-touch-icon.png">
    <link rel="stylesheet" href="../styles.css?v=7">
</head>
<body>
    <div class="container">
        <!-- Navigation -->
        <nav>
            <a href="../index.html" class="logo">
                {LOGO_SVG}
                <span>rolv</span>
            </a>
            <div class="nav-links">
                <a href="../index.html">Home</a>
                <a href="../docs/index.html">Docs</a>
                <a href="index.html" style="color: var(--accent);">Blog</a>
                <a href="../plans.html">Plans</a>
                <a href="../teams.html">For Teams</a>
                <a href="../contact.html">Contact</a>
            </div>
        </nav>

        <!-- Blog Hero -->
        <header class="blog-hero">
            <h1>rolv Blog</h1>
            <p class="subtitle">Workflows, insights, and recipes for reproducible AI-assisted scientific data analysis.</p>
            <div class="blog-source-badge">
                <span>Published in partnership with</span>
                <a href="https://biodatahacks.substack.com/t/rolv" target="_blank" rel="noopener">&gt;_ Hacks &amp; Recipes</a>
            </div>
        </header>

        <!-- Articles Grid -->
        <main class="blog-grid">
{cards_block}
        </main>

        <!-- Footer -->
        <footer>
            <div class="footer-content">
                <div class="footer-brand">
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" fill-rule="evenodd" clip-rule="evenodd" stroke-linejoin="round" stroke-miterlimit="2" height="24" preserveAspectRatio="xMidYMid meet">
                        <g transform="matrix(7.99889,0,0,7.99889,112,64.3929)">
                            <path d="M99.7,76.4L59.9,7.5C59.5,6.8 58.7,6.4 57.9,6.4L42,6.4C41.2,6.4 40.4,6.8 40,7.5L0.3,76.4C-0.1,77.1 -0.1,78 0.3,78.7L8.3,92.5C8.7,93.2 9.5,93.6 10.3,93.6L89.8,93.6C90.6,93.6 91.4,93.2 91.8,92.5L99.8,78.7C100.1,78 100.1,77.1 99.7,76.4ZM43.4,11L54,11L24.2,62.6C23.8,63.3 23.8,64.2 24.2,64.9C24.6,65.6 25.4,66 26.2,66L56.7,66L62,75.2L6.3,75.2L43.4,11ZM50,54.6L54,61.5L46,61.5L50,54.6ZM6.3,79.8L65.9,79.8C66.7,79.8 67.5,79.4 67.9,78.7C68.3,78 68.3,77.1 67.9,76.4L52.7,50L58,40.8L85.8,89L11.6,89L6.3,79.8ZM89.8,86.7L59.9,35.1C59.5,34.4 58.7,34 57.9,34C57.1,34 56.3,34.4 55.9,35.1L40.7,61.5L30.1,61.5L58,13.3L95.1,77.6L89.8,86.7Z" fill="#f8fafc" fill-rule="nonzero"/>
                        </g>
                    </svg>
                    <span>rolv</span>
                </div>
                <div class="footer-links">
                    <div class="footer-col">
                        <h4>Resources</h4>
                        <a href="../about.html">About</a>
                        <a href="../plans.html">Plans</a>
                        <a href="../teams.html">For Teams</a>
                        <a href="../docs/index.html">Docs</a>
                        <a href="index.html">Blog</a>
                        <a href="../contact.html">Contact Us</a>
                        <span class="footer-email">hello@rolv.io</span>
                    </div>
                    <div class="footer-col">
                        <h4>Legal</h4>
                        <a href="../page.html?md=privacy">Privacy Policy</a>
                        <a href="../page.html?md=terms">Terms of Service</a>
                        <a href="../page.html?md=refund">Refund Policy</a>
                    </div>
                </div>
            </div>
            <p class="footer-copyright">
                &copy; 2026 rolv technologies LLC
            </p>
        </footer>
    </div>
    {CLOUDFLARE_ANALYTICS}
</body>
</html>
'''


def generate_post_html(post, poster_resolver=None):
    """Generate individual article website/blog/{slug}.html."""
    slug = post.get("slug", "")
    raw_title = post.get("title", "Untitled")
    raw_subtitle = post.get("subtitle") or post.get("description") or ""
    title = html.escape(raw_title)
    subtitle = html.escape(raw_subtitle)
    date_formatted = format_date(post.get("post_date", ""), long_format=True)
    canonical_url = post.get("canonical_url") or f"https://biodatahacks.substack.com/p/{slug}"
    cover_image = post.get("cover_image")
    body_html = sanitize_body_html(
        post.get("body_html", ""),
        canonical_url=canonical_url,
        poster_resolver=poster_resolver,
    )
    video_upload_obj = post.get("videoUpload") if isinstance(post.get("videoUpload"), dict) else {}
    top_video_id = post.get("video_upload_id") or video_upload_obj.get("id")
    if (
        isinstance(top_video_id, str)
        and re.fullmatch(r"[A-Za-z0-9_-]+", top_video_id)
        and f"/api/v1/video/upload/{top_video_id}/src" not in body_html
    ):
        origin = _get_publication_origin(canonical_url)
        top_poster = video_upload_obj.get("thumbnail_url")
        if not _is_safe_http_url(top_poster) and callable(poster_resolver):
            top_poster = poster_resolver(top_video_id, origin)
        top_video_html = _render_native_video_html(
            top_video_id, origin, canonical_url, poster_url=top_poster
        )
        if top_video_html:
            body_html = f"{top_video_html}\n{body_html}" if body_html else top_video_html
    wordcount = post.get("wordcount", 0)
    read_time = max(1, round(wordcount / 200)) if wordcount else 3

    # Bylines
    bylines = post.get("publishedBylines", [])
    author_name = "Altuna Akalin"
    if bylines and isinstance(bylines, list):
        first_byline = bylines[0]
        if first_byline.get("name"):
            author_name = first_byline.get("name")

    cover_image_html = ""
    if cover_image and not _cover_image_in_body(cover_image, body_html):
        cover_image_html = f'''            <img src="{html.escape(cover_image)}" alt="{title}" class="post-featured-image">'''

    subtitle_html = ""
    if subtitle:
        subtitle_html = f'''            <p class="post-subtitle">{subtitle}</p>'''

    post_url = f"https://rolv.io/blog/{slug}.html"
    ld_json = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": raw_title,
        "description": raw_subtitle,
        "url": post_url,
        "mainEntityOfPage": canonical_url,
        "author": {
            "@type": "Person",
            "name": author_name,
        },
        "publisher": {
            "@type": "Organization",
            "name": "rolv",
            "url": "https://rolv.io/",
            "logo": {
                "@type": "ImageObject",
                "url": "https://rolv.io/icon.png",
            },
        },
    }
    if post.get("post_date"):
        ld_json["datePublished"] = post.get("post_date")
    if cover_image:
        ld_json["image"] = cover_image
    ld_json_script = json.dumps(ld_json, ensure_ascii=False).replace("</", "<\\/")

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - rolv Blog</title>
    <meta name="description" content="{subtitle}">
    <link rel="canonical" href="{canonical_url}">
    
    <!-- Open Graph / Social Meta -->
    <meta property="og:type" content="article">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{subtitle}">
    <meta property="og:url" content="{post_url}">
    {f'<meta property="og:image" content="{html.escape(cover_image)}">' if cover_image else ''}
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title}">
    <meta name="twitter:description" content="{subtitle}">
    {f'<meta name="twitter:image" content="{html.escape(cover_image)}">' if cover_image else ''}
    <script type="application/ld+json">{ld_json_script}</script>

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <link rel="icon" type="image/x-icon" href="../favicon.ico">
    <link rel="icon" type="image/svg+xml" href="../favicon.svg">
    <link rel="apple-touch-icon" href="../apple-touch-icon.png">
    <link rel="stylesheet" href="../styles.css?v=7">
</head>
<body>
    <div class="container">
        <!-- Navigation -->
        <nav>
            <a href="../index.html" class="logo">
                {LOGO_SVG}
                <span>rolv</span>
            </a>
            <div class="nav-links">
                <a href="../index.html">Home</a>
                <a href="../docs/index.html">Docs</a>
                <a href="index.html" style="color: var(--accent);">Blog</a>
                <a href="../plans.html">Plans</a>
                <a href="../teams.html">For Teams</a>
                <a href="../contact.html">Contact</a>
            </div>
        </nav>

        <article class="post-wrapper">
            <a href="index.html" class="post-back-link">
                &larr; Back to all articles
            </a>

            <header class="post-header">
                <h1>{title}</h1>
                {subtitle_html}
                <div class="post-byline-bar">
                    <span class="post-author-name">{html.escape(author_name)}</span>
                    <span class="byline-dot">&bull;</span>
                    <span class="post-date-read">{date_formatted}</span>
                    <span class="byline-dot">&bull;</span>
                    <span class="post-date-read">{read_time} min read</span>
                </div>
            </header>

{cover_image_html}

            <div class="post-content">
{body_html}
            </div>

            <div class="post-footer-box">
                <div class="post-footer-text">
                    <h4>Originally published on &gt;_ Hacks &amp; Recipes</h4>
                    <p>Read the discussion, leave comments, and join the conversation on Substack.</p>
                </div>
                <div class="post-footer-actions">
                    <a href="{canonical_url}" target="_blank" rel="noopener" class="btn btn-secondary" style="padding: 0.6rem 1.25rem; font-size: 0.9rem;">
                        View on Substack &nearr;
                    </a>
                    <a href="https://biodatahacks.substack.com/subscribe" target="_blank" rel="noopener" class="btn btn-primary" style="padding: 0.6rem 1.25rem; font-size: 0.9rem;">
                        Subscribe
                    </a>
                </div>
            </div>

            <div style="margin-top: 3rem; text-align: center;">
                <a href="index.html" class="post-back-link">
                    &larr; Back to all articles
                </a>
            </div>
        </article>

        <!-- Footer -->
        <footer>
            <div class="footer-content">
                <div class="footer-brand">
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" fill-rule="evenodd" clip-rule="evenodd" stroke-linejoin="round" stroke-miterlimit="2" height="24" preserveAspectRatio="xMidYMid meet">
                        <g transform="matrix(7.99889,0,0,7.99889,112,64.3929)">
                            <path d="M99.7,76.4L59.9,7.5C59.5,6.8 58.7,6.4 57.9,6.4L42,6.4C41.2,6.4 40.4,6.8 40,7.5L0.3,76.4C-0.1,77.1 -0.1,78 0.3,78.7L8.3,92.5C8.7,93.2 9.5,93.6 10.3,93.6L89.8,93.6C90.6,93.6 91.4,93.2 91.8,92.5L99.8,78.7C100.1,78 100.1,77.1 99.7,76.4ZM43.4,11L54,11L24.2,62.6C23.8,63.3 23.8,64.2 24.2,64.9C24.6,65.6 25.4,66 26.2,66L56.7,66L62,75.2L6.3,75.2L43.4,11ZM50,54.6L54,61.5L46,61.5L50,54.6ZM6.3,79.8L65.9,79.8C66.7,79.8 67.5,79.4 67.9,78.7C68.3,78 68.3,77.1 67.9,76.4L52.7,50L58,40.8L85.8,89L11.6,89L6.3,79.8ZM89.8,86.7L59.9,35.1C59.5,34.4 58.7,34 57.9,34C57.1,34 56.3,34.4 55.9,35.1L40.7,61.5L30.1,61.5L58,13.3L95.1,77.6L89.8,86.7Z" fill="#f8fafc" fill-rule="nonzero"/>
                        </g>
                    </svg>
                    <span>rolv</span>
                </div>
                <div class="footer-links">
                    <div class="footer-col">
                        <h4>Resources</h4>
                        <a href="../about.html">About</a>
                        <a href="../plans.html">Plans</a>
                        <a href="../teams.html">For Teams</a>
                        <a href="../docs/index.html">Docs</a>
                        <a href="index.html">Blog</a>
                        <a href="../contact.html">Contact Us</a>
                        <span class="footer-email">hello@rolv.io</span>
                    </div>
                    <div class="footer-col">
                        <h4>Legal</h4>
                        <a href="../page.html?md=privacy">Privacy Policy</a>
                        <a href="../page.html?md=terms">Terms of Service</a>
                        <a href="../page.html?md=refund">Refund Policy</a>
                    </div>
                </div>
            </div>
            <p class="footer-copyright">
                &copy; 2026 rolv technologies LLC
            </p>
        </footer>
    </div>
    {CLOUDFLARE_ANALYTICS}
</body>
</html>
'''


def generate_blog_redirect():
    """Generate website/blog.html as a redirect to blog/index.html."""
    return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="0; url=blog/index.html">
    <title>Redirecting to Blog...</title>
    <link rel="canonical" href="https://rolv.io/blog/index.html">
</head>
<body>
    <p>Redirecting to <a href="blog/index.html">rolv.io/blog</a>...</p>
</body>
</html>
'''


def main():
    os.makedirs(BLOG_DIR, exist_ok=True)
    raw_posts = fetch_posts()

    if not raw_posts:
        print("No posts found. Exiting.")
        return

    # Filter strictly for posts tagged with 'rolv'
    posts = [
        p for p in raw_posts
        if any(t.get("slug") == "rolv" or t.get("name", "").lower() == "rolv" for t in p.get("postTags", []))
    ]

    print(f"Filtered {len(posts)} posts tagged with 'rolv' (out of {len(raw_posts)} total posts).")

    # Clean up any previously generated post pages that are no longer tagged with 'rolv'
    valid_files = {f"{p.get('slug')}.html" for p in posts if p.get("slug")}
    for fname in os.listdir(BLOG_DIR):
        if fname.endswith(".html") and fname != "index.html":
            if fname not in valid_files:
                to_remove = os.path.join(BLOG_DIR, fname)
                os.remove(to_remove)
                print(f"Removed untagged article page: {fname}")

    # 1. Generate blog index
    index_html = generate_index_html(posts)
    index_path = os.path.join(BLOG_DIR, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_html)
    print(f"Generated {index_path}")

    # 2. Generate each post page (resolving & caching native video poster thumbnails)
    video_cache = _load_video_cache()
    initial_cache_snapshot = json.dumps(video_cache, sort_keys=True)
    poster_resolver = lambda upload_id, origin: fetch_video_thumbnail(
        upload_id, origin, video_cache=video_cache
    )
    for post in posts:
        slug = post.get("slug")
        if not slug:
            continue
        post_html = generate_post_html(post, poster_resolver=poster_resolver)
        post_path = os.path.join(BLOG_DIR, f"{slug}.html")
        with open(post_path, "w", encoding="utf-8") as f:
            f.write(post_html)
        print(f"Generated post page: {slug}.html")

    if json.dumps(video_cache, sort_keys=True) != initial_cache_snapshot or not os.path.exists(VIDEO_CACHE_FILE):
        _save_video_cache(video_cache)
        print(f"Saved video cache: {VIDEO_CACHE_FILE}")

    # 3. Generate redirect blog.html in website root
    redirect_html = generate_blog_redirect()
    redirect_path = os.path.join(WEBSITE_DIR, "blog.html")
    with open(redirect_path, "w", encoding="utf-8") as f:
        f.write(redirect_html)
    print(f"Generated redirect {redirect_path}")

    # 4. Regenerate sitemap.xml
    if SCRIPT_DIR not in sys.path:
        sys.path.insert(0, SCRIPT_DIR)
    import build_sitemap
    build_sitemap.build_sitemap(WEBSITE_DIR)

    print("Substack sync completed successfully!")


if __name__ == "__main__":
    main()
