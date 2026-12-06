"""Тесты этапа 5: три программы поэлементного сдвига векторов длины 8."""

import json
from pathlib import Path
from typing import List

import pytest

from src.assembler import assemble_file
from src.interpreter import EXIT_SUCCESS, main

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROGRAMS_DIR = PROJECT_ROOT / "programs"

VEC1_START = 500
VEC1_END = 507
VEC2_START = 510
VEC2_END = 517
VECTOR_BYTES_SIZE = 264
INCLUSIVE_STEP = 1

VECTOR_CASES = [
    (
        "vector_ashr_positive.asm",
        [128, 128, 3, 64, 32, 25, 0, 128],
        [1, 3, 2, 0, 4, 2, 3, 5],
    ),
    (
        "vector_ashr_negative.asm",
        [-128, -128, -4, -1, -64, -25, -1, -128],
        [1, 3, 2, 4, 0, 2, 3, 5],
    ),
    (
        "vector_ashr_mixed.asm",
        [0, -2, 16, -17, 6250, -6250, 0, -1],
        [5, 2, 1, 1, 4, 4, 1, 1],
    ),
]


@pytest.mark.parametrize(
    ("filename", "expected_vec1", "expected_vec2"),
    VECTOR_CASES,
)
def test_vector_ashr_programs(
    tmp_path: Path,
    filename: str,
    expected_vec1: List[int],
    expected_vec2: List[int],
) -> None:
    """Ассемблирует и исполняет пример задачи, проверяя JSON-дамп памяти."""
    src_file = PROGRAMS_DIR / filename
    bin_file = tmp_path / f"{src_file.stem}.bin"
    dump_file = tmp_path / f"{src_file.stem}_dump.json"

    binary = assemble_file(src_file, bin_file)
    assert len(binary) == VECTOR_BYTES_SIZE

    code = main(
        argv=[
            "-i",
            str(bin_file),
            "-o",
            str(dump_file),
            "-r",
            f"{VEC1_START}:{VEC2_END}",
        ]
    )
    assert code == EXIT_SUCCESS

    dump = json.loads(dump_file.read_text(encoding="utf-8"))
    actual_vec1 = [
        dump["memory"][str(addr)]
        for addr in range(VEC1_START, VEC1_END + INCLUSIVE_STEP)
    ]
    actual_vec2 = [
        dump["memory"][str(addr)]
        for addr in range(VEC2_START, VEC2_END + INCLUSIVE_STEP)
    ]
    assert actual_vec1 == expected_vec1
    assert actual_vec2 == expected_vec2
