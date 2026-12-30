---
name: terreno-snapshot
description: Salva, lista ou remove versões (snapshots) do projeto.
---

Use a skill `terreno-studio`. Argumentos: (argumentos enviados pelo usuário na mensagem)

- Salvar: `python3 ferramentas/terreno.py snapshot salvar NOME` (adicione `--commit` para commitar no git quando o usuário pedir).
- Listar: `python3 ferramentas/terreno.py snapshot listar`.
- Remover: `python3 ferramentas/terreno.py snapshot remover NOME`.
Informe o nome do snapshot e onde ele aparece (seletor de versões no modelo 3D).
