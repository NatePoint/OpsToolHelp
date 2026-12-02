"""Терминальные помощники: цвета, ASCII-бары, оформление."""
from __future__ import annotations

import os
import sys


def _color_enabled() -> bool:
    """Цвета включаем только для настоящего терминала."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    try:
        return bool(sys.stdout.isatty())
    except Exception:  # pragma: no cover
        return False


ENABLED = _color_enabled()


def _wrap(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if ENABLED else str(text)


def bold(text) -> str:
    return _wrap("1", text)


def dim(text) -> str:
    return _wrap("2", text)


def red(text) -> str:
    return _wrap("31", text)


def green(text) -> str:
    return _wrap("32", text)


def yellow(text) -> str:
    return _wrap("33", text)


def blue(text) -> str:
    return _wrap("34", text)


def magenta(text) -> str:
    return _wrap("35", text)


def cyan(text) -> str:
    return _wrap("36", text)


def status_color(percent: float):
    """Цвет метрики: зелёный < 60, жёлтый < 85, красный дальше."""
    if percent >= 85:
        return red
    if percent >= 60:
        return yellow
    return green


def bar(percent: float, width: int = 30, fill: str = "█", empty: str = "░") -> str:
    """ASCII-бар прогресса с цветовой индикацией."""
    percent = max(0.0, min(100.0, float(percent)))
    filled = int(round(width * percent / 100))
    color = status_color(percent)
    return color(fill * filled) + dim(empty * (width - filled))


def pulse(width: int = 60) -> str:
    """Линия ЭКГ — потому что система должна быть жива."""
    wave = "┈┈╱╲┈╱╲┈┈╱╲╱╲┈┈╱╲┈┈┈┈"
    return dim((wave * (width // len(wave) + 1))[:width])


def clear_screen() -> None:
    """Очистка экрана для режима наблюдения."""
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()
