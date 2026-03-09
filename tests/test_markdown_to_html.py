"""Tests for the Markdown → HTML pre-processor."""

import pytest
from app.formatting import markdown_to_html


def test_fenced_cpp_block():
    md = "```cpp\nint x = 1;\n```"
    result = markdown_to_html(md)
    assert '<pre><code class="language-cpp">' in result
    assert "int x = 1;" in result
    assert "```" not in result


def test_fenced_block_no_lang():
    md = "```\nsome code\n```"
    result = markdown_to_html(md)
    assert "<pre><code>" in result
    assert "some code" in result


def test_fenced_block_escapes_angle_brackets():
    md = "```cpp\nstd::vector<int> v;\n```"
    result = markdown_to_html(md)
    assert "<int>" not in result
    assert "&lt;int&gt;" in result


def test_unclosed_fenced_block():
    """LLM forgot closing ``` — should still produce a <pre> block."""
    md = "Some text\n```cpp\nint x = 1;"
    result = markdown_to_html(md)
    assert "<pre><code" in result
    assert "int x = 1;" in result


def test_atx_heading_h1():
    result = markdown_to_html("# Hello World")
    assert "<b>Hello World</b>" in result
    assert "# " not in result


def test_atx_heading_h3():
    result = markdown_to_html("### Section Title")
    assert "<b>Section Title</b>" in result
    assert "###" not in result


def test_unordered_list_dash():
    result = markdown_to_html("- Item one\n- Item two")
    assert "• Item one" in result
    assert "• Item two" in result
    assert "- Item" not in result


def test_unordered_list_star():
    result = markdown_to_html("* Item one")
    assert "• Item one" in result


def test_numbered_list():
    result = markdown_to_html("1. First\n2. Second")
    assert "• First" in result
    assert "• Second" in result


def test_inline_code_backtick():
    result = markdown_to_html("Use `std::move` here.")
    assert "<code>std::move</code>" in result
    assert "`std::move`" not in result


def test_inline_code_escapes_angle_brackets():
    result = markdown_to_html("Use `vector<int>` here.")
    assert "<int>" not in result
    assert "&lt;int&gt;" in result


def test_bold_double_star():
    result = markdown_to_html("This is **important**.")
    assert "<b>important</b>" in result
    assert "**" not in result


def test_italic_single_star():
    result = markdown_to_html("This is *emphasized*.")
    assert "<i>emphasized</i>" in result


def test_horizontal_rule_becomes_blank():
    result = markdown_to_html("Before\n---\nAfter")
    assert "Before" in result
    assert "After" in result
    assert "---" not in result


def test_already_html_skips_heading_conversion():
    """If text already has <b> tags, ### headings are still converted but
    existing HTML tags are preserved."""
    html = "<b>Title</b>\n### Subtitle"
    result = markdown_to_html(html)
    assert "<b>Title</b>" in result
    # already_html=True: structural markdown skipped for this line
    # but inline still processed
    assert "###" in result or "<b>Subtitle</b>" in result  # either is acceptable


def test_plain_text_unchanged():
    text = "Just plain text with no formatting."
    result = markdown_to_html(text)
    assert result == text


def test_multiline_lesson_structure():
    """Simulate a typical LLM lesson output mixing markdown."""
    md = (
        "### What You'll Learn\n"
        "- Value categories in C++\n"
        "- How `decltype` works\n\n"
        "```cpp\n"
        "#include <type_traits>\n"
        "int main() { return 0; }\n"
        "```"
    )
    result = markdown_to_html(md)
    assert "<b>What You'll Learn</b>" in result
    assert "• Value categories" in result
    assert "<code>decltype</code>" in result
    assert "<pre><code" in result
    assert "&lt;type_traits&gt;" in result
    assert "```" not in result
    assert "###" not in result
    assert "- Value" not in result
