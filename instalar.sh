#!/usr/bin/env bash
# Instala a CLI terreno, a skill terreno-studio e os comandos /terreno-* nos agentes.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"

if ! command -v "$PY" >/dev/null 2>&1; then
  echo "Python 3 é necessário." >&2
  exit 1
fi

chmod +x "$REPO/ferramentas/terreno.py"

# 1) CLI global
mkdir -p "$HOME/.local/bin"
ln -sf "$REPO/ferramentas/terreno.py" "$HOME/.local/bin/terreno"
echo "CLI: $HOME/.local/bin/terreno -> $REPO/ferramentas/terreno.py"

# 2) Skill principal
for destino in \
  "$HOME/.agents/skills/terreno-studio/SKILL.md" \
  "$HOME/.config/opencode/skills/terreno-studio/SKILL.md" \
  "$HOME/.claude/skills/terreno-studio/SKILL.md" \
  "$HOME/.codex/skills/terreno-studio/SKILL.md" \
  "$HOME/.gemini/antigravity/skills/terreno-studio/SKILL.md"
do
  mkdir -p "$(dirname "$destino")"
  cp "$REPO/SKILL.md" "$destino"
  echo "Skill: $destino"
done

# 3) Comandos /terreno-* nos formatos de cada agente
"$PY" - "$REPO" "$HOME" <<'PY'
import sys
from pathlib import Path

repo = Path(sys.argv[1])
home = Path(sys.argv[2])
fonte = repo / "comandos"


def frontmatter_desc(texto):
    if texto.startswith("---"):
        fim = texto.find("---", 3)
        if fim > 0:
            for ln in texto[3:fim].splitlines():
                if ln.strip().startswith("description:"):
                    return ln.split(":", 1)[1].strip().strip('"')
    return "Comando do terreno-studio"


def corpo(texto):
    if texto.startswith("---"):
        fim = texto.find("---", 3)
        if fim > 0:
            return texto[fim + 3:].strip() + "\n"
    return texto


arq = sorted(fonte.glob("terreno-*.md"))
for a in arq:
    txt = a.read_text(encoding="utf-8")
    desc = frontmatter_desc(txt)
    body = corpo(txt)
    # OpenCode (global)
    d = home / ".config/opencode/commands" / a.name
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(f"---\ndescription: {desc}\n---\n\n{body}", encoding="utf-8")
    # Claude Code
    d = home / ".claude/commands" / a.name
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(f"---\ndescription: {desc}\n---\n\n{body}", encoding="utf-8")
    # Codex prompts
    d = home / ".codex/prompts" / a.name
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(f"---\ndescription: {desc}\nargument-hint: \"[instrução ou arquivo]\"\n---\n\n{body}", encoding="utf-8")
    # Antigravity / .agents: comando como skill (slash command)
    nome = a.stem
    body_skill = body.replace("$ARGUMENTS", "(argumentos ou arquivo informado pelo usuário na mensagem)")
    texto_skill = f"---\nname: {nome}\ndescription: {desc}\n---\n\n{body_skill}"
    for base in (home / ".agents/skills", home / ".gemini/antigravity/skills"):
        d = base / nome / "SKILL.md"
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(texto_skill, encoding="utf-8")
print(f"Comandos instalados: {len(arq)}")
PY

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
  echo "Aviso: ~/.local/bin não está no PATH. Use o caminho completo ou adicione ao PATH."
fi

echo "Concluído. Teste: terreno status (dentro de um projeto) ou /terreno-iniciar no agente."
