"""Geração dos desenhos 2D (implantação e planta baixa) em SVG a partir de projeto.json."""
from __future__ import annotations

import base64
import json
import math
from datetime import datetime
from pathlib import Path

from . import projeto as P

FONT = "'DejaVu Sans', 'Liberation Sans', Arial, sans-serif"


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def num(v, d=2):
    return f"{v:.{d}f}".rstrip("0").rstrip(".")


def br(v, d=2):
    return f"{float(v):.{d}f}".replace(".", ",")


def m(v, d=2):
    return br(v, d) + " m"


def m2(v):
    return f"{v:.2f}".replace(".", ",") + " m²"


def wrap(texto, largura=40):
    palavras = str(texto).split()
    linhas, atual = [], ""
    for p in palavras:
        if len(atual) + len(p) + 1 > largura and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = (atual + " " + p).strip()
    if atual:
        linhas.append(atual)
    return linhas


class Vista:
    def __init__(self, caixa, ret, pad=105):
        x1, y1, x2, y2 = caixa
        self.x1, self.y1, self.x2, self.y2 = x1, y1, x2, y2
        rx, ry, rw, rh = ret
        self.rect = ret
        bw = max(x2 - x1, 0.5)
        bh = max(y2 - y1, 0.5)
        self.s = min((rw - 2 * pad) / bw, (rh - 2 * pad) / bh)
        self.ox = rx + rw / 2 - (x1 + x2) / 2 * self.s
        self.oy = ry + rh / 2 + (y1 + y2) / 2 * self.s
        self.rect = ret

    def pt(self, x, y):
        return (self.ox + x * self.s, self.oy - y * self.s)

    def pts(self, poly):
        return " ".join(f"{self.ox + x * self.s:.2f},{self.oy - y * self.s:.2f}" for x, y in poly)

    def rect_box(self, x, y, w, h):
        px, py = self.pt(x, y + h)
        return px, py, w * self.s, h * self.s


def _pill(x, y, texto, cor="#0f172a", bg="#ffffff", fs=11, peso=700, ancora="middle", opac=0.94):
    w = len(texto) * fs * 0.58 + 14
    h = fs + 8
    if ancora == "middle":
        rx = x - w / 2
    elif ancora == "start":
        rx = x
    else:
        rx = x - w
    return (
        f'<rect x="{rx:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4" '
        f'fill="{bg}" fill-opacity="{opac}" stroke="#cbd5e1" stroke-width="0.6"/>'
        f'<text x="{x:.1f}" y="{y + fs * 0.35:.1f}" text-anchor="{ancora}" font-size="{fs}" '
        f'font-weight="{peso}" fill="{cor}" font-family="{FONT}">{esc(texto)}</text>'
    )


def _sun_icon(cx, cy, r=10, cor="#d97706"):
    partes = [f'<circle cx="{cx}" cy="{cy}" r="{r * 0.45:.1f}" fill="{cor}"/>']
    for k in range(8):
        a = k * math.pi / 4
        x1, y1 = cx + math.cos(a) * r * 0.65, cy + math.sin(a) * r * 0.65
        x2, y2 = cx + math.cos(a) * r, cy + math.sin(a) * r
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{cor}" stroke-width="1.6" stroke-linecap="round"/>')
    return "".join(partes)


def _north(cx, cy, r=30):
    return f'''<g transform="translate({cx},{cy})">
      <circle r="{r}" fill="#ffffff" fill-opacity="0.9" stroke="#94a3b8" stroke-width="1"/>
      <path d="M0,-{r - 8} L7,4 L0,0 L-7,4 Z" fill="#0f766e"/>
      <text x="0" y="{-r + 2}" text-anchor="middle" font-size="9" font-weight="700" fill="#0f766e" font-family="{FONT}">N</text>
      <text x="{r - 3}" y="4" text-anchor="end" font-size="8" fill="#64748b" font-family="{FONT}">L</text>
      <text x="0" y="{r - 2}" text-anchor="middle" font-size="8" fill="#64748b" font-family="{FONT}">S</text>
      <text x="{-r + 3}" y="4" text-anchor="start" font-size="8" fill="#64748b" font-family="{FONT}">O</text>
    </g>'''


def _scale_bar(v, x, y):
    opcoes = [1, 2, 5, 10, 20, 50, 100]
    alvo = 120 / v.s
    comp = min(opcoes, key=lambda o: abs(o - alvo) if o >= alvo * 0.55 else 1e9)
    comp = min(opcoes, key=lambda o: abs(o - alvo))
    largura = comp * v.s
    seg = largura / 2
    partes = [f'<g transform="translate({x},{y})">']
    for i in range(2):
        partes.append(f'<rect x="{i * seg:.1f}" y="0" width="{seg:.1f}" height="7" fill="{"#0f172a" if i == 0 else "#ffffff"}" stroke="#0f172a" stroke-width="1"/>')
    for i, lbl in enumerate(["0", num(comp / 2, 1), f"{num(comp, 1)} m"]):
        partes.append(f'<text x="{i * seg:.1f}" y="-6" text-anchor="{"start" if i == 0 else ("middle" if i == 1 else "end")}" font-size="9.5" font-weight="600" fill="#0f172a" font-family="{FONT}">{lbl}</text>')
    partes.append("</g>")
    return "".join(partes)


def _dim_linha(p1, p2, texto, cor="#475569", dash="", offset=0.0, vertical=False):
    """Linha de cota entre dois pontos em px, com ticks e texto."""
    x1, y1 = p1
    x2, y2 = p2
    d = f' stroke-dasharray="{dash}"' if dash else ""
    partes = [f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{cor}" stroke-width="1.1"{d}/>']
    if vertical:
        for yy in (y1, y2):
            partes.append(f'<line x1="{x1 - 5:.1f}" y1="{yy:.1f}" x2="{x1 + 5:.1f}" y2="{yy:.1f}" stroke="{cor}" stroke-width="1.5"/>')
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        partes.append(f'<g transform="translate({mx - 8:.1f},{my:.1f}) rotate(-90)">{_pill(0, 0, texto, cor=cor, fs=10.5)}</g>')
    else:
        for xx in (x1, x2):
            partes.append(f'<line x1="{xx:.1f}" y1="{y1 - 5:.1f}" x2="{xx:.1f}" y2="{y1 + 5:.1f}" stroke="{cor}" stroke-width="1.5"/>')
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        partes.append(_pill(mx, my, texto, cor=cor, fs=10.5))
    return "".join(partes)


def _coords_titulo(p):
    loc = p.get("localizacao") or {}
    if loc.get("lat") is not None:
        return f"Coordenadas {loc['lat']:.6f}, {loc['lon']:.6f}"
    return "Coordenadas não informadas"


def _data_agora():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


# ---------------------------------------------------------------------------
# Implantação
# ---------------------------------------------------------------------------

def gerar_implantacao_svg(p):
    P.normalizar(p)
    t_mc = p["terreno"].get("medidas_conferidas") or {}
    W, H = 1600, 1040
    margem = 16
    map_rect = (32, 104, 1200, 900)
    painel = (1248, 104, 320, 900)
    out = [f'<svg id="site-plan-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">']
    out.append('''<defs>
      <pattern id="hatchCasa" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line x1="0" y1="0" x2="0" y2="8" stroke="#9a5b3a" stroke-width="1.1" stroke-opacity="0.4"/>
      </pattern>
      <pattern id="hatchFossa" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line x1="0" y1="0" x2="0" y2="6" stroke="#b91c1c" stroke-width="1.1" stroke-opacity="0.55"/>
        <line x1="0" y1="0" x2="6" y2="0" stroke="#b91c1c" stroke-width="1.1" stroke-opacity="0.55"/>
      </pattern>
      <clipPath id="clipMapa"><rect x="32" y="104" width="1200" height="900" rx="6"/></clipPath>
    </defs>''')
    out.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#f1f5f9"/>')
    out.append(f'<rect x="{margem}" y="{margem}" width="{W - 2 * margem}" height="{H - 2 * margem}" rx="10" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>')

    # Cabeçalho
    out.append(f'<text x="36" y="50" font-size="22" font-weight="700" fill="#0f172a">IMPLANTAÇÃO — {esc(str(p.get("nome", "Terreno")).upper())}</text>')
    sub = f'{_coords_titulo(p)} · Base KML Google Earth'
    if p["terreno"].get("kml"):
        sub += f' · placemark {p["terreno"]["kml"].get("placemark")}'
    out.append(f'<text x="36" y="74" font-size="12.5" fill="#475569">{esc(sub)}</text>')
    frente = str(p.get("orientacao", {}).get("frente", "O")).upper()[:1]
    frente_txt = {"O": "Oeste", "L": "Leste", "N": "Norte", "S": "Sul"}.get(frente, frente)
    out.append(f'<rect x="1224" y="30" width="160" height="42" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>')
    out.append(f'<text x="1236" y="47" font-size="9.5" font-weight="700" fill="#64748b" letter-spacing="0.6">ORIENTAÇÃO</text>')
    out.append(f'<text x="1236" y="63" font-size="12" font-weight="700" fill="#0f172a">Frente {frente_txt}</text>')
    out.append(f'<rect x="1404" y="30" width="164" height="42" rx="6" fill="#ecfdf5" stroke="#99f6e4"/>')
    out.append(f'<text x="1416" y="47" font-size="9.5" font-weight="700" fill="#0f766e" letter-spacing="0.6">FONTE</text>')
    fonte_badge = "KML + medidas" if t_mc else ("KML Google Earth" if p["terreno"].get("fonte") == "kml" else "Medidas manuais")
    out.append(f'<text x="1416" y="63" font-size="12" font-weight="700" fill="#0f766e">{fonte_badge}</text>')

    # Fundo do mapa
    out.append(f'<rect x="32" y="104" width="1200" height="900" rx="6" fill="#fbfcfa" stroke="#e2e8f0"/>')
    out.append(f'<rect x="{painel[0]}" y="{painel[1]}" width="{painel[2]}" height="{painel[3]}" rx="8" fill="#f8fafc" stroke="#e2e8f0"/>')

    poly = p["terreno"].get("poligono") or []
    if len(poly) < 3:
        out.append(f'<text x="632" y="500" text-anchor="middle" font-size="20" font-weight="700" fill="#334155">Nenhum polígono do terreno ainda</text>')
        out.append(f'<text x="632" y="530" text-anchor="middle" font-size="13" fill="#64748b">Importe o KML do Google Earth: python3 ferramentas/terreno.py kml arquivo.kml</text>')
        out.append('</svg>')
        return "".join(out)

    caixa = P.bbox(poly)
    v = Vista(caixa, map_rect, pad=124)
    x1, y1, x2, y2 = caixa

    out.append('<g clip-path="url(#clipMapa)">')
    # Grade métrica
    out.append('<g data-layer="grade">')
    out.append(f'<rect x="32" y="104" width="1200" height="900" fill="#fbfcfa"/>')
    gx0, gx1 = math.floor(x1), math.ceil(x2)
    gy0, gy1 = math.floor(y1), math.ceil(y2)
    for gx in range(gx0, gx1 + 1):
        px, _ = v.pt(gx, 0)
        major = gx % 5 == 0
        out.append(f'<line x1="{px:.1f}" y1="104" x2="{px:.1f}" y2="1004" stroke="{"#cbd5e1" if major else "#eef2f6"}" stroke-width="{1 if major else 0.6}"/>')
        if major:
            out.append(f'<text x="{px:.1f}" y="996" text-anchor="middle" font-size="8.5" fill="#94a3b8">{gx} m</text>')
    for gy in range(gy0, gy1 + 1):
        _, py = v.pt(0, gy)
        major = gy % 5 == 0
        out.append(f'<line x1="32" y1="{py:.1f}" x2="1232" y2="{py:.1f}" stroke="{"#cbd5e1" if major else "#eef2f6"}" stroke-width="{1 if major else 0.6}"/>')
        if major:
            out.append(f'<text x="40" y="{py - 3:.1f}" font-size="8.5" fill="#94a3b8">{gy} m</text>')
    out.append('</g>')

    # Terreno
    out.append(f'<polygon points="{v.pts(poly)}" fill="#eef5ea" stroke="#1f2937" stroke-width="2.4" stroke-linejoin="round"/>')
    out.append('<g data-layer="cotas">')
    # comprimentos das arestas
    cx0, cy0 = P.centroide(poly)
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        d = math.dist(a, b)
        if d < 0.05:
            continue
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        px, py = v.pt(mx, my)
        # normal externa
        nx, ny = -(b[1] - a[1]), (b[0] - a[0])
        ln = math.hypot(nx, ny) or 1
        nx, ny = nx / ln, ny / ln
        if (mx - cx0) * nx + (my - cy0) * ny < 0:
            nx, ny = -nx, -ny
        lx = px + nx * 20
        ly = py - ny * 20
        out.append(_pill(lx, ly, m(d), cor="#334155", bg="#ffffff", fs=10.5))
    # vértices
    for x, y in poly:
        px, py = v.pt(x, y)
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="#ffffff" stroke="#1f2937" stroke-width="1.6"/>')
    # dimensões gerais
    p_tl = v.pt(x1, y2)
    p_tr = v.pt(x2, y2)
    p_bl = v.pt(x1, y1)
    p_br = v.pt(x2, y1)
    y_dim = p_tl[1] - 58
    for px in (p_tl[0], p_tr[0]):
        out.append(f'<line x1="{px:.1f}" y1="{y_dim - 6:.1f}" x2="{px:.1f}" y2="{p_tl[1] - 6:.1f}" stroke="#cbd5e1" stroke-width="0.9" stroke-dasharray="3,2"/>')
    out.append(_dim_linha((p_tl[0], y_dim), (p_tr[0], y_dim), f"largura L-O {m(x2 - x1)}", cor="#475569"))
    x_dim = p_tl[0] - 62
    for py in (p_tl[1], p_bl[1]):
        out.append(f'<line x1="{x_dim - 6:.1f}" y1="{py:.1f}" x2="{p_tl[0] - 6:.1f}" y2="{py:.1f}" stroke="#cbd5e1" stroke-width="0.9" stroke-dasharray="3,2"/>')
    out.append(_dim_linha((x_dim, p_tl[1]), (x_dim, p_bl[1]), f"profundidade S-N {m(y2 - y1)}", cor="#475569", vertical=True))
    out.append('</g>')

    # Propostas
    if p.get("propostas"):
        out.append('<g data-layer="propostas">')
        for pr in p["propostas"]:
            pts = [list(map(float, q[:2])) for q in (pr.get("poligono") or [])]
            if len(pts) < 3:
                continue
            cor = pr.get("cor", "#2563eb")
            out.append(f'<polygon points="{v.pts(pts)}" fill="{cor}" fill-opacity="0.18" stroke="{cor}" stroke-width="1.8" stroke-dasharray="6,4"/>')
            cc = P.centroide(pts)
            px, py = v.pt(*cc)
            out.append(_pill(px, py, pr.get("nome", pr.get("id", "Proposta")), cor=cor, fs=10.5))
        out.append('</g>')

    # Casa
    casa = p["casa"]
    cp = P.poligono_casa(p)
    rooms = casa.get("ambientes") or []
    if casa.get("tipo") != "vazia" and (cp or rooms):
        out.append('<g data-layer="casa">')
        if cp:
            out.append(f'<polygon points="{v.pts(cp)}" fill="{"#f3e8dc" if rooms else "url(#hatchCasa)"}" fill-opacity="{0.95 if rooms else 1}" stroke="#7c2d12" stroke-width="1.8"/>')
        if rooms:
            for a in rooms:
                rx, ry, rw, rh = v.rect_box(a["x"], a["y"], a["largura"], a["profundidade"])
                fill = P.TIPOS_AMBIENTE.get(a.get("tipo", "default"), P.TIPOS_AMBIENTE["default"])
                out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{fill}" fill-opacity="0.85" stroke="#8a5a3b" stroke-width="0.9"/>')
                if rw > 42 and rh > 20:
                    fs = max(7.0, min(10.0, min(rw, rh) * 0.22))
                    out.append(f'<text x="{rx + rw / 2:.1f}" y="{ry + rh / 2 + 3:.1f}" text-anchor="middle" font-size="{fs:.1f}" font-weight="600" fill="#5b3a24">{esc(a.get("nome", ""))}</text>')
            cc = P.centroide(cp) if cp else P.centroide([[a["x"], a["y"]] for a in rooms])
        elif cp:
            cc = P.centroide(cp)
        else:
            cc = (0, 0)
        if cp:
            px, py = v.pt(*cc)
            rotulo = "Casa existente" if casa.get("tipo") == "existente" else "Casa projetada"
            if casa.get("area_projecao_m2"):
                rotulo += f" · {m2(casa['area_projecao_m2'])}"
            out.append(_pill(px, py, rotulo, cor="#7c2d12", fs=10.5))
        out.append('</g>')

    # Infraestrutura
    if p.get("infraestrutura"):
        out.append('<g data-layer="infra">')
        for item in p["infraestrutura"]:
            tipo = item.get("tipo", "linha")
            if tipo in ("linha", "canal") and item.get("polilinha"):
                pts_m = item["polilinha"]
                larg = max(1.6, float(item.get("largura_m", 1.0)) * v.s)
                pts_px = [v.pt(*q[:2]) for q in pts_m]
                d = "M " + " L ".join(f"{px:.1f},{py:.1f}" for px, py in pts_px)
                out.append(f'<path d="{d}" fill="none" stroke="#7dd3fc" stroke-width="{larg + 3:.1f}" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.85"/>')
                out.append(f'<path d="{d}" fill="none" stroke="#0284c7" stroke-width="{max(1.4, larg):.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
                mid = pts_px[len(pts_px) // 2]
                out.append(_pill(mid[0], mid[1] - larg / 2 - 12, item.get("nome", "Canal"), cor="#0369a1", fs=10))
            elif tipo == "fossa":
                w = float(item.get("largura_m", item.get("comprimento_m", 1.5)))
                h = float(item.get("profundidade_m", 2.0))
                x = float(item.get("x", 0)) - w / 2
                y = float(item.get("y", 0)) - h / 2
                rx, ry, rw, rh = v.rect_box(x, y, w, h)
                out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="url(#hatchFossa)" stroke="#b91c1c" stroke-width="1.5" stroke-dasharray="4,3"/>')
                out.append(_pill(rx + rw / 2, ry - 12, item.get("nome", "Fossa"), cor="#b91c1c", fs=10))
            elif tipo == "ponto":
                px, py = v.pt(float(item.get("x", 0)), float(item.get("y", 0)))
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="#f59e0b" stroke="#ffffff" stroke-width="1.8"/>')
                out.append(_pill(px + 58, py - 10, item.get("nome", "Ponto"), cor="#92400e", fs=10))
        out.append('</g>')

    # Sol / norte
    out.append('<g data-layer="sol">')
    out.append(_north(1186, 162, 30))
    out.append(_sun_icon(1206, 530, 11) + _pill(1222, 558, "Nascente · Leste", cor="#b45309", fs=9.5, ancora="end"))
    out.append(_sun_icon(54, 530, 11) + _pill(38, 558, "Poente · Oeste", cor="#b45309", fs=9.5, ancora="start"))
    out.append('</g>')
    out.append(_scale_bar(v, 1090, 972))
    out.append('</g>')  # clip

    # Painel lateral
    px0, py0, pw = painel[0] + 18, painel[1] + 24, painel[2] - 36
    t = p["terreno"]
    mc = t.get("medidas_conferidas") or {}
    area_t = mc.get("area_m2") or t.get("area_calculada_m2") or t.get("area_m2") or 0
    per_t = mc.get("perimetro_m") or t.get("perimetro_calculado_m") or t.get("perimetro_m") or 0
    out.append(f'<text x="{px0}" y="{py0}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">RESUMO DO TERRENO</text>')
    out.append(f'<text x="{px0}" y="{py0 + 34}" font-size="28" font-weight="700" fill="#0f172a">{br(area_t, 2)} <tspan font-size="13" font-weight="600" fill="#475569">m²</tspan></text>')
    out.append(f'<text x="{px0}" y="{py0 + 52}" font-size="11" fill="#475569">Perímetro {m(per_t)} · {len(poly)} vértices</text>')
    y = py0 + 78
    linhas_info = [
        ("Largura L-O (caixa)", m(x2 - x1)),
        ("Profundidade S-N", m(y2 - y1)),
        ("Fonte", "KML Google Earth" if t.get("fonte") == "kml" else "Manual"),
    ]
    for k, vv in (t.get("medidas_conferidas") or {}).items():
        linhas_info.append((f"Medido · {k.replace('_', ' ')}", str(vv)))
    for k, vv in linhas_info:
        out.append(f'<text x="{px0}" y="{y}" font-size="10" fill="#64748b">{esc(k)}</text>')
        out.append(f'<text x="{px0 + pw}" y="{y}" text-anchor="end" font-size="10.5" font-weight="600" fill="#0f172a">{esc(vv)}</text>')
        out.append(f'<line x1="{px0}" y1="{y + 7}" x2="{px0 + pw}" y2="{y + 7}" stroke="#e2e8f0" stroke-width="0.8"/>')
        y += 24

    arestas = ((t.get("kml") or {}).get("arestas") or [])
    if arestas:
        y += 8
        out.append(f'<text x="{px0}" y="{y}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">ARESTAS DO TERRENO</text>')
        y += 16
        for i_e, e in enumerate(arestas[:10]):
            if y > 930:
                break
            out.append(f'<text x="{px0}" y="{y}" font-size="9.5" fill="#64748b">Lado {i_e + 1} · {e.get("rumo", "")}</text>')
            out.append(f'<text x="{px0 + pw}" y="{y}" text-anchor="end" font-size="9.8" font-weight="600" fill="#334155">{m(e.get("metros", 0))} · {br(e.get("azimute", 0), 0)}°</text>')
            y += 15

    y += 12
    out.append(f'<text x="{px0}" y="{y}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">CASA</text>')
    y += 20
    if casa.get("tipo") == "vazia" and not rooms:
        out.append(f'<text x="{px0}" y="{y}" font-size="11" fill="#475569">Terreno vazio, sem construção.</text>')
        y += 18
    else:
        if casa.get("area_projecao_m2"):
            area_proj = m2(casa["area_projecao_m2"])
            out.append(f'<text x="{px0}" y="{y}" font-size="11" fill="#334155">Projeção: <tspan font-weight="700">{area_proj}</tspan></text>')
            y += 18
        if rooms:
            out.append(f'<text x="{px0}" y="{y}" font-size="11" fill="#334155">Área interna: <tspan font-weight="700">{m2(casa.get("area_interna_m2", 0))}</tspan> · {len(rooms)} ambientes</text>')
            y += 18
        fonte_casa = str(casa.get("fonte_medidas") or "não informada")
        if len(fonte_casa) > 38:
            fonte_casa = fonte_casa[:37] + "…"
        out.append(f'<text x="{px0}" y="{y}" font-size="10" fill="#64748b">Fonte: {esc(fonte_casa)}</text>')
        y += 20

    # Legenda
    y += 8
    out.append(f'<text x="{px0}" y="{y}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">LEGENDA</text>')
    y += 18
    legenda = [
        ("#eef5ea", "#1f2937", "Terreno (polígono)"),
        ("#f3e8dc", "#7c2d12", "Casa / ambientes"),
        ("url(#hatchFossa)", "#b91c1c", "Fossa / infra"),
        ("#7dd3fc", "#0284c7", "Linha / canal"),
    ]
    for fill, stroke, txt in legenda:
        out.append(f'<rect x="{px0}" y="{y - 9}" width="14" height="10" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
        out.append(f'<text x="{px0 + 22}" y="{y}" font-size="10" fill="#334155">{txt}</text>')
        y += 17

    # Notas
    if p.get("notas"):
        y += 10
        out.append(f'<text x="{px0}" y="{y}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">NOTAS</text>')
        y += 16
        cores = {"medida": "#0f766e", "estimativa": "#b45309", "hipotese": "#64748b"}
        for nota in p["notas"][:6]:
            txt = nota.get("texto", "") if isinstance(nota, dict) else str(nota)
            status = nota.get("status", "estimativa") if isinstance(nota, dict) else "estimativa"
            cor = cores.get(status, "#64748b")
            for ln in wrap(txt, 40)[:3]:
                if y > 960:
                    break
                out.append(f'<circle cx="{px0 + 4}" cy="{y - 4}" r="3" fill="{cor}"/>')
                out.append(f'<text x="{px0 + 13}" y="{y}" font-size="9.3" fill="#475569">{esc(ln)}</text>')
                y += 13
            y += 4

    out.append(f'<text x="{px0}" y="984" font-size="8.5" fill="#94a3b8">terreno-studio · gerado em {_data_agora()}</text>')
    out.append(f'<text x="{px0}" y="998" font-size="8.5" fill="#94a3b8">Planejamento visual — conferir medidas em campo.</text>')
    out.append(f'<rect x="32" y="104" width="1200" height="900" rx="6" fill="none" stroke="#cbd5e1"/>')
    out.append('</svg>')
    svg = "".join(out)
    # atributos de calibração para a trena do visualizador interativo
    svg = svg.replace(
        'id="site-plan-svg"',
        f'id="site-plan-svg" data-ox="{v.ox:.4f}" data-oy="{v.oy:.4f}" data-scale="{v.s:.6f}" data-modo="implantacao"',
        1,
    )
    return svg


# ---------------------------------------------------------------------------
# Planta baixa
# ---------------------------------------------------------------------------

def _imagem_data_uri(caminho):
    caminho = Path(caminho)
    if not caminho.exists():
        return None
    if caminho.stat().st_size > 3_500_000:
        return None
    suf = caminho.suffix.lower()
    mime = "image/png" if suf == ".png" else ("image/jpeg" if suf in (".jpg", ".jpeg") else "image/svg+xml")
    return f"data:{mime};base64," + base64.b64encode(caminho.read_bytes()).decode()


def gerar_planta_svg(p, raiz):
    P.normalizar(p)
    W, H = 1500, 1000
    out = [f'<svg id="floor-plan-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">']
    out.append(f'<rect width="{W}" height="{H}" fill="#f1f5f9"/>')
    out.append(f'<rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="10" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>')
    out.append(f'<text x="36" y="50" font-size="22" font-weight="700" fill="#0f172a">PLANTA BAIXA — {esc(str(p.get("nome", "Terreno")).upper())}</text>')
    casa = p["casa"]
    rooms = casa.get("ambientes") or []
    sub = f'{_coords_titulo(p)} · {len(rooms)} ambientes · {m2(casa.get("area_interna_m2", 0))} internos'
    out.append(f'<text x="36" y="74" font-size="12.5" fill="#475569">{esc(sub)}</text>')

    map_x, map_y, map_w, map_h = 32, 104, 1090, 868
    pan_x, pan_y, pan_w = 1140, 104, 328
    out.append(f'<rect x="{map_x}" y="{map_y}" width="{map_w}" height="{map_h}" rx="6" fill="#fbfcfa" stroke="#e2e8f0"/>')
    out.append(f'<rect x="{pan_x}" y="{pan_y}" width="{pan_w}" height="{map_h}" rx="8" fill="#f8fafc" stroke="#e2e8f0"/>')
    img_caminho = None
    if casa.get("planta_imagem"):
        img_caminho = (Path(raiz) / casa["planta_imagem"]).resolve()
    data_uri = _imagem_data_uri(img_caminho) if img_caminho else None

    if not rooms:
        if data_uri:
            out.append(f'<image href="{data_uri}" x="{map_x + 120}" y="{map_y + 60}" width="{map_w - 240}" height="{map_h - 160}" preserveAspectRatio="xMidYMid meet"/>')
            out.append(f'<text x="{map_x + map_w / 2}" y="{map_y + map_h - 48}" text-anchor="middle" font-size="12.5" fill="#475569">Planta de referência (Penpot). Cadastre os ambientes cotados para gerar a planta vetorial.</text>')
        else:
            out.append(f'<text x="{map_x + map_w / 2}" y="{map_y + map_h / 2 - 26}" text-anchor="middle" font-size="22" font-weight="700" fill="#334155">{"Terreno vazio" if casa.get("tipo") == "vazia" else "Sem ambientes cadastrados"}</text>')
            out.append(f'<text x="{map_x + map_w / 2}" y="{map_y + map_h / 2 + 6}" text-anchor="middle" font-size="13" fill="#64748b">{"Sem planta baixa. Desenhe no Penpot e importe a imagem, ou cadastre os ambientes." if casa.get("tipo") == "vazia" else "Informe largura, profundidade e posição de cada ambiente."}</text>')
            out.append(f'<text x="{map_x + map_w / 2}" y="{map_y + map_h / 2 + 34}" text-anchor="middle" font-size="11.5" fill="#94a3b8" font-family="monospace">python3 ferramentas/terreno.py casa ambientes quartos.json</text>')
        _painel_planta(out, p, pan_x, pan_y, pan_w, None)
        out.append('</svg>')
        return "".join(out)

    # caixa da casa
    cp = P.poligono_casa(p)
    if cp:
        caixa = P.bbox(cp)
    else:
        wx = min(a["x"] for a in rooms)
        wy = min(a["y"] for a in rooms)
        xx = max(a["x"] + a["largura"] for a in rooms)
        xy = max(a["y"] + a["profundidade"] for a in rooms)
        w = float(casa.get("paredes_m", 0.15))
        caixa = (wx - w, wy - w, xx + w, xy + w)
    v = Vista(caixa, (map_x, map_y, map_w, map_h), pad=112)
    x1, y1, x2, y2 = caixa
    out.append('<g clip-path="url(#clipPlanta)">')
    out.append(f'<rect x="{map_x}" y="{map_y}" width="{map_w}" height="{map_h}" fill="#fbfcfa"/>')
    # grade
    out.append('<g data-layer="grade">')
    for gx in range(math.floor(x1), math.ceil(x2) + 1):
        px, _ = v.pt(gx, 0)
        major = gx % 5 == 0
        out.append(f'<line x1="{px:.1f}" y1="{map_y}" x2="{px:.1f}" y2="{map_y + map_h}" stroke="{"#e2e8f0" if major else "#f1f5f9"}" stroke-width="{0.9 if major else 0.5}"/>')
    for gy in range(math.floor(y1), math.ceil(y2) + 1):
        _, py = v.pt(0, gy)
        major = gy % 5 == 0
        out.append(f'<line x1="{map_x}" y1="{py:.1f}" x2="{map_x + map_w}" y2="{py:.1f}" stroke="{"#e2e8f0" if major else "#f1f5f9"}" stroke-width="{0.9 if major else 0.5}"/>')
    out.append('</g>')

    paredes = float(casa.get("paredes_m", 0.15) or 0.15)
    out.append('<g data-layer="casa">')
    if cp:
        out.append(f'<polygon points="{v.pts(cp)}" fill="#334155" stroke="#0f172a" stroke-width="1.4"/>')
    else:
        bx1, by1, bx2, by2 = caixa
        rx1, ry1, rw, rh = v.rect_box(bx1, by1, bx2 - bx1, by2 - by1)
        out.append(f'<rect x="{rx1:.1f}" y="{ry1:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="#334155" stroke="#0f172a" stroke-width="1.4"/>')
    for a in rooms:
        rx, ry, rw, rh = v.rect_box(a["x"], a["y"], a["largura"], a["profundidade"])
        fill = P.TIPOS_AMBIENTE.get(a.get("tipo", "default"), P.TIPOS_AMBIENTE["default"])
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{fill}" stroke="#334155" stroke-width="0.9"/>')
        cx, cy = rx + rw / 2, ry + rh / 2
        nome = a.get("nome", "")
        area = a.get("area_m2", a["largura"] * a["profundidade"])
        dims = f'{br(a["largura"], 2)} × {br(a["profundidade"], 2)} m'
        if rw > 110 and rh > 64:
            out.append(f'<text x="{cx:.1f}" y="{cy - 10:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b">{esc(nome)}</text>')
            out.append(f'<text x="{cx:.1f}" y="{cy + 8:.1f}" text-anchor="middle" font-size="10.5" fill="#475569">{dims.replace(".", ",")}</text>')
            out.append(f'<text x="{cx:.1f}" y="{cy + 24:.1f}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#475569">{m2(area)}</text>')
        elif rw > 46 and rh > 26:
            out.append(f'<text x="{cx:.1f}" y="{cy - 2:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="#1e293b">{esc(nome)}</text>')
            out.append(f'<text x="{cx:.1f}" y="{cy + 12:.1f}" text-anchor="middle" font-size="9" fill="#475569">{m2(area)}</text>')
        else:
            out.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-size="7.5" font-weight="600" fill="#1e293b">{esc(nome)}</text>')
    out.append('</g>')

    # Aberturas
    out.append('<g data-layer="aberturas">')
    for porta in casa.get("portas") or []:
        try:
            dx, dy = float(porta["x"]), float(porta["y"])
            larg = float(porta.get("largura", 0.8))
            parede = porta.get("parede", "h")
            sentido = float(porta.get("sentido", 1 if parede == "h" else -1))
        except (KeyError, ValueError):
            continue
        px, py = v.pt(dx, dy)
        if parede == "h":
            wpx, hpx = larg * v.s, max(4.0, paredes * v.s + 3)
            out.append(f'<rect x="{px - wpx / 2:.1f}" y="{py - hpx / 2:.1f}" width="{wpx:.1f}" height="{hpx:.1f}" fill="#ffffff"/>')
            hinge_x = px - wpx / 2
            leaf_end = (hinge_x, py - sentido * wpx)
            out.append(f'<line x1="{hinge_x:.1f}" y1="{py:.1f}" x2="{leaf_end[0]:.1f}" y2="{leaf_end[1]:.1f}" stroke="#7c2d12" stroke-width="1.6"/>')
            sweep = 1 if sentido > 0 else 0
            out.append(f'<path d="M {px + wpx / 2:.1f} {py:.1f} A {wpx:.1f} {wpx:.1f} 0 0 {sweep} {leaf_end[0]:.1f} {leaf_end[1]:.1f}" fill="none" stroke="#7c2d12" stroke-width="0.9" stroke-dasharray="3,2"/>')
        else:
            wpx, hpx = max(4.0, paredes * v.s + 3), larg * v.s
            out.append(f'<rect x="{px - wpx / 2:.1f}" y="{py - hpx / 2:.1f}" width="{wpx:.1f}" height="{hpx:.1f}" fill="#ffffff"/>')
            hinge_y = py - hpx / 2
            leaf_end = (px + sentido * hpx, hinge_y)
            out.append(f'<line x1="{px:.1f}" y1="{hinge_y:.1f}" x2="{leaf_end[0]:.1f}" y2="{leaf_end[1]:.1f}" stroke="#7c2d12" stroke-width="1.6"/>')
            sweep = 0 if sentido > 0 else 1
            out.append(f'<path d="M {px:.1f} {py + hpx / 2:.1f} A {hpx:.1f} {hpx:.1f} 0 0 {sweep} {leaf_end[0]:.1f} {leaf_end[1]:.1f}" fill="none" stroke="#7c2d12" stroke-width="0.9" stroke-dasharray="3,2"/>')
        if porta.get("id") or porta.get("label"):
            out.append(_pill(px, py - 14, porta.get("id", ""), cor="#7c2d12", fs=8.5))
    for jan in casa.get("janelas") or []:
        try:
            jx, jy = float(jan["x"]), float(jan["y"])
            larg = float(jan.get("largura", 1.0))
            parede = jan.get("parede", "h")
        except (KeyError, ValueError):
            continue
        px, py = v.pt(jx, jy)
        if parede == "h":
            out.append(f'<line x1="{px - larg * v.s / 2:.1f}" y1="{py:.1f}" x2="{px + larg * v.s / 2:.1f}" y2="{py:.1f}" stroke="#ffffff" stroke-width="5"/>')
            out.append(f'<line x1="{px - larg * v.s / 2:.1f}" y1="{py:.1f}" x2="{px + larg * v.s / 2:.1f}" y2="{py:.1f}" stroke="#2563eb" stroke-width="2"/>')
        else:
            out.append(f'<line x1="{px:.1f}" y1="{py - larg * v.s / 2:.1f}" x2="{px:.1f}" y2="{py + larg * v.s / 2:.1f}" stroke="#ffffff" stroke-width="5"/>')
            out.append(f'<line x1="{px:.1f}" y1="{py - larg * v.s / 2:.1f}" x2="{px:.1f}" y2="{py + larg * v.s / 2:.1f}" stroke="#2563eb" stroke-width="2"/>')
        if jan.get("id"):
            out.append(_pill(px + 24, py - 12, jan["id"], cor="#1d4ed8", fs=8.5))
    out.append('</g>')

    # Cotas externas
    out.append('<g data-layer="cotas">')
    p_tl, p_tr = v.pt(x1, y2), v.pt(x2, y2)
    p_bl = v.pt(x1, y1)
    y_dim = p_tl[1] - 54
    for pxx in (p_tl[0], p_tr[0]):
        out.append(f'<line x1="{pxx:.1f}" y1="{y_dim - 6:.1f}" x2="{pxx:.1f}" y2="{p_tl[1] - 6:.1f}" stroke="#cbd5e1" stroke-width="0.9" stroke-dasharray="3,2"/>')
    out.append(_dim_linha((p_tl[0], y_dim), (p_tr[0], y_dim), f"largura total {m(x2 - x1)}", cor="#475569"))
    x_dim = p_tl[0] - 58
    for pyy in (p_tl[1], p_bl[1]):
        out.append(f'<line x1="{x_dim - 6:.1f}" y1="{pyy:.1f}" x2="{p_tl[0] - 6:.1f}" y2="{pyy:.1f}" stroke="#cbd5e1" stroke-width="0.9" stroke-dasharray="3,2"/>')
    out.append(_dim_linha((x_dim, p_tl[1]), (x_dim, p_bl[1]), f"profundidade total {m(y2 - y1)}", cor="#475569", vertical=True))
    out.append('</g>')
    out.append('<g data-layer="sol">')
    out.append(_north(map_x + map_w - 56, map_y + 56, 26))
    out.append('</g>')
    out.append(_scale_bar(v, map_x + map_w - 230, map_y + map_h - 26))
    out.append('</g>')  # clip
    out.append(f'<clipPath id="clipPlanta"><rect x="{map_x}" y="{map_y}" width="{map_w}" height="{map_h}" rx="6"/></clipPath>')
    out.append(f'<rect x="{map_x}" y="{map_y}" width="{map_w}" height="{map_h}" rx="6" fill="none" stroke="#cbd5e1"/>')
    _painel_planta(out, p, pan_x, pan_y, pan_w, data_uri)
    out.append('</svg>')
    svg = "".join(out)
    svg = svg.replace(
        'id="floor-plan-svg"',
        f'id="floor-plan-svg" data-ox="{v.ox:.4f}" data-oy="{v.oy:.4f}" data-scale="{v.s:.6f}" data-modo="planta"',
        1,
    )
    return svg


def _painel_planta(out, p, px, py, pw, data_uri):
    casa = p["casa"]
    rooms = casa.get("ambientes") or []
    x0, y = px + 18, py + 26
    larg = pw - 36
    out.append(f'<text x="{x0}" y="{y}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">RESUMO DA PLANTA</text>')
    y += 30
    out.append(f'<text x="{x0}" y="{y}" font-size="24" font-weight="700" fill="#0f172a">{br(casa.get("area_interna_m2", 0), 2)} <tspan font-size="12" font-weight="600" fill="#475569">m² internos</tspan></text>')
    y += 20
    linhas = [
        ("Projeção", m2(casa["area_projecao_m2"]) if casa.get("area_projecao_m2") else "—"),
        ("Ambientes", str(len(rooms))),
        ("Pé-direito", m(float(casa.get("pe_direito_m", 2.8)))),
        ("Paredes (estimada)", m(float(casa.get("paredes_m", 0.15)), 2)),
    ]
    if casa.get("fonte_medidas"):
        linhas.append(("Fonte", casa["fonte_medidas"]))
    for k, vv in linhas:
        out.append(f'<text x="{x0}" y="{y}" font-size="10" fill="#64748b">{k}</text>')
        out.append(f'<text x="{x0 + larg}" y="{y}" text-anchor="end" font-size="10.5" font-weight="600" fill="#0f172a">{esc(vv)}</text>')
        out.append(f'<line x1="{x0}" y1="{y + 7}" x2="{x0 + larg}" y2="{y + 7}" stroke="#e2e8f0" stroke-width="0.8"/>')
        y += 23
    if rooms:
        y += 8
        out.append(f'<text x="{x0}" y="{y}" font-size="10.5" font-weight="700" fill="#64748b" letter-spacing="1">AMBIENTES</text>')
        y += 16
        for a in rooms[:12]:
            if y > 900:
                break
            out.append(f'<rect x="{x0}" y="{y - 9}" width="10" height="10" rx="2" fill="{P.TIPOS_AMBIENTE.get(a.get("tipo", "default"), P.TIPOS_AMBIENTE["default"])}" stroke="#94a3b8" stroke-width="0.6"/>')
            out.append(f'<text x="{x0 + 16}" y="{y}" font-size="10" fill="#334155">{esc(a.get("nome", ""))}</text>')
            dims = f'{br(a["largura"], 2)}×{br(a["profundidade"], 2)}'
            out.append(f'<text x="{x0 + larg}" y="{y}" text-anchor="end" font-size="9.5" fill="#475569">{dims.replace(".", ",")} · {m2(a.get("area_m2", 0))}</text>')
            y += 16
    if data_uri:
        h_img = 150
        iy = py + py * 0 + 868 - h_img - 44
        if iy < y + 20:
            iy = y + 20
        if iy < py + 868 - 160:
            out.append(f'<text x="{x0}" y="{iy - 8}" font-size="9.5" font-weight="700" fill="#64748b" letter-spacing="0.8">PLANTA DE REFERÊNCIA</text>')
            out.append(f'<rect x="{x0}" y="{iy}" width="{larg}" height="{h_img}" rx="4" fill="#ffffff" stroke="#cbd5e1"/>')
            out.append(f'<image href="{data_uri}" x="{x0 + 4}" y="{iy + 4}" width="{larg - 8}" height="{h_img - 8}" preserveAspectRatio="xMidYMid meet"/>')
    notas = p.get("notas") or []
    ynota = py + 868 - 26
    if notas:
        status_cor = {"medida": "#0f766e", "estimativa": "#b45309", "hipotese": "#64748b"}
        for nota in notas[-2:]:
            txt = nota.get("texto", "") if isinstance(nota, dict) else str(nota)
            status = nota.get("status", "estimativa") if isinstance(nota, dict) else "estimativa"
            out.append(f'<circle cx="{x0 + 4}" cy="{ynota - 4}" r="3" fill="{status_cor.get(status, "#64748b")}"/>')
            if len(txt) > 50:
                txt = txt[:49] + "…"
            out.append(f'<text x="{x0 + 13}" y="{ynota}" font-size="8.8" fill="#64748b">{esc(txt)}</text>')
            ynota += 12
    out.append(f'<text x="{x0}" y="{py + 868 - 6}" font-size="8.5" fill="#94a3b8">terreno-studio · {_data_agora()}</text>')
