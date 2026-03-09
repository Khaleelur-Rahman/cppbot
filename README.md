# C++ Daily Lesson Bot

A production-ready Telegram bot that delivers a **10-minute daily C++ lesson** powered by a **local Ollama LLM** — completely free, no cloud APIs.

Built to take you from intermediate C++ to **job-ready on a Recommendation Systems team by August**.

---

## Features

- **6-month structured curriculum** (26 weeks, 130 lessons + review days)
- **Local LLM via Ollama** — no OpenAI/Anthropic API keys, works offline
- **Daily scheduler** in Asia/Singapore timezone (or any timezone)
- **Rich lessons**: explanation → code snippets → exercise → pitfalls → production context → references
- **SQLite persistence**: progress, streaks, settings per user
- **Idempotent sending**: no duplicate lessons if the scheduler fires twice
- **Chunked messages**: handles Telegram's 4096-char limit transparently
- **Per-user settings**: level, focus areas, send time, pause/resume

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.11+ |
| [Ollama](https://ollama.com) | Latest |
| Telegram Bot Token | (from @BotFather) |

---

## Quick Start (Local)

### 1. Create your Telegram Bot

1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot`
3. Follow the prompts — choose a name and username
4. Copy the **bot token** (looks like `7412345678:AAF...`)

### 2. Install Ollama and pull a model

```bash
# Install Ollama (macOS)
brew install ollama

# Or download from https://ollama.com/download

# Start Ollama
ollama serve

# Pull the default model (8B is a good balance of speed and quality)
ollama pull llama3.1:8b

# Optional: faster but smaller
ollama pull llama3.2:3b

# Optional: better quality but slower
ollama pull llama3.1:70b
```

Verify Ollama is running:
```bash
curl http://localhost:11434/api/tags
```

### 3. Clone and set up the project

```bash
git clone <repo-url> cppbot
cd cppbot

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"
```

### 4. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
TELEGRAM_BOT_TOKEN=7412345678:AAFyourtoken
TIMEZONE=Asia/Singapore
DAILY_SEND_HOUR=8
DAILY_SEND_MINUTE=0
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
DB_PATH=./data/bot.db
DRY_RUN=false
LOG_LEVEL=INFO
```

### 5. Run the bot

```bash
python -m app.main
```

You should see:
```
2025-01-01 08:00:00 [INFO] app.main: Starting cppbot (dry_run=False, model=llama3.1:8b)
2025-01-01 08:00:01 [INFO] app.main: Ollama is reachable. Model: llama3.1:8b
2025-01-01 08:00:01 [INFO] app.scheduler: Scheduler started. Daily job at 08:00 Asia/Singapore
2025-01-01 08:00:01 [INFO] app.main: Bot is running. Press Ctrl+C to stop.
```

### 6. Start using it

Open Telegram, find your bot, and send:
```
/start
```

Then get your first lesson immediately:
```
/today
```

---

## Docker

### Build and run

```bash
# Copy and configure .env
cp .env.example .env
# Edit .env with your token

# Build
docker build -t cppbot .

# Run (Ollama must be running on your host)
docker run -d \
  --name cppbot \
  --env-file .env \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
  -v $(pwd)/data:/app/data \
  cppbot
```

### Docker Compose

```bash
cp .env.example .env
# Edit .env

docker compose up -d
```

**Linux note**: `host.docker.internal` may not resolve automatically. Uncomment the `extra_hosts` section in `docker-compose.yml`:
```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

---

## Bot Commands

| Command | Description |
|---|---|
| `/start` | Register and see onboarding |
| `/today` | Generate and send today's lesson now |
| `/next` | Preview tomorrow's topic (no generation) |
| `/plan` | Show the full 6-month curriculum outline |
| `/level` | Choose difficulty: `intermediate` or `advanced` |
| `/focus` | Select focus areas (multi-select) |
| `/progress` | View streak, day counter, completed lessons |
| `/settime HH:MM` | Change your daily lesson delivery time |
| `/pause` | Pause daily auto-delivery |
| `/resume` | Resume daily auto-delivery |
| `/reset` | Reset progress to Day 1 (with confirmation) |

---

## Curriculum Overview

**26 weeks × 7 days = 182 days**

- Days 1–5 each week: Lesson days
- Day 6: Review & Quiz (spaced repetition)
- Day 7: Practice Challenge

### Topic Coverage

| Phase | Weeks | Topics |
|---|---|---|
| Core Modern C++ | 1–8 | Value categories, move semantics, RAII, smart pointers, templates, concepts, STL, error handling, memory |
| Concurrency | 9–10 | Threads, mutexes, atomics, memory model, coroutines, parallel algorithms |
| Performance & Systems | 11–12 | Profiling, cache efficiency, SIMD, LTO, CMake, sanitizers |
| UB & Debugging | 13 | Undefined behavior, strict aliasing, integer overflow |
| OOP & Idioms | 14–15 | Virtual functions, CRTP, RAII idioms, perfect forwarding, consteval |
| I/O & Networking | 16 | std::format, serialization, filesystem, sockets overview |
| Interview Prep | 17–18 | DS&A patterns in C++, C++-specific interview Q&A, system design |
| Rec Systems | 19–20 | Embeddings, feature pipelines, lock-free caches, observability |
| Advanced STL | 21 | SSO, unordered_map tuning, ranges, PMR, flat_map |
| Large Codebases | 22 | Headers, namespaces, strong types, code review, testing |
| Advanced Patterns | 23 | Type erasure, state machines, expression templates |
| Concurrency III | 24 | Memory model depth, latch/barrier, work stealing |
| Final Review | 25–26 | Integration, C++23, mock interviews |

---

## Changing the Scheduled Time

**Globally** (affects all users): Edit `.env`:
```env
DAILY_SEND_HOUR=7
DAILY_SEND_MINUTE=30
```
Restart the bot.

**Per user**: Use `/settime 07:30` in Telegram.
*(The per-user time is stored; global scheduling uses the `.env` time for the daily broadcast job. For full per-user scheduling, see the note in the `/settime` command response.)*

---

## Dry Run Mode

Test lesson generation without sending to Telegram:

```env
DRY_RUN=true
```

Lessons will be printed to stdout instead. Useful for verifying Ollama output.

---

## Choosing a Model

| Model | VRAM / RAM | Speed | Quality |
|---|---|---|---|
| `llama3.2:3b` | ~3 GB | Fast | Good for basic topics |
| `llama3.1:8b` | ~6 GB | Medium | **Recommended default** |
| `mistral:7b` | ~5 GB | Medium | Good C++ knowledge |
| `codellama:13b` | ~9 GB | Slower | Strong code generation |
| `llama3.1:70b` | ~45 GB | Slow (needs GPU) | Excellent quality |

Set your model in `.env`:
```env
OLLAMA_MODEL=llama3.1:8b
```

---

## Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# With coverage
pytest --tb=short -v

# Run a specific test file
pytest tests/test_curriculum.py -v
```

Tests cover:
- Curriculum structure and progression logic
- HTML escaping and message chunking
- SQLite schema, migrations, and all CRUD operations

---

## Project Structure

```
cppbot/
├── app/
│   ├── __init__.py
│   ├── main.py              # Entry point
│   ├── config.py            # .env loading
│   ├── bot.py               # All Telegram command handlers
│   ├── scheduler.py         # APScheduler daily job
│   ├── db.py                # SQLite layer + migrations
│   ├── curriculum.py        # 6-month lesson plan data
│   ├── lesson_generator.py  # Ollama prompting + lesson generation
│   ├── formatting.py        # HTML escaping, message chunking
│   └── logging_config.py    # Rotating file + console logging
├── tests/
│   ├── test_curriculum.py
│   ├── test_formatting.py
│   └── test_db.py
├── data/                    # Created at runtime (db + logs)
├── .env.example
├── .env                     # Your config (git-ignored)
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

---

## Troubleshooting

### "TELEGRAM_BOT_TOKEN is not set"
→ Copy `.env.example` to `.env` and fill in your token from @BotFather.

### "Ollama is not reachable"
→ Make sure Ollama is running: `ollama serve`
→ Verify: `curl http://localhost:11434/api/tags`

### "Model not found in Ollama"
→ Pull it: `ollama pull llama3.1:8b`

### Lesson generation times out
→ Generation can take 60–180 seconds on CPU. This is normal.
→ For faster responses, use a smaller model: `ollama pull llama3.2:3b`
→ Increase timeout in `lesson_generator.py` (`REQUEST_TIMEOUT`)

### Bot doesn't send at scheduled time
→ Check logs in `data/cppbot.log`
→ Verify your timezone in `.env` is correct (e.g., `Asia/Singapore`)
→ Confirm the bot is running at that time

### Docker: can't reach Ollama
→ On Linux, add to `docker-compose.yml`:
```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```
→ On macOS/Windows Docker Desktop, `host.docker.internal` resolves automatically.

### Message too long error
→ The chunker handles this automatically. If you see errors, check `data/cppbot.log`.

### Database locked error
→ Only run one instance of the bot at a time.

---

## Logs

Logs are written to `data/cppbot.log` (rotating, 5 MB × 3 files) and stdout.

```bash
tail -f data/cppbot.log
```

---

## Contributing / Extending

- **Add topics**: Edit `_LESSON_DATA` in `app/curriculum.py`
- **Change lesson format**: Edit `_build_prompt()` in `app/lesson_generator.py`
- **Add commands**: Register a handler in `app/bot.py` and add to `build_application()`
- **Swap LLM backend**: Replace `_call_ollama()` in `lesson_generator.py`

---

## License

MIT — use freely, run locally, learn deeply.
