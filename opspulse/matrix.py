"""Пасхалка: добро пожаловать в Матрицу.

Короткий зелёный дождь из глифов — чтобы дежурная смена
не казалась вечной.
"""
from __future__ import annotations

import random
import time

from . import term

GLYPHS = "アイウエオカキクケコサシスセソタチツテトナニヌネノ0123456789:・.=*+-"


def rain(rows: int = 26, cols: int = 60, speed: float = 0.06) -> None:
    """Напечатать «дождь» — терминал прокрутится сам."""
    try:
        for _ in range(rows):
            line = "".join(random.choice(GLYPHS) for _ in range(cols))
            print(term.green(line) if random.random() > 0.3 else term.dim(line))
            time.sleep(speed)
    except KeyboardInterrupt:
        pass


def run() -> None:
    print()
    print(term.green("  Просыпайся, Нео..."))
    time.sleep(0.4)
    rain()
    print()
    print(term.bold(term.green("  Матрица отпущена. Как насчёт кофе?")))
