# -*- coding: utf-8 -*-
"""Substitui a elétrica e as luminárias da piscina pelo desenho da prancha de iluminação R03.

    python gerar_ifc_eletrica_r03.py [saida.ifc]
    python preparar_modelo.py <saida.ifc>        # regera o modelo.json do leitor

Fonte: ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03.pdf ("Ajuste de luminárias, circuitos e
passagens", 10/12/2026). O projetista informou que o desenho elétrico do modelo original tinha
problemas de elétrica e de luminária e que a R03 foi enviada para corrigi-los: por isso este
script TIRA o que havia (14 refletores RGB 18W, os eletrodutos DN25 e as curvas deles, e o
controlador Smartpool solto no chão da casa de máquinas) e DESENHA o que a prancha mostra.
Ordem: R02 -> gerar_ifc_corrigido -> gerar_ifc_ralo_lateral -> gerar_ifc_eletrodutos_z -> este.

Fica de pé: a piscina pequena (refletor 9W, tubos e curvas dela, que a R03 não mexe) e tudo o
que o gerar_ifc_eletrodutos_z.py criou (Z1, Z2, Z3, caixas de passagem, QDC e controlador LED).

O que entra (9 refletores grandes; com o 9W da piscina pequena são os 10 da prancha):
  Z1   2 refletores  (x = 1408 e 1708, parede norte)  -> CP-Z1
  Z2-A 2 refletores  (x = 2150 e 2370, parede norte)  -> CP-Z2
  Z2-B 3 refletores  (x = 2886 no fundo leste; x = 3063 na parede leste, 2 deles) -> CP-Z2
  Z3   2 refletores  (x = 2868 e 3058, parede sul)    -> CP-Z3
Cada refletor tem o seu eletroduto Ø25 de PVC marrom soldável, que sai do bocal do refletor,
dobra em curva de 90 graus e corre até a face da caixa de passagem. Eixos lidos do desenho
vetorial da prancha (contornos amarelos de 2,5 cm de largura; a linha central é o meio deles).

COMO O DESENHO FOI LIDO: mesma transformação do outro script (planta 1:35 sobre o fundo do
modelo, sem rotação, y invertido). O z do IFC é a cota do leitor + 120 cm.
O QUE A PRANCHA NÃO DIZ (assumido): eletrodutos e bocais dos refletores a z = -60 cm (a cota
dos eletrodutos que já existiam e das caixas CP); curva = dois braços retos de 6 cm; as peças
são cilindros (geometria aproximada, não veio do projeto). As caixas CP não têm portas, então a
ponta do último tubo encosta na face da caixa sem ligação registrada.
"""
import base64, gzip, json, math, re, sys, uuid

FONTE = 'modelo.json'
SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
PRANCHA = 'Prancha ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03 (10/12/2026)'
REF_TUBO, REF_CURVA, REF_REFLETOR = '28rISPYGL4OgcooAd7AEXW', '28rISPYGL4OgcooAd7AEdC', '3Sj1VQyqjDfvzTKmM1xQoM'
SMARTPOOL_ANTIGO = '3yD0PfY5b6sfvdbwlkeSWP'
DESLOC_Z = 120.0
Z_TUBO = -60.0                     # cota (leitor) dos eletrodutos e dos bocais
R_TUBO, R_CURVA, BRACO = 1.25, 1.45, 6.0
PORTA_REFLETOR_Z = 223.53880817003704   # a porta do refletor fica 223,5 cm acima da origem dele

# eixos lidos da prancha (cm): do bocal do refletor até a face da caixa de passagem
CIRCUITOS = [
    ('Z1',   [(1407.95, -471.4), (1407.95, -434.35), (1908.5, -434.35)]),
    ('Z1',   [(1707.95, -471.4), (1707.95, -439.85), (1908.5, -439.85)]),
    ('Z2-A', [(2149.95, -371.4), (2149.95, -337.85), (2660.25, -337.85), (2660.25, -378.2)]),
    ('Z2-A', [(2369.85, -371.4), (2369.85, -342.85), (2655.75, -342.85), (2655.75, -378.2)]),
    ('Z2-B', [(2885.85, -201.9), (2885.85, -171.95), (2673.75, -171.95), (2673.75, -378.2)]),
    ('Z2-B', [(3063.3, -1.95), (2669.25, -1.95), (2669.25, -378.2)]),
    ('Z2-B', [(3063.3, 288.05), (2664.75, 288.05), (2664.75, -378.2)]),
    ('Z3',   [(2868.35, 793.5), (2868.35, 822.0), (2722.8, 822.0)]),
    ('Z3',   [(3058.35, 793.5), (3058.35, 828.95), (2722.8, 828.95)]),
]

# o que sai: refletores 18W, eletrodutos e curvas DN25 do sistema PISCINA - ELÉTRICA (menos a
# piscina pequena) — 76 peças — mais o Smartpool antigo (1,2 m do controlador desenhado na R03)
REMOVER = [
    '3Sj1VQyqjDfvzTKmM1xQoM', '3Sj1VQyqjDfvzTKmM1xQsd', '3Sj1VQyqjDfvzTKmM1xQsy',
    '3Sj1VQyqjDfvzTKmM1xQsn', '3Sj1VQyqjDfvzTKmM1xQss', '3Sj1VQyqjDfvzTKmM1xQsB',
    '3Sj1VQyqjDfvzTKmM1xQs7', '3Sj1VQyqjDfvzTKmM1xQsS', '3Sj1VQyqjDfvzTKmM1xQvf',
    '3Sj1VQyqjDfvzTKmM1xQvZ', '3Sj1VQyqjDfvzTKmM1xQvu', '3Sj1VQyqjDfvzTKmM1xQvz',
    '3Sj1VQyqjDfvzTKmM1xQvP', '3Sj1VQyqjDfvzTKmM1xQuz', '3Sj1VQyqjDfvzTKmM1xQu2',
    '3Sj1VQyqjDfvzTKmM1xQxx', '3Sj1VQyqjDfvzTKmM1xQxD', '3Sj1VQyqjDfvzTKmM1xQxV',
    '3Sj1VQyqjDfvzTKmM1xQwX', '3Sj1VQyqjDfvzTKmM1xQwr', '3Sj1VQyqjDfvzTKmM1xQzF',
    '3Sj1VQyqjDfvzTKmM1xQ38', '3Sj1VQyqjDfvzTKmM1xQ39', '3Sj1VQyqjDfvzTKmM1xQ9a',
    '28rISPYGL4OgcooAd7AEyb', '28rISPYGL4OgcooAd7AEx8', '28rISPYGL4OgcooAd7AEx0',
    '28rISPYGL4OgcooAd7AExe', '28rISPYGL4OgcooAd7AExW', '28rISPYGL4OgcooAd7AEuo',
    '28rISPYGL4OgcooAd7AEdC', '28rISPYGL4OgcooAd7AEdZ', '28rISPYGL4OgcooAd7AEdx',
    '28rISPYGL4OgcooAd7AEc1', '28rISPYGL4OgcooAd7AEcP', '28rISPYGL4OgcooAd7AEdv',
    '28rISPYGL4OgcooAd7AEch', '28rISPYGL4OgcooAd7AEb4', '28rISPYGL4OgcooAd7AEb_',
    '28rISPYGL4OgcooAd7AEae', '28rISPYGL4OgcooAd7AEYW', '28rISPYGL4OgcooAd7ADNZ',
    '28rISPYGL4OgcooAd7ADNX', '28rISPYGL4OgcooAd7ADNv', '28rISPYGL4OgcooAd7ADNt',
    '28rISPYGL4OgcooAd7ADMj', '28rISPYGL4OgcooAd7ADMh', '28rISPYGL4OgcooAd7ADMZ',
    '28rISPYGL4OgcooAd7ADMX', '28rISPYGL4OgcooAd7ADLC', '28rISPYGL4OgcooAd7ADLA',
    '28rISPYGL4OgcooAd7ADL2', '28rISPYGL4OgcooAd7ADL0', '14kitzQiXA3eSEZfaXaOcB',
    '14kitzQiXA3eSEZfaXaOdb', '14kitzQiXA3eSEZfaXaOec', '28rISPYGL4OgcooAd7AEbi',
    '28rISPYGL4OgcooAd7AEay', '28rISPYGL4OgcooAd7AEXW', '28rISPYGL4OgcooAd7AEdA',
    '1YlFcC5lL5hvysvOBIqh4p', '1YlFcC5lL5hvysvOBIqh5k', '1YlFcC5lL5hvysvOBIqhA9',
    '14kitzQiXA3eSEZfaXaOdR', '14kitzQiXA3eSEZfaXaOd6', '14kitzQiXA3eSEZfaXaOdD',
    '14kitzQiXA3eSEZfaXaOcu', '14kitzQiXA3eSEZfaXaOey', '1YlFcC5lL5hvysvOBIqioL',
    '1YlFcC5lL5hvysvOBIqip1', '1YlFcC5lL5hvysvOBIqimD', '1YlFcC5lL5hvysvOBIqimf',
    '1YlFcC5lL5hvysvOBIqis9', '28rISPYGL4OgcooAd7AEed', '28rISPYGL4OgcooAd7AEey',
    '28rISPYGL4OgcooAd7AEen'
]
REMOVER.append(SMARTPOOL_ANTIGO)
CONTROLADOR_NOVO_TAG = '92112'     # o "CONTROLADOR LED" da R03, criado por gerar_ifc_eletrodutos_z.py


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
def soma(a, b): return [x + y for x, y in zip(a, b)]
def mult(a, k): return [x * k for x in a]
def norma(a): return math.sqrt(sum(x * x for x in a))
def unit(a): n = norma(a); return [x / n for x in a]
def fnum(x): return ('%.12g' % x) + ('.' if ('.' not in '%.12g' % x and 'e' not in '%.12g' % x) else '')


pacote = json.load(open(FONTE, encoding='utf-8'))
texto = gzip.decompress(base64.b64decode(pacote['gz'])).decode('latin1')
if ":93001'" in texto:
    sys.exit('A elétrica da prancha R03 já está neste IFC (tag 93001). Nada a fazer.')
linhas = texto.split('\n')
onde, por_guid = {}, {}
for i, l in enumerate(linhas):
    m = re.match(r"#(\d+)=", l)
    if m:
        onde[int(m.group(1))] = i
        g = re.match(r"#\d+=IFC\w+\('([^']{22})'", l)
        if g:
            por_guid[g.group(1)] = int(m.group(1))

ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]
txt = lambda i: corpo(i).split('=', 1)[1].rstrip().rstrip(';')
proximo = [max(onde) + 1]
novas = []
apagar = set()


def nova(entidade):
    i = proximo[0]
    proximo[0] += 1
    novas.append('#%d=%s;' % (i, entidade))
    return i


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
    novas_filhas = []
    for p in ids(corpo(ps))[1:]:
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


def apagar_peca(el):
    apagar.add(el)
    for l in linhas:
        if 'IFCRELCONNECTSPORTTOELEMENT' in l and l.rstrip().endswith(',#%d);' % el):
            apagar.add(int(re.match(r'#(\d+)=', l).group(1)))
            porta = ids(l)[-2]
            apagar.add(porta)
            for lj in linhas:
                if 'IFCRELCONNECTSPORTS(' in lj and ('#%d,' % porta in lj or '#%d)' % porta in lj):
                    apagar.add(int(re.match(r'#(\d+)=', lj).group(1)))
        if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l):
            apagar.add(int(re.match(r'#(\d+)=', l).group(1)))


# ---------------------------------------------------------------- referências (clonar antes de apagar)
for g in (REF_TUBO, REF_CURVA, REF_REFLETOR):
    if g not in por_guid:
        sys.exit('peça de referência %s não encontrada' % g)
tubo_ref, curva_ref, refl_ref = por_guid[REF_TUBO], por_guid[REF_CURVA], por_guid[REF_REFLETOR]
dono = '#' + str(ids(corpo(tubo_ref))[0])
identidade = ids(corpo(tubo_ref))[1]
_forma_t = ids(corpo(tubo_ref))[2]
contexto = ids(corpo(ids(corpo(_forma_t))[0]))[0]
psets = {k: psets_do_elemento(v) for k, v in (('tubo', tubo_ref), ('curva', curva_ref), ('refl', refl_ref))}
listas = listas_com(tubo_ref)
# o refletor de referência: placement-pai, mapa de representação e operador
lugar_refl = ids(corpo(refl_ref))[1]
pai_refl = ids(corpo(lugar_refl))[0]
rep_refl = ids(corpo(ids(corpo(refl_ref))[2]))[0]
mapa_refl = ids(corpo(rep_refl))[1]                          # IfcMappedItem
mapa_origem, mapa_oper = ids(corpo(mapa_refl))[0], ids(corpo(mapa_refl))[1]
ctx_refl = ids(corpo(rep_refl))[0]
nome_refl = re.match(r"IFCFLOWTERMINAL\('[^']{22}',#\d+,'([^']*)',\$,'([^']*)'", txt(refl_ref))
tipo_refl = nome_refl.group(2)


def local_novo():
    return nova('IFCLOCALPLACEMENT(#%d,#%d)' % (ids(corpo(identidade))[0], nova('IFCAXIS2PLACEMENT3D(#3,$,$)')))


def ref_perp(d):
    base = [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0]
    c = [d[1] * base[2] - d[2] * base[1], d[2] * base[0] - d[0] * base[2], d[0] * base[1] - d[1] * base[0]]
    return unit(c)


def cilindro(raio, comprimento, inicio, sentido):
    perfil = nova("IFCCIRCLEPROFILEDEF(.AREA.,'%s',#%d,%s)" % (esc('PVC Marrom Soldável'), nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(raio)))
    eixo = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in sentido))
    refd = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in ref_perp(sentido)))
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % (fnum(inicio[0]), fnum(inicio[1]), fnum(inicio[2] + DESLOC_Z)))
    pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo, refd))
    return nova('IFCEXTRUDEDAREASOLID(#%d,#%d,#9,%s)' % (perfil, pos, fnum(comprimento)))


def forma(solidos):
    rep = nova("IFCSHAPEREPRESENTATION(#%d,'Body','SweptSolid',(%s))" % (contexto, ','.join('#%d' % s for s in solidos)))
    return nova('IFCPRODUCTDEFINITIONSHAPE($,$,(#%d))' % rep)


def porta_nova(lugar, loc, sentido, nome_p, fluxo, desloc_z=True):
    """loc em cm, na cota do leitor (z), a menos que desloc_z seja False (z já em IFC)"""
    loc = [loc[0], loc[1], loc[2] + (DESLOC_Z if desloc_z else 0.0)]
    ref_dir = [-sentido[1], sentido[0], 0.0]
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % tuple(fnum(x) for x in loc))
    z = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in sentido))
    x = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in ref_dir))
    ax = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, z, x))
    lp = nova('IFCLOCALPLACEMENT(#%d,#%d)' % (lugar, ax))
    return nova("IFCDISTRIBUTIONPORT('%s',%s,'%s','Flow',$,#%d,$,.%s.)" % (guid_ifc(), dono, nome_p, lp, fluxo))


def ligar_porta(el, p):
    nova("IFCRELCONNECTSPORTTOELEMENT('%s',%s,'%d|%s','Flow',#%d,#%d)" % (guid_ifc(), dono, el, guid_ifc(), p, el))


def ligar(a, b):
    nova("IFCRELCONNECTSPORTS('%s',%s,'%d|%d','Flow',#%d,#%d,$)" % (guid_ifc(), dono, a, b, a, b))


def clonar_peca(classe, nome_pre, tipo, lugar, forma_id, tag, chave, trocas):
    el = nova("%s('%s',%s,'%s',$,'%s',#%d,#%d,'%s')" % (classe, guid_ifc(), dono, esc(nome_pre) + ':' + tag, esc(tipo), lugar, forma_id, tag))
    for ps in psets[chave]:
        nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, clonar_pset(ps, trocas)))
    return el


tipo_tubo = 'Tipos de tubos:PVC Marrom Soldável'
tipo_curva = 'PVC Marrom Soldável_Curva 45°_90°:Curva'
contagem = dict(tubos=0, curvas=0, refl=0, metros=0.0)
novos = []
for n, (cod, vs) in enumerate(CIRCUITOS):
    pts3 = [(x, y, Z_TUBO) for x, y in vs]
    dirs = [unit(vet(b, a)) for a, b in zip(pts3, pts3[1:])]
    # refletor: origem 223,5 cm abaixo da porta, que fica no início do eixo
    x0, y0, _ = pts3[0]
    tag_r = str(93201 + n)
    pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % (fnum(x0), fnum(y0), fnum(Z_TUBO + DESLOC_Z - PORTA_REFLETOR_Z)))
    lugar_r = nova('IFCLOCALPLACEMENT(#%d,#%d)' % (pai_refl, nova('IFCAXIS2PLACEMENT3D(#%d,$,$)' % pt)))
    item = nova('IFCMAPPEDITEM(#%d,#%d)' % (mapa_origem, mapa_oper))
    rep = nova("IFCSHAPEREPRESENTATION(#%d,'Body','MappedRepresentation',(#%d))" % (ctx_refl, item))
    forma_r = nova('IFCPRODUCTDEFINITIONSHAPE($,$,(#%d))' % rep)
    refl = clonar_peca('IFCFLOWTERMINAL', nome_refl.group(1).rsplit(':', 1)[0], tipo_refl, lugar_r, forma_r, tag_r, 'refl',
                       {'Comentários': '%s - circuito %s' % (PRANCHA, cod)})
    p_refl = porta_nova(lugar_r, (0.0, 0.0, PORTA_REFLETOR_Z), dirs[0], 'Port_%s_2' % tag_r, 'SOURCEANDSINK', desloc_z=False)
    ligar_porta(refl, p_refl)
    novos.append(refl); contagem['refl'] += 1
    anterior = p_refl                                     # porta à espera de ligação
    ponto = list(pts3[0])
    for k, d in enumerate(dirs):
        fim_reto = pts3[k + 1]
        ultimo = k == len(dirs) - 1
        corte_f = [] if ultimo else mult(d, BRACO)
        a = ponto
        b = fim_reto if ultimo else vet(fim_reto, corte_f)
        compr = norma(vet(b, a))
        tag_t = str(93001 + contagem['tubos'])
        lugar_t = local_novo()
        sol = forma([cilindro(R_TUBO, compr, a, d)])
        tubo = clonar_peca('IFCFLOWSEGMENT', tipo_tubo, tipo_tubo, lugar_t, sol, tag_t, 'tubo', {'Length': compr, 'Comprimento': compr})
        pin = porta_nova(lugar_t, a, d, 'InPort_%s_0' % tag_t, 'SINK')
        pout = porta_nova(lugar_t, b, d, 'OutPort_%s_1' % tag_t, 'SOURCE')
        ligar_porta(tubo, pin); ligar_porta(tubo, pout)
        ligar(anterior, pin)
        novos.append(tubo); contagem['tubos'] += 1; contagem['metros'] += compr / 100
        if ultimo:
            break
        # curva de 90 graus no vértice: braço que entra + braço que sai
        d2 = dirs[k + 1]
        v = fim_reto
        entra, sai = vet(v, mult(d, BRACO)), soma(v, mult(d2, BRACO))
        tag_c = str(93101 + contagem['curvas'])
        lugar_c = local_novo()
        solc = forma([cilindro(R_CURVA, BRACO, entra, d), cilindro(R_CURVA, BRACO, v, d2)])
        curva = clonar_peca('IFCFLOWFITTING', tipo_curva, tipo_curva, lugar_c, solc, tag_c, 'curva', {})
        cin = porta_nova(lugar_c, entra, d, 'InPort_%s_0' % tag_c, 'SINK')
        cout = porta_nova(lugar_c, sai, d2, 'OutPort_%s_1' % tag_c, 'SOURCE')
        ligar_porta(curva, cin); ligar_porta(curva, cout)
        ligar(pout, cin)
        anterior = cout
        ponto = sai
        novos.append(curva); contagem['curvas'] += 1
print('novos: %(refl)d refletores, %(tubos)d tubos (%(metros).1f m), %(curvas)d curvas' % contagem)

# mesmo pavimento e mesmo sistema do eletroduto de referência
for i in listas:
    m = re.search(r'\(((?:#\d+,?)+)\)', linhas[i])
    linhas[i] = linhas[i].replace(m.group(0), '(%s,%s)' % (m.group(1), ','.join('#%d' % x for x in novos)), 1)

# ---------------------------------------------------------------- o que sai
faltam = [g for g in REMOVER if g not in por_guid]
if faltam:
    sys.exit('peças a retirar que não existem neste IFC (já trocado?): %s' % faltam[:3])
for g in REMOVER:
    apagar_peca(por_guid[g])
alvos = {'#%d' % i for i in apagar}
for i, l in enumerate(linhas):
    if not l.startswith('#') or int(re.match(r'#(\d+)=', l).group(1)) in apagar:
        continue
    if not any(a + ',' in l or a + ')' in l for a in alvos):
        continue

    def limpa(m):
        return '(' + ','.join(x for x in m.group(1).split(',') if x.strip() not in alvos) + ')'
    novo = re.sub(r'\(((?:#\d+,)+#\d+|#\d+)\)', limpa, l)
    if '()' in novo:
        apagar.add(int(re.match(r'#(\d+)=', l).group(1)))
    else:
        linhas[i] = novo

usados = set()
for l in linhas:
    m = re.match(r'#(\d+)=', l)
    if m and int(m.group(1)) not in apagar and 'IFCRELDEFINESBYPROPERTIES' in l:
        usados.add(ids(l)[-1])
candidatas = set()
for rel in [x for x in apagar if x in onde and 'IFCRELDEFINESBYPROPERTIES' in corpo(x)]:
    pset = ids(corpo(rel))[-1]
    if pset not in usados and pset in onde:
        apagar.add(pset)
        candidatas.update(p for p in ids(corpo(pset))[1:] if p in onde and 'IFCPROPERTYSINGLEVALUE' in corpo(p))
vivas = set()
for l in linhas:
    m = re.match(r'#(\d+)=(IFCPROPERTYSET|IFCELEMENTQUANTITY)\(', l)
    if m and int(m.group(1)) not in apagar:
        vivas.update(ids(l)[1:])
apagar.update(p for p in candidatas if p not in vivas)
print('retirando %d entidades (%d peças); acrescentando %d' % (len(apagar), len(REMOVER), len(novas)))

# ---------------------------------------------------------------- gravar
inicio = next(i for i, l in enumerate(linhas) if l.strip() == 'DATA;')
fim = next(i for i, l in enumerate(linhas) if i > inicio and l.startswith('ENDSEC;'))
saida = []
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m and int(m.group(1)) in apagar:
        continue
    if i == fim and novas:
        saida.extend(novas)
        novas = []
    saida.append(l)
final = '\n'.join(saida)
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, final, count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('gerado: %s (%.1f MB)' % (SAIDA, len(final) / 1048576))
