---
description: Importa um KML do Google Earth como base do terreno e gera os visuais.
argument-hint: "[instrução ou arquivo]"
---

Use a skill `terreno-studio`. Argumentos: $ARGUMENTS

1. Identifique o arquivo `.kml` indicado (ou peça o caminho).
2. Rode `python3 ferramentas/terreno.py kml ARQUIVO.kml` (adicione `--alinhar` se o usuário pedir o lote em esquadro).
3. Leia a saída (área, perímetro, arestas com azimute e eventual casa) e pergunte ao usuário qual lado é a frente, se ainda não estiver definido. Ajuste com `medidas --frente-face O|L|N|S`.
4. Se a saída indicar casa errada ou ausente, use `--casa NOME` ou `--sem-casa` e rode de novo.
5. Rode `python3 ferramentas/terreno.py gerar` se necessário e informe os links gerados.
