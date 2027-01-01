<div align="center">

# tg_bot_template

**The everyday Python / Aiogram 3 architecture template — start building features in 60 seconds, not untangling a 500-line `bot.py`.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Aiogram 3](https://img.shields.io/badge/aiogram-3.15%2B-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://docs.aiogram.dev/)
[![uv](https://img.shields.io/badge/uv-ready-DE5FE9?style=flat-square)](https://docs.astral.sh/uv/)
[![Ruff](https://img.shields.io/badge/ruff-linted-D7FF64?style=flat-square)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/license-MIT-22C55E?style=flat-square)](LICENSE)

**English** · [Русский](README.ru.md)

</div>

---

<table>
  <tr>
    <td><strong>⚡ <a href="#quick-start">60-Second Start</a></strong><br/>One <code>.env</code>, one <code>uv run</code> — zero boilerplate</td>
    <td><strong>🧩 <a href="#architecture">FastAPI-Style Layout</a></strong><br/>Routers, services, middlewares, typed callbacks</td>
    <td><strong>💉 <a href="#why-this-template">Zero-Global DI</a></strong><br/>Inject services straight into handlers by name</td>
  </tr>
  <tr>
    <td><strong>🛡️ <a href="#built-in-guardrails">Production Guardrails</a></strong><br/>Error catcher, rate limiter, request latency logs</td>
    <td><strong>🧪 <a href="#offline-test-suite">100% Offline Tests</a></strong><br/>Full Dispatcher + FSM tests without a token</td>
    <td><strong>🐳 <a href="#docker">Slim Non-Root Docker</a></strong><br/>Multi-stage <code>uv</code> image + polling or webhook</td>
  </tr>
</table>

> **Need to send or receive files up to 2 GB via Local Bot API?**
> This template is intentionally lightweight for everyday bots. For heavy media workflows, use the companion template: **[daswer123/aiogram-2gb-bot-template](https://github.com/daswer123/aiogram-2gb-bot-template)**.

---

## Why This Template

Most Telegram bots start as a single script and turn into a wall of global variables, fragile callback strings (`"btn_confirm_3"`), and untested handlers by week two.

| Everyday pain | Typical starter script | `tg_bot_template` |
|---|---|---|
| Adding a new feature | Scroll through one giant file, hope nothing collides | Drop a router in `handlers/`, register one line |
| Sharing state / DB clients | Module-level globals that break every test | `ServiceContainer` injected via Aiogram `workflow_data` |
| Inline button payloads | Untyped magic strings & manual `.split(":")` | Strongly typed `CallbackData` models |
| Multi-step user forms | Ad-hoc dicts in memory, stuck users | Clean 3-step FSM example with `/cancel` + reply button |
| Testing a handler | Run the real bot and click Telegram manually | Offline `pytest` feeding real `Update`s through `Dispatcher` |
| Deploying to production | Root container, hand-tuned polling loop | Multi-stage `uv` non-root Docker, polling + webhook modes |

---

## Architecture

Every layer has one clear job and zero circular dependencies:

```text
tg_bot_template/
├── src/bot/
│   ├── __main__.py          # CLI entrypoint (`python -m bot` / `tg-bot`)
│   ├── app.py               # Factory: Bot, Dispatcher, middleware pipeline, polling & webhook
│   ├── config.py            # Typed pydantic-settings (.env, ADMIN_IDS, optional webhook)
│   ├── handlers/            # Feature routers (start, help, feedback FSM, echo fallback last)
│   ├── keyboards/           # Typed CallbackData + Inline/Reply keyboard builders
│   ├── middlewares/         # Outer -> inner: error guard -> latency/stats -> throttling
│   └── services/            # Business logic & ServiceContainer wired into workflow_data
├── tests/                   # Offline pytest suite (config, app, handlers, FSM, middlewares)
├── .github/workflows/ci.yml # Ruff lint + format check + pytest on every push/PR
├── Dockerfile               # Multi-stage uv build, pinned Python 3.12, non-root user
└── docker-compose.yml       # Single-command deployment
```

---

## Add a New Module in 1 Minute

Want a `/profile` feature? No framework magic — just three clean steps:

1. **Create a feature router** in `src/bot/handlers/profile.py`:

```python
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.services import BotStatsService

router = Router(name="profile")


@router.message(Command("profile"))
async def cmd_profile(message: Message, stats: BotStatsService) -> None:
    await message.answer(f"Total bot updates so far: {stats.handled_updates}")
```

2. **Include it in `src/bot/handlers/__init__.py`** (above `echo.router`, so fallback stays last):

```python
for sub_router in (
    start.router,
    help.router,
    feedback.router,
    profile.router,  # <-- your new feature
    echo.router,
):
```

3. **Run the offline suite** — `uv run pytest` — and ship. Need a database or HTTP client? Add it to `ServiceContainer` once and request it by parameter name in any handler.

---

## Everything You Expect (Yes, It's Already Wired)

No bloated plugin system, just the sharp everyday defaults:

| | | | |
|---|---|---|---|
| **Typed `.env` config** | **HTML default parse mode** | **Typed `CallbackData`** | **3-step FSM + `/cancel`** |
| **Admin ID helper** | **Auto bot command menu** | **Polling & Webhook modes** | **Graceful shutdown** |
| **Ruff lint & format** | **GitHub Actions CI** | **Multi-stage `uv` Docker** | **MIT License** |

---

## Built-In Guardrails

- **Error boundary:** Unhandled exceptions in any handler are logged with full traceback while the user gets a clean fallback reply instead of silence.
- **Anti-flood throttling:** Lightweight per-user monotonic-clock cooldown (`THROTTLE_RATE`, set `0` to disable) with automatic stale-entry pruning.
- **Latency & usage logs:** Every message and callback logs event type, user ID, and execution time in milliseconds.
- **Safe fallback ordering:** The `echo` router runs strictly last with `StateFilter(None)` so it never steals commands or active FSM input.

---

## Quick Start

### Local (`uv`)

```bash
git clone https://github.com/daswer123/tg_bot_template.git
cd tg_bot_template
cp .env.example .env   # paste your BOT_TOKEN from @BotFather

uv sync --group dev
uv run python -m bot
```

### Docker

```bash
cp .env.example .env   # paste your BOT_TOKEN
docker compose up --build -d
```

### Optional Webhook Mode

Long polling is the default — zero extra setup. When you're ready for webhooks behind a reverse proxy (Nginx / Caddy / Traefik), flip two variables in `.env`:

```env
USE_WEBHOOK=true
WEBHOOK_URL=https://bot.example.com
WEBHOOK_PATH=/webhook
WEBHOOK_SECRET=your-random-secret
WEBHOOK_PORT=8080
```

### Offline Test Suite

Every test runs locally with an in-memory Aiogram session — no network calls, no real bot token:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

---

<div align="center">

Built with Python, Aiogram 3, and `uv` · [MIT License](LICENSE)

</div>
