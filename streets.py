import os
import re
import unicodedata

DEFAULT_STREETS = "Kárpát utca,Ronyva utca,Regős utca,Szép utca,Tutaj utca"


def known_streets() -> list[str]:
    """A számlákon előforduló ismert utcák (SZAMLA_UTCAK a .env-ben, vesszővel elválasztva)."""
    raw = os.getenv("SZAMLA_UTCAK", DEFAULT_STREETS)
    return [s.strip() for s in raw.split(",") if s.strip()]


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def match_street(address: str | None) -> str | None:
    """Az ismert utcák közül az, amelynek a neve szerepel a címben (ékezet- és kisbetű-függetlenül)."""
    if not address:
        return None
    tokens = set(re.findall(r"\w+", _fold(address)))
    for street in known_streets():
        name = _fold(street).split()[0]
        if name in tokens:
            return street
    return None
