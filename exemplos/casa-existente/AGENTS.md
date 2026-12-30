# AGENTS.md — Casa Existente 16 × 31 m

> Contexto persistente para qualquer IA (OpenCode, Claude Code, Codex, Antigravity).
> **Fonte única de verdade:** `projeto.json`. Não duplique medidas neste arquivo.

## Como trabalhar aqui (economia de tokens)

1. Leia apenas `projeto.json` e rode `python3 ferramentas/terreno.py status` antes de agir.
2. Edite **somente** `projeto.json` (ou use os comandos CLI). Nunca edite manualmente os arquivos gerados em `05_estudos_e_plantas/` — eles são rebuildados por `python3 ferramentas/terreno.py gerar`.
3. Depois de qualquer alteração: `python3 ferramentas/terreno.py gerar` e responda com os caminhos gerados. Para ver no navegador: `python3 ferramentas/terreno.py abrir`.
4. Para guardar uma versão: `python3 ferramentas/terreno.py snapshot salvar <nome>` (opcional `--commit`).
5. Separe fato de suposição: medidas confirmadas x estimativas x hipóteses em `notas` (`status`: `medida`, `estimativa` ou `hipotese`).
6. Plantas baixas: o desenho vem do **Penpot** (imagem importada). Traduza a imagem lida + medidas informadas pelo usuário para `casa.ambientes` em `projeto.json`. Não invente medidas: pergunte só o que faltar.

## Fluxo resumido

- Terreno: importar KML do Google Earth → `terreno.py kml arquivo.kml` → conferir medidas reais → `terreno.py medidas ...`.
- Casa existente: `terreno.py casa imagem planta.png` (Penpot ou qualquer ferramenta; também dá para usar o editor em `05_estudos_e_plantas/2d/editor_planta.html`) → ler a imagem → cadastrar ambientes com `terreno.py casa ambientes quartos.json` → `terreno.py gerar`.
- Terreno vazio: `terreno.py casa vazia` → opcionalmente cadastrar casa projetada (mesmo fluxo de ambientes ou `casa poligono`).
- Alterações: editar `projeto.json` → `terreno.py gerar` → `terreno.py snapshot salvar <nome>`.

## Dados do imóvel

- **Localização:** -15.804897, -47.889943
- **Orientação:** frente voltada para Sul
- **Terreno:** 494.0 m² · perímetro 92.12 m · caixa 16.00 × 32.00 m (L-O × S-N) · fonte kml
- **Casa:** existente · projeção 62.21 m² · 5 ambientes · 54.79 m² internos

## Pastas

- `01_mapa_e_medicoes/` — KML original e capturas (base imutável)
- `02_fotos_local/` — fotos originais (opcional)
- `03_planta_baixa/` — imagens da planta baixa (exportação do Penpot, Figma, Excalidraw, croqui fotografado etc.)
- `04_levantamento/` — anotações de campo (opcional)
- `05_estudos_e_plantas/` — **gerado**: `index.html` (hub), `2d/` e `3d/`
- `06_testes_visuais/` — imagens/referências de estudos (opcional)
- `dados/snapshots/` — versões salvas do `projeto.json`
- `ferramentas/` — CLI e visualizadores (não editar sem necessidade)

## Comandos

```bash
python3 ferramentas/terreno.py status
python3 ferramentas/terreno.py gerar
python3 ferramentas/terreno.py abrir
python3 ferramentas/terreno.py snapshot salvar nome-da-versao
```

## Regras técnicas

- Unidades em metros; origem local `(0,0)` no canto sudoeste, `+X` Leste e `+Y` Norte (Norte verdadeiro para o KML).
- Áreas internas de ambientes são livres (sem paredes); `paredes_m` e espessuras são aplicadas por fora.
- Modelo 3D, 2D e planta baixa são apenas planejamento visual. Antes de construir, conferir medidas em campo e normas municipais/profissional habilitado.
