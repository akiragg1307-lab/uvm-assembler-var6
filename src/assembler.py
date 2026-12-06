"""CLI-приложение ассемблера УВМ (вариант 6)."""

import argparse
from pathlib import Path
import sys
from typing import Optional, Sequence, TextIO

from src.encoder import encode_program, format_encoded_program
from src.errors import UvmError
from src.parser import parse_assembly

EXIT_SUCCESS = 0
EXIT_ERROR = 1
UTF8_ENCODING = "utf-8"


def build_arg_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки ассемблера."""
    parser = argparse.ArgumentParser(
        prog="uvm-assembler",
        description="Ассемблер учебной виртуальной машины (вариант 6).",
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="Путь к исходному файлу с программой на языке ассемблера.",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="Путь к двоичному файлу-результату.",
    )
    parser.add_argument(
        "-t",
        "--test",
        action="store_true",
        help="Режим тестирования с выводом машинного кода в байтах.",
    )
    return parser


def assemble_file(input_path: Path, output_path: Path) -> bytes:
    """Ассемблирует исходный файл и записывает двоичный результат."""
    source_text = input_path.read_text(encoding=UTF8_ENCODING)
    instructions = parse_assembly(source_text)
    binary = encode_program(instructions)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(binary)
    return binary


def main(
    argv: Optional[Sequence[str]] = None,
    out_stream: Optional[TextIO] = None,
    err_stream: Optional[TextIO] = None,
) -> int:
    """Точка входа CLI ассемблера: генерирует бинарный код и отчёт."""
    out = out_stream if out_stream is not None else sys.stdout
    err = err_stream if err_stream is not None else sys.stderr
    args = build_arg_parser().parse_args(argv)
    try:
        source_text = args.input.read_text(encoding=UTF8_ENCODING)
        instructions = parse_assembly(source_text)
        binary = encode_program(instructions)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(binary)
        print(f"Размер двоичного файла: {len(binary)} байт", file=out)
        if args.test:
            print(format_encoded_program(instructions), file=out)
    except (UvmError, OSError) as exc:
        print(f"Ошибка ассемблера: {exc}", file=err)
        return EXIT_ERROR
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
