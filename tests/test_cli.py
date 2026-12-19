"""Проверка ввода, справки, пакетного запуска и вывода."""

import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from main import main


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help(flag, capsys):
    with pytest.raises(SystemExit) as error:
        main([flag])
    assert error.value.code == 0
    assert "--limit" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5", "1_0"])
def test_invalid_limit(value, capsys):
    with pytest.raises(SystemExit) as error:
        main(["-n", value])
    assert error.value.code == 2
    assert "больше нуля" in capsys.readouterr().err


def test_pycharm_input(monkeypatch, capsys):
    monkeypatch.setenv("PYCHARM_HOSTED", "1")
    monkeypatch.setattr(sys, "stdin", io.StringIO("12 .\n. 12\n\nлишняя строка"))
    assert main(["--limit", "1"]) == 0
    output = capsys.readouterr().out
    assert "12--+\n    |\n.   12" in output
    assert "Решение №2" not in output


def test_pipe(monkeypatch, capsys):
    monkeypatch.delenv("PYCHARM_HOSTED", raising=False)
    monkeypatch.setattr(sys, "stdin", io.StringIO("1 2\n2 1"))
    assert main([]) == 0
    assert capsys.readouterr().out == "Решений нет.\n"


def test_batch_continues_after_errors(tmp_path, capsys):
    invalid = tmp_path / "invalid.txt"
    invalid.write_text("1 .", encoding="utf-8")
    binary = tmp_path / "binary.txt"
    binary.write_bytes(b"\xff")
    valid = tmp_path / "valid.txt"
    valid.write_text("1 . 1\n. . .", encoding="utf-8-sig")
    files = [tmp_path / "missing", invalid, binary, valid, valid]
    assert main(["-n", "2", *map(str, files)]) == 2
    output = capsys.readouterr()
    assert "Не удалось прочитать" in output.err
    assert "ровно два раза" in output.err
    assert "UTF-8" in output.err
    assert str(invalid) in output.err
    assert str(binary) in output.err
    assert output.out.count("Найдено решений — 2.") == 2


def test_limit_between_files(tmp_path, capsys):
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    for file in (first, second):
        file.write_text("1 . 1\n. . .", encoding="utf-8")
    assert main([str(first), "-n", "1", str(second)]) == 0
    output = capsys.readouterr().out
    assert output.count("Решение №1") == 2
    assert "Решение №2" not in output


def run_cli(data):
    """Запускает main.py с настоящими перенаправленными потоками."""
    env = os.environ.copy()
    env.pop("PYCHARM_HOSTED", None)
    env["PYTHONIOENCODING"] = "ascii"
    script = Path(__file__).resolve().parents[1] / "main.py"
    return subprocess.run(
        [sys.executable, str(script)], input=data, capture_output=True,
        env=env, timeout=5,
    )


def test_utf8_pipe_with_bom():
    result = run_cli("1 . 1\r\n".encode("utf-8-sig"))
    assert result.returncode == 0
    assert "Решение №1" in result.stdout.decode("utf-8")
    assert b"1--+--1" in result.stdout
    assert not result.stderr


def test_invalid_pipe_encoding():
    result = run_cli(b"\xff1 1")
    assert result.returncode == 2
    assert "Используйте кодировку UTF-8" in result.stderr.decode("utf-8")
    assert b"Traceback" not in result.stderr
