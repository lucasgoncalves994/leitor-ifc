# -*- coding: utf-8 -*-
"""Recorta um IFC deixando só as peças de uma lista de GUIDs (e o que elas precisam).

    python recortar_ifc.py entrada.ifc guids.json saida.ifc

`guids.json` é uma lista de GUIDs de peças a MANTER. Sai todo elemento contido num pavimento
(IfcRelContainedInSpatialStructure) que não esteja na lista. Depois:
  1. as relações que citavam peças tiradas perdem essas referências (lista vazia ou referência
     única morta: a relação sai); portas das peças tiradas saem com elas;
  2. coleta de lixo: fica só o que se alcança a partir do IfcProject, das relações e das peças
     mantidas (geometria, propriedades e tipos das peças tiradas somem, e é aí que o arquivo
     emagrece). IfcStyledItem volta quando o item que ele pinta continua vivo.
Usado em "HIDRO COMPATIBILIZAÇÃO 20 E 21" (faixa de 12 m do topo do hidro). Sem biblioteca de IFC.
"""
import json, re, sys

if len(sys.argv) < 4:
    sys.exit('uso: python recortar_ifc.py entrada.ifc guids.json saida.ifc')
entrada, guids_json, saida = sys.argv[1:4]
manter = set(json.load(open(guids_json, encoding='utf-8')))
texto = open(entrada, 'r', encoding='latin1', newline='').read()
linhas = texto.split('\n')
dados_i = next(i for i, l in enumerate(linhas) if l.strip() == 'DATA;')
fim_i = next(i for i in range(len(linhas) - 1, -1, -1) if linhas[i].startswith('ENDSEC;'))
cab, corpo_l, rodape = linhas[:dados_i + 1], linhas[dados_i + 1:fim_i], linhas[fim_i:]

ent = {}                     # id -> linha (uma entidade por linha, como o Revit exporta)
ordem = []
for l in corpo_l:
    m = re.match(r'#(\d+)=', l)
    if m:
        i = int(m.group(1)); ent[i] = l; ordem.append(i)
    elif l.strip():
        sys.exit('linha fora do padrao (entidade em varias linhas?): ' + l[:80])
TIPO = {i: re.match(r'#\d+=(\w+)', l).group(1) for i, l in ent.items()}
tira_str = lambda s: re.sub(r"'(?:[^']|'')*'", "''", s)
refs = {i: [int(x) for x in re.findall(r'#(\d+)', tira_str(l.split('=', 1)[1]))] for i, l in ent.items()}


def argumentos(i):
    s = tira_str(ent[i].split('=', 1)[1].rstrip().rstrip(';'))
    s = s[s.index('(') + 1:s.rindex(')')]
    out, prof, atual = [], 0, ''
    for c in s:
        if c == ',' and prof == 0:
            out.append(atual); atual = ''
            continue
        prof += (c == '(') - (c == ')')
        atual += c
    out.append(atual)
    return out


# ---- peças contidas em pavimentos que não estão na lista
guid_de = {}
for i, l in ent.items():
    g = re.match(r"#\d+=\w+\('([^']{22})'", l)
    if g:
        guid_de[i] = g.group(1)
contidas = set()
for i, t in TIPO.items():
    if t == 'IFCRELCONTAINEDINSPATIALSTRUCTURE':
        a = argumentos(i)
        contidas.update(int(x) for x in re.findall(r'#(\d+)', a[4]))
tirar = {i for i in contidas if guid_de.get(i) not in manter}
print('pecas no arquivo: %d | mantidas: %d | tiradas: %d' % (len(contidas), len(contidas) - len(tirar), len(tirar)))
if not (contidas - tirar):
    sys.exit('nenhuma peca da lista foi achada no IFC')

# ---- portas das peças tiradas
for i, t in TIPO.items():
    if t == 'IFCRELCONNECTSPORTTOELEMENT':
        a = argumentos(i)
        porta, el = int(re.search(r'#(\d+)', a[4]).group(1)), int(re.search(r'#(\d+)', a[5]).group(1))
        if el in tirar:
            tirar.add(porta)
# ---- relações: tira as referências mortas; relação que fica sem objeto ou com ponta morta sai
mortos = set(tirar)
mudou = True
vivas = {}
while mudou:
    mudou = False
    for i, t in TIPO.items():
        if not t.startswith('IFCREL') or i in mortos:
            continue
        a = argumentos(i)
        linha = ent[i]
        novo = []
        morta = False
        for k, arg in enumerate(a):
            a_ = arg.strip()
            ids_ = [int(x) for x in re.findall(r'#(\d+)', a_)]
            if not ids_:
                continue
            if a_.startswith('('):
                if any(x in mortos for x in ids_):
                    vivos = [x for x in ids_ if x not in mortos]
                    if not vivos:
                        morta = True
                    novo.append((k, ids_, vivos))
            elif ids_[0] in mortos:
                morta = True
        if morta:
            mortos.add(i); mudou = True
            continue
        if novo:
            # reescreve as listas no texto original (preserva as strings)
            corpo = ent[i].split('=', 1)[1].rstrip().rstrip(';')
            partes, prof, atual, dentro = [], 0, '', False
            for c in corpo[corpo.index('(') + 1:corpo.rindex(')')]:
                if c == "'":
                    dentro = not dentro
                if not dentro:
                    if c == ',' and prof == 0:
                        partes.append(atual); atual = ''; continue
                    prof += (c == '(') - (c == ')')
                atual += c
            partes.append(atual)
            for k, ids_, vivos in novo:
                partes[k] = '(' + ','.join('#%d' % x for x in vivos) + ')'
            ent[i] = '#%d=%s(%s);' % (i, t, ','.join(partes))
            refs[i] = [int(x) for x in re.findall(r'#(\d+)', tira_str(ent[i].split('=', 1)[1]))]
# ---- coleta de lixo
raizes = [i for i, t in TIPO.items() if i not in mortos and (t == 'IFCPROJECT' or t.startswith('IFCREL'))]
raizes += [i for i in contidas if i not in mortos]
vivo, pilha = set(), list(raizes)
while pilha:
    i = pilha.pop()
    if i in vivo or i in mortos or i not in ent:
        continue
    vivo.add(i)
    pilha.extend(refs[i])
for _ in range(5):     # estilos e camadas que pintam itens ainda vivos
    novos = [i for i, t in TIPO.items() if t in ('IFCSTYLEDITEM', 'IFCPRESENTATIONLAYERASSIGNMENT') and i not in vivo
             and any(r in vivo for r in refs[i][:1] if t == 'IFCSTYLEDITEM')]
    if not novos:
        break
    pilha = novos
    while pilha:
        i = pilha.pop()
        if i in vivo or i not in ent:
            continue
        vivo.add(i); pilha.extend(r for r in refs[i] if r not in mortos)
saida_l = cab + [ent[i] for i in ordem if i in vivo] + rodape
final = '\n'.join(saida_l)
# nenhuma referência pendente
pend = [(i, r) for i in vivo for r in refs[i] if r not in vivo]
open(saida, 'w', encoding='latin1', newline='').write(final)
print('entidades: %d -> %d | pendentes: %d | %.1f MB -> %.1f MB' % (
    len(ent), len(vivo), len(pend), len(texto) / 1048576, len(final) / 1048576))
