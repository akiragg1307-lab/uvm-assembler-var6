"""Тесты декодера, объединённой памяти и интерпретатора УВМ (этап 3)."""

import io
import json
from pathlib import Path

import pytest

from src.assembler import assemble_file
from src.decoder import decode_instruction
from src.encoder import encode_instruction
from src.errors import EncodingError, RuntimeUvmError
from src.interpreter import EXIT_ERROR, EXIT_SUCCESS, VirtualMachine, main
from src.parser import parse_assembly

PROJECT_ROOT = Path(__file__).resolve().parent.parent
COPY_PROGRAM = PROJECT_ROOT / "programs" / "copy_array.asm"
SPEC_PROGRAM = PROJECT_ROOT / "programs" / "spec_tests.asm"
ASHR_PROGRAM = PROJECT_ROOT / "programs" / "test_ashr.asm"

EXPECTED_COPIED = [11, -22, 333, 0, 4096]
EXPECTED_ASHR = [16, -4, -4, -77]
DEST_START = 510
DEST_END = 514
ASHR_RES_START = 530
ASHR_RES_END = 533
SMALL_MEM_SIZE = 4
FIRST_BYTE_CODE = 0x74
SAMPLE_ADDR = 500
SAMPLE_CONST = 109


def test_decode_roundtrip_all_spec_instructions() -> None:
    """Проверяет обратимость кодирования и декодирования всех 4 команд."""
    source = SPEC_PROGRAM.read_text(encoding="utf-8")
    instructions = parse_assembly(source)
    for inst in instructions:
        encoded = encode_instruction(inst)
        decoded = decode_instruction(encoded)
        assert decoded == inst


def test_decode_invalid_chunks() -> None:
    """Проверяет ошибки декодирования пустого и обрезанного буфера."""
    with pytest.raises(EncodingError):
        decode_instruction(b"")
    with pytest.raises(EncodingError):
        decode_instruction(bytes([FIRST_BYTE_CODE]))


def test_unified_memory_holds_code_and_data() -> None:
    """Проверяет, что код программы и данные находятся в единой памяти."""
    instructions = parse_assembly("mem[500] = 109")
    binary = encode_instruction(instructions[0])
    vm = VirtualMachine()
    vm.load_program(binary)
    assert bytes(vm.memory[:len(binary)]) == binary
    vm.run()
    assert vm.read_cell(SAMPLE_ADDR) == SAMPLE_CONST


def test_copy_array_program_cli(tmp_path: Path) -> None:
    """Проверяет копирование массива и корректность JSON-дампа памяти."""
    bin_file = tmp_path / "copy.bin"
    dump_file = tmp_path / "copy_dump.json"
    assemble_file(COPY_PROGRAM, bin_file)

    err_buf = io.StringIO()
    code = main(
        argv=[
            "-i",
            str(bin_file),
            "-o",
            str(dump_file),
            "-r",
            f"{DEST_START}:{DEST_END}",
        ],
        err_stream=err_buf,
    )
    assert code == EXIT_SUCCESS
    assert err_buf.getvalue() == ""

    dump = json.loads(dump_file.read_text(encoding="utf-8"))
    actual = [
        dump["memory"][str(addr)]
        for addr in range(DEST_START, DEST_END + 1)
    ]
    assert actual == EXPECTED_COPIED


def test_interpreter_error_handling(tmp_path: Path) -> None:
    """Проверяет обработку ошибок диапазона и переполнения памяти."""
    vm = VirtualMachine(memory_size=SMALL_MEM_SIZE)
    with pytest.raises(RuntimeUvmError):
        vm.load_program(bytes(SMALL_MEM_SIZE + 1))

    err_buf = io.StringIO()
    code = main(
        argv=["-i", str(tmp_path / "x.bin"), "-o", str(tmp_path / "d.json"),
              "-r", "bad_range"],
        err_stream=err_buf,
    )
    assert code == EXIT_ERROR
    assert "Ошибка интерпретатора" in err_buf.getvalue()


def test_ashr_alu_program(tmp_path: Path) -> None:
    """Проверяет арифметический сдвиг вправо на положительных и отр. числах."""
    bin_file = tmp_path / "ashr.bin"
    dump_file = tmp_path / "ashr_dump.json"
    assemble_file(ASHR_PROGRAM, bin_file)

    code = main(
        argv=[
            "-i",
            str(bin_file),
            "-o",
            str(dump_file),
            "-r",
            f"{ASHR_RES_START}-{ASHR_RES_END}",
        ]
    )
    assert code == EXIT_SUCCESS
    dump = json.loads(dump_file.read_text(encoding="utf-8"))
    actual = [
        dump["memory"][str(addr)]
        for addr in range(ASHR_RES_START, ASHR_RES_END + 1)
    ]
    assert actual == EXPECTED_ASHR


def test_ashr_negative_shift_raises(tmp_path: Path) -> None:
    """Проверяет ошибку при отрицательной величине сдвига."""
    src_file = tmp_path / "neg_shift.asm"
    bin_file = tmp_path / "neg_shift.bin"
    src_file.write_text(
        "mem[500] = 16\nmem[501] = -1\nmem[502] = 500\n"
        "mem[503] = mem[mem[502]] >> mem[501]\n",
        encoding="utf-8",
    )
    assemble_file(src_file, bin_file)
    vm = VirtualMachine()
    vm.load_program(bin_file.read_bytes())
    with pytest.raises(RuntimeUvmError):
        vm.run()
