# KML, coordenadas e sol

## Leitura do KML

O comando `kml` aceita exportações do Google Earth com `Polygon`, `LineString` e `Point`
(inclusive `MultiGeometry`, pois percorre elementos filhos por nome local, ignorando
namespaces do KML).

- Projeta longitude/latitude para um plano local em metros no paralelismo médio do arquivo
  (fórmula de raio de curvatura: ~111.132 m por grau de latitude e ~111.412·cos(lat) por grau
  de longitude).
- Identifica o terreno por nome contendo `terreno`, `lote`, `gleba` ou `area`; se não houver,
  usa o maior polígono. `--terreno NOME` força um placemark.
- Identifica a casa por nome contendo `casa`, `constru`, `edific` etc.; `--casa NOME` força;
  `--sem-casa` ignora construções. Um único polígono menor também é tratado como casa.
- `LineString` e `Point` entram como `infraestrutura` genérica (editável depois com `infra`).
- Normaliza a origem no canto sudoeste da caixa envolvente: `(0,0)` = mínimo X/mínimo Y.
- `--alinhar` gira o conjunto para deixar horizontal a maior aresta do terreno (útil para
  plantas em esquadro); sem ele, `+Y` é Norte verdadeiro e `+X` é Leste.

O KML original é copiado para `01_mapa_e_medicoes/` e a extração bruta (placemarks,
polígonos, linhas, pontos, origem geográfica) fica em `dados/kml_extraido.json`.

### Precisão

A área plana calculada pode diferir alguns décimos por cento do painel do Google Earth porque
o Earth usa um elipsoide/dados de terreno diferentes. Exemplo real do projeto que originou a
ferramenta: KML local 1.155,97 m² contra 1.160,84 m² exibidos no Earth (~0,4%). Use o valor
do Earth como referência de conferência e registre `--area` em `medidas` se o proprietário
confirmar. Para lotes urbanos a diferença é desprezível para planejamento visual; para
escrituras e projetos legais, use levantamento topográfico.

## Orientação e sol

- `orientacao.frente` (`O`, `L`, `N`, `S`) define de onde vem a vista "Frente" e o rótulo do 2D.
- O modelo 3D calcula a posição solar aproximada (algoritmo NOAA simplificado) a partir de:
  latitude, longitude, fuso horário (`localizacao.fuso`; padrão `round(lon/15)`) e data/hora
  locais. Exibe elevação, azimute, direção cardinal, trajetória do dia e sombras.
- O 2D marca Norte, nascente (Leste, `+X`) e poente (Oeste, `-X`), grade métrica de 1 m/5 m,
  escala gráfica e cotas.
- A simulação serve para avaliar insolação de fachadas, varandas e áreas de convivência
  (ex.: frente a Oeste recebe sol da tarde; fundos a Leste recebem sol da manhã). Não
  substitui estudo solar normativo.

## Teste rápido com KML

```bash
python3 ferramentas/terreno.py kml arquivo.kml
python3 ferramentas/terreno.py status
```

A saída lista cada lado com metros, azimute e rumo (N, NE, L, SE, S, SO, O, NO) para você
identificar, com o usuário, qual face é a frente.
