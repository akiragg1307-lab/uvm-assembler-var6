"""Тесты ассемблера УВМ: парсер, IR, кодирование в машинный код и CLI."""

import io
from pathlib import Path

import pytest

from src.assembler import EXIT_ERROR, EXIT_SUCCESS, main
from src.encoder import (
    encode_instruction,
    encode_program,
    format_bytes,
    format_encoded_program,
)
from src.errors import AssemblySyntaxError, EncodingError
from src.parser import format_ir, parse_assembly
from src.spec import Instruction

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPEC_PROGRAM = PROJECT_ROOT / "programs" / "spec_tests.asm"
SPEC_COMMANDS_COUNT = 4
SPEC_TOTAL_BYTES = 29
UNKNOWN_OPCODE = 63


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


def test_encode_spec_tests_bytes() -> None:
    """Проверяет точное совпадение байтов со всеми 4 тестами спецификации."""
    source = SPEC_PROGRAM.read_text(encoding="utf-8")
    instructions = parse_assembly(source)

    expected_bytes = [
        "0x74, 0x1B, 0x00, 0x00, 0x20, 0x1C, 0x00, 0x00",
        "0xE5, 0x87, 0x00, 0xFC, 0x07, 0x00",
        "0x9A, 0x80, 0x00, 0x68, 0x0E, 0x00",
        "0x5B, 0x22, 0x00, 0xC4, 0x09, 0x80, 0xAB, 0x00, 0x00",
    ]
    assert format_encoded_program(instructions) == "\n".join(expected_bytes)
    assert len(encode_program(instructions)) == SPEC_TOTAL_BYTES


def test_parse_negative_constant() -> None:
    """Проверяет кодирование отрицательной константы в дополнительном коде."""
    instructions = parse_assembly("mem[100] = -42")
    assert format_ir(instructions) == "A=52, B=-42, C=100"
    raw = encode_program(instructions)
    assert format_bytes(raw).startswith("0xB4, 0xF5")


def test_parse_syntax_error() -> None:
    """Проверяет диагностику синтаксической ошибки."""
    with pytest.raises(AssemblySyntaxError):
        parse_assembly("invalid instruction")


def test_parse_out_of_range_error() -> None:
    """Проверяет контроль границ 20-битного адреса и неизвестного опкода."""
    with pytest.raises(EncodingError):
        parse_assembly("mem[2000000] = 1")
    with pytest.raises(EncodingError):
        encode_instruction(Instruction(UNKNOWN_OPCODE, ()))


def test_cli_stage2_binary_and_test_mode(tmp_path: Path) -> None:
    """Проверяет запись бинарного файла, вывод размера и байтов в --test."""
    out_file = tmp_path / "spec.bin"
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    code = main(
        argv=["-i", str(SPEC_PROGRAM), "-o", str(out_file), "-t"],
        out_stream=out_buf,
        err_stream=err_buf,
    )
    assert code == EXIT_SUCCESS
    assert err_buf.getvalue() == ""
    assert out_file.exists()
    assert len(out_file.read_bytes()) == SPEC_TOTAL_BYTES
    output_text = out_buf.getvalue()
    assert f"Размер двоичного файла: {SPEC_TOTAL_BYTES} байт" in output_text
    assert "0x74, 0x1B, 0x00, 0x00, 0x20, 0x1C, 0x00, 0x00" in output_text
    assert "0x5B, 0x22, 0x00, 0xC4, 0x09, 0x80, 0xAB, 0x00, 0x00" in output_text


def test_cli_missing_input(tmp_path: Path) -> None:
    """Проверяет код ошибки при отсутствии входного файла."""
    err_buf = io.StringIO()
    code = main(
        argv=["-i", str(tmp_path / "none.asm"), "-o", str(tmp_path / "a.bin")],
        err_stream=err_buf,
    )
    assert code == EXIT_ERROR
    assert "Ошибка ассемблера" in err_buf.getvalue()
