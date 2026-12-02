"""Системный дашборд: CPU, память, диски, процессы, аптайм.

Только /proc и стандартная библиотека — работает без установки
сторонних пакетов на любом Linux.
"""
from __future__ import annotations

import os
import platform
import shutil
import socket
import time

from . import term


def read_cpu_times():
    """Суммарные счётчики CPU из /proc/stat. Возвращает (total, idle) или None."""
    try:
        with open("/proc/stat", encoding="ascii") as handle:
            first = handle.readline()
    except OSError:
        return None
    values = [int(x) for x in first.split()[1:]]
    if len(values) < 4:
        return None
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return sum(values), idle


def cpu_percent(interval: float = 0.3):
    """Загрузка CPU в процентах за интервал. None — если измерить нельзя."""
    first = read_cpu_times()
    if first is None:
        return None
    time.sleep(interval)
    second = read_cpu_times()
    if second is None:
        return None
    total_delta = second[0] - first[0]
    idle_delta = second[1] - first[1]
    if total_delta <= 0:
        return None
    return max(0.0, min(100.0, (1.0 - idle_delta / total_delta) * 100.0))


def memory_info():
    """Память из /proc/meminfo (значения в КБ) или None."""
    info = {}
    try:
        with open("/proc/meminfo", encoding="ascii") as handle:
            for line in handle:
                key, _, rest = line.partition(":")
                parts = rest.split()
                if parts:
                    info[key.strip()] = int(parts[0])
    except (OSError, ValueError):
        return None
    total = info.get("MemTotal")
    available = info.get("MemAvailable", info.get("MemFree"))
    if not total or available is None:
        return None
    used = total - available
    return {
        "total": total,
        "used": used,
        "available": available,
        "percent": used / total * 100.0,
    }


def uptime_seconds():
    """Аптайм системы в секундах (Linux) или None."""
    try:
        with open("/proc/uptime", encoding="ascii") as handle:
            return float(handle.read().split()[0])
    except (OSError, ValueError):
        return None


def format_uptime(seconds) -> str:
    """Секунды -> «3д 4ч 12м»."""
    if seconds is None:
        return "н/д"
    seconds = int(seconds)
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    if days:
        return f"{days}д {hours}ч {minutes}м"
    if hours:
        return f"{hours}ч {minutes}м"
    return f"{minutes}м {seconds % 60}с"


def top_processes(limit: int = 5):
    """Топ процессов по RSS-памяти (Linux, /proc)."""
    try:
        page_size = os.sysconf("SC_PAGE_SIZE")
    except (ValueError, OSError, AttributeError):
        page_size = 4096
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return []
    procs = []
    for pid in pids:
        try:
            with open(f"/proc/{pid}/statm", encoding="ascii") as handle:
                rss_pages = int(handle.read().split()[1])
            with open(f"/proc/{pid}/comm", encoding="ascii") as handle:
                name = handle.read().strip()
        except (OSError, IndexError, ValueError):
            continue
        procs.append((rss_pages * page_size, pid, name))
    procs.sort(key=lambda item: item[0], reverse=True)
    return procs[:limit]


def disks():
    """Реальные файловые системы и их заполнение.

    Предпочитает /proc/mounts (он есть почти везде), а при его
    отсутствии — shutil.disk_partitions, если он доступен.
    """
    virtual = {
        "proc", "sysfs", "tmpfs", "devtmpfs", "devpts", "cgroup", "cgroup2",
        "squashfs", "efivarfs", "debugfs", "ramfs", "securityfs", "selinuxfs",
        "pstore", "bpf", "autofs", "mqueue", "hugetlbfs", "configfs",
        "binfmt_misc", "rpc_pipefs", "fusectl", "tracefs", "nsfs",
    }
    skip_prefixes = ("/proc", "/sys", "/dev", "/run")
    candidates = []
    try:
        with open("/proc/mounts", encoding="ascii") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) >= 3:
                    candidates.append((parts[1], parts[2]))
    except OSError:
        candidates = []
    if not candidates and hasattr(shutil, "disk_partitions"):
        candidates = [
            (p.mountpoint, p.fstype) for p in shutil.disk_partitions(all=False)
        ]

    seen = set()
    result = []
    for mount, fstype in candidates:
        if mount in seen or fstype in virtual:
            continue
        if any(mount == p or mount.startswith(p + "/") for p in skip_prefixes):
            continue
        seen.add(mount)
        try:
            usage = shutil.disk_usage(mount)
        except OSError:
            continue
        if usage.total <= 0:
            continue
        result.append((mount, usage.total, usage.used, usage.free))
    return result


def _human_bytes(size: float) -> str:
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if size < 1024.0 or unit == "ТБ":
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} ТБ"  # pragma: no cover


def render(cpu_interval: float = 0.3) -> str:
    """Собрать дашборд одной строкой-простыней."""
    host = socket.gethostname()
    lines = []
    add = lines.append

    add(
        term.bold(term.cyan("Пульт дежурного инженера"))
        + term.dim(f"  ·  {host}  ·  {time.strftime('%Y-%m-%d %H:%M:%S')}")
    )
    add(term.dim("─" * 62))

    system = f"{platform.system()} {platform.release()} ({platform.machine()})"
    add(f"  {term.bold('Система:')}   {system}")
    add(f"  {term.bold('Окружение:')} Python {platform.python_version()}")
    add(f"  {term.bold('Аптайм:')}    {format_uptime(uptime_seconds())}")
    try:
        load = os.getloadavg()
        add(f"  {term.bold('Loadavg:')}   {load[0]:.2f} / {load[1]:.2f} / {load[2]:.2f}")
    except OSError:
        pass

    def row(label: str, value: str) -> str:
        return f"  {label:<11}{value}"

    add("")
    cpu = cpu_percent(cpu_interval)
    if cpu is None:
        add(row(term.bold("CPU:"), "н/д (нет доступа к /proc)"))
    else:
        add(row(term.bold("CPU:"), f"[{term.bar(cpu)}] {cpu:5.1f}%"))

    mem = memory_info()
    if mem:
        detail = term.dim(
            f"{_human_bytes(mem['used'] * 1024)} / {_human_bytes(mem['total'] * 1024)}"
        )
        add(row(term.bold("RAM:"), f"[{term.bar(mem['percent'])}] {mem['percent']:5.1f}%  {detail}"))

    for mount, total, used, _free in disks():
        percent = (used / total * 100.0) if total else 0.0
        detail = term.dim(f"{_human_bytes(used)} / {_human_bytes(total)}")
        label = term.bold(f"Диск {mount}")
        add(row(label, f"[{term.bar(percent)}] {percent:5.1f}%  {detail}"))

    procs = top_processes()
    if procs:
        add("")
        add(term.bold("  Топ процессов по памяти:"))
        for size, pid, name in procs:
            add(term.dim(f"    {pid:>7}  {name:<24} {_human_bytes(size)}"))

    return "\n".join(lines)


def watch(interval: float = 2.0, cpu_interval: float = 0.3) -> None:
    """Режим наблюдения: перерисовка экрана каждые ``interval`` секунд."""
    try:
        while True:
            term.clear_screen()
            print(render(cpu_interval))
            print()
            print(term.dim(f"  Обновление каждые {interval:g} с · Ctrl+C — выход"))
            time.sleep(interval)
    except KeyboardInterrupt:
        print(term.dim("\n  Наблюдение завершено. Система под присмотром."))
