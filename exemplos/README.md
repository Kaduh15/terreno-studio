# Exemplos

Os dois projetos são sintéticos (coordenadas fictícias, sem dados reais de imóveis) e servem
como referência visual e teste de ponta a ponta.

| Pasta | Cenário | Conteúdo |
|---|---|---|
| `lote-vazio/` | Lote 12 × 30 m (360 m²), sem construção, depois casa projetada | KML `lote_12x30.kml`, casa projetada com 5 ambientes, portas/janelas, cobertura, proposta de área gourmet, snapshot `01-casa-projetada` |
| `casa-existente/` | Casa existente vinda do KML + ambientes medidos | KML `terreno_e_casa.kml` (terreno 494 m² e casa 62,21 m²), 5 ambientes, canal, fossa, varanda proposta, snapshot `01-existente` |

Abra o hub de cada um em `05_estudos_e_plantas/index.html` ou o 3D em
`05_estudos_e_plantas/3d/standalone.html` (arquivo único, funciona offline).

Cada pasta tem cópia própria de `ferramentas/` e `projeto.json`. Para regenerar:

```bash
cd exemplos/lote-vazio
python3 ferramentas/terreno.py gerar
```
