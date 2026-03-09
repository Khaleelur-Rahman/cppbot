"""Tests for HTML formatting and chunking utilities."""

import pytest
from app.formatting import (
    MAX_CHUNK_CHARS,
    add_chunk_header,
    chunk_html,
    format_progress_bar,
    safe_html,
)


# ---------------------------------------------------------------------------
# safe_html
# ---------------------------------------------------------------------------

def test_safe_html_ampersand():
    assert safe_html("a & b") == "a &amp; b"


def test_safe_html_less_than():
    assert safe_html("a < b") == "a &lt; b"


def test_safe_html_greater_than():
    assert safe_html("a > b") == "a &gt; b"


def test_safe_html_quotes():
    assert safe_html('say "hello"') == "say &quot;hello&quot;"


def test_safe_html_no_change():
    assert safe_html("hello world") == "hello world"


def test_safe_html_combined():
    result = safe_html('<script>alert("xss")</script>')
    assert "<script>" not in result
    assert "&lt;script&gt;" in result


# ---------------------------------------------------------------------------
# chunk_html
# ---------------------------------------------------------------------------

def test_chunk_short_text():
    text = "Hello world"
    chunks = chunk_html(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_chunk_exactly_at_limit():
    text = "A" * MAX_CHUNK_CHARS
    chunks = chunk_html(text)
    assert len(chunks) == 1


def test_chunk_slightly_over_limit():
    # Two paragraphs that together exceed the limit
    para1 = "A" * (MAX_CHUNK_CHARS - 10)
    para2 = "B" * 50
    text = para1 + "\n\n" + para2
    chunks = chunk_html(text)
    assert len(chunks) == 2
    assert all(len(c) <= MAX_CHUNK_CHARS for c in chunks)


def test_chunk_preserves_content():
    para1 = "First paragraph content."
    para2 = "Second paragraph content."
    text = para1 + "\n\n" + para2
    chunks = chunk_html(text)
    joined = " ".join(chunks)
    assert "First paragraph" in joined
    assert "Second paragraph" in joined


def test_chunk_does_not_split_inside_pre():
    """A <pre> block should not be split across chunks if it fits in one."""
    pre_block = "<pre><code>int x = 1;\nint y = 2;\n</code></pre>"
    short_text = "Some text.\n\n" + pre_block
    # This is well under MAX_CHUNK_CHARS
    chunks = chunk_html(short_text)
    assert len(chunks) == 1


def test_chunk_multiple_chunks_all_within_limit():
    # Generate text that forces 3+ chunks
    para = "X" * (MAX_CHUNK_CHARS // 2 - 10)
    text = "\n\n".join([para] * 7)
    chunks = chunk_html(text)
    assert len(chunks) >= 3
    for chunk in chunks:
        assert len(chunk) <= MAX_CHUNK_CHARS


def test_chunk_empty_string():
    chunks = chunk_html("")
    assert len(chunks) >= 1


# ---------------------------------------------------------------------------
# add_chunk_header
# ---------------------------------------------------------------------------

def test_add_chunk_header_single():
    chunks = ["Hello"]
    result = add_chunk_header(chunks, 1)
    # Single chunk: no header added
    assert result == ["Hello"]


def test_add_chunk_header_multiple():
    chunks = ["Part one", "Part two"]
    result = add_chunk_header(chunks, 2)
    assert "(Part 1/2)" in result[0]
    assert "(Part 2/2)" in result[1]


# ---------------------------------------------------------------------------
# format_progress_bar
# ---------------------------------------------------------------------------

def test_progress_bar_zero():
    bar = format_progress_bar(0, 100)
    assert "0%" in bar
    assert "░" in bar


def test_progress_bar_full():
    bar = format_progress_bar(100, 100)
    assert "100%" in bar
    assert "█" in bar


def test_progress_bar_half():
    bar = format_progress_bar(50, 100)
    assert "50%" in bar
    assert "█" in bar
    assert "░" in bar


def test_progress_bar_zero_total():
    bar = format_progress_bar(0, 0)
    assert "0%" in bar
