import argparse
import hashlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from extract import extract_text
from llm import extract_invoice
from organize import amount_in_text, copy_file, review_path, target_path
from report import write_report

SUPPORTED = {".pdf", ".jpg", ".jpeg", ".png"}


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def process(
    src: Path, out_root: Path, min_conf: float, dry_run: bool, digest: str,
    delete_source: bool = False,
) -> dict:
    record = {"hash": digest, "forras": str(src), "status": "ok", "indok": ""}
    reasons = []
    szamla = None

    try:
        text = extract_text(src)
        if not text.strip():
            reasons.append("nincs kinyerhető szöveg (OCR hiányzik vagy sikertelen)")
        else:
            szamla = extract_invoice(text)
    except Exception as exc:
        reasons.append(f"hiba: {exc}")

    if szamla is not None:
        record.update(
            datum_tol=szamla.idoszak_tol.isoformat() if szamla.idoszak_tol else None,
            datum_ig=szamla.idoszak_ig.isoformat() if szamla.idoszak_ig else None,
            szolgaltato=szamla.szolgaltato,
            tipus=szamla.szamla_tipus,
            osszeg=float(szamla.vegosszeg) if szamla.vegosszeg is not None else None,
            penznem=szamla.penznem,
            szamlaszam=szamla.szamlaszam,
            hely=szamla.felhasznalasi_hely,
            biztonsag=szamla.biztonsag,
        )
        if szamla.vegosszeg is None or szamla.vegosszeg <= 0:
            reasons.append("hiányzó vagy érvénytelen összeg")
        elif not amount_in_text(szamla.vegosszeg, text):
            reasons.append("az összeg nem található a szövegben")
        if not szamla.idoszak_tol or not szamla.idoszak_ig:
            reasons.append("hiányzó időszak")
        elif szamla.idoszak_ig < szamla.idoszak_tol:
            reasons.append("az időszak vége a kezdete előtt van")
        if szamla.biztonsag < min_conf:
            reasons.append(f"alacsony biztonság ({szamla.biztonsag:.2f})")

    if reasons:
        record["status"] = "ellenorzendo"
        record["indok"] = "; ".join(reasons)
        dst = review_path(out_root, src, digest)
    else:
        dst = target_path(out_root, src, szamla)

    record["cel"] = str(dst)
    if not dry_run:
        copy_file(src, dst)
        # csak sikeres feldolgozás után, és csak ha a másolat bájtra azonos
        if delete_source and record["status"] == "ok":
            if file_hash(dst) == digest:
                src.unlink()
                record["forras_torolve"] = True
            else:
                record["indok"] = "a másolat ellenőrzése sikertelen, az eredeti megmaradt"
    return record


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Számlák rendszerezése")
    parser.add_argument("--in", dest="inp", required=True, type=Path, help="bemeneti mappa")
    parser.add_argument("--out", required=True, type=Path, help="kimeneti mappa")
    parser.add_argument("--dry-run", action="store_true", help="nem másol, nem ment")
    parser.add_argument("--limit", type=int, help="legfeljebb ennyi új fájl feldolgozása")
    parser.add_argument(
        "--delete-source", action="store_true",
        help="a sikeresen feldolgozott számla eredetijének törlése a bemeneti mappából",
    )
    parser.add_argument(
        "--retry-review", action="store_true",
        help="az 'ellenőrzendő' számlák újrafeldolgozása (újra LLM-hívással)",
    )
    parser.add_argument(
        "--min-confidence", type=float,
        default=float(os.getenv("SZAMLA_MIN_CONFIDENCE", "0.7")),
    )
    args = parser.parse_args()

    state_file = args.out / "state.json"
    state: dict[str, dict] = {}
    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf-8"))

    files = sorted(p for p in args.inp.rglob("*") if p.suffix.lower() in SUPPORTED)
    out_resolved = args.out.resolve()
    done = skipped = 0
    for src in files:
        if src.resolve().is_relative_to(out_resolved):
            continue  # a kimeneti mappa tartalmát nem dolgozzuk fel újra
        digest = file_hash(src)
        prev = state.get(digest)
        retry = args.retry_review and prev and prev.get("status") != "ok"
        if prev and not retry and not Path(prev.get("cel", "")).is_file():
            print(f"[újrafeldolgozás] {src.name}: a korábbi cél hiányzik ({prev.get('cel', '?')})")
            prev = None
        if retry:
            print(f"[újrapróbálás] {src.name}: korábban ellenőrzendő volt")
            old = Path(prev.get("cel", ""))
            if not args.dry_run and old.is_file():
                old.unlink()  # a régi ellenőrzendő másolat helyét az új eredmény veszi át
            prev = None
        if prev:
            skipped += 1
            print(f"[már feldolgozva] {src.name} -> {prev.get('cel', '?')} ({prev.get('status')})")
            if args.delete_source and not args.dry_run and prev.get("status") == "ok":
                dst = Path(prev.get("cel", ""))
                if dst.is_file() and file_hash(dst) == digest:
                    src.unlink()
                    print(f"  eredeti törölve: {src.name}")
                else:
                    print("  az eredeti megmaradt: a korábbi másolat nem található vagy eltér")
            continue
        if args.limit is not None and done >= args.limit:
            break
        record = process(
            src, args.out, args.min_confidence, args.dry_run, digest, args.delete_source
        )
        done += 1
        print(f"[{record['status']}] {src.name} -> {record['cel']} {record['indok']}")
        if not args.dry_run:
            state[digest] = record
            args.out.mkdir(parents=True, exist_ok=True)
            state_file.write_text(
                json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    if not args.dry_run and state:
        write_report(args.out / "szamlak.xlsx", list(state.values()))
    print(f"Kész: {done} új fájl feldolgozva, {skipped} már feldolgozott kihagyva ({len(files)} talált).")


if __name__ == "__main__":
    main()
