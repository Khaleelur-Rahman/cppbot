"""
Lesson generator: builds a prompt for Ollama and parses the response into
Telegram HTML-formatted lesson text.
"""

from __future__ import annotations

import logging
import textwrap
from datetime import date
from typing import Optional

import httpx

from app.curriculum import LessonDay, FOCUS_TAGS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Default Ollama config (overridden by env in config)
# ---------------------------------------------------------------------------
DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1:8b"
REQUEST_TIMEOUT = 300  # seconds – generation can be slow on CPU


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
_SYSTEM_PROMPT = """\
You are an expert C++ educator with 15+ years of production C++ experience \
at companies like Google, Meta, and Jane Street. \
You specialize in teaching modern C++ (C++17/20/23) to engineers who already know \
basic syntax and want to reach job-ready, production-quality mastery. \
Your audience is preparing for a software engineering role on a Recommendation \
Systems team that uses C++ for latency-sensitive, high-throughput services.

Rules you MUST follow:
1. Assume the reader knows basic C++ syntax. Do NOT explain cout, for loops, or trivial concepts.
2. Go deep. Cover nuances, pitfalls, and production implications.
3. Every code snippet must be self-contained with required #includes and must compile \
   (mark any platform-specific assumptions clearly).
4. Use C++17 by default; use C++20 features when they meaningfully improve the example; \
   label the standard version used (e.g., // C++20).
5. Output ONLY the lesson in the exact structured HTML format described below. \
   No preamble, no meta-commentary outside the structure.
6. CRITICAL — HTML ONLY, NO MARKDOWN WHATSOEVER:
   - NEVER use backtick code fences (```cpp). Use <pre><code class="language-cpp"> instead.
   - NEVER use backtick inline code (`x`). Use <code>x</code> instead.
   - NEVER use # or ## or ### for headings. Use <b>Heading</b> instead.
   - NEVER use **bold** or *italic*. Use <b>bold</b> and <i>italic</i> instead.
   - NEVER use - or * or 1. for lists. Write bullet • directly or use plain lines.
   - Only use these HTML tags: <b> <i> <u> <s> <code> <pre> <a href="...">.
7. Code blocks MUST use <pre><code class="language-cpp">...</code></pre>.
8. Keep total length suitable for ~10 minutes of reading.
"""


def _build_prompt(day: LessonDay, level: str, focus_tags: list[str]) -> str:
    """Build the full user prompt for Ollama."""
    topic_str = ", ".join(day.topics)
    # Day's own focus tags (always shown)
    tags_str = ", ".join(FOCUS_TAGS.get(t, t) for t in day.focus_tags)
    refs_str = "\n".join(f"- {r}" for r in day.references[:6])

    # User's selected focus areas — used to bias the lesson emphasis
    user_focus_str = ""
    if focus_tags:
        user_focus_labels = [FOCUS_TAGS.get(t, t) for t in focus_tags]
        user_focus_str = (
            f"\nUser's learning focus (emphasise these angles in your explanation): "
            f"{', '.join(user_focus_labels)}"
        )

    level_guidance = (
        "intermediate (solid C++11/14 background, introduce C++17 carefully)"
        if level == "intermediate"
        else "advanced (C++17/20 freely, assume familiarity with templates and move semantics)"
    )

    review_section = ""
    if day.day_type == "review":
        topics_reviewed = "\n".join(f"  - {t}" for t in day.review_of)
        review_section = f"""
This is a REVIEW day. Create a mixed quiz and spaced-repetition review covering \
the week's topics. Include:
- 3-4 conceptual quiz questions (multiple choice or short answer) with answers
- 1-2 code snippets that contain subtle bugs or tricky output — ask the reader to \
  identify the issue
- A quick reference summary table of the week's key concepts
Topics reviewed:
{topics_reviewed}
"""
    elif day.day_type == "rest":
        topics_reviewed = "\n".join(f"  - {t}" for t in day.review_of)
        review_section = f"""
This is a PRACTICE CHALLENGE day. Provide:
- 1 medium-difficulty coding challenge (LeetCode style or systems design style) \
  that requires concepts from this week
- Starter code in C++
- A hint section (hidden below a spoiler label)
- A full solution with explanation
Topics to draw from:
{topics_reviewed}
"""

    return f"""\
[SYSTEM]
{_SYSTEM_PROMPT}

[USER]
Generate a complete C++ lesson for Day {day.day_index} of a 6-month curriculum.

<lesson_metadata>
Week: {day.week}/26
Day in week: {day.day_in_week}/7
Day type: {day.day_type}
Title: {day.title}
Core topics: {topic_str}
Focus areas: {tags_str}{user_focus_str}
Difficulty level: {level_guidance}
Today's date: {date.today().isoformat()}
</lesson_metadata>

{review_section}

Use the following reference URLs in the References section of your lesson \
(use them as <a href="..."> links, do NOT fetch or quote their content):
{refs_str}

OUTPUT FORMAT — produce EXACTLY this HTML structure, nothing else:

<b>📚 Day {day.day_index} | Week {day.week}: {day.title}</b>
<i>Estimated reading time: ~10 minutes</i>

<b>What You'll Learn</b>
[2-4 bullet points as a concise preview]

<b>Core Explanation</b>
[2-4 short subsections with <b>Subsection Title</b> headers, each 3-6 sentences. \
Go deep on internals, mental models, and production implications.]

<b>Code Examples</b>
[2-3 code snippets in <pre><code class="language-cpp"> blocks, each with a short \
1-2 sentence explanation above it.]

<b>Mini Exercise</b>
[A small, focused coding exercise. 2-4 sentences describing the task.]

<b>Solution Outline</b>
[Key steps and gotchas for the exercise. NOT full code — guide the thinking.]

<b>Common Pitfalls</b>
[3-5 concrete pitfalls as a bulleted list, each 1-3 sentences.]

<b>Why This Matters in Production</b>
[2-3 sentences connecting this topic to recommendation systems / \
high-throughput C++ services.]

<b>References & Further Reading</b>
[3-6 links using the provided URLs, with a 1-line description of what each covers.]
"""


# ---------------------------------------------------------------------------
# Ollama client
# ---------------------------------------------------------------------------

class OllamaError(RuntimeError):
    pass


async def _call_ollama(
    prompt: str,
    base_url: str,
    model: str,
    timeout: float = REQUEST_TIMEOUT,
) -> str:
    """Call Ollama /api/generate (non-streaming) and return the response text."""
    url = base_url.rstrip("/") + "/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "top_p": 0.9,
            "num_predict": 3000,
        },
    }
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise OllamaError(f"Ollama HTTP error {e.response.status_code}: {e.response.text[:300]}") from e
        except httpx.RequestError as e:
            raise OllamaError(f"Ollama connection error: {e}") from e

    data = resp.json()
    text = data.get("response", "")
    if not text:
        raise OllamaError(f"Ollama returned empty response. Full payload: {data}")
    return text


# ---------------------------------------------------------------------------
# Retry wrapper
# ---------------------------------------------------------------------------

async def _call_with_retries(
    prompt: str,
    base_url: str,
    model: str,
    max_retries: int = 3,
    timeout: float = REQUEST_TIMEOUT,
) -> str:
    import asyncio
    last_error: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("Ollama call attempt %d/%d (model=%s)", attempt, max_retries, model)
            return await _call_ollama(prompt, base_url, model, timeout)
        except OllamaError as e:
            last_error = e
            wait = 5 * attempt
            logger.warning("Ollama attempt %d failed: %s. Retrying in %ds…", attempt, e, wait)
            if attempt < max_retries:
                await asyncio.sleep(wait)
    raise OllamaError(f"Ollama failed after {max_retries} attempts") from last_error


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class LessonGenerator:
    def __init__(
        self,
        ollama_base_url: str = DEFAULT_OLLAMA_URL,
        model: str = DEFAULT_MODEL,
        timeout: int = REQUEST_TIMEOUT,
    ) -> None:
        self.ollama_base_url = ollama_base_url
        self.model = model
        self.timeout = timeout

    async def generate(
        self,
        day: LessonDay,
        level: str = "advanced",
        focus_tags: Optional[list[str]] = None,
    ) -> str:
        """
        Generate a lesson for the given curriculum day.
        Returns Telegram HTML-formatted text.
        """
        if focus_tags is None:
            focus_tags = []

        prompt = _build_prompt(day, level, focus_tags)

        logger.info(
            "Generating lesson for day %d (%s) level=%s",
            day.day_index, day.title, level,
        )

        raw = await _call_with_retries(
            prompt=prompt,
            base_url=self.ollama_base_url,
            model=self.model,
            timeout=self.timeout,
        )

        # The LLM should return clean HTML — do minimal post-processing
        lesson_html = _post_process(raw, day)
        return lesson_html

    async def check_ollama_health(self) -> bool:
        """Return True if Ollama is reachable and the model is available."""
        try:
            url = self.ollama_base_url.rstrip("/") + "/api/tags"
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(url)
                resp.raise_for_status()
            models = [m["name"] for m in resp.json().get("models", [])]
            available = any(self.model in m or m.startswith(self.model.split(":")[0]) for m in models)
            if not available:
                logger.warning(
                    "Model '%s' not found in Ollama. Available: %s",
                    self.model,
                    models,
                )
            return True  # Ollama is up even if model isn't pulled yet
        except Exception as e:
            logger.error("Ollama health check failed: %s", e)
            return False


def _post_process(raw: str, day: LessonDay) -> str:
    """
    Post-processing pipeline:
    1. Strip whitespace.
    2. markdown_to_html: convert any Markdown the LLM emitted despite instructions.
    3. clean_llm_html: sanitise to Telegram-safe HTML only.
    4. Prepend header if LLM omitted it.
    5. Truncate if extremely long.
    """
    from app.formatting import clean_llm_html, markdown_to_html

    text = raw.strip()

    # Step 2: convert Markdown → HTML (handles ```cpp, ###, **bold**, `inline`)
    text = markdown_to_html(text)

    # Step 3: sanitise HTML → Telegram-safe HTML
    text = clean_llm_html(text)

    # If the LLM omitted the header (rare), prepend it
    if not text.startswith("<b>"):
        header = (
            f"<b>📚 Day {day.day_index} | Week {day.week}: {day.title}</b>\n"
            f"<i>Estimated reading time: ~10 minutes</i>\n\n"
        )
        text = header + text

    # Soft limit: 14000 chars (safe for chunker to handle)
    MAX_LEN = 14_000
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN] + "\n\n<i>[Lesson truncated for length]</i>"

    return text
