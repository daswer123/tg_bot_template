from __future__ import annotations

import asyncio
import contextlib

from bot.app import run_bot


def main() -> None:
    """CLI entrypoint (`python -m bot` or `tg-bot`)."""
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run_bot())


if __name__ == "__main__":
    main()
