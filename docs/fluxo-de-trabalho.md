# Fluxo de trabalho

Princípio: **dados em `projeto.json`, visualização por comando determinístico**. O agente não
escreve HTML, CSS, SVG ou Three.js; ele importa dados, transcreve a planta do Penpot e
solicita o build. Isso reduz tokens e evita regressões de geometria entre modelos diferentes.

## Visão geral

```text
KML Google Earth ──► terreno.poligono, casa.poligono, infra, localizacao
Medidas reais    ──► terreno.medidas_conferidas, orientacao, casa.paredes_m/pe_direito_m
Imagem (qualquer)──► casa.planta_imagem  (referência visual; Penpot opcional)
Editor / conversa──► casa.ambientes, portas, janelas, cobertura
Pedidos de estudo──► propostas, infraestrutura, notas
                           │
                           ▼
      python3 ferramentas/terreno.py gerar
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
   2D implantação     2D planta baixa     3D interativo + standalone
   (html/svg/png)     (html/svg/png)      (órbita, sol, passeio, snapshots)
```

## Cenário A — terreno vazio, sem construção

1. `terreno init meu-lote --nome "Lote 12x30"`
2. `python3 ferramentas/terreno.py kml lote.kml`
3. Conferir frente e medidas: `medidas --frente-face S --frente-metros 12 --area 360 ...`
4. Garantir que a casa está vazia: `casa vazia` (o KML sem polígono de casa já cria assim).
5. Gerar e abrir: `gerar` e `abrir`.
6. Depois, se quiser estudar uma casa: use o editor integrado
   (`python3 ferramentas/terreno.py editor` → `2d/editor_planta.html`), ou desenhe em qualquer
   app (Penpot, Figma, Excalidraw, papel) → exporte/fotografe → `casa imagem planta.png --tipo
   projetada --fonte "..."` → o agente lê a imagem e cadastra os ambientes com
   `casa ambientes quartos.json` → `gerar`. Também é possível só ditar as medidas.
7. Estudos de cobertura/volume: `proposta adicionar ...`.

## Cenário B — casa existente com KML + fotos + planta (Penpot opcional)

1. No Google Earth, desenhar polígono do terreno e polígono da projeção da casa; exportar KML.
2. Desenhar/ajustar a planta baixa interna como preferir:
   - **Sem Penpot**: `python3 ferramentas/terreno.py editor` abre o editor integrado; adicione
     cômodos, arraste/redimensione, opcionalmente carregue uma foto de croqui como fundo e
     baixe `quartos.json`.
   - **Com Penpot** (MCP ou manual): convenção do projeto original **100 px = 1 m**, medidas
     livres separadas das paredes, grupos para paredes/aberturas/cotas/legendas; exportar PNG.
   - **Outro app**: Figma, Excalidraw, draw.io, LibreOffice Draw, Slides ou croqui no papel
     fotografado; exportar imagem.
3. `terreno init casa --nome "Minha Casa" --kml terreno_e_casa.kml`
4. Registrar medidas reais do terreno e da casa (`medidas`), inclusive face da frente.
5. `casa imagem planta.png --tipo existente --fonte "Nome da ferramenta"` (pule se usou só o
   editor/medidas)
6. O arquivo `quartos.json` (baixado do editor ou montado pelo agente a partir da imagem e
   das medidas informadas) tem `ambientes`, `portas`, `janelas`, `cobertura`, `paredes_m`,
   `pe_direito_m`; rode `casa ambientes quartos.json`.
7. `gerar` e `abrir`.
8. Fotos do local (`02_fotos_local/`, `03_fotos_restauradas/`) servem de referência para
   conferir aparência no 3D e na planta. A CLI não processa fotos.

## Cenário C — casa existente só com medidas e conversa (sem imagem)

Se você não tiver imagem do Penpot, informe as medidas livres de cada cômodo e a posição
deles no lote. O agente monta o mesmo `quartos.json`. Exemplo mínimo para definir a posição
dos ambientes:

```json
[
  {"nome": "Sala", "x": 1.7, "y": 4.2, "largura": 5.0, "profundidade": 3.6, "tipo": "sala"},
  {"nome": "Cozinha", "x": 6.85, "y": 4.2, "largura": 2.9, "profundidade": 3.6, "tipo": "cozinha"}
]
```

Se a posição relativa dos cômodos ainda não estiver clara, descreva em palavras ("sala na
frente à esquerda, cozinha na frente à direita, dois quartos atrás") e confirme o desenho
gerado; ajuste `x/y` conforme necessário. O 2D/3D mostra o resultado em segundos.

## Pedidos de alteração

| Pedido | Onde muda | Comando |
|---|---|---|
| Medida real do terreno | `terreno.medidas_conferidas`, `terreno.poligono` | `medidas ...` |
| Tamanho/posição de cômodo | `casa.ambientes` | editar JSON + `casa ambientes` |
| Nova porta/janela | `casa.portas` / `casa.janelas` | `casa elementos ...` |
| Cobertura (tipo, inclinação, beiral) | `casa.cobertura` | editar JSON |
| Terreno vazio ou casa removida | `casa.tipo` | `casa vazia` |
| Varanda, área gourmet, ampliação | `propostas[]` | `proposta adicionar/remover` |
| Canal, fossa, ponto | `infraestrutura[]` | `infra adicionar/remover` |
| Observação / hipótese | `notas[]` | `medidas --nota ...` |
| Marco do projeto | `dados/snapshots/<nome>.json` | `snapshot salvar <nome>` |

Depois de qualquer alteração, `gerar` reescreve todos os visuais. Para comparar versões, use
o seletor de snapshots no 3D; a versão atual continua sendo `projeto.json`.

## git

O projeto criado pelo `init` já vem com `.gitignore`. Fluxo sugerido:

```bash
git add -A
git commit -m "feat: adicionar varanda dos fundos"
git push
```

Use `snapshot salvar nome --commit` para salvar a versão e commitar em um passo. Faça push
quando houver remoto configurado.
