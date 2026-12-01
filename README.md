# Leitor IFC — piscina (Art Stay)

Visualizador de IFC que roda no navegador, sem instalar nada. Lê o arquivo IFC
direto (parser próprio em JavaScript), mostra o modelo em 3D e extrai os
parâmetros de cada elemento: diâmetro, marca, descrição, sistema, vazão e HMT
(do próprio IFC quando o Revit os exporta; senão, reconstruídos pela geometria).

## Girar e deslocar a vista

| Gesto | O que faz |
|---|---|
| Botão do meio arrastando | desloca (vertical e horizontal) |
| **Shift + botão do meio** | gira |
| **Shift + arrastar o botão esquerdo** | gira (serve em trackpad e onde não há botão do meio) |
| **Shift + setas** | gira pelo teclado (setas sozinhas deslocam) |
| Roda do mouse / dois dedos | zoom no ponto do cursor |
| Clique esquerdo parado | seleciona a peça (Shift ou Ctrl somam) |

## Editar peças

No painel de uma peça (ou de um conjunto selecionado), "Editar nome, sistema e
diâmetro" altera os três campos. As edições ficam salvas no navegador e podem ser
desfeitas com "Restaurar original".

## Apontamentos

Clique com o **botão direito** numa peça no visor para criar um apontamento
vinculado a ela (Ctrl+Enter salva, Esc cancela). No painel da peça dá para marcar
como resolvido ou excluir. A aba **Apontamentos** lista todos, filtra por status e
exporta CSV. Ficam salvos no navegador.

O leitor já vem com **26 apontamentos da verificação das ligações do R02** (ligações
faltando, pontas abertas, peças fora do catálogo). Eles entram uma vez em cada
navegador; depois é só resolver ou excluir, que não voltam.

## Levar seus dados para outro computador

Edições (nome, sistema, diâmetro), conjuntos e apontamentos ficam **no navegador**, por
máquina. Há dois caminhos para levá-los adiante.

### 1. Arquivo (funciona hoje, sem configurar nada)

Na barra das abas: **"Exportar meus dados"** gera um `.json`; **"Importar"** carrega esse
arquivo em outro computador. A importação **funde** com o que já existe lá — nada é
apagado — e importar o mesmo arquivo duas vezes não duplica.

### 2. Sincronização automática pelo Supabase (precisa ligar)

Com isso os mesmos dados aparecem em qualquer computador, sozinhos. O leitor fala com o
Supabase por REST, sem biblioteca nenhuma.

**Passo 1 — criar o projeto.** Em supabase.com, crie um projeto (o plano gratuito basta).
Em *Project Settings → API*, anote a **Project URL** e a **Publishable key** (nos projetos
antigos chama-se *anon key*). **Nunca** use a chave `secret`/`service_role`.

**Passo 2 — criar a tabela.** No *SQL Editor*, confira que está no projeto certo e rode:

```sql
create table if not exists public.leitor_dados (
  projeto       text        primary key,
  dados         jsonb       not null,
  atualizado_em timestamptz not null default now()
);

-- histórico: guarda como o registro era ANTES de cada mudança
create table if not exists public.leitor_dados_log (
  id       bigserial   primary key,
  operacao text        not null,
  projeto  text        not null,
  dados    jsonb,
  em       timestamptz not null default now()
);

create or replace function public.leitor_dados_carimbo() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op in ('UPDATE', 'DELETE') then
    insert into public.leitor_dados_log (operacao, projeto, dados)
    values (tg_op, old.projeto, old.dados);
  end if;
  if tg_op = 'UPDATE' then new.atualizado_em := now(); end if;
  if tg_op = 'DELETE' then return old; end if;
  return new;
end $$;

drop trigger if exists leitor_dados_carimbo on public.leitor_dados;
create trigger leitor_dados_carimbo
  before update or delete on public.leitor_dados
  for each row execute function public.leitor_dados_carimbo();

alter table public.leitor_dados     enable row level security;
alter table public.leitor_dados_log enable row level security;

create policy "leitor le"     on public.leitor_dados     for select to anon, authenticated using (true);
create policy "leitor grava"  on public.leitor_dados     for insert to anon, authenticated with check (true);
create policy "leitor altera" on public.leitor_dados     for update to anon, authenticated using (true) with check (true);
create policy "leitor le log" on public.leitor_dados_log for select to anon, authenticated using (true);
```

O histórico é o que permite **recuperar** dados sobrescritos. As políticas de `insert` e
`update` são as duas necessárias: o leitor grava por *upsert*.

**Passo 3 — ligar no leitor.** Em `index.html`, procure `const SYNC` e preencha:

```js
const SYNC = {
  url: 'https://SEU-PROJETO.supabase.co',
  chave: 'sb_publishable_...',
  tabela: 'leitor_dados'
};
```

Depois rode `python3 build_standalone.py` e publique. Com `url` vazia a sincronização fica
desligada e o leitor funciona como antes.

**Como se comporta:** ao abrir, lê a nuvem e funde com o local — **abrir nunca grava**, para
que um computador com cópia velha não sobrescreva trabalho novo. Cada alteração sua agenda
um envio 1,5 s depois, e o envio relê antes de gravar, para não derrubar o que outro
computador escreveu. A cada 30 s o leitor espia a nuvem e traz o que chegou. Sem internet,
avisa na barra e reenvia quando a conexão volta. Um indicador na barra das abas mostra o
estado.

**Segurança:** com a chave publicável e as políticas acima, **qualquer pessoa que abra a
página alcança os dados**. Serve para a fase de teste. Para valer, o caminho é login
(Supabase Auth) com políticas por usuário.

## Modelos publicados

| Modelo | Endereço |
|---|---|
| Piscina — Art Stay (R02 corrigido) | `index.html` |
| Hidráulica — Tipo 1 e 2 (sem a rede de incêndio) | `index.html?modelo=hidro` |

O seletor no cabeçalho troca de modelo numa aba nova. Cada modelo guarda as próprias
edições e os próprios apontamentos.

## Instalar no celular

O site é um app instalável. No **Android/Chrome**, abra
<https://lucasgoncalves994.github.io/leitor-ifc/> e use o menu ⋮ → "Instalar
aplicativo" (ou o aviso que aparece sozinho). No **iPhone/Safari**, botão de
compartilhar → "Adicionar à Tela de Início".

Depois de instalado ele abre em tela cheia, com ícone próprio, e **funciona sem
internet**: o modelo que você já tiver aberto uma vez fica guardado no aparelho.
Segurando o ícone aparecem atalhos para a Piscina e para a Hidráulica.

## Rodar

O leitor busca `modelo.json` por `fetch`, que o navegador bloqueia em `file://`.
Então, para desenvolver, suba um servidor local:

    python3 -m http.server 8777

e abra <http://localhost:8777/index.html>.

## Gerar a versão de arquivo único

    python3 build_standalone.py

Produz `Leitor-IFC-Piscina.html`, com bibliotecas, fontes e modelo embutidos.
Esse arquivo abre com duplo clique, sem servidor e sem internet.

## Trocar o modelo embutido

    python3 preparar_modelo.py caminho/do/outro.ifc
    python3 build_standalone.py

## Arquivos

| Arquivo | Papel |
|---|---|
| `index.html` | Interface, visor 3D, tabelas, temas |
| `ifc-core.js` | Parser STEP/IFC e extração de geometria |
| `ifc-build.js` | Camada de engenharia: diâmetro, tipo, sistema, quantitativos |
| `three.min.js` | three.js r149 (UMD), fixado como arquivo próprio |
| `modelo.json` | IFC da piscina (revisão R02), comprimido em gzip + base64 |
| `modelo-hidro.json` | IFC da hidráulica Tipo 1 e 2, mesmo formato |
| `modelo-R00.json` | Revisão R00, guardada como referência (renomeie para `modelo.json` para usá-la) |
| `build_standalone.py` | Gera o HTML de arquivo único |
| `preparar_modelo.py` | Converte um .ifc em `modelo.json` |
| `manifest.json` | Manifesto do app instalável (nome, ícones, atalhos) |
| `sw.js` | Service worker: deixa instalável e faz abrir offline |
| `gerar_icones.py` | Desenha os ícones PNG do app |
| `gerar_ifc_corrigido.py` | Grava um IFC novo com as correções das conexões |
| `ARTST-...-R02-corrigido.ifc` | O IFC já corrigido (saída do script acima) |
