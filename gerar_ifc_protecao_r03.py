# -*- coding: utf-8 -*-
"""Separa o disjuntor e o DR do controlador da piscina (prancha R03, nota 2).

    python gerar_ifc_protecao_r03.py [saida.ifc]
    python preparar_modelo.py <saida.ifc>

A descrição do controlador (peça 92112) trazia "220V - disj. 10A + DR 30mA" e, no quantitativo, parecia
que controlador, disjuntor e DR eram uma peça só. Aqui:
  * o controlador fica só como "Controlador Smartpool Tholz + fonte 150 W (piscina), 220 V, h = 1,50 m";
  * entram duas peças próprias dentro do QDC-PISCINA (92111): Disjuntor 10A (tag 92121) e DR 30mA (92122),
    no sistema PISCINA - ELÉTRICA e no pavimento do QDC, categoria "Elemento de instalação".
A prancha não dá polos nem medidas: disjuntor monopolar e DR bipolar em módulos DIN (1,8 e 3,6 cm de
largura, 9 cm de altura, 7 cm de profundidade), no meio do QDC. Geometria aproximada, a confirmar.
Para com mensagem se a tag 92121 já existe.
"""
import base64, gzip, json, re, sys, uuid

FONTE = 'modelo.json'
SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
PRANCHA = 'Prancha ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03 (10/12/2026)'
DESLOC_Z = 120.0
QDC_X, QDC_Y, QDC_Z0, QDC_ALT = (1537.9, 1550.6), (521.1, 556.0), 55.0, 45.0   # o mesmo de gerar_ifc_cotas_r03.py
PROF, ALT = 7.0, 9.0
PECAS = [
    ('92121', 'Disjuntor 10A', 1.8, -2.7,
     'Disjuntor termomagnético 10A, 220 V - proteção do controlador Smartpool (piscina)',
     {'Equipamento': 'Disjuntor termomagnético', 'Corrente nominal': '10 A', 'Tensão': '220 V',
      'Polos': 'a confirmar (assumido monopolar)', 'Circuito protegido': 'Controlador Smartpool + fonte 150 W (piscina)'}),
    ('92122', 'DR 30mA', 3.6, 0.0,
     'Dispositivo DR 30mA, 220 V - proteção do controlador Smartpool (piscina)',
     {'Equipamento': 'Dispositivo diferencial residual (DR)', 'Sensibilidade': '30 mA', 'Tensão': '220 V',
      'Polos': 'a confirmar (assumido bipolar)', 'Circuito protegido': 'Controlador Smartpool + fonte 150 W (piscina)'}),
]
DESC_CTRL = 'Controlador Smartpool Tholz + fonte 150 W (piscina), 220 V, h = 1,50 m'


def esc(s):
    return ''.join(c if ord(c) < 128 else '\\X\\%02X' % ord(c) for c in s).replace("'", "''")


def guid_ifc():
    a = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$'
    n, s = uuid.uuid4().int, ''
    for _ in range(22):
        n, r = divmod(n, 64)
        s = a[r] + s
    return s


def fnum(x): return ('%.12g' % x) + ('.' if ('.' not in '%.12g' % x and 'e' not in '%.12g' % x) else '')


texto = gzip.decompress(base64.b64decode(json.load(open(FONTE, encoding='utf-8'))['gz'])).decode('latin1')
if ":92121'" in texto:
    sys.exit('O disjuntor e o DR já estão neste IFC (tag 92121). Nada a fazer.')
linhas = texto.split('\n')
onde, por_tag = {}, {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m:
        onde[int(m.group(1))] = i
        t = re.match(r"#\d+=IFC\w+\(.*,'(\d{5,8})'\);\s*$", l)
        if t:
            por_tag[t.group(1)] = int(m.group(1))
ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]
proximo = [max(onde) + 1]
novas = []


def nova(e):
    i = proximo[0]; proximo[0] += 1
    novas.append('#%d=%s;' % (i, e))
    return i


qdc, ctrl = por_tag['92111'], por_tag['92112']
dono = '#' + str(ids(corpo(qdc))[0])
lugar_qdc = ids(corpo(qdc))[1]
contexto = ids(corpo(ids(corpo(ids(corpo(qdc))[2]))[0]))[0]


def pset_novo(el, conjunto, valores):
    filhas = [nova("IFCPROPERTYSINGLEVALUE('%s',$,IFCTEXT('%s'),$)" % (esc(n), esc(v))) for n, v in valores.items()]
    ps = nova("IFCPROPERTYSET('%s',%s,'%s',$,(%s))" % (guid_ifc(), dono, esc(conjunto), ','.join('#%d' % f for f in filhas)))
    nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, ps))


def caixa(cx, cy, z0, lx, ly, altura):
    perfil = nova("IFCRECTANGLEPROFILEDEF(.AREA.,'Caixa',#%d,%s,%s)" % (nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(lx), fnum(ly)))
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % (fnum(cx), fnum(cy), fnum(z0 + DESLOC_Z)))
    pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, nova('IFCDIRECTION((0.,0.,1.))'), nova('IFCDIRECTION((1.,0.,0.))')))
    sol = nova('IFCEXTRUDEDAREASOLID(#%d,#%d,#9,%s)' % (perfil, pos, fnum(altura)))
    rep = nova("IFCSHAPEREPRESENTATION(#%d,'Body','SweptSolid',(#%d))" % (contexto, sol))
    return nova('IFCPRODUCTDEFINITIONSHAPE($,$,(#%d))' % rep)


def listas_com(el):
    out = []
    for i, l in enumerate(linhas):
        if 'IFCRELCONTAINEDINSPATIALSTRUCTURE' in l or 'IFCRELASSIGNSTOGROUP' in l:
            m = re.search(r'\(((?:#\d+,?)+)\)', l)
            if m and ('#%d' % el) in [x.strip() for x in m.group(1).split(',')]:
                out.append(i)
    return out


# ---- peças novas, no meio do QDC (a face da parede é x = 1537,9; o quadro avança em +x)
cx = QDC_X[0] + PROF / 2 + 0.5
cy0 = (QDC_Y[0] + QDC_Y[1]) / 2
z0 = QDC_Z0 + (QDC_ALT - ALT) / 2
novos = []
for tag, nome, larg, dy, desc, espec in PECAS:
    lp = nova('IFCLOCALPLACEMENT(#%d,#%d)' % (ids(corpo(lugar_qdc))[0], nova('IFCAXIS2PLACEMENT3D(#3,$,$)')))
    el = nova("IFCDISTRIBUTIONELEMENT('%s',%s,'%s',$,'%s',#%d,#%d,'%s')" % (
        guid_ifc(), dono, esc('Dispositivo de proteção:%s:%s' % (nome, tag)), esc('Dispositivo de proteção:%s' % nome),
        lp, caixa(cx, cy0 + dy, z0, PROF, larg, ALT), tag))
    pset_novo(el, 'Dados de identidade', {'Descrição do Material': desc, 'Comentários': PRANCHA + ' - nota 2'})
    pset_novo(el, 'Elétrica (prancha R03)', dict(espec, **{'Instalação': 'Dentro do QDC-PISCINA', 'Origem': PRANCHA}))
    novos.append(el)
for i in listas_com(qdc):
    m = re.search(r'\(((?:#\d+,?)+)\)', linhas[i])
    linhas[i] = linhas[i].replace(m.group(0), '(%s,%s)' % (m.group(1), ','.join('#%d' % x for x in novos)), 1)

# ---- o controlador deixa de citar o disjuntor e o DR na descrição
trocas = {'Descrição do Material': DESC_CTRL,
          'Proteção': 'Disjuntor 10A e DR 30mA no QDC-PISCINA (peças próprias: 92121 e 92122)'}
feitas = set()
for l in list(linhas):
    if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % ctrl, l):
        for p in ids(corpo(ids(l)[-1]))[1:]:
            if p not in onde:
                continue
            for nome, valor in trocas.items():
                if re.match(r"#\d+=IFCPROPERTYSINGLEVALUE\('%s'," % re.escape(esc(nome)), corpo(p)):
                    fim = '\r' if corpo(p).endswith('\r') else ''
                    linhas[onde[p]] = re.sub(r"(,\$,IFC[A-Z]+)\('(?:[^']|'')*'\)", lambda m: "%s('%s')" % (m.group(1), esc(valor)),
                                             corpo(p).rstrip('\r'), count=1) + fim
                    feitas.add(nome)
if feitas != set(trocas):
    sys.exit('não achei no controlador: %s' % (set(trocas) - feitas))

inicio = next(i for i, l in enumerate(linhas) if l.strip() == 'DATA;')
fim = next(i for i, l in enumerate(linhas) if i > inicio and l.startswith('ENDSEC;'))
saida = []
for i, l in enumerate(linhas):
    if i == fim and novas:
        saida.extend(novas); novas = []
    saida.append(l)
final = '\n'.join(saida)
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, final, count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('disjuntor 92121 e DR 92122 criados; controlador ajustado; gerado: %s' % SAIDA)
