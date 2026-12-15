# -*- coding: utf-8 -*-
"""Grava no IFC o nome de uma peça (Name e ObjectType = "Família:Tipo"), achada pela tag (ID).

    python renomear_peca_ifc.py <tag> "<Família>" "<Tipo>" [saida.ifc] [modelo.json de origem]
    python preparar_modelo.py <saida.ifc>

O nome editado no site fica só no navegador/sincronização; este script leva o nome para dentro do arquivo.
Tipo "Padrão" é tratado como genérico pelo leitor (mostra só a família). Usado em 15/12/2026 para o controlador
(tag 92112): "Quadro elétrico:CONTROLADOR LED" -> "Controlador LED + Transformador 150W:Padrão".
"""
import base64, gzip, json, re, sys

if len(sys.argv) < 4:
    sys.exit(__doc__)
tag, familia, tipo = sys.argv[1:4]
SAIDA = sys.argv[4] if len(sys.argv) > 4 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
FONTE = sys.argv[5] if len(sys.argv) > 5 else 'modelo.json'


def esc(s):
    return ''.join(c if ord(c) < 128 else '\\X\\%02X' % ord(c) for c in s).replace("'", "''")


texto = gzip.decompress(base64.b64decode(json.load(open(FONTE, encoding='utf-8'))['gz'])).decode('latin1')
linhas = texto.split('\n')
achou = 0
for i, l in enumerate(linhas):
    fim = '\r' if l.endswith('\r') else ''
    m = re.match(r"(#\d+=IFC\w+\('[^']{22}',#\d+,)'(?:[^']|'')*',(\$|'(?:[^']|'')*'),'(?:[^']|'')*'(,#\d+,#\d+,'%s'\);)\s*$" % re.escape(tag), l)
    if m:
        ot = familia + ':' + tipo
        linhas[i] = "%s'%s',%s,'%s'%s" % (m.group(1), esc(ot + ':' + tag), m.group(2), esc(ot), m.group(3)) + fim
        achou += 1
if achou != 1:
    sys.exit('peça com tag %s: achei %d (esperava 1)' % (tag, achou))
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, '\n'.join(linhas), count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('tag %s -> %s:%s ; gerado: %s' % (tag, familia, tipo, SAIDA))
