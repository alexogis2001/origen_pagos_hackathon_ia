"""Descarga las 3 hojas de Google Sheets como CSV y las guarda en data/raw/
con el mismo nombre que espera build.py.

Uso:
    python scripts/download_data.py
    python scripts/download_data.py --out data/raw

Requisito: el Google Sheet debe estar compartido como
"Cualquier persona con el enlace -> Lector".
"""
import argparse, csv, io, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET_ID = "1_mYqMg6hPe47ODr_eEA67TbRtjy8AMRa8BpN0lEhc-s"

# archivo destino -> (gid de la pestaña, columna que debe existir, mínimo de filas)
HOJAS = {
    "PAGOS_HACKATHON.csv": (0,          "MATRICULA",        50),
    "CALIXTA.csv":         (592173715,  "Fecha de inicio",  1000),
    "WHATSAPP_I6.csv":     (2052734729, "Fecha de inicio",  500),
}

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(ROOT / "data" / "raw"))
args = ap.parse_args()
OUT = Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)


def bajar(gid, intentos=4):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
    for i in range(1, intentos + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  intento {i}/{intentos} falló: {e}")
            if i == intentos:
                raise
            time.sleep(5 * i)


errores = 0
for nombre, (gid, col, min_filas) in HOJAS.items():
    print(f"Descargando {nombre} (gid={gid}) ...")
    try:
        raw = bajar(gid)
    except Exception as e:
        print(f"  ERROR descargando {nombre}: {e}")
        errores += 1
        continue

    texto = raw.decode("utf-8-sig", errors="replace")
    # Si la hoja no es pública, Google devuelve una página HTML de login
    if texto.lstrip().lower().startswith(("<!doctype", "<html")):
        print(f"  ERROR: {nombre} devolvió HTML. ¿La hoja está compartida con 'cualquiera con el enlace'?")
        errores += 1
        continue

    filas = list(csv.reader(io.StringIO(texto)))
    if not filas or col not in filas[0]:
        print(f"  ERROR: {nombre} no tiene la columna '{col}'. ¿Cambió el gid o las cabeceras?")
        errores += 1
        continue
    if len(filas) - 1 < min_filas:
        print(f"  ERROR: {nombre} sólo trae {len(filas)-1} filas (mínimo esperado {min_filas}). No se sobrescribe.")
        errores += 1
        continue

    destino = OUT / nombre
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(destino)  # reemplazo atómico: nunca queda un CSV a medias
    print(f"  OK  {destino}  ({len(filas)-1} filas, {len(raw)/1e6:.1f} MB)")

if errores:
    sys.exit(f"{errores} archivo(s) con error; se conservan los CSV anteriores.")
