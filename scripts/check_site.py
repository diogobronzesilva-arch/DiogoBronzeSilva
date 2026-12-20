#!/usr/bin/env python3
"""Static consistency checks for diogobronzesilva.com.

The checker intentionally uses only Python's standard library so the GitHub
Action stays small, deterministic and dependency-free.
"""

from __future__ import annotations

from datetime import datetime
import json
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE_ORIGIN = "https://diogobronzesilva.com"
SITE_HOST = "diogobronzesilva.com"
TEMPLATE = Path("notes/_template.html")
NOT_FOUND = Path("404.html")
NOTES_INDEXES = (Path("notes/index.html"), Path("notes/pt/index.html"))

REQUIRED_META_NAMES = {
    "description",
    "author",
    "twitter:card",
    "twitter:title",
    "twitter:description",
    "twitter:image",
    "twitter:image:alt",
}
REQUIRED_OG_PROPERTIES = {
    "og:title",
    "og:description",
    "og:type",
    "og:url",
    "og:image",
    "og:image:alt",
    "og:site_name",
}
PLACEHOLDERS = (
    "TITLE OF THE NOTE",
    "Title of the note",
    "ONE SENTENCE ABOUT THIS NOTE",
    "One line that states the argument.",
    "SLUG-DA-NOTA",
)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang: str | None = None
        self.title_parts: list[str] = []
        self.in_title = False
        self.h1_count = 0
        self.has_video_player = False
        self.body_text_parts: list[str] = []
        self._in_body = False
        self._ignore_body_text = False
        self._hidden_elements: list[str] = []
        self.meta_names: dict[str, str] = {}
        self.meta_properties: dict[str, str] = {}
        self.duplicate_meta_names: list[str] = []
        self.duplicate_meta_properties: list[str] = []
        self.canonicals: list[str] = []
        self.references: list[tuple[str, str, str]] = []
        self.images: list[dict[str, str]] = []
        self.anchors: list[dict[str, str]] = []
        self.executable_scripts: list[dict[str, str]] = []
        self.unprotected_mailtos: list[str] = []
        self._email_off = False
        self.navigation_links: list[str] = []
        self._in_navigation = False
        self.inputs: list[dict[str, str]] = []
        self.labels_for: set[str] = set()
        self.idrefs: list[tuple[str, str]] = []
        self.forms: list[dict[str, str]] = []
        self.ids: list[str] = []
        self.stylesheets: list[str] = []
        self.rss_links: list[str] = []
        self.json_ld_blocks: list[str] = []
        self._json_ld_buffer: list[str] | None = None

    @staticmethod
    def _attrs(attrs: list[tuple[str, str | None]]) -> dict[str, str]:
        return {key.lower(): (value or "") for key, value in attrs}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        data = self._attrs(attrs)
        if tag == "body":
            self._in_body = True
        if tag in {"script", "style"}:
            self._ignore_body_text = True
        # Closed details remain reader-accessible; hidden/template content does not.
        void_tags = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
        hidden_style = re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b", data.get("style", ""), re.I)
        if self._in_body and tag not in void_tags and (
            self._hidden_elements or "hidden" in data or hidden_style or tag == "template"
        ):
            self._hidden_elements.append(tag)
        if tag == "video" or (tag == "iframe" and data.get("src")):
            self.has_video_player = True
        if tag == "h1":
            self.h1_count += 1

        if tag == "html" and self.lang is None:
            self.lang = data.get("lang", "").strip()
        if tag == "title":
            self.in_title = True
        if "id" in data:
            self.ids.append(data["id"])

        if tag == "meta":
            content = data.get("content", "").strip()
            if data.get("name"):
                meta_name = data["name"].lower()
                if meta_name in self.meta_names:
                    self.duplicate_meta_names.append(meta_name)
                self.meta_names[meta_name] = content
            if data.get("property"):
                meta_prop = data["property"].lower()
                if meta_prop in self.meta_properties:
                    self.duplicate_meta_properties.append(meta_prop)
                self.meta_properties[meta_prop] = content

        if tag == "link" and data.get("href"):
            href = data["href"]
            rel_tokens = {token.lower() for token in data.get("rel", "").split()}
            self.references.append((tag, "href", href))
            if "canonical" in rel_tokens:
                self.canonicals.append(href)
            if "stylesheet" in rel_tokens:
                self.stylesheets.append(href)
            if (
                "alternate" in rel_tokens
                and data.get("type", "").lower() == "application/rss+xml"
            ):
                self.rss_links.append(href)

        if tag == "nav" and "nav" in data.get("class", "").split():
            self._in_navigation = True
        if tag == "script" and data.get("type", "").lower() not in {"application/ld+json", "application/json"}:
            self.executable_scripts.append(data)
        if tag == "a":
            self.anchors.append(data)
            if data.get("href", "").lower().startswith("mailto:") and not self._email_off:
                self.unprotected_mailtos.append(data["href"])
            if self._in_navigation:
                self.navigation_links.append(data.get("href", ""))
            if data.get("href"):
                self.references.append((tag, "href", data["href"]))

        if tag == "img":
            self.images.append(data)
            if data.get("src"):
                self.references.append((tag, "src", data["src"]))

        if tag in {"script", "source"} and data.get("src"):
            self.references.append((tag, "src", data["src"]))

        if tag == "source" and data.get("srcset"):
            for item in data["srcset"].split(","):
                url = item.strip().split()[0] if item.strip() else ""
                if url:
                    self.references.append((tag, "srcset", url))

        if tag == "input":
            self.inputs.append(data)

        if tag == "label" and data.get("for"):
            self.labels_for.add(data["for"])
            self.idrefs.append(("for", data["for"]))
        for ref_attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
            if data.get(ref_attr):
                for target_id in data[ref_attr].split():
                    self.idrefs.append((ref_attr, target_id))
        if tag == "form":
            self.forms.append(data)

        if tag == "script" and data.get("type", "").lower() == "application/ld+json":
            self._json_ld_buffer = []

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._hidden_elements:
            last = len(self._hidden_elements) - 1 - self._hidden_elements[::-1].index(tag)
            del self._hidden_elements[last:]
        if tag == "body":
            self._in_body = False
        if tag in {"script", "style"}:
            self._ignore_body_text = False
        if tag == "nav":
            self._in_navigation = False
        if tag == "title":
            self.in_title = False
        if tag == "script" and self._json_ld_buffer is not None:
            self.json_ld_blocks.append("".join(self._json_ld_buffer).strip())
            self._json_ld_buffer = None

    def handle_comment(self, data: str) -> None:
        if data.strip() == "email_off":
            self._email_off = True
        elif data.strip() == "/email_off":
            self._email_off = False

    def handle_data(self, data: str) -> None:
        if self._in_body and not self._ignore_body_text and not self._hidden_elements:
            self.body_text_parts.append(data)
        if self.in_title:
            self.title_parts.append(data)
        if self._json_ld_buffer is not None:
            self._json_ld_buffer.append(data)

    @property
    def title(self) -> str:
        return "".join(self.title_parts).strip()


class Report:
    def __init__(self) -> None:
        self.errors: list[tuple[str | None, str]] = []
        self.sections: list[str] = []

    def error(self, message: str, path: Path | str | None = None) -> None:
        self.errors.append((str(path) if path is not None else None, message))

    def passed(self, label: str) -> None:
        self.sections.append(label)

    def finish(self) -> int:
        if self.errors:
            print(f"Site validation failed with {len(self.errors)} error(s).")
            for path, message in self.errors:
                safe = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
                if path:
                    print(f"::error file={path}::{safe}")
                    print(f"ERROR {path}: {message}")
                else:
                    print(f"::error::{safe}")
                    print(f"ERROR: {message}")
            return 1

        for label in self.sections:
            print(f"OK  {label}")
        print("\nSite validation passed.")
        return 0


def relative(path: Path) -> Path:
    return path.relative_to(ROOT)


def is_app_file(rel: Path) -> bool:
    return len(rel.parts) >= 2 and rel.parts[0] == "vitachart" and rel.parts[1] == "app"


def is_note_article(rel: Path) -> bool:
    return rel.parts[0] == "notes" and rel.name == "index.html" and rel not in NOTES_INDEXES


def is_note_translation(rel: Path) -> bool:
    return len(rel.parts) == 4 and rel.parts[0] == "notes" and rel.parts[2] == "pt" and rel.name == "index.html"


def published_html_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*.html"):
        rel = relative(path)
        if any(part in {".git", "dist"} for part in rel.parts) or rel in {TEMPLATE, NOT_FOUND} or is_app_file(rel):
            continue
        files.append(path)
    return sorted(files)


def all_html_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.html")
        if not any(part in {".git", "dist"} for part in relative(path).parts)
        and not is_app_file(relative(path))
    )


def public_path_for_file(rel: Path) -> str:
    if rel == Path("index.html"):
        return "/"
    if rel.name == "index.html":
        return "/" + rel.parent.as_posix().strip("/") + "/"
    return "/" + rel.as_posix()


def expected_url(rel: Path) -> str:
    return SITE_ORIGIN + public_path_for_file(rel)


def parse_page(path: Path, report: Report) -> PageParser | None:
    parser = PageParser()
    try:
        parser.feed(path.read_text(encoding="utf-8"))
        parser.close()
    except (OSError, UnicodeError) as exc:
        report.error(f"Could not read HTML: {exc}", relative(path))
        return None
    return parser


def local_target(page_rel: Path, raw_url: str) -> Path | None:
    raw_url = raw_url.strip()
    if not raw_url or raw_url.startswith("#"):
        return None

    split = urlsplit(raw_url)
    scheme = split.scheme.lower()
    if scheme in {"mailto", "tel", "javascript", "data"}:
        return None
    if scheme and scheme not in {"http", "https"}:
        return None
    if split.netloc and split.hostname != SITE_HOST:
        return None

    path = unquote(split.path)
    if not path:
        path = "/"

    if path.startswith("/"):
        normalized = posixpath.normpath(path).lstrip("/")
    else:
        normalized = posixpath.normpath((page_rel.parent / path).as_posix())

    if normalized in {"", "."}:
        return Path("index.html")
    if normalized == ".." or normalized.startswith("../"):
        return Path(normalized)

    candidate = Path(normalized)
    if path.endswith("/"):
        candidate = candidate / "index.html"
    elif not candidate.suffix and (ROOT / candidate).is_dir():
        candidate = candidate / "index.html"
    return candidate


def check_reference(page_rel: Path, raw_url: str, report: Report, label: str) -> None:
    target = local_target(page_rel, raw_url)
    if target is None:
        return
    if target.as_posix().startswith("../") or not (ROOT / target).exists():
        report.error(f"Broken internal {label}: {raw_url}", page_rel)


def check_page_shell(report: Report, rel: Path, parser: PageParser) -> None:
    """Keep the shared shell usable and isolate the demonstration script."""
    if not any(a.get("href") == "#main" and "skip" in a.get("class", "").split() for a in parser.anchors):
        report.error("Missing styled skip link to #main.", rel)
    home_links = ("/", "/pt/") if (parser.lang or "").startswith("pt") else ("/",)
    if not any(a.get("href") in home_links and "wordmark" in a.get("class", "").split() for a in parser.anchors):
        report.error("Missing shared wordmark link to Home.", rel)
    for href in parser.unprotected_mailtos:
        report.error(f"Unprotected mailto link: {href}; use Cloudflare email_off markers.", rel)

    expected = None
    demo_pages = {Path("vitachart") / variant / "index.html" for variant in ("", "pt", "es", "fr")}
    if rel in demo_pages:
        expected = "/assets/js/vitachart-demo.js"
    elif rel in {Path("notes/index.html"), Path("notes/pt/index.html")}:
        expected = "/assets/js/notes-filter.js"
    elif rel == TEMPLATE or is_note_article(rel):
        expected = "/assets/js/note-share.js"

    scripts = parser.executable_scripts
    if expected:
        if len(scripts) != 1 or scripts[0].get("src", "").partition("?")[0] != expected or "defer" not in scripts[0]:
            report.error(f"Page must load only its deferred local script: {expected}", rel)
    elif scripts:
        report.error("Executable JavaScript is not allowed on this route.", rel)


def check_html(report: Report) -> dict[Path, PageParser]:
    parsed: dict[Path, PageParser] = {}
    asset_versions: dict[str, dict[Path, str]] = {}

    for path in all_html_files():
        rel = relative(path)
        parser = parse_page(path, report)
        if parser is None:
            continue
        parsed[rel] = parser
        check_page_shell(report, rel, parser)

        expected_navigation = ["/", "/work/", "/projects/", "/notes/", "/contact/"]
        if (parser.lang or "").startswith("pt"):
            expected_navigation = [href + "pt/" for href in expected_navigation]
        if parser.navigation_links != expected_navigation:
            report.error("Global navigation must include Home, Work, Projects, Notes and Contact in order.", rel)

        if not parser.lang:
            report.error("Missing non-empty <html lang>.", rel)
        if not parser.title:
            report.error("Missing or empty <title>.", rel)
        for dup_name in parser.duplicate_meta_names:
            report.error(f"Duplicate <meta name=\"{dup_name}\">.", rel)
        for dup_prop in parser.duplicate_meta_properties:
            report.error(f"Duplicate <meta property=\"{dup_prop}\">.", rel)

        seen_ids: set[str] = set()
        for element_id in parser.ids:
            if not element_id:
                report.error("Empty id attribute.", rel)
            elif element_id in seen_ids:
                report.error(f"Duplicate id: {element_id}", rel)
            seen_ids.add(element_id)

        for img in parser.images:
            if "alt" not in img:
                report.error(f"Image is missing alt attribute: {img.get('src', '<no src>')}", rel)

        for anchor in parser.anchors:
            if anchor.get("target", "").lower() == "_blank":
                rel_tokens = {token.lower() for token in anchor.get("rel", "").split()}
                if "noopener" not in rel_tokens:
                    report.error(
                        f"target=\"_blank\" link is missing rel=\"noopener\": {anchor.get('href', '')}",
                        rel,
                    )

        for form in parser.forms:
            if form.get("target", "").lower() == "_blank":
                rel_tokens = {token.lower() for token in form.get("rel", "").split()}
                if "noopener" not in rel_tokens:
                    report.error(
                        f"target=\"_blank\" form is missing rel=\"noopener\": {form.get('action', '')}",
                        rel,
                    )

        for ref_attr, target_id in parser.idrefs:
            if target_id not in seen_ids:
                report.error(f"Broken {ref_attr} reference to missing id: {target_id}", rel)

        for field in parser.inputs:
            input_type = field.get("type", "text").lower()
            if input_type == "hidden":
                continue
            field_id = field.get("id", "")
            if not field_id:
                report.error("Non-hidden input is missing an id.", rel)
            elif (
                field_id not in parser.labels_for
                and not field.get("aria-label")
                and not field.get("aria-labelledby")
            ):
                report.error(f"Input #{field_id} has no associated label.", rel)
            if input_type == "email" and "required" not in field:
                report.error(f"Email input #{field_id or '<no id>'} should be required.", rel)

        for tag, attr, url in parser.references:
            if rel == TEMPLATE and "SLUG-DA-NOTA" in url:
                continue
            check_reference(rel, url, report, f"{tag} {attr}")

        for key in ("og:image",):
            value = parser.meta_properties.get(key)
            if value:
                check_reference(rel, value, report, key)
        for key in ("twitter:image",):
            value = parser.meta_names.get(key)
            if value:
                check_reference(rel, value, report, key)

        local_styles = [href for href in parser.stylesheets if urlsplit(href).path == "/assets/css/site.css"]
        if len(local_styles) != 1:
            report.error("Expected exactly one /assets/css/site.css stylesheet reference.", rel)

        for href in parser.stylesheets:
            css_asset = urlsplit(href).path
            if css_asset.startswith("/assets/css/"):
                version = parse_qs(urlsplit(href).query).get("v", [])
                if len(version) != 1 or not version[0]:
                    report.error(f"{css_asset} reference must include exactly one non-empty ?v= cache key.", rel)
                else:
                    asset_versions.setdefault(css_asset, {})[rel] = version[0]

        for script in parser.executable_scripts:
            src = script.get("src", "")
            js_asset = urlsplit(src).path
            if js_asset.startswith("/assets/js/"):
                version = parse_qs(urlsplit(src).query).get("v", [])
                if len(version) != 1 or not version[0]:
                    report.error(f"{js_asset} reference must include exactly one non-empty ?v= cache key.", rel)
                else:
                    asset_versions.setdefault(js_asset, {})[rel] = version[0]

    for asset_path, versions_by_page in sorted(asset_versions.items()):
        unique_versions = sorted(set(versions_by_page.values()))
        if len(unique_versions) != 1:
            details = ", ".join(f"{path}={version}" for path, version in sorted(versions_by_page.items()))
            report.error(f"Mixed {asset_path} cache versions: {details}")

    published = {relative(path) for path in published_html_files()}
    for rel in sorted(published):
        parser = parsed.get(rel)
        if parser is None:
            continue

        text = (ROOT / rel).read_text(encoding="utf-8")
        for placeholder in PLACEHOLDERS:
            if placeholder in text:
                report.error(f"Published page contains template placeholder: {placeholder}", rel)

        for name in sorted(REQUIRED_META_NAMES):
            if not parser.meta_names.get(name):
                report.error(f"Missing meta name=\"{name}\".", rel)
        for prop in sorted(REQUIRED_OG_PROPERTIES):
            if not parser.meta_properties.get(prop):
                report.error(f"Missing meta property=\"{prop}\".", rel)

        if len(parser.canonicals) != 1:
            report.error("Published page must have exactly one canonical URL.", rel)
        else:
            canonical = parser.canonicals[0]
            if canonical != expected_url(rel):
                report.error(
                    f"Canonical mismatch: expected {expected_url(rel)}, found {canonical}",
                    rel,
                )

        og_url = parser.meta_properties.get("og:url")
        if og_url and og_url != expected_url(rel):
            report.error(f"og:url mismatch: expected {expected_url(rel)}, found {og_url}", rel)

        if parser.rss_links != ["/feed.xml"]:
            report.error("Published page must expose one RSS alternate link to /feed.xml.", rel)

        if not parser.json_ld_blocks:
            report.error("Published page is missing JSON-LD.", rel)
        for index, block in enumerate(parser.json_ld_blocks, start=1):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                report.error(f"Invalid JSON-LD block {index}: {exc.msg} at line {exc.lineno}", rel)

    template = parsed.get(TEMPLATE)
    if template is None:
        report.error("Missing notes/_template.html.", TEMPLATE)
    elif "noindex" not in template.meta_names.get("robots", "").lower():
        report.error("Notes template must remain noindex.", TEMPLATE)

    not_found = parsed.get(NOT_FOUND)
    if not_found is None:
        report.error("Missing 404.html.", NOT_FOUND)
    elif "noindex" not in not_found.meta_names.get("robots", "").lower():
        report.error("404 page must remain noindex.", NOT_FOUND)

    report.passed("HTML structure, metadata, accessibility basics and internal references")
    report.passed("JSON-LD syntax and canonical/Open Graph URL consistency")
    report.passed("Single cache version across all versioned /assets/css/ and /assets/js/ files")
    return parsed


def check_sitemap(report: Report) -> None:
    path = ROOT / "sitemap.xml"
    try:
        tree = ET.parse(path)
    except (ET.ParseError, OSError) as exc:
        report.error(f"Invalid sitemap.xml: {exc}", Path("sitemap.xml"))
        return

    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    locs = [(node.text or "").strip() for node in tree.getroot().iter(namespace + "loc")]
    if len(locs) != len(set(locs)):
        report.error("sitemap.xml contains duplicate <loc> URLs.", Path("sitemap.xml"))

    expected = {expected_url(relative(path)) for path in published_html_files()}
    actual = set(locs)
    for url in sorted(expected - actual):
        report.error(f"Published page missing from sitemap: {url}", Path("sitemap.xml"))
    for url in sorted(actual - expected):
        report.error(f"Sitemap URL has no matching published HTML page: {url}", Path("sitemap.xml"))

    report.passed("sitemap.xml syntax and published-page coverage")


def check_feed(report: Report, parsed: dict[Path, PageParser]) -> None:
    path = ROOT / "feed.xml"
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        report.error(f"Invalid feed.xml: {exc}", Path("feed.xml"))
        return

    if root.tag != "rss":
        report.error("feed.xml root element must be <rss>.", Path("feed.xml"))
        return

    channel = root.find("channel")
    if channel is None:
        report.error("feed.xml is missing <channel>.", Path("feed.xml"))
        return
    if channel.find("lastBuildDate") is None:
        report.error("feed.xml is missing <lastBuildDate>.", Path("feed.xml"))

    links: list[str] = []
    for item in channel.findall("item"):
        link = (item.findtext("link") or "").strip()
        guid = (item.findtext("guid") or "").strip()
        title = (item.findtext("title") or "").strip()
        if not title:
            report.error("RSS item has an empty title.", Path("feed.xml"))
        if not link:
            report.error("RSS item has an empty link.", Path("feed.xml"))
            continue
        if guid != link:
            report.error(f"RSS guid must match link for {link}", Path("feed.xml"))
        links.append(link)
        target = local_target(Path("feed.xml"), link)
        if target is None or not (ROOT / target).exists():
            report.error(f"RSS item points to a missing page: {link}", Path("feed.xml"))

    if len(links) != len(set(links)):
        report.error("feed.xml contains duplicate item links.", Path("feed.xml"))

    note_articles = {
        expected_url(relative(path))
        for path in published_html_files()
        if is_note_article(relative(path)) and not is_note_translation(relative(path))
    }
    actual_links = set(links)
    for url in sorted(note_articles - actual_links):
        report.error(f"Published written note missing from RSS: {url}", Path("feed.xml"))
    for url in sorted(actual_links - note_articles):
        report.error(f"RSS contains a non-note or unpublished URL: {url}", Path("feed.xml"))

    def note_nav_href(slug: str, prefer_pt: bool) -> str:
        if prefer_pt and (ROOT / "notes" / slug / "pt" / "index.html").is_file():
            return f"/notes/{slug}/pt/"
        return f"/notes/{slug}/"

    for i, link in enumerate(links):
        target = local_target(Path("feed.xml"), link)
        if target is None or not (ROOT / target).exists():
            continue
        variants = [(target, False)]
        pt_variant = target.parent / "pt" / "index.html"
        if (ROOT / pt_variant).is_file():
            variants.append((pt_variant, True))

        for variant_path, prefer_pt in variants:
            try:
                page_html = (ROOT / variant_path).read_text(encoding="utf-8")
            except OSError as exc:
                report.error(f"Could not read note HTML: {exc}", variant_path)
                continue

            footer_match = re.search(r'<footer class="article__foot[^"]*">(.*?)</footer>', page_html, re.DOTALL)
            if not footer_match:
                report.error("Note article is missing an article__foot navigation footer.", variant_path)
                continue
            footer_content = footer_match.group(1)

            if i > 0:
                newer_slug = links[i - 1].rstrip("/").split("/")[-1]
                newer_href = note_nav_href(newer_slug, prefer_pt)
                if newer_href not in footer_content:
                    report.error(
                        f"Note navigation footer missing link to newer article: {newer_href}",
                        variant_path,
                    )
            elif "&larr;" in footer_content or "Mais recente" in footer_content or "Newer" in footer_content:
                report.error("Most recent note should not have a link to a newer note.", variant_path)

            if i < len(links) - 1:
                older_slug = links[i + 1].rstrip("/").split("/")[-1]
                older_href = note_nav_href(older_slug, prefer_pt)
                if older_href not in footer_content:
                    report.error(
                        f"Note navigation footer missing link to older article: {older_href}",
                        variant_path,
                    )
            elif "&rarr;" in footer_content or "Mais antigo" in footer_content or "Older" in footer_content:
                report.error("Oldest note should not have a link to an older note.", variant_path)

    expected_paths = [urlsplit(link).path for link in links]
    pt_expected_paths = [
        note_nav_href(path_str.strip("/").split("/")[-1], True)
        for path_str in expected_paths
    ]

    indexes = [
        (Path("index.html"), expected_paths[:4]),
        (Path("pt/index.html"), pt_expected_paths[:4]),
        (Path("notes/index.html"), expected_paths),
        (Path("notes/pt/index.html"), pt_expected_paths),
    ]
    for path, expected in indexes:
        if path not in parsed or not expected:
            continue
        entries = [
            (anchor.get("class", ""), anchor.get("href", ""))
            for anchor in parsed[path].anchors
            if "entry" in anchor.get("class", "").split()
            and anchor.get("href", "").startswith("/notes/")
        ]
        note_paths = [href for _, href in entries]
        if note_paths != expected:
            report.error("Written notes order and completeness must match feed.xml.", path)
        featured = [href for cls, href in entries if "entry--featured" in cls.split()]
        if featured != expected[:1]:
            report.error(f"Mark only the newest note ({expected[0]}) as entry--featured.", path)

    report.passed("feed.xml syntax, written-note policy, Home/Notes index parity and bidirectional article navigation")


def check_text_files(report: Report) -> None:
    published_pages = {expected_url(relative(path)) for path in published_html_files()}

    for doc_name in ("llms.txt", "llms-full.txt"):
        doc_path = ROOT / doc_name
        try:
            content = doc_path.read_text(encoding="utf-8")
        except OSError as exc:
            report.error(f"Could not read {doc_name}: {exc}", Path(doc_name))
            continue

        urls = re.findall(r"https://diogobronzesilva\.com/[^\s\]\)>]*", content)
        cleaned_urls: set[str] = set()
        for url in urls:
            cleaned = url.rstrip(".,;:")
            cleaned_urls.add(cleaned)
            target = local_target(Path(doc_name), cleaned)
            if target is None or not (ROOT / target).exists():
                report.error(f"{doc_name} points to a missing internal URL: {cleaned}", Path(doc_name))

        for page_url in sorted(published_pages - cleaned_urls):
            report.error(f"Published page missing from {doc_name}: {page_url}", Path(doc_name))

    robots_path = ROOT / "robots.txt"
    try:
        robots = robots_path.read_text(encoding="utf-8")
    except OSError as exc:
        report.error(f"Could not read robots.txt: {exc}", Path("robots.txt"))
    else:
        expected_line = f"Sitemap: {SITE_ORIGIN}/sitemap.xml"
        if expected_line not in robots.splitlines():
            report.error(f"robots.txt must contain: {expected_line}", Path("robots.txt"))
        if "README.md" in robots:
            report.error("robots.txt should not reference legacy /README.md Disallow rule.", Path("robots.txt"))

    report.passed("llms.txt, llms-full.txt internal URLs/published-page coverage and robots.txt sitemap declaration")


def check_cloudflare_infrastructure(report: Report) -> None:
    for legacy_file in (".htaccess", "_redirects"):
        if (ROOT / legacy_file).exists():
            report.error(f"Legacy {legacy_file} file should not exist in the repository.", Path(legacy_file))

    headers_path = ROOT / "_headers"
    if not headers_path.exists():
        report.error("Missing Cloudflare Pages _headers file.", Path("_headers"))
    else:
        try:
            headers_content = headers_path.read_text(encoding="utf-8")
        except OSError as exc:
            report.error(f"Could not read _headers: {exc}", Path("_headers"))
        else:
            required_security_headers = [
                "Strict-Transport-Security",
                "X-Content-Type-Options: nosniff",
                "X-Frame-Options: SAMEORIGIN",
                "Referrer-Policy: strict-origin-when-cross-origin",
                "Permissions-Policy",
            ]
            for header in required_security_headers:
                if header not in headers_content:
                    report.error(f"_headers is missing required security directive: {header}", Path("_headers"))

            if not re.search(
                r"Cache-Control:\s*public,\s*max-age=0,\s*must-revalidate",
                headers_content,
                re.IGNORECASE,
            ):
                report.error(
                    "_headers must keep HTML and unversioned files revalidatable.",
                    Path("_headers"),
                )

            for asset_rule in ("/assets/fonts/*", "/assets/css/*", "/assets/js/*", "/assets/img/*"):
                if asset_rule not in headers_content:
                    report.error(
                        f"_headers must include an explicit cache policy for {asset_rule}.",
                        Path("_headers"),
                    )

    css_files = sorted((ROOT / "assets/css").glob("*.css"))
    found_site_fonts = False
    for css_path in css_files:
        css_rel = relative(css_path)
        css_text = css_path.read_text(encoding="utf-8")
        if "/vitachart/app/assets/" in css_text:
            report.error(
                f"{css_rel} must not couple directly to hashed /vitachart/app/assets/ files.",
                css_rel,
            )
        font_urls = re.findall(r"url\(['\"](/assets/fonts/[^'\"]+)['\"]\)", css_text)
        if css_path.name == "site.css" and font_urls:
            found_site_fonts = True
        for font_url in font_urls:
            if not (ROOT / font_url.lstrip("/")).is_file():
                report.error(f"Missing self-hosted font file referenced in {css_rel}: {font_url}", css_rel)
    if not found_site_fonts:
        report.error("site.css does not declare any self-hosted /assets/fonts/ @font-face URLs.", Path("assets/css/site.css"))

    mailto_pattern = re.compile(
        r"<!--email_off-->\s*<a\b[^>]*href=\"mailto:hello@diogobronzesilva\.com\"[^>]*>.*?</a>\s*<!--/email_off-->",
        re.DOTALL,
    )
    for page in (Path("contact/index.html"), Path("contact/pt/index.html"), Path("work/index.html"), Path("work/pt/index.html")):
        try:
            content = (ROOT / page).read_text(encoding="utf-8")
        except OSError as exc:
            report.error(f"Could not read {page}: {exc}", page)
        else:
            if not mailto_pattern.search(content):
                report.error(
                    "Public mailto link must be wrapped in Cloudflare email_off markers to remain usable without JavaScript.",
                    page,
                )

    report.passed("Cloudflare Pages infrastructure (_headers, font caching and mailto safeguards)")


def as_list(value: object) -> list:
    return value if isinstance(value, list) else ([] if value is None else [value])


def structured_nodes(value: object):
    """Visit JSON-LD objects, including arrays, graphs and nested entities."""
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from structured_nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from structured_nodes(child)


def readable_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    parser = PageParser()
    parser.feed("<body>" + value + "</body>")
    return " ".join(" ".join(parser.body_text_parts).split()).casefold()


PERSON_ID = f"{SITE_ORIGIN}/#person"
EXPECTED_PERSON_SAME_AS = {
    "https://www.linkedin.com/in/diogosilvae",
    "https://www.instagram.com/bronzeart.pt",
    "https://bronzeart.pt",
    "https://bronzepodcast.com",
    "https://github.com/diogobronzesilva-arch",
}


def has_tz_iso_timestamp(value: object) -> bool:
    """Return True when value is an ISO 8601 timestamp including time and timezone."""
    if not isinstance(value, str) or "T" not in value:
        return False
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return stamp.tzinfo is not None


def parsed_jsonld_nodes(parser: PageParser) -> list[dict]:
    """Collect all structured-data dict nodes from valid JSON-LD blocks on a page."""
    nodes: list[dict] = []
    for block in parser.json_ld_blocks:
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue  # check_html reports the syntax error.
        for node in structured_nodes(data):
            if isinstance(node, dict):
                nodes.append(node)
    return nodes


def check_discovery(report: Report, parsed: dict[Path, PageParser]) -> None:
    """Check search-facing consistency and crawlable in-page navigation."""
    def normal(value: str) -> str:
        return " ".join(value.split()).casefold()

    titles: dict[str, Path] = {}
    descriptions: dict[str, Path] = {}
    for rel, parser in parsed.items():
        if rel in {TEMPLATE, NOT_FOUND}:
            continue
        if parser.h1_count != 1:
            report.error(f"Published page must have one H1, found {parser.h1_count}.", rel)
        robots = parser.meta_names.get("robots", "").lower()
        if "noindex" in robots or "none" in {x.strip() for x in robots.split(",")}:
            report.error("Published page must remain indexable.", rel)
        for value, seen, label in ((parser.title, titles, "title"), (parser.meta_names.get("description", ""), descriptions, "description")):
            key = normal(value)
            if key and key in seen:
                report.error(f"Duplicate published {label}; also used by {seen[key]}.", rel)
            elif key:
                seen[key] = rel

        locale = parser.meta_properties.get("og:locale", "")
        if not locale or locale.split("_")[0] != (parser.lang or "").split("-")[0]:
            report.error("Open Graph locale must match the page language.", rel)
        visible = normal(" ".join(parser.body_text_parts))
        for node in parsed_jsonld_nodes(parser):
            types = as_list(node.get("@type"))
            if "FAQPage" in types:
                questions = as_list(node.get("mainEntity"))
                if not questions:
                    report.error("Structured FAQ must contain questions and answers.", rel)
                for question in questions:
                    if not isinstance(question, dict):
                        report.error("Structured FAQ question must be an object.", rel)
                        continue
                    name = readable_text(question.get("name"))
                    answers = as_list(question.get("acceptedAnswer"))
                    if not name or not answers or name not in visible:
                        report.error("Structured FAQ questions and answers must match visible page content.", rel)
                    for answer in answers:
                        value = readable_text(answer.get("text")) if isinstance(answer, dict) else ""
                        if not value or value not in visible:
                            report.error("Structured FAQ questions and answers must match visible page content.", rel)
            if "VideoObject" in types:
                for field in ("name", "thumbnailUrl", "uploadDate"):
                    if not node.get(field):
                        report.error(f"VideoObject is missing required field {field}.", rel)
                upload_date = node.get("uploadDate")
                if upload_date and not has_tz_iso_timestamp(upload_date):
                    report.error("VideoObject uploadDate must include a valid time and timezone.", rel)
                if not parser.has_video_player:
                    report.error("VideoObject requires a playable video on the page; use CreativeWork for external interview links.", rel)

    for rel, parser in parsed.items():
        for anchor in parser.anchors:
            raw = anchor.get("href", "")
            split = urlsplit(raw)
            if not split.fragment or split.scheme not in {"", "http", "https"}:
                continue
            if split.netloc and split.hostname != SITE_HOST:
                continue
            if rel == TEMPLATE and "SLUG-DA-NOTA" in raw:
                continue
            fragment = unquote(split.fragment.split(":~:text=", 1)[0])
            if not fragment:
                continue
            target = rel if not split.path and not split.netloc else local_target(rel, raw)
            target_parser = parsed.get(target) if target is not None else None
            if target_parser is not None and fragment not in target_parser.ids:
                report.error(f"Broken internal fragment: {raw}", rel)
    report.passed("Unique search metadata, indexability, language, visible FAQ consistency, video markup and internal fragments")


def _check_person_entity(report: Report, rel: Path, nodes: list[dict]) -> None:
    """Verify every published page carries a complete, canonical #person entity node."""
    persons = [
        node for node in nodes
        if node.get("@id") == PERSON_ID and "Person" in as_list(node.get("@type"))
    ]
    if not persons:
        report.error(f"Published page must embed a full {PERSON_ID} Person JSON-LD node.", rel)
        return

    person = persons[0]
    if person.get("name") != "Diogo Silva" or person.get("alternateName") != "Diogo Bronze Silva":
        report.error("Person entity must preserve canonical name 'Diogo Silva' and alternateName 'Diogo Bronze Silva'.", rel)
    if person.get("url") != f"{SITE_ORIGIN}/":
        report.error(f"Person entity url must match canonical home {SITE_ORIGIN}/.", rel)
    if not str(person.get("jobTitle", "")).strip():
        report.error("Person entity must define a non-empty jobTitle.", rel)

    works_for = [item for item in as_list(person.get("worksFor")) if isinstance(item, dict)]
    if not any(item.get("name") == "Coverflex" for item in works_for):
        report.error("Person entity worksFor must reference Coverflex.", rel)

    same_as = {str(url).strip().rstrip("/") for url in as_list(person.get("sameAs"))}
    missing_profiles = sorted(EXPECTED_PERSON_SAME_AS - same_as)
    if missing_profiles:
        report.error(f"Person entity is missing canonical sameAs profiles: {', '.join(missing_profiles)}", rel)


def _check_note_article_seo(report: Report, rel: Path, parser: PageParser, nodes: list[dict]) -> None:
    """Verify note pages expose complete BlogPosting schema and Open Graph article tags."""
    for prop in ("article:published_time", "article:modified_time"):
        if not has_tz_iso_timestamp(parser.meta_properties.get(prop)):
            report.error(f"Note article must include timezone-aware meta property {prop}.", rel)
    if not parser.meta_properties.get("article:section", "").strip():
        report.error("Note article must include non-empty meta property article:section.", rel)

    posts = [node for node in nodes if "BlogPosting" in as_list(node.get("@type"))]
    if not posts:
        report.error("Note article must include a BlogPosting JSON-LD node.", rel)
        return

    post = posts[0]
    canonical = expected_url(rel)
    if post.get("url") != canonical or post.get("mainEntityOfPage") != canonical:
        report.error("BlogPosting url and mainEntityOfPage must match the page canonical URL.", rel)
    for field in ("datePublished", "dateModified"):
        if not has_tz_iso_timestamp(post.get(field)):
            report.error(f"BlogPosting {field} must include time and timezone.", rel)

    word_count = post.get("wordCount")
    if isinstance(word_count, bool) or not isinstance(word_count, int) or word_count <= 0:
        report.error("BlogPosting wordCount must be a positive integer.", rel)
    if not re.fullmatch(r"PT\d+M", str(post.get("timeRequired", ""))):
        report.error("BlogPosting timeRequired must use ISO duration format PTnM.", rel)
    for field in ("articleSection", "keywords"):
        if not str(post.get(field, "")).strip():
            report.error(f"BlogPosting must include non-empty {field}.", rel)
    for role in ("author", "publisher"):
        ref = post.get(role)
        if not isinstance(ref, dict) or ref.get("@id") != PERSON_ID:
            report.error(f"BlogPosting {role} must link to {PERSON_ID}.", rel)


def _check_work_hub_seo(report: Report, parsed: dict[Path, PageParser], nodes_by_page: dict[Path, list[dict]]) -> None:
    """Verify the /work/ ProfilePage, dedicated OG card, and Work <-> Notes <-> Projects links."""
    work_rel = Path("work/index.html")
    work_parser = parsed.get(work_rel)
    if work_parser is not None:
        work_nodes = nodes_by_page[work_rel]
        if not any("ProfilePage" in as_list(node.get("@type")) for node in work_nodes):
            report.error("Work page must declare a ProfilePage JSON-LD node.", work_rel)

        expected_og = f"{SITE_ORIGIN}/assets/img/og/work.jpg"
        if work_parser.meta_properties.get("og:image") != expected_og or work_parser.meta_names.get("twitter:image") != expected_og:
            report.error(f"Work page og:image and twitter:image must use {expected_og}.", work_rel)

        work_hrefs = {a.get("href", "") for a in work_parser.anchors}
        for required in ("/projects/#ai-sales-workflows", "/notes/the-end-of-the-information-broker/"):
            if required not in work_hrefs:
                report.error(f"Work page must link to {required}.", work_rel)
        if not any(a.get("href") == "/notes/saber-ler-a-sala/" and a.get("hreflang") == "pt-PT" for a in work_parser.anchors):
            report.error("Work page must link to /notes/saber-ler-a-sala/ with hreflang='pt-PT'.", work_rel)

    broker_rel = Path("notes/the-end-of-the-information-broker/index.html")
    broker_parser = parsed.get(broker_rel)
    if broker_parser is not None:
        broker_hrefs = {a.get("href", "") for a in broker_parser.anchors}
        for required in ("/work/", "/projects/#ai-sales-workflows"):
            if required not in broker_hrefs:
                report.error(f"Flagship sales essay must link back to {required}.", broker_rel)


def check_entity_seo(report: Report, parsed: dict[Path, PageParser]) -> None:
    """Verify canonical #person graph, note article schema/meta and topical cross-linking."""
    nodes_by_page: dict[Path, list[dict]] = {}
    for rel, parser in parsed.items():
        if rel in {TEMPLATE, NOT_FOUND}:
            continue
        nodes = parsed_jsonld_nodes(parser)
        nodes_by_page[rel] = nodes
        _check_person_entity(report, rel, nodes)
        if is_note_article(rel):
            _check_note_article_seo(report, rel, parser, nodes)

    _check_work_hub_seo(report, parsed, nodes_by_page)
    report.passed("Canonical #person entity graph, note BlogPosting/article metadata and Work/Notes/Projects links")


def main() -> int:
    report = Report()
    parsed = check_html(report)
    check_discovery(report, parsed)
    check_entity_seo(report, parsed)
    check_sitemap(report)
    check_feed(report, parsed)
    check_text_files(report)
    check_cloudflare_infrastructure(report)
    return report.finish()


if __name__ == "__main__":
    sys.exit(main())
