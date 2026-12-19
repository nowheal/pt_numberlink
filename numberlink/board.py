"""Чтение и проверка прямоугольного поля."""

from dataclasses import dataclass

Cell = tuple[int, int]


@dataclass
class Board:
    """Координаты двух концов каждой линии хранятся по номеру пары."""

    height: int
    width: int
    pairs: dict[int, tuple[Cell, Cell]]

    def neighbors(self, cell: Cell):
        """Соседи по стороне, которые лежат внутри поля."""
        row, col = cell
        for r, c in ((row, col + 1), (row + 1, col), (row, col - 1), (row - 1, col)):
            if 0 <= r < self.height and 0 <= c < self.width:
                yield r, c


def parse_board(text: str) -> Board:
    """Разбирает строки с числами и точками. При ошибке сообщает её причину."""
    # Метка UTF-8 может прийти и из файла, и через стандартный ввод.
    rows = text.removeprefix("\ufeff").strip().splitlines()
    if not rows:
        raise ValueError("Поле пустое.")

    width = len(rows[0].split())
    positions: dict[int, list[Cell]] = {}
    for row, line in enumerate(rows):
        tokens = line.split()
        if len(tokens) != width:
            raise ValueError(
                f"Строка {row + 1}. Количество клеток — {len(tokens)}, ожидалось {width}."
            )
        for col, token in enumerate(tokens):
            if token == ".":
                continue
            if not token.isascii() or not token.isdigit() or not token.strip("0"):
                raise ValueError(
                    f"Строка {row + 1}, столбец {col + 1}. "
                    "Введите положительное целое число или точку."
                )
            try:
                number = int(token)
            except ValueError:
                raise ValueError(f"Слишком длинное число в строке {row + 1}.") from None
            positions.setdefault(number, []).append((row, col))

    if not positions:
        raise ValueError("На поле нужна хотя бы одна пара чисел.")
    pairs = {}
    for number, cells in positions.items():
        if len(cells) != 2:
            raise ValueError(f"Число {number} должно встречаться ровно два раза.")
        pairs[number] = (cells[0], cells[1])
    return Board(len(rows), width, pairs)
