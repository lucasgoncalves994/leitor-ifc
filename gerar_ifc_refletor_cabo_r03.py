# -*- coding: utf-8 -*-
"""Refletor e cabo como um insumo só (15/12/2026).

    python gerar_ifc_refletor_cabo_r03.py [saida.ifc]
    python preparar_modelo.py <saida.ifc>

O refletor da R03 vem de fábrica com o cabo (10 m, ou 20 m no do eletroduto maior do Z2). A pedido do
projetista, o nome do insumo passa a dizer isso nas próprias peças, e não só na tabela de cabos:
  família  "Refletor LED RGB 10W 12V p/ 25mm + cabo de 10 m (mesmo item)"   (ou 20 m)
  tipo     "RGB 10W"
Muda o Name e o ObjectType do IfcFlowTerminal (de onde o leitor tira família e tipo) e as propriedades
"Família e tipo" e "Descrição do Material". O comprimento do cabo vem da propriedade "Cabo original do
refletor" que gerar_ifc_ajustes_r03.py gravou. Com o cabo na família, a chave do Excel separa o refletor de
10 m do de 20 m. Para com mensagem se já foi aplicado.
"""
import base64, gzip, json, re, sys

FONTE = 'modelo.json'
SAIDA = sys.argv[1] if len(sys.argv) > 1 else 'ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02-corrigido.ifc'
TAGS = [str(93201 + n) for n in range(9)] + ['12862157']


def esc(s):
    return ''.join(c if ord(c) < 128 else '\\X\\%02X' % ord(c) for c in s).replace("'", "''")


texto = gzip.decompress(base64.b64decode(json.load(open(FONTE, encoding='utf-8'))['gz'])).decode('latin1')
if '(mesmo item)' in texto:
    sys.exit('Os refletores já estão como "refletor + cabo (mesmo item)". Nada a fazer.')
linhas = texto.split('\n')
onde, por_tag = {}, {}
for i, l in enumerate(linhas):
    m = re.match(r'#(\d+)=', l)
    if m:
        onde[int(m.group(1))] = i
        t = re.match(r"#\d+=IFCFLOWTERMINAL\(.*,'(\d{5,8})'\);\s*$", l)
        if t:
            por_tag[t.group(1)] = int(m.group(1))
ids = lambda s: [int(x) for x in re.findall(r'#(\d+)', s.split('=', 1)[1] if s.startswith('#') else s)]
corpo = lambda i: linhas[onde[i]]


def props(el):
    for l in linhas:
        if 'IFCRELDEFINESBYPROPERTIES' in l and re.search(r'\(#%d\)' % el, l):
            for p in ids(corpo(ids(l)[-1]))[1:]:
                if p in onde:
                    yield p


def valor(el, nome):
    for p in props(el):
        m = re.match(r"#\d+=IFCPROPERTYSINGLEVALUE\('%s',\$,IFC[A-Z]+\('((?:[^']|'')*)'\)" % re.escape(esc(nome)), corpo(p))
        if m:
            return m.group(1)
    return None


def trocar_prop(el, nome, novo):
    feito = False
    for p in props(el):
        if re.match(r"#\d+=IFCPROPERTYSINGLEVALUE\('%s'," % re.escape(esc(nome)), corpo(p)):
            fim = '\r' if corpo(p).endswith('\r') else ''
            linhas[onde[p]] = re.sub(r"(,\$,IFC[A-Z]+)\('(?:[^']|'')*'\)", lambda m: "%s('%s')" % (m.group(1), esc(novo)),
                                     corpo(p).rstrip('\r'), count=1) + fim
            feito = True
    return feito


for tag in TAGS:
    el = por_tag.get(tag)
    if el is None:
        sys.exit('refletor %s não encontrado' % tag)
    cabo = valor(el, 'Cabo original do refletor')
    if not cabo:
        sys.exit('refletor %s sem "Cabo original do refletor" (rodar gerar_ifc_ajustes_r03.py antes)' % tag)
    familia = 'Refletor LED RGB 10W 12V p/ 25mm + cabo de %s (mesmo item)' % cabo
    objtype = familia + ':RGB 10W'
    l = corpo(el)
    m = re.match(r"(#\d+=IFCFLOWTERMINAL\('[^']{22}',#\d+,)'(?:[^']|'')*',(\$|'(?:[^']|'')*'),'(?:[^']|'')*'(,.*)$", l.rstrip('\r'))
    if not m:
        sys.exit('não entendi a linha do refletor %s' % tag)
    linhas[onde[el]] = "%s'%s',%s,'%s'%s" % (m.group(1), esc(objtype + ':' + tag), m.group(2), esc(objtype), m.group(3)) + ('\r' if l.endswith('\r') else '')
    trocar_prop(el, 'Família e tipo', familia + ': RGB 10W')
    trocar_prop(el, 'Descrição do Material',
                'Refletor LED RGB 10W 12V para 25mm + cabo original de %s (vêm juntos, mesmo item), 4 fios' % cabo)
    print('%s: %s' % (tag, objtype))

final = '\n'.join(linhas)
final = re.sub(r"FILE_NAME\('[^']*'", "FILE_NAME('%s'" % SAIDA, final, count=1)
open(SAIDA, 'w', encoding='latin1', newline='').write(final)
print('gerado: %s' % SAIDA)
