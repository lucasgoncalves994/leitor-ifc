# -*- coding: utf-8 -*-
"""Aplica a um IFC as regras de leitura do site de Quantitativos da Unique (documento interno "Hidro_IFC_Regras_de_Leitura.md", fora do repositório)
e diz quantas peças ele vai ler, quais ficam de fora, como cada uma será chamada (nome e diâmetro) e quais
ficam sem sistema. Rodar antes de entregar um IFC:

    python conferir_quantitativos.py <arquivo.ifc>

É uma reprodução das regras descritas no documento, não o código do site: se o site mudar, conferir aqui.
"""
import re,sys,collections
t=open(sys.argv[1],encoding='latin1').read()
def dec(s):
    s=re.sub(r'\\X2\\([0-9A-F]+)\\X0\\',lambda m:''.join(chr(int(m.group(1)[i:i+4],16)) for i in range(0,len(m.group(1)),4)),s)
    s=re.sub(r'\\X\\([0-9A-F]{2})',lambda m:chr(int(m.group(1),16)),s)
    return s.replace("''","'")
E={}
for m in re.finditer(r"(?m)^#(\d+)=(\w+)\((.*)\);\s*$",t): E[int(m.group(1))]=(m.group(2),m.group(3))
def strs(p): return [dec(x) for x in re.findall(r"'((?:[^']|'')*)'",p)]
def args(p):
    out=[];cur='';q=False;d=0
    i=0
    while i<len(p):
        c=p[i]
        if c=="'":
            if q and i+1<len(p) and p[i+1]=="'": cur+="''";i+=2;continue
            q=not q
        if not q and c=='(': d+=1
        if not q and c==')': d-=1
        if not q and d==0 and c==',': out.append(cur);cur='';i+=1;continue
        cur+=c;i+=1
    out.append(cur);return out
def sv(x): x=x.strip(); return dec(x[1:-1]) if x.startswith("'") else ''
def refs(p): return [int(x) for x in re.findall(r'#(\d+)',p)]
ACEITA={'IFCFLOWSEGMENT':'Tubo','IFCPIPESEGMENT':'Tubo','IFCFLOWFITTING':'Conexão','IFCPIPEFITTING':'Conexão','IFCFLOWCONTROLLER':'Registro','IFCVALVE':'Registro','IFCFLOWTERMINAL':'Terminal','IFCSANITARYTERMINAL':'Terminal'}
for k in 'IFCPUMP IFCFILTER IFCTANK IFCFLOWMOVINGDEVICE IFCFLOWTREATMENTDEVICE IFCFLOWSTORAGEDEVICE IFCENERGYCONVERSIONDEVICE IFCHEATEXCHANGER'.split(): ACEITA[k]='Equipamento'
KW=re.compile(r'bomba|motobomba|filtro|pressuriza|reservat|aquecedor|trocador|gerador|clorador|uvc',re.I)
ELS={'IFCBUILDINGELEMENTPROXY','IFCDISTRIBUTIONELEMENT','IFCSLAB','IFCFLOWSEGMENT','IFCFLOWFITTING','IFCFLOWCONTROLLER','IFCFLOWTERMINAL','IFCFLOWMOVINGDEVICE','IFCFLOWTREATMENTDEVICE','IFCFLOWSTORAGEDEVICE','IFCENERGYCONVERSIONDEVICE','IFCDISTRIBUTIONFLOWELEMENT','IFCDISTRIBUTIONCONTROLELEMENT','IFCWALL','IFCWALLSTANDARDCASE','IFCFURNISHINGELEMENT','IFCCOVERING'}
psets=collections.defaultdict(list)
for i,(ty,p) in E.items():
    if ty=='IFCRELDEFINESBYPROPERTIES':
        r=refs(p); 
        for o in r[1:-1]: psets[o].append(r[-1])
def props(i):
    out={}
    for ps in psets[i]:
        ty,p=E[ps]
        if ty!='IFCPROPERTYSET': continue
        nome=strs(p)[1] if len(strs(p))>1 else ''
        for pid in refs(p.split('(')[-1]):
            if pid in E and E[pid][0]=='IFCPROPERTYSINGLEVALUE':
                q=E[pid][1]; s=strs(q); n=s[0]
                mv=re.match(r"'(?:[^']|'')*',\$,(\w+)\((.*)\),\$$",q)
                v=dec(mv.group(2).strip("'")) if mv else ''
                out[(nome,n)]=v
    return out
res=collections.Counter(); fora=[]
for i,(ty,p) in sorted(E.items()):
    if ty not in ELS: continue
    s=strs(p); nome=s[1] if len(s)>1 else ''; ot=s[3] if len(s)>3 else ''
    if ty=='IFCBUILDINGELEMENTPROXY' and nome=='' : pass
    tipo=ACEITA.get(ty)
    if ty=='IFCBUILDINGELEMENTPROXY': tipo='Equipamento' if KW.search(nome+' '+ot) else None
    res[(ty,tipo)]+=1
    if not tipo: fora.append((ty,nome[:90]))
for k,v in sorted(res.items(),key=str): print(v,k)
print('LIDOS',sum(v for (a,b),v in res.items() if b),'FORA',len(fora))
for f in fora: print('   fora:',f)

CONJ={'Identity Data','Dados de identidade','Other','Outros','Dimensions','Dimensões','Cotas','Mechanical','Mecânica','Plumbing','Hidráulica'}
def P(pr,*nomes):
    for (c,n),v in pr.items():
        if c in CONJ and n in nomes and v not in ('','$'): return v
    return None
# sistema
sis={}
for i,(ty,p) in E.items():
    if ty=='IFCRELASSIGNSTOGROUP':
        r=refs(p); g=r[-1]
        if E.get(g,('',''))[0] in ('IFCSYSTEM','IFCDISTRIBUTIONSYSTEM'):
            for o in r[1:-1]: sis.setdefault(o,strs(E[g][1])[1])
semdn=collections.Counter(); semsis=[]; amostra={}
for i,(ty,p) in sorted(E.items()):
    if ty not in ELS: continue
    a=args(p); nome=sv(a[2]); ot=sv(a[4])
    tipo=ACEITA.get(ty)
    if ty=='IFCBUILDINGELEMENTPROXY': tipo='Equipamento' if KW.search(nome+' '+ot) else None
    if not tipo: continue
    pr=props(i)
    n=P(pr,'Tigre: Descrição','Descrição do Material','Material Description','Description')
    fonte='descr'
    if not n:
        fam,_,tp=ot.partition(':'); n=tp if re.match(r'tipos? de tubo|pipe types',fam,re.I) else ot; fonte='objtype'
    tam=P(pr,'Size','Tamanho')
    dn=None
    if tam:
        m=re.search(r'(\d+(?:[.,]\d+)?)\s*mm|Ø\s*(\d+)',tam); dn=m and (m.group(1) or m.group(2))
    if not dn:
        m=re.search(r'(\d+(?:[.,]\d+)?)mm|Ø\s*(\d+)',n); dn=m and (m.group(1) or m.group(2))
    if not dn and tipo in('Tubo','Conexão','Registro'): semdn[(tipo,ot[:70])]+=1
    amostra.setdefault(tipo,collections.Counter())[(n[:70],dn)]+=1
    if i not in sis: semsis.append((tipo,ot[:60]))
print('\n== sem diâmetro pelas regras do site:',sum(semdn.values()))
for k,v in sorted(semdn.items()): print(v,k)
print('\n== sem IfcSystem:',len(semsis)); print(collections.Counter(semsis))
for t,c in amostra.items():
    print('\n==',t,sum(c.values()))
    for (n,d),v in sorted(c.items(),key=lambda x:-x[1]): print('%4d  ø=%s  %s'%(v,d,n))
