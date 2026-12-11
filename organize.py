import re
import shutil
from decimal import Decimal
from pathlib import Path

from llm import Szamla

REVIEW_DIR = "_ellenorzendo"


def _safe(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\s]+', "_", name).strip("._") or "ismeretlen"


def _unique(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while True:
        candidate = path.with_name(f"{path.stem}_{n}{path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def target_path(out_root: Path, src: Path, s: Szamla) -> Path:
    year = str(s.idoszak_tol.year) if s.idoszak_tol else "ismeretlen_ev"
    month = f"{s.idoszak_tol:%Y-%m}" if s.idoszak_tol else "ismeretlen"
    amount = f"{int(s.vegosszeg)}{_safe(s.penznem)}" if s.vegosszeg is not None else "ismeretlen"
    name = f"{month}_{_safe(s.szolgaltato)}_{amount}{src.suffix.lower()}"
    return _unique(out_root / year / _safe(s.szamla_tipus) / name)


def review_path(out_root: Path, src: Path, file_hash: str) -> Path:
    return _unique(out_root / REVIEW_DIR / f"{file_hash[:8]}_{src.name}")


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def amount_in_text(amount: Decimal, text: str) -> bool:
    """Hallucináció-védelem: szerepel-e az összeg a nyers szövegben."""
    normalized = re.sub(r"[\s\u00a0.]", "", text)
    return str(int(amount)) in normalized
