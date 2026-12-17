# -*- coding: utf-8 -*-
"""Converte um .ifc em modelo.json (gzip + base64) para o leitor embutir.

Uso:  python3 preparar_modelo.py caminho/do/arquivo.ifc [nome de origem]

O nome de origem é o que o leitor usa para nomear o Excel e o IFC baixados. Sem ele vale o
nome do arquivo; na piscina, cujos IFCs saem de scripts com nomes temporários, o padrão é
o nome do projeto (ORIGEM_PISCINA).
"""
import base64, gzip, json, os, sys

if len(sys.argv) < 2:
    sys.exit('uso: python3 preparar_modelo.py <arquivo.ifc>')

origem = sys.argv[1]
ORIGEM_PISCINA = 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02.ifc'
nome = sys.argv[2] if len(sys.argv) > 2 else (os.path.basename(origem) if os.path.basename(origem).startswith('ARTST') else ORIGEM_PISCINA)
bruto = open(origem, 'rb').read()
comprimido = gzip.compress(bruto, 9)
json.dump({
    'formato': 'gzip+base64',
    'origem': nome,
    'gz': base64.b64encode(comprimido).decode()
}, open('modelo.json', 'w'))

print('modelo.json gerado')
print('  IFC original : %.1f MB' % (len(bruto) / 1048576))
print('  comprimido   : %.1f MB' % (len(comprimido) / 1048576))
print('  modelo.json  : %.1f MB' % (os.path.getsize('modelo.json') / 1048576))
