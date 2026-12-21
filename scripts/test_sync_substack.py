#!/usr/bin/env python3
"""Unit and integration tests for sync_substack.py."""

import json
import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_sitemap
import sync_substack


class TestSyncSubstackEmbeds(unittest.TestCase):
    """Test video, iframe, and document attachment handling in sync_substack."""

    def test_native_video_placeholder_exact_markup(self):
        raw = (
            '<p>Before video</p>'
            '<div class="native-video-embed" data-component-name="VideoPlaceholder" '
            'data-attrs="{&quot;mediaUploadId&quot;:&quot;72987beb-50f0-4e86-b8c1-728e4b764f38&quot;,&quot;duration&quot;:null}">'
            '</div>'
            '<p>After video</p>'
        )
        out = sync_substack.sanitize_body_html(raw)
        self.assertIn('<figure class="blog-video-embed">', out)
        self.assertIn('<video controls playsinline preload="metadata">', out)
        self.assertIn(
            'src="https://biodatahacks.substack.com/api/v1/video/upload/72987beb-50f0-4e86-b8c1-728e4b764f38/src?type=mp4"',
            out,
        )
        self.assertIn('type="video/mp4"', out)
        self.assertNotIn("VideoPlaceholder", out)
        self.assertIn("<p>Before video</p>", out)
        self.assertIn("<p>After video</p>", out)

    def test_native_video_custom_origin_single_quotes_and_inner_content(self):
        raw = (
            "<div data-attrs='{&quot;mediaUploadId&quot;:&quot;abc_123-XYZ&quot;}' "
            "data-component-name='VideoEmbedPlayer' class='native-video-embed'>"
            "<div class='inner-spinner'>Loading...</div></div>"
            "<p>Following paragraph</p>"
        )
        out = sync_substack.sanitize_body_html(
            raw, canonical_url="https://example.substack.com/p/demo-post"
        )
        self.assertIn(
            'src="https://example.substack.com/api/v1/video/upload/abc_123-XYZ/src?type=mp4"',
            out,
        )
        self.assertIn(
            '<a href="https://example.substack.com/p/demo-post" target="_blank" rel="noopener">Watch video on Substack</a>',
            out,
        )
        self.assertNotIn("inner-spinner", out)
        self.assertIn("<p>Following paragraph</p>", out)

    def test_native_video_invalid_id_and_malformed_json(self):
        traversal = (
            '<div class="native-video-embed" data-component-name="VideoPlaceholder" '
            'data-attrs="{&quot;mediaUploadId&quot;:&quot;../../etc/passwd&quot;}"></div>'
        )
        out_traversal = sync_substack.sanitize_body_html(traversal)
        self.assertNotIn("<video", out_traversal)
        self.assertNotIn("etc/passwd", out_traversal.split("data-attrs")[1] if "<video" in out_traversal else "")

        script_id = (
            '<div class="native-video-embed" data-component-name="VideoPlaceholder" '
            'data-attrs="{&quot;mediaUploadId&quot;:&quot;123&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;&quot;}"></div>'
        )
        out_script = sync_substack.sanitize_body_html(script_id)
        self.assertNotIn("<video", out_script)
        self.assertNotIn("<script>alert(1)</script>", out_script)
        self.assertEqual(out_script, script_id)

        malformed = (
            '<div class="native-video-embed" data-component-name="VideoPlaceholder" '
            'data-attrs="{not valid json"></div>'
        )
        out_malformed = sync_substack.sanitize_body_html(malformed)
        self.assertNotIn("<video", out_malformed)
        self.assertEqual(out_malformed, malformed)

    def test_top_level_post_video_upload_id_prepend_and_dedup(self):
        post_without_inline = {
            "slug": "video-post",
            "title": "Video Post",
            "canonical_url": "https://biodatahacks.substack.com/p/video-post",
            "video_upload_id": "vid-999-abc",
            "body_html": "<p>Intro text</p>",
        }
        html_out = sync_substack.generate_post_html(post_without_inline)
        self.assertIn(
            'src="https://biodatahacks.substack.com/api/v1/video/upload/vid-999-abc/src?type=mp4"',
            html_out,
        )
        self.assertEqual(html_out.count("/api/v1/video/upload/vid-999-abc/src"), 1)

        post_with_inline_and_top = {
            "slug": "video-post-dup",
            "title": "Video Post Dup",
            "canonical_url": "https://biodatahacks.substack.com/p/video-post-dup",
            "videoUpload": {"id": "vid-999-abc"},
            "body_html": (
                '<div class="native-video-embed" data-component-name="VideoPlaceholder" '
                'data-attrs="{&quot;mediaUploadId&quot;:&quot;vid-999-abc&quot;}"></div>'
            ),
        }
        html_dedup = sync_substack.generate_post_html(post_with_inline_and_top)
        self.assertEqual(html_dedup.count("/api/v1/video/upload/vid-999-abc/src"), 1)

    def test_youtube_and_vimeo_embeds_and_existing_iframe_preserved(self):
        yt_with_start = (
            '<div class="youtube-wrap" data-component-name="Youtube2ToDOM" '
            'data-attrs="{&quot;videoId&quot;:&quot;nnIACRp_fkQ&quot;,&quot;startTime&quot;:42}"></div>'
        )
        out_yt = sync_substack.sanitize_body_html(yt_with_start)
        self.assertIn(
            'src="https://www.youtube-nocookie.com/embed/nnIACRp_fkQ?start=42&amp;rel=0"',
            out_yt,
        )
        self.assertIn('class="blog-iframe-embed"', out_yt)

        yt_no_start = (
            '<div data-component-name="YoutubeToDOM" '
            'data-attrs="{&quot;videoId&quot;:&quot;dQw4w9WgXcQ&quot;}"></div>'
        )
        out_yt_no_start = sync_substack.sanitize_body_html(yt_no_start)
        self.assertIn(
            'src="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0"',
            out_yt_no_start,
        )

        vimeo = (
            '<div class="vimeo-wrap" data-component-name="VimeoToDOM" '
            'data-attrs="{&quot;videoId&quot;:&quot;123456789&quot;}"></div>'
        )
        out_vimeo = sync_substack.sanitize_body_html(vimeo)
        self.assertIn('src="https://player.vimeo.com/video/123456789"', out_vimeo)

        existing_iframe = (
            '<div class="youtube-wrap" data-component-name="Youtube2ToDOM" '
            'data-attrs="{&quot;videoId&quot;:&quot;nnIACRp_fkQ&quot;}">'
            '<iframe src="https://www.youtube-nocookie.com/embed/nnIACRp_fkQ"></iframe>'
            '</div>'
        )
        out_existing = sync_substack.sanitize_body_html(existing_iframe)
        self.assertEqual(out_existing.count("<iframe"), 1)
        self.assertNotIn("blog-iframe-embed", out_existing)

    def test_file_embed_placeholder_from_data_attrs(self):
        raw = (
            '<div class="file-embed-wrapper" data-component-name="FileEmbedToDOM" '
            'data-attrs="{&quot;url&quot;:&quot;https://substackcdn.com/file/protocol.pdf&quot;,'
            '&quot;title&quot;:&quot;Protocol &amp; <Guide>&quot;,'
            '&quot;size&quot;:2516582,'
            '&quot;type&quot;:&quot;application/pdf&quot;}"></div>'
        )
        out = sync_substack.sanitize_body_html(raw)
        self.assertIn('class="file-embed-wrapper blog-file-embed"', out)
        self.assertIn("Protocol &amp; &lt;Guide&gt;", out)
        self.assertIn("PDF \u2022 2.4 MB", out)
        self.assertIn(
            '<a class="file-embed-button" href="https://substackcdn.com/file/protocol.pdf" target="_blank" rel="noopener">Download</a>',
            out,
        )

    def test_prerendered_file_embed_wrapper_with_nested_divs(self):
        raw = (
            '<div class="file-embed-wrapper" data-component-name="FileEmbed">'
            '<div class="file-embed-details">'
            '<span class="file-title">Dataset_Results.xlsx</span>'
            '<span class="file-meta">XLSX • 145 KB</span>'
            '</div>'
            '<div class="file-embed-button">'
            '<a href="https://bucketeer.s3.amazonaws.com/Dataset_Results.xlsx">Download</a>'
            '</div>'
            '</div>'
            '<p>Paragraph after attachment must remain intact.</p>'
        )
        out = sync_substack.sanitize_body_html(raw)
        self.assertIn('<span class="file-title">Dataset_Results.xlsx</span>', out)
        self.assertIn('<div class="file-embed-details">', out)
        self.assertIn(
            '<a href="https://bucketeer.s3.amazonaws.com/Dataset_Results.xlsx" target="_blank" rel="noopener">Download</a>',
            out,
        )
        self.assertIn("<p>Paragraph after attachment must remain intact.</p>", out)

    def test_file_embed_rejects_unsafe_url_and_escapes_html(self):
        unsafe = (
            '<div class="file-embed" data-component-name="FileToDOM" '
            'data-attrs="{&quot;url&quot;:&quot;javascript:alert(1)&quot;,&quot;name&quot;:&quot;evil.pdf&quot;}"></div>'
        )
        out_unsafe = sync_substack.sanitize_body_html(unsafe)
        self.assertNotIn("blog-file-embed", out_unsafe)
        self.assertNotIn('href="javascript:', out_unsafe)

        xss_title = (
            '<div class="file-embed" data-component-name="FileEmbed" '
            'data-attrs="{&quot;url&quot;:&quot;https://cdn.example.com/a.pdf&quot;,&quot;title&quot;:&quot;<img src=x onerror=alert(1)>&quot;}"></div>'
        )
        out_escaped = sync_substack.sanitize_body_html(xss_title)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", out_escaped)
        self.assertNotIn("<img src=x", out_escaped)

    def test_video_poster_resolver_and_safety(self):
        raw = (
            '<div class="native-video-embed" data-component-name="VideoPlaceholder" '
            'data-attrs="{&quot;mediaUploadId&quot;:&quot;vid-poster-1&quot;}"></div>'
        )
        seen = []

        def resolver(upload_id, origin):
            seen.append((upload_id, origin))
            return "https://substack-video.s3.amazonaws.com/thumb.png"

        out = sync_substack.sanitize_body_html(
            raw,
            canonical_url="https://biodatahacks.substack.com/p/test",
            poster_resolver=resolver,
        )
        self.assertEqual(seen, [("vid-poster-1", "https://biodatahacks.substack.com")])
        self.assertIn(
            '<video controls playsinline preload="metadata" poster="https://substack-video.s3.amazonaws.com/thumb.png">',
            out,
        )

        # Unsafe javascript: poster URL is ignored
        out_unsafe = sync_substack.sanitize_body_html(
            raw, poster_resolver=lambda _id, _origin: "javascript:alert(1)"
        )
        self.assertIn('<video controls playsinline preload="metadata">', out_unsafe)
        self.assertNotIn("poster=", out_unsafe)

        # Resolver returning None omits poster cleanly
        out_none = sync_substack.sanitize_body_html(
            raw, poster_resolver=lambda _id, _origin: None
        )
        self.assertIn('<video controls playsinline preload="metadata">', out_none)
        self.assertNotIn("poster=", out_none)

    def test_top_level_video_uses_thumbnail_url(self):
        post = {
            "slug": "top-video-thumb",
            "title": "Top Video Thumb",
            "canonical_url": "https://biodatahacks.substack.com/p/top-video-thumb",
            "videoUpload": {
                "id": "vid-top-thumb",
                "thumbnail_url": "https://substack-video.s3.amazonaws.com/top.png",
            },
            "body_html": "<p>Body</p>",
        }
        rendered = sync_substack.generate_post_html(post)
        self.assertIn(
            '<video controls playsinline preload="metadata" poster="https://substack-video.s3.amazonaws.com/top.png">',
            rendered,
        )

    def test_fetch_video_thumbnail_cache_only(self):
        cache = {"vid-cached": {"thumbnail_url": "https://cdn.example.com/cached.png"}}
        hit = sync_substack.fetch_video_thumbnail(
            "vid-cached", video_cache=cache, allow_network=False
        )
        self.assertEqual(hit, "https://cdn.example.com/cached.png")

        miss = sync_substack.fetch_video_thumbnail(
            "vid-missing", video_cache=cache, allow_network=False
        )
        self.assertIsNone(miss)

    def test_integration_with_cached_post_every_approved_drug(self):
        cache_path = os.path.join(SCRIPT_DIR, "posts_cache.json")
        with open(cache_path, "r", encoding="utf-8") as f:
            posts = json.load(f).get("posts", [])
        target = next(
            (p for p in posts if p.get("slug") == "every-approved-drug-vs-every-protein"),
            None,
        )
        self.assertIsNotNone(target)
        video_cache = sync_substack._load_video_cache()
        rendered = sync_substack.generate_post_html(
            target,
            poster_resolver=lambda uid, origin: sync_substack.fetch_video_thumbnail(
                uid, origin, video_cache=video_cache, allow_network=False
            ),
        )
        self.assertIn('<figure class="blog-video-embed">', rendered)
        self.assertIn(
            'src="https://biodatahacks.substack.com/api/v1/video/upload/72987beb-50f0-4e86-b8c1-728e4b764f38/src?type=mp4"',
            rendered,
        )
        self.assertIn(
            'poster="https://substack-video.s3.amazonaws.com/',
            rendered,
        )
        self.assertNotIn("post-featured-image", rendered)
        self.assertNotIn("VideoPlaceholder", rendered)
        self.assertIn("../styles.css?v=7", rendered)

        guide = next(
            (p for p in posts if p.get("slug") == "practical-guide-for-reviewing-third"),
            None,
        )
        if guide is not None:
            rendered_guide = sync_substack.generate_post_html(guide)
            self.assertNotIn("post-featured-image", rendered_guide)
            self.assertEqual(rendered_guide.count("file-embed-button wide"), 1)
            self.assertNotIn("file-embed-button narrow", rendered_guide)

    def test_dedupes_substack_file_embed_wide_and_narrow_buttons(self):
        raw = (
            '<div class="file-embed-wrapper" data-component-name="FileToDOM">'
            '<div class="file-embed-container-reader">'
            '<div class="file-embed-container-top">'
            '<image class="file-embed-thumbnail-default" src="https://substackcdn.com/icon.svg"></image>'
            '<div class="file-embed-details">'
            '<div class="file-embed-details-h1">Practical Guide</div>'
            '<div class="file-embed-details-h2">1000KB ∙ PDF file</div>'
            '</div>'
            '<a class="file-embed-button wide" href="https://biodatahacks.substack.com/api/v1/file/abc.pdf">'
            '<span class="file-embed-button-text">Download</span></a>'
            '</div>'
            '<a class="file-embed-button narrow" href="https://biodatahacks.substack.com/api/v1/file/abc.pdf">'
            '<span class="file-embed-button-text">Download</span></a>'
            '</div></div>'
        )
        out = sync_substack.sanitize_body_html(raw)
        self.assertEqual(out.count("Download"), 1)
        self.assertIn("file-embed-button wide", out)
        self.assertNotIn("file-embed-button narrow", out)
        self.assertIn('target="_blank"', out)
        self.assertIn('rel="noopener"', out)

    def test_cover_image_suppressed_only_when_duplicated_in_body(self):
        uuid_key = "e7389347-9bd1-472a-abd4-80212bb37623_1344x452.png"
        cover_url = f"https://substackcdn.com/image/fetch/f_auto/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F{uuid_key}"
        dup_post = {
            "slug": "dup-cover",
            "title": "Dup Cover",
            "cover_image": cover_url,
            "body_html": f'<figure><img src="https://substackcdn.com/image/fetch/w_1456/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2F{uuid_key}"></figure>',
        }
        rendered_dup = sync_substack.generate_post_html(dup_post)
        self.assertNotIn("post-featured-image", rendered_dup)
        self.assertIn(f'<meta property="og:image" content="{cover_url}">', rendered_dup)
        ld_match = re.search(
            r'<script type="application/ld\+json">(.*?)</script>', rendered_dup, re.DOTALL
        )
        self.assertIsNotNone(ld_match)
        self.assertEqual(json.loads(ld_match.group(1))["image"], cover_url)

        distinct_post = {
            "slug": "distinct-cover",
            "title": "Distinct Cover",
            "cover_image": "https://cdn.example.com/11111111-2222-3333-4444-555555555555_1200x630.png",
            "body_html": "<p>No matching image here.</p>",
        }
        rendered_distinct = sync_substack.generate_post_html(distinct_post)
        self.assertIn("post-featured-image", rendered_distinct)


class TestSeoAndSitemap(unittest.TestCase):
    """Test canonical tags and deterministic sitemap generation."""

    def test_blog_index_and_redirect_canonicals(self):
        index_html = sync_substack.generate_index_html([])
        self.assertIn('<link rel="canonical" href="https://rolv.io/blog/index.html">', index_html)
        self.assertIn('<meta property="og:url" content="https://rolv.io/blog/index.html">', index_html)
        self.assertIn('<meta property="og:image" content="https://rolv.io/og-image.png">', index_html)

        redirect_html = sync_substack.generate_blog_redirect()
        self.assertIn('<link rel="canonical" href="https://rolv.io/blog/index.html">', redirect_html)

    def test_blog_post_json_ld_valid_and_escapes_script_close(self):
        post = {
            "slug": "json-ld-test",
            "title": 'Test </script><script>alert(1)</script> & "Quotes"',
            "subtitle": "A short summary for structured data.",
            "canonical_url": "https://biodatahacks.substack.com/p/json-ld-test",
            "post_date": "2026-12-01T10:00:00.000Z",
            "cover_image": "https://cdn.example.com/cover.png",
            "publishedBylines": [{"name": "Jane Doe"}],
            "body_html": "<p>Hello world</p>",
        }
        rendered = sync_substack.generate_post_html(post)
        match = re.search(
            r'<script type="application/ld\+json">(.*?)</script>',
            rendered,
            re.DOTALL,
        )
        self.assertIsNotNone(match)
        raw_json = match.group(1)
        self.assertNotIn("</script>", raw_json)
        data = json.loads(raw_json)
        self.assertEqual(data["@type"], "BlogPosting")
        self.assertEqual(data["headline"], post["title"])
        self.assertEqual(data["author"], {"@type": "Person", "name": "Jane Doe"})
        self.assertEqual(data["publisher"]["name"], "rolv")
        self.assertEqual(data["datePublished"], post["post_date"])
        self.assertEqual(data["mainEntityOfPage"], post["canonical_url"])
        self.assertEqual(data["image"], post["cover_image"])

    def test_build_sitemap_filters_external_canonicals_and_redirects(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(os.path.join(tmpdir, "docs"))
            os.makedirs(os.path.join(tmpdir, "blog"))

            for name in ("index.html", "plans.html", "teams.html", "about.html", "contact.html", "blog.html", "docs.html", "page.html"):
                with open(os.path.join(tmpdir, name), "w", encoding="utf-8") as f:
                    f.write("<html><head></head><body></body></html>")

            for name in ("index.html", "zeta.html", "alpha.html"):
                with open(os.path.join(tmpdir, "docs", name), "w", encoding="utf-8") as f:
                    f.write(f'<html><head><link rel="canonical" href="https://rolv.io/docs/{name}"></head></html>')

            with open(os.path.join(tmpdir, "blog", "index.html"), "w", encoding="utf-8") as f:
                f.write('<html><head><link rel="canonical" href="https://rolv.io/blog/index.html"></head></html>')
            with open(os.path.join(tmpdir, "blog", "self-post.html"), "w", encoding="utf-8") as f:
                f.write('<html><head><link rel="canonical" href="https://rolv.io/blog/self-post.html"></head></html>')
            with open(os.path.join(tmpdir, "blog", "no-canonical-post.html"), "w", encoding="utf-8") as f:
                f.write("<html><head></head></html>")
            with open(os.path.join(tmpdir, "blog", "substack-post.html"), "w", encoding="utf-8") as f:
                f.write(
                    "<html><head><link rel='canonical' "
                    "href='https://biodatahacks.substack.com/p/substack-post'></head></html>"
                )

            xml_text = build_sitemap.build_sitemap(tmpdir)
            root = ET.fromstring(xml_text)
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [el.text for el in root.findall("sm:url/sm:loc", ns)]

            self.assertEqual(
                locs,
                [
                    "https://rolv.io/",
                    "https://rolv.io/plans.html",
                    "https://rolv.io/teams.html",
                    "https://rolv.io/docs/index.html",
                    "https://rolv.io/blog/index.html",
                    "https://rolv.io/about.html",
                    "https://rolv.io/contact.html",
                    "https://rolv.io/docs/alpha.html",
                    "https://rolv.io/docs/zeta.html",
                    "https://rolv.io/blog/no-canonical-post.html",
                    "https://rolv.io/blog/self-post.html",
                ],
            )
            for excluded in ("blog.html", "docs.html", "page.html", "substack-post.html"):
                self.assertFalse(any(excluded in u for u in locs), f"Unexpected {excluded} in sitemap")


if __name__ == "__main__":
    unittest.main()
