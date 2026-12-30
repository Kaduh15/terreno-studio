# Casa Existente 16 × 31 m

Projeto de terreno e casa criado com **terreno-studio**.

## Ver agora

```bash
python3 ferramentas/terreno.py gerar
python3 ferramentas/terreno.py abrir
```

O hub abre em `05_estudos_e_plantas/index.html` com implantação 2D, planta baixa e modelo 3D (inclusive `3d/standalone.html` para celular).

## Editar

1. Ajuste `projeto.json` ou use `python3 ferramentas/terreno.py ...` (veja `AGENTS.md`).
2. Rode `python3 ferramentas/terreno.py gerar`.
3. Salve versões com `snapshot salvar <nome>`.

## Estrutura

- `projeto.json` — fonte única de verdade (terreno, casa, ambientes, propostas, notas)
- `01_mapa_e_medicoes/` — KML e imagens de base
- `03_planta_baixa/` — imagem da planta baixa (Penpot ou qualquer outra origem)
- `05_estudos_e_plantas/` — saídas geradas (2D, 3D e hub)
- `dados/snapshots/` — versões salvas
- `ferramentas/` — CLI `terreno.py` e templates
