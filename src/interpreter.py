"""Интерпретатор УВМ с объединённой памятью команд и данных (вариант 6)."""

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Dict, List, Optional, Sequence, TextIO, Tuple

from src.decoder import decode_instruction, peek_instruction_size
from src.errors import RuntimeUvmError, UvmError
from src.spec import (
    OPCODE_ASHR,
    OPCODE_LOAD_CONST,
    OPCODE_READ_MEM,
    OPCODE_WRITE_MEM,
    Instruction,
)

DEFAULT_MEMORY_SIZE = 65536
INITIAL_CELL_VALUE = 0
INITIAL_PC = 0
MIN_MEM_INDEX = 0
JSON_INDENT = 2
EXIT_SUCCESS = 0
EXIT_ERROR = 1
UTF8_ENCODING = "utf-8"
GROUP_START = 1
GROUP_END = 2
INCLUSIVE_OFFSET = 1

RANGE_PATTERN = re.compile(r"^\s*(\d+)\s*[:\-]\s*(\d+)\s*$")


class VirtualMachine:
    """Исполнитель программ УВМ на базе объединённой памяти команд и данных."""

    def __init__(self, memory_size: int = DEFAULT_MEMORY_SIZE) -> None:
        """Инициализирует единую память нулями и счётчик команд."""
        self.memory: List[int] = [INITIAL_CELL_VALUE] * memory_size
        self.program_size: int = INITIAL_PC
        self.pc: int = INITIAL_PC

    def _check_address(self, address: int) -> None:
        """Проверяет, что адрес находится в границах выделенной памяти."""
        if address < MIN_MEM_INDEX or address >= len(self.memory):
            raise RuntimeUvmError(
                f"Адрес {address} выходит за пределы памяти "
                f"[0, {len(self.memory) - INCLUSIVE_OFFSET}]"
            )

    def read_cell(self, address: int) -> int:
        """Читает целочисленное значение из ячейки объединённой памяти."""
        self._check_address(address)
        return self.memory[address]

    def write_cell(self, address: int, value: int) -> None:
        """Записывает целочисленное значение в ячейку объединённой памяти."""
        self._check_address(address)
        self.memory[address] = value

    def load_program(self, binary: bytes) -> None:
        """Загружает байты машинного кода в начало объединённой памяти."""
        if len(binary) > len(self.memory):
            raise RuntimeUvmError(
                f"Размер программы ({len(binary)} байт) "
                f"превышает объём памяти ({len(self.memory)})"
            )
        for index, byte_val in enumerate(binary):
            self.memory[index] = byte_val
        self.program_size = len(binary)
        self.pc = INITIAL_PC

    def _execute_ashr(self, fields: Dict[str, int]) -> None:
        """Выполняет побитовый арифметический сдвиг вправо (A=27)."""
        operand_addr = self.read_cell(fields["C"])
        left_val = self.read_cell(operand_addr)
        shift_val = self.read_cell(fields["D"])
        if shift_val < MIN_MEM_INDEX:
            raise RuntimeUvmError(
                f"Отрицательная величина сдвига: {shift_val}"
            )
        self.write_cell(fields["B"], left_val >> shift_val)

    def _execute_instruction(self, instruction: Instruction) -> None:
        """Выполняет одну декодированную инструкцию УВМ."""
        fields = instruction.as_dict()
        opcode = instruction.opcode
        if opcode == OPCODE_LOAD_CONST:
            self.write_cell(fields["C"], fields["B"])
            return
        if opcode == OPCODE_READ_MEM:
            indirect_addr = self.read_cell(fields["B"])
            self.write_cell(fields["C"], self.read_cell(indirect_addr))
            return
        if opcode == OPCODE_WRITE_MEM:
            target_addr = self.read_cell(fields["C"])
            self.write_cell(target_addr, self.read_cell(fields["B"]))
            return
        if opcode == OPCODE_ASHR:
            self._execute_ashr(fields)
            return
        raise RuntimeUvmError(f"Неподдерживаемая команда A={opcode}")

    def run(self) -> int:
        """Выполняет основной цикл: выборка, декодирование, исполнение."""
        executed = INITIAL_PC
        while self.pc < self.program_size:
            size = peek_instruction_size(self.memory[self.pc])
            end_pc = self.pc + size
            if end_pc > self.program_size:
                raise RuntimeUvmError(
                    f"Обрезанная команда по адресу {self.pc}"
                )
            chunk = self.memory[self.pc:end_pc]
            instruction = decode_instruction(chunk)
            self.pc = end_pc
            self._execute_instruction(instruction)
            executed += INCLUSIVE_OFFSET
        return executed

    def dump_range(self, start: int, end: int) -> Dict[str, object]:
        """Формирует словарь дампа памяти для диапазона [start, end]."""
        if start > end:
            raise RuntimeUvmError(
                f"Начало диапазона ({start}) больше конца ({end})"
            )
        self._check_address(start)
        self._check_address(end)
        cells = {
            str(addr): self.memory[addr]
            for addr in range(start, end + INCLUSIVE_OFFSET)
        }
        return {"range": {"start": start, "end": end}, "memory": cells}


def parse_range(spec: str) -> Tuple[int, int]:
    """Разбирает строку диапазона адресов вида 'start:end' или 'start-end'."""
    match = RANGE_PATTERN.match(spec)
    if match is None:
        raise RuntimeUvmError(
            f"Некорректный формат диапазона '{spec}'. "
            "Ожидается 'начало:конец' или 'начало-конец'."
        )
    return int(match.group(GROUP_START)), int(match.group(GROUP_END))


def build_arg_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки интерпретатора."""
    parser = argparse.ArgumentParser(
        prog="uvm-interpreter",
        description="Интерпретатор учебной виртуальной машины (вариант 6).",
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="Путь к бинарному файлу с программой УВМ.",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="Путь к JSON-файлу для сохранения дампа памяти.",
    )
    parser.add_argument(
        "-r",
        "--range",
        required=True,
        dest="mem_range",
        help="Диапазон адресов памяти для дампа (например, 500:520).",
    )
    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    err_stream: Optional[TextIO] = None,
) -> int:
    """Точка входа CLI интерпретатора: выполняет бинарник и пишет JSON-дамп."""
    err = err_stream if err_stream is not None else sys.stderr
    args = build_arg_parser().parse_args(argv)
    try:
        start, end = parse_range(args.mem_range)
        binary = args.input.read_bytes()
        vm = VirtualMachine()
        vm.load_program(binary)
        vm.run()
        dump_data = vm.dump_range(start, end)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(dump_data, indent=JSON_INDENT, ensure_ascii=False)
            + "\n",
            encoding=UTF8_ENCODING,
        )
    except (UvmError, OSError) as exc:
        print(f"Ошибка интерпретатора: {exc}", file=err)
        return EXIT_ERROR
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
