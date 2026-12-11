from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

COLUMNS = [
    ("datum_tol", "Időszak kezdete"),
    ("datum_ig", "Időszak vége"),
    ("szolgaltato", "Szolgáltató"),
    ("tipus", "Típus"),
    ("hely", "Felhasználási hely"),
    ("osszeg", "Összeg"),
    ("penznem", "Pénznem"),
    ("szamlaszam", "Számlaszám"),
    ("biztonsag", "Biztonság"),
    ("cel", "Új fájl"),
    ("forras", "Eredeti fájl"),
    ("indok", "Megjegyzés"),
]


def _sheet(ws, rows: list[dict]) -> None:
    ws.append([label for _, label in COLUMNS])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append([row.get(key) for key, _ in COLUMNS])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for idx, (key, label) in enumerate(COLUMNS, start=1):
        width = max([len(label)] + [len(str(r.get(key) or "")) for r in rows])
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = min(width + 2, 60)


def write_report(path: Path, records: list[dict]) -> None:
    ok = sorted(
        (r for r in records if r["status"] == "ok"),
        key=lambda r: (r.get("datum_tol") or "", r.get("szolgaltato") or ""),
    )
    review = [r for r in records if r["status"] != "ok"]

    wb = Workbook()
    _sheet(wb.active, ok)
    wb.active.title = "Számlák"
    _sheet(wb.create_sheet("Ellenőrzendő"), review)
    wb.save(path)
