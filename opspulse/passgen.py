"""Генератор паролей: строгие случайные и произносимые.

Случайность — из модуля ``secrets`` (криптостойкий источник),
а «произносимые» пароли собираются из слогов, чтобы их можно
было продиктовать по телефону, не орёт при этом секретарь.
"""
from __future__ import annotations

import secrets
import string

LOWER = string.ascii_lowercase
UPPER = string.ascii_uppercase
DIGITS = string.digits
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/"
AMBIGUOUS = set("0O1lI|'\"`~;,")

CONSONANTS = "бвгджзклмнпрстфхцчш"
VOWELS = "аеиоуэыя"


def _filter(alphabet: str, no_ambiguous: bool) -> str:
    if not no_ambiguous:
        return alphabet
    return "".join(ch for ch in alphabet if ch not in AMBIGUOUS)


def _syllable() -> str:
    syllable = secrets.choice(CONSONANTS) + secrets.choice(VOWELS)
    if secrets.randbelow(100) < 45:  # 45% слогов получают хвостовую согласную
        syllable += secrets.choice(CONSONANTS)
    return syllable


def _pronounceable(length: int = 12) -> str:
    word = ""
    while len(word) < length:
        word += _syllable()
    return word[:length].capitalize()


def generate(
    length: int = 16,
    count: int = 1,
    *,
    symbols: bool = True,
    digits: bool = True,
    no_ambiguous: bool = False,
    pronounceable: bool = False,
) -> list:
    """Сгенерировать ``count`` паролей длиной ``length`` символов.

    В «строгом» режиме гарантируется хотя бы один символ каждого
    выбранного класса (строчные, заглавные, цифры, символы).
    """
    if length < 4:
        raise ValueError("Минимальная длина пароля — 4 символа")
    if count < 1:
        raise ValueError("Количество паролей должно быть положительным")
    if pronounceable:
        return [_pronounceable(max(length, 8)) for _ in range(count)]

    classes = [LOWER, UPPER]
    if digits:
        classes.append(DIGITS)
    if symbols:
        classes.append(SYMBOLS)
    classes = [_filter(alphabet, no_ambiguous) for alphabet in classes]
    if length < len(classes):
        raise ValueError("Длина пароля меньше количества классов символов")
    alphabet = "".join(classes)

    rng = secrets.SystemRandom()
    passwords = []
    for _ in range(count):
        chars = [rng.choice(cls) for cls in classes]
        chars += [rng.choice(alphabet) for _ in range(length - len(chars))]
        rng.shuffle(chars)
        passwords.append("".join(chars))
    return passwords
