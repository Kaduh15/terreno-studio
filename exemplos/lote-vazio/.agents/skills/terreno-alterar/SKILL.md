---
name: terreno-alterar
description: Aplica um pedido de alteração no projeto (casa, terrenos, propostas) e regenera os visuais.
---

Use a skill `terreno-studio`. Pedido do usuário: (argumentos enviados pelo usuário na mensagem)

1. Rode `python3 ferramentas/terreno.py status`.
2. Traduza o pedido para alterações mínimas em `projeto.json` (ou use `medidas`, `casa`, `proposta`, `infra` da CLI). Nunca reescreva os arquivos de `05_estudos_e_plantas/` nem `ferramentas/`.
3. Rode `python3 ferramentas/terreno.py gerar` e verifique que a saída não teve erro.
4. Se for um marco pedido ou relevante, salve `python3 ferramentas/terreno.py snapshot salvar nome-curto`.
5. Responda com o resumo do que mudou e os links para conferir. Se o pedido for ambíguo em medida crítica, pergunte antes de inventar.
