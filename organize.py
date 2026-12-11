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


UNKNOWN_PLACE = "_ismeretlen_hely"


def place_folder(address: str | None) -> str:
    """Az eltérő írásmódú, de azonos címek ugyanarra a mappanévre képződnek le."""
    if not address or not address.strip():
        return UNKNOWN_PLACE
    s = address.casefold()
    s = re.sub(r"magyarorsz[aá]g|\bhu\b|\bhungary\b", " ", s)
    s = re.sub(r"\b(utca|u)\b\.?", "utca", s)
    s = re.sub(r"\b\d{4}\b", " ", s)  # irányítószám
    s = re.sub(r"\b\d+[a-z]?(/\w+)?\b\.?", " ", s)  # házszám
    s = re.sub(r"\b(hrsz|hsz|sz[aá]m|em|ajt[oó]|[ée]p)\b\.?", " ", s)
    s = re.sub(r"[,;.\-/]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return UNKNOWN_PLACE
    return _safe(s.title())[:80]


def target_path(out_root: Path, src: Path, s: Szamla) -> Path:
    place = place_folder(s.felhasznalasi_hely)
    year = str(s.idoszak_tol.year) if s.idoszak_tol else "ismeretlen_ev"
    month = f"{s.idoszak_tol:%Y-%m}" if s.idoszak_tol else "ismeretlen"
    amount = f"{int(s.vegosszeg)}{_safe(s.penznem)}" if s.vegosszeg is not None else "ismeretlen"
    name = f"{month}_{_safe(s.szolgaltato)}_{amount}{src.suffix.lower()}"
    return _unique(out_root / place / year / _safe(s.szamla_tipus) / name)


def review_path(out_root: Path, src: Path, file_hash: str) -> Path:
    return _unique(out_root / REVIEW_DIR / f"{file_hash[:8]}_{src.name}")


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def amount_in_text(amount: Decimal, text: str) -> bool:
    """Hallucináció-védelem: szerepel-e az összeg a nyers szövegben."""
    normalized = re.sub(r"[\s\u00a0.]", "", text)
    return str(int(amount)) in normalized
