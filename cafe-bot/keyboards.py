from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

MENU = "🍽 Меню"
ORDER = "🛒 Сделать заказ"
HISTORY = "🧾 Мои заказы"
CANCEL = "✖ Отменить"

home_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text=MENU), KeyboardButton(text=ORDER)],
        [KeyboardButton(text=HISTORY), KeyboardButton(text=CANCEL)],
    ],
    resize_keyboard=True,
)


class OrderButton(CallbackData, prefix="order"):
    screen: str
    action: str
    value: int = 0


def dishes_keyboard(menu, screen_id, has_items):
    builder = InlineKeyboardBuilder()
    for dish in menu:
        builder.button(
            text=f"{dish['name']} · {dish['price']} ₽",
            callback_data=OrderButton(screen=screen_id, action="dish", value=dish["id"]),
        )
    if has_items:
        builder.button(
            text="Оформить самовывоз",
            callback_data=OrderButton(screen=screen_id, action="finish"),
        )
    return builder.adjust(1).as_markup()


def quantity_keyboard(screen_id, maximum):
    builder = InlineKeyboardBuilder()
    for quantity in range(1, maximum + 1):
        builder.button(
            text=str(quantity),
            callback_data=OrderButton(screen=screen_id, action="quantity", value=quantity),
        )
    builder.adjust(3)
    builder.row(
        InlineKeyboardButton(
            text="К списку блюд",
            callback_data=OrderButton(screen=screen_id, action="back").pack(),
        )
    )
    return builder.as_markup()


def confirm_keyboard(screen_id):
    builder = InlineKeyboardBuilder()
    builder.button(
        text="Подтвердить заказ",
        callback_data=OrderButton(screen=screen_id, action="confirm"),
    )
    return builder.as_markup()
