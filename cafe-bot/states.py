from aiogram.fsm.state import State, StatesGroup

# Для каждого шага оформления бот принимает свой тип ввода.
class Checkout(StatesGroup):
    dishes = State()
    quantity = State()
    name = State()
    confirm = State()
