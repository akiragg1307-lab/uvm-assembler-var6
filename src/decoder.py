"""Декодер машинного кода УВМ обратно в промежуточное представление."""

from typing import Sequence

from src.errors import EncodingError
from src.spec import (
    ADDR_BITS,
    ASHR_B_SHIFT,
    ASHR_C_SHIFT,
    ASHR_D_SHIFT,
    CONST_BITS,
    INSTRUCTION_SIZES,
    LOAD_B_SHIFT,
    LOAD_C_SHIFT,
    MEM_B_SHIFT,
    MEM_C_SHIFT,
    OPCODE_ASHR,
    OPCODE_LOAD_CONST,
    OPCODE_MASK,
    OPCODE_READ_MEM,
    OPCODE_WRITE_MEM,
    Instruction,
)

BYTE_ORDER = "little"
CONST_MASK = (1 << CONST_BITS) - 1
CONST_SIGN_BIT = 1 << (CONST_BITS - 1)
CONST_MODULO = 1 << CONST_BITS
ADDR_MASK = (1 << ADDR_BITS) - 1
FIRST_BYTE_INDEX = 0


def _sign_extend_const(raw_value: int) -> int:
    """Выполняет знаковое расширение 31-битной константы."""
    if raw_value & CONST_SIGN_BIT:
        return raw_value - CONST_MODULO
    return raw_value


def _decode_load_const(word: int) -> Instruction:
    """Декодирует 8-байтную команду загрузки константы (A=52)."""
    raw_const = (word >> LOAD_B_SHIFT) & CONST_MASK
    const_val = _sign_extend_const(raw_const)
    addr = (word >> LOAD_C_SHIFT) & ADDR_MASK
    return Instruction(OPCODE_LOAD_CONST, (("B", const_val), ("C", addr)))


def _decode_mem_op(opcode: int, word: int) -> Instruction:
    """Декодирует 6-байтную команду чтения (A=37) или записи (A=26)."""
    field_b = (word >> MEM_B_SHIFT) & ADDR_MASK
    field_c = (word >> MEM_C_SHIFT) & ADDR_MASK
    return Instruction(opcode, (("B", field_b), ("C", field_c)))


def _decode_ashr(word: int) -> Instruction:
    """Декодирует 9-байтную команду арифметического сдвига вправо (A=27)."""
    field_b = (word >> ASHR_B_SHIFT) & ADDR_MASK
    field_c = (word >> ASHR_C_SHIFT) & ADDR_MASK
    field_d = (word >> ASHR_D_SHIFT) & ADDR_MASK
    return Instruction(
        OPCODE_ASHR,
        (("B", field_b), ("C", field_c), ("D", field_d)),
    )


def peek_instruction_size(first_byte: int) -> int:
    """Определяет размер команды в байтах по её первому байту."""
    opcode = first_byte & OPCODE_MASK
    if opcode not in INSTRUCTION_SIZES:
        raise EncodingError(f"Неизвестный код операции в бинарнике: {opcode}")
    return INSTRUCTION_SIZES[opcode]


def decode_instruction(chunk: Sequence[int]) -> Instruction:
    """Декодирует последовательность байтов в инструкцию IR."""
    if not chunk:
        raise EncodingError("Пустой буфер команды при декодировании")
    opcode = chunk[FIRST_BYTE_INDEX] & OPCODE_MASK
    expected_size = peek_instruction_size(chunk[FIRST_BYTE_INDEX])
    if len(chunk) != expected_size:
        raise EncodingError(
            f"Недостаточно байт для команды A={opcode}: "
            f"ожидалось {expected_size}, получено {len(chunk)}"
        )
    word = int.from_bytes(bytes(chunk), byteorder=BYTE_ORDER)
    if opcode == OPCODE_LOAD_CONST:
        return _decode_load_const(word)
    if opcode in (OPCODE_READ_MEM, OPCODE_WRITE_MEM):
        return _decode_mem_op(opcode, word)
    return _decode_ashr(word)
