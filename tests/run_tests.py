"""Единый запуск автоматических тестов CryptoCore."""

import argparse
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    """Запускает выбранный набор тестов и возвращает exit code."""

    parser = argparse.ArgumentParser(
        description="Запуск тестов CryptoCore."
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--unit",
        action="store_true",
        help="Запустить только модульные тесты.",
    )

    group.add_argument(
        "--integration",
        action="store_true",
        help="Запустить только интеграционные тесты.",
    )

    parser.add_argument(
        "--fast",
        action="store_true",
        help="Исключить долгие тесты.",
    )

    parser.add_argument(
        "--coverage",
        action="store_true",
        help="Измерить покрытие кода.",
    )

    args = parser.parse_args()

    if args.unit:
        test_path = "tests/unit"
    elif args.integration:
        test_path = "tests/integration"
    else:
        test_path = "tests"

    command = [
        sys.executable,
        "-m",
        "pytest",
        test_path,
        "-v",
    ]

    if args.fast:
        command.extend([
            "-m",
            "not slow",
        ])

    if args.coverage:
        command.extend([
            "--cov=cryptocore",
            "--cov-report=term-missing",
            "--cov-report=html",
        ])

    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
    )

    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())