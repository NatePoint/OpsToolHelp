"""Анализатор логов: уровни, повторяющиеся ошибки, IP, почасовая активность.

Читает файл построчно, поэтому переживёт лог размером в пару гигабайт.
"""
from __future__ import annotations

import re
from collections import Counter

from . import term

LEVEL_PATTERN = re.compile(
    r"\b(CRITICAL|FATAL|SEVERE|ERROR|ERR|WARNING|WARN|NOTICE|INFO|DEBUG|TRACE)\b"
)
IP_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
TIMESTAMP_PATTERN = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}):")

_LEVEL_ALIASES = {
    "ERR": "ERROR",
    "FATAL": "CRITICAL",
    "SEVERE": "CRITICAL",
    "WARN": "WARNING",
    "NOTICE": "INFO",
}
_LEVEL_ORDER = ("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "TRACE")


def normalize_level(level: str) -> str:
    """WARN -> WARNING, FATAL -> CRITICAL и так далее."""
    upper = level.upper()
    return _LEVEL_ALIASES.get(upper, upper)


def analyze(path: str, top: int = 5) -> dict:
    """Прочитать лог и собрать статистику."""
    levels: Counter = Counter()
    messages: Counter = Counter()
    ips: Counter = Counter()
    hours: Counter = Counter()
    error_hours: Counter = Counter()
    total_lines = 0

    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            total_lines += 1
            match = LEVEL_PATTERN.search(line)
            level = normalize_level(match.group(1)) if match else None
            if level:
                levels[level] += 1
                message = line[match.end():].strip()[:140] or line.strip()[:140]
                messages[(level, message)] += 1
            ips.update(IP_PATTERN.findall(line))
            stamp = TIMESTAMP_PATTERN.search(line)
            if stamp:
                hour_key = f"{stamp.group(1)} {stamp.group(2)}:00"
                hours[hour_key] += 1
                if level in ("ERROR", "CRITICAL"):
                    error_hours[hour_key] += 1

    top_errors = Counter()
    for (level, message), count in messages.items():
        if level in ("ERROR", "CRITICAL", "WARNING"):
            top_errors[f"[{level}] {message}"] = count

    return {
        "total_lines": total_lines,
        "levels": dict(levels),
        "top_errors": top_errors.most_common(top),
        "top_ips": ips.most_common(top),
        "hours": sorted(hours.items()),
        "error_hours": dict(error_hours),
    }


def _level_color(level: str):
    if level in ("CRITICAL", "ERROR"):
        return term.red
    if level == "WARNING":
        return term.yellow
    return lambda text: text


def report(stats: dict, source: str, width: int = 30) -> str:
    """Собрать человекочитаемый отчёт."""
    lines = []
    add = lines.append
    add(term.bold(term.cyan(f"Анализ лога: {source}")))
    add(term.dim("─" * 62))
    add(f"  Строк обработано: {term.bold(str(stats['total_lines']))}")

    levels = stats["levels"]
    if not levels and not stats["hours"]:
        add("")
        add(term.yellow("  Не найдено ни уровней, ни таймстампов."))
        add(term.dim("  Возможно, это не лог-файл. Но кто мы такие, чтобы судить?"))
        return "\n".join(lines)

    if levels:
        add("")
        add(term.bold("  Уровни значимости:"))
        max_count = max(levels.values())
        for level in _LEVEL_ORDER:
            count = levels.get(level, 0)
            if not count:
                continue
            color = _level_color(level)
            bar_len = max(1, int(width * count / max_count))
            add(f"    {level:<9} {color('█' * bar_len)} {term.dim(str(count))}")

    if stats["top_errors"]:
        add("")
        add(term.bold("  Топ повторяющихся проблем:"))
        for message, count in stats["top_errors"]:
            add(f"    {term.bold(str(count) + '×')} {message}")

    if stats["top_ips"]:
        add("")
        add(term.bold("  Кто стучался чаще всего (IP):"))
        for ip, count in stats["top_ips"]:
            add(f"    {ip:<17} {term.dim(str(count) + ' упоминаний')}")

    if stats["hours"]:
        add("")
        add(term.bold("  Активность по часам:"))
        peak = max(count for _, count in stats["hours"])
        for hour_key, count in stats["hours"][-12:]:
            bar_len = max(1, int(24 * count / peak))
            errors = stats["error_hours"].get(hour_key, 0)
            suffix = term.red(f"  ← {errors} ошибк(и)") if errors else ""
            add(f"    {hour_key}  {term.cyan('█' * bar_len)} {term.dim(str(count))}{suffix}")

    return "\n".join(lines)
