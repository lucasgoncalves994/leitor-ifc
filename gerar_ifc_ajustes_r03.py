# -*- coding: utf-8 -*-
"""Ajustes de especificação da prancha R03 sobre o modelo da piscina (12/12/2026).

    python gerar_ifc_ajustes_r03.py [saida.ifc]
    python preparar_modelo.py <saida.ifc>

Roda sobre o `modelo.json` depois de gerar_ifc_eletrica_r03.py. Faz quatro coisas:
  1. Refletores: "RGB 18W"/"RGB 9W" viram "RGB 10W", 12 V, 4 fios (branco = comum; vermelho,
     verde, azul), para 25 mm, cabo original de 10 m (20 m no refletor do eletroduto maior do Z2).
  2. Circuitos do Z2 como a prancha: Z2-A com 3 refletores (x 2150, 2370 e 2886) e Z2-B com 2
     (parede leste). O 2886 estava rotulado Z2-B no código; a geometria não muda.
  3. Cabo PP 4x2,5mm² 0,6/1kV em cada eletroduto Z1/Z2/Z3 (Z2 leva 2 cabos: A e B) e o cabo
     original do refletor em cada ramal Ø25. Conjunto de propriedades "Cabos (prancha R03)".
  4. Controladores: Smartpool + fonte 150 W (peça 92112, piscina) e 20 W (Smartpool 611, espelho);
     alimentação 220 V, disjuntor 10A + DR 30mA, h = 1,50 m, local coberto e ventilado; emendas
     estanques IP68 nas caixas de passagem.
Só mexe em propriedades e nomes: a geometria não muda.
"""
import base64, gzip, json, math, re, sys, uuid

FONTE = 'modelo.json'
SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
PRANCHA = 'Prancha ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03 (10/12/2026)'
CABO = 'PP 4x2,5mm² - 0,6/1kV'
# refletores 93201..93209 na ordem de gerar_ifc_eletrica_r03.py; o 93207 é o do eletroduto maior do Z2
CIRC_REFL = ['Z1', 'Z1', 'Z2-A', 'Z2-A', 'Z2-A', 'Z2-B', 'Z2-B', 'Z3', 'Z3']
TRECHOS = [2, 2, 3, 3, 3, 2, 2, 2, 2]          # tubos por ramal, na mesma ordem
CABO_20M = 93207
N_CABOS = {'Z1': 1, 'Z2': 2, 'Z3': 1}
SMARTPOOL_ESPELHO = '1JJGglVi17EPjWQsYG1_TG'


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


pacote = json.load(open(FONTE, encoding='utf-8'))
texto = gzip.decompress(base64.b64decode(pacote['gz'])).decode('latin1')
if 'Cabos (prancha R03)' in texto or 'Cabos (prancha R03)'.replace('ç', '\\X\\E7') in texto:
    sys.exit('Os ajustes de especificação da R03 já estão neste IFC. Nada a fazer.')
linhas = texto.split('\n')
onde, por_tag, por_guid = {}, {}, {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m:
        onde[int(m.group(1))] = i
        g = re.match(r"#\d+=IFC\w+\('([^']{22})'", l)
        if g:
            por_guid[g.group(1)] = int(m.group(1))
        t = re.match(r"#\d+=IFC(?:FLOWTERMINAL|FLOWSEGMENT|DISTRIBUTIONELEMENT)\(.*,'(\d{5,8})'\);\s*$", l)
        if t:
            por_tag[t.group(1)] = int(m.group(1))
ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]
txt = lambda i: corpo(i).split('=', 1)[1].rstrip().rstrip(';')
proximo = [max(onde) + 1]
novas = []


def nova(e):
    i = proximo[0]; proximo[0] += 1
    novas.append('#%d=%s;' % (i, e))
    return i


dono = '#' + str(ids(corpo(por_tag['93201']))[0])


def literal(v):
    return "'%s'" % esc(v) if isinstance(v, str) else fnum(v)


def clonar_pset(ps, trocas, adicionar=None):
    novas_filhas, vistos = [], set()
    for p in ids(corpo(ps))[1:]:
        if p not in onde:
            novas_filhas.append(p); continue
        l = txt(p)
        m = re.match(r"IFCPROPERTYSINGLEVALUE\('((?:[^']|'')*)',\$,(IFC[A-Z]+)\((.*)\),(\$|#\d+)\)$", l)
        if m:
            for nome, valor in trocas.items():
                if m.group(1) == esc(nome):
                    l = "IFCPROPERTYSINGLEVALUE('%s',$,%s(%s),%s)" % (m.group(1), m.group(2), literal(valor), m.group(4))
                    break
            vistos.add(m.group(1))
        novas_filhas.append(nova(l))
    for nome, valor in (adicionar or {}).items():
        if esc(nome) not in vistos:
            novas_filhas.append(nova("IFCPROPERTYSINGLEVALUE('%s',$,IFCTEXT(%s),$)" % (esc(nome), literal(valor))))
    cab = txt(ps)
    cab = re.sub(r"^(IFC[A-Z]+)\('[^']{22}'", lambda m: "%s('%s'" % (m.group(1), guid_ifc()), cab)
    cab = re.sub(r'\(((?:#\d+,)*#\d+)\)\)$', '(' + ','.join('#%d' % x for x in novas_filhas) + '))', cab)
    return nova(cab)


def rels_de(el):
    return [i for i, l in enumerate(linhas) if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l)]


def nome_pset(ps):
    return re.search(r"IFCPROPERTYSET\('[^']*',#\d+,'((?:[^']|'')*)'", txt(ps)).group(1)


def ajustar(el, trocas=None, descricao=None):
    """clona os conjuntos do elemento aplicando `trocas` (e a descrição em 'Dados de identidade')"""
    tem_id = False
    for i in rels_de(el):
        ps = ids(linhas[i])[-1]
        adicionar = None
        if nome_pset(ps) == 'Dados de identidade':
            tem_id = True
            if descricao:
                adicionar = {}
                trocas_ = dict(trocas or {}, **{'Descrição do Material': descricao})
                adicionar = {'Descrição do Material': descricao}
        novo = clonar_pset(ps, trocas_ if (adicionar is not None) else (trocas or {}), adicionar)
        linhas[i] = re.sub(r',#%d\);(\s*)$' % ps, lambda m: ',#%d);%s' % (novo, m.group(1)), linhas[i])
    if descricao and not tem_id:
        pset_novo(el, 'Dados de identidade', {'Descrição do Material': descricao})


def pset_novo(el, conjunto, valores):
    filhas = [nova("IFCPROPERTYSINGLEVALUE('%s',$,IFCTEXT(%s),$)" % (esc(n), literal(v if isinstance(v, str) else str(v))))
              for n, v in valores.items()]
    ps = nova("IFCPROPERTYSET('%s',%s,'%s',$,(%s))" % (guid_ifc(), dono, esc(conjunto), ','.join('#%d' % f for f in filhas)))
    nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, ps))


def comprimento(el):
    item = ids(corpo(ids(corpo(ids(corpo(el))[2]))[0]))[1] if False else None
    shape = ids(corpo(el))[2]
    rep = ids(corpo(shape))[0]
    sol = ids(corpo(rep))[1]
    return float(re.search(r',([-\d.E+]+)\);?\s*$', corpo(sol)).group(1))


def renomear(el, antigo_novo):
    for a, b in antigo_novo:
        linhas[onde[el]] = linhas[onde[el]].replace(a, b)


# ---------------------------------------------------------------- 1 e 2: refletores
refletores = [(por_tag[str(93201 + n)], n) for n in range(9)] + [(por_tag['12862157'], None)]
for el, n in refletores:
    circ = CIRC_REFL[n] if n is not None else 'Piscina pequena (espelho)'
    cabo = '20 m' if (n is not None and 93201 + n == CABO_20M) else '10 m'
    renomear(el, [('RGB 18W', 'RGB 10W'), ('RGB 9W', 'RGB 10W')])
    desc = 'Refletor LED RGB 10W 12V para 25mm, 4 fios, cabo original de %s' % cabo
    ajustar(el, {'Reference': 'RGB 10W', 'Tipo': 'RGB 10W',
                 'Família e tipo': 'Refletor Premium Tholz para 25mm: RGB 10W'}, desc)
    pset_novo(el, 'Elétrica (prancha R03)', {
        'Potência': '10 W (RGB)', 'Tensão': '12 V', 'Fios': '4 (branco = comum; vermelho, verde, azul)',
        'Cabo original do refletor': cabo, 'Circuito': circ, 'Origem': PRANCHA})
print('refletores ajustados: %d (cabo de 20 m: tag %d)' % (len(refletores), CABO_20M))

# ---------------------------------------------------------------- 3: cabos nos eletrodutos
total = {'Z1': 0.0, 'Z2': 0.0, 'Z3': 0.0}
for tag0, cod in ((92001, 'Z1'), (92011, 'Z2'), (92021, 'Z3')):
    for k in range(10):
        el = por_tag.get(str(tag0 + k))
        if not el:
            continue
        compr = comprimento(el) / 100.0
        n = N_CABOS[cod]
        total[cod] += compr * n
        extra = {'Cabo': CABO, 'Nº de cabos no eletroduto': n,
                 'Comprimento de cabo (m)': ('%.2f' % (compr * n)).replace('.', ','), 'Origem': PRANCHA}
        if cod == 'Z2':
            extra['Circuitos'] = 'Z2-A (3 refletores) e Z2-B (2 refletores)'
        pset_novo(el, 'Cabos (prancha R03)', extra)
tag = 93001
for n, qtd in enumerate(TRECHOS):
    cabo = '20 m' if 93201 + n == CABO_20M else '10 m'
    for _ in range(qtd):
        pset_novo(por_tag[str(tag)], 'Cabos (prancha R03)', {
            'Cabo': 'Cabo original do refletor (RGB 10W, 4 fios), %s' % cabo, 'Circuito': CIRC_REFL[n], 'Origem': PRANCHA})
        tag += 1
print('cabo PP 4x2,5mm² por circuito (m): ' + ', '.join('%s %.1f' % (k, v) for k, v in total.items()) +
      ' = %.1f m (a prancha lista 76 m, com folga)' % sum(total.values()))

# ---------------------------------------------------------------- 4: controladores, quadro e caixas
espec = {'Alimentação': '220 V', 'Proteção': 'Disjuntor 10A + DR 30mA',
         'Instalação': 'Ao lado do QDC-PISCINA, h = 1,50 m, em local coberto e ventilado, acima do nível da piscina',
         'Origem': PRANCHA}
ctrl = por_tag['92112']
ajustar(ctrl, None, 'Controlador Smartpool Tholz + fonte 150 W (piscina), 220V - disj. 10A + DR 30mA, h = 1,50 m')
pset_novo(ctrl, 'Elétrica (prancha R03)', dict(espec, **{'Equipamento': 'Controlador Smartpool Tholz + fonte', 'Fonte': '150 W (piscina)'}))
esp = por_guid[SMARTPOOL_ESPELHO]
ajustar(esp, None, 'Controlador Smartpool Tholz + fonte 20 W (espelho)')
pset_novo(esp, 'Elétrica (prancha R03)', {'Equipamento': 'Controlador Smartpool Tholz + fonte', 'Fonte': '20 W (espelho)', 'Origem': PRANCHA})
pset_novo(por_tag['92111'], 'Elétrica (prancha R03)', {'Proteção do controlador': 'Disjuntor 10A + DR 30mA, 220 V', 'Origem': PRANCHA})
for t in ('92101', '92102', '92103'):
    pset_novo(por_tag[t], 'Elétrica (prancha R03)', {
        'Emendas': 'Somente nas caixas de passagem de piso, com kit de emenda estanque (IP68)', 'Origem': PRANCHA})
print('controladores, quadro e caixas ajustados')

# ---------------------------------------------------------------- gravar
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
print('gerado: %s (%.1f MB)' % (SAIDA, len(final) / 1048576))
