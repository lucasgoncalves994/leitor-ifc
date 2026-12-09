# -*- coding: utf-8 -*-
"""Troca as duas curvas de 90 graus do ralo lateral por Tê com cap.

    python gerar_ifc_ralo_lateral.py [saida.ifc]
    python preparar_modelo.py <saida.ifc>        # regera o modelo.json do leitor

Parte do IFC embutido em `modelo.json` (que já é o R02 corrigido por
`gerar_ifc_corrigido.py`) e grava outro arquivo STEP. O arquivo original não é tocado.

O que havia: no ralo lateral, quatro drenos em dois tubos. O par de drenos #28/#29
sai de um Tê de redução 75x50 com um toco de tubo e um Cap na ponta oposta. O outro
par (#0/#1) saía de duas curvas de 90 graus DN60.

O que este script faz, para cada uma das duas curvas (09/12/2026, já com os
apontamentos do projetista: "tubos 75 mm", "Tê 75x50", "bucha não precisa mais"):

  * retira a curva, a bucha de redução 60x50 que vinha depois dela e a bucha 75x60 que
    a correção de 23/11 pôs na boca do tê DN75 (as portas do tê ligam direto no tubo);
  * cria um Tê de redução DN75x50 no ponto onde estava a quina (o cruzamento dos eixos
    dos dois tubos), com a derivação DN50 voltada para o ralo;
  * cria, do outro lado do corpo do tê, um toco de tubo DN75 de 9,2 cm e um Cap DN75
    (exatamente o padrão do par de referência #28/#29);
  * passa o tubo de fornecimento de DN60 para DN75 e alonga o tubo DN50 até encostar
    no tê, como o Revit faria, e religa as portas.

O tê DN75 que deriva para os dois ralos fica como está.

As propriedades das peças novas são CLONADAS das peças de referência (tê 75x50, toco e
cap do outro par). A geometria é aproximada (cilindros), como a das buchas do outro
script: serve para ver e para contar, não veio do projeto. As cotas do Revit (Cota A,
Chanfro...) não são recalculadas. As peças novas mantêm os GUIDs da primeira versão
(GUIDS), para os apontamentos que já estavam presos a elas continuarem valendo.

FONTE: o IFC anterior à troca (o `modelo.json` de antes do commit 635effc). Para
rodar de novo: `git show 37f172a:modelo.json > modelo-anterior.json` e
`python gerar_ifc_ralo_lateral.py saida.ifc modelo-anterior.json`.
"""
import base64, gzip, json, math, re, sys, uuid

FONTE = sys.argv[2] if len(sys.argv) > 2 else 'modelo.json'
SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'

# ids de entidade do IFC (os mesmos do R02: o script anterior só acrescentou ao fim)
TE_REF, TOCO_REF, CAP_REF = 386928, 387073, 387131
LADOS = [
    dict(nome='A', curva=44082, bucha=386805, bucha75=402626, tubo_fornece=44216, tubo_dreno=43070),
    dict(nome='B', curva=44162, bucha=386853, bucha75=402640, tubo_fornece=43247, tubo_dreno=43183),
]

# medidas em centimetro, como o modelo. Proporcao do tê 75x50 de referência (corpo de
# 10,8 cm, derivação a 4,9 cm) reduzida para DN60.
MEIO_CORPO = 5.4        # do centro do tê até a boca do corpo (DN75; tê de referência: 10,8 cm)
DERIVACAO = 4.9         # do eixo do corpo até a boca da derivação (DN50)
RAIO_TE_CORPO, RAIO_TE_DERIV = 4.5, 3.0
COMPR_TOCO = 9.2222     # mesmo toco do par de referência
RAIO_TOCO = 3.75        # tubo DN75
RAIO_CAP, COMPR_CAP = 4.6, 3.5

# GUIDs das peças novas, os mesmos da primeira versão (apontamentos presos a eles)
GUIDS = {91001: '0cB3gksVv3UAYi9R1I6gGq', 91002: '34axxTxnnCzAL3EaGiDKA2', 91003: '2h82W9_J90YQNVi3NG4zEF',
         91011: '3cKaeXWqvFiffqnmIuxCFi', 91012: '2oNGUcDZn91PeZ19HghqY9', 91013: '0EoMuRLRH07BqUsFSMyRri'}

# o que muda nas propriedades clonadas: nome da propriedade -> novo valor. O tê, o toco e o
# cap clonam peças DN75, então não muda nada; só o tubo de fornecimento passa de 60 para 75.
SUBST_TE, SUBST_TOCO, SUBST_CAP = {}, {}, {}
SUBST_TUBO75 = {'Tamanho': 'Ø75', 'Diâmetro externo': 7.5, 'Diâmetro interno': 6.66, 'Diâmetro': 7.5,
                'Tamanho total': 'Ø75 mm'}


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
def soma(a, b): return [x + y for x, y in zip(a, b)]
def mult(a, k): return [x * k for x in a]
def norma(a): return math.sqrt(sum(x * x for x in a))
def unit(a): n = norma(a); return [x / n for x in a]
def fnum(x): return ('%.12g' % x) + ('.' if ('.' not in '%.12g' % x and 'e' not in '%.12g' % x) else '')


pacote = json.load(open(FONTE, encoding='utf-8'))
texto = gzip.decompress(base64.b64decode(pacote['gz'])).decode('latin1')
linhas = texto.split('\n')
onde = {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m:
        onde[int(m.group(1))] = i

ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]
txt = lambda i: corpo(i).split('=', 1)[1].rstrip().rstrip(';')   # a entidade sem o '#n=' e sem o ';'
proximo = [max(onde) + 1]
novas = []
apagar = set()


def nova(entidade):
    i = proximo[0]
    proximo[0] += 1
    novas.append('#%d=%s;' % (i, entidade))
    onde_nova[i] = len(novas) - 1
    return i


onde_nova = {}

for lado in LADOS:
    if lado['curva'] not in onde:
        sys.exit('A curva #%d não existe neste IFC: a troca já foi aplicada? '
                 '(o modelo.json já é a versão corrigida)' % lado['curva'])


# ------------------------------------------------------------ leitura de geometria
def numeros(s):
    return [float(x) for x in re.findall(r'-?\d+\.?\d*(?:E[-+]?\d+)?', s)]


def ponto(i):
    return numeros(corpo(i).split('=', 1)[1])[:3]


def direcao(i):
    return numeros(corpo(i).split('=', 1)[1])[:3]


def solido_do_tubo(el):
    """(id do sólido, local, direção, comprimento) do IfcExtrudedAreaSolid do tubo"""
    shape = ids(corpo(el))[2]
    rep = ids(corpo(shape))[0]
    for it in ids(corpo(rep))[1:]:
        if 'IFCEXTRUDEDAREASOLID' in corpo(it):
            a = ids(corpo(it))
            pos = a[1]
            loc, eixo = ids(corpo(pos))[0], ids(corpo(pos))[1]
            profundidade = float(re.search(r',([-\d.E+]+)\)$', txt(it)).group(1))
            return it, ponto(loc), unit(direcao(eixo)), profundidade
    raise SystemExit('tubo #%d sem sólido extrudado' % el)


def portas_de(el):
    saida = []
    for l in linhas:
        if 'IFCRELCONNECTSPORTTOELEMENT' in l and l.rstrip().endswith(',#%d);' % el):
            saida.append(ids(l)[-2])
    return saida


def local_da_porta(porta):
    """posição da porta no referencial comum, que é o dos tubos (o lugar do tubo é identidade)"""
    lp = ids(corpo(porta))[-1]
    ax = ids(corpo(lp))[-1]
    return ponto(ids(corpo(ax))[0]), lp, ax


# --------------------------------------------------------------- apagar peças
def apagar_peca(el):
    apagar.add(el)
    pro_relacoes = []
    for l in linhas:
        if 'IFCRELCONNECTSPORTTOELEMENT' in l and l.rstrip().endswith(',#%d);' % el):
            apagar.add(int(re.match(r'#(\d+)=', l).group(1)))
            porta = ids(l)[-2]
            apagar.add(porta)
            for lj in linhas:
                if 'IFCRELCONNECTSPORTS(' in lj and ('#%d,' % porta in lj or '#%d,$);' % porta in lj
                                                       or '#%d)' % porta in lj):
                    apagar.add(int(re.match(r'#(\d+)=', lj).group(1)))
        if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l):
            apagar.add(int(re.match(r'#(\d+)=', l).group(1)))
            pro_relacoes.append(ids(l)[-1])
    return pro_relacoes


# ------------------------------------------------------- clonagem de propriedades
def psets_do_elemento(el):
    saida = []
    for l in linhas:
        if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l):
            saida.append(ids(l)[-1])
    return saida


def literal(valor):
    return "'%s'" % esc(valor) if isinstance(valor, str) else fnum(valor)


def clonar_pset(ps, trocas):
    """copia o conjunto de propriedades com GUID novo e aplica `trocas` pelo nome"""
    filhas = ids(corpo(ps))[1:]
    novas_filhas = []
    for p in filhas:
        if p not in onde:
            novas_filhas.append(p)           # referência a unidade etc.: mantém
            continue
        l = txt(p)
        m = re.match(r"IFCPROPERTYSINGLEVALUE\('((?:[^']|'')*)',\$,(IFC[A-Z]+)\((.*)\),(\$|#\d+)\)$", l)
        if m:
            for nome, valor in trocas.items():
                if m.group(1) == esc(nome):
                    interno = literal(valor)
                    l = "IFCPROPERTYSINGLEVALUE('%s',$,%s(%s),%s)" % (m.group(1), m.group(2), interno, m.group(4))
                    break
        novas_filhas.append(nova(l))
    cab = txt(ps)
    cab = re.sub(r"^(IFC[A-Z]+)\('[^']{22}'", lambda m: "%s('%s'" % (m.group(1), guid_ifc()), cab)
    cab = re.sub(r'\(((?:#\d+,)*#\d+)\)\)$', '(' + ','.join('#%d' % x for x in novas_filhas) + '))', cab)
    return nova(cab)


# ---------------------------------------------------- relações de pavimento e sistema
def listas_com(el):
    achadas = []
    for i, l in enumerate(linhas):
        if ('IFCRELCONTAINEDINSPATIALSTRUCTURE' in l or 'IFCRELASSIGNSTOGROUP' in l):
            m = re.search(r'\(((?:#\d+,?)+)\)', l)
            if m and ('#%d' % el) in [x.strip() for x in m.group(1).split(',')]:
                achadas.append(i)
    return achadas


# ------------------------------------------------------------------ o trabalho
dono = '#' + str(ids(corpo(LADOS[0]['curva']))[0])
ref = {}
for nome, el in (('te', TE_REF), ('toco', TOCO_REF), ('cap', CAP_REF)):
    cab = corpo(el)
    ref[nome] = dict(el=el, psets=psets_do_elemento(el))

for lado in LADOS:
    print('--- lado %s' % lado['nome'])
    S, Dr = lado['tubo_fornece'], lado['tubo_dreno']
    sS, pS, dS, hS = solido_do_tubo(S)
    sD, pD, dD, hD = solido_do_tubo(Dr)
    # cruzamento dos eixos dos dois tubos = onde estava a quina da curva
    a = [[dS[0], -dD[0]], [dS[1], -dD[1]]]
    b = [pD[0] - pS[0], pD[1] - pS[1]]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    t = (b[0] * a[1][1] - a[0][1] * b[1]) / det
    C = soma(pS, mult(dS, t)); C[2] = pS[2]
    # sentido de cada tubo a partir da quina
    fimS = soma(pS, mult(dS, hS)); fimD = soma(pD, mult(dD, hD))
    u = dS if norma(vet(fimS, C)) > norma(vet(pS, C)) else mult(dS, -1)     # da quina para dentro do tubo de fornecimento
    v = dD if norma(vet(fimD, C)) > norma(vet(pD, C)) else mult(dD, -1)     # da quina para dentro do tubo do dreno
    print('   quina em (%.1f, %.1f, %.1f) cm | u=(%.3f,%.3f) v=(%.3f,%.3f) | perpendiculares: %.4f'
          % (C[0], C[1], C[2], u[0], u[1], v[0], v[1], u[0] * v[0] + u[1] * v[1]))

    listas = listas_com(lado['curva'])
    ps_curva = apagar_peca(lado['curva'])
    ps_bucha = apagar_peca(lado['bucha'])
    apagar_peca(lado['bucha75'])
    # sistema (nome) da curva, para as peças novas ficarem nele
    nome_sistema = None
    for ps in ps_curva:
        for p in ids(corpo(ps))[1:]:
            if p in onde and "'Nome do sistema'" in corpo(p):
                nome_sistema = re.search(r"IFCTEXT\('([^']*)'\)", corpo(p)).group(1)

    # ---- pontos-chave no referencial comum
    boca_forn = soma(C, mult(u, MEIO_CORPO))            # boca do corpo, lado do fornecimento
    boca_cap = soma(C, mult(u, -MEIO_CORPO))            # boca do corpo, lado do cap
    boca_deriv = soma(C, mult(v, DERIVACAO))            # boca da derivação (DN50)
    fim_toco = soma(boca_cap, mult(u, -COMPR_TOCO))

    # ---- ajusta os dois tubos vizinhos
    def reposiciona(solido, p0, d, h, extremo_antigo_na_quina, novo_extremo, tubo):
        fim = soma(p0, mult(d, h))
        quina_e_inicio = norma(vet(p0, C)) < norma(vet(fim, C))
        if quina_e_inicio:
            novo_inicio, novo_h = novo_extremo, norma(vet(fim, novo_extremo))
            pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % tuple(fnum(x) for x in novo_inicio))
            pos_antiga = ids(corpo(solido))[1]
            eixo, ref_dir = ids(corpo(pos_antiga))[1], ids(corpo(pos_antiga))[2]
            pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo, ref_dir))
            a = ids(corpo(solido))
            linhas[onde[solido]] = '#%d=IFCEXTRUDEDAREASOLID(#%d,#%d,#%d,%s);' % (solido, a[0], pos, a[2], fnum(novo_h))
        else:
            novo_h = norma(vet(novo_extremo, p0))
            a = ids(corpo(solido))
            linhas[onde[solido]] = '#%d=IFCEXTRUDEDAREASOLID(#%d,#%d,#%d,%s);' % (solido, a[0], a[1], a[2], fnum(novo_h))
        # a porta daquela ponta acompanha
        melhor = None
        for porta in portas_de(tubo):
            loc, lp, ax = local_da_porta(porta)
            dist = norma(vet(loc, C))
            if melhor is None or dist < melhor[0]:
                melhor = (dist, porta, lp, ax)
        _, porta, lp, ax = melhor
        pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % tuple(fnum(x) for x in novo_extremo))
        eixo_ids = ids(corpo(ax))
        ax_novo = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo_ids[1], eixo_ids[2]))
        linhas[onde[lp]] = '#%d=IFCLOCALPLACEMENT(#%d,#%d);' % (lp, ids(corpo(lp))[0], ax_novo)
        return porta, novo_h

    porta_S, nh_S = reposiciona(sS, pS, dS, hS, True, boca_forn, S)
    porta_D, nh_D = reposiciona(sD, pD, dD, hD, True, boca_deriv, Dr)
    print('   tubo DN60: %.1f -> %.1f cm | tubo DN50: %.1f -> %.1f cm' % (hS, nh_S, hD, nh_D))

    # atualiza as propriedades de comprimento desses dois tubos
    for tubo, novo_h in ((S, nh_S), (Dr, nh_D)):
        for ps in psets_do_elemento(tubo):
            for p in ids(corpo(ps))[1:]:
                if p in onde and re.search(r"IFCPROPERTYSINGLEVALUE\('(Length|Comprimento)'", corpo(p)):
                    linhas[onde[p]] = re.sub(r'\((?:[-\d.E+]+)\),', '(%s),' % fnum(novo_h), corpo(p), count=1)

    # o tubo de fornecimento passa a DN75: perfil circular novo (o antigo pode ser de outros
    # tubos) e propriedades clonadas com o diâmetro novo; a relação aponta para a cópia
    a_ = ids(corpo(sS))
    perfil75 = nova("IFCCIRCLEPROFILEDEF(.AREA.,'%s',#%d,%s)" % (
        esc('PVC Marrom Soldável'), nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(3.75)))
    linhas[onde[sS]] = '#%d=IFCEXTRUDEDAREASOLID(#%d,#%d,#%d,%s);' % (sS, perfil75, a_[1], a_[2], fnum(nh_S))
    for i_, l_ in enumerate(linhas):
        if 'IFCRELDEFINESBYPROPERTIES' in l_ and re.search(r'\(#%d\)' % S, l_):
            ps_ant = ids(l_)[-1]
            ps_75 = clonar_pset(ps_ant, SUBST_TUBO75)
            linhas[i_] = re.sub(r',#%d\);(\s*)$' % ps_ant, lambda m: ',#%d);%s' % (ps_75, m.group(1)), l_)

    # ---- peças novas
    identidade = ids(corpo(S))[1]         # IfcLocalPlacement do tubo (identidade no referencial comum)
    shape_ref = ids(corpo(S))[2]
    contexto = ids(corpo(ids(corpo(shape_ref))[0]))[0]
    tag_base = 91000 + (0 if lado['nome'] == 'A' else 10)

    def local_novo():
        return nova('IFCLOCALPLACEMENT(#%d,#%d)' % (
            ids(corpo(identidade))[0], nova('IFCAXIS2PLACEMENT3D(#3,$,$)')))

    def cilindro(raio, comprimento, inicio, sentido):
        perfil = nova("IFCCIRCLEPROFILEDEF(.AREA.,'%s',#%d,%s)" % (
            esc('PVC Marrom Soldável'), nova('IFCAXIS2PLACEMENT2D(#4,$)'), fnum(raio)))
        eixo = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in sentido))
        refd = nova('IFCDIRECTION((%s,%s,0.))' % (fnum(-sentido[1]), fnum(sentido[0])))
        pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % tuple(fnum(x) for x in inicio))
        pos = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, eixo, refd))
        return nova('IFCEXTRUDEDAREASOLID(#%d,#%d,#9,%s)' % (perfil, pos, fnum(comprimento)))

    def forma(solidos):
        rep = nova("IFCSHAPEREPRESENTATION(#%d,'Body','SweptSolid',(%s))" % (contexto, ','.join('#%d' % s for s in solidos)))
        return nova('IFCPRODUCTDEFINITIONSHAPE($,$,(#%d))' % rep)

    def porta_nova(lugar, loc, sentido, nome_p, fluxo):
        ref_dir = [-sentido[1], sentido[0], 0.0]
        pt = nova('IFCCARTESIANPOINT((%s,%s,%s))' % tuple(fnum(x) for x in loc))
        z = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in sentido))
        x = nova('IFCDIRECTION((%s,%s,%s))' % tuple(fnum(x) for x in ref_dir))
        ax = nova('IFCAXIS2PLACEMENT3D(#%d,#%d,#%d)' % (pt, z, x))
        lp = nova('IFCLOCALPLACEMENT(#%d,#%d)' % (lugar, ax))
        return nova("IFCDISTRIBUTIONPORT('%s',%s,'%s','Flow',$,#%d,$,.%s.)" % (guid_ifc(), dono, nome_p, lp, fluxo))

    def peca(entidade_ref, sol, lugar, tag, trocas, classe):
        """clona o elemento de referência (nome, tipo, propriedades) com geometria própria"""
        cab = txt(entidade_ref['el'])
        m = re.match(r"(IFC[A-Z]+)\('[^']{22}',(#\d+),'([^']*)',\$,'([^']*)',#\d+,#\d+,'[^']*'\)", cab)
        nome_el = re.sub(r':[^:]*$', ':' + tag, m.group(3))
        el = nova("%s('%s',%s,'%s',$,'%s',#%d,#%d,'%s')" % (m.group(1), GUIDS[int(tag)], m.group(2), m.group(3).rsplit(':', 1)[0] + ':' + tag,
                                                            m.group(4), lugar, sol, tag))
        for ps in entidade_ref['psets']:
            ps_novo = clonar_pset(ps, dict(trocas, **({'Nome do sistema': nome_sistema} if nome_sistema else {})))
            nova("IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d)" % (guid_ifc(), dono, el, ps_novo))
        return el

    # tê de redução DN60x50
    lugar_te = local_novo()
    sol_te = forma([cilindro(RAIO_TE_CORPO, 2 * MEIO_CORPO, boca_cap, u),
                    cilindro(RAIO_TE_DERIV, DERIVACAO, C, v)])
    te = peca(ref['te'], sol_te, lugar_te, str(tag_base + 1), SUBST_TE, 'te')
    # toco DN60 (9,2 cm) do lado do cap
    lugar_toco = local_novo()
    sol_toco = forma([cilindro(RAIO_TOCO, COMPR_TOCO, boca_cap, mult(u, -1))])
    toco = peca(ref['toco'], sol_toco, lugar_toco, str(tag_base + 2), SUBST_TOCO, 'toco')
    # cap DN60
    lugar_cap = local_novo()
    sol_cap = forma([cilindro(RAIO_CAP, COMPR_CAP, fim_toco, mult(u, -1))])
    cap = peca(ref['cap'], sol_cap, lugar_cap, str(tag_base + 3), SUBST_CAP, 'cap')

    # portas e ligações
    p_te_forn = porta_nova(lugar_te, boca_forn, u, 'InPort_%d_0' % te, 'SINK')
    p_te_cap = porta_nova(lugar_te, boca_cap, mult(u, -1), 'OutPort_%d_1' % te, 'SOURCE')
    p_te_der = porta_nova(lugar_te, boca_deriv, v, 'OutPort_%d_2' % te, 'SOURCE')
    p_toco_a = porta_nova(lugar_toco, boca_cap, u, 'InPort_%d_0' % toco, 'SINK')
    p_toco_b = porta_nova(lugar_toco, fim_toco, mult(u, -1), 'OutPort_%d_1' % toco, 'SOURCE')
    p_cap = porta_nova(lugar_cap, fim_toco, u, 'InPort_%d_0' % cap, 'SINK')
    for el, portas in ((te, (p_te_forn, p_te_cap, p_te_der)), (toco, (p_toco_a, p_toco_b)), (cap, (p_cap,))):
        for p in portas:
            nova("IFCRELCONNECTSPORTTOELEMENT('%s',%s,'%d|%s','Flow',#%d,#%d)" % (guid_ifc(), dono, el, guid_ifc(), p, el))
    for a_, b_ in ((porta_S, p_te_forn), (p_te_der, porta_D), (p_te_cap, p_toco_a), (p_toco_b, p_cap)):
        nova("IFCRELCONNECTSPORTS('%s',%s,'%d|%d','Flow',#%d,#%d,$)" % (guid_ifc(), dono, a_, b_, a_, b_))

    # mesmo pavimento e mesmo sistema da curva que saiu
    for i in listas:
        m = re.search(r'\(((?:#\d+,?)+)\)', linhas[i])
        linhas[i] = linhas[i].replace(m.group(0), '(%s,%s)' % (m.group(1), ','.join('#%d' % x for x in (te, toco, cap))), 1)
    print('   criados: tê #%d, toco #%d, cap #%d | sistema da curva: %s' % (te, toco, cap, nome_sistema))

# -------- tira as referências às peças apagadas das listas e apaga as relações vazias
alvos = {'#%d' % i for i in apagar}
for i, l in enumerate(linhas):
    if not l.startswith('#') or int(re.match(r'#(\d+)=', l).group(1)) in apagar:
        continue
    if not any(a + ',' in l or a + ')' in l for a in alvos):
        continue

    def limpa(m):
        itens = [x for x in m.group(1).split(',') if x.strip() not in alvos]
        return '(' + ','.join(itens) + ')'
    novo = re.sub(r'\(((?:#\d+,)+#\d+|#\d+)\)', limpa, l)
    if '()' in novo:
        apagar.add(int(re.match(r'#(\d+)=', l).group(1)))
    else:
        linhas[i] = novo

# conjuntos de propriedades que ficaram sem elemento saem junto com as propriedades deles
usados = {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if not m or int(m.group(1)) in apagar:
        continue
    if 'IFCRELDEFINESBYPROPERTIES' in l:
        usados[ids(l)[-1]] = True
candidatas = set()
for ps in [x for x in apagar if x in onde and 'IFCRELDEFINESBYPROPERTIES' in corpo(x)]:
    pset = ids(corpo(ps))[-1]
    if pset not in usados and pset in onde:
        apagar.add(pset)
        candidatas.update(p for p in ids(corpo(pset))[1:] if p in onde and 'IFCPROPERTYSINGLEVALUE' in corpo(p))
# O Revit COMPARTILHA propriedades idênticas entre centenas de conjuntos (a "Fase criada" está em
# 663). Só sai a propriedade que nenhum conjunto restante cita; apagar as outras deixava
# 25 referências penduradas no arquivo.
vivas = set()
for l in linhas:
    m = re.match(r'#(\d+)=(IFCPROPERTYSET|IFCELEMENTQUANTITY)\(', l)
    if m and int(m.group(1)) not in apagar:
        vivas.update(ids(l)[1:])
apagar.update(p for p in candidatas if p not in vivas)

print('retirando %d entidades; acrescentando %d' % (len(apagar), len(novas)))

# ------------------------------------------------------------------ gravar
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
