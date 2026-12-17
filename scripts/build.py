"""Genera assets/js/data.js e index.html a partir de los CSV.

Uso (desde la raíz del repo):
    python scripts/build.py --raw data/raw
    python scripts/build.py --raw /ruta/a/tus/csv

Archivos esperados en --raw:
    PAGOS_HACKATHON.csv, WHATSAPP_I6.csv, CALIXTA.csv

Reglas de conteo (las mismas en todas las páginas):
  * Una VENTA es una matrícula única de PAGOS_HACKATHON. Si una matrícula
    aparece más de una vez se cuenta una sola vez (la primera fila).
  * La venta se cuenta en el mes de la venta (columna MES de PAGOS) y en su
    PC de origen (Calixta, WhatsApp i6, Llamada, etc.).
  * Cada venta de Calixta o WhatsApp i6 se liga UNA sola vez a su fila de chat
    (primera fila con Pagos Hack = matrícula y Fue Venta = SI). Equipo, medio,
    primer mensaje y fecha de envío salen de ese enlace. Pagos, Calixta y
    WhatsApp i6 leen ese mismo enlace, así que muestran los mismos números.
  * Pagos además muestra las INTERACCIONES de origen de cada venta: el número
    de filas de chat (de su PC) que tienen esa matrícula.
  * Si una venta no tiene fila de chat queda como "Sin registro en chat".
  * Las filas de chat son interacciones; nunca suman ventas por sí mismas.

El sitio sólo publica datos AGREGADOS (conteos y montos): no se incluyen
nombres, teléfonos ni matrículas.
"""
import argparse, json, sys
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
a = ap.parse_args()
U = Path(a.raw)

MN = {5: 'May', 6: 'Jun', 7: 'Jul', 8: 'Ago', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dic'}
PCN = {'calixta': 'Calixta', 'whatsapp i6': 'WhatsApp i6', 'llamada': 'Llamada',
       'pc no encontrado': 'No encontrado', 'no encontrado': 'No encontrado',
       'presencial': 'Presencial', 'meeting': 'Meeting', 'atom': 'ATOM'}
NAMAP = {'no aplica': 'No aplica', 'no encontrado': 'No encontrado'}
UN = ['Sin clasificar (#N/D)', 'Sin clasificar (error)']
SIN_REG = 'Sin registro en chat'
SIN_CLS = 'Venta con primer mensaje sin clasificar'
CHAT_PCS = ['WhatsApp i6', 'Calixta']


def rd(f):
    p = U / f
    if not p.exists():
        sys.exit(f"Falta {p}")
    for e in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(p, encoding=e, low_memory=False, dtype=str)
        except UnicodeDecodeError:
            pass
    sys.exit(f"No se pudo leer {p}")


def mes(x):
    try:
        m = int(float(x))
        return f"{m:02d}-{MN.get(m, '')}".rstrip('-')
    except Exception:
        return 's/d'


def unc(x):
    x = str(x).strip() if pd.notna(x) else 'Sin dato'
    return {'#N/D': UN[0], '#¡VALOR!': UN[1], '#ERROR!': UN[1]}.get(x, x)


def top(s, k, other):
    s = s.fillna('Sin dato').astype(str).str.strip().str.slice(0, 90)
    keep = set(s.value_counts().head(k).index)
    return s.where(s.isin(keep), other)


def mid(s):
    """Matrícula normalizada: sin .0 ni ceros a la izquierda."""
    return s.fillna('').astype(str).str.replace(r'\.0$', '', regex=True).str.strip().str.lstrip('0')


def npc(x):
    s = x.fillna('').astype(str).str.strip().str.lower()
    return s.map(lambda v: PCN.get(v, v.title()) if v else 'Sin dato')


def nx(x):
    s = x.fillna('Sin dato').astype(str).str.strip()
    return s.map(lambda v: NAMAP.get(v.lower(), v))


def cube(df, dims, cols):
    """Agrega por dimensiones. cols son sumas; la primera suele ser el conteo."""
    g = df.groupby(dims, dropna=False)[cols].sum().reset_index()
    vals = [sorted(g[d].unique(), key=lambda v: str(v)) for d in dims]
    ix = [{v: i for i, v in enumerate(vs)} for vs in vals]
    rows = [[ix[j][r[d]] for j, d in enumerate(dims)] + [int(r[c]) for c in cols]
            for r in g.to_dict('records')]
    return vals, rows


def cuenta(dims, vals, rows, col, keys):
    """Suma la medida `col` de cada cubo por la combinación `keys` (para verificar)."""
    out = {}
    idx = [dims.index(k) for k in keys]
    for r in rows:
        v = r[len(dims) + col]
        if not v:
            continue
        k = tuple(vals[j][r[j]] for j in idx)
        out[k] = out.get(k, 0) + v
    return out


# ---------- PAGOS (fuente de verdad de las ventas y de su PC de origen)
p = rd("PAGOS_HACKATHON.csv")
n_raw = len(p)
p['MONTO'] = pd.to_numeric(p['MONTO'], errors='coerce').fillna(0)
p['m'] = mid(p['MATRICULA'])
dup = p['m'].duplicated(keep='first') & (p['m'] != '')
dup_info = dict(filas=n_raw, duplicados=int(dup.sum()), monto_duplicados=int(p.loc[dup, 'MONTO'].sum()))
p = p[~dup].copy().reset_index(drop=True)

p['pc'] = npc(p['PC'])
p['medio'] = nx(p['MEDIO'])                 # se reemplaza para PCs con chat (ver abajo)
p['pm_raw'] = nx(p['PRIMER MENSAJE'])       # se reemplaza para PCs con chat
p['mes'] = p['MES'].map(mes)
p['est'] = p['ESTADO'].fillna('Sin dato').str.title()
p['niv'] = p['NIVEL'].map({'LI': 'Licenciatura', 'MA': 'Maestría', 'MS': 'Especialidad'}).fillna(p['NIVEL'])
p['st'] = p['ESTATUS_SOLC'].fillna('Sin dato').str.title()
p['one'] = 1

# ---------- CHATS (interacciones)
w = rd("WHATSAPP_I6.csv")
w = w[w['Mes'].notna()].copy()
c = rd("CALIXTA.csv")
c = c[(c['Canal'] != 'Canal') & (c['Medio'] != 'Medio') & c['Mes'].notna()].copy()

w['m'] = mid(w['Pagos Hack'])
c['m'] = mid(c['Pagos Hack'])
w['si'] = w['Fue Venta'].fillna('').str.strip().str.upper().eq('SI')
c['si'] = c['Fue Venta'].fillna('').str.strip().str.upper().eq('SI')

# matrículas presentes en cada chat (para las columnas Sí/No de Pagos)
w_set = (set(w['m']) | set(mid(w['Matricula']))) - {''}
c_set = (set(c['m']) | set(mid(c['ID Externo']))) - {''}
p['i6'] = p['m'].isin(w_set).map({True: 'Sí', False: 'No'})
p['cx'] = p['m'].isin(c_set).map({True: 'Sí', False: 'No'})


def prep(df, extra):
    d = pd.DataFrame({
        'mes': df['Mes'].map(mes),
        'v2': top(df['Primer mensaje_V2'], 20, 'Otros / texto libre'),
        'v3': df['Primer mensaje_V3'].map(unc),
        'eq': df['Equipo'].map(unc),
        'medio': df['Medio'].map(unc),
        'fe': df['Fecha de envio'].map(unc),
    })
    for k, col in extra:
        d[k] = df[col].fillna('Sin dato').astype(str).str.strip()
    d['m'] = df['m'].values
    d['si'] = df['si'].values
    return d


wd = prep(w, [('camp', 'Campaña'), ('dir', 'Inic.'), ('resp', 'Resp.')])
wd['dir'] = wd['dir'].map({'Ent.': 'Entrante', 'Sal.': 'Saliente'}).fillna('Sin dato')
wd['camp'] = wd['camp'].str.replace('ge_in-out_whatsapp_', '', regex=False).str.replace('gm_in_out_whatsapp_', '', regex=False)
pcmap = dict(zip(p['m'], p['pc']))
wd['pc'] = npc(wd['m'].map(pcmap))
wd['one'] = 1
wd['v'] = 0

cd_ = prep(c, [('canal', 'Canal'), ('res', 'Resultado')])
cd_['pc'] = 'Calixta'
cd_['one'] = 1
cd_['v'] = 0

WDIMS = ['mes', 'eq', 'medio', 'v3', 'fe', 'v2', 'pc', 'camp', 'dir', 'resp']
CDIMS = ['mes', 'eq', 'medio', 'v3', 'fe', 'v2', 'pc', 'canal', 'res']
ATTR = {'WhatsApp i6': [k for k in WDIMS if k not in ('mes', 'pc')],
        'Calixta': [k for k in CDIMS if k not in ('mes', 'pc')]}
CHATS = {'WhatsApp i6': wd, 'Calixta': cd_}


# ---------- ENLACE venta -> chat (una sola vez por venta; lo usan todas las páginas)
def enlace(origen):
    """Una fila por venta del PC `origen`, con los atributos de su chat.
    Atributos: primera fila del chat con Fue Venta = SI. Si no existe, 'Sin registro en chat'.
    interacciones = filas de ese chat con la misma matrícula (todas, venta o no)."""
    chat = CHATS[origen]
    s = p[p['pc'] == origen]
    si = chat[chat['si']].drop_duplicates('m', keep='first').set_index('m')
    sub = si.reindex(s['m'].values)
    out = pd.DataFrame({'m': s['m'].values, 'mes': s['mes'].values, 'pc': origen})
    for k in ATTR[origen]:
        out[k] = sub[k].fillna(SIN_REG).values if k in sub.columns else SIN_REG
    out['v3'] = out['v3'].where(~out['v3'].isin(UN), SIN_CLS)
    return out


enl = {o: enlace(o) for o in CHAT_PCS}

# ---------- atributos de cada venta en PAGOS (mismo enlace que las páginas de chat)
p['eq'] = 'No aplica'
p['fe'] = 'No aplica'
p['v3'] = p['pm_raw']
for o in CHAT_PCS:
    e = enl[o].drop_duplicates('m').set_index('m')
    msk = p['pc'] == o
    k = p.loc[msk, 'm']
    for col in ['medio', 'eq', 'fe', 'v3']:
        p.loc[msk, col] = k.map(e[col]).values

# Interacciones de origen.
# Grupo clasificado (equipo, medio y primer mensaje_V3 con dato): Pagos muestra TODAS las filas del
# chat con ese mismo mes, equipo, medio, fecha y primer mensaje, igual que la página del chat.
# Se guarda una vez por grupo (GRP) para que los filtros de Pagos no lo dupliquen.
# Grupo sin clasificar: el grupo del chat mezcla miles de filas ajenas a la venta, así que se
# muestran sólo las filas de chat de la matrícula de cada venta (columna ints).
BLANK = {'Sin dato', UN[0], UN[1], SIN_REG, SIN_CLS}
GRP_KEYS = ['mes', 'pc', 'medio', 'eq', 'fe', 'v3']
GRP_CNT = {o: CHATS[o].groupby(['mes', 'medio', 'eq', 'fe', 'v3']).size().to_dict() for o in CHAT_PCS}
GRP = {}
for rec in p[GRP_KEYS].drop_duplicates().to_dict('records'):
    if rec['pc'] in CHAT_PCS and not ({rec['eq'], rec['medio'], rec['v3']} & BLANK):
        GRP["\x1f".join(str(rec[k]) for k in GRP_KEYS)] = int(
            GRP_CNT[rec['pc']].get((rec['mes'], rec['medio'], rec['eq'], rec['fe'], rec['v3']), 0))

ints_por_m = {o: CHATS[o][CHATS[o]['m'] != ''].groupby('m').size() for o in CHAT_PCS}
p['ints'] = 0
for o in CHAT_PCS:
    msk = (p['pc'] == o) & p[['eq', 'medio', 'v3']].isin(BLANK).any(axis=1)
    p.loc[msk, 'ints'] = p.loc[msk, 'm'].map(ints_por_m[o]).fillna(0).astype(int).values

pd_ = ['mes', 'pc', 'medio', 'eq', 'fe', 'v3', 'est', 'niv', 'st', 'i6', 'cx']
pv, pr = cube(p, pd_, ['one', 'MONTO', 'ints'])
PL = [('mes', 'Mes'), ('pc', 'PC (origen)'), ('medio', 'Medio'), ('eq', 'Equipo'),
      ('fe', 'Fecha de envío'), ('v3', 'Primer mensaje_V3'),
      ('est', 'Estado alumno'), ('niv', 'Nivel'), ('st', 'Estatus pago'),
      ('i6', 'Matrícula en WhatsApp i6'), ('cx', 'Matrícula en Calixta')]


# ---------- filas de las páginas de chat: interacciones (filas) + ventas (del enlace)
def ventas_rows(origen, dims):
    e = enl[origen]
    out = pd.DataFrame({'mes': e['mes'].values, 'pc': origen, 'one': 0, 'v': 1})
    for k in dims:
        if k in ('mes', 'pc'):
            continue
        out[k] = e[k].values
    return out


cols = ['one', 'v']
wv_df = pd.concat([wd[WDIMS + cols], ventas_rows('WhatsApp i6', WDIMS)[WDIMS + cols]], ignore_index=True)
cv_df = pd.concat([cd_[CDIMS + cols], ventas_rows('Calixta', CDIMS)[CDIMS + cols]], ignore_index=True)
wv, wr = cube(wv_df, WDIMS, cols)
cv, cr = cube(cv_df, CDIMS, cols)


# ---------- verificación: Pagos y cada página deben dar lo mismo (por PC, mes y medio)
check = {}
for origen, dims_, vals_, rows_ in [('WhatsApp i6', WDIMS, wv, wr), ('Calixta', CDIMS, cv, cr)]:
    fuente = p[p['pc'] == origen].groupby('mes').size().to_dict()
    pagina = {k[1]: v for k, v in cuenta(dims_, vals_, rows_, 1, ['pc', 'mes']).items() if k[0] == origen}
    tabla = {k[1]: v for k, v in cuenta(pd_, pv, pr, 0, ['pc', 'mes']).items() if k[0] == origen}
    atr_p = {k: v for k, v in cuenta(pd_, pv, pr, 0, ['pc', 'mes', 'medio', 'eq', 'fe', 'v3']).items() if k[0] == origen}
    atr_c = {k: v for k, v in cuenta(dims_, vals_, rows_, 1, ['pc', 'mes', 'medio', 'eq', 'fe', 'v3']).items() if k[0] == origen}
    if not (fuente == pagina == tabla) or atr_p != atr_c:
        sys.exit(f"Descuadre en {origen}: fuente={fuente} página={pagina} pagos={tabla} "
                 f"(por medio cuadra: {atr_p == atr_c})")
    check[origen] = dict(total=sum(fuente.values()), meses=dict(sorted(fuente.items())))


# ---------- salida
def mk(id, title, sub, dims, labels, vals, rows, meas, cfg):
    return dict(id=id, title=title, sub=sub, dims=[dict(k=k, l=labels[k], v=v) for k, v in zip(dims, vals)],
                rows=rows, meas=meas, **cfg)


lab = dict(PL)
lab.update(dict(mes='Mes', pc='PC (origen)', eq='Equipo', medio='Medio', v3='Primer mensaje_V3',
                fe='Fecha de envío', v2='Primer mensaje_V2', camp='Campaña', dir='Dirección',
                resp='Respondió', canal='Canal', res='Resultado'))

data = [
    mk('p', 'Pagos', 'Ventas de Hackathon por origen · matrícula única · con sus interacciones de origen', pd_, lab, pv, pr, True,
       dict(bad=['No encontrado'], badk='pc', tog='Incluir ventas sin origen identificado', togd=False,
            unit='ventas', interCol=True, grp=GRP, grpk=GRP_KEYS,
            charts=[['pc', 'doughnut'], ['medio', 'bar'], ['v3', 'bar'], ['est', 'doughnut'], ['niv', 'doughnut'],
                    ['st', 'doughnut'], ['i6', 'doughnut'], ['cx', 'doughnut']],
            tbl=GRP_KEYS)),
    mk('c', 'Calixta', 'Interacciones por primer mensaje · ventas por matrícula única', CDIMS, lab, cv, cr, False,
       dict(bad=UN, badx=['Sin dato'], badk='v3', tog='Incluir sin clasificar (#N/D y errores)', togd=False,
            unit='interacciones', ventasTbl=True,
            charts=[['eq', 'doughnut'], ['medio', 'bar'], ['v3', 'bar'], ['fe', 'bar'], ['res', 'bar'],
                    ['canal', 'doughnut'], ['pc', 'doughnut']],
            tbl=['mes', 'eq', 'medio', 'fe', 'v3'])),
    mk('w', 'WhatsApp i6', 'Interacciones por primer mensaje · ventas por matrícula única', WDIMS, lab, wv, wr, False,
       dict(bad=UN, badx=['Sin dato'], badk='v3', tog='Incluir sin clasificar (#N/D y errores)', togd=False,
            unit='interacciones', ventasTbl=True,
            charts=[['eq', 'doughnut'], ['medio', 'bar'], ['v3', 'bar'], ['fe', 'bar'], ['camp', 'bar'],
                    ['pc', 'doughnut'], ['dir', 'doughnut'], ['resp', 'doughnut']],
            tbl=['mes', 'eq', 'medio', 'fe', 'v3'])),
]

meta = dict(updated=date.today().isoformat(), ventas=int(len(p)), monto=int(p['MONTO'].sum()),
            wa=int(len(w)), cx=int(len(c)), origen=int((p['pc'] != 'No encontrado').sum()))
out_js = ROOT / 'assets' / 'js'
out_js.mkdir(parents=True, exist_ok=True)
(out_js / 'data.js').write_text(
    'window.META=' + json.dumps(meta) + ';\nwindow.DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n',
    encoding='utf-8')
tpl = (ROOT / 'src' / 'index.template.html').read_text(encoding='utf-8')
(ROOT / 'index.html').write_text(tpl.replace('__BUILD__', meta['updated']), encoding='utf-8')

print("OK", meta)
print("Duplicados en PAGOS:", dup_info)
for o, v in check.items():
    print(f"{o}: {v['total']} ventas únicas | por mes {v['meses']}")
print("Verificación: Pagos = WhatsApp i6 = Calixta por PC, mes y grupo (equipo, medio, fecha, primer mensaje). OK")
