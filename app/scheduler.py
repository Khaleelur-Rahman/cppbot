"""
Daily lesson scheduler.

Strategy:
  - Uses APScheduler with AsyncIOScheduler.
  - One global job runs at the configured DAILY_SEND_HOUR:DAILY_SEND_MINUTE
    in the configured TIMEZONE.
  - The job iterates all active (non-paused) users.
  - Idempotency: skips users who already received a lesson today
    (checked via sent_lessons table).
  - Errors per-user are caught and logged; other users still receive lessons.
  - If ADMIN_CHAT_ID is configured, the admin is notified on critical failures.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Optional

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram.constants import ParseMode
from telegram.ext import Application

from app.curriculum import get_day
from app.db import Database
from app.formatting import add_chunk_header, chunk_html
from app.lesson_generator import LessonGenerator, OllamaError

logger = logging.getLogger(__name__)

JOB_ID = "daily_lesson"


async def _notify_admin(
    app: Application,
    admin_chat_id: Optional[int],
    message: str,
) -> None:
    """Send a plain-text alert to the admin. Silently swallows send errors."""
    if not admin_chat_id:
        return
    try:
        await app.bot.send_message(
            chat_id=admin_chat_id,
            text=message,
            parse_mode=ParseMode.HTML,
        )
    except Exception as e:
        logger.error("Failed to send admin alert: %s", e)


async def _send_daily_lessons(
    app: Application,
    db: Database,
    generator: LessonGenerator,
    dry_run: bool,
    admin_chat_id: Optional[int],
) -> None:
    """
    Called by APScheduler. Sends today's lesson to all eligible users.
    Idempotent: checks sent_lessons before sending.
    """
    today = date.today()
    users = db.get_all_active_users()
    logger.info("Daily job triggered — %d active user(s), date=%s", len(users), today)

    ollama_error_count = 0

    for user in users:
        chat_id = user["chat_id"]
        try:
            if db.already_sent_today(chat_id, today):
                logger.debug("Skipping chat_id=%s — already sent today", chat_id)
                continue

            day_index = user["current_day"]
            level = user["level"]
            focus_tags = [t for t in user["focus_tags"].split(",") if t]
            day = get_day(day_index)

            logger.info(
                "Generating lesson for chat_id=%s day=%d (%s)",
                chat_id, day_index, day.title,
            )

            lesson_html = await generator.generate(day, level=level, focus_tags=focus_tags)

            chunks = chunk_html(lesson_html)
            labeled = add_chunk_header(chunks, len(chunks))

            if dry_run:
                logger.info(
                    "[DRY RUN] Would send %d chunk(s) to chat_id=%s day=%d:\n%s",
                    len(labeled), chat_id, day_index, labeled[0][:500],
                )
            else:
                for chunk in labeled:
                    await app.bot.send_message(
                        chat_id=chat_id,
                        text=chunk,
                        parse_mode=ParseMode.HTML,
                        disable_web_page_preview=True,
                    )

            db.record_sent(chat_id, day_index, today)
            db.advance_day(chat_id, today)
            logger.info("Lesson sent successfully to chat_id=%s", chat_id)

        except OllamaError as e:
            ollama_error_count += 1
            logger.error("OllamaError for chat_id=%s: %s", chat_id, e)
            if not dry_run:
                try:
                    await app.bot.send_message(
                        chat_id=chat_id,
                        text=(
                            "⚠️ <b>Today's lesson could not be generated.</b>\n\n"
                            f"Error: <code>{str(e)[:200]}</code>\n\n"
                            "Make sure Ollama is running: <code>ollama serve</code>\n"
                            "You can retry with /today"
                        ),
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass

        except Exception as e:
            logger.exception("Unexpected error for chat_id=%s: %s", chat_id, e)
            await _notify_admin(
                app, admin_chat_id,
                f"❌ <b>cppbot scheduler error</b>\n\n"
                f"Unexpected exception for chat_id <code>{chat_id}</code>:\n"
                f"<code>{str(e)[:300]}</code>",
            )

    # Alert admin if every user failed due to Ollama being down
    if ollama_error_count > 0 and ollama_error_count == len(users):
        await _notify_admin(
            app, admin_chat_id,
            f"❌ <b>cppbot: Ollama unreachable</b>\n\n"
            f"All {ollama_error_count} user(s) failed to receive today's lesson.\n"
            f"Run <code>ollama serve</code> on the server to restore service.",
        )


def start_scheduler(
    app: Application,
    db: Database,
    generator: LessonGenerator,
    timezone: str,
    hour: int,
    minute: int,
    dry_run: bool,
    admin_chat_id: Optional[int] = None,
) -> AsyncIOScheduler:
    """
    Create and start APScheduler. Returns the scheduler instance.
    The caller is responsible for calling scheduler.shutdown() on exit.
    """
    tz = pytz.timezone(timezone)
    scheduler = AsyncIOScheduler(timezone=tz)

    trigger = CronTrigger(hour=hour, minute=minute, timezone=tz)

    scheduler.add_job(
        _send_daily_lessons,
        trigger=trigger,
        id=JOB_ID,
        kwargs={
            "app": app,
            "db": db,
            "generator": generator,
            "dry_run": dry_run,
            "admin_chat_id": admin_chat_id,
        },
        replace_existing=True,
        misfire_grace_time=300,  # 5-minute window for misfires
    )

    scheduler.start()
    logger.info(
        "Scheduler started. Daily job at %02d:%02d %s (job_id=%s)",
        hour, minute, timezone, JOB_ID,
    )
    return scheduler
