import random

# =====================================================================
# Правило 1. Размер семьи, стартовый бюджет, акций в начале нет
# =====================================================================

def choose_family():
    """Спрашивает число членов семьи N (целое от 3 до 7).
    При неверном вводе объясняет ошибку и спрашивает снова."""
    while True:
        text = input("Сколько человек в семье? Введите число от 3 до 7: ").strip()
        if text == "":
            print("Пустой ввод. Введите число от 3 до 7.")
            continue
        try:
            n = int(text)
        except ValueError:
            print("Нужно целое число. Попробуйте ещё раз.")
            continue
        if 3 <= n <= 7:
            return n
        print("Число должно быть от 3 до 7.")


def start_game():
    """Создаёт словарь state — всё состояние игры в одном месте.
    Остальные части игры читают и меняют этот словарь."""
    n = choose_family()
    state = {
        "N": n,                    # число членов семьи
        "start_money": 15000 * n,  # стартовый бюджет (для статистики)
        "money": 15000 * n,        # текущие деньги
        "shares": 0,               # акций в начале нет
        "price": 100,              # начальная цена акции (часть про биржу может поменять)
        "day": 1,                  # номер текущего дня
        "sell_count": 0,           # сколько раз продавали акции
        "buy_count": 0,            # сколько раз покупали акции
        "history": [],             # список: что происходило по дням
        "lost": False,             # проиграл ли игрок
        "loss_reason": "",         # причина поражения
        "unpaid": 0,               # сумма неоплаченного обязательства
    }
    print(f"Семья из {n} человек. Стартовый бюджет: {state['money']} руб. Акций: 0.")
    return state


# =====================================================================
# Правило 2. Утром одно случайное событие меняет денежный бюджет
# =====================================================================

# Название события -> на сколько рублей меняются деньги.
# Плюс — доход, минус — расход. Самый большой расход (4000)
# намного меньше минимального стартового бюджета (45 000 при N = 3),
# поэтому одно событие бюджет не обнуляет.
EVENTS = {
    "Небольшая подработка": 2000,
    "Денежный подарок от родственников": 3000,
    "Вернули долг друзья": 1000,
    "Ремонт стиральной машины": -4000,
    "Штраф за парковку": -1500,
    "Лекарства для ребёнка": -2500,
}


def sell_to_cover(state, need):
    """Предлагает продать акции, чтобы хватило денег на обязательный расход need.
    Возвращает True, если после продажи денег хватает, иначе False.
    Эту функцию можно использовать и для продуктов, и для вечерних расходов."""
    deficit = need - state["money"]          # сколько рублей не хватает
    if deficit <= 0:
        return True
    price = state["price"]
    shares_needed = (deficit + price - 1) // price   # деление с округлением вверх

    if state["shares"] < shares_needed:
        print(f"Не хватает {deficit} руб., а акций не хватит, чтобы покрыть расход.")
        return False

    print(f"Не хватает {deficit} руб. Можно продать {shares_needed} акц. по {price} руб.")
    while True:
        answer = input("Продать акции? (да/нет): ").strip().lower()
        if answer == "да":
            state["shares"] = state["shares"] - shares_needed
            state["money"] = state["money"] + shares_needed * price
            state["sell_count"] = state["sell_count"] + 1
            state["history"].append(f"День {state['day']}: продано {shares_needed} акц. для оплаты расхода")
            return True
        elif answer == "нет":
            return False
        print("Ответьте «да» или «нет».")


def morning_event(state, random_events=True):
    """Выбирает одно случайное событие и меняет деньги.
    Возвращает True, если игра продолжается, и False при поражении.
    random_events=False отключает события (нужно для проверки баланса)."""
    if not random_events:
        return True

    name = random.choice(list(EVENTS.keys()))   # все события равновероятны
    amount = EVENTS[name]

    if amount >= 0:
        state["money"] = state["money"] + amount
        print(f"Утро: {name}. +{amount} руб.")
    else:
        cost = -amount
        print(f"Утро: {name}. Расход {cost} руб.")
        if state["money"] < cost:
            if not sell_to_cover(state, cost):
                # Неоплаченный расход не вычитаем из денег, а запоминаем
                state["lost"] = True
                state["loss_reason"] = f"Не хватило денег на событие «{name}»"
                state["unpaid"] = cost
                return False
        state["money"] = state["money"] - cost

    state["history"].append(f"День {state['day']}: {name} ({amount:+} руб.)")
    print(f"Денег после события: {state['money']} руб.")
    return True


# Пример запуска только этой части (в общем блокноте эти строки не нужны)
if __name__ == "__main__":
    game = start_game()
    morning_event(game)
