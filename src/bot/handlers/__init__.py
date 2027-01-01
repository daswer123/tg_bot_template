from aiogram import Router

from bot.handlers import echo, feedback, help, start


def get_root_router() -> Router:
    """Assemble all feature routers in priority order.

    Keep fallback routers (like `echo`) registered last so they never
    shadow explicit commands or active FSM states.
    """
    root = Router(name="root")
    for sub_router in (
        start.router,
        help.router,
        feedback.router,
        echo.router,
    ):
        # Detach if previously bound to an earlier Dispatcher (e.g. across tests)
        sub_router._parent_router = None
        root.include_router(sub_router)
    return root
