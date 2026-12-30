---
description: Importa a planta baixa do Penpot (imagem) e/ou cadastra os ambientes da casa.
---

Use a skill `terreno-studio`. Argumentos: $ARGUMENTS

1. Se o usuário informou uma imagem da planta (exportada do Penpot), rode `python3 ferramentas/terreno.py casa imagem ARQUIVO --tipo existente` (ou `--tipo projetada` em terreno vazio).
2. Abra/leia a imagem para identificar cômodos, cotas, portas e janelas. Se faltarem medidas para algum ambiente, pergunte só o necessário; não invente medidas sem escala confirmada.
3. Monte um JSON no formato da skill (`ambientes`, `portas`, `janelas`, `cobertura`, `paredes_m`, `pe_direito_m`) e rode `python3 ferramentas/terreno.py casa ambientes quartos.json`.
4. Rode `python3 ferramentas/terreno.py gerar` e informe os links da planta baixa e do 3D.
5. Se o usuário tiver Penpot via MCP e pedir para desenhar/editar a planta lá, use a skill `plantas`/ferramentas Penpot, mantenha escala 100 px = 1 m e exporte a imagem para `03_planta_baixa/penpot/`.
