"""
Лабораторна робота № 7 (Варіант 4). Модуль 2.
Рекурсивний та ітеративний алгоритми розв'язання задачі «Ханойські вежі»
з моніторингом глибини стека викликів і захистом від переповнення.
"""

import sys
import time


class CallStackGuard:
    """Контролер глибини рекурсивних викликів із захистом від виходу за ліміт."""

    def __init__(self, depth_limit: int = 500) -> None:
        if depth_limit <= 0:
            raise ValueError("Ліміт глибини стека повинен бути додатним числом.")
        self.depth_limit = depth_limit
        self.active_depth = 0
        self.peak_depth = 0
        self.total_calls = 0

    def push_frame(self) -> None:
        """Реєструє вхід у черговий стековий кадр і перевіряє поріг безпеки."""
        self.active_depth += 1
        self.total_calls += 1
        if self.active_depth > self.peak_depth:
            self.peak_depth = self.active_depth
        if self.active_depth > self.depth_limit:
            raise RecursionError(
                f"Зупинка виконання: глибина стека ({self.active_depth}) "
                f"перевищила встановлений поріг ({self.depth_limit})."
            )

    def pop_frame(self) -> None:
        """Реєструє вихід зі стекового кадру після завершення обчислень."""
        self.active_depth -= 1


def solve_hanoi_recursive(
    disks: int,
    source: str = "A",
    target: str = "C",
    auxiliary: str = "B",
    guard: CallStackGuard | None = None,
) -> list[tuple[int, str, str]]:
    """
    Рекурсивно генерує послідовність переміщень дисків між трьома стрижнями.
    Повертає список кортежів (номер_диска, звідки, куди).
    """
    if disks < 0:
        raise ValueError("Кількість дисків не може бути від'ємною.")
    if disks == 0:
        return []

    stack_guard = guard if guard is not None else CallStackGuard()
    moves: list[tuple[int, str, str]] = []

    def _transfer(count: int, src: str, dst: str, aux: str) -> None:
        # Доступ до moves та stack_guard здійснюється з Enclosing-області (правило LEGB)
        stack_guard.push_frame()
        try:
            if count == 1:
                moves.append((1, src, dst))
                return

            _transfer(count - 1, src, aux, dst)
            moves.append((count, src, dst))
            _transfer(count - 1, aux, dst, src)
        finally:
            stack_guard.pop_frame()

    _transfer(disks, source, target, auxiliary)
    return moves


def solve_hanoi_iterative(
    disks: int,
    source: str = "A",
    target: str = "C",
    auxiliary: str = "B",
) -> list[tuple[int, str, str]]:
    """
    Ітеративний алгоритм розв'язання задачі «Ханойські вежі» без використання стека викликів.
    Використовує циклічне чергування пар стрижнів залежно від парності кількості дисків.
    """
    if disks < 0:
        raise ValueError("Кількість дисків не може бути від'ємною.")
    if disks == 0:
        return []

    pegs: dict[str, list[int]] = {
        source: list(range(disks, 0, -1)),
        auxiliary: [],
        target: [],
    }

    # Вибір напрямку обходу трійки стрижнів для збереження порядку, ідентичного рекурсії
    if disks % 2 == 0:
        cycle = (source, auxiliary, target)
    else:
        cycle = (source, target, auxiliary)

    moves: list[tuple[int, str, str]] = []
    total_moves = (1 << disks) - 1  # 2^n - 1

    def _legal_move(peg_one: str, peg_two: str) -> None:
        if not pegs[peg_one]:
            src_peg, dst_peg = peg_two, peg_one
        elif not pegs[peg_two]:
            src_peg, dst_peg = peg_one, peg_two
        elif pegs[peg_one][-1] < pegs[peg_two][-1]:
            src_peg, dst_peg = peg_one, peg_two
        else:
            src_peg, dst_peg = peg_two, peg_one

        disk_id = pegs[src_peg].pop()
        pegs[dst_peg].append(disk_id)
        moves.append((disk_id, src_peg, dst_peg))

    for step in range(1, total_moves + 1):
        remainder = step % 3
        if remainder == 1:
            _legal_move(cycle[0], cycle[1])
        elif remainder == 2:
            _legal_move(cycle[0], cycle[2])
        else:
            _legal_move(cycle[1], cycle[2])

    return moves


def main() -> None:
    """Демонстрація послідовності ходів, аудиту стека та порівняння швидкодії."""
    line = "=" * 84
    print(line)
    print(f"{'АЛГОРИТМ «ХАНОЙСЬКІ ВЕЖІ»: РЕКУРСІЯ ПРОТИ ІТЕРАЦІЇ (ВАРІАНТ 4)':^84}")
    print(line)

    sys_limit = sys.getrecursionlimit()
    print(f"Системний ліміт глибини стека CPython: {sys_limit} кадрів\n")

    # 1. Наочний вивід послідовності кроків для N = 3 дисків
    demo_n = 3
    demo_guard = CallStackGuard(depth_limit=100)
    demo_moves = solve_hanoi_recursive(demo_n, "A", "C", "B", guard=demo_guard)
    print(f"Послідовність переміщень для N = {demo_n} (очікувано {2**demo_n - 1} кроків):")
    for step_idx, (disk, src, dst) in enumerate(demo_moves, start=1):
        print(f"  Крок {step_idx}: перемістити диск #{disk} зі стрижня {src} -> на стрижень {dst}")
    print(
        f"Макс. глибина стека: {demo_guard.peak_depth} кадри | "
        f"Усього рекурсивних викликів: {demo_guard.total_calls}\n"
    )

    # 2. Порівняння швидкодії та точності на зростаючих розмірностях N
    print(
        f"| {'N':^4} | {'Кроків (2^N-1)':^14} | {'Глибина':^9} | "
        f"{'Рекурсія (мс)':^15} | {'Ітерація (мс)':^15} | {'Збіг':^6} |"
    )
    print("-" * 84)

    for n_disks in (4, 8, 12, 16):
        guard = CallStackGuard(depth_limit=min(500, sys_limit - 50))

        t0 = time.perf_counter()
        rec_moves = solve_hanoi_recursive(n_disks, "A", "C", "B", guard=guard)
        rec_ms = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        iter_moves = solve_hanoi_iterative(n_disks, "A", "C", "B")
        iter_ms = (time.perf_counter() - t1) * 1000

        exact_match = rec_moves == iter_moves and len(rec_moves) == (2**n_disks - 1)
        print(
            f"| {n_disks:^4d} | {len(rec_moves):^14d} | {guard.peak_depth:^9d} | "
            f"{rec_ms:^15.4f} | {iter_ms:^15.4f} | {str(exact_match):^6} |"
        )

    # 3. Тест спрацювання захисту від переповнення стека
    print("\nПеревірка програмного захисту при штучному обмеженні стека (depth_limit = 10):")
    strict_guard = CallStackGuard(depth_limit=10)
    test_n = 14
    try:
        solve_hanoi_recursive(test_n, "A", "C", "B", guard=strict_guard)
    except RecursionError as exc:
        print(f"  [Перехоплено виняток] {exc}")
        safe_moves = solve_hanoi_iterative(test_n, "A", "C", "B")
        print(
            f"  [Ітеративний резерв] Успішно побудовано {len(safe_moves)} кроків "
            f"для N = {test_n} без витрати стекових кадрів."
        )
    print(line)


if __name__ == "__main__":
    main()