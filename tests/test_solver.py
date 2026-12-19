"""Проверка правил Numberlink независимо от интерфейса."""

import pytest

from numberlink.board import parse_board
from numberlink.solver import forced_crossing, solve


@pytest.mark.parametrize(("text", "message"), [
    ("  ", "пустое"),
    (". .\n. .", "хотя бы одна пара"),
    ("1 . 1\n. .", "Строка 2"),
    ("1\n\n1", "Строка 2"),
    ("1 . .", "ровно два раза"),
    ("1 1 1", "ровно два раза"),
    ("1 -2 1", "столбец 2"),
    ("0 0", "положительное"),
    ("1 a 1", "столбец 2"),
    ("1 1.5 1", "столбец 2"),
])
def test_invalid_board(text, message):
    with pytest.raises(ValueError, match=message):
        parse_board(text)


def test_rectangle():
    board = parse_board("12 . 12\n 3   3 .\n")
    assert (board.height, board.width) == (2, 3)
    assert board.pairs == {12: ((0, 0), (0, 2)), 3: ((1, 0), (1, 1))}
    assert set(board.neighbors((0, 0))) == {(0, 1), (1, 0)}


def test_all_paths_including_unused_cells():
    board = parse_board("1 1\n. .")
    assert list(solve(board)) == [
        {1: ((0, 0), (0, 1))},
        {1: ((0, 0), (1, 0), (1, 1), (0, 1))},
    ]


@pytest.mark.parametrize("text", ["1 2\n2 1", "1 2 2 1", "1 2 1 2"])
def test_impossible(text):
    assert list(solve(parse_board(text))) == []


@pytest.mark.parametrize("text", ["1 1", "1\n.\n1", "1 . 1\n2 . 2"])
def test_unique(text):
    assert len(list(solve(parse_board(text)))) == 1


def test_multiple_pairs():
    board = parse_board("1 . . 1\n. . . .\n2 . . 2")
    solutions = list(solve(board))
    assert len(solutions) == 17
    assert len({tuple(result.items()) for result in solutions}) == 17
    for result in solutions:
        used = set()
        for number, (start, end) in board.pairs.items():
            path = result[number]
            assert (path[0], path[-1]) == (start, end)
            for cell in path:
                assert cell not in used
                used.add(cell)
            for a, b in zip(path, path[1:]):
                assert b in board.neighbors(a)


def test_limit():
    board = parse_board("1 . 1\n. . .")
    solutions = list(solve(board))
    assert len(solutions) == 4
    assert list(solve(board, 2)) == solutions[:2]
    assert list(solve(board, 10)) == solutions


@pytest.mark.parametrize("limit", [0, -1, 1.5, "2", True])
def test_invalid_solver_limit(limit):
    with pytest.raises(ValueError, match="целым числом"):
        list(solve(parse_board("1 1"), limit))


@pytest.mark.parametrize("text", [
    ". 1 . 2 .\n. . . . .\n. 2 . 1 .",
    ". . .\n1 . 2\n. . .\n2 . 1\n. . .",
])
def test_alternating_pairs_on_opposite_edges(text):
    board = parse_board(text)
    assert forced_crossing(board)
    assert list(solve(board)) == []


def test_nested_pairs_on_one_edge():
    board = parse_board("1 2 2 1\n. . . .")
    assert not forced_crossing(board)
    assert len(list(solve(board))) == 1


def test_three_pairs_with_interior_endpoint():
    board = parse_board("1 . 2 .\n. 3 . .\n1 3 . 2")
    solutions = list(solve(board))
    assert len(solutions) == 5
    assert list(solve(board, 3)) == solutions[:3]


def test_long_single_row():
    board = parse_board("1 " + ". " * 1498 + "1")
    solution, = solve(board)
    assert solution[1] == tuple((0, col) for col in range(1500))
