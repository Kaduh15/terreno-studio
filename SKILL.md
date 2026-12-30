---
name: terreno-studio
description: Cria e mantém projetos de terreno e casa com KML do Google Earth, medidas reais, planta baixa do Penpot (imagem), implantação 2D interativa e modelo 3D com sol. Use ao iniciar um projeto de terreno, importar KML ou medidas, cadastrar casa/ambientes, criar propostas, gerar visuais ou salvar versões.
---

# terreno-studio

Ferramenta para transformar **KML do Google Earth + medidas reais + planta do Penpot** em
implantação 2D, planta baixa cotada e modelo 3D interativo (órbita, cômodos, propostas e sol),
sem reescrever código de visualização a cada alteração.

## Regra de ouro (economia de tokens)

- A **fonte única de verdade é `projeto.json`** na raiz do projeto.
- Edite apenas `projeto.json` ou use a CLI `python3 ferramentas/terreno.py ...`.
- **Nunca edite à mão** arquivos em `05_estudos_e_plantas/` (são gerados por `gerar`).
- Sempre comece por `python3 ferramentas/terreno.py status` (saída curta).
- Depois de qualquer mudança: `python3 ferramentas/terreno.py gerar`.
- Não copie medidas para o `AGENTS.md`; ele aponta para `projeto.json` e para a CLI.
- Não leia arquivos gerados grandes (`standalone.html`, `gerado` etc.) para "conferir": rode `status`.

## Criar um projeto novo

Fora de um projeto existente, use a CLI global instalada (`terreno`) ou o caminho do repositório:

```bash
terreno init meu-terreno --nome "Meu Terreno"
cd meu-terreno
```

O `init` cria `projeto.json`, pastas, `AGENTS.md`, `CLAUDE.md`, cópia de `ferramentas/` e
comandos locais para OpenCode, Claude Code, Codex e Antigravity. Se a CLI global não existir,
rode `instalar.sh` no repositório `terreno-studio` ou use
`python3 /caminho/terreno-studio/ferramentas/terreno.py init ...`.

## 1. KML primeiro (sempre a base)

Peça o arquivo `.kml` exportado do Google Earth (com o polígono do terreno; opcionalmente o
polígono da casa, linhas e pontos). Importe:

```bash
python3 ferramentas/terreno.py kml caminho/arquivo.kml
```

Isso projeta lon/lat para metros locais (origem no canto sudoeste, `+X` Leste, `+Y` Norte),
calcula área/perímetro, identifica terreno e casa e já gera os visuais. A saída lista as arestas
com comprimento e azimute. Use essa lista para confirmar com o usuário qual lado é a frente.

Se o KML não tiver a casa e o imóvel for só terreno, nada mais é necessário: o projeto já nasce
como **terreno vazio**. Se o usuário quiser o desenho em esquadro, informe `--alinhar`.

## 2. Medidas reais (conferência)

Pergunte só o que for necessário: face da frente (`O`, `L`, `N` ou `S`), medidas principais
(frente, fundos, laterais, área) e se a construção é existente, projetada ou inexistente.
Registre com:

```bash
python3 ferramentas/terreno.py medidas --frente-face O --frente-metros 10 --fundos-metros 10 \
  --lado-norte 30 --lado-sul 30 --area 300 \
  --nota "Medidas informadas pelo proprietário" --nota-status medida
python3 ferramentas/terreno.py medidas --poligono "0,0;12,0;12,30;0,30"
python3 ferramentas/terreno.py casa vazia
```

`--json arquivo.json` permite mesclar alterações estruturadas em `projeto.json`. Use
`--nota-status medida|estimativa|hipotese` para deixar claro o que é fato e o que é suposição.

## 3. Casa e planta baixa (Penpot é opcional)

O terreno-studio **não exige Penpot**. O desenho da planta pode vir de:
1. **Editor integrado** (`05_estudos_e_plantas/2d/editor_planta.html` ou `terreno.py editor`):
   o usuário adiciona/arrasta/redimensiona ambientes no navegador, pode carregar uma foto de
   croqui como fundo e baixa `quartos.json`. Ideal para quem não tem Penpot nem MCP.
2. **Qualquer ferramenta de desenho**: Penpot, Figma, Excalidraw, draw.io, LibreOffice Draw,
   Slides, aplicativo de planta no celular ou croqui no papel fotografado. Exporte/use uma
   imagem (PNG/JPG/SVG) e importe com `casa imagem ... --fonte "Nome da ferramenta"`.
3. **Só conversa**: o usuário descreve os cômodos e medidas e o agente monta `quartos.json`.

O Penpot (MCP `penpot` / skill `plantas`) continua sendo uma opção boa para quem tem o
servidor, mas não é pré-requisito. O terreno-studio recebe a planta como **imagem** e/ou como
ambientes em medidas.

Fluxo quando a planta vem de imagem (Penpot ou outra origem):

1. Importe a imagem (PNG/JPG/SVG; opcionalmente informe `--fonte`):
   ```bash
   python3 ferramentas/terreno.py casa imagem planta.png --tipo existente
   # terreno vazio com casa a projetar: --tipo projetada
   ```
2. Leia a imagem (o agente multimodal consegue abrir a imagem) e identifique cômodos,
   dimensões, portas e janelas. Se o usuário ainda não informou as medidas livres de cada
   ambiente, pergunte apenas as que faltam. Não invente medidas a partir de pixels sem escala.
3. Escreva um JSON de ambientes e cadastre:

```json
{
  "tipo": "existente",
  "fonte_medidas": "Planta Penpot + medidas informadas",
  "paredes_m": 0.15,
  "pe_direito_m": 2.8,
  "ambientes": [
    {"nome": "Sala", "x": 1.7, "y": 4.2, "largura": 5.0, "profundidade": 3.6, "tipo": "sala"},
    {"nome": "Cozinha", "x": 6.85, "y": 4.2, "largura": 2.9, "profundidade": 3.6, "tipo": "cozinha"}
  ],
  "portas": [
    {"id": "P1", "x": 2.6, "y": 4.2, "largura": 0.9, "parede": "h", "sentido": 1}
  ],
  "janelas": [
    {"id": "J1", "x": 7.7, "y": 4.2, "largura": 1.0, "parede": "h"}
  ],
  "cobertura": {"tipo": "duas_aguas", "ridge": "auto", "inclinacao_pct": 25, "beiral_m": 0.45}
}
```

```bash
python3 ferramentas/terreno.py casa ambientes quartos.json
```

- `x, y` são o canto sudoeste-livre do ambiente em metros no sistema do terreno (`+X` Leste, `+Y` Norte).
- `largura` é ao longo de X (Leste-Oeste) e `profundidade` ao longo de Y (Norte-Sul).
- As medidas dos ambientes são **livres** (sem paredes). `paredes_m` é aplicada por fora e nos vãos.
- `tipo`: `sala`, `cozinha`, `quarto`, `banheiro`, `circulacao`, `servico`, `varanda` ou `default` (define a cor).
- `portas`/`janelas`: `parede: "h"` (parede Leste-Oeste) ou `"v"` (parede Norte-Sul); `sentido` da porta: `1` ou `-1`.
- Sem `casa.poligono`, o footprint é estimado como a caixa dos ambientes + `paredes_m`.
  Se o KML já trouxe o polígono da casa, ele é preservado.
- Sem medidas de todos os ambientes, ainda é possível gerar a implantação 2D e o 3D com o
  polígono da casa e a imagem de referência do Penpot.

Se o Penpot estiver acessível por MCP, você pode conferir/editar a planta no próprio Penpot
(mantendo 100 px = 1 m e objetos separados por grupos) e exportar a imagem atualizada para
`03_planta_baixa/`. A imagem não é lida automaticamente pela CLI: quem traduz a imagem em
`ambientes` é o agente, com as medidas confirmadas pelo usuário.

**Sem Penpot nem imagem**: oriente o usuário a abrir o editor integrado
(`python3 ferramentas/terreno.py editor` ou `05_estudos_e_plantas/2d/editor_planta.html`),
adicionar os ambientes arrastando/definindo medidas, baixar `quartos.json` e rodar
`python3 ferramentas/terreno.py casa ambientes quartos.json && python3 ferramentas/terreno.py gerar`.
O editor aceita uma imagem de fundo (croqui fotografado/exportação de outro app) para copiar
as medidas. Outra opção é simplesmente montar o JSON a partir das medidas que o usuário
ditar, com posições relativas ("sala na frente à esquerda...").

## 4. Propostas, infraestrutura e notas

```bash
python3 ferramentas/terreno.py proposta adicionar --id varanda --nome "Varanda (estudo)" \
  --poligono "1.7,11.7;9.75,11.7;9.75,15.2;1.7,15.2" --altura 2.85 --tipo cobertura
python3 ferramentas/terreno.py proposta remover varanda
python3 ferramentas/terreno.py infra adicionar --tipo canal --nome "Canal" \
  --polilinha "11.5,23;13,32" --largura 1.2
python3 ferramentas/terreno.py infra adicionar --tipo fossa --nome "Fossa" --x 12 --y 18 \
  --largura 1.5 --profundidade 2
```

Use `--tipo volume` para caixas/volumes de estudo e `--tipo cobertura` para coberturas com pilares.

## 5. Gerar, abrir e salvar versões

```bash
python3 ferramentas/terreno.py gerar
python3 ferramentas/terreno.py abrir          # sobe servidor local e imprime os links
python3 ferramentas/terreno.py snapshot salvar nome-da-versao
python3 ferramentas/terreno.py snapshot listar
```

Saídas em `05_estudos_e_plantas/`:

- `index.html` — hub com miniaturas e links;
- `2d/implantacao.html`, `.svg`, `.png` — implantação interativa (camadas, zoom, trena);
- `2d/planta_baixa.html`, `.svg`, `.png` — planta baixa cotada com portas/janelas e imagem de referência (opcional);
- `2d/editor_planta.html` — editor de ambientes no navegador (sem Penpot), exporta `quartos.json`;
- `3d/index.html` — modelo 3D modular;
- `3d/standalone.html` — arquivo único para celular/offline.

Snapshots ficam em `dados/snapshots/*.json` e aparecem no seletor do 3D. Com git configurado:
`git add -A && git commit -m "feat: ..." && git push` (ou `snapshot salvar nome --commit`).

## Pedidos de alteração

Para qualquer pedido do usuário ("aumenta a sala", "muda a cobertura", "faz uma varanda",
"quero a casa mais recuada"):

1. Localize no `projeto.json` apenas o trecho afetado e edite (ou use a CLI).
2. Rode `python3 ferramentas/terreno.py gerar` (sempre).
3. Se for um marco, rode `snapshot salvar <nome>`.
4. Responda com o que mudou e o caminho do hub/3D. Não reescreva os visualizadores.

## Limites

Os desenhos e o sol são simulações de planejamento. O KML tem erro de imagem de satélite e a
projeção local é plana; o sol usa fórmula aproximada. Conferir medidas em campo, normas
municipais e projeto estrutural com profissional habilitado antes de construir.
