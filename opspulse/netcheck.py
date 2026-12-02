"""Проверка хостов и портов: TCP-пробы и простой HTTP-зонд."""
from __future__ import annotations

import http.client
import socket
import ssl

from . import term

DEFAULT_PORTS = [
    21, 22, 23, 25, 53, 80, 110, 143, 443, 445,
    993, 995, 1433, 3306, 3389, 5432, 5900, 6379,
    8080, 8443, 9090, 27017,
]


def parse_ports(specs) -> list:
    """``['22,80', '8000-8002']`` -> ``[22, 80, 8000, 8001, 8002]``."""
    ports = set()
    for spec in specs:
        for chunk in str(spec).split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            if "-" in chunk:
                start, _, end = chunk.partition("-")
                first, last = int(start), int(end)
                if first > last:
                    first, last = last, first
                ports.update(range(first, last + 1))
            else:
                ports.add(int(chunk))
    return sorted(p for p in ports if 0 < p <= 65535)


def check_port(host: str, port: int, timeout: float = 2.0) -> bool:
    """Открыт ли TCP-порт?"""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def check_http(host: str, port: int, path: str = "/", timeout: float = 3.0):
    """HTTP GET -> (статус, причина) или None, если не ответили."""
    conn = None
    try:
        if port == 443:
            context = ssl.create_default_context()
            conn = http.client.HTTPSConnection(
                host, port, timeout=timeout, context=context
            )
        else:
            conn = http.client.HTTPConnection(host, port, timeout=timeout)
        conn.request("GET", path, headers={"Host": host, "User-Agent": "OpsPulse/1.0"})
        response = conn.getresponse()
        return response.status, response.reason
    except (OSError, http.client.HTTPException):
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass


def scan(host: str, ports=None, timeout: float = 2.0, http_probe: bool = False) -> list:
    """Просканировать порты, вернуть список результатов."""
    if not ports:
        ports = DEFAULT_PORTS
    results = []
    for port in ports:
        opened = check_port(host, port, timeout)
        entry = {"port": port, "open": opened, "http": None}
        if opened and http_probe:
            entry["http"] = check_http(host, port, timeout=timeout + 1.0)
        results.append(entry)
    return results


def report(host: str, results: list) -> str:
    """Отчёт по результатам сканирования."""
    lines = [
        term.bold(term.cyan(f"Проверка узлов: {host}")),
        term.dim("─" * 62),
    ]
    open_count = 0
    for entry in results:
        if entry["open"]:
            open_count += 1
            mark = term.green("● открыт ")
        else:
            mark = term.dim("○ закрыт ")
        extra = ""
        if entry.get("http"):
            status, reason = entry["http"]
            color = term.green if status < 400 else term.yellow
            extra = term.dim("  ·  ") + color(f"HTTP {status} {reason}")
        lines.append(f"  порт {entry['port']:>5}   {mark}{extra}")
    lines.append("")
    lines.append(
        f"  Итого: {term.bold(str(open_count))} из {len(results)} портов открыто"
    )
    return "\n".join(lines)
