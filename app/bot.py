"""
Telegram bot handlers.

Commands implemented:
  /start    – onboarding
  /today    – generate & send today's lesson immediately
  /next     – preview tomorrow's topic (no generation, just title + topics)
  /plan     – show 6-month curriculum outline
  /level    – set difficulty: intermediate | advanced
  /focus    – set focus mix (multi-select)
  /progress – streak + completed topics
  /reset    – reset progress (with confirmation via inline keyboard)
  /pause    – pause daily deliveries
  /resume   – resume daily deliveries
  /settime  – set daily send time HH:MM
"""

from __future__ import annotations

import logging
import re
from datetime import date, datetime
from typing import Optional

import pytz
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from app.curriculum import (
    CURRICULUM,
    FOCUS_TAGS,
    TOTAL_DAYS,
    get_curriculum_outline,
    get_day,
)
from app.db import Database
from app.formatting import (
    MAX_CHUNK_CHARS,
    add_chunk_header,
    chunk_html,
    format_progress_bar,
    safe_html,
)
from app.lesson_generator import LessonGenerator, OllamaError

logger = logging.getLogger(__name__)

VALID_LEVELS = {"intermediate", "advanced"}
VALID_FOCUS_TAGS = set(FOCUS_TAGS.keys())

# Inline keyboard callback data prefixes
CB_RESET_CONFIRM = "reset_confirm"
CB_RESET_CANCEL = "reset_cancel"
CB_LEVEL_PREFIX = "level:"
CB_FOCUS_PREFIX = "focus:"
CB_FOCUS_DONE = "focus_done"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_or_warn(db: Database, chat_id: int) -> Optional[object]:
    """Get user row, return None if user hasn't /start-ed."""
    return db.get_user(chat_id)


async def _send_chunks(
    update: Update,
    chunks: list[str],
    disable_web_page_preview: bool = True,
) -> None:
    """Send a list of HTML chunks as sequential messages."""
    for chunk in chunks:
        await update.effective_message.reply_html(
            chunk,
            disable_web_page_preview=disable_web_page_preview,
        )


async def _send_lesson(
    chat_id: int,
    lesson_html: str,
    context: ContextTypes.DEFAULT_TYPE,
    dry_run: bool = False,
) -> None:
    """Send lesson HTML to a user (chunked). In dry-run, logs instead of sending."""
    chunks = chunk_html(lesson_html)
    labeled = add_chunk_header(chunks, len(chunks))

    if dry_run:
        logger.info("DRY RUN — chat_id=%s, %d chunk(s)", chat_id, len(labeled))
        for i, chunk in enumerate(labeled, 1):
            logger.info("DRY RUN chunk %d/%d:\n%s", i, len(labeled), chunk)
        return

    for chunk in labeled:
        await context.bot.send_message(
            chat_id=chat_id,
            text=chunk,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )


# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    user = update.effective_user
    chat_id = update.effective_chat.id

    db.upsert_user(
        chat_id=chat_id,
        username=user.username,
        first_name=user.first_name,
    )

    name = safe_html(user.first_name or "there")
    welcome = (
        f"<b>Welcome, {name}! 🚀</b>\n\n"
        "I'll deliver a <b>10-minute daily C++ lesson</b> every morning "
        "(Asia/Singapore, 08:00 by default) to get you job-ready for a "
        "C++ Recommendation Systems role by August.\n\n"
        "<b>What's included each day:</b>\n"
        "• Deep explanation of one modern C++ topic\n"
        "• 2–3 code snippets that compile\n"
        "• A mini exercise + solution outline\n"
        "• Common pitfalls &amp; production context\n"
        "• Curated references\n\n"
        "<b>Commands:</b>\n"
        "/today — generate today's lesson now\n"
        "/next — preview tomorrow's topic\n"
        "/plan — view the 6-month curriculum\n"
        "/level — set difficulty (intermediate / advanced)\n"
        "/focus — choose focus areas\n"
        "/progress — view your streak &amp; progress\n"
        "/settime HH:MM — change daily send time\n"
        "/pause /resume — pause or resume daily lessons\n"
        "/reset — reset your progress\n\n"
        "<i>Lessons are powered by a local Ollama LLM — no data leaves your machine.</i>\n\n"
        "Type /today to get your first lesson right now! 🎯"
    )
    await update.message.reply_html(welcome, disable_web_page_preview=True)


# ---------------------------------------------------------------------------
# /today
# ---------------------------------------------------------------------------

async def cmd_today(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    generator: LessonGenerator = context.bot_data["generator"]
    dry_run: bool = context.bot_data.get("dry_run", False)
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html(
            "Please run /start first to register."
        )
        return

    today = date.today()
    day_index = user["current_day"]
    day = get_day(day_index)
    level = user["level"]
    focus_tags = [t for t in user["focus_tags"].split(",") if t]

    wait_msg = await update.message.reply_html(
        f"⏳ Generating lesson for <b>{safe_html(day.title)}</b>…\n"
        "<i>(This may take 30-120 seconds)</i>"
    )

    try:
        lesson_html = await generator.generate(day, level=level, focus_tags=focus_tags)
    except OllamaError as e:
        await wait_msg.edit_text(
            f"❌ <b>Failed to generate lesson</b>\n\n"
            f"<code>{safe_html(str(e)[:300])}</code>\n\n"
            "Is Ollama running? Try: <code>ollama serve</code>",
            parse_mode=ParseMode.HTML,
        )
        return
    except Exception as e:
        logger.exception("Unexpected error generating lesson for chat_id=%s", chat_id)
        await wait_msg.edit_text(
            f"❌ Unexpected error: <code>{safe_html(str(e)[:200])}</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    await wait_msg.delete()

    already_sent = not dry_run and db.already_sent_today(chat_id, today)
    if not dry_run and not already_sent:
        db.record_sent(chat_id, day_index, today)
        db.advance_day(chat_id, today)

    await _send_lesson(chat_id, lesson_html, context, dry_run=dry_run)

    if already_sent:
        await context.bot.send_message(
            chat_id=chat_id,
            text="<i>(You already received a lesson today — this is an on-demand repeat. "
                 "Your day counter was not advanced.)</i>",
            parse_mode=ParseMode.HTML,
        )


# ---------------------------------------------------------------------------
# /next
# ---------------------------------------------------------------------------

async def cmd_next(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    next_day_index = user["current_day"]
    day = get_day(next_day_index)

    topics_str = "\n".join(f"  • {safe_html(t)}" for t in day.topics[:6])
    tags_str = ", ".join(safe_html(FOCUS_TAGS.get(t, t)) for t in day.focus_tags)

    text = (
        f"<b>Next Lesson — Day {next_day_index} | Week {day.week}</b>\n"
        f"<b>{safe_html(day.title)}</b>\n\n"
        f"<b>Topics:</b>\n{topics_str}\n\n"
        f"<b>Focus:</b> {tags_str}\n\n"
        f"<i>Type /today to generate this lesson now.</i>"
    )
    await update.message.reply_html(text, disable_web_page_preview=True)


# ---------------------------------------------------------------------------
# /plan
# ---------------------------------------------------------------------------

async def cmd_plan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    outline = get_curriculum_outline()
    chunks = chunk_html(outline)
    for chunk in chunks:
        await update.message.reply_html(chunk, disable_web_page_preview=True)


# ---------------------------------------------------------------------------
# /level
# ---------------------------------------------------------------------------

async def cmd_level(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    current = user["level"]
    keyboard = [
        [
            InlineKeyboardButton(
                f"{'✅ ' if current == 'intermediate' else ''}Intermediate",
                callback_data=f"{CB_LEVEL_PREFIX}intermediate",
            ),
            InlineKeyboardButton(
                f"{'✅ ' if current == 'advanced' else ''}Advanced",
                callback_data=f"{CB_LEVEL_PREFIX}advanced",
            ),
        ]
    ]
    await update.message.reply_html(
        f"Current level: <b>{safe_html(current)}</b>\n\nChoose your difficulty:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cb_level(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    query = update.callback_query
    await query.answer()

    level = query.data.removeprefix(CB_LEVEL_PREFIX)
    if level not in VALID_LEVELS:
        await query.edit_message_text("Invalid level.")
        return

    db.set_level(query.from_user.id, level)
    await query.edit_message_text(
        f"✅ Level set to <b>{safe_html(level)}</b>. "
        "Your next lesson will use this difficulty.",
        parse_mode=ParseMode.HTML,
    )


# ---------------------------------------------------------------------------
# /focus
# ---------------------------------------------------------------------------

async def cmd_focus(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    current_tags = set(t for t in user["focus_tags"].split(",") if t)
    # Store pending selection in user_data
    context.user_data["pending_focus"] = set(current_tags)

    await _send_focus_keyboard(update, context, current_tags)


async def _send_focus_keyboard(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    selected: set[str],
) -> None:
    tag_items = list(FOCUS_TAGS.items())
    keyboard = []
    for i in range(0, len(tag_items), 2):
        row = []
        for key, label in tag_items[i:i+2]:
            prefix = "✅ " if key in selected else ""
            row.append(
                InlineKeyboardButton(
                    f"{prefix}{label}",
                    callback_data=f"{CB_FOCUS_PREFIX}{key}",
                )
            )
        keyboard.append(row)
    keyboard.append([InlineKeyboardButton("✔ Done", callback_data=CB_FOCUS_DONE)])

    text = (
        "<b>Select focus areas</b> (tap to toggle, then tap Done):\n\n"
        + "\n".join(f"• {safe_html(v)}" for k, v in FOCUS_TAGS.items() if k in selected)
    ) if selected else "<b>Select focus areas</b> (none selected = all topics):"

    msg = update.effective_message
    try:
        await msg.edit_text(
            text, parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    except Exception:
        await msg.reply_html(
            text, reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def cb_focus(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    query = update.callback_query
    await query.answer()

    if query.data == CB_FOCUS_DONE:
        if "pending_focus" in context.user_data:
            selected = context.user_data.pop("pending_focus")
        else:
            # Bot was restarted — fall back to what's already in DB
            user = db.get_user(query.from_user.id)
            selected = set(t for t in user["focus_tags"].split(",") if t) if user else set()
        db.set_focus(query.from_user.id, list(selected))
        label = (
            ", ".join(FOCUS_TAGS.get(t, t) for t in sorted(selected))
            if selected else "all topics"
        )
        await query.edit_message_text(
            f"✅ Focus areas set to: <b>{safe_html(label)}</b>",
            parse_mode=ParseMode.HTML,
        )
        return

    tag = query.data.removeprefix(CB_FOCUS_PREFIX)
    if tag not in VALID_FOCUS_TAGS:
        return

    pending: set[str] = context.user_data.get("pending_focus", set())
    if tag in pending:
        pending.discard(tag)
    else:
        pending.add(tag)
    context.user_data["pending_focus"] = pending

    await _send_focus_keyboard(update, context, pending)


# ---------------------------------------------------------------------------
# /progress
# ---------------------------------------------------------------------------

async def cmd_progress(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    day_index = user["current_day"]
    streak = user["streak"]
    last_sent = user["last_sent_date"] or "Never"
    level = user["level"]
    focus_raw = user["focus_tags"]
    focus_label = (
        ", ".join(FOCUS_TAGS.get(t, t) for t in focus_raw.split(",") if t)
        or "All topics"
    )
    paused = bool(user["paused"])

    completed = db.get_completion_log(chat_id)
    num_completed = len(completed)
    week = ((day_index - 1) // 7) + 1

    bar = format_progress_bar(day_index - 1, TOTAL_DAYS)

    text = (
        f"<b>Your C++ Journey Progress</b>\n\n"
        f"📅 Current Day: <b>{day_index}</b> / {TOTAL_DAYS} (Week {week}/26)\n"
        f"🔥 Streak: <b>{streak} days</b>\n"
        f"✅ Lessons completed: <b>{num_completed}</b>\n"
        f"📆 Last lesson: <b>{safe_html(last_sent)}</b>\n\n"
        f"Progress: {safe_html(bar)}\n\n"
        f"⚙️ Level: <b>{safe_html(level)}</b>\n"
        f"🎯 Focus: <b>{safe_html(focus_label)}</b>\n"
        f"{'⏸ Status: <b>Paused</b>' if paused else '▶️ Status: <b>Active</b>'}\n"
    )

    if num_completed > 0:
        lines = ["\n<b>Recent completions:</b>"]
        for row in completed[-5:]:
            lines.append(f"  • Day {row['day_index']} — {row['sent_date']}")
        text += "\n".join(lines)

    await update.message.reply_html(text)


# ---------------------------------------------------------------------------
# /reset
# ---------------------------------------------------------------------------

async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    keyboard = [
        [
            InlineKeyboardButton("⚠️ Yes, reset everything", callback_data=CB_RESET_CONFIRM),
            InlineKeyboardButton("Cancel", callback_data=CB_RESET_CANCEL),
        ]
    ]
    await update.message.reply_html(
        "⚠️ <b>Are you sure you want to reset your progress?</b>\n\n"
        "This will:\n"
        "• Reset your day counter back to Day 1\n"
        "• Clear your streak\n"
        "• Clear your completion history\n\n"
        "<i>Your level and focus preferences will be kept.</i>",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cb_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    query = update.callback_query
    await query.answer()
    chat_id = query.from_user.id

    if query.data == CB_RESET_CONFIRM:
        db.reset_progress(chat_id)
        await query.edit_message_text(
            "✅ Progress reset. You're back at Day 1. Good luck! 💪",
            parse_mode=ParseMode.HTML,
        )
    else:
        await query.edit_message_text("Reset cancelled.")


# ---------------------------------------------------------------------------
# /pause and /resume
# ---------------------------------------------------------------------------

async def cmd_pause(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    if user["paused"]:
        await update.message.reply_html(
            "Already paused. Use /resume to resume daily lessons."
        )
        return

    db.set_paused(chat_id, True)
    await update.message.reply_html(
        "⏸ <b>Daily lessons paused.</b>\n\nUse /resume to start receiving them again.\n"
        "You can still use /today to request lessons on demand.",
    )


async def cmd_resume(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    if not user["paused"]:
        await update.message.reply_html(
            "Already active! Daily lessons will be delivered as scheduled."
        )
        return

    db.set_paused(chat_id, False)
    await update.message.reply_html(
        "▶️ <b>Daily lessons resumed!</b>\n\nYou'll receive your next lesson tomorrow morning."
    )


# ---------------------------------------------------------------------------
# /settime HH:MM
# ---------------------------------------------------------------------------

async def cmd_settime(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    chat_id = update.effective_chat.id

    user = db.get_user(chat_id)
    if not user:
        await update.message.reply_html("Please run /start first.")
        return

    args = context.args
    if not args or not re.match(r"^\d{1,2}:\d{2}$", args[0]):
        await update.message.reply_html(
            "Usage: <code>/settime HH:MM</code>\n"
            "Example: <code>/settime 07:30</code>"
        )
        return

    h_str, m_str = args[0].split(":")
    hour, minute = int(h_str), int(m_str)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        await update.message.reply_html("Invalid time. Use 00:00 – 23:59.")
        return

    db.set_send_time(chat_id, hour, minute)
    tz = user["timezone"]
    await update.message.reply_html(
        f"✅ Daily send time set to <b>{hour:02d}:{minute:02d}</b> ({safe_html(tz)}).\n"
        "<i>Note: Per-user scheduling requires the bot to be restarted or a scheduler "
        "that checks per-user times. The global scheduled job uses the default time from .env. "
        "Your preference is stored and will be respected in a future scheduler update.</i>"
    )


# ---------------------------------------------------------------------------
# Application builder
# ---------------------------------------------------------------------------

def build_application(
    token: str,
    db: Database,
    generator: LessonGenerator,
    dry_run: bool = False,
    admin_chat_id: "Optional[int]" = None,
) -> Application:
    """Build and return the configured Application."""
    app = Application.builder().token(token).build()

    # Shared state
    app.bot_data["db"] = db
    app.bot_data["generator"] = generator
    app.bot_data["dry_run"] = dry_run
    app.bot_data["admin_chat_id"] = admin_chat_id

    # Command handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("today", cmd_today))
    app.add_handler(CommandHandler("next", cmd_next))
    app.add_handler(CommandHandler("plan", cmd_plan))
    app.add_handler(CommandHandler("level", cmd_level))
    app.add_handler(CommandHandler("focus", cmd_focus))
    app.add_handler(CommandHandler("progress", cmd_progress))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("pause", cmd_pause))
    app.add_handler(CommandHandler("resume", cmd_resume))
    app.add_handler(CommandHandler("settime", cmd_settime))

    # Callback query handlers
    app.add_handler(CallbackQueryHandler(cb_level, pattern=f"^{CB_LEVEL_PREFIX}"))
    app.add_handler(CallbackQueryHandler(cb_focus, pattern=f"^({CB_FOCUS_PREFIX}|{CB_FOCUS_DONE})"))
    app.add_handler(CallbackQueryHandler(cb_reset, pattern=f"^({CB_RESET_CONFIRM}|{CB_RESET_CANCEL})"))

    return app
