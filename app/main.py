"""
Entry point for the C++ daily lesson bot.

Run with:
    python -m app.main
or (if installed):
    cppbot
"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from app.config import load_config
from app.logging_config import setup_logging

logger = logging.getLogger(__name__)


class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, *args):
        pass  # suppress HTTP access logs


def _start_health_server() -> None:
    port = int(os.environ.get("PORT", "8080"))
    server = HTTPServer(("0.0.0.0", port), _HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    logger.info("Health server listening on port %d", port)


def main() -> None:
    """Synchronous entry point — boots the async bot."""
    try:
        cfg = load_config()
    except RuntimeError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)

    setup_logging(log_level=cfg.log_level, log_dir=cfg.log_dir)
    _start_health_server()
    logger.info(
        "Starting cppbot (dry_run=%s, model=%s, admin_chat_id=%s)",
        cfg.dry_run, cfg.ollama_model, cfg.admin_chat_id,
    )

    asyncio.run(_async_main(cfg))


async def _async_main(cfg) -> None:
    from app.bot import build_application
    from app.db import Database
    from app.lesson_generator import LessonGenerator
    from app.scheduler import start_scheduler

    db = Database(cfg.db_path)
    generator = LessonGenerator(
        ollama_base_url=cfg.ollama_base_url,
        model=cfg.ollama_model,
        timeout=cfg.ollama_timeout,
    )

    app = build_application(
        token=cfg.telegram_token,
        db=db,
        generator=generator,
        dry_run=cfg.dry_run,
        admin_chat_id=cfg.admin_chat_id,
    )

    scheduler = start_scheduler(
        app=app,
        db=db,
        generator=generator,
        timezone=cfg.timezone,
        hour=cfg.daily_send_hour,
        minute=cfg.daily_send_minute,
        dry_run=cfg.dry_run,
        admin_chat_id=cfg.admin_chat_id,
    )

    logger.info(
        "Bot starting. Scheduled daily lesson at %02d:%02d %s",
        cfg.daily_send_hour, cfg.daily_send_minute, cfg.timezone,
    )

    initialized = False
    started = False
    polling = False

    try:
        await app.initialize()
        initialized = True
        await app.start()
        started = True
        await app.updater.start_polling(drop_pending_updates=True)
        polling = True
        logger.info("Bot is running. Press Ctrl+C to stop.")

        # Ollama health check runs after bot is live so we can send a Telegram alert
        healthy = await generator.check_ollama_health()
        if not healthy:
            logger.warning(
                "Ollama is not reachable at %s. Lessons will fail until it's running.",
                cfg.ollama_base_url,
            )
            if cfg.admin_chat_id and not cfg.dry_run:
                from telegram.constants import ParseMode
                try:
                    await app.bot.send_message(
                        chat_id=cfg.admin_chat_id,
                        text=(
                            "⚠️ <b>cppbot startup warning</b>\n\n"
                            f"Ollama is <b>not reachable</b> at "
                            f"<code>{cfg.ollama_base_url}</code>.\n"
                            "Lessons will fail until Ollama is running.\n\n"
                            "Start it with: <code>ollama serve</code>"
                        ),
                        parse_mode=ParseMode.HTML,
                    )
                except Exception as e:
                    logger.error("Failed to send startup alert to admin: %s", e)
        else:
            logger.info("Ollama is reachable. Model: %s", cfg.ollama_model)

        stop_event = asyncio.Event()

        def _handle_signal(*_):
            logger.info("Shutdown signal received.")
            stop_event.set()

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, _handle_signal)
            except (NotImplementedError, RuntimeError):
                pass

        await stop_event.wait()

    finally:
        logger.info("Shutting down…")
        scheduler.shutdown(wait=False)
        if polling:
            await app.updater.stop()
        if started:
            await app.stop()
        if initialized:
            await app.shutdown()
        db.close()
        logger.info("Shutdown complete.")


if __name__ == "__main__":
    main()
