# szamla-agent

Számlák (PDF/JPG/PNG) rendszerezése: szövegkinyerés, LLM-es adatkinyerés
(szolgáltató, időszak, összeg), másolás `év\típus\` mappákba, Excel riport.
Az eredeti fájlok nem változnak, csak másolat készül.

## Használat

```powershell
uv sync                      # (opcionális OCR-hez: uv sync --extra ocr)
copy .env.example .env       # majd írd be az OPENAI_API_KEY-t
uv run python main.py --in D:\szamlak --out D:\rendezett --dry-run --limit 10
uv run python main.py --in D:\szamlak --out D:\rendezett
```

- `--dry-run`: csak kiírja, mit tenne (az LLM-et így is hívja).
- `--limit N`: legfeljebb N új fájlt dolgoz fel (kis mintához).
- `--retry-review`: az `_ellenorzendo` számlák újrafeldolgozása (újra LLM-hívás; pl. modellváltás után).
- `--delete-source`: a **sikeresen** feldolgozott számla eredetijét törli a bemeneti
  mappából, de csak a másolat bájtra pontos ellenőrzése után. Az `_ellenorzendo`
  fájlok és a `--dry-run` futás eredetijét nem törli.
- Újrafuttatható: a már feldolgozott fájlokat (hash alapján) kihagyja.
- Kimenet: `<out>\<utca>\<év>\<típus>\...` (ismeretlen cím: `_ismeretlen_hely`), `<out>\_ellenorzendo\` (bizonytalan esetek),
  `<out>\szamlak.xlsx` (riport), `<out>\state.json` (feldolgozási állapot).
- Szkennelt számlákhoz kell az OCR extra és a Tesseract program (hun+eng nyelvvel).

## Ismert utcák

A felhasználási helyet az LLM a `SZAMLA_UTCAK` (.env, vesszővel elválasztva) listából választja; alapértelmezés: Kárpát, Ronyva, Regős, Szép, Tutaj utca. A mappanév a lista elemeiből készül.
