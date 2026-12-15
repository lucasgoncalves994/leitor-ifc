# -*- coding: utf-8 -*-
"""Modela os cabos PP 4x2,5mm² 0,6/1kV DENTRO dos eletrodutos Z1, Z2 e Z3 (pedido de 15/12/2026).

    python gerar_ifc_cabos_r03.py [saida.ifc] [modelo.json de origem]
    python preparar_modelo.py <saida.ifc>

Até aqui o cabo só existia como propriedade de cada eletroduto ("Cabos (prancha R03)"). Agora cada trecho de
eletroduto ganha o(s) seu(s) trecho(s) de cabo: um cilindro no mesmo eixo, do mesmo comprimento. O Z2 (PEAD Ø40)
leva dois cabos lado a lado (Z2-A e Z2-B, a 0,6 cm do eixo, para cada lado).

IFC2X3 não tem IfcCableSegment (é do IFC4): o cabo é um IfcFlowSegment com tipo **IfcCableSegmentType**
(.CABLESEGMENT.), ligado por IfcRelDefinesByType. O leitor reconhece esse tipo e põe a peça na categoria
"Cabo", sem DN e fora dos metros de tubo.

Diâmetro externo do cabo: a prancha não dá; **assumido 11 mm** (medida usual do PP 4x2,5mm²).
Tags: cabo = tag do eletroduto + 2000 (92001 -> 94001); o segundo cabo do Z2 = tag do eletroduto + 2500.
Mesmo sistema e pavimento do eletroduto. Para com mensagem se a tag 94001 já existe.
gerar_ifc_cotas_r03.py move os cabos junto com os eletrodutos.
"""
import base64, gzip, json, math, re, sys, uuid

SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
FONTE = sys.argv[2] if len(sys.argv) > 2 else 'modelo.json'
PRANCHA = 'Prancha ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03 (10/12/2026)'
R_CABO = 0.55                       # cm (Ø 11 mm, assumido)
AFASTA_Z2 = 0.6                     # cm, cada cabo do Z2 para um lado do eixo
FAMILIA = 'Cabo PP 4x2,5mm² - 0,6/1kV'
TIPO = 'PP 4x2,5mm²'
TRECHOS = [('Z1', 92001, 7), ('Z2', 92011, 5), ('Z3', 92021, 4)]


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
if ",'94001');" in texto:
    sys.exit('Os cabos já estão neste IFC (tag 94001). Nada a fazer.')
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
corpo = lambda i: linhas[onde[i]].rstrip('\r')
proximo = [max(onde) + 1]
novas = []


def nova(e):
    i = proximo[0]; proximo[0] += 1
    novas.append('#%d=%s;' % (i, e))
    return i


def numeros(i):
    return [float(x) for x in re.findall(r'-?\d+(?:\.\d*)?(?:E[-+]?\d+)?', corpo(i).split('((', 1)[1].split('))', 1)[0])]


def solido(el):
    rep = ids(corpo(ids(corpo(el))[2]))[0]
    return next(it for it in ids(corpo(rep))[1:] if 'IFCEXTRUDEDAREASOLID' in corpo(it))


ref = por_tag['92001']
dono = '#' + str(ids(corpo(ref))[0])
contexto = ids(corpo(ids(corpo(ids(corpo(ref))[2]))[0]))[0]
lugar_pai = ids(corpo(ids(corpo(ref))[1]))[0]


def pset_novo(el, conjunto, valores):
    filhas = [nova("IFCPROPERTYSINGLEVALUE('%s',$,IFCTEXT('%s'),$)" % (esc(n), esc(v))) for n, v in valores.items()]
    ps = nova("IFCPROPERTYSET('%s',%s,'%s',$,(%s))" % (guid_ifc(), dono, esc(conjunto), ','.join('#%d' % f for f in filhas)))
    nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, ps))


def listas_com(el):
    out = []
    for i, l in enumerate(linhas):
        if 'IFCRELCONTAINEDINSPATIALSTRUCTURE' in l or 'IFCRELASSIGNSTOGROUP' in l:
            m = re.search(r'\(((?:#\d+,?)+)\)', l)
            if m and ('#%d' % el) in [x.strip() for x in m.group(1).split(',')]:
                out.append(i)
    return out


def cabo(tag, circuito, ponto, direcao, ref_dir, comprimento, eletroduto):
    perfil = nova("IFCCIRCLEPROFILEDEF(.AREA.,'%s',#%d,%s)" % (esc('Cabo PP 4x2,5'), nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(R_CABO)))
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % tuple(fnum(x) for x in ponto))
    eixo = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in direcao))
    refd = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in ref_dir))
    pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo, refd))
    sol = nova('IFCEXTRUDEDAREASOLID(#%d,#%d,#9,%s)' % (perfil, pos, fnum(comprimento)))
    rep = nova("IFCSHAPEREPRESENTATION(#%d,'Body','SweptSolid',(#%d))" % (contexto, sol))
    forma = nova('IFCPRODUCTDEFINITIONSHAPE($,$,(#%d))' % rep)
    lp = nova('IFCLOCALPLACEMENT(#%d,#%d)' % (lugar_pai, nova('IFCAXIS2PLACEMENT3D(#3,$,$)')))
    el = nova("IFCFLOWSEGMENT('%s',%s,'%s',$,'%s',#%d,#%d,'%s')" % (
        guid_ifc(), dono, esc(FAMILIA + ':' + TIPO + ':' + tag), esc(FAMILIA + ':' + TIPO), lp, forma, tag))
    # sem "Descrição do Material": o texto "circuito Z1, dentro do eletroduto 92004" aparecia em outros programas
    # e separava cabos iguais em linhas diferentes (pedido do projetista, 15/12/2026). O circuito fica só no
    # conjunto "Elétrica (prancha R03)".
    pset_novo(el, 'Dados de identidade', {'Comentários': PRANCHA})
    pset_novo(el, 'Elétrica (prancha R03)', {
        'Circuito': circuito, 'Seção': '4x2,5mm²', 'Isolação': '0,6/1kV',
        'Diâmetro externo': '11 mm (assumido; a prancha não dá)', 'Eletroduto': eletroduto,
        'Comprimento (m)': ('%.3f' % (comprimento / 100)).replace('.', ','), 'Origem': PRANCHA})
    return el


cabos, total = [], {}
listas = None
for cod, tag0, n in TRECHOS:
    for k in range(n):
        tag = str(tag0 + k)
        el = por_tag.get(tag)
        if el is None:
            sys.exit('eletroduto %s não encontrado' % tag)
        listas = listas or listas_com(el)
        a = ids(corpo(solido(el)))
        pos = ids(corpo(a[1]))
        p0, d, r = numeros(pos[0]), numeros(pos[1]), numeros(pos[2])
        compr = float(re.search(r',([-\d.E+]+)\)\s*;?\s*$', corpo(solido(el))).group(1))
        if cod == 'Z2':
            for nome, s in (('Z2-A', -1), ('Z2-B', 1)):
                p = [p0[i] + s * AFASTA_Z2 * r[i] for i in range(3)]
                cabos.append(cabo(str(int(tag) + (2000 if s < 0 else 2500)), nome, p, d, r, compr, tag))
                total[nome] = total.get(nome, 0) + compr
        else:
            cabos.append(cabo(str(int(tag) + 2000), cod, p0, d, r, compr, tag))
            total[cod] = total.get(cod, 0) + compr

# tipo IfcCableSegmentType (é por ele que o leitor reconhece o cabo)
tipo = nova("IFCCABLESEGMENTTYPE('%s',%s,'%s',$,$,$,$,$,$,.CABLESEGMENT.)" % (guid_ifc(), dono, esc(FAMILIA)))
nova("IFCRELDEFINESBYTYPE('%s',%s,$,$,(%s),#%d)" % (guid_ifc(), dono, ','.join('#%d' % c for c in cabos), tipo))
# mesmo pavimento e mesmo sistema dos eletrodutos
for i in listas:
    m = re.search(r'\(((?:#\d+,?)+)\)', linhas[i])
    linhas[i] = linhas[i].replace(m.group(0), '(%s,%s)' % (m.group(1), ','.join('#%d' % x for x in cabos)), 1)

print('cabos: %d trechos; ' % len(cabos) + ', '.join('%s %.2f m' % (k, v / 100) for k, v in sorted(total.items())) +
      ' = %.2f m' % (sum(total.values()) / 100))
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
print('gerado: %s' % SAIDA)
