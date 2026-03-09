"""Tests for the database layer."""

import pytest
from datetime import date, timedelta
import tempfile
import os

from app.db import Database


@pytest.fixture
def db(tmp_path):
    """Create a fresh in-memory-style database for each test."""
    db_path = str(tmp_path / "test.db")
    d = Database(db_path)
    yield d
    d.close()


def test_upsert_and_get_user(db):
    db.upsert_user(12345, username="testuser", first_name="Test")
    user = db.get_user(12345)
    assert user is not None
    assert user["chat_id"] == 12345
    assert user["username"] == "testuser"
    assert user["first_name"] == "Test"


def test_upsert_idempotent(db):
    db.upsert_user(12345, username="old", first_name="Old")
    db.upsert_user(12345, username="new", first_name="New")
    user = db.get_user(12345)
    assert user["username"] == "new"


def test_default_values(db):
    db.upsert_user(99999)
    user = db.get_user(99999)
    assert user["level"] == "advanced"
    assert user["current_day"] == 1
    assert user["streak"] == 0
    assert user["paused"] == 0


def test_set_level(db):
    db.upsert_user(1)
    db.set_level(1, "intermediate")
    user = db.get_user(1)
    assert user["level"] == "intermediate"


def test_set_focus(db):
    db.upsert_user(1)
    db.set_focus(1, ["cpp_core", "performance"])
    user = db.get_user(1)
    assert "cpp_core" in user["focus_tags"]
    assert "performance" in user["focus_tags"]


def test_set_paused(db):
    db.upsert_user(1)
    db.set_paused(1, True)
    user = db.get_user(1)
    assert user["paused"] == 1

    db.set_paused(1, False)
    user = db.get_user(1)
    assert user["paused"] == 0


def test_advance_day_streak(db):
    db.upsert_user(1)
    today = date.today()

    db.advance_day(1, today)
    user = db.get_user(1)
    assert user["current_day"] == 2
    assert user["streak"] == 1
    assert user["last_sent_date"] == today.isoformat()


def test_advance_day_consecutive_streak(db):
    db.upsert_user(1)
    day1 = date(2025, 1, 1)
    day2 = date(2025, 1, 2)

    db.advance_day(1, day1)
    db.advance_day(1, day2)
    user = db.get_user(1)
    assert user["streak"] == 2


def test_advance_day_broken_streak(db):
    db.upsert_user(1)
    day1 = date(2025, 1, 1)
    day3 = date(2025, 1, 3)  # skip day2

    db.advance_day(1, day1)
    db.advance_day(1, day3)
    user = db.get_user(1)
    assert user["streak"] == 1  # reset


def test_already_sent_today(db):
    db.upsert_user(1)
    today = date.today()
    assert not db.already_sent_today(1, today)
    db.record_sent(1, 5, today)
    assert db.already_sent_today(1, today)


def test_record_sent_idempotent(db):
    db.upsert_user(1)
    today = date.today()
    # Should not raise on duplicate
    db.record_sent(1, 5, today)
    db.record_sent(1, 5, today)
    log = db.get_completion_log(1)
    assert len(log) == 1


def test_reset_progress(db):
    db.upsert_user(1)
    today = date.today()
    db.advance_day(1, today)
    db.record_sent(1, 1, today)

    db.reset_progress(1)
    user = db.get_user(1)
    assert user["current_day"] == 1
    assert user["streak"] == 0
    assert user["last_sent_date"] is None
    assert len(db.get_completion_log(1)) == 0


def test_get_all_active_users(db):
    db.upsert_user(1)
    db.upsert_user(2)
    db.set_paused(2, True)

    active = db.get_all_active_users()
    active_ids = [u["chat_id"] for u in active]
    assert 1 in active_ids
    assert 2 not in active_ids


def test_set_send_time(db):
    db.upsert_user(1)
    db.set_send_time(1, 7, 30)
    user = db.get_user(1)
    assert user["send_hour"] == 7
    assert user["send_minute"] == 30
