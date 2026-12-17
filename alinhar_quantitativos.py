# -*- coding: utf-8 -*-
"""Ajusta o IFC da piscina para o site de Quantitativos da Unique ler o mesmo que o leitor.

    python alinhar_quantitativos.py <descricoes.json> [saida.ifc] [modelo.json de origem]
    python preparar_modelo.py <saida.ifc>

As regras do site estão em "Hidro_IFC_Regras_de_Leitura.md" (enviado pelo projetista em 17/12/2026):
  * ele só lê algumas classes IFC. As 7 peças desenhadas pelos scripts da R03 eram IfcDistributionElement
    (3 caixas CP, QDC, controlador 150 W, disjuntor, DR) e ficavam de fora: o site contava 667 de 674.
    Elas passam a IfcFlowTerminal (mesmos 8 atributos em IFC2X3), a classe do controlador da piscina
    pequena e das caixas sifonadas. No site viram "Terminal", que não pede diâmetro.
  * o nome no site é a "Descrição do Material" (Dados de identidade); sem ela, "Família:Tipo" cru
    ("Bomba - Veico PRO 1,75 CV:Padrão"). `descricoes.json` (GUID -> nome que o leitor mostra) dá a
    Descrição das peças que não têm; só grava onde o nome que o site montaria sozinho é diferente.
  * peças que não se compram (17/12/2026, pedido do projetista: QDC, disjuntor, DR e UVC) voltam a
    IfcDistributionElement, que o site ignora, e ganham o conjunto "Quantitativo" com "Entra no quantitativo"
    = "Não", que o leitor usa para tirá-las da aba Elementos, dos resumos e do Excel (ficam no 3D).
  * desde 17/12/2026 a Descrição do Material é o nome do leitor em TODAS as peças ("use os meus nomes"):
    a descrição do Revit ("Joelho 90°, DN50mm, PVC Marrom Soldável, conforme NBR 5648") é trocada pelo nome
    tratado. O site continua achando o diâmetro pelo "Tamanho".
O script pode rodar de novo sobre a própria saída (a classe é dada pela tag; a descrição igual não muda).
Nada que já existe é alterado: a peça ganha uma propriedade nova e um conjunto "Dados de identidade"
novo (cópia com a propriedade a mais), e sai da relação antiga (o Revit compartilha conjuntos).
"""
import base64, gzip, json, random, re, sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
mapa = json.load(open(sys.argv[1], encoding='utf-8'))
SAIDA = sys.argv[2] if len(sys.argv) > 2 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
FONTE = sys.argv[3] if len(sys.argv) > 3 else 'modelo.json'
TAGS_TERMINAL = {'92101', '92102', '92103', '92112'}
TAGS_SEM_QUANT = {'92111', '92121', '92122', '12799316'}       # QDC, disjuntor, DR, UVC: não se compram
B64 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$'


def guid():
    return random.choice(B64[:4]) + ''.join(random.choice(B64) for _ in range(21))


def esc(s):
    return ''.join(c if 32 <= ord(c) < 127 else '\\X2\\%04X\\X0\\' % ord(c) for c in s).replace("'", "''")


def dec(s):
    s = re.sub(r'\\X2\\([0-9A-F]+)\\X0\\', lambda m: ''.join(chr(int(m.group(1)[i:i + 4], 16)) for i in range(0, len(m.group(1)), 4)), s)
    s = re.sub(r'\\X\\([0-9A-F]{2})', lambda m: chr(int(m.group(1), 16)), s)
    return s.replace("''", "'")


def args(p):
    out, cur, q, d, i = [], '', False, 0, 0
    while i < len(p):
        c = p[i]
        if c == "'":
            if q and p[i + 1:i + 2] == "'":
                cur += "''"; i += 2; continue
            q = not q
        if not q and c == '(':
            d += 1
        if not q and c == ')':
            d -= 1
        if not q and d == 0 and c == ',':
            out.append(cur); cur = ''; i += 1; continue
        cur += c; i += 1
    out.append(cur)
    return out


sv = lambda x: dec(x.strip()[1:-1]) if x.strip().startswith("'") else ''
refs = lambda x: [int(r) for r in re.findall(r'#(\d+)', x)]

texto = gzip.decompress(base64.b64decode(json.load(open(FONTE, encoding='utf-8'))['gz'])).decode('latin1')
linhas = texto.split('\n')
pos, E = {}, {}
for n, l in enumerate(linhas):
    m = re.match(r'#(\d+)=(\w+)\((.*)\);(\s*)$', l)
    if m:
        pos[int(m.group(1))] = n
        E[int(m.group(1))] = (m.group(2), m.group(3))
prox = max(E) + 1
fim = re.search(r'(\s*)$', linhas[pos[next(iter(E))]]).group(1)   # "\r" do fim de linha do Revit


def gravar(i, tipo, corpo):
    E[i] = (tipo, corpo)
    linhas[pos[i]] = '#%d=%s(%s);%s' % (i, tipo, corpo, fim)


rels, conj_de = {}, {}                      # pset -> [relações]; peça -> [(pset, relação)]
for i, (t, p) in E.items():
    if t == 'IFCRELDEFINESBYPROPERTIES':
        a = args(p)
        ps = refs(a[5])[0]
        rels.setdefault(ps, []).append(i)
        for o in refs(a[4]):
            conj_de.setdefault(o, []).append((ps, i))
novas = []

# 1. classe: caixas CP e controlador -> IfcFlowTerminal; o que não se compra -> IfcDistributionElement
n_classe, sem_quant = 0, []
for i, (t, p) in list(E.items()):
    if t not in ('IFCDISTRIBUTIONELEMENT', 'IFCFLOWTERMINAL') or not p.startswith("'"):
        continue
    tag = sv(args(p)[7])
    nova = 'IFCFLOWTERMINAL' if tag in TAGS_TERMINAL else 'IFCDISTRIBUTIONELEMENT' if tag in TAGS_SEM_QUANT else t
    if tag in TAGS_SEM_QUANT:
        sem_quant.append(i)
    if nova != t:
        gravar(i, nova, p); n_classe += 1
if len(sem_quant) != len(TAGS_SEM_QUANT):
    sys.exit('peças fora do quantitativo achadas: %d de %d' % (len(sem_quant), len(TAGS_SEM_QUANT)))

# 2. Descrição do Material = nome do leitor (onde falta ou é diferente)
por_guid = {sv(args(p)[0]): i for i, (t, p) in E.items() if t.startswith('IFC') and p.startswith("'") and len(args(p)) >= 8 and i in E}
n_desc = 0
for g, nome in mapa.items():
    i = por_guid.get(g)
    if i is None:
        sys.exit('GUID do mapa não está no IFC: ' + g)
    a = args(E[i][1])
    fam, _, tp = sv(a[4]).partition(':')
    sozinho = tp if re.match(r'tipos? de tubo|pipe types', fam, re.I) else sv(a[4])
    ps, rel = next(((q, r) for q, r in conj_de.get(i, [])
                    if E[q][0] == 'IFCPROPERTYSET' and sv(args(E[q][1])[2]) == 'Dados de identidade'), (None, None))
    pa = args(E[ps][1]) if ps else None
    lista = refs(pa[4]) if ps else []
    atual = [x for x in lista if sv(args(E[x][1])[0]) == 'Descrição do Material']
    if atual:
        m_v = re.search(r"\((\s*'(?:[^']|'')*'\s*)\)", E[atual[0]][1])
        if m_v and sv(m_v.group(1)) == nome:
            continue                                   # já é o nome do leitor
        lista = [x for x in lista if x not in atual]   # troca a descrição do Revit pelo nome
    elif sozinho.strip() == nome.strip():
        continue                                       # sem descrição, o site já monta o mesmo nome
    pid = prox; prox += 1
    novas.append("#%d=IFCPROPERTYSINGLEVALUE('%s',$,IFCTEXT('%s'),$);" % (pid, esc('Descrição do Material'), esc(nome)))
    dono = pa[1].strip() if ps else args(E[i][1])[1].strip()
    nps = prox; prox += 1
    novas.append("#%d=IFCPROPERTYSET('%s',%s,'%s',$,(%s));" % (nps, guid(), dono, esc('Dados de identidade'), ','.join('#%d' % x for x in lista + [pid])))
    if rel is not None and refs(args(E[rel][1])[4]) == [i]:
        ra = args(E[rel][1]); ra[5] = '#%d' % nps
        gravar(rel, 'IFCRELDEFINESBYPROPERTIES', ','.join(ra))
    else:
        if rel is not None:
            ra = args(E[rel][1])
            ra[4] = '(' + ','.join('#%d' % o for o in refs(ra[4]) if o != i) + ')'
            gravar(rel, 'IFCRELDEFINESBYPROPERTIES', ','.join(ra))
        rid = prox; prox += 1
        novas.append("#%d=IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d);" % (rid, guid(), dono, i, nps))
    n_desc += 1

# 3. conjunto "Quantitativo" nas peças que não se compram (o leitor as tira das tabelas)
n_sq = 0
for i in sem_quant:
    if any(E[q][0] == 'IFCPROPERTYSET' and sv(args(E[q][1])[2]) == 'Quantitativo' for q, r in conj_de.get(i, [])):
        continue
    dono = args(E[i][1])[1].strip()
    pid, nps, rid = prox, prox + 1, prox + 2; prox += 3
    novas.append("#%d=IFCPROPERTYSINGLEVALUE('Entra no quantitativo',$,IFCLABEL('%s'),$);" % (pid, esc('Não')))
    novas.append("#%d=IFCPROPERTYSET('%s',%s,'Quantitativo',$,(#%d));" % (nps, guid(), dono, pid))
    novas.append("#%d=IFCRELDEFINESBYPROPERTIES('%s',%s,$,$,(#%d),#%d);" % (rid, guid(), dono, i, nps))
    n_sq += 1

fim_i = max(n for n, l in enumerate(linhas) if l.startswith('ENDSEC;'))
linhas[fim_i:fim_i] = [x + fim for x in novas]
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, '\n'.join(linhas), count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('%d peças mudaram de classe; %d com Descrição do Material nova; %d marcadas fora do quantitativo; gerado: %s' % (n_classe, n_desc, n_sq, SAIDA))
