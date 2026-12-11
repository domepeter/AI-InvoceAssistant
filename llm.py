import os
from datetime import date
from decimal import Decimal
from typing import Literal

from langchain.chat_models import init_chat_model
from pydantic import BaseModel, Field

from streets import known_streets

MAX_CHARS = 20000

SYSTEM_PROMPT = (
    "Magyar (esetleg angol) számlákból nyersz ki adatokat. "
    "Csak a megadott szövegben szereplő adatot add vissza. "
    "Ha egy adat nem szerepel egyértelműen, hagyd null-on, ne találj ki semmit. "
    "Az időszak a számla elszámolási (teljesítési) időszaka, nem a kiállítás vagy "
    "fizetési határidő. A felhasználási hely az a cím, ahol a szolgáltatást használják "
    "(mérőhely / szolgáltatási cím), nem a levelezési vagy számlázási cím. A végösszeg a fizetendő bruttó összeg. "
    "A 'biztonsag' 0 és 1 közötti saját becslésed arról, mennyire megbízható az eredmény."
)


class Szamla(BaseModel):
    szolgaltato: str = Field(description="A számlakibocsátó rövid neve")
    szamla_tipus: Literal["áram", "gáz", "víz", "internet", "mobil", "biztosítás", "egyéb"]
    idoszak_tol: date | None = Field(description="Elszámolási időszak kezdete")
    idoszak_ig: date | None = Field(description="Elszámolási időszak vége")
    vegosszeg: Decimal | None = Field(description="Fizetendő bruttó végösszeg")
    penznem: str = "HUF"
    szamlaszam: str | None = None
    felhasznalasi_hely: str | None = Field(
        default=None,
        description="A felhasználási / szolgáltatási hely utcájának neve az utca típusával "
        "(pl. 'Példa utca'), irányítószám, város és házszám nélkül; nem a számlázási vagy a szolgáltató címe",
    )
    biztonsag: float = Field(ge=0, le=1)


_extractor = None


def _get_extractor():
    global _extractor
    if _extractor is None:
        model = init_chat_model(os.getenv("SZAMLA_MODEL", "openai:gpt-5-mini"))
        _extractor = model.with_structured_output(Szamla)
    return _extractor


def extract_invoice(text: str) -> Szamla:
    streets = ", ".join(known_streets())
    messages = [
        ("system", SYSTEM_PROMPT + f" A felhasználási hely csak ezen utcák egyike lehet: {streets}. "
         "Válaszd azt, amelyik a számlán szerepel; ha egyik sem szerepel, hagyd null-on."),
        ("user", text[:MAX_CHARS]),
    ]
    return _get_extractor().invoke(messages)
