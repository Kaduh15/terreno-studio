# Penpot e planta baixa

O desenho da planta baixa é feito no **Penpot** (aqui chamado também de "plantas"). A CLI do
terreno-studio não desenha no Penpot sozinha: ela organiza o recebimento da planta como
**imagem de referência** e como **ambientes em medidas** no `projeto.json`.

> O nome correto da ferramenta é **Penpot** (P-E-N-P-O-T); é ele que aparece no servidor MCP
> e no plugin `plantas` do ambiente.

## Opção 1 — exportar imagem do Penpot e conversar com o agente

1. No Penpot, desenhe ou ajuste a planta em uma prancheta versionada:
   - escala preferida: **100 px = 1 m**;
   - medidas **livres** dos ambientes separadas das espessuras de parede (por exemplo, 15 cm);
   - grupos distintos para paredes, aberturas, cotas e legendas;
   - indique Norte, nascente, poente, grade métrica, cotas e áreas.
2. Exporte a prancheta como PNG (JPG ou SVG também funcionam).
3. No projeto:
   ```bash
   python3 ferramentas/terreno.py casa imagem caminho/planta.png --tipo existente
   # para terreno vazio com casa a projetar: --tipo projetada
   ```
   A imagem é copiada para `03_planta_baixa/penpot/` e aparece como referência na planta
   baixa (PNG/JPG/SVG até 3,5 MB).
4. Peça ao agente: "leia a planta em `03_planta_baixa/penpot/planta.png`, confirme as medidas
   comigo e cadastre os ambientes". O agente lê a imagem, pergunta só as medidas que faltam
   (não inventa escala) e grava um JSON como o abaixo:

```json
{
  "tipo": "existente",
  "fonte_medidas": "Planta Penpot + medidas informadas",
  "paredes_m": 0.15,
  "pe_direito_m": 2.8,
  "ambientes": [
    {"nome": "Sala", "x": 1.7, "y": 4.2, "largura": 5.0, "profundidade": 3.6, "tipo": "sala"},
    {"nome": "Cozinha", "x": 6.85, "y": 4.2, "largura": 2.9, "profundidade": 3.6, "tipo": "cozinha"},
    {"nome": "Quarto 1", "x": 1.7, "y": 7.95, "largura": 3.4, "profundidade": 3.4, "tipo": "quarto"},
    {"nome": "Banheiro", "x": 5.25, "y": 7.95, "largura": 1.4, "profundidade": 3.4, "tipo": "banheiro"},
    {"nome": "Quarto 2", "x": 6.8, "y": 7.95, "largura": 2.95, "profundidade": 3.4, "tipo": "quarto"}
  ],
  "portas": [
    {"id": "P1", "x": 2.6, "y": 4.2, "largura": 0.9, "parede": "h", "sentido": 1}
  ],
  "janelas": [
    {"id": "J1", "x": 7.7, "y": 4.2, "largura": 1.0, "parede": "h"}
  ],
  "cobertura": {"tipo": "duas_aguas", "ridge": "auto", "inclinacao_pct": 25, "beiral_m": 0.45}
}
```

5. Cadastre e gere:
   ```bash
   python3 ferramentas/terreno.py casa ambientes quartos.json
   python3 ferramentas/terreno.py gerar
   ```

Os `x, y` de cada ambiente são o canto sudoeste (inferior esquerdo no desenho com Norte para
cima) em metros, usando o mesmo sistema do terreno: `+X` Leste, `+Y` Norte. Se o KML já trouxe
o polígono da casa, ele é mantido como projeção externa; caso contrário, o CLI estima a
projeção pela caixa dos ambientes mais `paredes_m`.

## Opção 2 — usar o Penpot via MCP no próprio agente

Se o MCP `penpot` estiver conectado no agente (como no ambiente original), o agente pode ler
e editar a planta diretamente:

- use a skill/plugin `plantas` (`~/.local/share/codex-marketplaces/terreno-casa/plugins/penpot-plantas/skills/plantas/SKILL.md`);
- confirme arquivo e página antes de editar, preserve originais e crie prancheta versionada;
- mantenha 100 px = 1 m e formas/textos editáveis;
- exporte a imagem atualizada e importe com `casa imagem` para o 2D/3D acompanharem;
- atualize `ambientes` no `projeto.json` com as mesmas medidas da planta (a CLI não lê o
  arquivo `.fig`/Penpot diretamente).

A CLI não substitui o Penpot na edição da planta: ela cuida da implantação, da planta cotada
derivada dos ambientes, do 3D e dos builds. O fluxo recomendado é manter a planta detalhada
no Penpot e usar `projeto.json` como resumo geométrico para os visuais.

## Sem imagem do Penpot

Basta informar os ambientes (medidas e posição) em JSON. O agente pode montar o JSON a partir
da conversa ("sala 5×3,6 na frente, cozinha 2,9×3,6 ao lado..."). O desenho cotado e o 3D são
gerados a partir disso. Veja [modelo-de-dados.md](modelo-de-dados.md) para portas, janelas e
cobertura.
