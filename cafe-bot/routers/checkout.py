from uuid import uuid4

from aiogram import F, Router
from aiogram.filters import Command, or_f
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db import Database
from keyboards import (
    ORDER,
    OrderButton,
    confirm_keyboard,
    dishes_keyboard,
    home_keyboard,
    quantity_keyboard,
)
from states import Checkout
from views import format_cart

router = Router(name="checkout")
MAX_QUANTITY = 9


async def current_screen(state: FSMContext, query: CallbackQuery, button: OrderButton):
    data = await state.get_data()
    # У каждого шага свой ключ, поэтому кнопки из старых сообщений не срабатывают.
    if not isinstance(query.message, Message) or button.screen != data.get("screen_id"):
        await query.answer("Эта кнопка устарела. Используйте текущее сообщение.", show_alert=True)
        return None
    return data


async def show_dish_picker(message: Message, state: FSMContext, db: Database, items, edit=False):
    menu = await db.menu()
    if not menu and not items:
        await state.clear()
        await message.answer("Пока в меню нет блюд.")
        return

    screen_id = uuid4().hex
    text = "Выберите блюдо\n\n" + format_cart(items)
    keyboard = dishes_keyboard(menu, screen_id, bool(items))
    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)
    await state.update_data(items=items, screen_id=screen_id)
    await state.set_state(Checkout.dishes)


@router.message(or_f(Command("order"), F.text == ORDER))
async def start_order(message: Message, state: FSMContext, db: Database):
    if await state.get_state() is not None:
        await message.answer("Заказ уже оформляется. Чтобы начать заново, нажмите «Отменить».")
        return
    await state.set_data({"checkout_id": uuid4().hex})
    await show_dish_picker(message, state, db, [])


@router.callback_query(Checkout.dishes, OrderButton.filter(F.action == "dish"))
async def choose_dish(query: CallbackQuery, callback_data: OrderButton, state: FSMContext, db: Database):
    data = await current_screen(state, query, callback_data)
    if data is None:
        return

    dish = next((dict(row) for row in await db.menu() if row["id"] == callback_data.value), None)
    if dish is None:
        await query.answer("Блюдо больше недоступно.", show_alert=True)
        await show_dish_picker(query.message, state, db, data["items"], edit=True)
        return

    # При повторном выборе считаем порции вместе с теми, что уже в корзине.
    existing = next((item for item in data["items"] if item["id"] == dish["id"]), None)
    maximum = MAX_QUANTITY - existing["quantity"] if existing else MAX_QUANTITY
    if maximum == 0:
        await query.answer("В корзине уже 9 порций этого блюда.", show_alert=True)
        return

    screen_id = uuid4().hex
    await query.answer()
    await query.message.edit_text(
        f"{dish['name']}\nСколько порций добавить?",
        reply_markup=quantity_keyboard(screen_id, maximum),
    )
    await state.update_data(dish=dish, maximum=maximum, screen_id=screen_id)
    await state.set_state(Checkout.quantity)


@router.callback_query(Checkout.quantity, OrderButton.filter(F.action == "quantity"))
async def choose_quantity(query: CallbackQuery, callback_data: OrderButton, state: FSMContext, db: Database):
    data = await current_screen(state, query, callback_data)
    if data is None:
        return
    quantity = callback_data.value
    if not 1 <= quantity <= data["maximum"]:
        await query.answer("Выберите количество из доступных вариантов.", show_alert=True)
        return

    items = [item.copy() for item in data["items"]]
    dish = data["dish"]
    existing = next((item for item in items if item["id"] == dish["id"]), None)
    if existing is None:
        items.append({**dish, "quantity": quantity})
    else:
        existing["quantity"] += quantity
    await query.answer()
    await show_dish_picker(query.message, state, db, items, edit=True)


@router.callback_query(Checkout.quantity, OrderButton.filter(F.action == "back"))
async def back_to_dishes(query: CallbackQuery, callback_data: OrderButton, state: FSMContext, db: Database):
    data = await current_screen(state, query, callback_data)
    if data is not None:
        await query.answer()
        await show_dish_picker(query.message, state, db, data["items"], edit=True)


@router.callback_query(Checkout.dishes, OrderButton.filter(F.action == "finish"))
async def request_name(query: CallbackQuery, callback_data: OrderButton, state: FSMContext):
    data = await current_screen(state, query, callback_data)
    if data is None:
        return
    if not data["items"]:
        await query.answer("Сначала добавьте блюдо.", show_alert=True)
        return

    await query.answer()
    await query.message.edit_text(
        format_cart(data["items"]) + "\n\nНапишите имя, на которое оформить самовывоз."
    )
    await state.set_state(Checkout.name)


@router.message(Checkout.name, F.text, ~F.text.startswith("/"))
async def receive_name(message: Message, state: FSMContext):
    name = " ".join(message.text.split())
    if not (1 <= len(name) <= 40 and any(letter.isalpha() for letter in name)):
        await message.answer("Введите имя длиной до 40 символов. В имени должна быть хотя бы одна буква.")
        return

    data = await state.get_data()
    screen_id = uuid4().hex
    await message.answer(
        f"Самовывоз на имя {name}\n\n"
        f"{format_cart(data['items'])}\n\nОплата при получении.",
        reply_markup=confirm_keyboard(screen_id),
    )
    await state.update_data(name=name, screen_id=screen_id)
    await state.set_state(Checkout.confirm)


@router.message(Checkout.name)
async def ask_for_text(message: Message):
    await message.answer("Отправьте имя обычным текстом или нажмите «Отменить».")


@router.callback_query(Checkout.confirm, OrderButton.filter(F.action == "confirm"))
async def confirm_order(query: CallbackQuery, callback_data: OrderButton, state: FSMContext, db: Database):
    data = await current_screen(state, query, callback_data)
    if data is None:
        return

    order_id = await db.place_order(
        data["checkout_id"], query.from_user.id, data["name"], data["items"]
    )
    await state.clear()
    await query.answer()
    await query.message.edit_text(
        f"Заказ №{order_id} принят. Статус можно проверить в разделе «Мои заказы»."
        f"\n\n{format_cart(data['items'])}"
    )


@router.callback_query(OrderButton.filter())
async def expired_button(query: CallbackQuery):
    await query.answer("Эта кнопка устарела. Откройте «Сделать заказ».", show_alert=True)


@router.message()
async def unknown_message(message: Message, state: FSMContext):
    if await state.get_state() is not None:
        await message.answer("Для продолжения нажмите кнопку под сообщением об оформлении.")
        return
    await message.answer("Выберите действие в меню или отправьте /start.", reply_markup=home_keyboard)
