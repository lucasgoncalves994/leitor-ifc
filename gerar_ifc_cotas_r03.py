# -*- coding: utf-8 -*-
"""Reposiciona os eletrodutos Z1/Z2/Z3, as caixas CP e os quadros da R03 a partir das COTAS DE ALTURA.

    python gerar_ifc_cotas_r03.py [saida.ifc] [chave=valor ...]
    python preparar_modelo.py <saida.ifc>

As cotas que a prancha não dá ficam nas constantes abaixo (cm, cota do leitor; o IFC guarda +120).
Quando o projetista informar um valor, troque a constante (ou passe `teto=185` na linha de comando) e
rode: o script lê o `modelo.json`, recalcula cada trecho (posição, direção, comprimento) e reescreve só a
geometria e o que depende dela (`Length`, `Comprimento`, comprimento de cabo). Pode rodar de novo com
outros valores: é idempotente. Move também os cabos modelados dentro dos eletrodutos (gerar_ifc_cabos_r03.py).
Não mexe nas peças da piscina nem nos ramais dos refletores
(estes ficam em z = -60, ver gerar_ifc_eletrica_r03.py).

Cotas (12/2026):
  piso        topo da laje da casa de máquinas                      -95   (assumido)
  sob_piso_z2 Z2 sob o piso: informado 0,50 m; esticado para 1,40 m     -234,8 (fecha 20 m da prancha)
  sob_piso_z3 Z3 sob o piso: informado 0,50 m; esticado para 1,55 m     -250,0 (fecha 20 m da prancha)
  teto        onde corre o Z1: informado 2,80 m; esticado para 3,58 m +263,3 (fecha 16 m da prancha)
  caixa       centro das caixas CP                                   -60   (assumido)
  quadro_base base do QDC e do controlador = piso + 150              +55   (assumido)
  quadro_alt  altura da caixa dos quadros                            45    (assumido)
"""
import base64, gzip, json, math, re, sys

FONTE = 'modelo.json'
# 15/12/2026: o projetista pediu para FECHAR COM O QUANTITATIVO DA PRANCHA (Z1 16 m, Z2 20 m, Z3 20 m;
# cabo PP 4x2,5mm² 76 m) esticando as verticais. As cotas informadas antes (pé-direito 2,80 m, Z2/Z3 a
# 0,50 m) davam 14,43 / 18,20 / 17,90 m. Valores calculados para dar exatamente 1600 / 2000 / 2000 cm:
COTAS = dict(piso=-95.0,
             sob_piso_z2=-234.79989975258923,   # Z2 a 1,40 m de profundidade (era 0,50 m)
             sob_piso_z3=-250.01813422818043,   # Z3 a 1,55 m de profundidade (era 0,50 m)
             teto=263.303591544451,             # Z1 corre a 3,58 m do piso (pé-direito informado: 2,80 m)
             caixa=-60.0, quadro_base=-95.0 + 150.0, quadro_alt=45.0)
args = [a for a in sys.argv[1:]]
SAIDA = next((a for a in args if '=' not in a), 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc')
for a in args:
    if '=' in a:
        k, v = a.split('=', 1)
        if k not in COTAS:
            sys.exit('cota desconhecida: %s (use %s)' % (k, ', '.join(COTAS)))
        COTAS[k] = float(v.replace(',', '.'))
DESLOC_Z = 120.0
C = COTAS
Z_LIGACAO = C['quadro_base'] + C['quadro_alt'] / 2

CP_Z1 = (1914.5, -437.0, 12.0)
CP_Z2 = (2665.8, -390.7, 25.0)
CP_Z3 = (2716.8, 825.8, 12.0)
Z1 = [(CP_Z1[0], CP_Z1[1], C['caixa'] + CP_Z1[2] / 2), (CP_Z1[0], CP_Z1[1], C['teto']),
      (1923.0, -196.5, C['teto']), (1901.7, -146.6, C['teto']), (1554.8, 162.3, C['teto']),
      (1532.4, 212.3, C['teto']), (1532.4, 495.0, C['teto']), (1532.4, 495.0, Z_LIGACAO)]
Z2 = [(1550.6, 505.0, Z_LIGACAO), (1550.6, 505.0, C['sob_piso_z2']), (1837.0, 505.0, C['sob_piso_z2']),
      (CP_Z2[0], -323.8, C['sob_piso_z2']), (CP_Z2[0], CP_Z2[1], C['sob_piso_z2']), (CP_Z2[0], CP_Z2[1], C['caixa'] - CP_Z2[2] / 2)]
Z3 = [(1529.9, 512.0, Z_LIGACAO), (1529.9, 512.0, C['sob_piso_z3']), (1529.9, 813.5, C['sob_piso_z3']),
      (CP_Z3[0], CP_Z3[1], C['sob_piso_z3']), (CP_Z3[0], CP_Z3[1], C['caixa'] - CP_Z3[2] / 2)]
CIRC = [('Z1', Z1, 92001, 1), ('Z2', Z2, 92011, 2), ('Z3', Z3, 92021, 1)]
CAIXAS = [('92101', CP_Z1), ('92102', CP_Z2), ('92103', CP_Z3)]
QUADROS = [('92111', (1537.9, 1550.6), (521.1, 556.0)), ('92112', (1537.9, 1550.6), (488.0, 519.0))]


def vet(a, b): return [x - y for x, y in zip(a, b)]
def norma(a): return math.sqrt(sum(x * x for x in a))
def unit(a): n = norma(a); return [x / n for x in a]
def fnum(x): return ('%.12g' % x) + ('.' if ('.' not in '%.12g' % x and 'e' not in '%.12g' % x) else '')


def ref_perp(d):
    base = [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0]
    return unit([d[1] * base[2] - d[2] * base[1], d[2] * base[0] - d[0] * base[2], d[0] * base[1] - d[1] * base[0]])


pacote = json.load(open(FONTE, encoding='utf-8'))
texto = gzip.decompress(base64.b64decode(pacote['gz'])).decode('latin1')
linhas = texto.split('\n')
onde, por_tag = {}, {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m:
        onde[int(m.group(1))] = i
        t = re.match(r"#\d+=IFC(?:FLOWSEGMENT|DISTRIBUTIONELEMENT)\(.*,'(\d{5,8})'\);\s*$", l)   # cabos também são IFCFLOWSEGMENT
        if t:
            por_tag[t.group(1)] = int(m.group(1))
ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]
fim_l = lambda l: '\r' if l.endswith('\r') else ''


def trocar(i, nova_linha):
    linhas[onde[i]] = nova_linha + fim_l(linhas[onde[i]])


def solido(el):
    rep = ids(corpo(ids(corpo(el))[2]))[0]
    for it in ids(corpo(rep))[1:]:
        if 'IFCEXTRUDEDAREASOLID' in corpo(it):
            return it
    sys.exit('elemento #%d sem sólido' % el)


def ajustar_solido(el, ponto, direcao, ref, profundidade):
    sol = solido(el)
    a = ids(corpo(sol))
    pos = a[1]
    pt, eixo, refd = ids(corpo(pos))[:3]
    trocar(pt, '#%d=IFCCARTESIANPOINT((%s,%s,%s));' % (pt, fnum(ponto[0]), fnum(ponto[1]), fnum(ponto[2] + DESLOC_Z)))
    if direcao is not None:
        trocar(eixo, '#%d=IFCDIRECTION((%s,%s,%s));' % ((eixo,) + tuple(fnum(x) for x in direcao)))
        trocar(refd, '#%d=IFCDIRECTION((%s,%s,%s));' % ((refd,) + tuple(fnum(x) for x in ref)))
    trocar(sol, '#%d=IFCEXTRUDEDAREASOLID(#%d,#%d,#%d,%s);' % (sol, a[0], a[1], a[2], fnum(profundidade)))


def propriedades(el):
    out = []
    for l in linhas:
        if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l):
            ps = ids(l)[-1]
            out.append((ps, ids(corpo(ps))[1:]))
    return out


def reescrever_prop(el, nome, valor):
    for ps, filhas in propriedades(el):
        for p in filhas:
            if p in onde and re.match(r"#\d+=IFCPROPERTYSINGLEVALUE\('%s'," % re.escape(nome), corpo(p)):
                trocar(p, re.sub(r'(,\$,IFC[A-Z]+)\([^)]*\)', lambda m: '%s(%s)' % (m.group(1), valor), corpo(p).rstrip('\r').rstrip(), count=1))
                return True
    return False


mudou = 0
for cod, pts, tag0, ncabos in CIRC:
    soma = 0.0
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        el = por_tag.get(str(tag0 + k))
        if not el:
            sys.exit('trecho %s não encontrado (tag %d)' % (cod, tag0 + k))
        d = vet(b, a); compr = norma(d); soma += compr
        ajustar_solido(el, a, unit(d), ref_perp(unit(d)), compr)
        reescrever_prop(el, 'Length', fnum(compr)); reescrever_prop(el, 'Comprimento', fnum(compr))
        reescrever_prop(el, 'Comprimento de cabo (m)', "'%s'" % ('%.3f' % (compr * ncabos / 100)).replace('.', ','))
        # cabos modelados dentro deste eletroduto (gerar_ifc_cabos_r03.py): acompanham o trecho
        rp = ref_perp(unit(d))
        for soma_tag, lado in ((2000, -1 if cod == 'Z2' else 0), (2500, 1)):
            cab = por_tag.get(str(tag0 + k + soma_tag))
            if cab is None:
                continue
            pc = [a[i] + lado * 0.6 * rp[i] for i in range(3)]
            ajustar_solido(cab, pc, unit(d), rp, compr)
            reescrever_prop(cab, 'Comprimento (m)', "'%s'" % ('%.3f' % (compr / 100)).replace('.', ','))
    print('%s: %.2f m de eletroduto (%d cabo%s = %.2f m)' % (cod, soma / 100, ncabos, 's' if ncabos > 1 else '', soma * ncabos / 100))
for tag, (cx, cy, lado) in CAIXAS:
    el = por_tag[tag]
    sol = solido(el); a = ids(corpo(sol)); pt = ids(corpo(a[1]))[0]
    trocar(pt, '#%d=IFCCARTESIANPOINT((%s,%s,%s));' % (pt, fnum(cx), fnum(cy), fnum(C['caixa'] - lado / 2 + DESLOC_Z)))
for tag, (x0, x1), (y0, y1) in QUADROS:
    el = por_tag[tag]
    sol = solido(el); a = ids(corpo(sol)); pt = ids(corpo(a[1]))[0]
    trocar(pt, '#%d=IFCCARTESIANPOINT((%s,%s,%s));' % (pt, fnum((x0 + x1) / 2), fnum((y0 + y1) / 2), fnum(C['quadro_base'] + DESLOC_Z)))
    trocar(sol, '#%d=IFCEXTRUDEDAREASOLID(#%d,#%d,#%d,%s);' % (sol, a[0], a[1], a[2], fnum(C['quadro_alt'])))
print('cotas (cm, leitor): ' + ', '.join('%s=%s' % (k, fnum(v)) for k, v in C.items()))
final = '\n'.join(linhas)
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, final, count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('gerado: %s' % SAIDA)
