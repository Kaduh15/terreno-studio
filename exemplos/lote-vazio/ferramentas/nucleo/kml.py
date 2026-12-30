"""Leitura de KML do Google Earth: polígonos, linhas e pontos para metros locais."""
from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path


def _local(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _coords(texto):
    pts = []
    for token in (texto or "").split():
        partes = token.split(",")
        if len(partes) >= 2:
            try:
                pts.append((float(partes[0]), float(partes[1])))
            except ValueError:
                continue
    return pts


def _poligono_externo(elem):
    """Retorna lista de anéis externos encontrados em um Placemark."""
    aneis = []
    for el in elem.iter():
        if _local(el.tag) == "outerBoundaryIs":
            for c in el.iter():
                if _local(c.tag) == "coordinates":
                    pts = _coords(c.text)
                    if len(pts) >= 3:
                        aneis.append(pts)
                    break
    return aneis


def _linhas(elem):
    linhas = []
    for el in elem.iter():
        if _local(el.tag) == "LineString":
            for c in el.iter():
                if _local(c.tag) == "coordinates":
                    pts = _coords(c.text)
                    if len(pts) >= 2:
                        linhas.append(pts)
                    break
    return linhas


def _pontos(elem):
    pts = []
    for el in elem.iter():
        if _local(el.tag) == "Point":
            for c in el.iter():
                if _local(c.tag) == "coordinates":
                    cc = _coords(c.text)
                    if cc:
                        pts.append(cc[0])
                    break
    return pts


def _texto(elem, nome):
    for el in elem:
        if _local(el.tag) == nome:
            return (el.text or "").strip()
    return ""


def ler_kml(caminho, alinhar=False):
    caminho = Path(caminho)
    tree = ET.parse(caminho)
    root = tree.getroot()
    placemarks = []
    for el in root.iter():
        if _local(el.tag) == "Placemark":
            placemarks.append(el)

    todas_lat = []
    todas_lon = []
    brutos = []
    for pm in placemarks:
        nome = _texto(pm, "name") or "sem_nome"
        polys = _poligono_externo(pm)
        linhas = _linhas(pm)
        pontos = _pontos(pm)
        brutos.append({"nome": nome, "poligonos": polys, "linhas": linhas, "pontos": pontos})
        for anel in polys:
            todas_lon += [p[0] for p in anel]
            todas_lat += [p[1] for p in anel]
        for ln in linhas:
            todas_lon += [p[0] for p in ln]
            todas_lat += [p[1] for p in ln]
        for pt in pontos:
            todas_lon.append(pt[0])
            todas_lat.append(pt[1])

    if not todas_lat:
        raise ValueError("KML sem coordenadas vetoriais (polígonos, linhas ou pontos).")

    lat0 = sum(todas_lat) / len(todas_lat)
    lon0 = sum(todas_lon) / len(todas_lon)
    # metros por grau no paralelo central (precisão ~0,1% em lotes urbanos)
    m_lat = 111132.92 - 559.82 * math.cos(2 * math.radians(lat0)) + 1.175 * math.cos(4 * math.radians(lat0))
    m_lon = 111412.84 * math.cos(math.radians(lat0)) - 93.5 * math.cos(3 * math.radians(lat0)) + 0.118 * math.cos(5 * math.radians(lat0))

    def projetar(pts):
        return [((lon - lon0) * m_lon, (lat - lat0) * m_lat) for lon, lat in pts]

    rot = 0.0
    if alinhar:
        todos = []
        for b in brutos:
            for anel in b["poligonos"]:
                todos += projetar(anel)
        if len(todos) >= 2:
            # aresta mais longa do lugar todo define o alinhamento horizontal
            melhor = (-1, 0.0)
            for b in brutos:
                for anel in b["poligonos"]:
                    pts = projetar(anel)
                    for i in range(len(pts) - 1):
                        dx = pts[i + 1][0] - pts[i][0]
                        dy = pts[i + 1][1] - pts[i][1]
                        d = math.hypot(dx, dy)
                        if d > melhor[0]:
                            melhor = (d, math.atan2(dy, dx))
            rot = melhor[1]
    c, s = math.cos(-rot), math.sin(-rot)

    def transformar(pts):
        saida = []
        for x, y in projetar(pts):
            xr = x * c - y * s
            yr = x * s + y * c
            saida.append([xr, yr])
        return saida

    # normaliza origem no canto sudoeste da caixa envolvente
    todos_xy = []
    for b in brutos:
        b["poligonos_m"] = [transformar(a) for a in b["poligonos"]]
        b["linhas_m"] = [transformar(a) for a in b["linhas"]]
        b["pontos_m"] = [transformar([p]) for p in b["pontos"]]
        b["pontos_m"] = [p[0] for p in b["pontos_m"]]
        for anel in b["poligonos_m"]:
            todos_xy += anel
        for ln in b["linhas_m"]:
            todos_xy += ln
        todos_xy += b["pontos_m"]
    minx = min(p[0] for p in todos_xy)
    miny = min(p[1] for p in todos_xy)

    def deslocar(pts):
        return [[round(x - minx, 3), round(y - miny, 3)] for x, y in pts]

    for b in brutos:
        b["poligonos_m"] = [deslocar(a) for a in b["poligonos_m"]]
        b["linhas_m"] = [deslocar(a) for a in b["linhas_m"]]
        b["pontos_m"] = deslocar(b["pontos_m"])

    return {
        "origem_geo": {"lat": round(lat0, 7), "lon": round(lon0, 7), "rotacao_graus": round(math.degrees(rot), 3)},
        "projecao": "local-equiretangular",
        "placemarks": brutos,
    }


def _bearing(a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    az = (math.degrees(math.atan2(dx, dy)) + 360) % 360
    return az


def _cardinal(az):
    dirs = ["N", "NE", "L", "SE", "S", "SO", "O", "NO"]
    return dirs[int(((az + 22.5) % 360) // 45)]


def _area(pts):
    n = len(pts)
    return abs(sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))) / 2


def _perim(pts):
    return sum(math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))


def resumir(extraido):
    """Lista polígonos/linhas/pontos com métricas e arestas."""
    poligonos = []
    linhas = []
    pontos = []
    for pm in extraido["placemarks"]:
        for anel in pm["poligonos_m"]:
            arestas = []
            for i in range(len(anel) - 1):
                a, b = anel[i], anel[i + 1]
                if math.dist(a, b) < 1e-6:
                    continue
                az = _bearing(a, b)
                arestas.append({"de": a, "para": b, "metros": round(math.dist(a, b), 2), "azimute": round(az, 1), "rumo": _cardinal(az)})
            # remove fechamento duplicado para a lista de vértices
            verts = anel[:-1] if math.dist(anel[0], anel[-1]) < 1e-6 else anel
            poligonos.append({
                "nome": pm["nome"], "vertices": verts,
                "area_m2": round(_area(anel), 2), "perimetro_m": round(_perim(anel), 2),
                "arestas": arestas,
            })
        for ln in pm["linhas_m"]:
            linhas.append({
                "nome": pm["nome"], "pontos": ln,
                "comprimento_m": round(sum(math.dist(ln[i], ln[i + 1]) for i in range(len(ln) - 1)), 2),
            })
        for pt in pm["pontos_m"]:
            pontos.append({"nome": pm["nome"], "x": pt[0], "y": pt[1]})
    return {"poligonos": poligonos, "linhas": linhas, "pontos": pontos}


def aplicar_no_projeto(projeto, extraido, nome_terreno=None, nome_casa=None, sem_casa=False):
    """Preenche terreno/casa/infra do projeto a partir do KML extraído. Retorna resumo textual."""
    res = resumir(extraido)
    polis = res["poligonos"]
    if not polis:
        raise ValueError("KML não tem polígono (Polygon) para o terreno.")
    alvo = None
    if nome_terreno:
        alvo = next((x for x in polis if x["nome"].lower() == nome_terreno.lower()), None)
    if alvo is None:
        alvo = next((x for x in polis if any(k in x["nome"].lower() for k in ("terreno", "lote", "gleba", "area"))), None)
    if alvo is None:
        alvo = max(polis, key=lambda x: x["area_m2"])

    t = projeto["terreno"]
    t["poligono"] = [list(p) for p in alvo["vertices"]]
    t["fonte"] = "kml"
    t["area_m2"] = alvo["area_m2"]
    t["perimetro_m"] = alvo["perimetro_m"]
    t["kml"] = {
        "origem_geo": extraido["origem_geo"],
        "placemark": alvo["nome"],
        "projecao": extraido["projecao"],
        "arestas": alvo["arestas"],
    }
    loc = projeto["localizacao"]
    loc["lat"], loc["lon"] = extraido["origem_geo"]["lat"], extraido["origem_geo"]["lon"]

    linhas_txt = [f"Terreno '{alvo['nome']}': {alvo['area_m2']} m², perímetro {alvo['perimetro_m']} m"]
    for i, e in enumerate(alvo["arestas"]):
        linhas_txt.append(f"  lado {i + 1}: {e['metros']} m · azimute {e['azimute']}° ({e['rumo']})")

    if not sem_casa:
        casa = None
        if nome_casa:
            casa = next((x for x in polis if x["nome"].lower() == nome_casa.lower()), None)
        if casa is None:
            casa = next((x for x in polis if x is not alvo and any(k in x["nome"].lower() for k in ("casa", "constru", "edific", "edif", "imovel"))), None)
        # demais polígonos menores que o terreno e sem nome de casa podem ser construções
        if casa is None:
            menores = [x for x in polis if x is not alvo and x["area_m2"] >= 4]
            if len(menores) == 1 and menores[0]["area_m2"] < alvo["area_m2"] * 0.6:
                casa = menores[0]
        if casa is not None:
            projeto["casa"]["tipo"] = "existente"
            projeto["casa"]["poligono"] = [list(p) for p in casa["vertices"]]
            projeto["casa"]["fonte_medidas"] = "KML (polígono aproximado)"
            linhas_txt.append(f"Casa '{casa['nome']}': projeção {casa['area_m2']} m², perímetro {casa['perimetro_m']} m")
        else:
            linhas_txt.append("Nenhum polígono de casa identificado no KML (terreno vazio ou casa ainda não marcada).")

    # linhas e pontos vão para infraestrutura genérica
    infra = projeto.setdefault("infraestrutura", [])
    nomes_existentes = {i.get("nome") for i in infra}
    for ln in res["linhas"]:
        if ln["nome"] not in nomes_existentes:
            infra.append({
                "tipo": "linha", "nome": ln["nome"], "polilinha": ln["pontos"],
                "largura_m": 0.6, "comprimento_m": ln["comprimento_m"],
                "fonte": "KML",
            })
            linhas_txt.append(f"Linha '{ln['nome']}': {ln['comprimento_m']} m")
    for pt in res["pontos"]:
        if pt["nome"] not in nomes_existentes:
            infra.append({"tipo": "ponto", "nome": pt["nome"], "x": pt["x"], "y": pt["y"], "fonte": "KML"})
            linhas_txt.append(f"Ponto '{pt['nome']}': ({pt['x']:.2f}, {pt['y']:.2f}) m")
    return "\n".join(linhas_txt), res
