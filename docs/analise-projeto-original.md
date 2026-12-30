# Análise do projeto original (Terreno e Casa) e decisões do terreno-studio

Este documento registra o que foi observado no projeto original — desenvolvido em 30/12/2026
com **Codex**, **Antigravity**, **Penpot via MCP** e **OpenCode** (sessões locais analisadas) —
e como o terreno-studio generaliza o fluxo. Nenhum dado pessoal do imóvel original é copiado
para este repositório; os exemplos usam coordenadas e medidas sintéticas.

## O que foi feito no projeto original

1. **Levantamento**
   - KML do Google Earth com polígono do terreno (1.160,84 m² e perímetro 163,5 m no painel) e
     da casa (153,27 m²). Capturas de satélite e painéis de medição em `01_mapa_e_medicoes/`.
   - 10 fotos do celular em `02_fotos_local/` e 10 versões restauradas em `03_fotos_restauradas/`.
   - Tabela de infraestrutura nos fundos (canal a céu aberto e fossa) marcada sobre imagem de
     satélite e registrada manualmente no `AGENTS.md`.

2. **Tentativa de interpolação fotográfica com IA**
   - O Codex gerou fotos intermediárias entre ângulos (pilotos v01–v03). O resultado não
     preservou a casa: segundo o usuário na sessão, "a janela está no lugar errado... ficou
     uma casa totalmente diferente". O estudo foi arquivado e o 3D passou a usar KML + medidas
     + planta, com as fotos servindo de conferência.

3. **Planta baixa e reforma no Penpot**
   - Começou no Figma (croqui com 100 px = 1 m confirmado), migrou para Penpot self-hosted via
     MCP remoto depois do limite do Figma.
   - Foi criado um plugin/skill `plantas` para orientar o agente: confirmar arquivo/página,
     preservar originais, criar prancheta versionada, manter 100 px/m, separar medidas livres
     de paredes, indicar Norte/grade/cotas e reler antes de concluir.
   - Ajustes sucessivos: paredes retas, alinhamento do banheiro 1, hall de 1,00 × 1,40 m,
     portas P1–P6, sala/cozinha integradas com balcão, calçada frontal de 5 m, extensão dos
     fundos em 2,10 m (Casa-v07), área lateral de 3,5 m com cobertura de 3 águas (Casa-v08).

4. **Modelo 3D**
   - Código Three.js escrito e editado à mão (config, geometria da casa e do terreno, materiais,
     iluminação, sol, controles, UI) com centenas de commits ao longo do dia.
   - Correções de telhado entre agentes: o Codex ajustou cumeeira a 6,13 m da frente, igualou
     pés-direitos de J1/J3 e chegou a 18,31% nos fundos; o Antigravity gerou uma versão com
     inclinação errada no telhado da cozinha, e o Codex precisou escrever um prompt de correção
     para o Antigravity aplicar (sessão de 11:02).
   - Recurso de snapshots: `gerar_modelo.py` lia o `standalone.html` de commits antigos via
     `git show`, comprimia em base64+gzip e embutia no seletor. Funcionou, mas cada snapshot
     carrega um HTML completo histórico e o gerador é específico daquele projeto.
   - Modelo final com visita interna em primeira pessoa (WASD, colisões, portas interativas),
     propostas de áreas, muro de 2,20 m, manilhamento do canal e comparação com as 10 fotos.

5. **Conversas sobre custos e decisões**
   - Cálculo de tijolos/cimento/areia e preço de muro na região. O usuário pediu refação de
     ferro por excesso, mostrando a necessidade de contas verificáveis fora do "achismo" do
     modelo.

## Gargalos e riscos observados

| Problema | Evidência nas sessões | Efeito |
|---|---|---|
| Conhecimento espalhado em um `AGENTS.md` de ~22 KB + prompts longos | Repetição de medidas, telhado, caixas d'água e regras em vários turnos | Muitos tokens por sessão e risco de trechos desatualizados |
| Código 3D/2D escrito à mão por modelo | Vários commits de correção de geometria; divergência Codex × Antigravity no telhado | Regressões geométricas e retrabalho caro |
| Visualizadores acoplados a um imóvel | `config.js` e HTMLs com coordenadas e medidas fixas do terreno original | Replicar para outro terreno exigiria reescrever milhares de linhas |
| Snapshot por HTML histórico | `gerar_modelo.py` busca `standalone.html` no git e recomprime | Artefatos grandes; snapshot acoplado ao commit do gerador |
| Planta no Penpot sem ponte para o 2D/3D | Imagem/`.fig` exportados manualmente; medidas transcritas por conversa | Retrabalho e risco de divergência entre planta e modelo |
| Ciclos de QA visual no navegador | Codex abrindo páginas, comparando foto a foto e capturando screenshots | Consome tokens e tempo em ajustes que poderiam ser dados |
| Nomenclatura por voz | Transcrições automáticas trocavam o nome "Penpot" | Confusão em prompts e documentação; este kit padroniza o nome Penpot |
| Medidas misturadas com estimativas | Notas do proprietário, KML aproximado e hipóteses de desenho no mesmo texto | Dificuldade de saber o que já foi confirmado em campo |

## O que foi mantido

- **KML do Google Earth como base obrigatória** e coordenadas locais em metros com `+X` Leste /
  `+Y` Norte, preservando orientação e insolação.
- **Penpot como ferramenta da planta baixa**, com 100 px = 1 m, medidas livres e imagem de
  referência. A skill `plantas` continua sendo a responsável pela edição no Penpot.
- **Medidas internas como dados separados das paredes**.
- **Separação entre fato, estimativa e hipótese**, agora explícita em `notas[].status`.
- **Fluxo visual**: implantação 2D interativa (camadas + trena), planta baixa cotada, 3D com
  órbita/passeio/propostas/sol e seletor de versões (snapshots).
- **Git**: histórico na `main`, Conventional Commits, snapshots versionados.

## O que mudou no terreno-studio

1. **Fonte única de verdade em JSON (`projeto.json`)**: terreno, casa, ambientes, portas,
   janelas, cobertura, infraestrutura, propostas e notas. O `AGENTS.md` do projeto tem poucas
   linhas e aponta para a CLI; não duplica medidas.
2. **CLI determinística** (`ferramentas/terreno.py`): importa KML, registra medidas, cadastra
   imagem do Penpot e ambientes, propostas e infraestrutura, gera todos os visuais, salva
   snapshots, sobe servidor local e imprime resumo curto. O agente executa comandos em vez de
   escrever HTML/Three.js.
3. **Visualizadores genéricos**:
   - 2D por SVG a partir de polígonos/ambientes (sem coordenadas fixas de um imóvel);
   - 3D montado em runtime a partir do JSON: terreno de qualquer formato, casa por polígono
     e/ou ambientes, cobertura de duas águas/laje configurável, propostas translúcidas,
     infraestrutura, sol por latitude/longitude/data/hora e snapshots em JSON (leves, não HTML).
   - `standalone.html` único para celular.
4. **Ponte com o Penpot**: a imagem exportada é copiada e exibida como referência; o agente
   multimodal lê a imagem e transcreve ambientes com as medidas confirmadas pelo usuário. O
   schema está documentado e há um comando para importar tudo de uma vez.
5. **Multiagente desde o início**: uma skill `SKILL.md` e comandos `/terreno-*` instalados para
   OpenCode, Claude Code, Codex e Antigravity, além de cópia local em cada projeto. Qualquer
   agente que saiba rodar comandos de shell consegue continuar o projeto.
6. **Economia de tokens**: `status` curto, `gerar` determinístico, comandos prontos, nenhuma
   leitura obrigatória de arquivos grandes, nenhuma repetição de medidas no contexto.
7. **Exemplos e testes**: dois projetos sintéticos completos (lote vazio com casa projetada;
   casa existente vinda do KML) e testes automatizados de CLI, geração, servidor e render 3D.

## Limites assumidos

- A transcrição imagem do Penpot → `ambientes` ainda depende de leitura multimodal e das
  medidas confirmadas pelo usuário; não há OCR/visão computacional embutido na CLI.
- O 3D é uma maquete visual genérica (paredes externas vazadas, telhado de duas águas/laje,
  sem esquadrias 3D nem telha individual). Detalhes finos continuam possíveis no Penpot ou em
  evolução futura do código.
- O terreno-studio não substitui projeto legal, estrutural, elétrico, hidráulico ou
  topográfico.
