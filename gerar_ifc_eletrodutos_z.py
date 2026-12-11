# -*- coding: utf-8 -*-
"""Acrescenta ao IFC da piscina o traçado da prancha de iluminação R03.

    python gerar_ifc_eletrodutos_z.py [saida.ifc]
    python preparar_modelo.py <saida.ifc>        # regera o modelo.json do leitor

Fonte: ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03.pdf (planta 1:35 e 3D, 10/12/2026).
Parte do IFC embutido em `modelo.json` e grava outro arquivo STEP.

O que a prancha traz e o modelo NÃO tinha (o resto da prancha, os eletrodutos Ø25 dos
refletores, já existia no modelo e não é tocado):

  * Z1  eletroduto flexível PVC amarelo Ø25, fixo na laje: sobe pelo pilar a partir da
        caixa CP-Z1 e vai ao controlador LED, na casa de máquinas;
  * Z2  eletroduto flexível PEAD Ø40, sob o piso: do controlador à caixa CP-Z2 (25x25);
  * Z3  eletroduto flexível PEAD Ø25, sob o piso: do controlador à caixa CP-Z3 (12x12);
  * as três caixas de passagem de piso (CP-Z1 12x12, CP-Z2 25x25, CP-Z3 12x12);
  * o QDC-PISCINA e o controlador LED (h = 1,50 m), nos retângulos desenhados na planta.

COMO A PRANCHA FOI LIDA: a planta é vetorial. A caixa envolvente do fundo cinza (a
hidráulica do próprio modelo) mede 2403,2 x 1230,3 pt, que a 1:35 (12,347 mm/pt) dá
29,67 x 15,19 m, igual aos 29,67 x 15,19 m do `modelo.json`: mesma escala, sem rotação,
y invertido. Conferido também pelos eletrodutos amarelos da prancha, que caem em cima dos
tubos DN25 que o modelo já tem. Daí sai a posição em planta de cada trecho (precisão de
décimos de centímetro).

O QUE A PRANCHA NÃO DIZ (cotas assumidas, a confirmar com o projetista):
  * piso da casa de máquinas: topo da laje de concreto do modelo, z = -95 cm;
  * eletrodutos "sob o piso" (Z2, Z3): no meio dessa laje de 15 cm, z = -102,5 cm;
  * laje do teto onde corre o Z1: z = +247 cm (3,42 m acima do piso). O quantitativo da
    prancha dá 16 m de Z1; com este pé-direito o trecho modelado mede 15,7 m;
  * QDC e controlador: base a 1,50 m do piso (z = +55 cm), 45 cm de altura, profundidade
    igual à da planta (12,7 cm). Altura e profundidade são arbitrárias;
  * caixas de passagem: centradas em z = -60 cm (a altura dos eletrodutos dos refletores
    que chegam nelas), lado = altura;
  * diâmetro interno dos flexíveis (PEAD): 85% do externo.
As curvas (raio de concordância) são desprezadas: cada trecho reto vai de canto a canto.
Os eletrodutos não têm portas (a rede de portas é da tubulação).
"""
import base64, gzip, json, math, re, sys, uuid

FONTE = 'modelo.json'
SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
REF_TUBO_GUID = '28rISPYGL4OgcooAd7AEXW'        # eletroduto DN25 do sistema PISCINA - ELÉTRICA
PRANCHA = 'Prancha ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03 (10/12/2026)'

# ---------------------------------------------------------------- cotas assumidas (cm)
Z_PISO_CASA, Z_SOB_PISO, Z_TETO = -95.0, -102.5, 247.0
Z_CAIXA = -60.0
Z_QUADRO_BASE, ALT_QUADRO = Z_PISO_CASA + 150.0, 45.0
Z_LIGACAO = Z_QUADRO_BASE + 22.5           # onde os eletrodutos encostam nos quadros

# O IFC guarda o z deslocado em relação à cota que o leitor mostra: z do IFC = cota + 120 cm
# (medido: as caixas pedidas em z = -66 apareceram em -186). As cotas acima são as do leitor.
DESLOC_Z = 120.0

# ---------------------------------------------------------------- lidos da prancha (cm)
CP_Z1 = (1914.5, -437.0, 12.0)             # x, y do centro, lado
CP_Z2 = (2665.8, -390.7, 25.0)
CP_Z3 = (2716.8, 825.8, 12.0)
QDC = dict(nome='QDC-PISCINA', x=(1537.9, 1550.6), y=(521.1, 556.0))
CONTROLADOR = dict(nome='CONTROLADOR LED', x=(1537.9, 1550.6), y=(488.0, 519.0))


def pts(*v): return [tuple(p) for p in v]


Z1 = pts((CP_Z1[0], CP_Z1[1], Z_CAIXA + CP_Z1[2] / 2),
         (CP_Z1[0], CP_Z1[1], Z_TETO),
         (1923.0, -196.5, Z_TETO), (1901.7, -146.6, Z_TETO), (1554.8, 162.3, Z_TETO),
         (1532.4, 212.3, Z_TETO), (1532.4, 495.0, Z_TETO), (1532.4, 495.0, Z_LIGACAO))
Z2 = pts((1550.6, 505.0, Z_LIGACAO), (1550.6, 505.0, Z_SOB_PISO), (1837.0, 505.0, Z_SOB_PISO),
         (CP_Z2[0], -323.8, Z_SOB_PISO), (CP_Z2[0], CP_Z2[1], Z_SOB_PISO),
         (CP_Z2[0], CP_Z2[1], Z_CAIXA - CP_Z2[2] / 2))
Z3 = pts((1529.9, 512.0, Z_LIGACAO), (1529.9, 512.0, Z_SOB_PISO), (1529.9, 813.5, Z_SOB_PISO),
         (CP_Z3[0], CP_Z3[1], Z_SOB_PISO), (CP_Z3[0], CP_Z3[1], Z_CAIXA - CP_Z3[2] / 2))

CIRCUITOS = [
    dict(cod='Z1', pts=Z1, dn=25, tipo='Eletroduto flexível PVC amarelo', mat='PVC amarelo', tag0=92001,
         desc='Eletroduto flexível PVC amarelo Ø25mm, 1 cabo PP 4x2,5mm² - 0,6/1kV, fixo na laje'),
    dict(cod='Z2', pts=Z2, dn=40, tipo='Eletroduto flexível PEAD', mat='PEAD', tag0=92011,
         desc='Eletroduto flexível PEAD Ø40mm, 2 cabos PP 4x2,5mm² - 0,6/1kV (Z2-A / Z2-B), sob o piso'),
    dict(cod='Z3', pts=Z3, dn=25, tipo='Eletroduto flexível PEAD', mat='PEAD', tag0=92021,
         desc='Eletroduto flexível PEAD Ø25mm, 1 cabo PP 4x2,5mm² - 0,6/1kV, sob o piso'),
]


# ---------------------------------------------------------------- utilidades
def esc(s):
    return ''.join(c if ord(c) < 128 else '\\X\\%02X' % ord(c) for c in s)


def guid_ifc():
    alfabeto = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$'
    n, saida = uuid.uuid4().int, ''
    for _ in range(22):
        n, r = divmod(n, 64)
        saida = alfabeto[r] + saida
    return saida


def vet(a, b): return [x - y for x, y in zip(a, b)]
def norma(a): return math.sqrt(sum(x * x for x in a))
def unit(a): n = norma(a); return [x / n for x in a]
def fnum(x): return ('%.12g' % x) + ('.' if ('.' not in '%.12g' % x and 'e' not in '%.12g' % x) else '')


pacote = json.load(open(FONTE, encoding='utf-8'))
texto = gzip.decompress(base64.b64decode(pacote['gz'])).decode('latin1')
if "':92001'" in texto or ':92001\'' in texto:
    sys.exit('Os eletrodutos Z da prancha R03 já estão neste IFC (tag 92001). Nada a fazer.')
linhas = texto.split('\n')
onde = {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m:
        onde[int(m.group(1))] = i

ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]
txt = lambda i: corpo(i).split('=', 1)[1].rstrip().rstrip(';')
proximo = [max(onde) + 1]
novas = []


def nova(entidade):
    i = proximo[0]
    proximo[0] += 1
    novas.append('#%d=%s;' % (i, entidade))
    return i


ref = next((i for i, ix in onde.items() if linhas[ix].startswith('#%d=IFCFLOWSEGMENT(\'%s\'' % (i, REF_TUBO_GUID))), None)
if ref is None:
    sys.exit('eletroduto de referência %s não encontrado' % REF_TUBO_GUID)
dono = '#' + str(ids(corpo(ref))[0])
identidade = ids(corpo(ref))[1]                      # lugar do tubo (identidade no referencial comum)
shape_ref = ids(corpo(ref))[2]
contexto = ids(corpo(ids(corpo(shape_ref))[0]))[0]


def psets_do_elemento(el):
    return [ids(l)[-1] for l in linhas if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l)]


def listas_com(el):
    achadas = []
    for i, l in enumerate(linhas):
        if 'IFCRELCONTAINEDINSPATIALSTRUCTURE' in l or 'IFCRELASSIGNSTOGROUP' in l:
            m = re.search(r'\(((?:#\d+,?)+)\)', l)
            if m and ('#%d' % el) in [x.strip() for x in m.group(1).split(',')]:
                achadas.append(i)
    return achadas


def literal(valor):
    return "'%s'" % esc(valor) if isinstance(valor, str) else fnum(valor)


def clonar_pset(ps, trocas):
    filhas = ids(corpo(ps))[1:]
    novas_filhas = []
    for p in filhas:
        if p not in onde:
            novas_filhas.append(p)
            continue
        l = txt(p)
        m = re.match(r"IFCPROPERTYSINGLEVALUE\('((?:[^']|'')*)',\$,(IFC[A-Z]+)\((.*)\),(\$|#\d+)\)$", l)
        if m:
            for nome, valor in trocas.items():
                if m.group(1) == esc(nome):
                    l = "IFCPROPERTYSINGLEVALUE('%s',$,%s(%s),%s)" % (m.group(1), m.group(2), literal(valor), m.group(4))
                    break
        novas_filhas.append(nova(l))
    cab = txt(ps)
    cab = re.sub(r"^(IFC[A-Z]+)\('[^']{22}'", lambda m: "%s('%s'" % (m.group(1), guid_ifc()), cab)
    cab = re.sub(r'\(((?:#\d+,)*#\d+)\)\)$', '(' + ','.join('#%d' % x for x in novas_filhas) + '))', cab)
    return nova(cab)


def pset_novo(el, conjunto, valores):
    """conjunto de propriedades escritas à mão (texto ou número) ligado ao elemento"""
    filhas = []
    for nome, v in valores.items():
        tipo = 'IFCTEXT' if isinstance(v, str) else 'IFCLENGTHMEASURE'
        filhas.append(nova("IFCPROPERTYSINGLEVALUE('%s',$,%s(%s),$)" % (esc(nome), tipo, literal(v))))
    ps = nova("IFCPROPERTYSET('%s',%s,'%s',$,(%s))" % (guid_ifc(), dono, esc(conjunto), ','.join('#%d' % f for f in filhas)))
    nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, ps))


# ---------------------------------------------------------------- geometria
def local_novo():
    return nova('IFCLOCALPLACEMENT(#%d,#%d)' % (ids(corpo(identidade))[0], nova('IFCAXIS2PLACEMENT3D(#3,$,$)')))


def ref_perpendicular(d):
    """vetor unitário perpendicular a d (para a direção de referência do perfil)"""
    base = [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0]
    c = [d[1] * base[2] - d[2] * base[1], d[2] * base[0] - d[0] * base[2], d[0] * base[1] - d[1] * base[0]]
    return unit(c)


def cilindro(raio, comprimento, inicio, sentido):
    perfil = nova("IFCCIRCLEPROFILEDEF(.AREA.,'%s',#%d,%s)" % (esc('Eletroduto'), nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(raio)))
    eixo = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in sentido))
    refd = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in ref_perpendicular(sentido)))
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % (fnum(inicio[0]), fnum(inicio[1]), fnum(inicio[2] + DESLOC_Z)))
    pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo, refd))
    return nova('IFCEXTRUDEDAREASOLID(#%d,#%d,#9,%s)' % (perfil, pos, fnum(comprimento)))


def caixa(cx, cy, z0, lx, ly, altura):
    perfil = nova("IFCRECTANGLEPROFILEDEF(.AREA.,'%s',#%d,%s,%s)" % (esc('Caixa'), nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(lx), fnum(ly)))
    eixo = nova('IFCDIRECTION((0.,0.,1.))')
    refd = nova('IFCDIRECTION((1.,0.,0.))')
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % (fnum(cx), fnum(cy), fnum(z0 + DESLOC_Z)))
    pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo, refd))
    return nova('IFCEXTRUDEDAREASOLID(#%d,#%d,#9,%s)' % (perfil, pos, fnum(altura)))


def forma(solido):
    rep = nova("IFCSHAPEREPRESENTATION(#%d,'Body','SweptSolid',(#%d))" % (contexto, solido))
    return nova('IFCPRODUCTDEFINITIONSHAPE($,$,(#%d))' % rep)


def elemento(classe, nome_completo, objtype, solido, tag):
    return nova("%s('%s',%s,'%s',$,'%s',#%d,#%d,'%s')" % (
        classe, guid_ifc(), dono, esc(nome_completo), esc(objtype), local_novo(), forma(solido), tag))


novos_ids = []
ps_ref = psets_do_elemento(ref)
contagem = {}

# ---- eletrodutos: um elemento por trecho reto
for c in CIRCUITOS:
    raio = c['dn'] / 20.0                                  # DN em mm -> raio em cm
    ext = c['dn'] / 10.0
    inte = round(ext * 0.85, 2)
    objtype = 'Tipos de tubos:%s Ø%dmm' % (c['tipo'], c['dn'])
    total = 0.0
    for k, (a, b) in enumerate(zip(c['pts'], c['pts'][1:])):
        d = vet(b, a)
        compr = norma(d)
        if compr < 0.01:
            continue
        total += compr
        tag = str(c['tag0'] + k)
        sol = cilindro(raio, compr, a, unit(d))
        el = elemento('IFCFLOWSEGMENT', objtype + ':' + tag, objtype, sol, tag)
        trocas = {'Tamanho': 'Ø%d' % c['dn'], 'Diâmetro externo': ext, 'Diâmetro interno': inte, 'Diâmetro': ext,
                  'Tamanho total': 'Ø%d mm' % c['dn'], 'Length': compr, 'Comprimento': compr}
        for ps in ps_ref:
            novo_ps = clonar_pset(ps, trocas)
            nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, novo_ps))
        pset_novo(el, 'Identificação da prancha', {'Circuito': c['cod'], 'Descrição do Material': c['desc'], 'Origem': PRANCHA})
        novos_ids.append(el)
    contagem[c['cod']] = total
    print('%s: %d trechos, %.1f m (Ø%d)' % (c['cod'], len(c['pts']) - 1, total / 100, c['dn']))

# ---- caixas de passagem de piso e quadros
def peca_caixa(nome, cx, cy, z0, lx, ly, alt, tag, desc):
    el = elemento('IFCDISTRIBUTIONELEMENT', 'Caixa de passagem de piso:%s:%s' % (nome, tag),
                  'Caixa de passagem de piso:%s' % nome, caixa(cx, cy, z0, lx, ly, alt), tag)
    pset_novo(el, 'Dados de identidade', {'Descrição do Material': desc, 'Comentários': PRANCHA})
    pset_novo(el, 'Cotas', {'Largura': lx, 'Profundidade': ly, 'Altura': alt})
    novos_ids.append(el)


for nome, (cx, cy, lado), tag in (('CP-Z1 12x12cm', CP_Z1, '92101'), ('CP-Z2 25x25cm', CP_Z2, '92102'), ('CP-Z3 12x12cm', CP_Z3, '92103')):
    peca_caixa(nome, cx, cy, Z_CAIXA - lado / 2, lado, lado, lado, tag,
               'Caixa de passagem de piso %dx%dcm, emenda estanque IP68' % (lado, lado))

for q, tag, desc in ((QDC, '92111', 'Quadro de distribuição da piscina (QDC-PISCINA), instalado a h = 1,50 m'),
                     (CONTROLADOR, '92112', 'Controlador LED Smartpool + fonte, instalado a h = 1,50 m')):
    x0, x1 = q['x']; y0, y1 = q['y']
    el = elemento('IFCDISTRIBUTIONELEMENT', 'Quadro elétrico:%s:%s' % (q['nome'], tag), 'Quadro elétrico:%s' % q['nome'],
                  caixa((x0 + x1) / 2, (y0 + y1) / 2, Z_QUADRO_BASE, x1 - x0, y1 - y0, ALT_QUADRO), tag)
    pset_novo(el, 'Dados de identidade', {'Descrição do Material': desc, 'Comentários': PRANCHA})
    novos_ids.append(el)

# ---- mesmo pavimento e mesmo sistema (PISCINA - ELÉTRICA) do eletroduto de referência
for i in listas_com(ref):
    m = re.search(r'\(((?:#\d+,?)+)\)', linhas[i])
    linhas[i] = linhas[i].replace(m.group(0), '(%s,%s)' % (m.group(1), ','.join('#%d' % x for x in novos_ids)), 1)

# ------------------------------------------------------------------ gravar
inicio = next(i for i, l in enumerate(linhas) if l.strip() == 'DATA;')
fim = next(i for i, l in enumerate(linhas) if i > inicio and l.startswith('ENDSEC;'))
saida = []
for i, l in enumerate(linhas):
    if i == fim and novas:
        saida.extend(novas)
        novas = []
    saida.append(l)
final = '\n'.join(saida)
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, final, count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('criadas %d peças; gerado: %s (%.1f MB)' % (len(novos_ids), SAIDA, len(final) / 1048576))
