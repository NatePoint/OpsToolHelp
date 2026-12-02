"""«Симулятор взлома» — учебная терминальная игра для скучающих дежурных.

Три этапа: PIN-терминал, брандмауэр с ключами и расшифровка ROT13.
Ни один реальный хост при этом не взламывается. Клянёмся.
"""
from __future__ import annotations

import codecs
import random
import time

from . import art, term

WORDS = ["open", "root", "access", "kernel", "packet", "socket", "buffer", "matrix"]


class GameInterrupted(Exception):
    """Игра прервана пользователем (Ctrl+C / EOF)."""


def _sleep_log(message: str, delay: float = 0.3) -> None:
    stamp = time.strftime("%H:%M:%S")
    print(term.dim(f"[{stamp}] {message}"))
    time.sleep(delay)


def _ask(prompt: str) -> str:
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        raise GameInterrupted()


def stage_pin(attempts: int = 6) -> int:
    """Этап 1. Угадать 4-значный PIN терминала."""
    print()
    print(term.bold("Этап 1/3 · Терминал с PIN-кодом"))
    _sleep_log("Сканирую последовательные порты... найден /dev/ttyS0")
    _sleep_log("На нём висит терминал с 4-значным PIN-кодом")
    print(term.yellow(f"  У вас {attempts} попыток. Подсказываю «больше» или «меньше»."))
    secret = random.randint(0, 9999)
    for attempt in range(1, attempts + 1):
        raw = _ask(f"  PIN [{attempt}/{attempts}]: ").strip()
        if not raw.isdigit() or len(raw) != 4:
            print(term.dim("  Нужно ровно 4 цифры. Попытка засчитана."))
            continue
        guess = int(raw)
        if guess == secret:
            print(term.green(f"  ✓ PIN {raw} принят. Замок щёлкнул!"))
            return attempts - attempt + 1
        hint = "больше" if guess < secret else "меньше"
        print(term.dim(f"  Отказано. Искомый код {hint}."))
    print(term.red(f"  Терминал заблокировался. Код был {secret:04d}."))
    return 0


def stage_firewall(attempts: int = 2) -> int:
    """Этап 2. Найти правильный ключ среди четырёх."""
    print()
    print(term.bold("Этап 2/3 · Брандмауэр «Цербер-3000»"))
    _sleep_log("Обнаружен брандмауэр с четырьмя ключами доступа")
    _sleep_log("Принимает только один. Остальные — вызов дежурной группы")
    correct = f"{random.randint(0, 0xFFFF):04X}"
    candidates = {correct}
    while len(candidates) < 4:
        candidates.add(f"{random.randint(0, 0xFFFF):04X}")
    candidates = list(candidates)
    random.shuffle(candidates)
    print("  Кандидаты: " + term.cyan(" · ".join(candidates)))
    print(term.yellow(f"  Попыток: {attempts}. Ключ — 4 символа, не спешите."))
    for attempt in range(1, attempts + 1):
        raw = _ask(f"  Ключ [{attempt}/{attempts}]: ").strip().upper()
        if raw == correct:
            print(term.green("  ✓ Брандмауэр обходит нас. Проход свободен!"))
            return attempts - attempt + 1
        print(term.red("  Ключ отклонён. Сигнализация мигает где-то там."))
    print(term.red(f"  Вторжение зафиксировано. Правильный ключ был {correct}."))
    return 0


def stage_decrypt(attempts: int = 3) -> int:
    """Этап 3. Расшифровать слово, зашифрованное ROT13."""
    print()
    print(term.bold("Этап 3/3 · Зашифрованный пароль рута"))
    _sleep_log("Извлечён файл /etc/shadow.enc")
    _sleep_log("Шифр прост: ROT13 — каждая буква сдвинута на 13 позиций")
    word = random.choice(WORDS)
    cipher = codecs.encode(word, "rot13")
    print(term.yellow(f"  Расшифруйте и введите слово: {term.cyan(cipher)}"))
    print(term.dim("  Подсказка: это что-то системное."))
    for attempt in range(1, attempts + 1):
        raw = _ask(f"  Ответ [{attempt}/{attempts}]: ").strip().lower()
        if raw == word:
            print(term.green("  ✓ Пароль распознан. Root-доступ получен!"))
            return attempts - attempt + 1
        print(term.red("  Неверно. Процесс-хранитель неодобрительно хихикает."))
    print(term.red(f"  Загадка осталась загадкой. Это было слово «{word}»."))
    return 0


def _rank(total: int) -> str:
    if total >= 80:
        return term.green("Легенда социальной инженерии. Вам уже звонит HR.")
    if total >= 45:
        return term.cyan("Крепкий сисадмин. Собеседование пройдено.")
    if total >= 20:
        return term.yellow("Стажёр с потенциалом. Прод пока не трогайте.")
    return term.red("Вас уже сменили на другую смену. Учитайте уроки.")


def play() -> None:
    """Полный прогон симулятора."""
    print(art.banner())
    print(term.bold("  СИМУЛЯТОР ВЗЛОМА · учебный режим"))
    print(term.dim("  Ни один реальный хост не взламывается. Логи фиктивны."))
    try:
        _sleep_log("Подключаюсь к сети... адрес скрыт, следов не оставляем")
        _sleep_log("Маскирую отпечаток... готово")
        score_pin = stage_pin()
        score_firewall = stage_firewall()
        score_crypto = stage_decrypt()
    except GameInterrupted:
        print(term.yellow("\n  Сессия прервана. Логи уничтожены, следов не осталось."))
        return

    total = score_pin * 10 + score_firewall * 15 + score_crypto * 10
    print()
    print(term.dim("─" * 62))
    print(f"  Очки: {term.bold(str(total))} "
          f"(PIN: {score_pin * 10}, брандмауэр: {score_firewall * 15}, шифр: {score_crypto * 10})")
    print(f"  Ранг: {_rank(total)}")
