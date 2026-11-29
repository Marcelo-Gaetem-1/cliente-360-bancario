"""Genera datos ficticios a escala para Cliente 360 Bancario (semilla fija => reproducible)."""
import csv, random, datetime as dt
random.seed(360)
HOY = dt.date(2026, 11, 28)
NOMBRES = "Ana Pedro Tomás Camila Diego Javiera Fernanda María Carlos Sofía Valentina Matías Benjamín Isidora Florencia Martina Agustín Vicente Joaquín Catalina Antonia Ignacio Francisca Sebastián Constanza Felipe Daniela Cristóbal Josefa Nicolás Paula Gabriel Trinidad Lucas Emilia Tomás Renata Maximiliano Amanda Gaspar".split()
APELLIDOS = "Rojas Soto Vera Fuentes Herrera Muñoz Olivares Delgado Jiménez Castro Reyes González Muñoz Díaz Pérez Sepúlveda Morales Rodríguez Silva Contreras Martínez López Araya Flores Espinoza Valenzuela Tapia Sánchez Carrasco Gutiérrez Castillo Torres Vargas Núñez Cortés Ramírez Pizarro Álvarez Vásquez Cáceres".split()
def dv(n):
    s, m = 0, 2
    for d in reversed(str(n)):
        s += int(d) * m; m = 2 if m == 7 else m + 1
    r = 11 - s % 11
    return '0' if r == 11 else 'K' if r == 10 else str(r)
def fmt(n, d, style):
    s = str(n)
    if style == 'dots':  return f"{int(s):,}".replace(',', '.') + '-' + d
    if style == 'dash':  return f"{s}-{d}"
    if style == 'plain': return f"{s}{d}"
    if style == 'lowk':  return f"{int(s):,}".replace(',', '.') + '-' + d.lower()
def norm(r):
    if not r: return None
    x = r.replace('.', '').replace('-', '').strip().upper()
    return x if len(x) >= 8 else None
used = set()
def nuevo_rut():
    while True:
        n = random.randint(5_000_000, 26_000_000)
        if n not in used: used.add(n); return n, dv(n)
def ascii_mail(s): 
    import unicodedata; return unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode().lower()

# --- base original (se conserva) ---
base_cli = list(csv.DictReader(open('data/clientes_flexcube.csv', encoding='utf-8')))
base_cta = list(csv.DictReader(open('data/cuentas_flexcube.csv', encoding='utf-8')))
for r in base_cli:
    k = norm(r['rut'])
    if k: used.add(int(k[:-1]))
base_crm = list(csv.DictReader(open('data/contactos_crm.csv', encoding='utf-8')))
for r in base_crm:
    k = norm(r['RUT__c'])
    if k: used.add(int(k[:-1]))

N_CORE = 5000
clientes, cuentas, crm = [], [], []
personas = []
for i in range(N_CORE):
    n, d = nuevo_rut()
    nom, ape = random.choice(NOMBRES), random.choice(APELLIDOS)
    p = dict(id=f"FX{i+100:05d}", n=n, d=d, nom=nom, ape=ape,
             email=f"{ascii_mail(nom)}.{ascii_mail(ape)}{i}@example.com", tel=f"+5699{i:07d}")
    personas.append(p)
    clientes.append(dict(id_cliente=p['id'], rut=fmt(n, d, random.choice(['dots','dash','plain'])),
        nombres=nom, apellidos=ape, email=p['email'], telefono=p['tel'],
        segmento=random.choices(['Personas','Preferente','Privada'], [70,25,5])[0],
        fecha_alta=str(HOY - dt.timedelta(days=random.randint(200, 6000)))))
    seg_mult = {'Personas':1,'Preferente':4,'Privada':15}[clientes[-1]['segmento']]
    for j in range(random.choices([1,2,3], [55,35,10])[0]):
        saldo = int(min(random.lognormvariate(14.2, 1.1) * seg_mult, 900_000_000))
        inactivo = random.random() < 0.25
        dias = random.randint(60, 400) if inactivo else random.randint(0, 59)
        cuentas.append(dict(id_cuenta=f"CTA-{len(cuentas)+100:06d}", id_cliente=p['id'],
            tipo_producto=random.choice(['Cuenta Corriente','Cuenta Vista','Cuenta de Ahorro','Depósito a Plazo']),
            saldo_clp=saldo, fecha_apertura=clientes[-1]['fecha_alta'],
            fecha_ultimo_movimiento=str(HOY - dt.timedelta(days=dias)), estado='Activa'))

OWNERS = ['MARCELO', 'EJEC_A', 'EJEC_B']
caso_count = {}
def add_crm(nom, ape, email, tel, rut, caso):
    crm.append(dict(FirstName=nom, LastName=ape, Email=email, Phone=tel, RUT__c=rut or '',
                    Origen__c='Cliente360', OwnerKey=OWNERS[int(tel[-4:]) % 3], Caso=caso))
    caso_count[caso] = caso_count.get(caso, 0) + 1
# 2.400 clientes del core también están en el CRM, con el RUT escrito como sea
en_crm = random.sample(personas, 2400)
trunc_used = {'9876'}
for p in en_crm:
    r = random.random()
    if r < 0.03:
        t = str(p['n'])[:4]
        while t in trunc_used: t = str(p['n'])[:len(t)+1]
        trunc_used.add(t); add_crm(p['nom'], p['ape'], p['email'], p['tel'], t, 'rut_truncado')
    elif r < 0.05: add_crm(p['nom'], p['ape'], p['email'], p['tel'], None, 'sin_rut')
    else:
        st = random.choice(['dots','dash','plain'] + (['lowk'] if p['d']=='K' else []))
        add_crm(p['nom'], p['ape'], p['email'], p['tel'], fmt(p['n'], p['d'], st), 'match_core')
        if random.random() < 0.06:   # duplicado en el CRM, otro formato y otro email
            st2 = random.choice([s for s in ['dots','dash','plain'] if s != st and not (st=='lowk' and s=='dots')])
            add_crm(p['nom'], p['ape'], f"{ascii_mail(p['nom'])}.trabajo{p['id']}@example.com", p['tel'], fmt(p['n'], p['d'], st2), 'duplicado_crm')
# 1.200 prospectos solo CRM (no son clientes del banco)
for i in range(1200):
    n, d = nuevo_rut(); nom, ape = random.choice(NOMBRES), random.choice(APELLIDOS)
    add_crm(nom, ape, f"{ascii_mail(nom)}.{ascii_mail(ape)}.p{i}@example.com", f"+5698{i:07d}", fmt(n, d, random.choice(['dots','dash','plain'])), 'solo_crm')
# 30 homónimos: mismo nombre y apellido que un cliente del core, pero otra persona (otro RUT)
for p in random.sample(personas, 30):
    n, d = nuevo_rut()
    add_crm(p['nom'], p['ape'], f"{ascii_mail(p['nom'])}.{ascii_mail(p['ape'])}.h{n}@example.com", f"+5697{n%10**7:07d}", fmt(n, d, 'dots'), 'homonimo')
random.shuffle(crm)

# salida: base original + nuevos (Flexcube); CRM solo nuevos (los 12 originales ya están en la org)
with open('data/escala/clientes_flexcube.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f, fieldnames=list(base_cli[0].keys())); w.writeheader(); w.writerows(base_cli+clientes)
with open('data/escala/cuentas_flexcube.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f, fieldnames=list(base_cta[0].keys())); w.writeheader(); w.writerows(base_cta+cuentas)
with open('data/escala/contactos_crm_escala.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f, fieldnames=list(crm[0].keys())); w.writeheader(); w.writerows(crm)
print('core clientes', len(base_cli)+len(clientes), 'cuentas', len(base_cta)+len(cuentas), 'crm nuevos', len(crm))
print(caso_count)
