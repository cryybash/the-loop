"""Markdown -> HTML with fenced code, highlighting, and GitHub-style callouts."""

from __future__ import annotations

import html as html_mod
import re
from html.parser import HTMLParser

import markdown
from pygments.formatters import HtmlFormatter

CALL_RE = re.compile(r"^>\s*\[!(NOTE|TIP|WARNING|IMPORTANT|WHY|TRY)\]\s*$", re.IGNORECASE)

EXTS = ["fenced_code", "codehilite", "tables", "attr_list", "sane_lists", "toc"]
CFG = {
    "codehilite": {
        "css_class": "code",
        "guess_lang": False,
        "linenums": False,
    },
    "toc": {"permalink": False},
}

_formatter = HtmlFormatter(style="github-dark", cssclass="code")

PYGMENTS_CSS = _formatter.get_style_defs(".code")


def _md(text: str) -> str:
    return markdown.markdown(text, extensions=EXTS, extension_configs=CFG)


def _callouts(text: str) -> str:
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        m = CALL_RE.match(lines[i].strip())
        if not m:
            out.append(lines[i])
            i += 1
            continue
        kind = m.group(1).lower()
        i += 1
        buf: list[str] = []
        while i < len(lines) and lines[i].lstrip().startswith(">"):
            buf.append(lines[i].lstrip()[1:].lstrip())
            i += 1
        inner = _md("\n".join(buf).strip()) if buf else ""
        out.append(f'\n<div class="callout {kind}">{inner}</div>\n')
    return "\n".join(out)


def _linkify(html: str) -> str:
    # Never let an authored link quietly phone home from a "private" site.
    return html.replace(
        '<a href="http',
        '<a target="_blank" rel="noopener noreferrer" href="http',
    )


def render(text: str) -> str:
    return _linkify(_md(_callouts(text)))


ALLOWED_TAGS = {
    "a",
    "blockquote",
    "br",
    "code",
    "dd",
    "del",
    "div",
    "dl",
    "dt",
    "em",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "img",
    "li",
    "ol",
    "p",
    "pre",
    "span",
    "strong",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "ul",
}
ALLOWED_ATTR = {
    "a": {"href", "title", "target", "rel"},
    "img": {"src", "alt", "title"},
    "code": {"class"},
    "span": {"class"},
    "div": {"class"},
    "th": {"align"},
    "td": {"align"},
}
VOID = {"br", "hr", "img"}
SAFE_SCHEME = ("http://", "https://", "mailto:", "#", "/")


class _Sanitizer(HTMLParser):
    """Keep the tags Markdown emits, drop everything else, escape all text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.suppress = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.suppress += 1
            return
        if self.suppress or tag not in ALLOWED_TAGS:
            return
        clean = []
        for key, value in attrs:
            if key not in ALLOWED_ATTR.get(tag, set()) or value is None:
                continue
            if key in ("href", "src") and not value.lower().startswith(SAFE_SCHEME):
                continue
            clean.append(f' {key}="{html_mod.escape(value, quote=True)}"')
        self.out.append(f"<{tag}{''.join(clean)}>")
        if tag in VOID:
            self.out.append(f"</{tag}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.suppress = max(0, self.suppress - 1)
            return
        if self.suppress or tag not in ALLOWED_TAGS or tag in VOID:
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.suppress:
            self.out.append(html_mod.escape(data, quote=False))


def render_safe(text: str) -> str:
    """Render untrusted markdown (notes preview) with raw HTML stripped."""
    parser = _Sanitizer()
    parser.feed(render(text))
    parser.close()
    return "".join(parser.out)


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def toc(text: str) -> list[dict[str, str]]:
    """Headings for the in-page nav, matching the ids the toc extension emits."""
    out = []
    seen: dict[str, int] = {}
    for line in text.split("\n"):
        if line.startswith("## "):
            title = line[3:].strip()
            base = _slug(title)
            n = seen.get(base, 0)
            seen[base] = n + 1
            out.append({"title": title, "slug": base if n == 0 else f"{base}_{n}"})
    return out
