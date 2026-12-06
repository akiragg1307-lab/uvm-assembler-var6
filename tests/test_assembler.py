"""Тесты ассемблера УВМ (этап 1: разбор в промежуточное представление)."""

import io
from pathlib import Path

import pytest

from src.assembler import EXIT_ERROR, EXIT_SUCCESS, main
from src.errors import AssemblySyntaxError, EncodingError
from src.parser import format_ir, parse_assembly

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPEC_PROGRAM = PROJECT_ROOT / "programs" / "spec_tests.asm"
SPEC_COMMANDS_COUNT = 4


def test_parse_spec_tests_ir() -> None:
    """Проверяет совпадение полей IR с тестами спецификации УВМ."""
    source = SPEC_PROGRAM.read_text(encoding="utf-8")
    instructions = parse_assembly(source)
    assert len(instructions) == SPEC_COMMANDS_COUNT

    expected_lines = [
        "A=52, B=109, C=225",
        "A=37, B=543, C=511",
        "A=26, B=514, C=922",
        "A=27, B=137, C=625, D=686",
    ]
    assert format_ir(instructions) == "\n".join(expected_lines)


def test_parse_negative_constant() -> None:
    """Проверяет поддержку отрицательных констант в загрузке."""
    instructions = parse_assembly("mem[100] = -42")
    assert format_ir(instructions) == "A=52, B=-42, C=100"


def test_parse_syntax_error() -> None:
    """Проверяет диагностику синтаксической ошибки."""
    with pytest.raises(AssemblySyntaxError):
        parse_assembly("invalid instruction")


def test_parse_out_of_range_error() -> None:
    """Проверяет контроль границ 20-битного адреса."""
    with pytest.raises(EncodingError):
        parse_assembly("mem[2000000] = 1")


def test_cli_stage1_test_mode(tmp_path: Path) -> None:
    """Проверяет вывод IR в режиме тестирования CLI ассемблера."""
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    code = main(
        argv=["-i", str(SPEC_PROGRAM), "-o", str(tmp_path / "out.bin"), "-t"],
        out_stream=out_buf,
        err_stream=err_buf,
    )
    assert code == EXIT_SUCCESS
    assert "A=52, B=109, C=225" in out_buf.getvalue()
    assert err_buf.getvalue() == ""


def test_cli_missing_input(tmp_path: Path) -> None:
    """Проверяет код ошибки при отсутствии входного файла."""
    err_buf = io.StringIO()
    code = main(
        argv=["-i", str(tmp_path / "none.asm"), "-o", str(tmp_path / "a.bin")],
        err_stream=err_buf,
    )
    assert code == EXIT_ERROR
    assert "Ошибка ассемблера" in err_buf.getvalue()
