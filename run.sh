#!/usr/bin/env sh
set -eu
mode="${1:-help}"
if [ "$mode" = "asm" ]; then
    shift
    python3 -m src.assembler "$@"
elif [ "$mode" = "run" ]; then
    shift
    python3 -m src.interpreter "$@"
elif [ "$mode" = "test" ]; then
    python3 -m pytest -v
else
    echo "Usage: ./run.sh [asm|run|test] [args...]"
fi
