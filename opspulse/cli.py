"""Командный интерфейс OpsPulse."""
from __future__ import annotations

import argparse
import sys

from . import __version__, art, term


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="opspulse",
        description=f"{art.TAGLINE}: дашборд, логи, порты, пароли и симулятор взлома.",
        epilog="Без аргументов запускается интерактивное меню (в терминале).",
    )
    parser.add_argument(
        "--version", action="version", version=f"OpsPulse {__version__}"
    )
    sub = parser.add_subparsers(dest="command")

    p_dash = sub.add_parser(
        "dash", help="системный дашборд: CPU, RAM, диски, процессы"
    )
    p_dash.add_argument(
        "--watch", action="store_true", help="обновлять экран автоматически"
    )
    p_dash.add_argument(
        "--interval", type=float, default=2.0,
        help="период обновления для --watch, сек (по умолчанию 2)",
    )

    p_logs = sub.add_parser(
        "logs", help="анализ лог-файла: уровни, ошибки, IP, часы"
    )
    p_logs.add_argument("file", help="путь к лог-файлу")
    p_logs.add_argument(
        "--top", type=int, default=5,
        help="сколько топ-записей показать (по умолчанию 5)",
    )

    p_pass = sub.add_parser("pass", help="генератор паролей")
    p_pass.add_argument(
        "--length", type=int, default=16, help="длина пароля (по умолчанию 16)"
    )
    p_pass.add_argument(
        "--count", type=int, default=1, help="сколько паролей (по умолчанию 1)"
    )
    p_pass.add_argument(
        "--easy", action="store_true",
        help="произносимые пароли вместо случайных символов",
    )
    p_pass.add_argument(
        "--no-symbols", action="store_true", help="без спецсимволов"
    )
    p_pass.add_argument(
        "--no-digits", action="store_true", help="без цифр"
    )
    p_pass.add_argument(
        "--no-ambiguous", action="store_true",
        help="исключить похожие символы (0, O, 1, l, I...)",
    )

    p_check = sub.add_parser("check", help="проверка хоста и портов")
    p_check.add_argument("host", help="хост или IP-адрес")
    p_check.add_argument(
        "ports", nargs="*",
        help="порты: 22,80,443 или 8000-8010 (по умолчанию — типичные сервисы)",
    )
    p_check.add_argument(
        "--timeout", type=float, default=2.0,
        help="таймаут на порт, сек (по умолчанию 2)",
    )
    p_check.add_argument(
        "--http", action="store_true",
        help="к открытым портам сделать HTTP-запрос и показать статус",
    )

    sub.add_parser("game", help="симулятор взлома — игра для дежурных")
    sub.add_parser("matrix", help="пасхалка: добро пожаловать в Матрицу")

    return parser


def _cmd_dash(args) -> int:
    from . import dashboard

    if args.watch:
        dashboard.watch(args.interval)
    else:
        print(dashboard.render())
    return 0


def _cmd_logs(args) -> int:
    from . import logs

    try:
        stats = logs.analyze(args.file, top=args.top)
    except OSError as exc:
        print(term.red(f"Не открылось: {exc}"), file=sys.stderr)
        return 1
    print(logs.report(stats, args.file))
    return 0


def _cmd_pass(args) -> int:
    from . import passgen

    passwords = passgen.generate(
        length=args.length,
        count=args.count,
        symbols=not args.no_symbols,
        digits=not args.no_digits,
        no_ambiguous=args.no_ambiguous,
        pronounceable=args.easy,
    )
    for password in passwords:
        print(password)
    return 0


def _cmd_check(args) -> int:
    from . import netcheck

    try:
        ports = netcheck.parse_ports(args.ports) if args.ports else None
    except ValueError:
        print(
            term.red("Порты задаются числами: 22,80 или 8000-8010"),
            file=sys.stderr,
        )
        return 1
    results = netcheck.scan(
        args.host, ports, timeout=args.timeout, http_probe=args.http
    )
    print(netcheck.report(args.host, results))
    return 0


def _cmd_game(_args) -> int:
    from . import game

    game.play()
    return 0


def _cmd_matrix(_args) -> int:
    from . import matrix

    matrix.run()
    return 0


COMMANDS = {
    "dash": _cmd_dash,
    "logs": _cmd_logs,
    "pass": _cmd_pass,
    "check": _cmd_check,
    "game": _cmd_game,
    "matrix": _cmd_matrix,
}


def interactive_menu() -> int:
    """Меню, когда аргументов не передали."""
    from . import dashboard, game, logs, matrix, netcheck, passgen

    print(art.banner(__version__))
    while True:
        print(term.bold("  Меню дежурного:"))
        print("   1) Дашборд системы")
        print("   2) Анализ лога")
        print("   3) Генератор паролей")
        print("   4) Проверка портов")
        print("   5) Симулятор взлома")
        print("   6) Пасхалка: Матрица")
        print("   0) Выход")
        try:
            choice = input(term.dim("  Выбор: ")).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice in ("0", "q", "quit", "exit", "выход"):
            break
        elif choice == "1":
            print(dashboard.render())
        elif choice == "2":
            path = input("  Путь к логу: ").strip()
            if path:
                try:
                    print(logs.report(logs.analyze(path), path))
                except OSError as exc:
                    print(term.red(f"  Не открылось: {exc}"))
        elif choice == "3":
            try:
                count = int(input("  Сколько паролей (по умолчанию 1): ").strip() or 1)
            except ValueError:
                count = 1
            easy = input("  Произносимые? (y/N): ").strip().lower() in ("y", "yes", "д", "да")
            for password in passgen.generate(count=count, pronounceable=easy):
                print("  " + term.cyan(password))
        elif choice == "4":
            host = input("  Хост (по умолчанию localhost): ").strip() or "localhost"
            results = netcheck.scan(host, None, timeout=1.0)
            print(netcheck.report(host, results))
        elif choice == "5":
            game.play()
        elif choice == "6":
            matrix.run()
        else:
            print(term.dim("  Такой команды нет. Цифра 0 — выход."))

    print(term.dim("  Пока! Система работает, а вы — отдыхайте."))
    return 0


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        try:
            interactive = sys.stdin.isatty() and sys.stdout.isatty()
        except ValueError:
            interactive = False
        if interactive:
            return interactive_menu()
        parser.print_help()
        return 0

    return COMMANDS[args.command](args)
