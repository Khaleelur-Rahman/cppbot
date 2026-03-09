"""Tests for curriculum progression logic."""

import pytest
from app.curriculum import (
    CURRICULUM,
    TOTAL_DAYS,
    get_day,
    get_week_summary,
    filter_by_focus,
    get_curriculum_outline,
)


def test_total_days():
    """26 weeks × 7 days = 182."""
    assert TOTAL_DAYS == 182


def test_curriculum_length():
    assert len(CURRICULUM) == 182


def test_all_day_indices_unique():
    indices = [d.day_index for d in CURRICULUM]
    assert len(indices) == len(set(indices))


def test_day_indices_sequential():
    for i, day in enumerate(CURRICULUM, 1):
        assert day.day_index == i, f"Day {i} has index {day.day_index}"


def test_weeks_range():
    weeks = {d.week for d in CURRICULUM}
    assert weeks == set(range(1, 27))


def test_each_week_has_7_days():
    for week in range(1, 27):
        days = get_week_summary(week)
        assert len(days) == 7, f"Week {week} has {len(days)} days"


def test_each_week_day_6_is_review():
    for week in range(1, 27):
        days = get_week_summary(week)
        review_day = [d for d in days if d.day_in_week == 6]
        assert len(review_day) == 1
        assert review_day[0].day_type == "review"


def test_each_week_day_7_is_rest():
    for week in range(1, 27):
        days = get_week_summary(week)
        rest_day = [d for d in days if d.day_in_week == 7]
        assert len(rest_day) == 1
        assert rest_day[0].day_type == "rest"


def test_lesson_days_have_titles():
    for day in CURRICULUM:
        if day.day_type == "lesson":
            assert day.title, f"Day {day.day_index} has no title"


def test_lesson_days_have_topics():
    for day in CURRICULUM:
        if day.day_type == "lesson":
            assert day.topics, f"Day {day.day_index} has no topics"


def test_get_day_wraps():
    """get_day wraps around after TOTAL_DAYS."""
    day1 = get_day(1)
    day_wrap = get_day(TOTAL_DAYS + 1)
    assert day1.title == day_wrap.title


def test_get_day_all_valid():
    for i in range(1, TOTAL_DAYS + 1):
        day = get_day(i)
        assert day.day_index == i


def test_filter_by_focus_empty_returns_all():
    result = filter_by_focus([])
    assert len(result) == len(CURRICULUM)


def test_filter_by_focus_concurrency():
    result = filter_by_focus(["concurrency"])
    assert len(result) > 0
    for day in result:
        assert "concurrency" in day.focus_tags


def test_curriculum_outline_contains_weeks():
    outline = get_curriculum_outline()
    for week in range(1, 27):
        assert f"Week {week}" in outline


def test_review_days_have_review_of():
    for day in CURRICULUM:
        if day.day_type in ("review", "rest"):
            assert isinstance(day.review_of, list)


def test_lesson_days_have_references():
    for day in CURRICULUM:
        if day.day_type == "lesson":
            assert day.references, f"Day {day.day_index} has no references"
