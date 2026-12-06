"""Кодировщик инструкций УВМ из промежуточного в машинное представление."""

from typing import Dict, List

from src.errors import EncodingError
from src.spec import (
    ASHR_B_SHIFT,
    ASHR_C_SHIFT,
    ASHR_D_SHIFT,
    CONST_BITS,
    LOAD_B_SHIFT,
    LOAD_C_SHIFT,
    MEM_B_SHIFT,
    MEM_C_SHIFT,
    OPCODE_ASHR,
    OPCODE_LOAD_CONST,
    OPCODE_READ_MEM,
    OPCODE_WRITE_MEM,
    SIZE_ASHR,
    SIZE_LOAD_CONST,
    SIZE_READ_MEM,
    SIZE_WRITE_MEM,
    Instruction,
    validate_address,
    validate_constant,
)

BYTE_ORDER = "little"
CONST_MASK = (1 << CONST_BITS) - 1


def _encode_load_const(fields: Dict[str, int]) -> bytes:
    """Кодирует команду загрузки константы (A=52, 8 байт)."""
    const_val = fields["B"]
    addr = fields["C"]
    validate_constant(const_val)
    validate_address(addr, "C")
    encoded_const = const_val & CONST_MASK
    word = (
        OPCODE_LOAD_CONST
        | (encoded_const << LOAD_B_SHIFT)
        | (addr << LOAD_C_SHIFT)
    )
    return word.to_bytes(SIZE_LOAD_CONST, byteorder=BYTE_ORDER)


def _encode_mem_op(opcode: int, size: int, fields: Dict[str, int]) -> bytes:
    """Кодирует команду чтения (A=37) или записи (A=26) размером 6 байт."""
    field_b = fields["B"]
    field_c = fields["C"]
    validate_address(field_b, "B")
    validate_address(field_c, "C")
    word = opcode | (field_b << MEM_B_SHIFT) | (field_c << MEM_C_SHIFT)
    return word.to_bytes(size, byteorder=BYTE_ORDER)


def _encode_ashr(fields: Dict[str, int]) -> bytes:
    """Кодирует команду арифметического сдвига вправо (A=27, 9 байт)."""
    field_b = fields["B"]
    field_c = fields["C"]
    field_d = fields["D"]
    validate_address(field_b, "B")
    validate_address(field_c, "C")
    validate_address(field_d, "D")
    word = (
        OPCODE_ASHR
        | (field_b << ASHR_B_SHIFT)
        | (field_c << ASHR_C_SHIFT)
        | (field_d << ASHR_D_SHIFT)
    )
    return word.to_bytes(SIZE_ASHR, byteorder=BYTE_ORDER)


def encode_instruction(instruction: Instruction) -> bytes:
    """Преобразует одну команду IR в последовательность байтов УВМ."""
    fields = instruction.as_dict()
    opcode = instruction.opcode
    if opcode == OPCODE_LOAD_CONST:
        return _encode_load_const(fields)
    if opcode == OPCODE_READ_MEM:
        return _encode_mem_op(OPCODE_READ_MEM, SIZE_READ_MEM, fields)
    if opcode == OPCODE_WRITE_MEM:
        return _encode_mem_op(OPCODE_WRITE_MEM, SIZE_WRITE_MEM, fields)
    if opcode == OPCODE_ASHR:
        return _encode_ashr(fields)
    raise EncodingError(f"Неизвестный код операции: {opcode}")


def encode_program(instructions: List[Instruction]) -> bytes:
    """Кодирует список инструкций IR в единый двоичный образ программы."""
    return b"".join(encode_instruction(inst) for inst in instructions)


def format_bytes(chunk: bytes) -> str:
    """Форматирует последовательность байтов в виде '0x74, 0x1B, ...'."""
    return ", ".join(f"0x{byte:02X}" for byte in chunk)


def format_encoded_program(instructions: List[Instruction]) -> str:
    """Форматирует каждую команду программы в байтовом представлении."""
    lines = [format_bytes(encode_instruction(inst)) for inst in instructions]
    return "\n".join(lines)
