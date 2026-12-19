"""Поиск непересекающихся путей без зависимости от консоли."""

from collections.abc import Iterator

from .board import Board, Cell

Solution = dict[int, tuple[Cell, ...]]


def forced_crossing(board: Board) -> bool:
    """Если по краю пары идут в порядке 1, 2, 1, 2, линии пересекутся."""
    bottom = board.height - 1
    right = board.width - 1
    if bottom == 0 or right == 0:
        return False

    def border_position(cell: Cell) -> tuple[int, int] | None:
        # Обходим стороны по часовой стрелке, начиная с верхней.
        row, col = cell
        if row == 0:
            return 0, col
        if col == right:
            return 1, row
        if row == bottom:
            return 2, -col
        if col == 0:
            return 3, -row
        return None

    border = {}
    for number, (start, end) in board.pairs.items():
        first, second = border_position(start), border_position(end)
        if first is not None and second is not None:
            border[first] = border[second] = number

    # Вложенные пары должны закрываться в обратном порядке.
    opened = []
    seen = set()
    for position in sorted(border):
        number = border[position]
        if number not in seen:
            opened.append(number)
            seen.add(number)
        elif opened.pop() != number:
            return True
    return False


def reachable(board: Board, start: Cell, end: Cell, occupied: set[Cell]) -> bool:
    """Проверяет, можно ли ещё добраться до конца через свободные клетки."""
    stack = [start]
    seen = {start}
    while stack:
        for cell in board.neighbors(stack.pop()):
            if cell == end:
                return True
            if cell not in occupied and cell not in seen:
                seen.add(cell)
                stack.append(cell)
    return False


def solve(board: Board, limit: int | None = None) -> Iterator[Solution]:
    """Перебирает пути с возвратом и выдаёт по одному решению."""
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("Количество решений должно быть положительным целым числом.")
    if forced_crossing(board):
        return

    pairs = list(board.pairs.values())
    occupied = {cell for pair in pairs for cell in pair}
    paths = [[start] for start, end in pairs]
    found = 0

    def moves(index: int) -> list[Cell]:
        """Отбрасывает тупики и сначала пробует шаги в сторону цели."""
        current = paths[index][-1]
        end = pairs[index][1]
        choices = [
            cell for cell in board.neighbors(current)
            if cell == end or cell not in occupied
        ]
        # До ближайшей развилки можно идти без повторного обхода всего поля.
        if len(choices) <= 1:
            return choices

        if not reachable(board, current, end, occupied):
            return []
        for start, goal in pairs[index + 1:]:
            if not reachable(board, start, goal, occupied):
                return []

        def distance(cell: Cell) -> int:
            return abs(cell[0] - end[0]) + abs(cell[1] - end[1])

        return sorted(choices, key=distance)

    # На каждом шаге запоминаем, какие варианты ещё не попробовали.
    # Явный стек позволяет строить линии длиннее лимита рекурсии Python.
    stack = [(0, iter(moves(0)))]
    while stack:
        index, choices = stack[-1]
        path = paths[index]
        cell = next(choices, None)
        if cell is None:
            stack.pop()
            if len(path) > 1:
                occupied.remove(path.pop())
            elif index > 0:
                # Все пути для этой пары проверены. Открываем предыдущую.
                paths[index - 1].pop()
            continue

        path.append(cell)
        if cell != pairs[index][1]:
            occupied.add(cell)
            stack.append((index, iter(moves(index))))
        elif index + 1 < len(pairs):
            stack.append((index + 1, iter(moves(index + 1))))
        else:
            yield {number: tuple(line) for number, line in zip(board.pairs, paths)}
            found += 1
            if found == limit:
                return
            path.pop()
