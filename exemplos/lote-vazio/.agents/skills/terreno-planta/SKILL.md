---
name: terreno-planta
description: Importa uma imagem de planta baixa (Penpot ou qualquer origem), usa o editor integrado ou cadastra ambientes por medidas.
---

Use a skill `terreno-studio`. Argumentos: (argumentos enviados pelo usuário na mensagem)

1. Se o usuário informou uma imagem da planta (Penpot, Figma, Excalidraw, croqui fotografado etc.), rode `python3 ferramentas/terreno.py casa imagem ARQUIVO --tipo existente` (ou `--tipo projetada` em terreno vazio). Se não tiver informado, pergunte se prefere enviar uma imagem, usar o editor integrado (`python3 ferramentas/terreno.py editor` → `05_estudos_e_plantas/2d/editor_planta.html` → baixar `quartos.json`) ou só ditar as medidas dos cômodos. O Penpot não é obrigatório.
2. Abra/leia a imagem para identificar cômodos, cotas, portas e janelas. Se faltarem medidas para algum ambiente, pergunte só o necessário; não invente medidas sem escala confirmada.
3. Monte um JSON no formato da skill (`ambientes`, `portas`, `janelas`, `cobertura`, `paredes_m`, `pe_direito_m`) e rode `python3 ferramentas/terreno.py casa ambientes quartos.json`.
4. Rode `python3 ferramentas/terreno.py gerar` e informe os links da planta baixa e do 3D.
5. Se o usuário tiver Penpot via MCP e pedir para desenhar/editar a planta lá, use a skill `plantas`/ferramentas Penpot, mantenha escala 100 px = 1 m e exporte a imagem para `03_planta_baixa/`. Se ele não tiver Penpot, conduza pelo editor integrado ou pelo JSON de ambientes; não peça instalação do Penpot.
