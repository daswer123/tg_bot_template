<div align="center">

# tg_bot_template

**Повседневный архитектурный шаблон Telegram-бота на Python / Aiogram 3 — начинай писать фичи через минуту, а не распутывать `bot.py` на 500 строк.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Aiogram 3](https://img.shields.io/badge/aiogram-3.15%2B-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://docs.aiogram.dev/)
[![uv](https://img.shields.io/badge/uv-ready-DE5FE9?style=flat-square)](https://docs.astral.sh/uv/)
[![Ruff](https://img.shields.io/badge/ruff-linted-D7FF64?style=flat-square)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/license-MIT-22C55E?style=flat-square)](LICENSE)

[English](README.md) · **Русский**

</div>

---

<table>
  <tr>
    <td><strong>⚡ <a href="#быстрый-старт">Старт за минуту</a></strong><br/>Один <code>.env</code>, один <code>uv run</code> — без лишней возни</td>
    <td><strong>🧩 <a href="#архитектура">Архитектура как в FastAPI</a></strong><br/>Роутеры, сервисы, middleware, типизированные кнопки</td>
    <td><strong>💉 <a href="#зачем-этот-шаблон">DI без глобалов</a></strong><br/>Сервисы приходят в хендлер просто по имени аргумента</td>
  </tr>
  <tr>
    <td><strong>🛡️ <a href="#встроенная-страховка">Защита из коробки</a></strong><br/>Перехват ошибок, антифлуд, логи времени ответа</td>
    <td><strong>🧪 <a href="#офлайн-тесты">100% офлайн-тесты</a></strong><br/>Проверка роутеров и FSM без токена и сети</td>
    <td><strong>🐳 <a href="#docker">Тонкий Docker без root</a></strong><br/>Multi-stage на <code>uv</code>, polling и webhook из коробки</td>
  </tr>
</table>

> **Нужно принимать или отправлять файлы до 2 ГБ через Local Bot API?**
> Этот шаблон специально сделан лёгким для обычных повседневных ботов. Для тяжёлых медиафайлов бери родственный шаблон: **[daswer123/aiogram-2gb-bot-template](https://github.com/daswer123/aiogram-2gb-bot-template)**.

---

## Зачем этот шаблон

Почти каждый бот начинается с одного файла, а через две недели превращается в ком из глобальных переменных, хрупких строк в кнопках (`"btn_confirm_3"`) и хендлеров, которые страшно трогать без ручной проверки в Telegram.

| Повседневная боль | Обычный стартовый скрипт | `tg_bot_template` |
|---|---|---|
| Добавить новую фичу | Листаешь один огромный файл и надеешься ничего не сломать | Кладёшь роутер в `handlers/`, подключаешь одной строкой |
| Передать БД или клиент в хендлер | Глобальные переменные, ломающие тесты | `ServiceContainer` через `workflow_data` в `Dispatcher` |
| Данные инлайн-кнопок | Магические строки и ручной `.split(":")` | Типизированные модели `CallbackData` |
| Многошаговые формы | Словари в памяти и зависшие пользователи | Готовый 3-шаговый FSM с `/cancel` и кнопкой отмены |
| Проверить хендлер | Запускаешь бота и тыкаешь руками в чат | Офлайн-`pytest` прогоняет реальные `Update` через `Dispatcher` |
| Выкатить на сервер | Контейнер от `root` и самописный цикл запуска | Multi-stage `uv` Docker без `root`, polling и webhook |

---

## Архитектура

У каждого слоя ровно одна задача и никаких циклических импортов:

```text
tg_bot_template/
├── src/bot/
│   ├── __main__.py          # Точка входа (`python -m bot` / `tg-bot`)
│   ├── app.py               # Фабрика: Bot, Dispatcher, цепочка middleware, polling и webhook
│   ├── config.py            # Типизированный pydantic-settings (.env, ADMIN_IDS, опция webhook)
│   ├── handlers/            # Модульные роутеры (start, help, feedback FSM, echo последним)
│   ├── keyboards/           # Типизированные CallbackData + билдеры Inline/Reply клавиатур
│   ├── middlewares/         # Снаружи внутрь: перехват ошибок -> логи/метрики -> антифлуд
│   └── services/            # Сервисный слой и ServiceContainer для DI через workflow_data
├── tests/                   # Офлайн-тесты (конфиг, сборка, хендлеры, FSM, middleware)
├── .github/workflows/ci.yml # Проверка ruff + форматирование + pytest на каждый push/PR
├── Dockerfile               # Multi-stage сборка на uv, Python 3.12, запуск без root
└── docker-compose.yml       # Запуск одной командой
```

---

## Новый модуль за 1 минуту

Нужна команда `/profile`? Никакой магии фреймворков — три понятных шага:

1. **Создай роутер** в `src/bot/handlers/profile.py`:

```python
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.services import BotStatsService

router = Router(name="profile")


@router.message(Command("profile"))
async def cmd_profile(message: Message, stats: BotStatsService) -> None:
    await message.answer(f"Всего обработано событий: {stats.handled_updates}")
```

2. **Подключи его в `src/bot/handlers/__init__.py`** (выше `echo.router`, чтобы запасной обработчик всегда оставался последним):

```python
for sub_router in (
    start.router,
    help.router,
    feedback.router,
    profile.router,  # <-- твой новый модуль
    echo.router,
):
```

3. **Прогони офлайн-тесты** — `uv run pytest` — и готово. Понадобится база данных или HTTP-клиент? Добавь его один раз в `ServiceContainer` и забирай по имени параметра в любом хендлере.

---

## Всё, к чему ты привык (да, это тоже уже настроено)

Без тяжёлых плагинов — только то, что реально нужно в каждом боте:

| | | | |
|---|---|---|---|
| **Валидация `.env`** | **HTML по умолчанию** | **Типизированные кнопки** | **3-шаговый FSM + `/cancel`** |
| **Проверка `ADMIN_IDS`** | **Меню команд в Telegram** | **Polling и Webhook** | **Мягкое завершение** |
| **Ruff линт и формат** | **GitHub Actions CI** | **Multi-stage `uv` Docker** | **Лицензия MIT** |

---

## Встроенная страховка

- **Перехват ошибок:** Необработанное исключение в хендлере уходит в лог с полным стектрейсом, а пользователь получает аккуратный ответ вместо вечного молчания.
- **Антифлуд:** Лёгкое ограничение частоты на пользователя по монотонным часам (`THROTTLE_RATE`, значение `0` отключает) с автоматической очисткой устаревших записей.
- **Логи и метрики:** Каждое сообщение и нажатие кнопки логирует тип события, ID пользователя и время обработки в миллисекундах.
- **Безопасный порядок роутеров:** Запасной `echo` стоит последним и слушает только `StateFilter(None)`, поэтому никогда не перебивает команды и активный FSM.

---

## Быстрый старт

### Локально (`uv`)

```bash
git clone https://github.com/daswer123/tg_bot_template.git
cd tg_bot_template
cp .env.example .env   # вставь BOT_TOKEN от @BotFather

uv sync --group dev
uv run python -m bot
```

### Docker

```bash
cp .env.example .env   # вставь BOT_TOKEN
docker compose up --build -d
```

### Опциональный режим Webhook

По умолчанию бот работает через long polling — никаких дополнительных настроек. Когда решишь перевести его на webhook за обратным прокси (Nginx / Caddy / Traefik), просто заполни поля в `.env`:

```env
USE_WEBHOOK=true
WEBHOOK_URL=https://bot.example.com
WEBHOOK_PATH=/webhook
WEBHOOK_SECRET=your-random-secret
WEBHOOK_PORT=8080
```

### Офлайн-тесты

Все тесты работают локально через подменённую сессию Aiogram — без сети и без реального токена:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

---

<div align="center">

Сделано на Python, Aiogram 3 и `uv` · [Лицензия MIT](LICENSE)

</div>
