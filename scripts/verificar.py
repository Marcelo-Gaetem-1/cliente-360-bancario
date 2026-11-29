"""Calculo independiente de lo que Data 360 deberia producir, sin mirar la org. Uso: python3 scripts/verificar.py 2026-11-28"""
import csv, datetime as dt, collections, json, sys
HOY = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date(2026, 11, 28)
D = 'data/escala/'
def norm(r):
    if not r: return None
    x = r.replace('.', '').replace('-', '').strip().upper()
    return x if len(x) >= 8 else None
core = list(csv.DictReader(open(D+'clientes_flexcube.csv', encoding='utf-8')))
ctas = list(csv.DictReader(open(D+'cuentas_flexcube.csv', encoding='utf-8')))
base = list(csv.DictReader(open('data/contactos_crm.csv', encoding='utf-8')))
fer = next(c for c in core if c['nombres']=='Fernanda' and c['apellidos']=='Olivares')
for b in base:
    if b['FirstName']=='Fernanda': b['RUT__c'] = fer['rut']   # corregido en la org
    b['owner'] = 'MARCELO'
nuevos = list(csv.DictReader(open(D+'contactos_crm_escala.csv', encoding='utf-8')))
crm = [dict(rut=b['RUT__c'], owner=b['owner'], phone=b['Phone']) for b in base] + \
      [dict(rut=n['RUT__c'], owner=n['OwnerKey'], phone=n['Phone']) for n in nuevos]
# Identity Resolution: regla unica RUT normalizado exacto
keys = collections.Counter()
singles = 0
for c in core + crm:
    k = norm(c['rut'])
    if k: keys[k] += 1
    else: singles += 1
perfiles = len(keys) + singles
origen = len(core) + len(crm)
# saldo y dias por RUT (solo cuentas core)
cli_rut = {c['id_cliente']: norm(c['rut']) for c in core}
saldo, dias = collections.defaultdict(int), {}
for a in ctas:
    k = cli_rut[a['id_cliente']]
    saldo[k] += int(a['saldo_clp'])
    d = (HOY - dt.date.fromisoformat(a['fecha_ultimo_movimiento'])).days
    dias[k] = min(dias.get(k, 10**9), d)
enriq = [c for c in crm if norm(c['rut']) in saldo]
alerta = [c for c in enriq if saldo[norm(c['rut'])] >= 20_000_000 and dias[norm(c['rut'])] >= 60]
res = dict(hoy=str(HOY), registros_origen=origen, crm=len(crm), core=len(core), cuentas=len(ctas),
    perfiles_unificados=perfiles, consolidacion_pct=round(100*(1-perfiles/origen),1),
    contactos_enriquecidos=len(enriq), suma_saldo_enriquecidos=sum(saldo[norm(c['rut'])] for c in enriq),
    contactos_alerta=len(alerta), alerta_por_owner=dict(collections.Counter(c['owner'] for c in alerta)),
    enriquecidos_por_owner=dict(collections.Counter(c['owner'] for c in enriq)))
print(json.dumps(res, indent=1, ensure_ascii=False))
