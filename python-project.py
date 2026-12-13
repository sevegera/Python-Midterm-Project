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
        elif not text.isdigit():
            print("Нужно целое положительное число. Попробуйте ещё раз.")
        else:
            try:
                n = int(text)
            except ValueError:
                print("Нужно целое положительное число. Попробуйте ещё раз.")
                continue
            if 3 <= n <= 7:
                return n
            print("Число должно быть от 3 до 7.")


def new_state(n, save_statistics=True, *, announce=print, ask_sale=None):
    """Создаёт словарь state — всё состояние игры в одном месте.
    Остальные части игры читают и меняют этот словарь."""
    return {
        "N": n,                    # число членов семьи
        "start_money": 15000 * n,  # стартовый бюджет (для статистики)
        "money": 15000 * n,        # текущие деньги
        "shares": 0,               # акций в начале нет
        "price": 100,              # начальная цена акции
        "day": 1,                  # номер текущего дня
        "days_completed": 0,       # сколько дней прожито полностью
        "food_spent": 0,           # потрачено на продукты
        "food_skips": 0,           # сколько дней подряд пропущена покупка еды
        "bills_paid": 0,           # оплачено обязательных расходов
        "sell_count": 0,           # сколько раз продавали акции
        "buy_count": 0,            # сколько раз покупали акции
        "history": [],             # список: что происходило по дням
        "save_statistics": save_statistics,  # писать ли отчёт партии в файл
        "announce": announce,             # куда выводить сообщения игры
        "ask_sale": ask_sale,              # как получить ответ о продаже для оплаты
        "lost": False,             # проиграл ли игрок
        "loss_reason": "",         # причина поражения
        "unpaid": 0,               # сумма неоплаченного обязательства
    }


def start_game():
    """Спрашивает размер семьи и создаёт состояние игры."""
    n = choose_family()
    state = new_state(n)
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
    if deficit <= 0:                         # денег и так хватает — продавать не нужно
        return True
    price = state["price"]
    shares_needed = (deficit + price - 1) // price   # деление с округлением вверх

    announce = state["announce"]
    if state["shares"] < shares_needed:
        announce(f"Не хватает {deficit} руб., а акций не хватит, чтобы покрыть расход.")
        return False

    announce(f"Не хватает {deficit} руб. Можно продать {shares_needed} акц. по {price} руб.")
    ask_sale = state["ask_sale"] or input
    while True:
        answer = ask_sale("Продать акции? (да/нет): ").strip().lower()
        if answer == "да":
            state["shares"] = state["shares"] - shares_needed
            state["money"] = state["money"] + shares_needed * price
            state["sell_count"] = state["sell_count"] + 1
            state["history"].append(f"День {state['day']}: продано {shares_needed} акц. для оплаты расхода")
            return True
        elif answer == "нет":
            return False
        announce("Ответьте «да» или «нет».")


def morning_event(state, random_events=True):
    """Выбирает одно случайное событие и меняет деньги.
    Возвращает True, если игра продолжается, и False при поражении.
    random_events=False отключает события (нужно для проверки баланса)."""
    if not random_events:
        return True

    name = random.choice(list(EVENTS))   # все события равновероятны
    return apply_morning_event(state, name)


def apply_morning_event(state, name):
    announce = state["announce"]
    amount = EVENTS[name]

    if amount >= 0:
        state["money"] = state["money"] + amount # увеличиваем деньги на доход
        announce(f"Утро: {name}. +{amount} руб.")
    else:
        cost = -amount
        announce(f"Утро: {name}. Расход {cost} руб.")
        if not pay_expense(state, cost, f"Не оплачено событие «{name}»"):
            return False

    state["history"].append(f"День {state['day']}: {name} ({amount:+} руб.)") # добавляем событие в историю
    announce(f"Денег после события: {state['money']} руб.")
    return True # игра продолжается


def pay_expense(state, amount, loss_reason, required=True):
    # Если денег мало, sell_to_cover предлагает продать акции по текущей цене.
    if not sell_to_cover(state, amount):
        if not required:
            return False
        state["lost"] = True
        state["loss_reason"] = loss_reason
        # Платёж не состоялся. Для отчёта сохраняем всю сумму счёта.
        state["unpaid"] = amount
        finish_game(state, loss_reason)
        return False

    state["money"] -= amount
    return True

# =====================================================================
# Правило 3. Покупка продуктов в начале дня
# =====================================================================

def buy_food(state, required=True):
    cost = 300 * state['N']
    if not pay_expense(state, cost, 'Не оплачены продукты', required=required):
        return False
    state["food_spent"] += cost
    state["food_skips"] = 0
    state["history"].append(f"День {state['day']}: продукты — {cost} руб.")
    state["announce"](f"Куплены продукты на {cost} руб.")
    return True

def food_choice(state, ask_food=None):
    cost = 300 * state["N"]
    if state['food_skips'] >= 3:
        print(f'Вы пропустили покупку еды три дня подряд, чтобы не умереть с голода вам нужно потратить на покупку еды {cost} рублей')
        return buy_food(state)

    ask_food = ask_food or input
    while True:
        answer = ask_food(f'Купить продукты за {cost} рублей? (да/нет): ').strip().lower()
        if answer == 'да':
            if buy_food(state, required=False):
                return True
            print("Покупка не состоялась. Сегодня её ещё можно пропустить.")

        elif answer == 'нет':
            state['food_skips'] += 1
            state["history"].append(f"День {state['day']}: покупка продуктов пропущена {state['food_skips']} раз")
            return True

        else:
            print('Введите "да" или "нет"')

# =====================================================================
# Правило 4. Операции с акциями
# =====================================================================

def next_share_price(price, rng):
    return max(1, price + rng.randint(-9, 10))


def share_price_change(state, rng=random):
    if state['day'] > 1:
        state['price'] = next_share_price(state['price'], rng)
    print(f"День {state['day']}. Цена акции: {state['price']} рублей")


def share_recieve_quantity():
    # Спрашивает количество акций, пока не введут целое положительное число
    while True:
        quant_from_player = input('Количество акций: ').strip()
        try:
            quantity = int(quant_from_player)
        except ValueError:
            quantity = 0
        if quantity > 0:
            return quantity
        print("Введите целое положительное количество акций")

def buy_shares(state, quantity):
    amount = quantity * state["price"]
    if amount > state["money"]:
        return False
    state["money"] -= amount
    state["shares"] += quantity
    state["buy_count"] += 1
    return True


def trade_stocks(state):
    # Список содержит только успешные биржевые сделки текущего дня.
    daily_trades = []
    price = state['price']
    while len(daily_trades) < 10:
        print(f"Цена: {price} руб. Деньги: {state['money']} рублей. "
              f"Акции: {state['shares']} шт. Сделки: {len(daily_trades)}/10")
        action = input('Чтобы совершить действие введите соответствующее число: 1 - купить, 2 - продать, 3 - закончить торги: ').strip()
        if action == '3':
            break
        if action not in ('1', '2'):
            print('Выберите 1, 2 или 3')
            continue

        quantity = share_recieve_quantity()
        amount = quantity * price
        if action == '1':
            if not buy_shares(state, quantity):
                print('Недостаточно средств, операция отклонена')
                continue
            operation = 'куплено'
        else:
            if quantity > state['shares']:
                print('Недостаточно акций, операция отклонена')
                continue
            state['money'] += amount
            state['shares'] -= quantity
            state['sell_count'] += 1
            operation = 'продано'

        daily_trades.append(f"День {state['day']}: {operation} {quantity} акц. по {price} руб.")
        print(f'{operation.capitalize()} {quantity} акций на сумму {amount} рублей')

    state['history'].extend(daily_trades)
    if len(daily_trades) == 10:
        print('Лимит сделок на сегодня исчерпан')


# =====================================================================
# Правило 5. Обязательные расходы в конце дня
# =====================================================================

def pay_daily_expenses(state):
    # Транспорт и связь оплачиваем за каждого члена семьи, интернет — один раз за семью.
    expenses = {
        "Транспорт": 100 * state["N"],
        "Мобильная связь": 20 * state["N"],
        "Домашний интернет": 30,
    }
    total = 0
    announce = state["announce"]
    # items() даёт название и сумму каждой статьи. Для трёх человек итог равен 300 + 60 + 30 = 390 руб.
    for name, amount in expenses.items():
        announce(f"{name}: {amount} руб.")
        total += amount

    announce(f"К оплате за день: {total} руб.")
    # Передаём все три расхода одним платежом, чтобы при нехватке денег ничего не списалось частично.
    if not pay_expense(state, total, "Не оплачены обязательные расходы за день"):
        return False
    # bills_paid накапливает сумму оплаченных счетов за всю партию, а history хранит записи по дням.
    state["bills_paid"] += total
    state["history"].append(f"День {state['day']}: обязательные расходы — {total} руб.")
    return True

# =====================================================================
# Правило 6. Итог дня и завершение игры
# =====================================================================

def end_day(state):
    if not pay_daily_expenses(state):
        # При поражении pay_expense уже сохранила статистику. False останавливает игровой цикл.
        return False

    # День засчитывается только после полной оплаты вечерних расходов.
    state["days_completed"] += 1
    # Акции входят в капитал по сегодняшней цене. Потратить их стоимость можно только после продажи.
    capital = state["money"] + state["shares"] * state["price"]
    print(f"Итог дня {state['day']}. Деньги: {state['money']} руб. "
          f"Акции: {state['shares']} шт. по {state['price']} руб. Капитал: {capital} руб.")
    if state["days_completed"] == 30:
        # После тридцатого оплаченного дня сразу подводим итоги.
        finish_game(state, "Прожиты все 30 дней")
        return False

    # При ошибке ввода повторяется только вопрос: вечерние расходы уже оплачены.
    while True:
        answer = input("Перейти к следующему дню? (да/нет): ").strip().lower()
        if answer == "да":
            # day указывает номер наступающего дня, days_completed хранит число уже прожитых.
            state["day"] += 1
            return True
        if answer == "нет":
            finish_game(state, "Добровольный выход")
            return False
        print("Ответьте «да» или «нет».")


def finish_game(state, reason):
    shares_value = state["shares"] * state["price"]
    # Для всех трёх исходов собираем один отчёт. В reason приходит причина завершения этой партии.
    statistics = {
        "Размер семьи": state["N"],
        "Начальный бюджет, руб.": state["start_money"],
        "Полностью прожито дней": state["days_completed"],
        "Причина завершения": reason,
        "Денежный остаток, руб.": state["money"],
        "Количество акций": state["shares"],
        "Цена одной акции, руб.": state["price"],
        "Стоимость всех акций, руб.": shares_value,
        "Итоговый капитал, руб.": state["money"] + shares_value,
        "Потрачено на продукты, руб.": state["food_spent"],
        "Оплачено обязательных расходов, руб.": state["bills_paid"],
        "Покупок акций": state["buy_count"],
        "Продаж акций": state["sell_count"],
    }
    if state["lost"]:
        # Показываем неоплаченный счёт отдельно. Денежный остаток отражает только совершённые операции.
        statistics["Неоплаченное обязательство, руб."] = state["unpaid"]

    lines = [f"{name}: {value}" for name, value in statistics.items()]
    state["announce"]("\nИтоги игры")
    state["announce"]("\n".join(lines))
    if not state["save_statistics"]:
        return

    # Режим "w" создаёт файл или перезаписывает прошлый отчёт.
    with open("statistics.txt", "w", encoding="utf-8") as file:
        print("\n".join(lines), file=file)
        print("\nИстория операций", file=file)
        # Сюда попадут и покупки или продажи, которые игрок успел совершить в незавершённый день.
        for entry in state["history"]:
            print(entry, file=file)

def play_game(random_events=True):
    state = start_game()

    while True:
        share_price_change(state)

        if not morning_event(state, random_events):
            break

        if not food_choice(state):
            break

        trade_stocks(state)

        if not end_day(state):
            break


# При прямом запуске файла __name__ равно "__main__", поэтому игра начинается.
if __name__ == "__main__":
    play_game()
