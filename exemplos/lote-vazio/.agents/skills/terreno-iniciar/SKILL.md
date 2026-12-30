---
name: terreno-iniciar
description: Inicia ou retoma o projeto de terreno: importa KML, confere medidas, cadastra a casa e gera os visuais.
---

Use a skill `terreno-studio`. Argumentos do usuário: (argumentos enviados pelo usuário na mensagem)

Se não existir `projeto.json` aqui, crie o projeto com `terreno init . --nome "Meu Terreno"` (ou `python3 /caminho/terreno-studio/ferramentas/terreno.py init . --nome "Meu Terreno"`) e entre na pasta. Depois siga nesta ordem, sem pedir o que já está nos arquivos:

1. Rode `python3 ferramentas/terreno.py status`.
2. Se o terreno ainda não tem polígono: peça o arquivo `.kml` do Google Earth (ou um polígono em metros) e importe com `python3 ferramentas/terreno.py kml ARQUIVO.kml`.
3. Confirme com o usuário apenas o essencial: face da frente (O/L/N/S), medidas reais do terreno e se a casa é existente, projetada ou se é terreno vazio. Registre com `medidas` e `casa vazia` quando for o caso.
4. Se houver casa existente ou projetada com planta no Penpot, siga o fluxo da skill: importe a imagem (`casa imagem ...`) e cadastre os ambientes (`casa ambientes ...`).
5. Rode `python3 ferramentas/terreno.py gerar` e `python3 ferramentas/terreno.py abrir`. Responda em português com um resumo curto e os links/caminhos gerados.
