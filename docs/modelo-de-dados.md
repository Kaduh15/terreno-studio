# Modelo de dados (`projeto.json`)

Arquivo único na raiz do projeto. Todos os valores lineares estão em metros; áreas em m².
O CLI normaliza campos ausentes e recalcula áreas/perímetros derivados ao salvar.

## Sistema de coordenadas

- Origem local `(0, 0)` no canto sudoeste da caixa envolvente do terreno/KML.
- `+X` aponta para **Leste**; `+Y` aponta para **Norte** (Norte verdadeiro no KML).
- No 3D (Three.js) o mapeamento é `(x_site, altura, -y_site)`.
- A `orientacao.frente` define para onde a fachada principal olha: `"O"`, `"L"`, `"N"` ou `"S"`.
  Ela só afeta vistas do 3D e rótulos; não gira a geometria.

## Campos principais

```json
{
  "schema": "terreno-studio/1",
  "nome": "Meu Terreno",
  "localizacao": {"lat": -15.8, "lon": -47.9, "endereco": "", "fuso": -3},
  "orientacao": {"frente": "O", "observacao": ""},
  "terreno": {
    "fonte": "kml",
    "poligono": [[0, 0], [12, 0], [12, 30], [0, 30]],
    "area_m2": 360.0,
    "perimetro_m": 84.0,
    "area_calculada_m2": 360.0,
    "perimetro_calculado_m": 84.0,
    "kml": {"placemark": "lote", "origem_geo": {"lat": -15.8, "lon": -47.9, "rotacao_graus": 0}, "arestas": [...]},
    "medidas_conferidas": {"frente": 12.0, "area_m2": 360.0}
  },
  "casa": {
    "tipo": "existente",
    "fonte_medidas": "Planta Penpot + medidas informadas",
    "poligono": [[1.55, 4.05], [9.9, 4.05], [9.9, 11.5], [1.55, 11.5]],
    "poligono_estimado": [],
    "area_projecao_m2": 62.21,
    "planta_imagem": "03_planta_baixa/planta.png",
    "planta_fonte": "Penpot",
    "paredes_m": 0.15,
    "pe_direito_m": 2.8,
    "cobertura": {
      "tipo": "duas_aguas",
      "ridge": "auto",
      "inclinacao_pct": 25,
      "beiral_m": 0.45,
      "altura_cumeeira_m": null,
      "cor": "#b4533a"
    },
    "ambientes": [
      {"id": "sala", "nome": "Sala", "x": 1.7, "y": 4.2, "largura": 5.0, "profundidade": 3.6, "tipo": "sala", "area_m2": 18.0}
    ],
    "portas": [
      {"id": "P1", "x": 2.6, "y": 4.2, "largura": 0.9, "parede": "h", "sentido": 1}
    ],
    "janelas": [
      {"id": "J1", "x": 7.7, "y": 4.2, "largura": 1.0, "parede": "h"}
    ]
  },
  "infraestrutura": [
    {"tipo": "canal", "nome": "Canal", "polilinha": [[11.5, 23], [13, 32]], "largura_m": 1.2},
    {"tipo": "fossa", "nome": "Fossa", "x": 12, "y": 18, "largura_m": 1.5, "profundidade_m": 2},
    {"tipo": "ponto", "nome": "Caixa d'água", "x": 5, "y": 4}
  ],
  "propostas": [
    {"id": "varanda", "nome": "Varanda (estudo)", "tipo": "cobertura", "poligono": [[1.7, 11.7], [9.75, 11.7], [9.75, 15.2], [1.7, 15.2]], "altura_m": 2.85, "cor": "#b45309"}
  ],
  "notas": [
    {"texto": "Medidas internas informadas pelo proprietário", "status": "medida"},
    {"texto": "Inclinação do telhado estimada", "status": "estimativa"},
    {"texto": "Fossa em posição aproximada", "status": "hipotese"}
  ]
}
```

## Detalhes por seção

### `terreno`
- `poligono` em metros, sem necessidade de repetir o primeiro ponto no fim.
- `area_m2`/`perimetro_m` são os valores de referência exibidos (KML ou conferidos). Se
  `medidas_conferidas.area_m2` existir, o 2D prioriza esse valor. `area_calculada_m2` e
  `perimetro_calculado_m` são sempre recalculados do polígono.
- `kml.arestas` guarda comprimento, azimute e rumo de cada lado, usado no painel da implantação.
- `fonte`: `kml`, `medido` ou `manual`.

### `casa`
- `tipo`: `vazia` (sem construção), `existente` ou `projetada`.
- `poligono`: projeção externa. Se ausente e houver `ambientes`, o CLI cria
  `poligono_estimado` (caixa dos ambientes + `paredes_m` nas quatro bordas) e calcula
  `area_projecao_m2`.
- `ambientes`: medidas **livres** (sem paredes). `x, y` é o canto inferior-esquerdo (sudoeste);
  `largura` em X (L-O) e `profundidade` em Y (S-N). `area_m2` é recalculada.
- `tipo` do ambiente define a cor: `sala`, `cozinha`, `quarto`, `banheiro`, `circulacao`,
  `servico`, `varanda`, `externo`, `default`.
- `portas`: `x, y` é o centro do vão sobre a parede; `parede: "h"` (parede ao longo de X) ou
  `"v"` (ao longo de Y); `largura`; `sentido` (`1` ou `-1`) define o lado da folha/arco.
- `janelas`: mesmo esquema de posição, sem `sentido`.
- `cobertura`:
  - `tipo`: `duas_aguas`, `laje`/`plana`, ou `nenhuma`.
  - `ridge`: `"x"` (cumeeira L-O), `"y"` (cumeeira S-N) ou `"auto"` (maior dimensão).
  - `inclinacao_pct`: porcentagem de queda; `beiral_m`: beirais; `altura_cumeeira_m`:
    opcional em altura absoluta (sobrepõe a inclinação se maior que o topo das paredes).
- `planta_imagem`: caminho relativo da imagem da planta (Penpot, Figma, Excalidraw, croqui
  fotografado etc.) copiada para `03_planta_baixa/`. Aparece como referência na planta baixa
  (PNG/JPG/SVG até 3,5 MB). `planta_fonte` registra a origem. Sem imagem, o editor integrado
  (`2d/editor_planta.html`) ou o JSON de ambientes resolvem.

### `infraestrutura`
- `tipo: "linha"` ou `"canal"`: `polilinha` + `largura_m`.
- `tipo: "fossa"`: centro `x, y` + `largura_m` (X) e `profundidade_m` (Y) (medidas em planta, não altura).
- `tipo: "ponto"`: `x, y`.

### `propostas`
- `tipo: "cobertura"`: laje translúcida na altura `altura_m` + pilares nos vértices.
- `tipo: "volume"`: prisma translúcido de `altura_m` partindo do solo.
- `cor`: hexadecimal; `poligono` em metros.

### `notas`
- Lista de `{texto, status}`; `status`: `medida` (verde), `estimativa` (âmbar) ou `hipotese`
  (cinza). Aparecem no 2D e no 3D e ajudam a separar fato de suposição.

## Validação rápida

```bash
python3 ferramentas/terreno.py status --json
python3 ferramentas/terreno.py gerar
```

Qualquer JSON inválido faz o CLI falhar com mensagem; o `gerar` sempre normaliza e salva
`projeto.json`.
