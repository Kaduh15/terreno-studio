"""Build determinístico: SVG/PNG 2D, visualizador interativo, modelo 3D e página inicial."""
from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from . import projeto as P
from . import svg2d

AQUI = Path(__file__).resolve().parent
TEMPLATES = AQUI.parent / "templates"
LIBS = AQUI.parent / "libs"


def _ler(nome):
    return (TEMPLATES / nome).read_text(encoding="utf-8")


def _svg_para_png(svg_path, png_path):
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        return False
    try:
        subprocess.run([rsvg, str(svg_path), "-o", str(png_path)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return png_path.exists()
    except Exception:
        return False


def _html_2d(titulo, subtitulo, svg):
    tpl = _ler("visualizador2d.html")
    return (tpl.replace("__TITULO__", titulo).replace("__SUBTITULO__", subtitulo)
            .replace("__SVG__", svg))


def _json_js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _carregar_snapshots(raiz):
    snaps = {}
    pasta = Path(raiz) / "dados" / "snapshots"
    if pasta.exists():
        for arq in sorted(pasta.glob("*.json")):
            try:
                dados = json.loads(arq.read_text(encoding="utf-8"))
                P.normalizar(dados)
                snaps[arq.stem] = dados
            except Exception:
                continue
    return snaps


def gerar_tudo(raiz):
    raiz = Path(raiz).resolve()
    p = P.carregar(raiz / "projeto.json")
    P.normalizar(p)
    P.salvar(raiz / "projeto.json", p)

    dir2d = raiz / "05_estudos_e_plantas" / "2d"
    dir3d = raiz / "05_estudos_e_plantas" / "3d"
    (dir2d).mkdir(parents=True, exist_ok=True)
    (dir3d / "src").mkdir(parents=True, exist_ok=True)
    (dir3d / "libs").mkdir(parents=True, exist_ok=True)
    (raiz / "06_testes_visuais").mkdir(parents=True, exist_ok=True)
    gerados = []

    # 2D Implantação
    svg_imp = svg2d.gerar_implantacao_svg(p)
    imp_svg = dir2d / "implantacao.svg"
    imp_svg.write_text(svg_imp, encoding="utf-8")
    _svg_para_png(imp_svg, dir2d / "implantacao.png")
    sub = f'{len(p["terreno"].get("poligono") or [])} vértices · {p["terreno"].get("area_calculada_m2", p["terreno"].get("area_m2") or 0)} m²'
    (dir2d / "implantacao.html").write_text(
        _html_2d(f'Implantação — {p.get("nome", "Terreno")}', sub, svg_imp), encoding="utf-8")
    gerados += [imp_svg, dir2d / "implantacao.html"]

    # 2D Planta baixa
    svg_pl = svg2d.gerar_planta_svg(p, raiz)
    pl_svg = dir2d / "planta_baixa.svg"
    pl_svg.write_text(svg_pl, encoding="utf-8")
    _svg_para_png(pl_svg, dir2d / "planta_baixa.png")
    casa = p["casa"]
    sub_pl = f'{len(casa.get("ambientes") or [])} ambientes · {casa.get("area_interna_m2", 0)} m² internos'
    (dir2d / "planta_baixa.html").write_text(
        _html_2d(f'Planta baixa — {p.get("nome", "Terreno")}', sub_pl, svg_pl), encoding="utf-8")
    gerados += [pl_svg, dir2d / "planta_baixa.html"]

    # Editor de planta baixa (sem dependência do Penpot)
    editor_html = (_ler("editor_planta.html")
                   .replace("__NOME__", html.escape(str(p.get("nome", "Terreno"))))
                   .replace("__PROJETO_JSON__", _json_js(p)))
    (dir2d / "editor_planta.html").write_text(editor_html, encoding="utf-8")
    gerados.append(dir2d / "editor_planta.html")

    # 3D modular
    for origem, destino in [
        (TEMPLATES / "visualizador3d.css", dir3d / "styles.css"),
        (TEMPLATES / "visualizador3d.js", dir3d / "src" / "app.js"),
        (LIBS / "three.min.js", dir3d / "libs" / "three.min.js"),
        (LIBS / "LICENSE-three.txt", dir3d / "libs" / "LICENSE-three.txt"),
    ]:
        shutil.copyfile(origem, destino)
    snaps = _carregar_snapshots(raiz)
    modelo = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "projeto": p,
        "snapshots": snaps,
    }
    modelo_js = "window.MODELO = " + _json_js(modelo) + ";\n"
    (dir3d / "src" / "modelo.js").write_text(modelo_js, encoding="utf-8")
    titulo = p.get("nome") or "Terreno"
    html3d = _ler("visualizador3d.html").replace("__TITULO__", f"{titulo} · Modelo 3D")
    (dir3d / "index.html").write_text(html3d, encoding="utf-8")

    # 3D standalone
    css = (dir3d / "styles.css").read_text(encoding="utf-8")
    three = (dir3d / "libs" / "three.min.js").read_text(encoding="utf-8")
    app = (dir3d / "src" / "app.js").read_text(encoding="utf-8")

    def inline_js(txt):
        return txt.replace("</script", "<\\/script")

    standalone = _ler("visualizador3d.html").replace("__TITULO__", f"{titulo} · Modelo 3D")
    standalone = standalone.replace('<link rel="stylesheet" href="styles.css">', "<style>\n" + css + "\n</style>")
    standalone = standalone.replace('<script src="libs/three.min.js"></script>', "<script>\n" + inline_js(three) + "\n</script>")
    standalone = standalone.replace('<script src="src/modelo.js"></script>', "<script>\n" + inline_js(modelo_js) + "\n</script>")
    standalone = standalone.replace('<script src="src/app.js"></script>', "<script>\n" + inline_js(app) + "\n</script>")
    (dir3d / "standalone.html").write_text(standalone, encoding="utf-8")
    gerados += [dir3d / "index.html", dir3d / "standalone.html"]

    # Hub
    hub = _ler("hub.html")
    t = p["terreno"]
    c = p["casa"]
    area_t = t.get("area_calculada_m2") or t.get("area_m2") or 0
    tipo_casa = "Terreno vazio" if (c.get("tipo") == "vazia" and not c.get("ambientes")) else {
        "existente": "Casa existente", "projetada": "Casa projetada"}.get(c.get("tipo"), c.get("tipo") or "Casa")
    cards = [
        ("Implantação 2D", f"Terreno {area_t:.2f} m² · lote e entorno", "2d/implantacao.html", "Abrir planta interativa", "2d/implantacao.png", ""),
        ("Planta baixa", f"{tipo_casa} · {c.get('area_interna_m2', 0):.2f} m² internos · {len(c.get('ambientes') or [])} ambientes", "2d/planta_baixa.html", "Abrir planta baixa", "2d/planta_baixa.png", ""),
        ("Editor de planta baixa", "Monte os ambientes no navegador, sem Penpot, e exporte quartos.json", "2d/editor_planta.html", "Abrir editor", None, "EDITAR"),
        ("Modelo 3D", "Órbita, cômodos, propostas e sol", "3d/index.html", "Abrir 3D interativo", None, "3D"),
        ("3D arquivo único", "Para abrir no celular sem servidor", "3d/standalone.html", "Abrir versão única", None, "3D"),
    ]
    cards_html = ""
    for titulo_c, desc, link, cta, img, badge in cards:
        thumb = f'<img src="{img}" alt="">' if img else f'<div class="sem-img">{badge}</div>'
        cards_html += f'''<a class="card" href="{link}">
          <div class="thumb">{thumb}</div>
          <div class="card-body"><h2>{titulo_c}</h2><p>{desc}</p><span>{cta} →</span></div>
        </a>'''
    snaps_html = "".join(f"<li>{k}</li>" for k in snaps) or "<li>Nenhuma versão salva ainda.</li>"
    notas_html = "".join(
        f'<li class="{n.get("status", "estimativa")}">{n.get("texto", "")}</li>' if isinstance(n, dict) else f"<li>{n}</li>"
        for n in (p.get("notas") or [])[:8]
    ) or "<li>Sem notas.</li>"
    loc = p.get("localizacao") or {}
    coord = f'{loc["lat"]:.6f}, {loc["lon"]:.6f}' if loc.get("lat") is not None else "sem coordenadas"
    hub = (hub.replace("__NOME__", str(p.get("nome", "Terreno")))
           .replace("__COORD__", coord)
           .replace("__CARDS__", cards_html)
           .replace("__SNAPSHOTS__", snaps_html)
           .replace("__NOTAS__", notas_html)
           .replace("__GERADO__", datetime.now().strftime("%d/%m/%Y %H:%M")))
    (raiz / "05_estudos_e_plantas" / "index.html").write_text(hub, encoding="utf-8")
    gerados.append(raiz / "05_estudos_e_plantas" / "index.html")
    return gerados


def listar_gerados(raiz):
    raiz = Path(raiz)
    itens = [
        "05_estudos_e_plantas/index.html",
        "05_estudos_e_plantas/2d/implantacao.html",
        "05_estudos_e_plantas/2d/implantacao.svg",
        "05_estudos_e_plantas/2d/implantacao.png",
        "05_estudos_e_plantas/2d/planta_baixa.html",
        "05_estudos_e_plantas/2d/planta_baixa.svg",
        "05_estudos_e_plantas/2d/editor_planta.html",
        "05_estudos_e_plantas/2d/planta_baixa.png",
        "05_estudos_e_plantas/3d/index.html",
        "05_estudos_e_plantas/3d/standalone.html",
    ]
    return [rel for rel in itens if (raiz / rel).exists()]
