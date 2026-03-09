"""Tests for clean_llm_html() — the Telegram HTML sanitiser."""

import pytest
from app.formatting import clean_llm_html


def test_allowed_tags_pass_through():
    html = "<b>bold</b> <i>italic</i> <code>code</code>"
    result = clean_llm_html(html)
    assert "<b>bold</b>" in result
    assert "<i>italic</i>" in result
    assert "<code>code</code>" in result


def test_pre_code_block_passes_through():
    html = '<pre><code class="language-cpp">int x = 1;</code></pre>'
    result = clean_llm_html(html)
    assert "<pre>" in result
    assert "<code" in result
    assert "int x = 1;" in result


def test_strong_converted_to_b():
    result = clean_llm_html("<strong>hello</strong>")
    assert "<strong>" not in result
    assert "hello" in result  # content preserved, tag may vary


def test_br_becomes_newline():
    result = clean_llm_html("line1<br>line2")
    assert "line1" in result
    assert "line2" in result
    assert "\n" in result


def test_h2_converted_to_bold():
    result = clean_llm_html("<h2>Section Title</h2>")
    assert "<b>" in result
    assert "Section Title" in result
    assert "<h2>" not in result


def test_ul_li_converted_to_bullets():
    html = "<ul><li>Item one</li><li>Item two</li></ul>"
    result = clean_llm_html(html)
    assert "Item one" in result
    assert "Item two" in result
    assert "<ul>" not in result
    assert "<li>" not in result
    assert "•" in result


def test_p_tag_stripped_content_kept():
    result = clean_llm_html("<p>Some paragraph text.</p>")
    assert "Some paragraph text." in result
    assert "<p>" not in result


def test_cpp_template_angle_brackets_in_text_escaped():
    """vector<int> in plain text must become vector&lt;int&gt;"""
    result = clean_llm_html("Use vector<int> for this.")
    assert "<int>" not in result
    assert "&lt;int&gt;" in result


def test_cpp_templates_in_pre_escaped():
    """Inside <pre><code>, < and > must be escaped."""
    html = "<pre><code>std::vector<int> v;</code></pre>"
    result = clean_llm_html(html)
    assert "<int>" not in result
    assert "&lt;int&gt;" in result
    assert "<pre>" in result


def test_script_tag_content_dropped():
    result = clean_llm_html("<script>alert('xss')</script>after")
    assert "alert" not in result
    assert "after" in result


def test_a_href_preserved():
    result = clean_llm_html('<a href="https://cppreference.com">cppreference</a>')
    assert 'href="https://cppreference.com"' in result
    assert "cppreference" in result


def test_ampersand_escaped_in_text():
    result = clean_llm_html("foo & bar")
    assert "&amp;" in result
    assert "foo" in result
    assert "bar" in result


def test_no_double_escape_of_entities():
    """&amp; in input should not become &amp;amp;"""
    result = clean_llm_html("&amp; already escaped")
    assert "&amp;amp;" not in result


def test_plain_text_no_tags():
    result = clean_llm_html("Just plain text here.")
    assert result == "Just plain text here."


def test_div_tag_stripped_content_kept():
    result = clean_llm_html("<div>Content inside div.</div>")
    assert "Content inside div." in result
    assert "<div>" not in result


def test_span_stripped_content_kept():
    result = clean_llm_html("<span>inline text</span>")
    assert "inline text" in result
    assert "<span>" not in result


def test_unsupported_tag_content_preserved():
    result = clean_llm_html("<mark>highlighted</mark>")
    assert "highlighted" in result
    assert "<mark>" not in result


def test_mixed_valid_and_invalid():
    html = (
        "<b>Title</b>\n"
        "<p>Some text with <em>emphasis</em> and <mark>highlight</mark>.</p>\n"
        "<pre><code>vector&lt;int&gt; v;</code></pre>"
    )
    result = clean_llm_html(html)
    assert "<b>Title</b>" in result
    assert "<p>" not in result
    assert "<mark>" not in result
    assert "emphasis" in result
    assert "highlight" in result
    assert "<pre>" in result
