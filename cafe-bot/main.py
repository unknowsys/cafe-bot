import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import BotCommand
from aiogram.utils.token import TokenValidationError
from dotenv import load_dotenv

from db import BASE_DIR, Database
from routers import checkout, common, staff


def build_dispatcher(db: Database, admin_id: int | None):
    # Изоляция FSM обрабатывает быстрые повторные нажатия одного пользователя по очереди.
    dp = Dispatcher(events_isolation=SimpleEventIsolation(), db=db, admin_id=admin_id)
    dp.message.filter(F.chat.type == "private", F.from_user)
    dp.callback_query.filter(F.message.chat.type == "private")
    dp.include_routers(common.router, staff.router, checkout.router)
    return dp


def read_admin_id():
    value = os.getenv("ADMIN_ID", "").strip()
    if not value:
        return None
    if not (value.isascii() and value.isdecimal() and len(value) <= 19 and int(value) > 0):
        raise SystemExit("ADMIN_ID должен содержать положительный числовой Telegram ID.")
    return int(value)


async def main():
    load_dotenv(BASE_DIR / ".env")
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("Укажите BOT_TOKEN в файле .env.")
    try:
        bot = Bot(token=token)
    except TokenValidationError:
        raise SystemExit("Проверьте BOT_TOKEN в файле .env.") from None

    async with bot:
        db = Database()
        await db.initialize()
        dispatcher = build_dispatcher(db, read_admin_id())
        await bot.set_my_commands([
            BotCommand(command="start", description="Открыть главное меню"),
            BotCommand(command="menu", description="Посмотреть блюда"),
            BotCommand(command="order", description="Сделать заказ"),
            BotCommand(command="orders", description="Мои заказы"),
            BotCommand(command="cancel", description="Отменить оформление"),
        ])
        await dispatcher.start_polling(bot, close_bot_session=False)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
