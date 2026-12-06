"""CLI-приложение ассемблера УВМ (вариант 6)."""

import argparse
from pathlib import Path
import sys
from typing import Optional, Sequence, TextIO

from src.errors import UvmError
from src.parser import format_ir, parse_assembly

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
        help="Режим тестирования с выводом результата на экран.",
    )
    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    out_stream: Optional[TextIO] = None,
    err_stream: Optional[TextIO] = None,
) -> int:
    """Точка входа CLI ассемблера (этап 1: разбор в IR)."""
    out = out_stream if out_stream is not None else sys.stdout
    err = err_stream if err_stream is not None else sys.stderr
    args = build_arg_parser().parse_args(argv)
    try:
        source_text = args.input.read_text(encoding=UTF8_ENCODING)
        instructions = parse_assembly(source_text)
        if args.test:
            print(format_ir(instructions), file=out)
    except (UvmError, OSError) as exc:
        print(f"Ошибка ассемблера: {exc}", file=err)
        return EXIT_ERROR
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
