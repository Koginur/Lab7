"""
Лабораторна робота № 7 (Варіант 4). Модуль 1.
Фільтрація мережевих сесій за допомогою варіативних функцій (*args, **kwargs)
та багатокритеріальне впорядкування через sorted() і lambda-вирази.
"""

import time
from typing import Any


def filter_network_sessions(*sessions: tuple, **config: Any) -> dict[str, Any]:
    """
    Виконує валідацію та фільтрацію довільної кількості мережевих сесій.

    Формат вхідного кортежу:
        (session_id: str, src_ip: str, port: int, protocol: str, bytes_transferred: int)

    Підтримувані параметри конфігурації (**config):
        min_bytes (int): мінімальний обсяг трафіку в байтах (за замовчуванням 0).
        max_port (int): верхня межа номера порту (за замовчуванням 65535).
        allowed_protocols (tuple[str, ...]): дозволені протоколи (за замовчуванням усі поширені).
        blocked_ports (tuple[int, ...]): порти, які слід відкинути (за замовчуванням порожній).
    """
    min_bytes = config.get("min_bytes", 0)
    max_port = config.get("max_port", 65535)
    allowed_protocols = tuple(
        p.upper() for p in config.get("allowed_protocols", ("TCP", "UDP", "HTTP", "HTTPS", "SSH"))
    )
    blocked_ports = set(config.get("blocked_ports", ()))

    passed_sessions: list[dict[str, Any]] = []
    invalid_count = 0
    dropped_by_policy = 0

    for index, raw_entry in enumerate(sessions, start=1):
        # 1. Перевірка структури вхідного кортежу
        if not isinstance(raw_entry, tuple) or len(raw_entry) != 5:
            print(f"[Валідація] Запис #{index} відхилено: очікується кортеж із 5 елементів.")
            invalid_count += 1
            continue

        session_id, src_ip, port, protocol, bytes_count = raw_entry

        # 2. Перевірка типів даних (у Python bool є підкласом int, тому виключаємо його явно)
        valid_strings = (
            isinstance(session_id, str) and bool(session_id.strip())
            and isinstance(src_ip, str) and bool(src_ip.strip())
            and isinstance(protocol, str) and bool(protocol.strip())
        )
        valid_numbers = (
            isinstance(port, int) and not isinstance(port, bool)
            and isinstance(bytes_count, int) and not isinstance(bytes_count, bool)
        )

        if not (valid_strings and valid_numbers):
            print(f"[Валідація] Запис #{index} ({session_id!r}) має некоректні типи полів.")
            invalid_count += 1
            continue

        # 3. Перевірка фізичних і протокольних меж
        if not (1 <= port <= 65535) or bytes_count < 0:
            print(
                f"[Валідація] Запис #{index} ({session_id}): "
                f"порт={port} або байти={bytes_count} поза допустимим діапазоном."
            )
            invalid_count += 1
            continue

        normalized_proto = protocol.strip().upper()

        # 4. Застосування правил політики фільтрації (**config)
        if (
            bytes_count < min_bytes
            or port > max_port
            or port in blocked_ports
            or normalized_proto not in allowed_protocols
        ):
            dropped_by_policy += 1
            continue

        passed_sessions.append(
            {
                "session_id": session_id.strip(),
                "src_ip": src_ip.strip(),
                "port": port,
                "protocol": normalized_proto,
                "bytes": bytes_count,
            }
        )

    total_bytes = sum(rec["bytes"] for rec in passed_sessions)
    avg_bytes = total_bytes / len(passed_sessions) if passed_sessions else 0.0

    return {
        "sessions": passed_sessions,
        "summary": {
            "total_input": len(sessions),
            "passed": len(passed_sessions),
            "invalid": invalid_count,
            "dropped_by_policy": dropped_by_policy,
            "total_bytes": total_bytes,
            "avg_bytes": round(avg_bytes, 2),
        },
    }


def main() -> None:
    """Точка входу для тестування фільтра трафіку та багатокритеріального сортування."""
    border = "=" * 84
    print(border)
    print(f"{'ФІЛЬТР МЕРЕЖЕВОГО ТРАФІКУ ТА СОРТУВАННЯ СЕСІЙ (ВАРІАНТ 4)':^84}")
    print(border)

    # Вхідний потік мережевих сесій (включно з колізіями за Bytes і невалідними даними)
    raw_traffic = (
        ("SES-101", "192.168.10.14", 443, "HTTPS", 245760),
        ("SES-102", "192.168.10.22", 80, "HTTP", 1048576),
        ("SES-103", "10.0.5.19", 8080, "TCP", 245760),   # Однаковий Bytes із SES-101, але більший Port
        ("SES-104", "172.16.0.8", 22, "SSH", 51200),      # Відсіється через blocked_ports=(22, 23)
        ("SES-105", "192.168.10.45", 53, "UDP", 512),     # Відсіється через min_bytes=1024
        ("SES-106", "10.0.5.33", 443, "HTTPS", 524288),
        ("SES-107", "10.0.5.99", 70000, "TCP", 8192),     # Невалідний порт (> 65535)
        ("SES-108", "192.168.1.5", 80, "HTTP", -100),     # Від'ємний обсяг трафіку
        ("BAD-TUPLE", 443),                               # Некоректна структура кортежу
    )

    # Виклик функції з розпакуванням *raw_traffic та передачею політик через **kwargs
    result = filter_network_sessions(
        *raw_traffic,
        min_bytes=1024,
        allowed_protocols=("HTTPS", "HTTP", "TCP", "SSH"),
        blocked_ports=(22, 23),
    )

    stats = result["summary"]
    print(
        f"\nОброблено записів: {stats['total_input']} | "
        f"Прийнято: {stats['passed']} | "
        f"Відфільтровано політикою: {stats['dropped_by_policy']} | "
        f"Невалідних: {stats['invalid']}"
    )
    print(
        f"Сумарний обсяг прийнятого трафіку: {stats['total_bytes']} Б | "
        f"Середній розмір сесії: {stats['avg_bytes']} Б\n"
    )

    # Сортування: 1-й критерій — Bytes (desc: -s['bytes']), 2-й критерій — Port (asc: s['port'])
    ordered_sessions = sorted(
        result["sessions"],
        key=lambda session: (-session["bytes"], session["port"]),
    )

    header = (
        f"| {'№':^3} | {'ID сесії':^10} | {'IP-адреса':^15} | "
        f"{'Порт':^7} | {'Протокол':^9} | {'Трафік (Б)':^14} |"
    )
    print(header)
    print("-" * len(header))
    for num, item in enumerate(ordered_sessions, start=1):
        print(
            f"| {num:^3d} | {item['session_id']:<10} | {item['src_ip']:<15} | "
            f"{item['port']:^7d} | {item['protocol']:^9} | {item['bytes']:>14d} |"
        )
    print(border)


if __name__ == "__main__":
    started_at = time.perf_counter()
    main()
    elapsed_ms = (time.perf_counter() - started_at) * 1000
    print(f"\nЧас виконання конвеєра: {elapsed_ms:.3f} мс")