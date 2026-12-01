from aiogram import F, Router
from aiogram.filters import Command, CommandStart, or_f
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from db import Database
from keyboards import CANCEL, HISTORY, MENU, home_keyboard
from views import STATUS, format_menu

router = Router(name="common")


@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Добро пожаловать в кафе-пиццерию! Выберите блюда на самовывоз. "
        "Оплата при получении.",
        reply_markup=home_keyboard,
    )


@router.message(or_f(Command("menu"), F.text == MENU))
async def show_menu(message: Message, db: Database):
    dishes = await db.menu()
    if not dishes:
        await message.answer("Пока в меню нет блюд.")
        return
    await message.answer(format_menu(dishes))


@router.message(or_f(Command("orders"), F.text == HISTORY))
async def show_orders(message: Message, db: Database):
    orders = await db.customer_orders(message.from_user.id)
    if not orders:
        await message.answer("У вас пока нет заказов.")
        return
    lines = [
        f"№{order['id']} · {order['total']} ₽ · {STATUS[order['status']]}"
        for order in orders
    ]
    await message.answer("Ваши последние заказы\n\n" + "\n".join(lines))


@router.message(or_f(Command("cancel"), F.text == CANCEL))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("У вас нет заказа в процессе оформления.")
        return
    await state.clear()
    await message.answer("Оформление отменено. Чтобы начать заново, нажмите «Сделать заказ».")
