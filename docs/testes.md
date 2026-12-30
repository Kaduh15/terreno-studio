# Testes

Os testes usam a biblioteca padrão do Python (`unittest`) e exercitam a CLI de ponta a ponta.

```bash
cd terreno-studio
./testar.sh
```

O que é verificado:

1. Leitura de KML sintético (área, perímetro, casa e arestas) e opção `--alinhar`.
2. Fluxo de terreno vazio: `init → kml → medidas → casa ambientes → proposta → gerar → snapshot`.
3. Fluxo de casa existente: `kml` com polígono de casa, ambientes, infraestrutura e snapshot.
4. Arquivos gerados: SVG com camadas e metadados de escala; PNG quando `rsvg-convert` existe;
   HTML 2D com script; 3D com `window.MODELO` e standalone único; snapshots no seletor.
5. Importação de imagem do Penpot (`casa imagem`) e cálculo de área por `medidas --poligono`.
6. Servidor local (`abrir --sem-navegador` → requisição HTTP → `abrir --parar`).
7. Render 3D e editor de planta em navegador headless quando há Chromium/Helium no sistema:
   verifica `data-pronto="1"` e ausência de `data-erro`.
8. Validação de sintaxe JavaScript com `node --check` quando `node` existe.

Para testar manualmente o KML real do projeto original sem publicar os dados:

```bash
terreno init /tmp/teste-original --nome "Teste Original"
cd /tmp/teste-original
python3 ferramentas/terreno.py kml /caminho/do/mapa_terreno_e_casa.kml
python3 ferramentas/terreno.py status
```

O resultado no projeto original foi: terreno 1.155,97 m² (plano) / 163,5 m de perímetro,
casa 152,65 m² de projeção, 8 lados com azimutes e 3D renderizando sem erros.
