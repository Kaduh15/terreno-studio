"""Scaffold de novos projetos, status, snapshots e servidor local."""
from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from . import gerar as G
from . import projeto as P

RAIZ_FERRAMENTAS = Path(__file__).resolve().parent.parent
RAIZ_REPO = RAIZ_FERRAMENTAS.parent


def _copiar_ferramentas(destino):
    destino = Path(destino) / "ferramentas"
    origem = RAIZ_FERRAMENTAS
    if destino.resolve() == origem.resolve():
        return
    def ignorar(dir_path, nomes):
        return [n for n in nomes if n in ("__pycache__",) or n.endswith(".pyc")]
    shutil.copytree(origem, destino, dirs_exist_ok=True, ignore=ignorar)


def _ler_texto_repo(*partes):
    caminho = RAIZ_REPO.joinpath(*partes)
    return caminho.read_text(encoding="utf-8") if caminho.exists() else None


def _copiar_skills_projeto(raiz):
    skill = _ler_texto_repo("SKILL.md")
    if not skill:
        return
    destinos = [
        raiz / ".agents" / "skills" / "terreno-studio" / "SKILL.md",
        raiz / ".claude" / "skills" / "terreno-studio" / "SKILL.md",
    ]
    for d in destinos:
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(skill, encoding="utf-8")
    # skills-comando para Antigravity / descoberta por barra
    comandos_dir = RAIZ_REPO / "comandos"
    if comandos_dir.exists():
        for arq in sorted(comandos_dir.glob("terreno-*.md")):
            nome = arq.stem
            corpo = arq.read_text(encoding="utf-8")
            corpo = corpo.replace("$ARGUMENTS", "(argumentos enviados pelo usuário na mensagem)")
            texto = "---\nname: " + nome + "\ndescription: " + _descricao_comando(corpo) + "\n---\n\n" + _corpo_sem_frontmatter(corpo)
            d = raiz / ".agents" / "skills" / nome / "SKILL.md"
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_text(texto, encoding="utf-8")


def _descricao_comando(texto):
    if texto.startswith("---"):
        fim = texto.find("---", 3)
        if fim > 0:
            bloco = texto[3:fim]
            for ln in bloco.splitlines():
                if ln.strip().startswith("description:"):
                    return ln.split(":", 1)[1].strip().strip('"')
    return "Comando do terreno-studio"


def _corpo_sem_frontmatter(texto):
    if texto.startswith("---"):
        fim = texto.find("---", 3)
        if fim > 0:
            return texto[fim + 3:].strip() + "\n"
    return texto


def _copiar_comandos_projeto(raiz):
    fonte = RAIZ_REPO / "comandos"
    if not fonte.exists():
        return
    mapa = {
        "opencode": [raiz / ".opencode" / "commands", raiz / ".opencode" / "command"],
        "claude": [raiz / ".claude" / "commands"],
        "codex": [raiz / ".codex" / "prompts"],
        "antigravity": [],
    }
    for arq in sorted(fonte.glob("terreno-*.md")):
        base = _corpo_sem_frontmatter(arq.read_text(encoding="utf-8"))
        desc = _descricao_comando(arq.read_text(encoding="utf-8"))
        for pasta in mapa["opencode"] + mapa["claude"]:
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / arq.name).write_text(f"---\ndescription: {desc}\n---\n\n{base}", encoding="utf-8")
        pasta = mapa["codex"][0]
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / arq.name).write_text(f"---\ndescription: {desc}\nargument-hint: \"[instrução ou arquivo]\"\n---\n\n{base}", encoding="utf-8")


AGENTS_TEMPLATE = """# AGENTS.md — {nome}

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

- **Localização:** {local}
- **Orientação:** frente voltada para {frente}
- **Terreno:** {terreno}
- **Casa:** {casa}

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
"""

README_TEMPLATE = """# {nome}

Projeto de terreno e casa criado com **terreno-studio**.

## Ver agora

```bash
python3 ferramentas/terreno.py gerar
python3 ferramentas/terreno.py abrir
```

O hub abre em `05_estudos_e_plantas/index.html` com implantação 2D, planta baixa e modelo 3D (inclusive `3d/standalone.html` para celular).

## Editar

1. Ajuste `projeto.json` ou use `python3 ferramentas/terreno.py ...` (veja `AGENTS.md`).
2. Rode `python3 ferramentas/terreno.py gerar`.
3. Salve versões com `snapshot salvar <nome>`.

## Estrutura

- `projeto.json` — fonte única de verdade (terreno, casa, ambientes, propostas, notas)
- `01_mapa_e_medicoes/` — KML e imagens de base
- `03_planta_baixa/` — imagem da planta baixa (Penpot ou qualquer outra origem)
- `05_estudos_e_plantas/` — saídas geradas (2D, 3D e hub)
- `dados/snapshots/` — versões salvas
- `ferramentas/` — CLI `terreno.py` e templates
"""

CLAUDE_TEMPLATE = """# CLAUDE.md

Leia [AGENTS.md](./AGENTS.md) antes de agir. A fonte única de verdade é `projeto.json`.

Fluxo curto: editar `projeto.json` (ou usar `python3 ferramentas/terreno.py ...`) → `python3 ferramentas/terreno.py gerar` → `python3 ferramentas/terreno.py abrir`.
"""

GITIGNORE = """__pycache__/
*.pyc
.DS_Store
.terreno-servidor.json
*.log
"""


def _resumo_para_agents(p):
    t = p["terreno"]; c = p["casa"]
    poly = t.get("poligono") or []
    if poly:
        b = P.bbox(poly)
        terr = f'{t.get("area_calculada_m2") or t.get("area_m2")} m² · perímetro {t.get("perimetro_calculado_m") or t.get("perimetro_m")} m · caixa {b[2]-b[0]:.2f} × {b[3]-b[1]:.2f} m (L-O × S-N) · fonte {t.get("fonte")}'
    else:
        terr = "sem polígono ainda (importar KML ou informar medidas)"
    if c.get("tipo") == "vazia" and not c.get("ambientes"):
        casa = "terreno vazio"
    else:
        partes = [str(c.get("tipo"))]
        if c.get("area_projecao_m2"): partes.append(f'projeção {c["area_projecao_m2"]} m²')
        if c.get("ambientes"): partes.append(f'{len(c["ambientes"])} ambientes · {c.get("area_interna_m2", 0)} m² internos')
        if c.get("planta_imagem"): partes.append(f'imagem {c["planta_imagem"]}')
        casa = " · ".join(partes)
    loc = p.get("localizacao") or {}
    local = f'{loc["lat"]:.6f}, {loc["lon"]:.6f}' if loc.get("lat") is not None else "não informada"
    frente = {"O": "Oeste", "L": "Leste", "N": "Norte", "S": "Sul"}.get(str(p["orientacao"].get("frente", "O")).upper(), str(p["orientacao"].get("frente")))
    return local, frente, terr, casa


def escrever_docs_projeto(raiz, p):
    local, frente, terr, casa = _resumo_para_agents(p)
    textos = {
        "AGENTS.md": AGENTS_TEMPLATE.format(nome=p.get("nome", "Terreno"), local=local, frente=frente, terreno=terr, casa=casa),
        "README.md": README_TEMPLATE.format(nome=p.get("nome", "Terreno")),
        "CLAUDE.md": CLAUDE_TEMPLATE,
    }
    for nome, txt in textos.items():
        (Path(raiz) / nome).write_text(txt, encoding="utf-8")


def init_projeto(destino=".", nome=None, lat=None, lon=None, forcar=False):
    destino = Path(destino).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    for sub in [
        "01_mapa_e_medicoes", "02_fotos_local", "03_planta_baixa",
        "04_levantamento", "05_estudos_e_plantas/2d", "05_estudos_e_plantas/3d",
        "06_testes_visuais", "dados/snapshots", "ferramentas",
    ]:
        (destino / sub).mkdir(parents=True, exist_ok=True)
    _copiar_ferramentas(destino)
    _copiar_skills_projeto(destino)
    _copiar_comandos_projeto(destino)
    (destino / ".gitignore").write_text(GITIGNORE, encoding="utf-8")

    arq_proj = destino / "projeto.json"
    if arq_proj.exists() and not forcar:
        p = P.carregar(arq_proj)
    else:
        p = P.carregar(arq_proj)
        p["nome"] = nome or "Novo Terreno"
        if lat is not None: p["localizacao"]["lat"] = float(lat)
        if lon is not None: p["localizacao"]["lon"] = float(lon)
        P.salvar(arq_proj, p)
    escrever_docs_projeto(destino, p)

    if not (destino / ".git").exists():
        dentro_de_repo = any((p / ".git").exists() for p in [destino, *destino.parents])
        if not dentro_de_repo:
            try:
                subprocess.run(["git", "init", "-q", "-b", "main"], cwd=destino, check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
    return destino, p


def atualizar_docs(raiz):
    p = P.carregar(Path(raiz) / "projeto.json")
    P.normalizar(p)
    escrever_docs_projeto(raiz, p)


def status(raiz, como_json=False):
    raiz = Path(raiz).resolve()
    p = P.carregar(raiz / "projeto.json")
    P.normalizar(p)
    gerados = G.listar_gerados(raiz)
    snaps = sorted(x.stem for x in (raiz / "dados" / "snapshots").glob("*.json")) if (raiz / "dados" / "snapshots").exists() else []
    git_info = {}
    if (raiz / ".git").exists():
        try:
            branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=raiz, text=True,
                                             stderr=subprocess.DEVNULL).strip()
            mud = subprocess.check_output(["git", "status", "--porcelain"], cwd=raiz, text=True,
                                          stderr=subprocess.DEVNULL).strip().splitlines()
            git_info = {"branch": branch, "alterados": len(mud)}
        except Exception:
            git_info = {"branch": "(sem commits)", "alterados": 0}
    if como_json:
        return json.dumps({
            "raiz": str(raiz), "nome": p.get("nome"), "resumo": P.resumo(p),
            "gerados": gerados, "snapshots": snaps, "git": git_info,
            "casa_tipo": p["casa"].get("tipo"), "ambientes": len(p["casa"].get("ambientes") or []),
            "propostas": len(p.get("propostas") or []),
            "planta_imagem": p["casa"].get("planta_imagem"),
        }, ensure_ascii=False, indent=2)
    linhas = [P.resumo(p), f"Raiz: {raiz}"]
    linhas.append("Gerados: " + (", ".join(str(g) for g in gerados) if gerados else "nenhum (rode `terreno.py gerar`)"))
    linhas.append("Snapshots: " + (", ".join(snaps) if snaps else "nenhum"))
    if git_info:
        linhas.append(f"Git: branch {git_info.get('branch')} · {git_info.get('alterados')} arquivo(s) alterado(s)")
    return "\n".join(linhas)


def _slug_snapshot(nome):
    return P.slug(nome)


def salvar_snapshot(raiz, nome, commit=False, mensagem=None):
    raiz = Path(raiz).resolve()
    pasta = raiz / "dados" / "snapshots"
    pasta.mkdir(parents=True, exist_ok=True)
    slug = _slug_snapshot(nome)
    p = P.carregar(raiz / "projeto.json")
    P.normalizar(p)
    p.setdefault("_snapshot", {})
    p["_snapshot"] = {"nome": nome, "slug": slug, "salvo_em": datetime.now().isoformat(timespec="seconds")}
    arq = pasta / f"{slug}.json"
    arq.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gerados = G.gerar_tudo(raiz)
    atualizar_docs(raiz)
    saida = [f"Snapshot salvo: {slug} ({arq.relative_to(raiz)})", f"Build atualizado: {len(gerados)} arquivos"]
    if commit:
        msg = mensagem or f"chore(snapshot): salvar versão {nome}"
        try:
            subprocess.run(["git", "add", "-A"], cwd=raiz, check=True)
            subprocess.run(["git", "commit", "-q", "-m", msg], cwd=raiz, check=True)
            saida.append(f"Git: commit '{msg}'")
        except subprocess.CalledProcessError as e:
            saida.append(f"Git: nada a commitar ou falha ({e.returncode})")
    return "\n".join(saida)


def listar_snapshots(raiz):
    pasta = Path(raiz) / "dados" / "snapshots"
    if not pasta.exists():
        return []
    return sorted(x.stem for x in pasta.glob("*.json"))


def remover_snapshot(raiz, nome):
    arq = Path(raiz) / "dados" / "snapshots" / f"{_slug_snapshot(nome)}.json"
    if not arq.exists():
        raise FileNotFoundError(f"Snapshot não encontrado: {arq.name}")
    arq.unlink()
    G.gerar_tudo(raiz)
    return f"Snapshot removido: {arq.stem}"


def _porta_livre(porta):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", porta)) != 0


def _ler_pid(raiz):
    arq = Path(raiz) / ".terreno-servidor.json"
    if arq.exists():
        try:
            return json.loads(arq.read_text())
        except Exception:
            return None
    return None


def abrir(raiz, porta=8765, parar=False, abrir_navegador=True):
    raiz = Path(raiz).resolve()
    info = _ler_pid(raiz)
    if parar:
        if not info:
            return "Servidor não está rodando."
        pid = info.get("pid")
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        (raiz / ".terreno-servidor.json").unlink(missing_ok=True)
        return "Servidor parado."
    if not (raiz / "05_estudos_e_plantas" / "index.html").exists():
        return "Nada gerado ainda. Rode primeiro: python3 ferramentas/terreno.py gerar"
    if info and not _porta_livre(info.get("porta", porta)):
        porta = info.get("porta", porta)
    elif not _porta_livre(porta):
        # procura outra porta
        for p in range(porta, porta + 30):
            if _porta_livre(p):
                porta = p
                break
    else:
        proc = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(porta), "--bind", "127.0.0.1"],
            cwd=str(raiz), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        (raiz / ".terreno-servidor.json").write_text(json.dumps({"pid": proc.pid, "porta": porta}), encoding="utf-8")
        time.sleep(0.35)
    urls = {
        "hub": f"http://127.0.0.1:{porta}/05_estudos_e_plantas/index.html",
        "implantacao": f"http://127.0.0.1:{porta}/05_estudos_e_plantas/2d/implantacao.html",
        "planta": f"http://127.0.0.1:{porta}/05_estudos_e_plantas/2d/planta_baixa.html",
        "editor": f"http://127.0.0.1:{porta}/05_estudos_e_plantas/2d/editor_planta.html",
        "3d": f"http://127.0.0.1:{porta}/05_estudos_e_plantas/3d/index.html",
        "3d_unico": f"http://127.0.0.1:{porta}/05_estudos_e_plantas/3d/standalone.html",
    }
    if abrir_navegador and os.environ.get("DISPLAY") and not os.environ.get("TERRENO_SEM_NAVEGADOR"):
        try:
            import webbrowser
            webbrowser.open(urls["hub"])
        except Exception:
            pass
    return "\n".join(f"{k}: {v}" for k, v in urls.items())
