"""Спецификация системы команд учебной виртуальной машины (вариант 6)."""

from dataclasses import dataclass
from typing import Dict, Tuple

from src.errors import EncodingError

OPCODE_LOAD_CONST = 52
OPCODE_READ_MEM = 37
OPCODE_WRITE_MEM = 26
OPCODE_ASHR = 27

OPCODE_BITS = 6
OPCODE_MASK = (1 << OPCODE_BITS) - 1

SIZE_LOAD_CONST = 8
SIZE_READ_MEM = 6
SIZE_WRITE_MEM = 6
SIZE_ASHR = 9

CONST_BITS = 31
ADDR_BITS = 20

MIN_SIGNED_CONST = -(1 << (CONST_BITS - 1))
MAX_SIGNED_CONST = (1 << (CONST_BITS - 1)) - 1
MIN_ADDRESS = 0
MAX_ADDRESS = (1 << ADDR_BITS) - 1

LOAD_B_SHIFT = 6
LOAD_C_SHIFT = 37
MEM_B_SHIFT = 6
MEM_C_SHIFT = 26
ASHR_B_SHIFT = 6
ASHR_C_SHIFT = 26
ASHR_D_SHIFT = 46

INSTRUCTION_SIZES: Dict[int, int] = {
    OPCODE_LOAD_CONST: SIZE_LOAD_CONST,
    OPCODE_READ_MEM: SIZE_READ_MEM,
    OPCODE_WRITE_MEM: SIZE_WRITE_MEM,
    OPCODE_ASHR: SIZE_ASHR,
}


@dataclass(frozen=True)
class Instruction:
    """Промежуточное представление одной команды УВМ."""

    opcode: int
    fields: Tuple[Tuple[str, int], ...]

    def as_dict(self) -> Dict[str, int]:
        """Возвращает поля команды в виде словаря (включая поле A)."""
        result: Dict[str, int] = {"A": self.opcode}
        for name, value in self.fields:
            result[name] = value
        return result

    def format_fields(self) -> str:
        """Форматирует команду в виде 'A=..., B=..., ...'."""
        parts = [f"A={self.opcode}"]
        parts.extend(f"{name}={value}" for name, value in self.fields)
        return ", ".join(parts)


def validate_address(value: int, field_name: str) -> None:
    """Проверяет, что адрес укладывается в 20-битное беззнаковое поле."""
    if value < MIN_ADDRESS or value > MAX_ADDRESS:
        raise EncodingError(
            f"Адрес поля {field_name}={value} вне диапазона "
            f"[{MIN_ADDRESS}, {MAX_ADDRESS}]"
        )


def validate_constant(value: int) -> None:
    """Проверяет, что константа укладывается в 31-битное знаковое поле."""
    if value < MIN_SIGNED_CONST or value > MAX_SIGNED_CONST:
        raise EncodingError(
            f"Константа B={value} вне диапазона "
            f"[{MIN_SIGNED_CONST}, {MAX_SIGNED_CONST}]"
        )
