# src/main.py
from src.cli import process_args
from src.runner import run


if __name__ == "__main__":
    test_symbols = process_args()
    run(test_symbols=test_symbols)
