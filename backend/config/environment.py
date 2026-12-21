"""Load literal KEY=VALUE .env entries; process environment values win.

Blank lines and full-line comments are ignored. Matching outer quotes are
optional. Values are literal: no interpolation, shell execution or escape rules.
"""
import os
import re
from pathlib import Path


def load_environment(path=None):
    path = Path(path) if path else Path(__file__).resolve().parents[1] / ".env"
    if not path.is_file():
        return
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid .env entry on line {number}.")
        if value[:1] in ("'", '"'):
            if len(value) < 2 or value[-1] != value[0]:
                raise ValueError(f"Unclosed .env quote on line {number}.")
            value = value[1:-1]
        os.environ.setdefault(key, value)
