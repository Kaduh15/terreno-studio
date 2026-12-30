# AGENTS.md — repositório terreno-studio

Este repositório contém a CLI, a skill e os templates do terreno-studio. Para uso em projetos
de terreno, consulte [SKILL.md](./SKILL.md) e [README.md](./README.md).

## Regras para alterar este repositório

- Os geradores copiados em cada projeto saem de `ferramentas/`; ao mudar templates ou núcleo,
  rode `./testar.sh` e regenere os exemplos (`python3 testes/gerar_exemplos.py` quando
  disponível ou repita os comandos documentados em `docs/testes.md`).
- Não inclua dados reais de imóveis nos exemplos públicos (use coordenadas sintéticas).
- Não edite manualmente as saídas dos exemplos (`exemplos/*/05_estudos_e_plantas/`): rode a
  CLI local do exemplo para atualizar.
- A fonte da skill é `SKILL.md`; os comandos são `comandos/terreno-*.md`. O `instalar.sh`
  distribui os dois para os agentes.
- Python apenas com biblioteca padrão na CLI. Three.js fica em `ferramentas/libs/` com a
  licença MIT própria.
- Testes: `./testar.sh`.
