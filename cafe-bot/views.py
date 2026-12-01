STATUS = {"new": "Принят", "ready": "Готов к выдаче", "issued": "Выдан"}


def format_menu(dishes):
    categories = {}
    for dish in dishes:
        line = f"• {dish['name']} — {dish['price']} ₽"
        categories.setdefault(dish["category"], []).append(line)
    return "\n\n".join(
        "\n".join([category, *items]) for category, items in categories.items()
    )


def format_cart(items):
    if not items:
        return "Корзина пока пуста."

    total = 0
    lines = []
    for item in items:
        subtotal = item["price"] * item["quantity"]
        total += subtotal
        lines.append(f"• {item['name']} × {item['quantity']} — {subtotal} ₽")
    lines.append(f"Итого {total} ₽")
    return "\n".join(lines)
