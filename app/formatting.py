"""
Formatting utilities for Telegram HTML parse mode.

Telegram HTML parse mode supports ONLY:
  <b>, <strong>          — bold
  <i>, <em>              — italic
  <u>, <ins>             — underline
  <s>, <strike>, <del>   — strikethrough
  <code>                 — inline code
  <pre>                  — preformatted block
  <a href="...">         — link
  <tg-spoiler>           — spoiler

Any other tag (including <br>, <h1>-<h6>, <ul>, <li>, <p>, <div>,
<strong>, and C++ angle brackets like vector<int> outside code blocks)
causes Telegram to reject the message with BadRequest.

clean_llm_html() sanitises LLM output to Telegram-safe HTML before sending.

Maximum message length: 4096 UTF-16 code units.
We use a safe limit of 4000 to give headroom.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from html import unescape

# ---------------------------------------------------------------------------
# Telegram HTML sanitiser
# ---------------------------------------------------------------------------

# Tags Telegram accepts verbatim (emitted as-is with their canonical name)
_ALLOWED_TAGS = frozenset({
    "b", "i", "u", "s",
    "ins", "del", "strike",
    "code", "pre", "a",
    "tg-spoiler",
})

# Aliases that get normalized to their canonical Telegram equivalent
_TAG_ALIASES: dict[str, str] = {
    "strong": "b",
    "em": "i",
}

# All known HTML tag names we explicitly handle (used to detect truly unknown tags)
_ALL_KNOWN_TAGS = (
    _ALLOWED_TAGS
    | set(_TAG_ALIASES)
    | frozenset({"h1", "h2", "h3", "h4", "h5", "h6", "li"})
    | frozenset({"p", "div", "section", "article", "blockquote",
                 "ul", "ol", "table", "tr", "thead", "tbody"})
    | frozenset({"span", "font", "mark", "small", "big", "abbr",
                 "cite", "q", "var", "kbd", "samp", "sup", "sub",
                 "tt", "figure", "figcaption"})
    | frozenset({"script", "style", "head", "svg", "noscript"})
    | frozenset({"br", "hr"})
    | frozenset({"html", "body", "header", "footer", "nav", "main",
                 "aside", "address", "details", "summary", "dialog",
                 "form", "input", "button", "select", "option",
                 "label", "textarea", "img", "video", "audio",
                 "source", "link", "meta", "title", "base"})
)

# Tags that become a blank line in output
_BLOCK_TAGS = frozenset({"p", "div", "section", "article", "blockquote",
                          "h1", "h2", "h3", "h4", "h5", "h6",
                          "ul", "ol", "table", "tr", "thead", "tbody"})

# Tags that become nothing (content kept)
_INLINE_STRIP_TAGS = frozenset({"span", "font", "mark", "small", "big",
                                 "abbr", "cite", "q", "var", "kbd",
                                 "samp", "sup", "sub", "tt", "figure",
                                 "figcaption"})

# Tags whose content is completely dropped
_DROP_TAGS = frozenset({"script", "style", "head", "svg", "noscript"})

# Void/self-closing tags (no content, produce newline)
_NEWLINE_TAGS = frozenset({"br", "hr"})


class _TelegramHTMLCleaner(HTMLParser):
    """
    Walks an HTML string and rebuilds it using only Telegram-safe tags.

    Strategy:
    - Allowed tags are passed through unchanged.
    - h1-h6 → <b>content</b>\n
    - li → • content\n
    - br / hr → \n
    - p / div / block tags → \n (before and after)
    - All other tags: strip tags, keep text content.
    - Text nodes NOT inside <pre> or <code> get their < > & escaped.
    - Text nodes INSIDE <pre>/<code> are left as-is (already escaped by LLM,
      or we escape them ourselves to be safe).
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._out: list[str] = []
        self._drop_depth = 0        # nesting depth inside _DROP_TAGS
        self._pre_depth = 0         # nesting depth inside <pre>
        self._code_depth = 0        # nesting depth inside <code>
        self._heading_depth = 0     # nesting depth inside h1-h6

    def _in_pre(self) -> bool:
        return self._pre_depth > 0

    def _in_drop(self) -> bool:
        return self._drop_depth > 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        tag_l = tag.lower()

        if tag_l in _DROP_TAGS:
            self._drop_depth += 1
            return
        if self._in_drop():
            return

        if tag_l == "pre":
            self._pre_depth += 1
            # Reconstruct <pre> or <pre><code class="language-xxx">
            attr_d = dict(attrs)
            self._out.append("<pre>")
            return

        if tag_l == "code":
            self._code_depth += 1
            attr_d = dict(attrs)
            cls = attr_d.get("class", "")
            if cls:
                self._out.append(f'<code class="{cls}">')
            else:
                self._out.append("<code>")
            return

        if tag_l == "a":
            attr_d = dict(attrs)
            href = attr_d.get("href", "")
            if href:
                self._out.append(f'<a href="{href}">')
            # else: drop the tag but keep content
            return

        # Normalize aliases (strong→b, em→i)
        canonical = _TAG_ALIASES.get(tag_l, tag_l)
        if canonical in _ALLOWED_TAGS:
            self._out.append(f"<{canonical}>")
            return

        if tag_l in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading_depth += 1
            self._out.append("\n<b>")
            return

        if tag_l == "li":
            self._out.append("\n• ")
            return

        if tag_l in _NEWLINE_TAGS:
            self._out.append("\n")
            return

        if tag_l in _BLOCK_TAGS:
            self._out.append("\n")
            return

        if tag_l in _INLINE_STRIP_TAGS:
            return  # drop tag, keep content

        # Truly unknown tag (e.g. C++ template: vector<int>, pair<K,V>).
        # Reconstruct as escaped text so the type name isn't lost.
        attr_str = ""
        if attrs:
            parts = []
            for k, v in attrs:
                parts.append(f' {k}="{v}"' if v is not None else f' {k}')
            attr_str = "".join(parts)
        self._out.append(f"&lt;{tag_l}{attr_str}&gt;")

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()

        if tag_l in _DROP_TAGS:
            self._drop_depth = max(0, self._drop_depth - 1)
            return
        if self._in_drop():
            return

        if tag_l == "pre":
            # Auto-close any unclosed <code> before emitting </pre>
            if self._code_depth > 0:
                self._out.append("</code>")
                self._code_depth = 0
            if self._pre_depth > 0:
                self._pre_depth -= 1
                self._out.append("</pre>")
            return

        if tag_l == "code":
            if self._code_depth > 0:
                self._code_depth -= 1
                self._out.append("</code>")
            return

        if tag_l == "a":
            self._out.append("</a>")
            return

        # Normalize aliases
        canonical = _TAG_ALIASES.get(tag_l, tag_l)
        if canonical in _ALLOWED_TAGS:
            self._out.append(f"</{canonical}>")
            return

        if tag_l in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading_depth = max(0, self._heading_depth - 1)
            self._out.append("</b>\n")
            return

        if tag_l in _BLOCK_TAGS:
            self._out.append("\n")
            return

        if tag_l in _INLINE_STRIP_TAGS:
            return  # drop closing tag, content already emitted

        if tag_l in _NEWLINE_TAGS:
            return  # void tags have no closing tag content

        # Unknown closing tag — emit as escaped text (e.g. </int> → &lt;/int&gt;)
        if tag_l not in _ALL_KNOWN_TAGS:
            self._out.append(f"&lt;/{tag_l}&gt;")

    def handle_data(self, data: str) -> None:
        if self._in_drop():
            return
        if self._in_pre():
            # Inside <pre>: escape any bare & < > that the LLM didn't escape
            # But don't double-escape already-escaped entities
            data = _escape_code_text(data)
            self._out.append(data)
        else:
            # Outside code: escape < > & so C++ templates don't break parsing
            data = _escape_text(data)
            self._out.append(data)

    def handle_entityref(self, name: str) -> None:
        if self._in_drop():
            return
        self._out.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if self._in_drop():
            return
        self._out.append(f"&#{name};")

    def get_output(self) -> str:
        text = "".join(self._out)
        # Collapse 3+ consecutive newlines to 2
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def _escape_text(text: str) -> str:
    """Escape plain text for Telegram HTML (outside code blocks)."""
    # Unescape first to avoid double-escaping, then re-escape
    text = unescape(text)
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    return text


def _escape_code_text(text: str) -> str:
    """
    Escape text inside <pre>/<code> blocks.
    Only escapes bare & < > that aren't already part of an HTML entity.
    """
    # Replace & that isn't already an entity
    text = re.sub(r"&(?!(?:[a-zA-Z]+|#\d+|#x[0-9a-fA-F]+);)", "&amp;", text)
    text = re.sub(r"<(?![/a-zA-Z])", "&lt;", text)   # bare < not followed by tag char
    # For code blocks: escape ALL < and > to be safe
    # First unescape known-safe entities, then re-escape cleanly
    text = unescape(text)
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    return text


# ---------------------------------------------------------------------------
# Markdown → HTML pre-processor
# ---------------------------------------------------------------------------

def _md_escape_code(text: str) -> str:
    """Escape code block/span content for HTML embedding."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _md_inline(text: str) -> str:
    """
    Convert inline Markdown spans to HTML within a single line of text.
    Handles: `code`, **bold**, *italic*, __bold__, _italic_.
    Does NOT escape bare < > — clean_llm_html() handles those later.
    """
    # Split on backtick spans first so we don't process markdown inside code
    segments = re.split(r"(`[^`\n]+`)", text)
    out: list[str] = []
    for seg in segments:
        if seg.startswith("`") and seg.endswith("`") and len(seg) >= 2:
            out.append(f"<code>{_md_escape_code(seg[1:-1])}</code>")
        else:
            # Bold (must come before italic to avoid ** being parsed as two *)
            seg = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", seg)
            seg = re.sub(r"__(.+?)__", r"<b>\1</b>", seg)
            # Italic
            seg = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", seg)
            seg = re.sub(r"(?<!\w)_([^_\s][^_]*)_(?!\w)", r"<i>\1</i>", seg)
            out.append(seg)
    return "".join(out)


def markdown_to_html(text: str) -> str:
    """
    Convert LLM Markdown output to HTML before passing to clean_llm_html().

    Handles the subset LLMs commonly produce:
    - Fenced code blocks (```cpp ... ```) → <pre><code class="language-cpp">
    - ATX headings (# / ## / ###) → <b>
    - Unordered lists (- / * item) → • item
    - Numbered lists (1. item) → • item
    - Inline code (`x`) → <code>x</code>
    - Bold (**x** / __x__) → <b>x</b>
    - Italic (*x* / _x_) → <i>x</i>
    - Horizontal rules (--- / ***) → blank line

    If the text already looks like HTML (contains <b>, <pre>, or <code>),
    only fenced code blocks and inline code are converted; other patterns
    are left alone to avoid double-processing.
    """
    already_html = bool(re.search(r"<(?:b|i|pre|code|strong|em)\b", text, re.IGNORECASE))

    result: list[str] = []
    in_code_block = False
    code_lang = ""
    code_lines: list[str] = []

    for line in text.split("\n"):
        # ---- fenced code block start ----
        fence_start = re.match(r"^(```|~~~)(\w*)\s*$", line)
        if not in_code_block and fence_start:
            code_lang = fence_start.group(2)
            in_code_block = True
            code_lines = []
            continue

        # ---- fenced code block end ----
        if in_code_block:
            if re.match(r"^(```|~~~)\s*$", line):
                content = _md_escape_code("\n".join(code_lines))
                lang_attr = f' class="language-{code_lang}"' if code_lang else ""
                result.append(f"<pre><code{lang_attr}>{content}</code></pre>")
                in_code_block = False
                code_lang = ""
                code_lines = []
            else:
                code_lines.append(line)
            continue

        # ---- skip structural Markdown if text is already HTML ----
        if already_html:
            result.append(_md_inline(line))
            continue

        # ---- ATX headings ----
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", line)
        if heading:
            result.append(f"<b>{_md_inline(heading.group(2))}</b>")
            continue

        # ---- horizontal rule ----
        if re.match(r"^[-*_]{3,}\s*$", line):
            result.append("")
            continue

        # ---- unordered list ----
        ulist = re.match(r"^[\-\*\+]\s+(.+)$", line)
        if ulist:
            result.append(f"• {_md_inline(ulist.group(1))}")
            continue

        # ---- numbered list ----
        nlist = re.match(r"^\d+\.\s+(.+)$", line)
        if nlist:
            result.append(f"• {_md_inline(nlist.group(1))}")
            continue

        # ---- normal line ----
        result.append(_md_inline(line))

    # Handle LLM that forgot the closing ```
    if in_code_block and code_lines:
        content = _md_escape_code("\n".join(code_lines))
        lang_attr = f' class="language-{code_lang}"' if code_lang else ""
        result.append(f"<pre><code{lang_attr}>{content}</code></pre>")

    return "\n".join(result)


def clean_llm_html(html: str) -> str:
    """
    Sanitise LLM-generated HTML so it is safe to send via Telegram HTML parse mode.

    - Strips unsupported tags (keeps content).
    - Converts heading/list tags to plain equivalents.
    - Escapes bare < > & in text nodes and code blocks.
    - Preserves <b>, <i>, <u>, <s>, <code>, <pre>, <a href>.
    """
    # Pre-pass: if the LLM output is plain text with no HTML at all, wrap and return
    if "<" not in html:
        return _escape_text(html)

    cleaner = _TelegramHTMLCleaner()
    cleaner.feed(html)
    return cleaner.get_output()


# ---------------------------------------------------------------------------
# Chunker
# ---------------------------------------------------------------------------

MAX_CHUNK_CHARS = 4000  # safe Telegram limit (max is 4096 UTF-16 code units)

# Regex to detect opening and closing <pre> tags
_PRE_OPEN = re.compile(r"<pre\b", re.IGNORECASE)
_PRE_CLOSE = re.compile(r"</pre>", re.IGNORECASE)


def chunk_html(text: str) -> list[str]:
    """
    Split an HTML lesson into ≤ MAX_CHUNK_CHARS pieces, respecting <pre> blocks.
    Returns a list of 1 or more strings, each safe to send as a Telegram message.
    """
    if len(text) <= MAX_CHUNK_CHARS:
        return [text]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    in_pre = False

    # Split into paragraphs (double newline) but keep the delimiter
    paragraphs = re.split(r"(\n\n+)", text)

    for para in paragraphs:
        # Track pre-block state
        opens = len(_PRE_OPEN.findall(para))
        closes = len(_PRE_CLOSE.findall(para))
        was_in_pre = in_pre
        if not in_pre:
            in_pre = opens > closes
        else:
            in_pre = in_pre and not (closes > opens)

        para_len = len(para)

        if current_len + para_len > MAX_CHUNK_CHARS and not was_in_pre:
            # Flush current chunk (if any)
            if current:
                chunks.append("".join(current).strip())
                current = []
                current_len = 0

            # Handle oversized paragraph
            if para_len > MAX_CHUNK_CHARS:
                sub_chunks = _split_long_para(para)
                if sub_chunks:
                    # All but last go into chunks immediately
                    chunks.extend(sub_chunks[:-1])
                    last = sub_chunks[-1]
                    current = [last]
                    current_len = len(last)
            else:
                current = [para]
                current_len = para_len
        else:
            current.append(para)
            current_len += para_len

    if current:
        remainder = "".join(current).strip()
        if remainder:
            chunks.append(remainder)

    return chunks if chunks else [text[:MAX_CHUNK_CHARS]]


def _split_long_para(para: str) -> list[str]:
    """Split a paragraph that's too long, on single newlines first."""
    lines = para.split("\n")
    parts: list[str] = []
    acc: list[str] = []
    acc_len = 0

    for line in lines:
        if acc_len + len(line) + 1 > MAX_CHUNK_CHARS:
            if acc:
                parts.append("\n".join(acc))
                acc = []
                acc_len = 0
            if len(line) > MAX_CHUNK_CHARS:
                # Hard split
                for i in range(0, len(line), MAX_CHUNK_CHARS - 3):
                    segment = line[i:i + MAX_CHUNK_CHARS - 3]
                    if i + MAX_CHUNK_CHARS - 3 < len(line):
                        segment += "…"
                    parts.append(segment)
            else:
                acc.append(line)
                acc_len = len(line)
        else:
            acc.append(line)
            acc_len += len(line) + 1

    if acc:
        parts.append("\n".join(acc))

    return parts


def add_chunk_header(chunks: list[str], total: int) -> list[str]:
    """Add (Part X/Y) suffix to multi-part lessons."""
    if total <= 1:
        return chunks
    result = []
    for i, chunk in enumerate(chunks, 1):
        result.append(f"{chunk}\n\n<i>(Part {i}/{total})</i>")
    return result


def safe_html(text: str) -> str:
    """
    Escape a plain-text string so it's safe to embed in HTML parse mode.
    Only escapes characters that would break Telegram's HTML parser.
    Do NOT call this on strings that already contain HTML tags.
    """
    return (
        text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def format_progress_bar(current: int, total: int, width: int = 20) -> str:
    """Return a simple text progress bar."""
    filled = int(width * current / total) if total > 0 else 0
    bar = "█" * filled + "░" * (width - filled)
    pct = int(100 * current / total) if total > 0 else 0
    return f"[{bar}] {pct}%"
