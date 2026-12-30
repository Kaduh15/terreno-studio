# terreno-studio

Kit replicável para transformar um terreno em estudo visual: **KML do Google Earth → medidas
reais → planta baixa (Penpot, editor integrado ou qualquer imagem/medidas) → implantação 2D
interativa + planta baixa cotada + modelo 3D com simulação de sol**. Funciona com qualquer agente (OpenCode, Claude Code, Codex,
Antigravity) e sem depender de o modelo reescrever visualizadores a cada pedido.

## O que ele gera

| Saída | Descrição |
|---|---|
| `05_estudos_e_plantas/index.html` | Hub com miniaturas, links e notas |
| `05_estudos_e_plantas/2d/implantacao.html` | Implantação interativa: camadas, zoom, trena em metros, SVG e PNG |
| `05_estudos_e_plantas/2d/planta_baixa.html` | Planta cotada com ambientes, portas, janelas e imagem de referência (opcional) |
| `05_estudos_e_plantas/2d/editor_planta.html` | Editor de ambientes no navegador (sem Penpot): arrastar, redimensionar, fundo de croqui e exportar `quartos.json` |
| `05_estudos_e_plantas/3d/index.html` | Modelo 3D: órbita, vistas, cômodos, coberturas/propostas, infraestrutura, sol por data/hora, passeio WASD e snapshots |
| `05_estudos_e_plantas/3d/standalone.html` | Versão em arquivo único (abre no celular/offline) |

Tudo é derivado de **`projeto.json`**. A CLI `ferramentas/terreno.py` (Python 3 sem dependências
externas) faz o build; o agente só edita dados ou chama comandos curtos.

## Instalação

```bash
git clone https://github.com/Kaduh15/terreno-studio.git
cd terreno-studio
./instalar.sh
```

O `instalar.sh`:

- cria o comando `terreno` em `~/.local/bin/terreno`;
- instala a skill `terreno-studio` em `~/.agents/skills`, OpenCode, Claude Code, Codex e Antigravity;
- instala os comandos `/terreno-*` em OpenCode, Claude Code e Codex, e como skills-comando no
  padrão `.agents/skills` (usado pelo Antigravity e pelo OpenCode).

Para usar sem instalar nada, chame `python3 /caminho/terreno-studio/ferramentas/terreno.py`.

## Começar em poucos comandos

```bash
terreno init meu-terreno --nome "Meu Terreno"
cd meu-terreno

# 1) KML do Google Earth (polígono do terreno e, opcionalmente, da casa)
python3 ferramentas/terreno.py kml caminho/terreno.kml

# 2) Medidas reais (o que o KML não garante)
python3 ferramentas/terreno.py medidas --frente-face O --frente-metros 10 --fundos-metros 10 \
  --lado-norte 30 --lado-sul 30 --area 300

# 3) Terreno vazio: nada mais a fazer na casa.
#    Com casa: imagem de qualquer origem (Penpot opcional) + ambientes medidos
python3 ferramentas/terreno.py casa imagem planta.png --tipo existente --fonte "Penpot"
# (o agente lê a imagem, confirma medidas com você e grava quartos.json)
python3 ferramentas/terreno.py casa ambientes quartos.json

# 4) Gerar e abrir
python3 ferramentas/terreno.py gerar
python3 ferramentas/terreno.py abrir
```

O `abrir` sobe um servidor local em `http://127.0.0.1:8765` e imprime os links do hub, 2D e 3D.
Para parar: `python3 ferramentas/terreno.py abrir --parar`.

## Exemplos prontos

- [`exemplos/lote-vazio/`](exemplos/lote-vazio/) — lote de 12 × 30 m (360 m²) com casa projetada
  de 5 ambientes, proposta de área gourmet e snapshot. Abra
  `exemplos/lote-vazio/05_estudos_e_plantas/index.html`.
- [`exemplos/casa-existente/`](exemplos/casa-existente/) — terreno de 16 × 31 m com casa
  existente vinda do KML, 5 ambientes, canal, fossa, varanda proposta e snapshot. Abra
  `exemplos/casa-existente/05_estudos_e_plantas/index.html`.

Os dois usam coordenadas e medidas sintéticas para servirem de referência e de teste.

## Fluxo com agentes de IA

Comandos disponíveis depois do `instalar.sh`:

| Comando | Uso |
|---|---|
| `/terreno-iniciar` | Cria/retoma o projeto, importa KML, pergunta o essencial e gera |
| `/terreno-kml` | Importa um KML e regenera |
| `/terreno-medidas` | Registra medidas reais do terreno/casa |
| `/terreno-planta` | Importa a imagem do Penpot e cadastra os ambientes |
| `/terreno-gerar` | Rebuild dos visuais |
| `/terreno-alterar` | Aplica um pedido ("aumenta a sala", "faz uma varanda") e regenera |
| `/terreno-snapshot` | Salva/lista versões |
| `/terreno-status` | Resumo curto do projeto |

Cada agente lê a skill [`SKILL.md`](SKILL.md) e o `AGENTS.md` criado no projeto. Para a planta
baixa, o **Penpot é opcional**: quem tem servidor/MCP pode desenhar nele; quem não tem pode
usar o editor integrado (`/terreno-planta` ou `2d/editor_planta.html`), qualquer app de
desenho (Figma, Excalidraw, draw.io, Slides), um croqui no papel fotografado, ou apenas
ditar as medidas dos cômodos. Veja [docs/penpot-e-plantas.md](docs/penpot-e-plantas.md) e
[docs/agentes.md](docs/agentes.md).

## Estrutura do repositório

```text
terreno-studio/
├── SKILL.md                  Skill principal (OpenCode, Claude, Codex, Antigravity)
├── instalar.sh               Instala CLI, skill e comandos nos agentes
├── comandos/                 Comandos /terreno-* (fonte única)
├── ferramentas/              CLI e geradores copiados para cada projeto
│   ├── terreno.py
│   ├── nucleo/               projeto, kml, svg2d, gerar, scaffold
│   ├── templates/            visualizadores 2D/3D, hub, docs do projeto
│   └── libs/three.min.js
├── exemplos/                 Projetos completos de referência
├── docs/                     Fluxo, modelo de dados, Penpot, agentes, análise do projeto original
├── testes/                   Testes automatizados
└── testar.sh
```

## Documentação

- [Fluxo de trabalho](docs/fluxo-de-trabalho.md)
- [Modelo de dados (`projeto.json`)](docs/modelo-de-dados.md)
- [Planta baixa com ou sem Penpot](docs/penpot-e-plantas.md)
- [Agentes e comandos](docs/agentes.md)
- [KML, coordenadas e sol](docs/sol-e-kml.md)
- [Análise do projeto original e decisões](docs/analise-projeto-original.md)
- [Como testar](docs/testes.md)

## Limites

Ferramenta de planejamento visual. O KML tem margem de erro da imagem de satélite; a projeção
é plana local; o sol usa fórmula aproximada; medidas internas devem ser conferidas com trena.
Antes de construir, valide medidas, normas municipais, estrutura e instalações com profissional
habilitado.

## Licença

MIT. Three.js incluído em `ferramentas/libs/three.min.js` sob licença MIT própria
(`LICENSE-three.txt`).
