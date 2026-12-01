from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from db import Database
from views import STATUS

router = Router(name="staff")


@router.message(Command("id"))
async def show_id(message: Message):
    await message.answer(f"Ваш Telegram ID — {message.from_user.id}")


@router.message(Command("staff"))
async def show_queue(message: Message, db: Database, admin_id: int | None):
    if message.from_user.id != admin_id:
        await message.answer("Команда доступна сотруднику кафе.")
        return

    orders = await db.active_orders()
    if not orders:
        await message.answer("Активных заказов пока нет.")
        return

    cards = [
        f"№{order['id']} · {order['pickup_name']} · {STATUS[order['status']]}\n"
        f"{order['items']}\nСумма {order['total']} ₽"
        for order in orders
    ]
    await message.answer(
        "Первые 10 активных заказов\n\n" + "\n\n".join(cards)
        + "\n\n/ready НОМЕР — готов к выдаче\n/issued НОМЕР — выдан"
    )


@router.message(Command("ready", "issued"))
async def update_status(
    message: Message, command: CommandObject, db: Database, admin_id: int | None
):
    if message.from_user.id != admin_id:
        await message.answer("Команда доступна сотруднику кафе.")
        return

    number = command.args or ""
    if not (number.isascii() and number.isdecimal() and 1 <= len(number) <= 18):
        await message.answer(f"Введите номер заказа, например /{command.command} 1.")
        return

    order_id = int(number)
    current, new = ("new", "ready") if command.command == "ready" else ("ready", "issued")
    if await db.change_status(order_id, current, new):
        await message.answer(f"Заказ №{order_id} · {STATUS[new]}")
    else:
        await message.answer("Проверьте номер и текущий статус заказа в /staff.")
