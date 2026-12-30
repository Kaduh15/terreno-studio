---
name: terreno-medidas
description: Registra medidas reais do terreno/casa e atualiza os visuais.
---

Use a skill `terreno-studio`. Argumentos: (argumentos enviados pelo usuário na mensagem)

1. Rode `python3 ferramentas/terreno.py status` para ver o que já existe.
2. Aplique as medidas informadas com `python3 ferramentas/terreno.py medidas ...` (opções: `--poligono`, `--area`, `--perimetro`, `--frente-metros`, `--fundos-metros`, `--lado-norte`, `--lado-sul`, `--frente-face`, `--casa-poligono`, `--casa-retangulo`, `--sem-casa`, `--pe-direito`, `--parede`, `--nota`).
3. Para áreas internas/ambientes, use o JSON de `casa ambientes` conforme a skill.
4. Mantenha a distinção entre medida confirmada, estimativa e hipótese nas notas (`--nota-status`).
5. Os comandos já rebuildam; confirme os arquivos com `status` e responda de forma curta com o que mudou.
