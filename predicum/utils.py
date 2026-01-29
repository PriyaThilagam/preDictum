import os
from typing import Iterable, List


def ensure_dir(path: str) -> None:
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)


def format_bullets(lines: Iterable[str], indent: int = 2) -> str:
    pad = " " * indent
    return "\n".join(f"{pad}- {x}" for x in lines)


def clamp(n: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, n))
