"""Консольный интерфейс Numberlink."""

import argparse
import os
import sys
from io import TextIOWrapper
from pathlib import Path

from numberlink.board import Board, parse_board
from numberlink.solver import Solution, solve


def format_solution(board: Board, solution: Solution) -> str:
    """Рисует отрезки между клетками, чтобы различать соседние линии."""
    width = len(str(max(board.pairs)))
    step = width + 2
    columns = (board.width - 1) * step + width
    picture = [[" "] * columns for _ in range(2 * board.height - 1)]
    for row in range(board.height):
        for col in range(board.width):
            picture[2 * row][col * step] = "."

    for number, path in solution.items():
        for row, col in path:
            picture[2 * row][col * step] = "+"
        for (r1, c1), (r2, c2) in zip(path, path[1:]):
            if r1 == r2:
                left = min(c1, c2) * step
                for x in range(left + 1, left + step):
                    picture[2 * r1][x] = "-"
            else:
                picture[r1 + r2][c1 * step] = "|"
        for row, col in (path[0], path[-1]):
            x = col * step
            picture[2 * row][x:x + len(str(number))] = str(number)
    return "\n".join("".join(line).rstrip() for line in picture)


def interactive_input() -> bool:
    """Окно Run в PyCharm может вести себя как перенаправленный поток."""
    return sys.stdin.isatty() or bool(os.environ.get("PYCHARM_HOSTED"))


def read_input() -> str:
    """В консоли ввод завершается пустой строкой, в потоке — концом данных."""
    if sys.stdin is None:
        raise ValueError("Ввод недоступен. Укажите файл с полем.")
    if not interactive_input():
        return sys.stdin.read()
    print("Введите поле построчно. Разделяйте числа и точки пробелами.")
    print("Для завершения нажмите Enter на пустой строке.", flush=True)
    lines = []
    for line in sys.stdin:
        if not line.strip():
            break
        lines.append(line)
    return "".join(lines)


def positive_limit(value: str) -> int:
    """Принимает только положительные целые числа из десятичных цифр."""
    message = "укажите целое число больше нуля"
    if not value.isascii() or not value.isdigit():
        raise argparse.ArgumentTypeError(message)
    try:
        limit = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("слишком длинное число") from None
    if limit == 0:
        raise argparse.ArgumentTypeError(message)
    return limit


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    """Разрешает указывать лимит до, между и после имён файлов."""
    parser = argparse.ArgumentParser(
        description="Numberlink. Поиск путей между одинаковыми числами без пересечений.",
        epilog="Введите прямоугольное поле через пробелы. Точка означает пустую "
               "клетку, каждое положительное число должно встретиться дважды. "
               "Пример запуска — python main.py -n 2",
        allow_abbrev=False,
    )
    parser.add_argument("files", nargs="*", metavar="ФАЙЛ",
                        help="файлы с полями, без файлов — ввод с клавиатуры")
    parser.add_argument("-n", "--limit", type=positive_limit, metavar="N",
                        help="найти не более N решений для каждого поля (по умолчанию все)")
    return parser.parse_intermixed_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Обрабатывает одно поле из консоли или по одному полю из каждого файла."""
    args = parse_arguments(argv)
    status = 0
    for filename in args.files or [None]:
        if filename is not None:
            print(f"Файл {filename}", flush=True)
        source = filename if filename is not None else "стандартный ввод"
        try:
            if filename is None:
                text = read_input()
            else:
                text = Path(filename).read_text(encoding="utf-8")
            board = parse_board(text)
        except UnicodeError:
            print(f"Ошибка чтения ({source}). Используйте кодировку UTF-8.", file=sys.stderr)
            status = 2
            continue
        except OSError as error:
            print(f"Не удалось прочитать {source}. {error.strerror}", file=sys.stderr)
            status = 2
            continue
        except ValueError as error:
            print(f"Ошибка ввода ({source}). {error}", file=sys.stderr)
            status = 2
            continue

        count = 0
        for count, solution in enumerate(solve(board, args.limit), start=1):
            print(f"Решение №{count}")
            print(format_solution(board, solution))
        if count == 0:
            print("Решений нет.")
        else:
            print(f"Найдено решений — {count}.")
    return status


if __name__ == "__main__":
    try:
        # Файлы и потоки используют одну кодировку, в том числе в Windows.
        if isinstance(sys.stdin, TextIOWrapper) and not interactive_input():
            sys.stdin.reconfigure(encoding="utf-8", errors="strict")
        for stream in (sys.stdout, sys.stderr):
            if isinstance(stream, TextIOWrapper):
                encoding = stream.encoding if stream.isatty() else "utf-8"
                stream.reconfigure(encoding=encoding, errors="replace")
        exit_code = main()
        sys.stdout.flush()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        sys.exit("\nПоиск прерван.")
    except OSError as error:
        # Не даём Python повторно записать буфер в уже закрытый канал.
        with open(os.devnull, "w") as sink:
            os.dup2(sink.fileno(), sys.stdout.fileno())
        if not isinstance(error, BrokenPipeError):
            print(f"Ошибка вывода. {error.strerror}", file=sys.stderr)
        sys.exit(1)
