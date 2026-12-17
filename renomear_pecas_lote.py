# -*- coding: utf-8 -*-
"""Grava no IFC os nomes de várias peças de uma vez, a partir de um mapa GUID -> nome.

    python renomear_pecas_lote.py <mapa.json> [saida.ifc] [modelo.json de origem]
    python preparar_modelo.py <saida.ifc>

O nome vira Name e ObjectType ("Família:Tipo"), escolhidos para o leitor mostrar exatamente o nome pedido:
  * "X: Y"  -> família "X", tipo "Y"       (o leitor junta como "X: Y")
  * "X"     -> família "X", tipo "Padrão"  (tipo genérico: o leitor mostra só "X")
Usado em 17/12/2026 com `nomes-piscina-2026-12-17.json`: os nomes que o projetista tratou na aba
"RESUMO - POR ELEMENTO" do QUANTITATIVO - PISCINA - STAY - R02.xlsx (257 peças da piscina).
"""
import base64, gzip, json, re, sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
mapa = json.load(open(sys.argv[1], encoding='utf-8'))
SAIDA = sys.argv[2] if len(sys.argv) > 2 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
FONTE = sys.argv[3] if len(sys.argv) > 3 else 'modelo.json'


def esc(s):
    return ''.join(c if ord(c) < 128 else '\\X\\%02X' % ord(c) for c in s).replace("'", "''")


def objtype(nome):
    nome = re.sub(r'\s+', ' ', nome).strip()
    if ': ' in nome:
        f, t = nome.split(': ', 1)
        return f + ':' + t
    return nome + ':Padrão'


texto = gzip.decompress(base64.b64decode(json.load(open(FONTE, encoding='utf-8'))['gz'])).decode('latin1')
linhas = texto.split('\n')
feitos = set()
for i, l in enumerate(linhas):
    m = re.match(r"(#\d+=IFC\w+\('([^']{22})',#\d+,)'(?:[^']|'')*',(\$|'(?:[^']|'')*'),'(?:[^']|'')*'(,#\d+,#\d+,'([^']*)'(?:,[^)]*)?\);)(\s*)$", l)
    if not m or m.group(2) not in mapa:
        continue
    ot = objtype(mapa[m.group(2)])
    linhas[i] = "%s'%s',%s,'%s'%s%s" % (m.group(1), esc(ot + ':' + m.group(5)), m.group(3), esc(ot), m.group(4), m.group(6))
    feitos.add(m.group(2))
faltam = set(mapa) - feitos
if faltam:
    sys.exit('GUIDs do mapa que não achei no IFC: %d (ex.: %s)' % (len(faltam), sorted(faltam)[:3]))
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, '\n'.join(linhas), count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('%d peças renomeadas; gerado: %s' % (len(feitos), SAIDA))
