"""Genera assets/js/data.js e index.html a partir de los CSV.

Uso (desde la raíz del repo):
    python scripts/build.py --raw data/raw
    python scripts/build.py --raw /ruta/a/tus/csv

Archivos esperados en --raw:
    PAGOS_HACKATHON.csv, WHATSAPP_I6.csv, CALIXTA.csv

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

MN = {5:'May',6:'Jun',7:'Jul',8:'Ago',9:'Sep',10:'Oct',11:'Nov',12:'Dic'}
PCM = {'No Encontrado':'No encontrado','Whatsapp I6':'WhatsApp i6'}
UN = ['Sin clasificar (#N/D)','Sin clasificar (error)']

def rd(f):
    p = U / f
    if not p.exists(): sys.exit(f"Falta {p}")
    for e in ("utf-8","latin-1"):
        try: return pd.read_csv(p, encoding=e, low_memory=False, dtype=str)
        except UnicodeDecodeError: pass

def mes(x):
    try: m = int(float(x)); return f"{m:02d}-{MN.get(m,'')}".rstrip('-')
    except: return 's/d'
def unc(x):
    x = str(x).strip() if pd.notna(x) else 'Sin dato'
    return {'#N/D':UN[0],'#¡VALOR!':UN[1]}.get(x,x)
def top(s,k,other):
    s = s.fillna('Sin dato').astype(str).str.strip().str.slice(0,90)
    keep = set(s.value_counts().head(k).index); return s.where(s.isin(keep),other)
def mid(s):  # matrícula normalizada (sin .0 ni ceros a la izquierda)
    return s.fillna('').astype(str).str.replace(r'\.0$','',regex=True).str.strip().str.lstrip('0')
def npc(x): return x.fillna('Sin dato').str.strip().str.title().replace(PCM)
def cube(df,dims,meas=None):
    g = df.groupby(dims,dropna=False).agg(n=(dims[0],'size'),**({'m':(meas,'sum')} if meas else {})).reset_index()
    vals = [sorted(g[d].unique(),key=lambda v:str(v)) for d in dims]
    ix = [{v:i for i,v in enumerate(vs)} for vs in vals]
    rows = [[ix[j][r[d]] for j,d in enumerate(dims)]+[int(r['n'])]+([int(r['m'])] if meas else []) for _,r in g.iterrows()]
    return vals,rows

# ---------- carga
w = rd("WHATSAPP_I6.csv"); w = w[w['Mes'].notna()].copy()
c = rd("CALIXTA.csv");     c = c[(c['Canal']!='Canal')&(c['Medio']!='Medio')&c['Mes'].notna()].copy()
p = rd("PAGOS_HACKATHON.csv"); p['MONTO'] = pd.to_numeric(p['MONTO'],errors='coerce').fillna(0)

w_mat = mid(w['Matricula'])
c_mat = set(mid(c['ID Externo']))|set(mid(c['Venta']))
p_mat = mid(p['MATRICULA'])

# ---------- pagos
p['pc']    = npc(p['PC'])
p['medio'] = p['MEDIO'].str.strip().replace({'NO APLICA':'No aplica','NO ENCONTRADO':'No encontrado'})
pm = p['PRIMER MENSAJE'].str.strip().replace({'NO APLICA':'No aplica','NO ENCONTRADO':'No encontrado'})
p['pm']  = top(pm,14,'Otros mensajes')
p['mes'] = p['MES'].map(mes)
p['est'] = p['ESTADO'].str.title()
p['niv'] = p['NIVEL'].map({'LI':'Licenciatura','MA':'Maestría','MS':'Especialidad'}).fillna(p['NIVEL'])
p['st']  = p['ESTATUS_SOLC'].str.title()
p['i6']  = p_mat.isin(set(w_mat)).map({True:'Sí',False:'No'})
p['cx']  = p_mat.isin(c_mat).map({True:'Sí',False:'No'})
pd_ = ['mes','pc','medio','pm','est','niv','st','i6','cx']
pv,pr = cube(p,pd_,'MONTO')
PL = [('mes','Mes'),('pc','PC (origen)'),('medio','Medio'),('pm','Primer mensaje'),('est','Estado alumno'),
      ('niv','Nivel'),('st','Estatus pago'),('i6','Matrícula en WhatsApp i6'),('cx','Matrícula en Calixta')]

# ---------- whatsapp / calixta
def prep(df,extra):
    d = pd.DataFrame({'mes':df['Mes'].map(mes),'v2':top(df['Primer mensaje_V2'],20,'Otros / texto libre'),
        'v3':df['Primer mensaje_V3'].map(unc),'eq':df['Equipo'].map(unc),'medio':df['Medio'].map(unc),'fe':df['Fecha de envio'].map(unc)})
    for k,col in extra: d[k] = df[col].fillna('Sin dato').astype(str).str.strip()
    return d
wd = prep(w,[('camp','Campaña'),('dir','Inic.'),('resp','Resp.')])
wd['dir']  = wd['dir'].map({'Ent.':'Entrante','Sal.':'Saliente'}).fillna('Sin dato')
wd['camp'] = wd['camp'].str.replace('ge_in-out_whatsapp_','',regex=False).str.replace('gm_in_out_whatsapp_','',regex=False)
cd_ = prep(c,[('canal','Canal'),('res','Resultado')])

# PC de cada matrícula (cruza WhatsApp con el origen registrado de la venta)
pcmap = dict(zip(p_mat, p['pc']))
wd['pc']  = npc(w_mat.map(pcmap)).values
wd['vta'] = w_mat.isin(set(p_mat)).map({True:'Venta',False:'No aplica'}).values
cd_['pc'] = 'Calixta'
cd_['vta']= c['Venta'].notna().map({True:'Venta',False:'No aplica'}).values

WL = [('mes','Mes'),('eq','Equipo'),('medio','Medio'),('v3','Primer mensaje_V3'),('fe','Fecha de envío'),('v2','Primer mensaje_V2')]
wdims = ['mes','eq','medio','v3','fe','v2','pc','vta','camp','dir','resp']
cdims = ['mes','eq','medio','v3','fe','v2','pc','vta','canal','res']
wv,wr = cube(wd,wdims); cv,cr = cube(cd_,cdims)

def mk(id,title,sub,dims,labels,vals,rows,meas,cfg):
    return dict(id=id,title=title,sub=sub,dims=[dict(k=k,l=labels[k],v=v) for k,v in zip(dims,vals)],rows=rows,meas=meas,**cfg)
lab = dict(PL); lab.update(dict(WL)); lab.update(camp='Campaña',dir='Dirección',resp='Respondió',canal='Canal',res='Resultado',vta='VENTA',pc='PC (origen)')

data = [
 mk('p','Pagos','Ventas de Hackathon y su origen',pd_,lab,pv,pr,True,
    dict(bad=['No encontrado'],badk='pc',tog='Incluir ventas sin origen identificado',togd=True,unit='ventas',interCol=True,
         charts=[['pc','doughnut'],['medio','bar'],['pm','bar'],['est','doughnut'],['niv','doughnut'],['st','doughnut'],['i6','doughnut'],['cx','doughnut']],
         tbl=['mes','pc','medio','pm'])),
 mk('c','Calixta','Interacciones por primer mensaje',cdims,lab,cv,cr,False,
    dict(bad=UN,badk='v3',tog='Incluir sin clasificar (#N/D y errores)',togd=False,unit='interacciones',ventasTbl=True,
         kx=['vta','Venta','Interacciones con VENTA'],
         charts=[['eq','doughnut'],['medio','bar'],['v3','bar'],['fe','bar'],['res','bar'],['canal','doughnut'],['pc','doughnut'],['vta','doughnut']],
         tbl=['mes','eq','medio','fe','v3'])),
 mk('w','WhatsApp i6','Interacciones por primer mensaje',wdims,lab,wv,wr,False,
    dict(bad=UN,badk='v3',tog='Incluir sin clasificar (#N/D y errores)',togd=False,unit='interacciones',ventasTbl=True,
         kx=['vta','Venta','Interacciones con VENTA'],
         charts=[['eq','doughnut'],['medio','bar'],['v3','bar'],['fe','bar'],['camp','bar'],['pc','doughnut'],['vta','doughnut'],['dir','doughnut'],['resp','doughnut']],
         tbl=['mes','eq','medio','fe','v3'])),
]

meta = dict(updated=date.today().isoformat(), ventas=int(len(p)), monto=int(p['MONTO'].sum()),
            wa=int(len(w)), cx=int(len(c)),
            origen=int((p['pc']!='No encontrado').sum()))
out_js = ROOT/'assets'/'js'
out_js.mkdir(parents=True,exist_ok=True)
(out_js/'data.js').write_text(
    'window.META='+json.dumps(meta)+';\nwindow.DATA='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
tpl = (ROOT/'src'/'index.template.html').read_text(encoding='utf-8')
(ROOT/'index.html').write_text(tpl.replace('__BUILD__',meta['updated']),encoding='utf-8')
print("OK", meta, [len(d['rows']) for d in data])
