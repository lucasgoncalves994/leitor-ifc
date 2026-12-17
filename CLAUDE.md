# Contexto do projeto

> **IFC pedido = IFC para o site de Quantitativos da Unique.** Sempre que o projetista pede "gera o IFC", é para
> lançar no site base de quantitativos da Unique, que capta as peças pelos parâmetros do IFC e guarda o
> quantitativo para todos os colaboradores. As regras de leitura do site estão num documento interno do
> projetista ("Hidro_IFC_Regras_de_Leitura.md", **não fica no repositório, que é público**; o essencial está
> reproduzido em `conferir_quantitativos.py`: classes lidas, nome = Descrição do Material ou Família:Tipo,
> diâmetro pelo Tamanho ou pelo nome, sistema pelo IfcSystem). **Antes de entregar, rodar `python conferir_quantitativos.py <ifc>`**: tem de
> dar o mesmo número de peças que a aba Elementos do leitor (hoje **670**: 674 no 3D menos as 4 marcadas "Entra no
> quantitativo: Não") e só essas 4 em "fora". Peça nova desenhada por script tem de
> sair numa classe que o site lê (IfcFlowSegment/Fitting/Controller/Terminal, equipamentos) e com
> "Descrição do Material", que é o nome no site.

Leitor de IFC em navegador, escrito do zero para o modelo hidráulico da piscina
do Art Stay (Unique). Não usa nenhuma biblioteca de IFC: o parser é próprio.

**O `modelo.json` da piscina é hoje o R02 corrigido** (saída de
`gerar_ifc_corrigido.py`, 23/11/2026): as 2 buchas 75x50 erradas não existem mais, os
dois tês são Tê DN75 e as 2 buchas 75x60 são peças de verdade no arquivo. Por isso a
entrada `piscina` em `MODELOS` **não tem `correcoes`** — mantê-las
criaria as buchas de novo, em dobro. Desde 15/12/2026 ela tem um **`fora`**: tira as 2 lajes
"Piso:Piso de Concreto - 15 cm" (sem sistema), a pedido do projetista — **653 elementos** publicados
(655 no IFC), 412,76 m de tubo. O motor (`aplicarCorrecoes`, `fora`) continua no
código, usado pelo `hidro` e pronto para a próxima rodada.

**Desde 09/12/2026 o `modelo.json` da piscina também tem o ralo lateral ajustado**
(`gerar_ifc_ralo_lateral.py`, ver a seção "Ralo lateral: curvas trocadas por tê com cap"):
**667 elementos, 499.294 triângulos, 384,71 m de tubo**. **Desde 11/12/2026 ele também traz o
traçado da prancha de iluminação R03** (`gerar_ifc_eletrodutos_z.py`, seção "Prancha de
iluminação R03"): **688 elementos, 500.570 triângulos, 434,79 m de tubo**. **Desde 11/12/2026 a elétrica e as luminárias foram trocadas pelo desenho da R03** (`gerar_ifc_eletrica_r03.py`): **653 elementos, 491.924 triângulos, 406,83 m de tubo** (**412,76 m** desde 15/12/2026, com os eletrodutos Z esticados para fechar 16/20/20 m da prancha). Os números abaixo, de
667 elementos e 384,26 m, são os do R02 como veio do Revit.

Estudo de caso: `ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02.ifc`
(`modelo.json`) — IFC2X3, exportado pelo Revit 2024 (PTB, 18/11/2026), unidade
**centímetro**, 667 elementos (a separação das uniões está desligada), 499.542 triângulos,
384,26 m de tubo. Mesma estrutura de parâmetros do R01 (609 → 605 diâmetros vindos de
`Tamanho`, 342 de 342 conferem com a geometria).
O **R00** (722 elementos, 507.828 triângulos, 641,10 m de tubo) fica em
`modelo-R00.json`, como referência (para usá-lo: renomear para `modelo.json`).
O **R01** (688 elementos, 382,47 m) foi substituído pelo R02 e só existe no histórico
do git (commit `a7180df` e anteriores, em `modelo.json`).
A diferença de tubo entre o R00 e as revisões seguintes está quase toda no sistema
elétrico DN25 (340,08 m no R00, 74,87 m no R01).
Trocar de revisão: `python preparar_modelo.py <ifc>` e `python build_standalone.py`
(o arquivo único precisa ser regerado, senão o botão de baixar entrega a versão antiga).

## Mais de um modelo no mesmo site

`MODELOS` (em `index.html`) lista o que está publicado: `modelo.json` (piscina, o
estudo de caso) e `modelo-hidro.json` (**HIDRO TIPO 1 E 2**, Revit 2024, IFC2X3, unidade
**metro**). O hidro está hoje na modelagem de **27/11/2026**
(`HIDRO TIPO 1 E 2-MODELAGEM.ifc`, 80,7 MB de IFC → 19,9 MB de JSON): 8.542 elementos no
arquivo, **8.207 publicados** (a rede de incêndio sai, ver abaixo), 4.388.774 triângulos,
4.407,77 m de tubo, 9 pavimentos, 4 sistemas nomeados, DN 13 a 75; a montagem leva ~16 s.
A revisão anterior (`HIDRO TIPO 1 E 2(LUCAS).ifc`, 71,5 MB → 19,3 MB, 5.310 elementos,
2.353.552 triângulos, 3.530,35 m de tubo) só existe no histórico do git.

**Onde está a VRP no `hidro`.** A estação de válvula redutora de pressão aparece em três
cotas (z ≈ 22, 40 e 59 m), sempre no mesmo eixo (x ≈ 3,4; y ≈ −1,5 a −2,7), e cada uma tem
**duas linhas em paralelo** separadas por 40 cm. Por linha: uma VRP
`3 - MITECH-Valvula redutora de pressao flangeada-VRP PREMUIM` (2" nas duas estações de
baixo, 1 1/2" na de cima), um `Y_strainer-Caleffi-577` (2 1/2", 2 1/2" e 1 1/2") e um
`Manômetro de Pressao`; por estação, uma `Valvula Eliminadora de AR 1/2"` logo acima.
Bate com os três detalhes da prancha 35 (`ARTST-UNQ-CMP-EX-0035`, R00 de 10/11/2026).
Duas armadilhas: a modelagem de 27/11/2026 **não traz mais o comentário `VRP - PAV n`**
que a revisão anterior punha no parâmetro Comentários (eram `VRP - PAV 3` e `VRP - PAV 10`,
139 peças), então buscar "VRP" na aba Elementos não acha mais nada — hoje a VRP se acha
pelo nome da família. E os nomes de nível não ajudam a dizer qual é o 3º, o 9º e o 14º
pavimento da prancha: cinco cotas diferentes se chamam `1Pavimento`, então a
correspondência tem de ser feita pela cota.
A página escolhe pelo `?modelo=<chave>` da URL (sem nada, a piscina); também aceita o nome
de um `.json` da própria pasta. O seletor no cabeçalho (`#modeloSel`,
`montarSeletorModelo`) abre o outro modelo **numa aba nova** e deixa a atual como está.
Edições e apontamentos são guardados por modelo (`SUF_MODELO` entra nas chaves; a piscina
mantém as chaves antigas), e a semente de apontamentos só vale para a piscina.
O arquivo único continua sendo o da piscina: `build_standalone.py` apaga o `<select>`, e
sem ele `montarSeletorModelo` sai na primeira linha.

**Correções do projetista (`correcoes`).** A entrada do modelo pode trazer
`trocar` (por GUID: nova `descricao` e novo `dn`, com `dnFonte = 'correcao'`) e `criar`
(desenha a peça que faltou ser modelada, encostada nas portas de um certo DN da peça
indicada). `aplicarCorrecoes(M)` roda em `montar()` logo depois de `buildIfcModel`, e só
quando o modelo é o do site (`modeloDoSite`). As peças criadas são cilindros montados por
`cilindro()` nas posições que `portasDe()` lê do grafo de portas; os buffers
(`positions`, `indices`, `triElem`) são refeitos maiores e a peça ganha `criado: true`.
**É geometria inventada**, não veio do IFC. Na piscina (23/11/2026, sobre os apontamentos
do projetista): saem as 2 buchas 75x50 `2AKpYMvzT3BvWJBXEUP1fS/fU`, os dois tês sem
descrição (`38a4Zab8v5iRZIBSWafNVP`, `0uh82hoVn9RxUDRnHr2yl9`) viram "Tê, DN75mm" e o tê
do ralo lateral recebe 2 buchas 75x60 desenhadas nas bocas de DN60. Fica em 667
elementos e 499.582 triângulos; os 384,26 m de tubo não mudam.

**O mesmo em IFC (`gerar_ifc_corrigido.py`).** As correções que o leitor aplica em
memória também saem como arquivo: o script lê o IFC de `modelo.json` e grava
`ARTST-...-R02-corrigido.ifc` (21,4 MB) retirando as 2 buchas erradas (com as portas e as
relações que só falavam delas), reescrevendo `Tamanho` e `Descrição do Material` dos dois
tês e criando as 2 buchas 75x60 como `IfcFlowFitting` com cilindro extrudado (Ø75 mm,
36 mm) na `IfcAxis2Placement3D` da porta de DN60 — por isso elas caem no mesmo ponto que
o leitor desenha. Armadilhas pagas: as entidades novas vão antes do **último** `ENDSEC`
(o primeiro é o do HEADER); `ids()` enxerga o número da própria linha, então tire o
`#n=` antes de ler os argumentos; e a descrição tem de ir no pset **"Dados de
identidade"**, que é onde `buildIfcModel` procura. Conferido: 667 elementos, 0 conexão
sem descrição, 0 referência a entidade inexistente.

**Peças tiradas de um modelo.** A entrada do modelo pode trazer `fora(e)`, que vira
`window.FILTRO_ELEMENTO` em `iniciar()`; `buildIfcModel` consulta esse filtro **antes**
de guardar a peça, então ela não entra em geometria, tabela nem quantitativo (abrir um
IFC do computador limpa o filtro). No `hidro` sai a **rede de incêndio** a pedido do
projetista (19/11/2026): tudo que casa com `tupy` (tubo de aço K10 e conexões
TupyGrooved) e as caixas `00322800` 2 1/2" coladas nelas. Na modelagem de 27/11/2026 o
modelo vai de 8.542 para **8.207 elementos**, de 4.812.686 para **4.388.774 triângulos**
e de 4.605,79 para **4.407,77 m** de tubo; os **DN 10 e DN 80 somem** da legenda.
Conferido nessa revisão: nenhuma peça que casa com o filtro sobra no modelo publicado, e
o que sai é só rede de incêndio (acoplamentos e cotovelos TupyGrooved, tubo Tupy aço
carbono K10, tês de redução, adaptadores e as caixas `00322800`). Na revisão anterior era
5.310 → 5.150 elementos, 2.353.552 → 2.124.706 triângulos, 3.530,35 → 3.431,80 m, e saía
o DN 89.

## Ralo lateral: curvas trocadas por tê com cap (09/12/2026, revisado no mesmo dia)

O ralo lateral da piscina tem 4 drenos em 2 tubos (os drenos 5 e 6 ficam fora disto). O par
**#28/#29** sai de um **Tê de redução 75×50** com um toco e um **Cap**, tudo em DN75. O par
**#0/#1** saía de duas **curvas de 90° DN60** (guids `…NJD`, `…NJF`), cada uma seguida de
bucha 60×50 e tubo DN50. O projetista pediu que virassem tê com cap, como o outro par.

**Primeira versão (commit `635effc`)**: tê 60×50, toco e cap DN60, tubos DN60 mantidos, com as
2 buchas 75×60 do tê DN75 `…NVP`. **Revisão, por apontamentos do projetista no próprio leitor**
(09/12, nos GUIDs das peças): buchas 75×60 "não precisa mais" (saem), tê "75X50", tubos de
fornecimento `…NHn` e `…NJJ` "75mm", tocos e caps "50mm". O "50mm" contradizia o par de
referência (toco e cap ficam na ponta do corpo, DN75); perguntado, o projetista respondeu
**DN75** (depois de ter marcado "DN50 mesmo", que foi desfeito). O desenho final é, então,
**igual ao par de referência**: tubo DN75 → **Tê de redução 75×50** (derivação DN50 para o
ralo) e, do outro lado do corpo, **toco DN75 de 9,2 cm + Cap DN75**. Sem nenhuma bucha ali.
O tê DN75 `…NVP` liga direto nos dois tubos DN75; o DN60 some do ralo lateral.

**Como funciona.** `gerar_ifc_ralo_lateral.py` parte do IFC **anterior à troca** (o
`modelo.json` do commit `37f172a`: `git show 37f172a:modelo.json > modelo-anterior.json`) e
roda como `python gerar_ifc_ralo_lateral.py saida.ifc modelo-anterior.json`; depois
`python preparar_modelo.py saida.ifc`. O `modelo.json` atual já tem a troca e o script para
com uma mensagem clara se a curva não existe. Ordem histórica: R02 →
`gerar_ifc_corrigido.py` → `gerar_ifc_ralo_lateral.py`.

- Por lado saem: curva DN60, bucha 60×50 e bucha 75×60 (**6 peças a menos, 6 novas**: tê, toco
  e cap por lado). As propriedades das novas são **clonadas** do tê 75×50, do toco e do cap
  do par de referência (`TE_REF`, `TOCO_REF`, `CAP_REF`); só `Nome do sistema` muda
  (`PISCINA - RALO LATERAL 3`, o da curva). As peças novas **reusam os GUIDs da primeira
  versão** (`GUIDS`), para os apontamentos já presos a elas continuarem valendo; os 10 GUIDs
  estão em `APONT_FEITOS` (marcados como concluídos).
- **Tubo de fornecimento** passa de DN60 para DN75: perfil circular novo (raio 3,75) e **cada
  conjunto de propriedades clonado** com `Tamanho Ø75`, diâmetros 7,5/6,66 e `Tamanho total`
  (o tubo tem 12 conjuntos; a relação passa a apontar para a cópia). O tubo DN50 alonga até a
  derivação; as portas das pontas são movidas junto; `Length`/`Comprimento` reescritos.
- **Geometria aproximada** (cilindros: corpo do tê Ø9, derivação Ø6, toco Ø7,5, cap Ø9,2×3,5 cm)
  e cotas do Revit não recalculadas: serve para ver e contar, não veio do projeto.

**Armadilhas pagas.** (1) O Revit **compartilha** propriedades idênticas entre centenas de
conjuntos; só pode sair a que nenhum conjunto vivo cita (a 1ª versão deixou 25 referências
pendentes). (2) O IFC embutido tem fim de linha **`\r\n`**: regex com `$` não casa, e a troca do
conjunto de propriedades do tubo falhou em silêncio (tubo seguia DN60 no leitor) até usar
`(\s*)$`.

**Conferido no leitor:** 667 elementos (−6, +6); 0 curvas DN60; buchas 60×50 7→5; caps 10→12;
os 2 tês leem a bitola `[75,50]`, ficam em `PISCINA - RALO LATERAL`; os 2 tubos de fornecimento
leem **DN75**; cadeia por portas fecha: **tubo DN75 ↔ tê ↔ tubo DN50** e **tê ↔ toco ↔ cap**;
tubo 384,26 → 384,71 m; 0 referência pendente, 0 id repetido, 2 `ENDSEC`.
Os 2 apontamentos "peça não está neste modelo" da semente são as buchas 75×50 de 23/11.

## Prancha de iluminação R03: eletrodutos Z1, Z2 e Z3 (11/12/2026)

A prancha `ARTST-CHI-PIS-EX-0006-LAZ-ILUMINACAO-R03.pdf` (A0, 1:35, "Ajuste de luminárias,
circuitos e passagens", 10/12/2026) traz o que o modelo não tinha: **Z1** (eletroduto flexível PVC
amarelo Ø25, fixo na laje: sobe pelo pilar a partir da CP-Z1 e vai ao controlador), **Z2** (PEAD Ø40,
sob o piso, controlador → CP-Z2) e **Z3** (PEAD Ø25, sob o piso, controlador → CP-Z3), as **3 caixas
de passagem de piso** (CP-Z1 e CP-Z3 12x12, CP-Z2 25x25), o **QDC-PISCINA** e o **controlador LED**
(h = 1,50 m). `gerar_ifc_eletrodutos_z.py` parte do `modelo.json` e grava outro IFC; depois
`python preparar_modelo.py <ifc>`. Ordem: R02 → `gerar_ifc_corrigido.py` →
`gerar_ifc_ralo_lateral.py` → `gerar_ifc_eletrodutos_z.py`. Para com mensagem se a tag 92001 já existe.

**Como a prancha virou coordenada (vale para as próximas pranchas desta obra).** A planta é vetorial
(PDF de cairo): `pdftocairo -svg` e ler os `<path>`. O fundo cinza é a própria hidráulica do modelo: a
caixa envolvente dele mede 2403,2 x 1230,3 pt e, a 1:35 (12,347 mm/pt), dá 29,67 x 15,19 m, **igual à do
`modelo.json`** (mesma escala, sem rotação, y invertido). Transformação: `x_cm = 317,616 + (px − 284,383)
· 1,23472`, `y_cm = 860,957 − (py − 97,367) · 1,23472` (px/py em pt do SVG; aplicar o `transform` de cada
`<path>`). Prova: os eletrodutos amarelos da prancha caem em cima dos DN25 que o modelo já tem. Armadilha:
**o z do IFC é a cota do leitor + 120 cm** (as caixas pedidas em z = −66 saíram em −186); XY não muda.

**O que a prancha não dá (cotas assumidas, a confirmar):** piso da casa de máquinas z = −95 cm (topo da
laje do modelo); Z2/Z3 no meio dessa laje (−102,5); laje do teto onde corre o Z1 em +247 cm (com isso o Z1
mede 15,7 m; a prancha lista 16 m); quadros com base a 1,50 m, 45 cm de altura e a profundidade da
planta; caixas centradas em z = −60 (a altura dos eletrodutos dos refletores que chegam nelas);
diâmetro interno do flexível = 85% do externo. Raios de curva desprezados (cada trecho vai de canto a
canto) e sem portas. Resultado: 16 trechos de eletroduto (`IfcFlowSegment`, tags 92001-92024, **um
elemento por trecho reto**, porque o comprimento do leitor vem do primeiro sólido), 3 caixas e 2
quadros (`IfcDistributionElement`, categoria "Elemento de instalação"), todos no sistema `PISCINA -
ELÉTRICA` e no pavimento `Base da Piscina`. Z1 15,7 m, Z2 17,4 m, Z3 17,0 m: o DN 40 passa a existir.

**A R03 substitui o desenho antigo da elétrica (11/12/2026).** O projetista esclareceu que o desenho
original tinha problemas de elétrica e de luminária e que a R03 foi enviada para corrigi-los.
`gerar_ifc_eletrica_r03.py` (roda sobre o `modelo.json` já com Z1/Z2/Z3; para com mensagem se a
tag 93001 já existe) **tira** 76 peças do sistema `PISCINA - ELÉTRICA` (14 refletores RGB 18W e os
eletrodutos e curvas DN25 deles) e o **Smartpool antigo** (`3yD0PfY5b6sfvdbwlkeSWP`, a 1,2 m do
controlador desenhado na R03, que é a peça 92112), e **desenha**: 9 refletores, 21 trechos de tubo
Ø25 PVC marrom soldável (43,9 m) e 12 curvas de 90°. Com o 9W da piscina pequena (que a R03 não
mexe, assim como tubos e curvas dela) são os **10 refletores da prancha**. Circuitos: Z1 2 refletores
(x 1408 e 1708) → CP-Z1; Z2-A 2 (x 2150 e 2370) → CP-Z2; Z2-B 3 (x 2886 no fundo; x 3063 na parede
leste, 2) → CP-Z2; Z3 2 (x 2868 e 3058) → CP-Z3. Os eixos vêm dos contornos amarelos da prancha
(2,5 cm de largura; o eixo é o meio) e vão do bocal do refletor até a face da caixa. Tags 93001+
(tubos), 93101+ (curvas), 93201+ (refletores); propriedades **clonadas** do tubo `28rISPY…AEXW`, da
curva `28rISPY…AEdC` e do refletor `3Sj1VQy…xQoM` antes de eles saírem.
- Cada refletor leva a porta na ponta (a 223,54 cm acima da origem dele, como os antigos) e a
  cadeia refletor ↔ tubo ↔ curva ↔ tubo fecha por portas. A ponta junto à caixa CP fica sem
  ligação: as caixas não têm portas. Cotas assumidas: eixos e bocais a z = −60; curva = dois
  braços retos de 6 cm (geometria aproximada, não veio do projeto).
- A prancha lista 21 curvas 90° e 60 m (10 barras) de tubo; o desenho tem 12 + 2 curvas e ~47 m
  contando a piscina pequena. A diferença é provavelmente curva extra no pé de cada refletor e
  sobra de barra: **a confirmar com o projetista**.
- Os 4 apontamentos da semente sobre "eletroduto DN25: trecho interrompido / pontas soltas" e os
  que existissem nas outras 76 peças entram em `APONT_FEITOS` (versão `eletrica-r03-2026-12-11`).
- Ordem completa: R02 → `gerar_ifc_corrigido.py` → `gerar_ifc_ralo_lateral.py` →
  `gerar_ifc_eletrodutos_z.py` → `gerar_ifc_eletrica_r03.py`.

## Ajustes de especificação da R03 (12/12/2026)

`gerar_ifc_ajustes_r03.py` (roda sobre o `modelo.json` depois de `gerar_ifc_eletrica_r03.py`; para
com mensagem se `Cabos (prancha R03)` já existe) só mexe em **propriedades e nomes**, não em geometria:
- **Refletores** (os 9 novos + o da piscina pequena): "RGB 18W"/"RGB 9W" → **RGB 10W**, 12 V, 4 fios
  (branco = comum; vermelho, verde, azul), para 25 mm, cabo original de 10 m. Nome, `Reference`,
  `Família e tipo`, `Tipo` e `Descrição do Material` reescritos (conjuntos **clonados**, o Revit
  compartilha propriedades); conjunto novo **"Elétrica (prancha R03)"** com Potência, Tensão, Fios,
  Cabo original e Circuito. **Cabo de 20 m: o refletor do eletroduto maior do Z2** (tag 93207, o da
  parede leste em y ≈ 288; informado pelo projetista), os demais 10 m.
- **Circuitos do Z2 como na prancha:** Z2-A com 3 refletores (x 2150, 2370 e 2886), Z2-B com 2 (parede
  leste). O 2886 estava rotulado Z2-B antes; a geometria não mudou.
- **Cabos** (conjunto "Cabos (prancha R03)"): cada trecho Z1/Z2/Z3 leva `PP 4x2,5mm² - 0,6/1kV`,
  nº de cabos (Z2 leva 2) e comprimento (trecho × nº). Soma 67,4 m (Z1 15,7 · Z2 34,7 · Z3 17,0); a
  prancha lista 76 m, a diferença é folga. Os 21 tubos Ø25 dos ramais levam o cabo original do
  refletor (10 m ou 20 m). **O cabo não é desenhado em 3D** (corre dentro do eletroduto) e ainda
  **não entra no quantitativo/Excel**, só no painel da peça.
- **Controladores:** peça 92112 = Smartpool Tholz + fonte **150 W** (piscina), 220 V, disjuntor 10A +
  DR 30mA, h = 1,50 m, local coberto e ventilado; Smartpool `1JJGglVi17EPjWQsYG1_TG` da piscina
  pequena = fonte **20 W** (espelho). QDC 92111 e caixas CP (92101–92103) levam proteção e "emendas
  somente nas caixas, kit estanque IP68".
- Armadilha paga: apóstrofo em texto de IFC precisa ser dobrado (`''`); `d'água` quebrou a linha e o
  leitor ficou sem a descrição (`esc()` agora dobra).
- Ordem completa: R02 → corrigido → ralo lateral → eletrodutos Z → eletrica R03 → ajustes R03.

## Cabos no levantamento quantitativo (15/12/2026)

`cabosDoModelo()` (em `index.html`) lê as propriedades que `gerar_ifc_ajustes_r03.py` grava
(`Cabos (prancha R03)` nos trechos Z1/Z2/Z3 e `Elétrica (prancha R03)` nos refletores) e agrupa só o que
está **visível**. Aparece como tabela **"Cabos elétricos"** no fim da aba Resumo (linha clicável: destaca as
peças) e como aba **"Cabos"** no Excel (só quando o modelo traz cabos). Dois subtotais, sem total geral
(cabo principal e cabo do refletor são coisas diferentes): **cabo principal PP 4x2,5mm² 67,44 m**
(Z1 15,68 · Z2 34,71 com 2 cabos · Z3 17,05) e **cabos originais dos refletores 110 m** (9 × 10 m e 1 × 20 m). Desde 15/12/2026 essas linhas dizem
"Refletor LED RGB 10W 12V p/ 25mm + cabo de 10 m (vêm juntos, mesmo item)" e o subtotal "refletores com cabo
incluso": o refletor vem de fábrica com o cabo, é um insumo só (pedido do projetista). Coluna "Item".
**Medido no modelo, sem folga** (escolha do projetista; a prancha lista 76 m). Os cabos **não entram** nos
metros de tubo. Piscina: continua 653 elementos e 406,83 m de tubo.

## Cotas da R03 como parâmetro (15/12/2026)

`gerar_ifc_cotas_r03.py` reposiciona Z1/Z2/Z3, as caixas CP e os quadros a partir das constantes de altura
(`COTAS`), recalculando posição, direção, `Length`/`Comprimento` e o comprimento de cabo de cada trecho. Primeira
cota real: **pé-direito de 2,80 m** (teto = piso + 280 = +185 cm no leitor): Z1 de 15,67 para **14,43 m**.

## Disjuntor e DR separados do controlador (15/12/2026)

A descrição do controlador 92112 dizia "220V - disj. 10A + DR 30mA" e no quantitativo parecia uma peça só. A
pedido do projetista, `gerar_ifc_protecao_r03.py` (para se a tag 92121 já existe) deixa o controlador só como
"Controlador Smartpool Tholz + fonte 150 W (piscina), 220 V, h = 1,50 m" e cria **duas peças próprias dentro do
QDC-PISCINA**: **Disjuntor 10A** (tag 92121) e **DR 30mA** (92122), `IfcDistributionElement` ("Elemento de
instalação"), família "Dispositivo de proteção", sistema `PISCINA - ELÉTRICA`. A prancha não dá polos nem
medidas: assumidos disjuntor monopolar e DR bipolar em módulos DIN (1,8 e 3,6 × 9 × 7 cm), no meio do QDC
(ficam escondidos dentro dele no 3D). Piscina: **655 elementos**. Ordem: ... → ajustes R03 → cotas → proteção.

## Abas do site: sem "Peças", Elementos igual ao Excel (15/12/2026)

A pedido do projetista saíram as abas **"Peças e dispositivos"** e **"Peças e dispositivos por sistema"**
(`renderPecas`/`renderPecasSistema` foram apagadas; `mostrarPane` cai no Resumo se a aba guardada não existe
mais). O quantitativo do site passa a ser a aba **Elementos**, com **as mesmas colunas A–K do Excel**: Família
(nome curto), Tipo, Família:Tipo, Sistema, DN, Bitola, Comprimento, **Chave (com sistema)**, **Chave (sem
sistema)**, Ângulo, e o ID no Revit no fim. `nomeCurto`, `angTxt`, `chaveSem` e `chaveCom` saíram de dentro de
`exportarQuantitativoXlsx` e viraram globais, então o site e o Excel montam o texto da chave com o mesmo
código. A busca também procura na chave. Resumo, Tubos por sistema, Apontamentos e Conjuntos continuam. As
tabelas de peças agrupadas seguem no Excel (abas RESUMO - POR ELEMENTO e POR SISTEMA).

## Só a aba Elementos no quantitativo; ângulo pelas portas (15/12/2026)

- Saíram também **Resumo** e **Tubos por sistema** (`renderResumo`/`renderSistemas` apagadas). Abas: **Elementos**,
  Apontamentos, Conjuntos; Elementos abre por padrão (`S.pane = 'elementos'`, e aba guardada que não existe mais
  cai nela). A tabela **"Cabos elétricos"** foi para baixo da tabela de elementos (`renderCabos`, que preserva
  `tabelaAtual`: o "Copiar tabela" continua levando a de elementos). Metros por DN e por sistema ficam no Excel.
- **Coluna Ângulo** na aba Elementos, logo depois da Bitola (no Excel segue em J/K; no site foi puxada para a frente porque as chaves longas a empurravam para fora da tela). **`anguloPelasPortas(M)`** (em `montar`) completa o ângulo
  de joelho/curva **sem** `Cotas.Ângulo`: ângulo entre os eixos das 2 portas, **sem sinal** (`acos |d1·d2|`) —
  com sinal metade dos 45° saía 135°, porque cada família aponta a porta para dentro ou para fora. Conferido na
  piscina contra o parâmetro: 154/154. Porta paralela (< 10°) fica sem ângulo. No HIDRO 20 E 21: 136 → **460**
  com ângulo (398 de 90°, 62 de 45°); sem ângulo ficam 442 **tubos** cujo tipo se chama "PEX Curvas"/"PEX
  Joelho" (são tubo, não conexão), 52 "Curva de transposição" (bocas paralelas, não há um ângulo) e 22
  "ZNãoUsarJoelho". O painel avisa "(pela direção das portas)" quando o ângulo veio daí.

## Eletrodutos fechados com o quantitativo da prancha (15/12/2026)

O projetista pediu para **chegar no quantitativo da prancha esticando as verticais** dos eletrodutos que levam o
cabo PP 4x2,5mm². Com as cotas informadas (pé-direito 2,80 m, Z2/Z3 a 0,50 m) dava Z1 14,43 / Z2 18,20 / Z3
17,90 m. Agora `COTAS` em `gerar_ifc_cotas_r03.py` traz valores calculados para dar **exatamente Z1 16,00 m,
Z2 20,00 m e Z3 20,00 m**, e o cabo principal fecha em **76,00 m** (16 + 2×20 + 20), como a prancha:
- **Z1 corre a 3,58 m do piso** (teto = +263,3 cm no leitor), em vez dos 2,80 m informados;
- **Z2 a 1,40 m** de profundidade (−234,8) e **Z3 a 1,55 m** (−250,0), em vez de 0,50 m. Por isso a
  profundidade passou a ser por circuito (`sob_piso_z2`, `sob_piso_z3`; a chave `sob_piso` saiu).
**O 3D deixou de respeitar as duas cotas informadas, por decisão do projetista** (oferecida a alternativa de
deixar a geometria e lançar a diferença como sobra no QDC; ele escolheu esticar). Tubo da piscina: 412,76 m.
O comprimento de cabo agora é gravado com 3 casas (com 2, a soma por trecho dava 40,01 e 20,01).

## Refletor + cabo como um insumo só nas peças (15/12/2026)

`gerar_ifc_refletor_cabo_r03.py` (para se "(mesmo item)" já existe) reescreve o Name e o **ObjectType** dos 10
refletores (de onde o leitor tira família e tipo) e as propriedades "Família e tipo" e "Descrição do Material":
família **"Refletor LED RGB 10W 12V p/ 25mm + cabo de 10 m (mesmo item)"** (20 m no 93207), tipo "RGB 10W". Com o
cabo na família, a chave do Excel e a aba Elementos separam o refletor de 10 m do de 20 m (RESUMO - POR ELEMENTO:
duas linhas). Ordem completa: ... → ajustes R03 → cotas → proteção → refletor+cabo.

## Resumos do Excel dentro do site (15/12/2026)

Abas **"Resumo por elemento"** e **"Resumo por sistema"** (`renderResumoChave(pane, chaveSem|chaveCom)`), logo
depois de Elementos: as mesmas tabelas das abas RESUMO - POR ELEMENTO e RESUMO - POR SISTEMA do Excel (mesma
chave, mesma ordem pt-BR, contagem e metros só de lineares), mas **só do que está visível** e com linha clicável.
Conferido contra o Excel exportado da piscina: 45 e 90 linhas, 0 diferença de nome ou contagem; total 655 peças,
412,76 m. Abas hoje: Elementos, Resumo por elemento, Resumo por sistema, Apontamentos, Conjuntos.

## Colchetes eram nomes de coluna; largura de coluna ajustável (15/12/2026)

O projetista explicou que o texto `[Família]: … - [Bitola]: : … - [Sistema]: …` da planilha dele **só ensinava quais
colunas ele queria**. Então as "chaves" saíram de tudo (`chaveSem`/`chaveCom` apagadas):
- **Resumos (site e Excel)** agora são colunas: **Família | Ângulo | Bitola (mm) | [Sistema] | Contagem |
  Comprimento (m)**, montados por `agruparResumo(els, comSistema)` (ordem família, ângulo, bitola, sistema, com
  números em ordem numérica). No Excel a contagem e o comprimento são `SUMPRODUCT` com critério em
  Elementos!A (família), I (ângulo em texto), F (bitola) e D (sistema).
- **Elementos (Excel)** perdeu as colunas H/I de chave: agora A Família, B Tipo, C Família:Tipo, D Sistema, E DN,
  F Bitola, G Comprimento, **H Ângulo (°), I Ângulo (texto)**, J Nº, K GUID, **L Categoria** (o Resumo conta por L)…
- **Elementos (site)** sem as duas colunas de chave (a busca procura no nome curto).
- Conferido: Excel da piscina recalculado no LibreOffice, 0 diferença (fora a vírgula do 59,9º, já conhecida).
- **Largura das colunas**: em toda tabela do site, arrastar a borda direita do cabeçalho alarga/estreita
  (`aplicarLargura`; texto cortado com reticências e inteiro no title); duplo clique volta ao automático.
  Guardado por tabela em `localStorage['leitor-ifc-larguras']` (`opts.chave` de `tabela()`, ou os títulos).
  A alça fica **dentro** do `th` (`right:0`): com `right:-4px` o cabeçalho vizinho cobria metade dela.
  Desde 15/12/2026 as tabelas têm **bordas verticais entre as colunas** (mais fortes no cabeçalho) e a alça
  mostra um traço fixo de 2 px (`.redim::after`, azul ao passar o mouse), para o projetista achar onde pegar.
  **A última coluna não mudava** (a tabela tem `width:100%` e a última coluna engolia a sobra): com qualquer
  coluna em largura manual a tabela passa a `width:auto` (`ajustarLarguraTabela`).

## Tabela de cabos só com o cabo principal (15/12/2026)

As linhas "Refletor ... + cabo de 10/20 m" da tabela de cabos (site e aba Cabos do Excel) **saíram**: eram
redundantes, porque o refletor já aparece como peça "refletor + cabo (mesmo item)" nas outras abas. A tabela traz
só o cabo PP 4x2,5mm² por circuito e "Total - cabo principal" (76,00 m). `cabosDoModelo` não lê mais o
"Cabo original do refletor" (a propriedade continua no IFC e no painel da peça).

## Só "Família:Tipo" para identificar a peça (15/12/2026)

Nas três abas (Elementos, Resumo por elemento, Resumo por sistema) e no Excel, a peça passa a ser identificada **só
por `Família:Tipo`** (`famTipo(e)`, o ObjectType do Revit): saíram as colunas "Família" (nome curto) e "Tipo".
`agruparResumo` agrupa por Família:Tipo + Ângulo + Bitola (+ Sistema), o que separa tipos que antes se juntavam
(ex.: Bomba Veico PRO 1,75 CV × 1/3 CV): Resumo por elemento 45 → **52** linhas, por sistema 90 → **95**.
- **Excel, aba Elementos**: A Família:Tipo, B Sistema, C DN, D Bitola, E Comprimento, F Ângulo (°), G Ângulo
  (texto), H Nº, I GUID, **J Categoria**, K Descrição... Fórmulas: Resumo usa C (DN), E (comprimento) e J
  (categoria); os RESUMOs usam A, G, D, B e E. Recalculado no LibreOffice: 0 diferença (fora a vírgula do 59,9º).
- `nomeCurto` só sobrevive dentro de `angTxt` (para saber se é joelho/curva).

## Nome editado é adotado no lugar (15/12/2026)

A pedido do projetista, o nome editado à mão **substitui** o Família:Tipo em tudo: `famTipo(e)` devolve `e.nomeEd`
quando existe (o original fica em `famTipoIfc(e)`). Vale para o cartão "Tipo" do painel (a nota "nome editado: …"
saiu), as abas Elementos e Resumos, o Excel (Família:Tipo e agrupamento) e `rotuloPeca` (Apontamentos), que
também passa a devolver só o nome editado. "Voltar ao do IFC" (`{ nome: null }`) devolve o Família:Tipo original.
`anguloPelasPortas` e `nomeCurto` usam `famTipoIfc` (o nome do Revit, que é o que diz se é joelho). O Excel
mantém a coluna "Nome editado" como registro. Isto **reverte** a decisão de 01/12/2026 de não mostrar o apelido
sob o rótulo "Tipo".

## Família:Tipo sem repetição (15/12/2026)

`famTipo(e)` não devolve mais o ObjectType cru: passa por **`nomeLimpo(familia, tipo)`** (o cru fica em
`famTipoIfc`). Regras, em ordem: `limparFamilia` ("_" → " - ", "45°_90°" → "45°/90°", "Familia " sai do começo;
só na família **AmancoWavin_ConexõesdeTubos_** o CamelCase ganha espaços e "de"/"com" grudados se separam — em
"AstralPool"/"DocolBase" o CamelCase é marca e fica); família genérica ("Tipos de tubos") → só o tipo; tipo
genérico ("Standard", "var.", "ERROR_LOAD TYPE CATALOG") → só a família; tipo igual/contido na família → só a
família; família contida no tipo → só o tipo; fim da família = começo do tipo → emenda ("Bomba Veico PRO:Veico PRO
1,75 CV" → "Bomba Veico PRO 1,75 CV"); 2+ palavras iniciais iguais → sobra entre parênteses ("Dreno de fundo 10-50
- SODRAMAR (fundo/parede)"); senão "família: tipo". Comparação sem acento e sem caixa. Vale em todo lugar que usa
`famTipo` (cartão, abas, resumos, Excel). Conferido com as 91 combinações da piscina e do HIDRO 20 E 21; Excel
recalculado no LibreOffice sem diferença.

## Cabos modelados dentro dos eletrodutos (15/12/2026)

`gerar_ifc_cabos_r03.py` (para se a tag 94001 já existe) desenha o **cabo PP 4x2,5mm² 0,6/1kV** dentro de cada
trecho de Z1/Z2/Z3: cilindro **Ø11 mm (assumido; a prancha não dá)** no eixo do eletroduto, mesmo comprimento; o Z2
leva **dois** (Z2-A e Z2-B, ±0,6 cm do eixo). **21 trechos, 76,00 m** (Z1 16 · Z2-A 20 · Z2-B 20 · Z3 20).
- **IFC2X3 não tem IfcCableSegment**: o cabo é `IfcFlowSegment` com tipo **`IfcCableSegmentType` (.CABLESEGMENT.)**
  por `IfcRelDefinesByType`. `ifc-build.js` põe na categoria **"Cabo"** quando `tipoIfc === 'IFCCABLESEGMENTTYPE'`
  e **não tira DN do perfil** do cabo. Tags: eletroduto + 2000 (92001 → 94001); 2º cabo do Z2 = + 2500.
- No site: `temComprimento(e)` (tubo/eletroduto **ou cabo**) dá o comprimento na aba Elementos, nos resumos e no
  Excel; `ehLinear` continua só tubo/eletroduto/duto, então **os metros de tubo não mudam (412,76 m)**. Bitola do cabo
  = propriedade "Seção" ("4x2,5mm²"). `cabosDoModelo` agora soma as **peças** "Cabo" por circuito (Z1, Z2-A, Z2-B,
  Z3). O total do RESUMO no Excel passou a ser a soma da coluna (tubo + cabo), igual à fórmula.
- `gerar_ifc_cotas_r03.py` move os cabos junto (com as cotas atuais reproduz o arquivo sem diferença).
- **Sem "Descrição do Material" nos cabos** (15/12/2026): o texto "circuito Z1, dentro do eletroduto 92004" aparecia
  em outros programas e separava cabos iguais. O circuito fica só em "Elétrica (prancha R03)". O script aceita o
  modelo de origem como 2º argumento; foi regerado a partir de `git show 3ab26fd^:modelo.json` (antes dos cabos).
- Piscina: **674 elementos** publicados (676 no IFC: as 2 lajes saem pelo `fora`), 493.520 triângulos.
  O IFC entregue `…-R02-atualizado-2026-12-15.ifc` foi regerado com os cabos e sem as lajes; conferido no leitor
  igual ao site. Ordem completa: … → proteção → refletor+cabo → **cabos** (→ cotas, se mudar alguma).

## Sem tabela de cabos (15/12/2026)

A tabela **"Cabos elétricos"** (fim da aba Elementos) e a aba **"Cabos"** do Excel **saíram** a pedido do projetista: com o
cabo modelado (categoria "Cabo"), ele já aparece nas abas Elementos e Resumos e nos RESUMOs do Excel. `cabosDoModelo`,
`renderCabos` e `numBR` foram apagadas. O Excel volta a ter 4 abas: Resumo, RESUMO - POR ELEMENTO, RESUMO - POR
SISTEMA, Elementos. As propriedades "Cabos (prancha R03)" dos eletrodutos continuam no IFC (só informativas).

## Nome gravado no IFC (15/12/2026)

`renomear_peca_ifc.py <tag> "<Família>" "<Tipo>"` grava Name e ObjectType de uma peça no arquivo (o nome editado no
site fica só no navegador/sincronização). Controlador 92112: "Quadro elétrico:CONTROLADOR LED" →
**"Controlador LED + Transformador 150W:Padrão"** (tipo "Padrão" é genérico: o leitor mostra só a família). A
descrição da prancha (Smartpool Tholz + fonte 150 W, 220 V, h = 1,50 m) ficou. Ordem: … → cabos → renomear.

## Nomes do projetista na piscina (17/12/2026)

O projetista tratou os nomes na aba "RESUMO - POR ELEMENTO" do `QUANTITATIVO - PISCINA - STAY - R02.xlsx` (exportado
do leitor). `nomes-piscina-2026-12-17.json` é o mapa **GUID → nome** (257 peças) e `renomear_pecas_lote.py` grava no
IFC (Name e ObjectType): "X: Y" vira família X + tipo Y; "X" vira família X + tipo "Padrão" (genérico), então o leitor
mostra **exatamente** o nome dele. Regras tiradas da planilha: Curva/Joelho "45°/90°" viram "Curva 90°", "Joelho 90°"
ou "Joelho 45°" pelo ângulo (o joelho de **59,9° entrou como "Joelho 45°"**, como na planilha); "Tê e Tê de Redução"
vira "Tê" ou "Tê de Reducão" (bitola com ×); retorno Aquecido/Filtrado/metálico → "Dispositivo de retorno 50mm -
(INOX 316)" (15); CP-Z1/CP-Z3 → "Caixa de passagem de piso: ABS - 12x12cm"; cabo → "Cabo Multipolar - EPR 0,6/1kV -
4x2,5mm²"; Smartpool da piscina pequena → "Controlador LED + fonte 25W" (era edição dele no site; a prancha diz fonte
20 W). Espaço duplo do "Bomba -  Veico" foi normalizado. Os **cabos tinham GUID novo** (regerados depois da exportação
dele): foram ligados pela tag. Não estavam na planilha e ficaram como estavam: QDC, disjuntor, DR e UVC. O dreno de
fundo segue em 2 linhas (4 com DN 50 e 2 sem DN: não se inventa diâmetro). Conferido no leitor: 257/257 nomes iguais
ao pedido, resumo por elemento igual à planilha dele. **Edições de nome no navegador dele continuam valendo por cima**.

## Parâmetros do IFC editáveis no leitor (17/12/2026)

A pedido do projetista, **todo parâmetro do painel da peça é editável**: cada valor em "Propriedades do IFC" e as
linhas Marca, Comentários, Nome do sistema, Material do sistema e Descrição ganham um **lápis** (`linhaPropEditavel`;
Enter grava, Esc desiste, "Voltar ao do IFC" desfaz; parâmetro editado leva ✎ no rótulo). **"+ Novo parâmetro"**
(`novoParametro`) cria um parâmetro num conjunto existente ou novo; com **várias peças** selecionadas o mesmo bloco
aparece no editor do conjunto e aplica a todas.
- Guardado como as outras edições: `edicoes[guid].props = { "Conjunto\u001fParâmetro": valor }` (sincroniza pelo
  Supabase e vai no "Exportar meus dados"). O valor do IFC fica em `e.orig.props` (`undefined` = criado aqui).
  `aplicarEdicaoProps` recalcula marca, comentários, descrição, nome e material do sistema, então Excel e tabelas
  acompanham. Não mexe no diâmetro: o "Tamanho" editado não muda o DN (para isso há o campo Diâmetro).
- **"Baixar IFC com edições"** (`#ifcBtn`, `exportarIfcEditado`): grava no arquivo os parâmetros e os nomes
  editados (nome como `renomear_pecas_lote.py`: Name e ObjectType; "X: Y" = família/tipo, "X" = tipo "Padrão").
  **Sistema e diâmetro editados não vão** para o IFC. Como o Revit compartilha propriedades e conjuntos, nada
  existente é alterado: a peça ganha propriedades novas e um `IfcPropertySet` novo (cópia com a troca) e sai da
  relação antiga (se era a única, a relação aponta para o conjunto novo). O tipo do valor é mantido
  (IFCLENGTHMEASURE continua número). Parte do texto do IFC guardado em `S.textoIfc` (em `montar`); o arquivo leva
  o IFC inteiro, **com as 2 lajes** que o `fora` da piscina esconde.
- Conferido no Chromium: edição pelo lápis, parâmetro novo, 3 tubos de uma vez, F5; IFC baixado com 0 id repetido,
  0 referência pendente, 2 ENDSEC; reaberto num navegador limpo, mostra os valores editados.
- **`origem` do `modelo.json`** estava "nomes.ifc" (nome temporário dos scripts), e por isso o Excel baixado saía
  "nomes…xlsx". Corrigido para `ARTST-CHI-PIS-EX-0001-MOD-PISCINA_COMPLETA-R02.ifc`; `preparar_modelo.py` usa esse
  nome por padrão quando o arquivo não começa com "ARTST" (ou aceita o nome como 2º argumento).

## IFC alinhado com o site de Quantitativos (17/12/2026)

O site de Quantitativos da Unique leu **667** das 674 peças do IFC entregue. Causa, achada aplicando as regras do
documento do site (`conferir_quantitativos.py`, que reproduz as regras do documento, não o código do site):
as **7 peças desenhadas pelos scripts da R03** (caixas CP 92101–92103, QDC 92111, controlador 92112, disjuntor
92121, DR 92122) eram `IfcDistributionElement`, classe que o site ignora. `alinhar_quantitativos.py`:
- passa as 7 para **`IfcFlowTerminal`** (mesmos 8 atributos em IFC2X3; é a classe do controlador da piscina pequena e
  das caixas sifonadas). No site viram "Terminal", que não exige diâmetro (registro/conexão sem DN dariam alerta);
  no leitor a categoria passa de "Elemento de instalação" a "Dispositivo terminal";
- grava **"Descrição do Material"** (o nome no site) nas **100** peças que não tinham e cujo nome no site seria
  outro ("Bomba - Veico PRO 1,75 CV:Padrão", "Torneira:1/2\"", os 21 cabos...): o texto é o nome que o leitor mostra
  (`descricoes-quantitativos-2026-12-17.json`, GUID → nome). Tubos e eletrodutos já saíam iguais e ficaram sem.
  Conjunto "Dados de identidade" novo por peça (cópia + propriedade), nada existente alterado.
- Resultado no IFC entregue: **674 lidos, 0 fora**, 0 sem diâmetro; leitor igual (674, 412,76 m, resumo igual).
- **Divergências que ficaram:** (1) ~~descrição do Revit no site~~ resolvida no mesmo dia (seção seguinte); (2) as 7 peças da R03 aparecem no site com a descrição longa ("Quadro de distribuição da
  piscina (QDC-PISCINA), instalado a h = 1,50 m"); (3) controlador da piscina pequena: nome "fonte 25W", descrição
  "fonte 20 W"; (4) os 21 cabos são IfcFlowSegment, o site os lê como **Tubo ø2,5** (76 m entram em "metros por tipo
  de tubo", numa linha própria); (5) filtros, trocador, gerador e dosador de cloro e UVC vêm do Revit como
  IfcFlowTerminal: o site os põe em Terminal (D), não em Equipamento (E); (6) 2 torneiras e o controlador da
  piscina pequena sem IfcSystem → "(sem sistema)".
- Ordem completa: … → cabos → renomear → nomes do projetista → **alinhar_quantitativos** (depois `recortar_ifc.py`
  sem as 2 lajes para o IFC entregue).

## Nomes do projetista no site de Quantitativos; peças que não se compram (17/12/2026)

- **"Use os meus nomes"**: a "Descrição do Material" (o nome no site de Quantitativos) passou a ser o nome do leitor em
  **todas** as peças, inclusive as conexões que tinham a descrição do Revit ("Joelho 90°, DN50mm, PVC Marrom Soldável,
  conforme NBR 5648" → "PVC Marrom Soldável - Joelho 90°"; 245 peças). O site segue achando o DN pelo "Tamanho"
  (0 sem diâmetro). No leitor a coluna/linha "Descrição" mostra o mesmo nome. `descricoes-quantitativos-2026-12-17.json`
  tem agora as 674 peças; o script troca só onde difere e pode rodar de novo sobre a própria saída sem mudar nada.
- Nome novo do projetista (edição no leitor, 10:40): "Dispositivo de nível 50mm - (INOX 316)", gravado no IFC. As 3
  edições antigas "PVC Marrom Soldável_Joelho 45°_90°:Joelho" que seguem na nuvem **não** foram gravadas (são as que
  deviam ser desfeitas; continuam por cima no navegador dele).
- **Fora do quantitativo** (não se compram): **QDC-PISCINA, Disjuntor 10A, DR 30mA e UVC Astralpool UCV-75**. Ficam
  no 3D. No IFC: classe `IfcDistributionElement` (o site ignora; o UVC era IfcFlowTerminal, e "uvc" no nome só pesa
  em proxy) e conjunto **"Quantitativo" › "Entra no quantitativo" = "Não"**. No leitor, `semQuantitativo(e)` lê
  esse parâmetro e `noQuantitativo(e)` substitui `elementoVisivel` na aba Elementos, nos resumos e no Excel; o HUD e
  o 3D continuam contando 674. O parâmetro pode ser posto em qualquer peça pelo lápis do painel (no leitor vale na
  hora; para o site, a classe só muda pelo script, `TAGS_SEM_QUANT`). O piso de concreto já saía pelo `fora`.
- Resultado: leitor 674 no 3D / **670** nas tabelas e no Excel (45 linhas no Resumo por elemento); site, pelas regras:
  **670 lidos**, 4 fora (as 4 acima), 0 sem diâmetro.

## Pendências com o projetista (COBRAR a cada sessão)

- **Cotas de altura da R03** (o Lucas pediu para ser cobrado; vai passando uma a uma). **Já informadas:** pé-direito
  da casa de máquinas **2,80 m** (laje do teto a +185 cm no leitor; Z1 = 14,43 m, a prancha lista 16 m) e
  **profundidade do Z2/Z3 = 0,50 m** abaixo do piso (eixo a −145 cm; Z2 18,20 m, Z3 17,90 m; a prancha lista 20 m;
  obs.: fica abaixo dos 15 cm da laje do modelo, a −110 cm).
  **Ainda assumidas:** piso da casa de máquinas −95 cm, quadro e controlador com
  base a 1,50 m e 45 cm de altura, caixas CP e eixos dos refletores a −60. **Pedir as que faltam.**
  Para aplicar uma cota nova: `python gerar_ifc_cotas_r03.py saida.ifc teto=185 sob_piso=-110 ...` (chaves
  `piso`, `sob_piso`, `teto`, `caixa`, `quadro_base`, `quadro_alt`; cm, cota do leitor) e `preparar_modelo.py`.
  Rodar de novo com outros valores é seguro (com as cotas antigas reproduz o modelo sem diferença). Obs.:
  `caixa` mexe nas caixas CP e nos Z, **não** nos ramais/refletores (z = −60 em `gerar_ifc_eletrica_r03.py`).
- A prancha lista 21 curvas, 60 m de tubo Ø25 e Z1/Z2/Z3 de 16/20/20 m; o modelo tem 14 curvas, ~47 m
  e 15,7/17,4/17,0 m. Confirmar se a diferença é folga.
- Polos do disjuntor 10A e do DR 30mA (assumidos 1P e 2P).

## O problema que originou o projeto

No R00 o Revit exportou `Pset_FlowSegmentPipeSegment` contendo **apenas `Length`**:
não existia `NominalDiameter` em lugar nenhum. O leitor reconstrói o diâmetro a
partir do próprio arquivo (geometria e portas). O **R01** já traz os parâmetros do
Revit em conjuntos próprios (`Mecânica`, `Cotas`, `Dados de identidade`, `Outros`,
`Resultados da análise`...), e o leitor os usa antes da reconstrução, que ficou
como reserva e como conferência.

## Arquitetura

Três camadas, carregadas como scripts clássicos (sem módulos), nesta ordem:

1. **`ifc-core.js`** — parser STEP genérico + geometria.
   - `IfcModel`: tokeniza o arquivo (máquina de estados sobre `charCodeAt`,
     respeitando aspas e `''`), monta `id -> {tipo, params crus}` e só analisa os
     parâmetros sob demanda (`args(id)`, com cache). 382 mil entidades em ~470 ms.
   - Decodifica `\X\xx`, `\X2\...\X0\` e `\S\x` (acentos do português).
   - Índices de relacionamento: psets, tipo, grupos, pavimento, material,
     portas (`IfcRelConnectsPorts`), estilos.
   - `GeometryReader`: cadeia de `IfcLocalPlacement`, `IfcExtrudedAreaSolid`
     (perfis círculo, círculo vazado, retângulo, arbitrário com
     `IfcCompositeCurve`/`IfcTrimmedCurve`), `IfcFacetedBrep`,
     `IfcFaceBasedSurfaceModel`, `IfcMappedItem`. Converte tudo para metros
     pela `IfcSIUnit`.

2. **`ifc-build.js`** — camada de engenharia civil.
   - `buildIfcModel(texto, onProgress)` → assíncrona, cede o controle entre
     fases para a barra de progresso funcionar.
   - Para cada elemento extrai: categoria (em português), família, tipo,
     sistema, pavimento, material, fabricante, todos os psets, caixa
     envolvente (`e.min` / `e.max`) e a faixa de vértices/índices na
     geometria unificada.
   - `quantitativos(model, filtro)` → metros por DN, por sistema × DN,
     contagem de peças por tipo × bitola e por sistema. Cada linha carrega
     `ids` dos elementos, o que torna as tabelas clicáveis.

3. **`index.html`** — interface, visor three.js e tabelas.

## De onde vem o diâmetro (ordem de prioridade)

1. **Parâmetros do Revit (R01)** — `Cotas.Tamanho` (`Ø75-Ø60-Ø60`, em mm) dá a
   bitola de cada boca: reduções e tês ficam `75 × 60` direto do arquivo, e
   `Ø50-Ø50` numa válvula é DN50. Sem `Tamanho`: `Mecânica.Diâmetro`, `Cotas.DN` e
   `Outros.Diâmetro Nominal Máximo` (esses em cm: 7.5 = DN75, multiplicar por
   `lengthScale`). `dnParam` guarda qual parâmetro foi usado. 609 elementos.
   Peça com `Tamanho` não passa pelo grafo de portas (que errava: válvula
   `Ø50-Ø50` saía `60 × 50`, bucha `Ø60-Ø50` saía `75 × 60 × 50`).
2. **Perfil circular da geometria** — raio × 2 do `IfcCircleProfileDef`.
   Só vale para categorias lineares (ver `PERFIL_E_BITOLA`): num dispositivo
   o primeiro sólido é parte do corpo, não a conexão. No R01 vira conferência
   (`dnGeom`): bate com o parâmetro nos 355 elementos que têm as duas fontes.
3. **Grafo de portas** — propagação em até 4 passadas a partir dos tubos
   ligados a cada `IfcDistributionPort`. É a única fonte para o R00 (329
   elementos) e a reserva no R01 (68).
4. **Propriedade do IFC** — `NominalDiameter` e similares, se existirem.
5. **Número no nome do tipo** — só aceita quando seguido de `mm`.

Cada peça guarda `dnFonte`, e o painel mostra a origem (e se confere com a
geometria). Não inventar diâmetro: ficam sem (2 pisos, drenos, torneira, Smartpool) e assim devem ficar.

### Outros parâmetros do Revit usados (R01)

Extraídos em `buildIfcModel` (funções `getParam`, `textoParam`, `numParam`):
`marca`, `comentarios`, `descricao` ("Descrição do Material"; o texto
"inexistente" vira vazio), `nomeSistema`, `materialSistema`, `hmtPa`, `vazaoLs`.
- `descricao` entra na chave de agrupamento de `quantitativos`: separa joelho 45°
  de joelho 90° dentro do mesmo tipo. As tabelas de peças ganham a coluna
  "Descrição" e a de elementos a coluna "Marca" **só quando o IFC as traz** (o R00
  continua igual).
- Unidades: números vêm na unidade do modelo (cm). `VAZÃO` está em L/s (5,5556 =
  20 m³/h). `HMT` parece estar em Pa (10,46 m.c.a. numa bomba de piscina); a
  unidade **não está confirmada** e o painel avisa "presumido".
- `Mecânica – Vazão` (vazão, velocidade, queda de pressão dos tubos) vem **zerada**
  no R01: a análise não foi calculada na exportação. Não exibir.
- As uniões separadas (`sintetico`) não herdam marca, descrição, vazão nem HMT.

### "Família e tipo" no painel (01/12/2026)

`famTipo(e)` = `e.objType`, que é o `ObjectType` do IFC — no Revit, **"Família:Tipo"**.
Entra como linha própria no painel da peça, logo abaixo de "Categoria", e é o que
identifica a peça quando o nome foi editado à mão. Reserva para quem não tem `objType`
(as uniões sintéticas montam o seu): `familia + ':' + tipo`.

O cartão "Tipo" do cabeçalho mostra **sempre `famTipo(e)`**. Antes mostrava `nomeEl`,
então um nome editado à mão aparecia sob o rótulo "Tipo" — "VRP - 03" é apelido, não
tipo, e sob esse rótulo mentia. O nome editado passou para a nota do cartão
(`nome editado: VRP - 03`), que é onde não se confunde com o dado do IFC; sem edição não
há nota. A linha "Família e tipo" na lista de propriedades ficou **só para o painel
compacto** (a peça em foco dentro de um conjunto), onde não há cartão: fora dele o
cartão já mostra o mesmo texto, e repetir seria ruído.

Um limite a saber: `Família:Tipo` identifica a família, não a peça exata. Neste modelo
os joelhos saem todos como `Joelho 45_90 - …:Standard`, e a "Descrição" também vem
`Joelho 45o/90o …` — nenhum dos dois diz se é o de 45° ou o de 90°. Quem separa é a
bitola e a geometria.

### Ângulo da conexão (02/12/2026)

`el.angulo` (graus, de `anguloParam`) vem do parâmetro **`Cotas.Ângulo`** do Revit — o
mesmo conjunto do `Tamanho`. Existe porque o nome da família ("Joelho 45_90 - …") e a
"Descrição do Material" ("Joelho 45º/90º…") são **idênticos para os dois ângulos**, então
nada no nome dizia se o joelho era de 45° ou de 90°. O Revit grava 89,9999988 onde quer
dizer 90, por isso o valor é arredondado a 1 casa; o que sobra de fora de 45/90 é real
(2 joelhos de 45,2° no hidro) e fica como veio.

- **O quantitativo separava errado.** `descricao` é chave do agrupamento e é igual para os
  dois ângulos, então os 1.348 joelhos de 90° e os 203 de 45° eram **somados numa linha**.
  O ângulo agora entra na chave de `quantitativos` (e na `_chave` das linhas, senão duas
  linhas se destacariam juntas), com coluna **Ângulo** nas duas abas de peças — só quando
  o IFC traz, como `Descrição`.
- **Rótulo.** `comAngulo` troca o "45_90" do nome pelo ângulo real:
  `Joelho 90° - Agua Fria_Soldavel - MEP - Tigre`; se o nome não tem o trecho, o ângulo vai
  no fim. Só para joelho/curva/cotovelo (`EH_JOELHO`): num tê o 90° é a derivação e seria
  ruído. O painel da peça ganhou a linha **Ângulo**, e a busca da aba Elementos acha `45°`.
- **Excel.** Ver a seção "Exportar o quantitativo em Excel": o ângulo está nas colunas J (número)
  e K (texto `90º`) de Elementos e entra na chave dos resumos (só joelho/curva).
- Conferido no hidro: 1.553 joelhos "45_90" = 1.348 de 90° + 203 de 45° + 2 de 45,2°;
  4.598 peças antes e depois; e **346 valores do Excel batem com o recálculo do
  LibreOffice (0 divergências)**.

### `rotuloPeca`: como a peça se identifica nas listas (02/12/2026)

A aba Elementos mostrava `nomeEl(e)`, que cai em `e.tipo` — e **nas conexões o tipo é
"Standard"**, que não diz nada: a tabela ficava com dezenas de linhas "Standard" sem como
saber se era joelho, luva ou tê. Nos tubos o problema é o oposto: o tipo
("Tubo Marrom - Água Fria") identifica e a família ("Tipos de tubos") é que é o ruído.

`rotuloPeca(e)` monta o rótulo descartando a parte genérica (`GENERICO`: standard,
padrão, default, tipos de tubos): sobra `Joelho 45_90 - Agua Fria_Soldavel - MEP - Tigre`
na conexão e `Tubo Marrom - Água Fria` no tubo. O apelido editado à mão entra no fim
(`· VRP - 03`), depois do `✎`. Usado na **aba Elementos** (cabeçalho "Família e tipo"),
na **aba Apontamentos**, no **CSV de apontamentos** e no **popup de apontamento**.

`famTipo(e)` segue devolvendo `Família:Tipo` inteiro, que é o que o painel da peça e o
Excel mostram — ali o valor cru é o certo. As tabelas de **Peças e dispositivos** já
traziam Família e Tipo em colunas separadas e não mudaram.
Conferido no hidro: das 190 conexões na tela, nenhuma aparece mais como "Standard".

**Conferência de referência:** o comprimento calculado na geometria bate com a
propriedade `Length` do arquivo com erro de 4,4 × 10⁻¹⁶ m. Se mexer na cadeia de
posicionamento, refazer essa comparação.

## Edição manual (nome, sistema, diâmetro)

Painel da peça e painel de conjunto têm "Editar nome, sistema e diâmetro" (em
`index.html`: `editorEdicao`, `gravarEdicao`, `aplicarEdicao`). As edições ficam em
`localStorage['leitor-ifc-edicoes']`, por GUID (uniões sintéticas já têm GUID próprio
`…#uniaoN`), e são reaplicadas em `montar()` sobre qualquer leitura do IFC. O valor lido
fica em `e.orig` e volta com "Restaurar original". Editar muda `e.sistemaClasse`, `e.dn`
(`dnFonte = 'manual'`) e `e.nomeEd`, então legenda, filtros, quantitativos e tabelas
acompanham sem tratamento extra. Com uma peça, os campos abrem **preenchidos com o valor
atual** e só o que for mudado é gravado (o resto, inclusive edição anterior, é mantido;
voltar ao valor do IFC remove a edição daquele campo). O diâmetro é uma lista suspensa
com `DN_COMERCIAIS` (20 a 200 mm) mais "Outro valor…"; um valor atual fora da lista entra
nela. Com várias peças, os campos começam em "manter" e só o que for preenchido muda.
O nome editado só aparece no painel, na tabela Elementos e na busca (as tabelas de
peças continuam agrupando por `objType`). Não há exportação das edições.

## Apontamentos (anotações por peça)

**Criar:** botão direito parado (sem arrastar, `movido < 5`) sobre a peça no visor abre
`abrirPopupApontamento` junto ao cursor (a peça é selecionada, sem zoom; Ctrl+Enter
salva, Esc ou clique fora cancela). O direito arrastando continua deslocando a câmera,
e o direito no vazio não faz nada. O painel só lista, resolve e exclui (não cria).
Seção "Apontamentos" no painel da peça (`secaoApontamentos`) e aba "Apontamentos" com a
lista geral (`renderApontamentos`, filtro todos/pendentes/concluídos, `exportarApontamentos`
gera CSV com BOM e `;` para o Excel em português). A aba sai **pendentes primeiro, concluídos
depois**, cada grupo do mais recente para o mais antigo, com uma faixa `_grupo` ("Pendentes
(n)" / "Concluídos (n)", só quando os dois aparecem) e a linha concluída esmaecida e com o
texto riscado (`tr.feito`). `tabela()` ganhou `_grupo` (faixa que ocupa todas as colunas) e
`_cls`; "Copiar tabela" ignora as faixas. Na interface a palavra é "concluído"/"pendente";
no dado continua `resolvido: true/false`. Ficam em
`localStorage['leitor-ifc-apontamentos']` como `{ guid: [{ id, texto, data, resolvido }] }`,
ligados ao GUID da peça (valem entre revisões do IFC se o GUID se mantém; apontamento de
peça que sumiu continua listado como "peça não está neste modelo"). Peças com apontamento
aberto ganham 💬n na tabela Elementos. Só no navegador de quem escreveu: o CSV é o
jeito de levar para outro PC; não há importação.

**Apontamentos de partida (`APONT_SEED`).** 26 apontamentos da verificação das
ligações do R02 vêm escritos no `index.html` e entram uma vez por navegador:
`semearApontamentos()` grava `APONT_SEED_VERSAO` em
`localStorage['leitor-ifc-apont-semeados']` e não repete enquanto a versão não mudar
(quem resolve ou exclui não vê voltar). Os `id` são `auto-<versão>-<n>`, o texto começa
com "[verificação das ligações]" e cada um aponta para o GUID da peça. Para uma nova
rodada: trocar a lista e a versão. **Conferir os GUIDs contra o modelo antes de soltar**
— apontamento de GUID inexistente fica listado como "peça não está neste modelo".
A verificação em si (grafo `IfcRelConnectsPorts` × geometria) foi feita com scripts
avulsos em Node, que não ficam no repositório.

**Apontamento de peça já corrigida (`APONT_FEITOS`).** Quando uma correção entra no
código, os GUIDs das peças envolvidas vão para essa lista: `marcarApontamentosFeitos()`
marca como concluído, uma vez por navegador (chave `leitor-ifc-apont-feitos` + versão),
todo apontamento preso a elas — inclusive os que o usuário escreveu, já que a marca é o
GUID. O texto não é alterado e nenhum outro apontamento é tocado. Hoje: os 4 GUIDs das
correções de 23/11/2026.

## Conjuntos salvos (agrupamentos de peças)

Aba **Conjuntos** (`#pane-conjuntos`, `renderConjuntos`). Um conjunto é uma lista de
GUIDs com nome, para guardar o recorte que deu origem a um quantitativo — a estação de
VRP, uma prumada, um barrilete — e voltar nele com um clique. A linha da tabela usa
`_els`/`_rotulo` de `tabela()`, então o clique cai em `selecionarConjunto` e enquadra,
igual às tabelas de peças.

- Ficam em `localStorage['leitor-ifc-conjuntos' + SUF_MODELO]` como
  `[{ id, nome, data, guids }]`, por modelo e presos ao **GUID**: atravessam a troca de
  revisão do IFC enquanto a peça mantiver o GUID. `idsDoConjunto` resolve GUID → índice
  na hora; o que sumiu não entra na seleção e a coluna "Peças" mostra "(faltam n)".
- "Salvar seleção" guarda a seleção atual (do visor ou de uma tabela). O botão **lê a
  seleção no clique e nunca fica desabilitado**: a aba não é redesenhada quando a
  seleção muda no visor, então um estado gravado na hora do desenho ficaria preso no
  valor de quando a aba abriu — foi o primeiro erro desta aba, pego no teste.
- Excluir pede **dois cliques** ("excluir" → "confirmar?") em vez de `confirm()`, que não
  funciona em iframe sem `allow-modals` — o caso da página publicada do Claude. Um
  clique em qualquer outro lugar cancela.
- **Conjuntos de partida (`CONJ_SEED`), só no `hidro`** (02/12/2026): **"VRP 9º pav. —
  sugestão automática"** (98 peças) e **"VRP 14º pav. — sugestão automática"** (45 peças,
  só água fria). Entram uma vez por navegador (`leitor-ifc-conj-semeados` +
  `CONJ_SEED_VERSAO`), como os apontamentos; para uma nova rodada, trocar lista e versão.
  O conjunto anterior (`vrp-1pol5`, 26 peças do 14º, por ligações) saiu da semente, porque
  o novo do 14º o contém; quem já o tem salvo continua com ele até excluir.

### Como as estações de VRP foram selecionadas (02/12/2026)

O projetista selecionou **à mão** a VRP do 3º pavimento (z ≈ 22) e deu a ela o sistema
"VRP - 03": **101 peças** — as 2 VRPs, 4 registros de gaveta, 2 filtros Y, 2 manômetros,
1 eliminadora de ar, os registros de esfera DN13 e os tubos e conexões de água fria
(Tubo Marrom DN60) **e de água quente** (Aquatherm DN73/54/22). Parou onde começa a rede
dos hidrômetros: só 9 das 195 ligações saem da seleção, e o que ficou de fora na mesma
região são os tubos e tês DN50/DN32 da bateria de medidores. As outras duas estações
(9º, z ≈ 40,5; 14º, z ≈ 58,8) foram encontradas **usando essa seleção como molde**: cada
peça da VRP 3 é procurada na outra estação pela família (`famTipo`), pelo DN e pela
posição relativa ao centro das duas VRPs, em três passadas (exato ±15 cm, folgado ±35 cm,
sem exigir o DN).

- **Regra por ligações não funciona.** Foi tentada primeiro (varredura de ~360 variações de
  janela de cota, comprimento máximo de tubo e DN mínimo, a partir das VRPs): o melhor
  resultado reproduz 72 das 101 peças (F1 0,82). Motivo: **21 das 101 não são alcançáveis
  por ligações** — o lado da água quente está desconectado no grafo de portas do modelo de
  27/11/2026 — e o projetista incluiu tubos de até 3,67 m. A seleção dele é espacial.
- **9º pav.: réplica da VRP 3.** 98 de 101 achadas, **todas exatas**. As 3 que faltam (2
  tubos e 1 joelho Aquatherm DN73) não existem na estação do 9º, nem num raio de 90 cm: a
  água quente do 9º é traçada um pouco diferente.
- **14º pav.: não é réplica.** Só 35 de 101 casavam, e o que faltava era **toda** a água
  quente — bate com a prancha 35, em que o detalhe do 14º só desenha ø60 e ø50, sem a linha
  ø73. Por isso o molde entrou só com a parte fria (52 peças). As peças únicas (VRP,
  registros, filtro Y, manômetros, eliminadora) casam pela **família**, não pelo nome com o
  tamanho, porque o tamanho muda (filtro 2.1/2" → 1.1/2"). Soma-se a isso o que a busca por
  ligações já achava. Resultado: as mesmas 11 peças únicas da VRP 3.
- **Limite honesto:** só há **uma** estação rotulada à mão, então não existe verdade de
  referência para medir o 9º e o 14º; a conferência é visual (renderização lado a lado: a
  silhueta do 9º é igual à do 3º) e por composição. O 14º é o menos certo dos dois.

## Levar edições, conjuntos e apontamentos para outro computador

Botões **"Exportar meus dados"** e **"Importar"** na barra das abas
(`exportarMeusDados`, `importarMeusDados`, `#dadosInput`). Os três conjuntos de dados do
usuário vivem em `localStorage`, que é por navegador e por máquina — quem abre o leitor
em outro computador não vê nada. O CSV de apontamentos só serve para ler, não volta.

- A exportação é um `.json` com `formato: 'leitor-ifc-dados'`, a chave do modelo, a data e
  os três objetos inteiros (`edicoes`, `apontamentos`, `conjuntos`).
- A importação **funde**, nunca apaga o que está no destino: edição é por GUID (a de fora
  vence), apontamento e conjunto são por `id` e repetido não entra duas vezes — importar
  o mesmo arquivo duas vezes não duplica nada.
- Depois de fundir, reaplica tudo (`aplicarEdicao` em cada peça, `atualizarListasModelo`,
  `aplicarModo`, `renderTabs`), então legenda, filtros e quantitativo já saem certos.
- O resultado aparece no próprio botão por alguns segundos, como o "Copiar tabela" faz:
  `✓ 31 edições · 1 conjuntos · 1 apontamentos`. Arquivo de outro modelo é importado
  assim mesmo (os GUIDs é que mandam), mas o aviso diz de qual modelo veio.
- Conferido no Chromium com **dois contextos isolados**, que é o equivalente a dois
  computadores: o PC 1 cria sistema "VRP" em 26 peças, renomeia 5 joelhos, salva um
  conjunto e escreve um apontamento, e exporta; o PC 2 começa sem nada, importa e passa a
  ter os 26 no sistema VRP, os 5 nomes, os 2 conjuntos e o apontamento; sobrevive ao F5; e
  importar de novo não duplica.

## Sincronização pelo Supabase (ligada em 01/12/2026)

`SYNC` em `index.html` (url, chave publicável, tabela `leitor_dados`). REST puro, sem
biblioteca. Com `url` vazia nada roda. O SQL da tabela, do histórico e das políticas está
no `README.md`. Ao abrir, lê e funde; cada alteração agenda envio em 1,5 s; a cada 30 s
espia a nuvem; sem internet avisa e reenvia ao voltar. Chip de estado na barra das abas.

**Cinco armadilhas pagas, todas pegas em teste contra o Supabase de verdade:**

1. **Zona morta do `const`.** `salvarEdicoes`/`salvarApontamentos`/`salvarConjuntos`
   chamam `agendarEnvio`, e a semeadura roda na partida — com `const SYNC` declarado no
   fim do arquivo, o leitor **nem carregava** (`Cannot access 'syncLigado' before
   initialization`). As declarações ficam logo depois de `MODELO`.
2. **Semear não é ação do usuário.** `semearApontamentos`/`semearConjuntos` gravam no
   localStorage e disparavam envio: abrir deixava de ser só leitura. Rodam entre
   `salvandoSozinho = true/false`.
3. **Envio perdido.** `syncEnviar` saía cedo quando `syncOcupado` e descartava a
   alteração; agora reagenda. Sem isso o trabalho só subia no F5 seguinte.
4. **Carimbo por item.** A fusão fazia `edicoes[g] = remoto[g]`, então a cópia da nuvem
   sobrescrevia a edição local **antes de ela subir** e o que subia era a versão velha.
   Cada edição carrega `em` (hora) e só entra a mais nova. É o erro 2 do guia das
   Composições.
5. **O service worker cacheava a API.** O `sw.js` interceptava *qualquer* origem e
   respondia do próprio cache, então a espiada lia sempre a mesma cópia: um computador
   nunca via o outro. `cache: 'no-store'` no fetch **não resolve** — o SW responde antes.
   Agora só a própria origem e as fontes passam pelo cache (`VERSAO` subiu para v2).

Conferido com dois navegadores isolados contra o projeto real: PC 1 cria sistema, renomeia
e salva conjunto → sobe; PC 2 limpo abre e recebe tudo sem importar nada; **abrir não
grava** (carimbo da linha intacto); PC 2 edita e o PC 1 recebe **sem recarregar**, sem
perder o que era dele; F5 confirma dos dois lados. Sem erros no console.

**Segurança:** chave publicável + RLS aberta = qualquer um que abra a página alcança os
dados. Serve para teste; para valer, login (Supabase Auth) com políticas por usuário.

## Exportar o quantitativo em Excel

Botão "Exportar Excel" na barra das abas (`#xlsxBtn`, `exportarQuantitativoXlsx` no fim do
`index.html`). Gera um `.xlsx` de verdade **sem biblioteca**: o arquivo é um zip de XML, montado
em `zipArmazenado` (arquivos só armazenados, sem compressão, o que pede apenas o CRC-32) e
`montarXlsx`/`planilhaXml` (texto em `inlineStr`, sem `sharedStrings`; estilos Arial em
`XLSX_ESTILOS`, índices em `XS`).

**Formato novo (09/12/2026), desenhado pelo projetista** numa planilha de amostra (abas
`RESUMO - POR ELEMENTO` e `RESUMO - POR SISTEMA` e as colunas H/I de Elementos). Antes eram
cinco abas (Resumo, Tubos por sistema, Peças, Peças por sistema, Elementos); **as três do meio
saíram** a pedido. Agora são quatro:
- **Resumo**: metros por DN e peças por categoria (fórmulas sobre Elementos, como antes).
- **Elementos**, uma linha por peça, colunas **A–K como na planilha dele**: A Família (nome
  curto: tubo usa o *tipo*; conexão usa a família **sem o "MEP - fabricante" do fim**, `nomeCurto`),
  B Tipo, C Família:Tipo, D Sistema, E DN, F Bitola, G Comprimento, **H chave com sistema**,
  **I chave sem sistema**, J Ângulo, K Ângulo em texto (`90º`). Depois: Nº, GUID, Categoria,
  Descrição, Nome editado, Marca, Pavimento, Material, Origem do DN, ID no Revit.
- A chave é `[Família]: <nome> <ângulo>º - [Bitola]: : <bitola>` (a de H acrescenta
  ` - [Sistema]: <sistema>`). O **`: :` duplicado vem da planilha dele e foi mantido de
  propósito**, caso haja filtros dependendo do texto. O ângulo só entra em joelho/curva
  (`EH_JOELHO`); num tê seria ruído. H, I e K são fórmulas com o valor já gravado.
- **RESUMO - POR ELEMENTO** (chave de I) e **RESUMO - POR SISTEMA** (chave de H): uma linha por
  chave em ordem alfabética, com Contagem e Comprimento (m) (vazio quando não é tubo) e total.
  Contagem e comprimento são `SUMPRODUCT` por igualdade exata (não `COUNTIF`, por causa de
  `*`/`?`). **A lista de chaves é fixa na exportação**: a planilha dele usava
  `SORT(UNIQUE())`, que só existe no Excel 365; se editar uma linha de Elementos, a chave nova
  não ganha linha sozinha.
- Conferido: as 11.096 células preenchidas batem com o recálculo do LibreOffice; a única
  diferença é a vírgula decimal do ângulo 59,9 (texto de `J&"º"` depende do idioma do Excel).
- Leva **só o que está visível** no visor e já com as edições manuais; o Resumo diz quantos
  elementos entraram e quantos estavam editados.
- Nome do arquivo: `S.nomeArquivo` (o `origem` do `modelo.json`, embutido também no arquivo
  único como `__MODELO_ORIGEM__`, ou o nome do .ifc aberto). O `FILE_NAME` interno do R02 é
  "070.ifc", por isso não serve.
- **Downloads na página publicada.** O leitor também está publicado como página do Claude
  ("Leitor IFC da Piscina", privada). Lá um `<a download>` não faz nada: todo arquivo gerado
  passa por `baixarArquivo(nome, blob)`, que usa `claude.use("downloads").save(...)` quando
  existe (a página declara a permissão `downloads`; o usuário confirma cada download) e o link
  comum fora dele. Vale para o Excel, o CSV de apontamentos e "Baixar versão offline".
  Ao mudar o leitor, republicar a página (`index.html`, `.js`, `modelo.json`, `modelo-hidro.json`
  e o arquivo único).

## HIDRO COMPATIBILIZAÇÃO 20 E 21: faixa de 12 m do topo do hidro (14/12/2026)

Terceiro modelo do seletor (`?modelo=hidro-20-21`, `modelo-hidro-20-21.json`, 10 MB), pedido do
projetista: os **2 últimos pavimentos** (pé-direito de 10 m) do `hidro`, numa faixa de **12 m a partir do
topo** (cotas 74,32 a 86,32 m). Abre em ~5 s (o hidro inteiro leva ~16 s): **2.890 elementos,
1.262.014 triângulos, 965,6 m de tubo**, 4 sistemas, DN 16 a 60; quase tudo no pavimento `20Pav`.
- **Não é filtro em tempo de execução, é um IFC recortado**: `recortar_ifc.py <ifc> <guids.json> <saida>`
  tira os elementos que não estão na lista, limpa as relações que os citavam (e as portas) e faz
  **coleta de lixo** (só fica o que se alcança do IfcProject, das relações e das peças mantidas;
  IfcStyledItem volta se o item vivo). 1.065.004 → 606.718 entidades, 80,7 → 39,4 MB, 0 referência
  pendente. Depois `modelo-hidro-20-21.json` = gzip+base64 do IFC (mesmo formato do `modelo.json`).
- **Regra da lista de GUIDs** (tirada do leitor, com `e.min/max[2]` do `hidro` já sem a rede de incêndio):
  fica quem tem `zmax ≥ topo − 12` e `zmin ≥ topo − 12 − 3`. A folga de 3 m deixa de fora só **5 peças
  que atravessam a faixa de baixo para cima**: as **4 prumadas** (tubos que sobem de z = 4,9, 23,5, 41,8
  e 60,0 até 86,3) e 1 elemento genérico (1,7 a 82,1). Sem isso o visor enquadrava 85 m de altura e a
  faixa virava um risco. **Elas não aparecem neste modelo**; para ver as prumadas, usar o `hidro`.
- Topo = maior `zmax` do `hidro` (86,32 m). Se o IFC do hidro mudar, refazer a lista e o recorte.
- Edições e apontamentos deste modelo ficam à parte (chave `hidro-20-21`).

## Adicionar projetos ao site (11/12/2026)

Botão **"Adicionar projeto"** no cabeçalho (`#addBtn`): escolhe um `.ifc`, pede o nome, comprime (gzip) e
guarda no **IndexedDB deste navegador** (`leitor-ifc-projetos`, `projetoGuardar/Lero/Listar`). Vira uma
opção do seletor (`?modelo=local-<nome>-<id>`), com o IFC **inteiro** (sem `fora` nem `correcoes`). O
site é estático (GitHub Pages), então isso **não é compartilhado**: outro computador não o vê. Para
valer para todos: "Baixar para publicar" gera o `modelo-<chave>.json`, ou, a partir do .ifc,
`python adicionar_modelo.py <ifc> <chave> "<Nome>"` (grava `modelo-<chave>.json` e registra em
`modelos.json`, que o seletor lê); depois commit e push. `?modelo=<chave>` sem entrada em `MODELOS`
abre `modelo-<chave>.json`. Edições e apontamentos ficam por chave (`SUF_MODELO`). O arquivo único
não tem o botão (`build_standalone.py` o remove). Conferido no Chromium: adicionar → abrir em aba
nova → 688 elementos, lista com os 3 modelos, sem erro.

## Uniões embutidas em equipamentos (hoje desligado)

**Estado atual:** `SEPARAR_UNIOES = false` em `ifc-build.js`. O projetista pediu
(19/11/2026) que toda união ficasse colada no seu dispositivo, porque ela já vem no
equipamento. O leitor entrega os 667 elementos do IFC, sem sintéticos. O que vem abaixo
descreve a maquinaria, que segue inteira e volta a valer ao ligar a chave.

Várias famílias de equipamento trazem as uniões dos bocais desenhadas dentro do
mesmo elemento (o Trocador de Calor é um `IfcFlowTerminal` com 56 sólidos), então
a união e o corpo eram selecionados e contados juntos.

- `GeometryReader` registra cada sólido de folha em `geo.leaves` (faixas de
  vértices e índices). `acharUnioes` (em `ifc-build.js`) separa o sólido que
  contém uma `IfcDistributionPort` do elemento, mais as gaxetas encostadas nele;
  o corpo é o sólido de maior caixa envolvente e nunca sai.
- Cada união vira um elemento sintético no **fim** da lista (`sintetico: true`,
  `parteDe` = índice do equipamento, `guid` com sufixo `#uniaoN`), categoria
  "Conexão", DN herdado do equipamento. Com a chave ligada e sem exceções, o R02
  ia de 667 para 685 elementos (18 uniões); triângulos (499.542) e metros de tubo
  (384,26) nunca mudam — só o agrupamento.
- Vale para todo equipamento, exceto as categorias de rede em
  `CATEGORIAS_SEM_UNIAO` (tubo, conexão, registro...): ali os sólidos são partes
  do próprio corpo, como as pontas de um joelho. E exceto as famílias em
  `FAMILIAS_SEM_UNIAO` (dosador de cloro e gerador de cloro BZ40), que continua
  valendo como filtro mais fino se a chave voltar a ser ligada.
- Só conta como união o sólido compacto: menor lado ≥ 3 cm, maior lado ≤ 15 cm e
  volume ≤ 10% do equipamento (`pareceUniao`). Esses limites foram calibrados
  neste modelo; sem eles, a regra tirava a grade do dreno, o corpo das bombas,
  as chapas de retornos e da caixa sifonada e as peças dos refletores.
  Com a chave ligada, separava: trocador (4), gerador de cloro (4), dosador (2),
  lâmpada UV (2) e filtros V-30 e V-80 (3 cada). Se entrar outro modelo, conferir.

## Decisões do visor que não são óbvias

- **Geometria unificada.** Uma única malha com todos os triângulos; a
  visibilidade é controlada reescrevendo o buffer de índices por faixas de
  elemento, não criando objetos. A seleção (`meshSel`), o conjunto
  (`meshConj`) e o contexto esmaecido (`meshContexto`) são malhas que
  compartilham os mesmos atributos de posição e normal.

- **Esmaecimento sem transparência.** Transparência real *soma* onde os tubos
  se cruzam, e a mesma peça aparecia mais clara ou mais escura conforme o
  número de camadas atrás dela. O resto do modelo (`meshContexto`) é opaco,
  **iluminado** (Lambert, como o modelo normal) e só no fim do fragmento a cor é
  misturada com o fundo: `mix(uFundo, cor, uFade)` via `onBeforeCompile`
  (uniforms em `uCtx`). Um pixel, uma amostra, esmaecimento igual em toda a
  cena, e a iluminação mantém o volume das peças. `uFade` é o quanto da cor
  sobra; padrão 50%, ajustável no painel Visor ("Visibilidade do resto",
  guardado em localStorage). A versão anterior pré-misturava a cor no vértice
  (22 a 28% da cor, sem iluminação) e o resto virava manchas chapadas.
  O destaque (`meshConj` laranja, `meshSel` de foco) também é Lambert: chapado
  (MeshBasic) ele virava uma mancha e só o contorno sobrava (foi a versão anterior).
  **Não trocar por `transparent: true`.**

- **Render em dois passos quando há seleção.** Primeiro o contexto esmaecido,
  depois `renderer.clearDepth()` e as peças destacadas. Assim a seleção
  aparece mesmo atrás de outros tubos, sem o artefato de face interna que
  apareceria desligando o teste de profundidade.

- **Zoom ancorado no cursor.** A câmera e o pivô são escalados em torno do
  ponto sob o mouse. Esse ponto vem de teste de raio contra as **caixas
  envolventes** das 722 peças (0,28 ms). Raycast nos 507 mil triângulos
  custava 46,9 ms por giro da roda — inviável.

- **Planos de corte acompanham a distância** (`perto = r/1000`,
  `longe = r + diag×3`). Plano próximo fixo gastaria a precisão de
  profundidade e os tubos brigariam entre si com a vista afastada.

- **Navegação pelo botão do meio** (pedido de 19/11/2026): sozinho desloca
  (vertical e horizontal), **Shift + meio gira**. O esquerdo seleciona (parado,
  `movido < 5`; Shift/Ctrl somam) e o direito parado abre apontamento. `modoDoBotao`
  devolve 0 para o direito, e por isso `movido` passou a ser contado em
  `pointermove` antes do `if (!arrastando)`: sem isso, arrastar com o esquerdo e
  soltar longe contaria como clique e selecionaria a peça errada. É preciso barrar
  `mousedown` do botão do meio, senão o Chrome abre a rolagem automática.

  **Mais duas vias para o giro (26/11/2026).** O giro dependia de um botão do meio,
  que trackpad, celular e o painel de navegador do app Claude não têm — ali não
  sobrava via nenhuma, e o giro parecia ter sumido. Então:
  **Shift + arrastar o esquerdo gira** e **Shift + setas gira** (as setas sozinhas
  continuam deslocando). O botão do meio não mudou. Shift + arrastar o esquerdo não
  atropela a seleção porque ela só acontece com `movido < 5`: Shift + clique
  **parado** continua somando à seleção, e um tremor de poucos pixels gira menos de
  1° e ainda seleciona.
  Conferido no Chromium com eventos reais de mouse (26/11/2026): meio sozinho
  desloca 7,7 m sem mudar ângulo; Shift + meio, Shift + esquerdo e Shift + seta
  giram sem mexer no alvo; arrastar o esquerdo sem Shift não mexe na vista; clique
  parado seleciona e Shift + clique parado soma (conjunto = 2). O giro também foi
  testado **depois** de clicar, dar zoom, abrir tabela, abrir popup de apontamento e
  arrastar com o esquerdo: nunca trava.

- **Contorno por peça, em tela** (`montarContorno`, `desenharContorno`). Um passo
  extra desenha a cena num alvo (número da peça + textura de profundidade) e um
  quadro cheio pinta o pixel onde o vizinho é fundo (silhueta) ou está bem mais
  perto (`limiar` = 1,2% da profundidade; a peça de trás leva a linha). Não
  depende das normais (as faces facetadas têm normais planas, o que quebraria o
  método do casco invertido). Com seleção ativa, só o destaque leva contorno.
  Checkbox "Contorno nas peças"; cores em `TEMA3D.contorno`.
  **Serrilhado:** o alvo de identificadores não tem MSAA (misturar números de peça
  não faz sentido), então a linha não é decidida por pixel: o shader amostra 16
  pontos em 2 anéis (0,9 e 1,9 px) e usa a fração que cai fora da peça como
  transparência (`smoothstep`), o que dá bordas graduadas.
  **Desligado durante o movimento da câmera:** o passo extra redesenha o modelo
  inteiro (sem seleção custou ~37% dos quadros/s num teste parado), então
  `desenharContorno` é pulado por `ATRASO_CONTORNO` (200 ms) depois do último
  `posicionarCamera` e volta quando a câmera para. Todo movimento deve passar por
  `posicionarCamera`, senão o contorno volta a pesar no arraste.
  **O fantasma também:** com poucos sistemas visíveis (ex.: água quente + ralos) o
  fantasma tem ~230 mil triângulos translúcidos e dobrou o custo do quadro (10,8 →
  20,6 ms medidos). `laco` não o desenha enquanto a câmera se move (mesmo
  `ATRASO_CONTORNO`) e o restaura na sequência. O custo restante do arraste é o dos
  triângulos visíveis (Lambert, dupla face). **Reduzir o pixel ratio durante o
  movimento, que ficava aqui como próximo passo, foi medido e não resolve:** com o
  hidro na tela, ir de ratio 2 para 1 melhorou só 1,1x (3.809 → 3.595 ms por quadro),
  porque o custo é de geometria, não de pixels. O que resolveu foi o corte pelo
  tronco de visão, abaixo.
  **Não usar mudança de número da peça como critério de borda:** tubo e conexão
  se sobrepõem na mesma superfície e o número alterna em manchas, gerando
  emendas falsas dentro das conexões (foi a 1ª versão, rejeitada).

- **Corte pelo tronco de visão** (`talvezRecortar`, `dentroDoTronco`, 01/12/2026).
  O custo do quadro é proporcional aos triângulos desenhados, e linear: medido neste
  projeto, 192 mil triângulos custaram 137 ms e 4,39 milhões custaram 3.913 ms
  (~900 ms por milhão no renderizador por software do contêiner de teste). Como a
  geometria é uma malha só, o three.js não tem objeto para descartar sozinho, então
  com a vista aproximada o modelo inteiro seguia sendo desenhado com quase tudo fora
  da tela — era isso que deixava o zoom pesado no hidro (4.388.774 triângulos).
  `preencherBuffers(true)` refaz os buffers deixando de fora quem não cruza o tronco,
  testando contra os 6 planos a caixa envolvente que cada peça já guarda.
  - **Folga de 8% do raio da órbita** no tronco: sem ela um movimento pequeno
    revelaria buracos na borda antes da avaliação seguinte.
  - **Só corta quando compensa:** o teste é barato (~1 ms para 8 mil caixas), mas
    refazer o buffer custa ~22 ms. Se o corte não tira ao menos 40% dos triângulos
    (`GANHO_MINIMO`), ele é descartado e a malha volta inteira. Em vista afastada o
    corte fica desligado (`corteAtivo = false`) e nada muda.
  - Avaliado no máximo a cada 120 ms (`INTERVALO_CORTE`) e só quando a câmera mudou
    (assinatura de posição, alvo e raio), dentro do `laco` e antes de desenhar: com a
    câmera parada não custa nada.
  - **Fora da tela não é oculto.** O corte mexe só nos buffers de desenho; HUD,
    contagens, tabelas e quantitativo seguem com `elementoVisivel`, intactos.
  Medido na estação de VRP do hidro: 4.388.774 → 207.122 triângulos (95% a menos) e
  1.659 → 315 ms por quadro (5,3x). Conferido **pixel a pixel** contra a mesma vista
  sem corte (0 pixel diferente de 891.902) em três casos: vista simples, com seleção
  (destaque + contexto esmaecido) e com fantasma ligado. Os números absolutos vêm de
  um renderizador por software, sem GPU; o que vale em qualquer máquina é a redução
  de triângulos.

- **`atualizarVisibilidade` copia por bloco.** Os laços que montavam os buffers
  índice a índice viraram `TypedArray.set` sobre `subarray`, e `fill` para o mapa de
  triângulos: 102 → 21,9 ms no hidro (4,7x). Vale para toda mudança de visibilidade e
  de seleção, não só para o corte.

- **Barra de ocultação no visor** (`#barraOcultar`, `atualizarBarraOcultar`).
  Com peça(s) selecionada(s) aparece "Ocultar peça / N peças"; o primeiro uso liga
  o modo de ocultação (`S.ocultando`): a seleção é limpa, a barra passa a mostrar
  o contador e "Finalizar ocultações", e o clique seguinte escolhe outra peça.
  **Finalizar devolve ao visor as peças ocultas por esta barra** (guardadas em
  `ocultasDaSessao`) e sai do modo: ocultar serve para ver o que está atrás, não
  para esconder de vez (a 1ª versão só saía do modo e deixava tudo oculto, o que o
  usuário não esperava). "Mostrar tudo" também as devolve e encerra o modo;
  ocultações de outros botões (painel, "Isolar") não são tocadas. É atualizada por
  `atualizarHud`, que toda mudança de seleção ou visibilidade já chama.

- **Ações da seleção na barra do visor** (01/12/2026). Com peças selecionadas a barra
  traz, além de "Ocultar": **"Salvar seleção"** (cria um conjunto novo ou soma a um já
  salvo), **"Mudar sistema"** (dá um sistema às peças, inclusive um nome inédito como
  "VRP") e **"Mudar nome"**. As duas abrem um painel `.barpop` preso à barra (`abrirPopupBarra`), e não
  `prompt()`/`confirm()`, que não funcionam em iframe sem `allow-modals` — o caso da
  página publicada do Claude. O painel fecha no Esc (ouvinte em **captura**, senão o Esc
  do visor limparia a seleção antes de o painel sumir), no clique fora e sempre que a
  barra é redesenhada, porque `atualizarBarraOcultar` começa chamando `fecharPopupBarra`.
  "Mudar sistema" reaproveita `gravarEdicao(ids, { sistema })`: a edição fica por GUID,
  `atualizarListasModelo` põe o nome em `M.sistemas` e `aplicarModo` cria o grupo, que
  **nasce visível** (`antigos.has(chave) ? antigos.get(chave) : true`) e ganha cor — então
  legenda, filtros, tabelas e quantitativo por sistema acompanham sem tratamento extra.
  "Voltar ao do IFC" é `{ sistema: null }`, que apaga só esse campo da edição.
  Conferido no Chromium (01/12/2026) sobre as 26 peças da VRP do 14º: viram o sistema
  "VRP", seguem visíveis (26/26), entram na legenda como grupo próprio e no quantitativo;
  Esc fecha o painel sem limpar a seleção; "Voltar ao do IFC" devolve "Outro".
  Essas 26 peças vêm do IFC no sistema genérico **"Outro"** — não têm sistema próprio.

  **"Mudar nome" e o desfazer em lote (01/12/2026).** Mesma mecânica, no campo `nome`.
  Existe por um buraco que apareceu no uso: alguém renomeou 89 peças de uma vez achando
  que estava nomeando a *seleção*, e não havia como voltar atrás sem perder o resto —
  com várias peças o editor do painel trata campo vazio como "manter"
  (`if (nome) c.nome = nome`), então não dava para limpar, e "Restaurar original"
  (`gravarEdicao(ids, {}, true)`) apaga nome, sistema e diâmetro de uma vez.
  "Voltar ao do IFC" aqui é `{ nome: null }`, que apaga **só** esse campo. O nome do IFC
  é `e.tipo || e.familia`, diferente em cada peça: cada uma volta ao seu, não a um valor
  comum. O painel mostra quantas estão renomeadas, para a conta bater antes de desfazer.
  A busca da aba Elementos cobre `nomeEd`, então procurar o nome errado é o jeito de
  reencontrar as peças quando a seleção já se perdeu.
  Conferido no Chromium sobre 89 joelhos renomeados para "VRP - 03", com sistema e
  diâmetro editados de propósito: a busca acha as 89, cada uma volta ao seu nome do IFC,
  **sistema e diâmetro ficam de pé**, as 89 seguem marcadas como editadas e o F5
  confirma. "Restaurar original" segue existindo para quando se quer apagar tudo.

- **Seleção por arraste (janela)** (`selecionarPorJanela`, `desenharJanela`, `#retSel`,
  01/12/2026). Arrastar com o **botão esquerdo** desenha uma janela; o sentido decide o
  critério, como no AutoCAD e no Revit: para a **direita** entram só as peças
  **inteiramente** dentro (borda cheia); para a **esquerda** entra tudo que **toca**
  (borda tracejada). **Ctrl/Cmd soma** (união de verdade, não `alternarNaSelecao`, que
  tiraria as peças já selecionadas quando a janela as cobrisse).
  - O gesto estava livre: o esquerdo arrastando não fazia nada desde 19/11, e o clique
    **parado** (`movido < 5`) continua selecionando uma peça. Shift + arrastar o esquerdo
    segue **girando** — a janela só nasce quando `modoDoBotao` devolve 0.
  - O teste projeta os 8 vértices da caixa envolvente de cada peça (os mesmos do corte
    pelo tronco). Peça **atrás da câmera é descartada**: ali a projeção se inverte e ela
    cairia na janela sem estar à vista.
  - **Não enquadra.** `selecionarConjunto` moveria a câmera logo depois de você mirar a
    vista para desenhar a janela, então o conjunto é montado à mão, sem `enquadrar`.
  - Conferido no Chromium sobre a piscina: para a direita 352 peças, para a esquerda 381
    (tocando ≥ dentro), a janela aparece e some na hora certa com o traço certo, a câmera
    fica parada, Ctrl soma (352 → 368) e Shift + arrastar gira sem desenhar janela.

- **Tabelas: Shift+clique seleciona intervalo.** `cliqueLinha` guarda a última
  linha clicada como âncora (`ancoraTabela`) e seleciona tudo entre ela e a
  linha atual; a âncora não muda no Shift+clique. Ctrl/Cmd+clique soma ou tira
  uma linha. Sem âncora na mesma tabela, Shift+clique soma, como antes. A âncora
  vale só até a tabela ser redesenhada (ex.: ao ocultar peças). No visor 3D,
  Shift+clique continua somando uma peça por vez.

- **Dois temas sobre os mesmos tokens CSS.** Paleta clara no `:root` base,
  escura em `@media (prefers-color-scheme: dark)` e em `[data-theme="dark"]`.
  O visor 3D tem a sua própria tabela (`TEMA3D`): fundo, grade, luzes, cor de
  foco e do conjunto, e um fator que aprofunda as cores no tema claro.

## Instalar no celular (PWA)

O site é instalável: `manifest.json` + `sw.js` + os ícones PNG (`icone-192`,
`icone-512`, `icone-mascara-512`, `apple-touch-icon`, `favicon`), gerados por
`gerar_icones.py` (um tê hidráulico branco sobre o azul `--accent`).

- O Chrome do Android só oferece "instalar aplicativo" quando existem **manifesto
  e service worker com `fetch`** — por isso o `sw.js` não é opcional.
- `sw.js`: casca (HTML, scripts, ícones) pré-baixada na instalação e servida do
  cache revalidando por trás; **modelos `.json` só entram no cache depois de
  abertos uma vez** (6 a 20 MB, não dá para pré-baixar); `.ifc` e `.xlsx` ficam
  sempre na rede, são downloads. Ao mudar o `sw.js`, subir a constante `VERSAO`,
  senão o cache velho continua valendo.
- No `index.html` tudo isso vive entre os marcadores `<!-- pwa:ini/fim -->`
  (cabeça) e `<!-- pwa:js:ini/fim -->` (registro, no fim do corpo).
  `build_standalone.py` apaga os dois: no arquivo único seriam links quebrados.
- **Modelos `.json` vêm da REDE primeiro** (cache só sem internet), desde 15/12/2026 (`VERSAO` v26). Com cache
  primeiro o modelo novo só aparecia depois (o projetista via 653 elementos / 406,83 m com o publicado já em
  655 / 412,76 m). O resto da casca continua cache primeiro com revalidação.
- O painel de navegador do app Claude **não registra service worker**
  ("unknown error when fetching the script") mesmo servindo o `sw.js` com 200;
  conferir a instalação no celular ou no Chrome normal, não ali.

## Armadilhas conhecidas

- `index.html` busca `modelo.json` por `fetch`: **não abre por `file://`**.
  Use `python3 -m http.server`. A versão de arquivo único não tem esse problema.
- A extensão `.gz` não é servida pelo hospedeiro de artefatos; por isso o
  modelo vai em JSON com o gzip em base64.
- `three.min.js` é a r149 (UMD, com `THREE` global) e está fixado como arquivo
  do projeto de propósito — não trocar por CDN nem por build em módulo.
- Elementos podem pertencer a mais de um `IfcSystem` (19 neste modelo). Conta-se
  apenas o primeiro, para os totais não duplicarem.
- Ao editar: rodar `python3 build_standalone.py` depois, senão o arquivo único
  fica desatualizado.

## Preferências de quem toca o projeto

- Respostas e comentários em português; evitar termos em inglês quando houver
  equivalente ("categoria", "parâmetro", "tabela de quantidades").
- Explicação passo a passo, mostrando o mecanismo, não só o resultado.
- Gerar arquivo só quando pedido.
