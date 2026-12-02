import pandas as pd, json
U="/mnt/user-data/uploads/"
MN={5:'May',7:'Jul',8:'Ago',9:'Sep',10:'Oct',11:'Nov'}
def mes(x):
    try: m=int(float(x)); return f"{m:02d}-{MN.get(m,'')}".rstrip('-')
    except: return 's/d'
def unc(x):
    x=str(x).strip() if pd.notna(x) else 'Sin dato'
    return {'#N/D':'Sin clasificar (#N/D)','#¡VALOR!':'Sin clasificar (error)'}.get(x,x)
def top(s,k,other):
    s=s.fillna('Sin dato').astype(str).str.strip().str.slice(0,90)
    keep=set(s.value_counts().head(k).index); return s.where(s.isin(keep),other)
def cube(df,dims,meas=None):
    g=df.groupby(dims,dropna=False).agg(n=(dims[0],'size'),**({'m':(meas,'sum')} if meas else {})).reset_index()
    vals=[sorted(g[d].unique(),key=lambda v:str(v)) for d in dims]
    ix=[{v:i for i,v in enumerate(vs)} for vs in vals]
    rows=[]
    for _,r in g.iterrows():
        rows.append([ix[j][r[d]] for j,d in enumerate(dims)]+[int(r['n'])]+([int(r['m'])] if meas else []))
    return vals,rows
# ---- WA
def rd(f):
    for e in ("utf-8","latin-1"):
        try: return pd.read_csv(U+f,encoding=e,low_memory=False,dtype=str)
        except UnicodeDecodeError: pass
w=rd("WHATSAPP_I6.csv")
w=w[w['Mes'].notna()].copy()
wm=set(w['Matricula'].dropna())
c=rd("CALIXTA.csv")
c=c[(c['Canal']!='Canal')&(c['Medio']!='Medio')].copy()
cm=set(c['ID Externo'].dropna())|set(c['Venta'].dropna())
# ---- Pagos
p=pd.read_excel(U+"PAGOS_HACK.xlsx",sheet_name="PAGOS HACK",dtype={"MATRICULA":str})
PCM={'No Encontrado':'No encontrado','Whatsapp I6':'WhatsApp i6'}
p['pc']=p['PC'].str.strip().str.title().replace(PCM)
p['medio']=p['MEDIO'].str.strip().replace({'NO APLICA':'No aplica','NO ENCONTRADO':'No encontrado'})
pm=p['PRIMER MENSAJE'].str.strip().replace({'NO APLICA':'No aplica','NO ENCONTRADO':'No encontrado'})
p['pm']=top(pm,14,'Otros mensajes')
p['mes']=p['MES'].map(mes)
p['est']=p['ESTADO'].str.title(); p['niv']=p['NIVEL'].map({'LI':'Licenciatura','MA':'Maestría','MS':'Especialidad'}).fillna(p['NIVEL'])
p['st']=p['ESTATUS_SOLC'].str.title()
ms=p['MATRICULA'].astype(str)
p['i6']=ms.isin(wm).map({True:'Sí',False:'No'}); p['cx']=ms.isin(cm).map({True:'Sí',False:'No'})
pd_=['mes','pc','medio','pm','est','niv','st','i6','cx']
pv,pr=cube(p,pd_,'MONTO')
PL=[('mes','Mes'),('pc','PC (origen)'),('medio','Medio'),('pm','Primer mensaje'),('est','Estado alumno'),('niv','Nivel'),('st','Estatus pago'),('i6','Matrícula en WhatsApp i6'),('cx','Matrícula en Calixta')]
def prep(df,extra):
    d=pd.DataFrame({'mes':df['Mes'].map(mes),'v2':top(df['Primer mensaje_V2'],20,'Otros / texto libre'),
      'v3':df['Primer mensaje_V3'].map(unc),'eq':df['Equipo'].map(unc),'medio':df['Medio'].map(unc),'fe':df['Fecha de envio'].map(unc)})
    for k,col in extra: d[k]=df[col].fillna('Sin dato').astype(str).str.strip()
    return d
wd=prep(w,[('camp','Campaña'),('dir','Inic.'),('resp','Resp.')])
wd['dir']=wd['dir'].map({'Ent.':'Entrante','Sal.':'Saliente'}).fillna('Sin dato')
wd['camp']=wd['camp'].str.replace('ge_in-out_whatsapp_','').str.replace('gm_in_out_whatsapp_','')
cd_=prep(c,[('canal','Canal'),('res','Resultado')])
def npc(x): return x.fillna('Sin dato').str.strip().str.title().replace(PCM)
PCS=pd.read_excel(U+"PAGOS_HACK.xlsx",sheet_name="PC",dtype=str)
pcmap=dict(zip(PCS.iloc[:,0].astype(str).str.strip(),PCS.iloc[:,3].astype(str).str.strip()))
mat_w=w['Matricula'].astype(str).str.replace(r'\.0$','',regex=True).str.strip()
ventas_set=set(p['MATRICULA'].astype(str).str.strip())
wd['pc']=npc(mat_w.map(pcmap)).values
wd['vta']=mat_w.isin(ventas_set).map({True:'Venta',False:'No aplica'}).values
cd_['pc']=npc(pd.Series(['Calixta']*len(c))).values
cd_['vta']=c['Venta'].notna().map({True:'Venta',False:'No aplica'}).values
WL=[('mes','Mes'),('eq','Equipo'),('medio','Medio'),('v3','Primer mensaje_V3'),('fe','Fecha de envío'),('v2','Primer mensaje_V2')]
wdims=['mes','eq','medio','v3','fe','v2','pc','vta','camp','dir','resp']; cdims=['mes','eq','medio','v3','fe','v2','pc','vta','canal','res']
wv,wr=cube(wd,wdims); cv,cr=cube(cd_,cdims)
def mk(id,title,sub,dims,labels,vals,rows,meas,cfg):
    return dict(id=id,title=title,sub=sub,dims=[dict(k=k,l=labels[k],v=v) for k,v in zip(dims,vals)],rows=rows,meas=meas,**cfg)
lab=dict(PL); lab.update(dict(WL)); lab.update(camp='Campaña',dir='Dirección',resp='Respondió',canal='Canal',res='Resultado',vta='VENTA',pc='PC (origen)')
UN=['Sin clasificar (#N/D)','Sin clasificar (error)']
data=[
 mk('p','Pagos Hackathon','Ventas de Hackathon y su origen (PAGOS HACK)',pd_,lab,pv,pr,True,dict(bad=['No encontrado'],badk='pc',tog='Incluir ventas sin origen identificado',togd=True,unit='ventas',charts=[['pc','doughnut'],['medio','bar'],['pm','bar'],['est','doughnut'],['niv','doughnut'],['st','doughnut'],['i6','doughnut'],['cx','doughnut']],tbl=['mes','pc','medio','pm'])),
 mk('c','Calixta','Interacciones por primer mensaje (CALIXTA1)',cdims,lab,cv,cr,False,dict(bad=UN,badk='v3',tog='Incluir sin clasificar (#N/D y errores)',togd=False,unit='interacciones',kx=['vta','Venta','Interacciones con VENTA'],charts=[['eq','doughnut'],['medio','bar'],['v3','bar'],['fe','bar'],['res','bar'],['canal','doughnut'],['pc','doughnut'],['vta','doughnut']],tbl=['mes','eq','medio','fe','v3'])),
 mk('w','WhatsApp i6','Interacciones por primer mensaje (WHATSAPP I6)',wdims,lab,wv,wr,False,dict(bad=UN,badk='v3',tog='Incluir sin clasificar (#N/D y errores)',togd=False,unit='interacciones',kx=['vta','Venta','Interacciones con VENTA'],charts=[['eq','doughnut'],['medio','bar'],['v3','bar'],['fe','bar'],['camp','bar'],['pc','doughnut'],['vta','doughnut'],['dir','doughnut'],['resp','doughnut']],tbl=['mes','eq','medio','fe','v3'])),
]
html=open('tpl.html',encoding='utf-8').read().replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':')))
open('/mnt/user-data/outputs/index.html','w',encoding='utf-8').write(html)
print(len(html), [len(d['rows']) for d in data])
