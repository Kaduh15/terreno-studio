#!/usr/bin/env python3
"""terreno-studio — CLI para projetos de terreno, planta baixa e modelo 3D.

Uso típico:
  python3 ferramentas/terreno.py init meu-terreno --nome "Meu Terreno"
  python3 ferramentas/terreno.py kml terreno.kml
  python3 ferramentas/terreno.py medidas --frente O --frente-metros 10
  python3 ferramentas/terreno.py casa imagem planta_penpot.png --tipo existente
  python3 ferramentas/terreno.py casa ambientes quartos.json
  python3 ferramentas/terreno.py gerar
  python3 ferramentas/terreno.py abrir
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from nucleo import gerar as G          # noqa: E402
from nucleo import kml as K            # noqa: E402
from nucleo import projeto as P        # noqa: E402
from nucleo import scaffold as S       # noqa: E402


def parse_poligono(texto):
    pts = []
    for parte in str(texto).replace("\n", ";").split(";"):
        parte = parte.strip()
        if not parte:
            continue
        if "," not in parte:
            raise ValueError(f"Ponto inválido: {parte!r} (use 'x,y;x,y;...')")
        x, y = parte.split(",", 1)
        pts.append([float(x.replace(",", ".") if x.count(",") == 0 else x), float(y)])
    if len(pts) < 3:
        raise ValueError("Polígono precisa de pelo menos 3 pontos: 'x,y;x,y;x,y'")
    return pts


def parse_polilinha(texto):
    pts = []
    for parte in str(texto).replace("\n", ";").split(";"):
        parte = parte.strip()
        if not parte:
            continue
        x, y = parte.split(",", 1)
        pts.append([float(x), float(y)])
    if len(pts) < 2:
        raise ValueError("Polilinha precisa de pelo menos 2 pontos: 'x,y;x,y'")
    return pts


def merge_profundo(base, extra):
    if isinstance(base, dict) and isinstance(extra, dict):
        for k, v in extra.items():
            base[k] = merge_profundo(base.get(k, {}), v) if isinstance(v, dict) else v
        return base
    return extra


def raiz_ou_erro():
    raiz = P.encontrar_projeto(".")
    if not (raiz / "projeto.json").exists():
        raise SystemExit("Nenhum projeto.json encontrado aqui ou nas pastas acima. Rode `terreno.py init <pasta>` primeiro.")
    return raiz


def _apos_alterar(raiz, args, mensagem, p=None):
    if p is not None:
        P.salvar(raiz / "projeto.json", p)
    else:
        P.salvar(raiz / "projeto.json", P.carregar(raiz / "projeto.json"))
    S.atualizar_docs(raiz)
    print(mensagem)
    if not getattr(args, "sem_gerar", False):
        arquivos = G.gerar_tudo(raiz)
        print(f"Build atualizado: {len(arquivos)} arquivos em 05_estudos_e_plantas/.")


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def cmd_init(args):
    destino = Path(args.pasta).resolve()
    raiz, p = S.init_projeto(destino, nome=args.nome, lat=args.lat, lon=args.lon)
    print(f"Projeto criado em: {raiz}")
    print("Próximos passos:")
    print("  1) copie o KML do Google Earth para 01_mapa_e_medicoes/ e rode:")
    print(f"     cd \"{raiz}\" && python3 ferramentas/terreno.py kml SEU_ARQUIVO.kml")
    print("  2) ou informe as medidas: python3 ferramentas/terreno.py medidas --poligono \"0,0;10,0;10,30;0,30\"")
    if args.kml:
        sys.argv = ["terreno.py", "kml", str(Path(args.kml).resolve())]
        return cmd_kml(argparse.Namespace(arquivo=str(Path(args.kml).resolve()), terreno=None, casa=None, alinhar=False,
                                          sem_casa=False, sem_gerar=False, raiz=str(raiz)))
    arquivos = G.gerar_tudo(raiz)
    print(f"Build inicial: {len(arquivos)} arquivos gerados.")


def cmd_kml(args):
    raiz = Path(args.raiz).resolve() if getattr(args, "raiz", None) else raiz_ou_erro()
    origem = Path(args.arquivo).resolve()
    if not origem.exists():
        raise SystemExit(f"KML não encontrado: {origem}")
    copia_dir = raiz / "01_mapa_e_medicoes"
    copia_dir.mkdir(parents=True, exist_ok=True)
    destino = copia_dir / origem.name
    if origem != destino:
        shutil.copyfile(origem, destino)
    extraido = K.ler_kml(destino, alinhar=args.alinhar)
    p = P.carregar(raiz / "projeto.json")
    texto, res = K.aplicar_no_projeto(p, extraido, nome_terreno=args.terreno, nome_casa=args.casa, sem_casa=args.sem_casa)
    (raiz / "dados").mkdir(exist_ok=True)
    (raiz / "dados" / "kml_extraido.json").write_text(json.dumps(extraido, ensure_ascii=False, indent=2), encoding="utf-8")
    _apos_alterar(raiz, args, texto, p)


def cmd_medidas(args):
    raiz = raiz_ou_erro()
    p = P.carregar(raiz / "projeto.json")
    msgs = []
    if args.json:
        extra = json.loads(Path(args.json).read_text(encoding="utf-8"))
        p = merge_profundo(p, extra)
        msgs.append(f"JSON mesclado: {args.json}")
    t = p["terreno"]
    mc = t.setdefault("medidas_conferidas", {})
    if args.poligono:
        t["poligono"] = parse_poligono(args.poligono)
        t["fonte"] = "medido"
        t["area_m2"] = None
        t["perimetro_m"] = None
        msgs.append("Polígono do terreno substituído por medidas informadas.")
    for campo, chave in [
        ("area", "area_m2"), ("perimetro", "perimetro_m"), ("frente_metros", "frente"),
        ("fundos_metros", "fundos"), ("lado_norte", "lateral_norte"), ("lado_sul", "lateral_sul"),
    ]:
        val = getattr(args, campo, None)
        if val is not None:
            mc[chave] = round(float(val), 2) if isinstance(val, (int, float)) else val
            if chave == "area_m2":
                t["area_m2"] = float(val)
            if chave == "perimetro_m":
                t["perimetro_m"] = float(val)
            msgs.append(f"Medida conferida registrada: {chave} = {val}")
    if args.frente_face:
        p["orientacao"]["frente"] = args.frente_face.upper()[0]
        msgs.append(f"Frente voltada para: {p['orientacao']['frente']}")
    if args.casa_poligono:
        p["casa"]["poligono"] = parse_poligono(args.casa_poligono)
        p["casa"]["tipo"] = "existente"
        msgs.append("Polígono da casa atualizado.")
    if args.casa_retangulo:
        try:
            x, y, w, h = [float(v) for v in str(args.casa_retangulo).replace(";", ",").split(",")]
        except Exception:
            raise SystemExit("Use --casa-retangulo x,y,largura,profundidade")
        p["casa"]["poligono"] = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
        p["casa"]["tipo"] = "existente"
        msgs.append("Casa definida por retângulo.")
    if args.sem_casa:
        p["casa"]["tipo"] = "vazia"
        p["casa"]["poligono"] = []
        msgs.append("Projeto marcado como terreno vazio (sem construção).")
    if args.pe_direito is not None:
        p["casa"]["pe_direito_m"] = float(args.pe_direito)
        msgs.append(f"Pé-direito: {args.pe_direito} m")
    if args.parede is not None:
        p["casa"]["paredes_m"] = float(args.parede)
        msgs.append(f"Espessura de parede: {args.parede} m")
    if args.nota:
        p.setdefault("notas", []).append({"texto": args.nota, "status": args.nota_status or "estimativa"})
        msgs.append("Nota adicionada.")
    if not msgs:
        raise SystemExit("Nada informado. Use --help para ver as opções de medidas.")
    _apos_alterar(raiz, args, "\n".join(msgs), p)


def cmd_casa(args):
    raiz = raiz_ou_erro()
    p = P.carregar(raiz / "projeto.json")
    c = p["casa"]
    sub = args.casa_cmd
    if sub == "vazia":
        c["tipo"] = "vazia"; c["poligono"] = []; c["ambientes"] = []; c["portas"] = []; c["janelas"] = []
        c.pop("planta_imagem", None); c.pop("poligono_estimado", None)
        msg = "Casa removida: terreno vazio."
    elif sub == "poligono":
        c["poligono"] = parse_poligono(args.valor)
        c["tipo"] = args.tipo or "existente"
        msg = f"Polígono da casa definido ({c['tipo']})."
    elif sub == "retangulo":
        try:
            x, y, w, h = [float(v) for v in args.valor.replace(";", ",").split(",")]
        except Exception:
            raise SystemExit("Use: casa retangulo x,y,largura,profundidade")
        c["poligono"] = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
        c["tipo"] = args.tipo or "existente"
        msg = f"Casa retangular {w} × {h} m definida em ({x}, {y})."
    elif sub == "imagem":
        origem = Path(args.arquivo).resolve()
        if not origem.exists():
            raise SystemExit(f"Imagem não encontrada: {origem}")
        if origem.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            raise SystemExit("Formato de imagem não suportado (use PNG, JPG, WEBP ou SVG).")
        pasta = raiz / "03_planta_baixa"
        pasta.mkdir(parents=True, exist_ok=True)
        nome = P.slug(origem.stem) + origem.suffix.lower()
        destino = pasta / nome
        if origem.resolve() != destino.resolve():
            shutil.copyfile(origem, destino)
        c["planta_imagem"] = destino.relative_to(raiz).as_posix()
        c["planta_fonte"] = args.fonte or "imagem importada"
        if args.escala:
            c["planta_escala_px_m"] = float(args.escala)
        if args.largura_m:
            c["planta_largura_m"] = float(args.largura_m)
        if args.tipo:
            c["tipo"] = args.tipo
        elif c.get("tipo") == "vazia":
            c["tipo"] = "projetada"
        c.setdefault("fonte_medidas", "Planta (imagem) + medidas do usuário")
        msg = (f"Imagem da planta importada: {c['planta_imagem']} (fonte: {c['planta_fonte']})\n"
               f"Tipo da casa: {c['tipo']}.\n"
               "Agora leia a imagem, confirme as medidas dos ambientes com o usuário e rode `casa ambientes quartos.json`. "
               "Sem imagem? Abra o editor em 05_estudos_e_plantas/2d/editor_planta.html (ou `terreno.py editor`) e exporte quartos.json.")
    elif sub == "ambientes":
        dados = json.loads(Path(args.arquivo).read_text(encoding="utf-8"))
        if isinstance(dados, list):
            dados = {"ambientes": dados}
        amb = dados.get("ambientes")
        if not isinstance(amb, list) or not amb:
            raise SystemExit("JSON de ambientes deve ser uma lista ou objeto com 'ambientes'.")
        limpos = []
        for i, a in enumerate(amb):
            try:
                nome = str(a.get("nome") or a.get("id") or f"Ambiente {i + 1}")
                x = float(a.get("x", 0)); y = float(a.get("y", 0))
                larg = float(a["largura"]) if "largura" in a else float(a["largura_m"])
                prof = float(a["profundidade"]) if "profundidade" in a else float(a["profundidade_m"])
            except Exception as e:
                raise SystemExit(f"Ambiente {i} inválido: {e}. Campos: nome, x, y, largura, profundidade, tipo (opcional).")
            if larg <= 0 or prof <= 0:
                raise SystemExit(f"Ambiente {nome}: largura e profundidade devem ser > 0.")
            item = {"id": P.slug(a.get("id") or nome), "nome": nome, "x": x, "y": y,
                    "largura": larg, "profundidade": prof, "tipo": a.get("tipo", "default")}
            if a.get("area_m2") is not None:
                item["area_informada_m2"] = float(a["area_m2"])
            limpos.append(item)
        c["ambientes"] = limpos
        if dados.get("portas") is not None:
            c["portas"] = dados["portas"]
        if dados.get("janelas") is not None:
            c["janelas"] = dados["janelas"]
        if dados.get("cobertura"):
            c.setdefault("cobertura", {}).update(dados["cobertura"])
        if dados.get("paredes_m") is not None:
            c["paredes_m"] = float(dados["paredes_m"])
        if dados.get("pe_direito_m") is not None:
            c["pe_direito_m"] = float(dados["pe_direito_m"])
        if dados.get("tipo"):
            c["tipo"] = dados["tipo"]
        elif c.get("tipo") == "vazia":
            c["tipo"] = "projetada"
        if dados.get("fonte_medidas"):
            c["fonte_medidas"] = dados["fonte_medidas"]
        P.normalizar(p)
        c = p["casa"]
        linhas = [f"{a['nome']}: {a['largura']:.2f} × {a['profundidade']:.2f} m = {a['area_m2']:.2f} m²" for a in c["ambientes"]]
        msg = f"{len(limpos)} ambientes cadastrados ({c['area_interna_m2']:.2f} m² internos):\n" + "\n".join(linhas)
    elif sub == "elementos":
        dados = json.loads(Path(args.arquivo).read_text(encoding="utf-8"))
        for k in ("portas", "janelas", "cobertura"):
            if k in dados:
                c[k] = dados[k] if k != "cobertura" else {**c.get("cobertura", {}), **dados[k]}
        for k in ("paredes_m", "pe_direito_m", "fonte_medidas"):
            if k in dados:
                c[k] = dados[k]
        msg = "Portas/janelas/cobertura atualizadas."
    else:
        raise SystemExit("Use: casa vazia | poligono | retangulo | imagem | ambientes | elementos")
    _apos_alterar(raiz, args, msg, p)


def cmd_infra(args):
    raiz = raiz_ou_erro()
    p = P.carregar(raiz / "projeto.json")
    infra = p.setdefault("infraestrutura", [])
    if args.infra_cmd == "remover":
        antes = len(infra)
        p["infraestrutura"] = [i for i in infra if i.get("nome", "").lower() != args.nome.lower()]
        if len(p["infraestrutura"]) == antes:
            raise SystemExit(f"Item não encontrado: {args.nome}")
        _apos_alterar(raiz, args, f"Item removido: {args.nome}", p)
        return
    item = {"tipo": args.tipo, "nome": args.nome}
    if args.tipo in ("linha", "canal"):
        if not args.polilinha:
            raise SystemExit("Informe --polilinha \"x,y;x,y;...\"")
        item["polilinha"] = parse_polilinha(args.polilinha)
        item["largura_m"] = float(args.largura or 1.0)
    elif args.tipo == "fossa":
        if args.x is None or args.y is None:
            raise SystemExit("Informe --x e --y (centro da fossa).")
        item["x"] = float(args.x); item["y"] = float(args.y)
        item["largura_m"] = float(args.largura or 1.5)
        item["profundidade_m"] = float(args.profundidade or 2.0)
    else:
        if args.x is None or args.y is None:
            raise SystemExit("Informe --x e --y do ponto.")
        item["x"] = float(args.x); item["y"] = float(args.y)
    if args.cor:
        item["cor"] = args.cor
    infra[:] = [i for i in infra if i.get("nome", "").lower() != item["nome"].lower()]
    infra.append(item)
    _apos_alterar(raiz, args, f"Infraestrutura registrada: {item['nome']} ({item['tipo']}).", p)


def cmd_proposta(args):
    raiz = raiz_ou_erro()
    p = P.carregar(raiz / "projeto.json")
    props = p.setdefault("propostas", [])
    if args.prop_cmd == "remover":
        antes = len(props)
        p["propostas"] = [x for x in props if x.get("id") != args.id and x.get("nome", "").lower() != args.id.lower()]
        if len(p["propostas"]) == antes:
            raise SystemExit(f"Proposta não encontrada: {args.id}")
        _apos_alterar(raiz, args, f"Proposta removida: {args.id}", p)
        return
    if not args.poligono:
        raise SystemExit("Informe --poligono \"x,y;x,y;...\"")
    nome = args.nome or args.id or "Proposta"
    item = {
        "id": P.slug(args.id or nome),
        "nome": nome,
        "tipo": args.tipo,
        "poligono": parse_poligono(args.poligono),
        "altura_m": float(args.altura),
        "cor": args.cor,
    }
    props[:] = [x for x in props if x.get("id") != item["id"]]
    props.append(item)
    _apos_alterar(raiz, args, f"Proposta registrada: {item['nome']} ({item['tipo']}, {item['altura_m']} m).", p)


def cmd_gerar(args):
    raiz = raiz_ou_erro()
    p = P.carregar(raiz / "projeto.json")
    P.normalizar(p)
    S.atualizar_docs(raiz)
    arquivos = G.gerar_tudo(raiz)
    print(f"Gerados {len(arquivos)} arquivos:")
    for a in arquivos:
        print(" -", Path(a).relative_to(raiz).as_posix())


def cmd_snapshot(args):
    raiz = raiz_ou_erro()
    if args.snap_cmd == "salvar":
        print(S.salvar_snapshot(raiz, args.nome, commit=args.commit, mensagem=args.mensagem))
    elif args.snap_cmd == "listar":
        snaps = S.listar_snapshots(raiz)
        print("\n".join(snaps) if snaps else "Nenhum snapshot salvo.")
    elif args.snap_cmd == "remover":
        print(S.remover_snapshot(raiz, args.nome))


def cmd_status(args):
    raiz = raiz_ou_erro()
    print(S.status(raiz, como_json=args.json))


def cmd_abrir(args):
    raiz = raiz_ou_erro()
    print(S.abrir(raiz, porta=args.porta, parar=args.parar, abrir_navegador=not args.sem_navegador))


def cmd_editor(args):
    raiz = raiz_ou_erro()
    if not (raiz / "05_estudos_e_plantas" / "2d" / "editor_planta.html").exists():
        G.gerar_tudo(raiz)
    print("Editor de planta baixa:")
    print(S.abrir(raiz, porta=args.porta, abrir_navegador=not args.sem_navegador))


def main():
    ap = argparse.ArgumentParser(prog="terreno", description="terreno-studio — terreno, planta baixa e modelo 3D em poucos comandos")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def comum(p):
        p.add_argument("--sem-gerar", action="store_true", help="Não rebuildar os visuais agora")

    # init
    p = sub.add_parser("init", help="Cria um novo projeto na pasta indicada")
    p.add_argument("pasta", nargs="?", default=".")
    p.add_argument("--nome")
    p.add_argument("--lat", type=float)
    p.add_argument("--lon", type=float)
    p.add_argument("--kml", help="Já importa um KML e gera os visuais")
    p.set_defaults(func=cmd_init)

    # kml
    p = sub.add_parser("kml", help="Importa KML do Google Earth e gera visuais")
    p.add_argument("arquivo")
    p.add_argument("--terreno", help="Nome do placemark do terreno")
    p.add_argument("--casa", help="Nome do placemark da casa")
    p.add_argument("--alinhar", action="store_true", help="Gira o desenho para alinhar a maior aresta na horizontal")
    p.add_argument("--sem-casa", action="store_true", help="Ignora polígonos de construção")
    comum(p)
    p.set_defaults(func=cmd_kml)

    # medidas
    p = sub.add_parser("medidas", help="Registra medidas reais do terreno/casa")
    p.add_argument("--json", help="Arquivo JSON para mesclar no projeto.json")
    p.add_argument("--poligono", help="Polígono do terreno em metros: 'x,y;x,y;...'")
    p.add_argument("--area", type=float, help="Área real do terreno (m²)")
    p.add_argument("--perimetro", type=float, help="Perímetro real do terreno (m)")
    p.add_argument("--frente-metros", dest="frente_metros", type=float)
    p.add_argument("--fundos-metros", dest="fundos_metros", type=float)
    p.add_argument("--lado-norte", dest="lado_norte", type=float)
    p.add_argument("--lado-sul", dest="lado_sul", type=float)
    p.add_argument("--frente-face", help="Face da rua/frente: O, L, N ou S (O=Oeste)")
    p.add_argument("--casa-poligono", help="Polígono externo da casa: 'x,y;...'")
    p.add_argument("--casa-retangulo", help="Retângulo da casa: x,y,largura,profundidade")
    p.add_argument("--sem-casa", action="store_true", help="Marca o terreno como vazio")
    p.add_argument("--pe-direito", type=float)
    p.add_argument("--parede", type=float)
    p.add_argument("--nota", help="Adiciona nota ao projeto")
    p.add_argument("--nota-status", choices=["medida", "estimativa", "hipotese"], default="estimativa")
    comum(p)
    p.set_defaults(func=cmd_medidas)

    # casa
    p = sub.add_parser("casa", help="Define a casa (vazia, polígono, imagem do Penpot, ambientes)")
    cs = p.add_subparsers(dest="casa_cmd", required=True)
    c = cs.add_parser("vazia", help="Marca terreno vazio sem construção")
    comum(c); c.set_defaults(func=cmd_casa)
    c = cs.add_parser("poligono", help="Polígono externo da casa: 'x,y;...'")
    c.add_argument("valor")
    c.add_argument("--tipo", choices=["existente", "projetada"], default=None)
    comum(c); c.set_defaults(func=cmd_casa)
    c = cs.add_parser("retangulo", help="Casa retangular: x,y,largura,profundidade")
    c.add_argument("valor")
    c.add_argument("--tipo", choices=["existente", "projetada"], default=None)
    comum(c); c.set_defaults(func=cmd_casa)
    c = cs.add_parser("imagem", help="Importa imagem da planta baixa exportada do Penpot")
    c.add_argument("arquivo")
    c.add_argument("--tipo", choices=["existente", "projetada"], default=None, help="existente (casa atual) ou projetada (terreno vazio)")
    c.add_argument("--fonte", help="Origem do desenho: Penpot, Figma, croqui, Excalidraw...")
    c.add_argument("--escala", type=float, help="Pixels por metro no desenho de origem")
    c.add_argument("--largura-m", type=float, help="Largura real total da casa em metros")
    comum(c); c.set_defaults(func=cmd_casa)
    c = cs.add_parser("ambientes", help="Cadastra ambientes a partir de JSON")
    c.add_argument("arquivo")
    comum(c); c.set_defaults(func=cmd_casa)
    c = cs.add_parser("elementos", help="Atualiza portas, janelas e cobertura via JSON")
    c.add_argument("arquivo")
    comum(c); c.set_defaults(func=cmd_casa)

    # infra
    p = sub.add_parser("infra", help="Adiciona/remove infraestrutura (canal, fossa, ponto, linha)")
    isub = p.add_subparsers(dest="infra_cmd", required=True)
    i = isub.add_parser("adicionar")
    i.add_argument("--tipo", required=True, choices=["linha", "canal", "fossa", "ponto"])
    i.add_argument("--nome", required=True)
    i.add_argument("--polilinha")
    i.add_argument("--x", type=float)
    i.add_argument("--y", type=float)
    i.add_argument("--largura", type=float)
    i.add_argument("--profundidade", type=float)
    i.add_argument("--cor")
    comum(i); i.set_defaults(func=cmd_infra)
    i = isub.add_parser("remover")
    i.add_argument("nome")
    comum(i); i.set_defaults(func=cmd_infra)

    # proposta
    p = sub.add_parser("proposta", help="Adiciona/remove proposta de estudo (cobertura, volume)")
    psub = p.add_subparsers(dest="prop_cmd", required=True)
    pr = psub.add_parser("adicionar")
    pr.add_argument("--id")
    pr.add_argument("--nome")
    pr.add_argument("--poligono", required=True)
    pr.add_argument("--altura", type=float, default=2.8)
    pr.add_argument("--tipo", choices=["cobertura", "volume"], default="cobertura")
    pr.add_argument("--cor", default="#2563eb")
    comum(pr); pr.set_defaults(func=cmd_proposta)
    pr = psub.add_parser("remover")
    pr.add_argument("id")
    comum(pr); pr.set_defaults(func=cmd_proposta)

    # gerar / snapshot / status / abrir
    p = sub.add_parser("gerar", help="Gera/imprime 2D, 3D e hub a partir de projeto.json")
    p.set_defaults(func=cmd_gerar)
    p = sub.add_parser("snapshot", help="Salva e lista versões do projeto")
    ssub = p.add_subparsers(dest="snap_cmd", required=True)
    s = ssub.add_parser("salvar"); s.add_argument("nome"); s.add_argument("--commit", action="store_true"); s.add_argument("--mensagem"); s.set_defaults(func=cmd_snapshot)
    s = ssub.add_parser("listar"); s.set_defaults(func=cmd_snapshot)
    s = ssub.add_parser("remover"); s.add_argument("nome"); s.set_defaults(func=cmd_snapshot)
    p = sub.add_parser("status", help="Resumo compacto do projeto e dos arquivos")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("abrir", help="Sobe servidor local e mostra os links")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--parar", action="store_true")
    p.add_argument("--sem-navegador", action="store_true")
    p.set_defaults(func=cmd_abrir)
    p = sub.add_parser("editor", help="Abre o editor de planta baixa no navegador (sem Penpot)")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--sem-navegador", action="store_true")
    p.set_defaults(func=cmd_editor)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
