"""Testes de ponta a ponta do terreno-studio."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CLI = REPO / "ferramentas" / "terreno.py"
sys.path.insert(0, str(REPO / "ferramentas"))
from nucleo import kml as K  # noqa: E402


def rodar(args, cwd, check=True, timeout=120):
    env = dict(os.environ)
    env["TERRENO_SEM_NAVEGADOR"] = "1"
    r = subprocess.run([sys.executable, str(CLI), *args], cwd=cwd, text=True,
                       capture_output=True, timeout=timeout, env=env)
    if check and r.returncode != 0:
        raise AssertionError(f"CLI falhou: {args}\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
    return r


class TestKml(unittest.TestCase):
    def test_kml_existente(self):
        kml = REPO / "exemplos" / "casa-existente" / "01_mapa_e_medicoes" / "terreno_e_casa.kml"
        extraido = K.ler_kml(kml)
        res = K.resumir(extraido)
        self.assertEqual(len(res["poligonos"]), 2)
        terreno = next(p for p in res["poligonos"] if p["nome"] == "terreno")
        casa = next(p for p in res["poligonos"] if p["nome"] == "casa")
        self.assertAlmostEqual(terreno["area_m2"], 494.0, delta=1.5)
        self.assertAlmostEqual(terreno["perimetro_m"], 92.12, delta=0.3)
        self.assertAlmostEqual(casa["area_m2"], 62.21, delta=1.5)
        self.assertEqual(len(terreno["arestas"]), 5)

    def test_alinhar(self):
        kml = REPO / "exemplos" / "casa-existente" / "01_mapa_e_medicoes" / "terreno_e_casa.kml"
        extraido = K.ler_kml(kml, alinhar=True)
        res = K.resumir(extraido)
        terreno = next(p for p in res["poligonos"] if p["nome"] == "terreno")
        maior = max(terreno["arestas"], key=lambda a: a["metros"])
        # aresta mais longa fica horizontal: azimute 90 ou 270
        self.assertTrue(abs(maior["azimute"] - 90) < 0.1 or abs(maior["azimute"] - 270) < 0.1,
                        f"aresta maior az={maior['azimute']}")


class TestFluxoCompleto(unittest.TestCase):
    def test_lote_vazio_ponta_a_ponta(self):
        with tempfile.TemporaryDirectory(dir="/tmp/opencode" if Path("/tmp/opencode").exists() else None) as td:
            dest = Path(td) / "lote"
            r = rodar(["init", str(dest), "--nome", "Lote Teste"], cwd=td)
            self.assertIn("Projeto criado", r.stdout)
            kml = REPO / "exemplos" / "lote-vazio" / "01_mapa_e_medicoes" / "lote_12x30.kml"
            rodar(["kml", str(kml)], cwd=dest)
            rodar(["medidas", "--frente-face", "S", "--frente-metros", "12",
                   "--area", "360", "--nota", "teste", "--nota-status", "medida"], cwd=dest)
            quartos = [
                {"nome": "Sala", "x": 2.0, "y": 5.3, "largura": 4.6, "profundidade": 3.4, "tipo": "sala"},
                {"nome": "Cozinha", "x": 6.75, "y": 5.3, "largura": 3.1, "profundidade": 3.4, "tipo": "cozinha"},
            ]
            (dest / "quartos.json").write_text(json.dumps(quartos), encoding="utf-8")
            rodar(["casa", "ambientes", "quartos.json"], cwd=dest)
            rodar(["proposta", "adicionar", "--id", "gourmet", "--nome", "Área gourmet",
                   "--poligono", "2,15;9,15;9,19;2,19", "--altura", "2.8"], cwd=dest)
            rodar(["snapshot", "salvar", "v1"], cwd=dest)

            p = json.loads((dest / "projeto.json").read_text(encoding="utf-8"))
            self.assertEqual(p["terreno"]["fonte"], "kml")
            self.assertAlmostEqual(p["terreno"]["area_calculada_m2"], 360.0, delta=0.5)
            self.assertAlmostEqual(p["casa"]["area_interna_m2"], 26.18, delta=0.05)
            self.assertEqual(p["casa"]["tipo"], "projetada")
            self.assertEqual(len(p["notas"]), 1)
            self.assertIn("v1", [x.stem for x in (dest / "dados" / "snapshots").glob("*.json")])

            base = dest / "05_estudos_e_plantas"
            for rel in [
                "index.html", "2d/implantacao.html", "2d/implantacao.svg",
                "2d/planta_baixa.html", "2d/planta_baixa.svg",
                "2d/editor_planta.html",
                "3d/index.html", "3d/standalone.html", "3d/src/modelo.js",
                "3d/src/app.js", "3d/styles.css", "3d/libs/three.min.js",
            ]:
                self.assertTrue((base / rel).exists(), f"faltou {rel}")
            imp = (base / "2d/implantacao.svg").read_text(encoding="utf-8")
            self.assertIn('data-layer="casa"', imp)
            self.assertIn('data-scale="', imp)
            self.assertIn("360,00", imp)
            pl = (base / "2d/planta_baixa.svg").read_text(encoding="utf-8")
            self.assertIn("Sala", pl)
            self.assertIn("Cozinha", pl)
            self.assertIn("data-layer=\"aberturas\"", pl)
            html2d = (base / "2d/implantacao.html").read_text(encoding="utf-8")
            self.assertIn("medicoes-overlay", html2d)
            editor = (base / "2d/editor_planta.html").read_text(encoding="utf-8")
            self.assertIn("window.PROJETO_EDITOR", editor)
            self.assertIn("quartos.json", editor)
            self.assertIn("Sala", editor)
            modelo_js = (base / "3d/src/modelo.js").read_text(encoding="utf-8")
            self.assertIn("window.MODELO", modelo_js)
            self.assertIn('"v1"', modelo_js)
            self.assertIn('"propostas"', modelo_js)
            standalone = (base / "3d/standalone.html").read_text(encoding="utf-8")
            self.assertGreater(len(standalone), 500_000)
            self.assertIn("window.MODELO", standalone)
            self.assertIn("THREE.WebGLRenderer", standalone)
            self.assertNotIn('<script src="libs/three.min.js"></script>', standalone)
            if shutil.which("rsvg-convert"):
                self.assertTrue((base / "2d/implantacao.png").exists())
                self.assertGreater((base / "2d/implantacao.png").stat().st_size, 10_000)
                self.assertTrue((base / "2d/planta_baixa.png").exists())

            st = json.loads(rodar(["status", "--json"], cwd=dest).stdout)
            self.assertEqual(st["ambientes"], 2)
            self.assertEqual(st["snapshots"], ["v1"])
            self.assertEqual(st["casa_tipo"], "projetada")

            # snapshot remover
            rodar(["snapshot", "remover", "v1"], cwd=dest)
            self.assertFalse((dest / "dados" / "snapshots" / "v1.json").exists())

    def test_casa_imagem_medidas_e_servidor(self):
        with tempfile.TemporaryDirectory(dir="/tmp/opencode" if Path("/tmp/opencode").exists() else None) as td:
            dest = Path(td) / "casa"
            rodar(["init", str(dest), "--nome", "Casa Teste"], cwd=td)
            # imagem de referência (reaproveita um PNG gerado)
            img = REPO / "exemplos" / "lote-vazio" / "05_estudos_e_plantas" / "2d" / "implantacao.png"
            if not img.exists():
                self.skipTest("PNG de exemplo não gerado")
            rodar(["casa", "imagem", str(img), "--tipo", "existente", "--escala", "100",
                   "--fonte", "Croqui no papel"], cwd=dest)
            p = json.loads((dest / "projeto.json").read_text(encoding="utf-8"))
            self.assertEqual(p["casa"]["tipo"], "existente")
            self.assertTrue(p["casa"]["planta_imagem"].startswith("03_planta_baixa/"))
            self.assertTrue((dest / p["casa"]["planta_imagem"]).exists())
            self.assertEqual(p["casa"]["planta_escala_px_m"], 100.0)
            self.assertEqual(p["casa"]["planta_fonte"], "Croqui no papel")

            rodar(["medidas", "--poligono", "0,0;10,0;10,20;0,20", "--frente-face", "O"], cwd=dest)
            p = json.loads((dest / "projeto.json").read_text(encoding="utf-8"))
            self.assertAlmostEqual(p["terreno"]["area_calculada_m2"], 200.0, delta=0.01)
            self.assertAlmostEqual(p["terreno"]["perimetro_calculado_m"], 60.0, delta=0.01)
            rodar(["casa", "vazia"], cwd=dest)
            p = json.loads((dest / "projeto.json").read_text(encoding="utf-8"))
            self.assertEqual(p["casa"]["tipo"], "vazia")
            rodar(["gerar"], cwd=dest)

            # servidor local
            porta = 18765
            r = rodar(["abrir", "--porta", str(porta), "--sem-navegador"], cwd=dest)
            self.assertIn("hub:", r.stdout)
            url = None
            for ln in r.stdout.splitlines():
                if ln.startswith("hub:"):
                    url = ln.split(":", 1)[1].strip()
            self.assertIsNotNone(url)
            with urllib.request.urlopen(url, timeout=5) as resp:
                html = resp.read().decode("utf-8")
            self.assertIn("Estudos e plantas", html)
            r = rodar(["abrir", "--parar"], cwd=dest)
            self.assertIn("parado", r.stdout)
            time.sleep(0.2)


class TestNavegador(unittest.TestCase):
    def _chrome(self):
        candidatos = [os.environ.get("CHROME"), "/opt/helium-browser-bin/chrome",
                      shutil.which("chromium"), shutil.which("chromium-browser"),
                      shutil.which("google-chrome")]
        for c in candidatos:
            if c and Path(c).exists():
                return c
        return None

    def test_js_sintaxe(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node ausente")
        alvos = [
            REPO / "ferramentas/templates/visualizador3d.js",
            REPO / "exemplos/lote-vazio/05_estudos_e_plantas/3d/src/app.js",
            REPO / "exemplos/lote-vazio/05_estudos_e_plantas/3d/src/modelo.js",
        ]
        for a in alvos:
            r = subprocess.run([node, "--check", str(a)], text=True, capture_output=True)
            self.assertEqual(r.returncode, 0, f"{a}: {r.stderr}")

    def test_render_3d_headless(self):
        chrome = self._chrome()
        if not chrome:
            self.skipTest("navegador headless ausente")
        alvo = REPO / "exemplos" / "lote-vazio" / "05_estudos_e_plantas" / "3d" / "standalone.html"
        if not alvo.exists():
            self.skipTest("exemplo não gerado")
        cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
               "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader",
               "--virtual-time-budget=5000", "--dump-dom", alvo.as_uri()]
        r = subprocess.run(cmd, text=True, capture_output=True, timeout=60)
        dom = r.stdout
        self.assertIn('data-pronto="1"', dom, "3D não inicializou: " + r.stderr[-500:])
        self.assertNotIn('data-erro="', dom)
        self.assertIn("Lote Vazio", dom)

    def test_render_editor_headless(self):
        chrome = self._chrome()
        if not chrome:
            self.skipTest("navegador headless ausente")
        alvo = REPO / "exemplos" / "lote-vazio" / "05_estudos_e_plantas" / "2d" / "editor_planta.html"
        if not alvo.exists():
            self.skipTest("exemplo não gerado")
        cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
               "--virtual-time-budget=3000", "--dump-dom", alvo.as_uri()]
        r = subprocess.run(cmd, text=True, capture_output=True, timeout=60)
        dom = r.stdout
        self.assertIn('data-pronto="1"', dom, "editor não inicializou: " + r.stderr[-500:])
        self.assertIn("Editor de planta baixa", dom)
        self.assertIn("Sala", dom)


if __name__ == "__main__":
    unittest.main()
