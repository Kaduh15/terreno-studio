# Agentes e comandos

A mesma skill e os mesmos comandos funcionam nos quatro agentes. O que muda é o caminho de
instalação e a forma de invocar.

## O que o `instalar.sh` faz

| Destino | Conteúdo |
|---|---|
| `~/.local/bin/terreno` | Link simbólico para `ferramentas/terreno.py` |
| `~/.agents/skills/terreno-studio/SKILL.md` | Skill (padrão compartilhado adotado por Antigravity/OpenCode) |
| `~/.config/opencode/skills/terreno-studio/SKILL.md` | Skill no OpenCode |
| `~/.config/opencode/commands/terreno-*.md` | Comandos `/terreno-*` no OpenCode |
| `~/.claude/skills/terreno-studio/SKILL.md` | Skill no Claude Code |
| `~/.claude/commands/terreno-*.md` | Comandos `/terreno-*` no Claude Code |
| `~/.codex/skills/terreno-studio/SKILL.md` | Skill no Codex |
| `~/.codex/prompts/terreno-*.md` | Prompts `/terreno-*` no Codex |
| `~/.agents/skills/terreno-*/SKILL.md` | Comandos `/terreno-*` como skills (Antigravity e descoberta por barra) |

Cada projeto criado com `terreno init` recebe ainda `AGENTS.md`, `CLAUDE.md`, a skill em
`.agents/skills/` e `.claude/skills/`, comandos em `.opencode/commands/` (e `.opencode/command/`),
`.claude/commands/`, `.codex/prompts/` e `.agents/skills/terreno-*/SKILL.md`. Assim o projeto
funciona mesmo sem instalação global, desde que a CLI local (`ferramentas/terreno.py`) esteja
presente (ela é copiada no `init`).

## Comandos

| Comando | O que faz |
|---|---|
| `/terreno-iniciar` | Cria/retoma o projeto, importa KML, pergunta o essencial, gera e abre |
| `/terreno-kml ARQUIVO` | Importa KML e rebuilda |
| `/terreno-medidas ...` | Registra medidas reais do terreno/casa |
| `/terreno-planta IMAGEM` | Importa a planta do Penpot e cadastra ambientes |
| `/terreno-gerar` | Rebuild 2D/3D/hub |
| `/terreno-alterar PEDIDO` | Aplica alteração em `projeto.json` e rebuilda |
| `/terreno-snapshot NOME` | Salva/lista versões |
| `/terreno-status` | Resumo curto |

Os textos canônicos ficam em `comandos/terreno-*.md`. O `instalar.sh` e o `terreno init`
distribuem versões com o frontmatter adequado para cada agente.

## Por agente

### OpenCode

- Comandos em `~/.config/opencode/commands/terreno-*.md` (globais) e `.opencode/commands/`
  (projeto). Use `/terreno-iniciar`, `/terreno-planta`, etc.
- A skill fica em `~/.config/opencode/skills/terreno-studio/SKILL.md` e também em
  `~/.agents/skills/terreno-studio/SKILL.md`.
- O `AGENTS.md` do projeto é lido automaticamente.

### Claude Code

- Comandos em `~/.claude/commands/terreno-*.md` e `.claude/commands/`.
- Skill em `~/.claude/skills/terreno-studio/SKILL.md` e `.claude/skills/`.
- `CLAUDE.md` do projeto aponta para `AGENTS.md`.

### Codex

- Prompts em `~/.codex/prompts/terreno-*.md` e `.codex/prompts/` (invocados como `/terreno-*`).
- Skill em `~/.codex/skills/terreno-studio/SKILL.md`.
- `AGENTS.md` do projeto concentra o contexto curto e aponta para `projeto.json`.

### Antigravity

- Skill e comandos-slash como skills em `.agents/skills/terreno-studio/SKILL.md` e
  `.agents/skills/terreno-*/SKILL.md` (o workspace usa `.agents/skills`; o instalador também
  copia para `~/.agents/skills`).
- Leia `AGENTS.md` do projeto. As regras de `.agents/` são reconhecidas no workspace.

## Dicas de economia de tokens (para qualquer agente)

1. Comece por `python3 ferramentas/terreno.py status` (uma chamada curta) em vez de abrir
   vários arquivos.
2. Edite só o trecho necessário de `projeto.json`; não copie o JSON inteiro para a resposta.
3. Nunca peça ao modelo para reescrever `index.html`, `standalone.html` ou `app.js`: rode
   `gerar`.
4. Use os comandos curtos `/terreno-*` quando disponíveis; eles já carregam a skill.
5. Para conferir um pedido, abra o PNG ou o HTML gerado em vez de ler o código gerado.
6. Salve decisões em `notas` e marcos com `snapshot salvar`; não repita medições em prompts.

## MCP Penpot

O MCP `penpot` é opcional. Sem ele, use o editor integrado
(`05_estudos_e_plantas/2d/editor_planta.html` ou `/terreno-planta`), importe imagem de outro
app/croqui (`casa imagem ... --fonte "..."`) ou monte `ambientes` pela conversa. Com Penpot
disponível, o agente usa as ferramentas/plugin `plantas` e atualiza imagem e `ambientes` no
`projeto.json`. Veja [penpot-e-plantas.md](penpot-e-plantas.md).
