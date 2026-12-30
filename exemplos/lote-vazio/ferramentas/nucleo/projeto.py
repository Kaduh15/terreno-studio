"""Modelo de dados único do projeto (projeto.json)."""
from __future__ import annotations

import json
import math
import re
from copy import deepcopy
from pathlib import Path

VERSAO = "terreno-studio/1"

PADRAO = {
    "schema": VERSAO,
    "nome": "Novo Terreno",
    "localizacao": {"lat": None, "lon": None, "endereco": "", "fuso": None},
    "orientacao": {"frente": "O", "observacao": ""},
    "terreno": {
        "fonte": "manual",
        "poligono": [],
        "area_m2": None,
        "perimetro_m": None,
        "kml": None,
        "medidas_conferidas": {},
    },
    "casa": {
        "tipo": "vazia",
        "fonte_medidas": "",
        "poligono": [],
        "planta_imagem": None,
        "paredes_m": 0.15,
        "pe_direito_m": 2.80,
        "cobertura": {
            "tipo": "duas_aguas",
            "ridge": "auto",
            "inclinacao_pct": 25,
            "beiral_m": 0.45,
            "altura_cumeeira_m": None,
            "cor": "#b4533a",
        },
        "ambientes": [],
        "portas": [],
        "janelas": [],
    },
    "infraestrutura": [],
    "propostas": [],
    "notas": [],
}

TIPOS_AMBIENTE = {
    "sala": "#eadcc6",
    "cozinha": "#d8e3e8",
    "quarto": "#e6d7e4",
    "banheiro": "#cfe4e0",
    "circulacao": "#efe9dc",
    "servico": "#dfe4d4",
    "garagem": "#d9dde1",
    "varanda": "#e8dccb",
    "externo": "#e3e7dd",
    "default": "#e7e2d7",
}

CORES_AMBIENTE_JS = TIPOS_AMBIENTE


def _merge(base, extra):
    if isinstance(base, dict) and isinstance(extra, dict):
        out = deepcopy(base)
        for k, v in extra.items():
            out[k] = _merge(base[k], v) if k in base else deepcopy(v)
        return out
    return deepcopy(extra)


def carregar(caminho):
    caminho = Path(caminho)
    if not caminho.exists():
        return deepcopy(PADRAO)
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return _merge(PADRAO, dados)


def salvar(caminho, projeto):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    normalizar(projeto)
    caminho.write_text(
        json.dumps(projeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def normalizar(p):
    """Preenche campos ausentes e recalcula áreas/perímetros derivados."""
    base = _merge(PADRAO, p)
    p.clear()
    p.update(base)
    terreno = p["terreno"]
    poly = [list(map(float, pt[:2])) for pt in (terreno.get("poligono") or [])]
    # remove ponto de fechamento repetido
    if len(poly) > 3 and math.dist(poly[0], poly[-1]) < 1e-6:
        poly.pop()
    terreno["poligono"] = poly
    if len(poly) >= 3:
        terreno["area_calculada_m2"] = round(area_poligono(poly), 2)
        terreno["perimetro_calculado_m"] = round(perimetro_poligono(poly), 2)
        if not terreno.get("area_m2"):
            terreno["area_m2"] = terreno["area_calculada_m2"]
        if not terreno.get("perimetro_m"):
            terreno["perimetro_m"] = terreno["perimetro_calculado_m"]
    casa = p["casa"]
    if casa.get("poligono"):
        cp = [list(map(float, pt[:2])) for pt in casa["poligono"]]
        if len(cp) > 3 and math.dist(cp[0], cp[-1]) < 1e-6:
            cp.pop()
        casa["poligono"] = cp
        if len(cp) >= 3:
            casa["area_projecao_m2"] = round(area_poligono(cp), 2)
    ambientes = casa.get("ambientes") or []
    if ambientes:
        total = 0.0
        for a in ambientes:
            a.setdefault("id", slug(a.get("nome", "ambiente")))
            a.setdefault("tipo", "default")
            a["largura"] = float(a.get("largura", 0) or 0)
            a["profundidade"] = float(a.get("profundidade", 0) or 0)
            a["area_m2"] = round(a["largura"] * a["profundidade"], 2)
            total += a["area_m2"]
        casa["area_interna_m2"] = round(total, 2)
        if not casa.get("poligono"):
            xs = [a["x"] for a in ambientes] + [a["x"] + a["largura"] for a in ambientes]
            ys = [a["y"] for a in ambientes] + [a["y"] + a["profundidade"] for a in ambientes]
            if xs and ys:
                casa["bbox_ambientes"] = [min(xs), min(ys), max(xs), max(ys)]
    else:
        casa["area_interna_m2"] = 0.0
    if not casa.get("poligono") and casa.get("bbox_ambientes"):
        x1, y1, x2, y2 = casa["bbox_ambientes"]
        w = float(casa.get("paredes_m", 0.15))
        casa["poligono_estimado"] = [
            [round(x1 - w, 3), round(y1 - w, 3)],
            [round(x2 + w, 3), round(y1 - w, 3)],
            [round(x2 + w, 3), round(y2 + w, 3)],
            [round(x1 - w, 3), round(y2 + w, 3)],
        ]
    if not casa.get("poligono") and casa.get("poligono_estimado"):
        casa["area_projecao_m2"] = round(area_poligono(casa["poligono_estimado"]), 2)
    return p


def slug(texto):
    s = re.sub(r"[^a-z0-9]+", "_", str(texto).lower().strip())
    return s.strip("_") or "item"


def area_poligono(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i][0], pts[i][1]
        x2, y2 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def perimetro_poligono(pts):
    n = len(pts)
    return sum(math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)) if n >= 2 else 0.0


def bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def centroide(pts):
    """Centroide de área (ou média dos vértices se área nula)."""
    a = 0.0
    cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i][0], pts[i][1]
        x2, y2 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        cross = x1 * y2 - x2 * y1
        a += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(a) < 1e-9:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n) if n else (0.0, 0.0)
    return (cx / (3 * a), cy / (3 * a))


def poligono_casa(p):
    casa = p["casa"]
    if casa.get("tipo") == "vazia":
        return []
    if casa.get("poligono"):
        return casa["poligono"]
    return casa.get("poligono_estimado") or []


def frente_vetor(p):
    """Vetor unitário (dx,dy) apontando da casa para a frente (rua)."""
    f = str(p.get("orientacao", {}).get("frente", "O")).strip().upper()[:1]
    return {"O": (-1, 0), "L": (1, 0), "N": (0, 1), "S": (0, -1)}.get(f, (-1, 0))


def resumo(p):
    """Resumo compacto para status e AGENTS."""
    normalizar(p)
    t = p["terreno"]
    c = p["casa"]
    poly = t.get("poligono") or []
    linhas = []
    linhas.append(f"Projeto: {p.get('nome')} ({p.get('schema')})")
    loc = p.get("localizacao") or {}
    if loc.get("lat") is not None:
        linhas.append(f"Coordenadas: {loc['lat']:.6f}, {loc['lon']:.6f}" + (f" · fuso {loc.get('fuso')}" if loc.get("fuso") is not None else ""))
    if poly:
        x1, y1, x2, y2 = bbox(poly)
        linhas.append(
            f"Terreno: {t.get('area_calculada_m2', t.get('area_m2'))} m² · perímetro {t.get('perimetro_calculado_m', t.get('perimetro_m'))} m · "
            f"caixa {x2 - x1:.2f} × {y2 - y1:.2f} m (L-O × S-N) · {len(poly)} vértices · fonte {t.get('fonte')}"
        )
        for k, v in (t.get("medidas_conferidas") or {}).items():
            linhas.append(f"  medido · {k}: {v}")
    else:
        linhas.append("Terreno: sem polígono (importe o KML ou informe as medidas)")
    if c.get("tipo") == "vazia" and not c.get("ambientes"):
        linhas.append("Casa: terreno vazio (sem construção)")
    else:
        extra = f" · {len(c.get('ambientes') or [])} ambientes · {c.get('area_interna_m2', 0)} m² internos" if c.get("ambientes") else ""
        img = f" · imagem {c.get('planta_imagem')}" if c.get("planta_imagem") else ""
        area = c.get("area_projecao_m2")
        linhas.append(f"Casa: {c.get('tipo')}" + (f" · projeção {area} m²" if area else "") + extra + img)
    if p.get("infraestrutura"):
        linhas.append("Infraestrutura: " + ", ".join(i.get("nome", i.get("tipo", "?")) for i in p["infraestrutura"]))
    if p.get("propostas"):
        linhas.append("Propostas: " + ", ".join(i.get("nome", i.get("id", "?")) for i in p["propostas"]))
    pend = [n for n in (p.get("notas") or []) if n.get("status") == "hipotese"]
    if pend:
        linhas.append(f"Hipóteses em aberto: {len(pend)}")
    return "\n".join(linhas)


def encontrar_projeto(inicio="."):
    atual = Path(inicio).resolve()
    for d in [atual, *atual.parents]:
        if (d / "projeto.json").exists():
            return d
    return atual


def carregar_do_diretorio(inicio="."):
    raiz = encontrar_projeto(inicio)
    return raiz, carregar(raiz / "projeto.json")
