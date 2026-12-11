# -*- coding: utf-8 -*-
"""Publica um IFC como mais um projeto da lista do site.

Uso:  python3 adicionar_modelo.py caminho/do/arquivo.ifc chave "Nome que aparece na lista"
Ex.:  python3 adicionar_modelo.py torre.ifc torre "Torre B - Hidraulica"

Gera modelo-<chave>.json (gzip + base64, igual ao modelo.json) e registra o projeto em
modelos.json, que o seletor do cabecalho le. Depois: git add, commit e push. A pagina abre
em  ?modelo=<chave>. Sem `fora` nem `correcoes`: o IFC entra inteiro.
"""
import base64, gzip, json, os, re, sys

if len(sys.argv) < 4 or not re.fullmatch(r'[a-z0-9-]+', sys.argv[2]) or sys.argv[2] in ('piscina', 'hidro'):
    sys.exit('uso: python3 adicionar_modelo.py <arquivo.ifc> <chave (a-z, 0-9, -)> "<Nome>"   (chave diferente de piscina e hidro)')
ifc, chave, nome = sys.argv[1], sys.argv[2], sys.argv[3]
bruto = open(ifc, 'rb').read()
arq = 'modelo-%s.json' % chave
json.dump({'formato': 'gzip+base64', 'origem': os.path.basename(ifc),
           'gz': base64.b64encode(gzip.compress(bruto, 9)).decode()}, open(arq, 'w'))
lista = json.load(open('modelos.json', encoding='utf-8')) if os.path.exists('modelos.json') else []
lista = [m for m in lista if m['chave'] != chave] + [{'chave': chave, 'arquivo': arq, 'nome': nome}]
json.dump(lista, open('modelos.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('%s gerado (%.1f MB); modelos.json com %d projeto(s). Abra ?modelo=%s' % (arq, os.path.getsize(arq) / 1048576, len(lista), chave))
