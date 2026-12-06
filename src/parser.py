"""Парсер алгебраического языка ассемблера УВМ (вариант 6)."""

import re
from typing import List, Optional

from src.errors import AssemblySyntaxError
from src.spec import (
    OPCODE_ASHR,
    OPCODE_LOAD_CONST,
    OPCODE_READ_MEM,
    OPCODE_WRITE_MEM,
    Instruction,
    validate_address,
    validate_constant,
)

COMMENT_PREFIX = "#"
FIRST_LINE = 1
GROUP_ONE = 1
GROUP_TWO = 2
GROUP_THREE = 3

ASHR_PATTERN = re.compile(
    r"^mem\[\s*(\d+)\s*\]\s*=\s*"
    r"mem\[\s*mem\[\s*(\d+)\s*\]\s*\]\s*>>\s*mem\[\s*(\d+)\s*\]$"
)
READ_PATTERN = re.compile(
    r"^mem\[\s*(\d+)\s*\]\s*=\s*mem\[\s*mem\[\s*(\d+)\s*\]\s*\]$"
)
WRITE_PATTERN = re.compile(
    r"^mem\[\s*mem\[\s*(\d+)\s*\]\s*\]\s*=\s*mem\[\s*(\d+)\s*\]$"
)
LOAD_PATTERN = re.compile(
    r"^mem\[\s*(\d+)\s*\]\s*=\s*([+-]?\d+)$"
)


def _strip_comment(line: str) -> str:
    """Удаляет комментарий и крайние пробельные символы из строки."""
    if COMMENT_PREFIX in line:
        line = line.split(COMMENT_PREFIX, GROUP_ONE)[0]
    return line.strip()


def _parse_ashr(text: str) -> Optional[Instruction]:
    """Разбирает команду арифметического сдвига вправо."""
    match = ASHR_PATTERN.match(text)
    if match is None:
        return None
    dst = int(match.group(GROUP_ONE))
    src_ptr = int(match.group(GROUP_TWO))
    shift_addr = int(match.group(GROUP_THREE))
    validate_address(dst, "B")
    validate_address(src_ptr, "C")
    validate_address(shift_addr, "D")
    return Instruction(
        OPCODE_ASHR,
        (("B", dst), ("C", src_ptr), ("D", shift_addr)),
    )


def _parse_read(text: str) -> Optional[Instruction]:
    """Разбирает команду косвенного чтения из памяти."""
    match = READ_PATTERN.match(text)
    if match is None:
        return None
    dst = int(match.group(GROUP_ONE))
    src_ptr = int(match.group(GROUP_TWO))
    validate_address(src_ptr, "B")
    validate_address(dst, "C")
    return Instruction(OPCODE_READ_MEM, (("B", src_ptr), ("C", dst)))


def _parse_write(text: str) -> Optional[Instruction]:
    """Разбирает команду косвенной записи в память."""
    match = WRITE_PATTERN.match(text)
    if match is None:
        return None
    dst_ptr = int(match.group(GROUP_ONE))
    src = int(match.group(GROUP_TWO))
    validate_address(src, "B")
    validate_address(dst_ptr, "C")
    return Instruction(OPCODE_WRITE_MEM, (("B", src), ("C", dst_ptr)))


def _parse_load(text: str) -> Optional[Instruction]:
    """Разбирает команду загрузки константы в память."""
    match = LOAD_PATTERN.match(text)
    if match is None:
        return None
    dst = int(match.group(GROUP_ONE))
    const_val = int(match.group(GROUP_TWO))
    validate_constant(const_val)
    validate_address(dst, "C")
    return Instruction(OPCODE_LOAD_CONST, (("B", const_val), ("C", dst)))


_LINE_PARSERS = (_parse_ashr, _parse_read, _parse_write, _parse_load)


def parse_line(line: str, line_number: int) -> Optional[Instruction]:
    """Разбирает одну строку программы в промежуточное представление."""
    cleaned = _strip_comment(line)
    if not cleaned:
        return None
    for handler in _LINE_PARSERS:
        instruction = handler(cleaned)
        if instruction is not None:
            return instruction
    raise AssemblySyntaxError(
        f"Синтаксическая ошибка в строке {line_number}: '{cleaned}'"
    )


def parse_assembly(source_text: str) -> List[Instruction]:
    """Преобразует исходный текст на языке ассемблера в список команд IR."""
    instructions: List[Instruction] = []
    for line_num, raw_line in enumerate(
        source_text.splitlines(),
        start=FIRST_LINE,
    ):
        instruction = parse_line(raw_line, line_num)
        if instruction is not None:
            instructions.append(instruction)
    return instructions


def format_ir(instructions: List[Instruction]) -> str:
    """Форматирует список команд IR для вывода в режиме тестирования."""
    return "\n".join(inst.format_fields() for inst in instructions)
