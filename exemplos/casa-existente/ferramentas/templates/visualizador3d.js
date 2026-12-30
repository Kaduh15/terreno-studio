/* Visualizador 3D genérico do terreno-studio (Three.js global, sem build). */
(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const M = window.MODELO || { projeto: {}, snapshots: {} };
  const state = {
    projeto: M.projeto || {},
    cenaAtual: null,
    chaveSnapshot: '',
    mostrarTelhado: true,
    mostrarComodos: true,
    mostrarPropostas: true,
    mostrarInfra: true,
    solLigado: true,
    passeio: false,
    hora: 10.5,
    data: new Date(),
    tocandoSol: false,
  };

  const canvas = $('viewport');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  if ('outputColorSpace' in renderer && THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace;
  else if (THREE.sRGBEncoding) renderer.outputEncoding = THREE.sRGBEncoding;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#a9c8e2');
  scene.fog = new THREE.Fog('#b9d2e6', 140, 420);
  const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 900);

  const hemi = new THREE.HemisphereLight(0xdfefff, 0x6b6352, 0.75);
  scene.add(hemi);
  const sunLight = new THREE.DirectionalLight(0xfff1d6, 1.6);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(2048, 2048);
  sunLight.shadow.bias = -0.0006;
  scene.add(sunLight);
  scene.add(sunLight.target);

  // Orbit (câmera externa)
  const orbit = {
    alvo: new THREE.Vector3(30, 1.5, -6),
    raio: 55,
    theta: 2.4,
    phi: 1.05,
  };
  const passeio = { yaw: 0, pitch: 0, teclas: new Set() };

  // ---------------------------------------------------------------------------
  // Utilidades geométricas
  // ---------------------------------------------------------------------------
  const v3 = (x, y, z = 0) => new THREE.Vector3(x, z, -y);

  function caixaDe(polys) {
    let x1 = Infinity, y1 = Infinity, x2 = -Infinity, y2 = -Infinity;
    for (const poly of polys) {
      for (const pt of poly || []) {
        x1 = Math.min(x1, pt[0]); x2 = Math.max(x2, pt[0]);
        y1 = Math.min(y1, pt[1]); y2 = Math.max(y2, pt[1]);
      }
    }
    if (!isFinite(x1)) return { x1: 0, y1: 0, x2: 20, y2: 20 };
    return { x1, y1, x2, y2 };
  }

  function poligonoCasa(p) {
    const c = p.casa || {};
    if (c.tipo === 'vazia' && !(c.ambientes || []).length) return [];
    if (c.poligono && c.poligono.length >= 3) return c.poligono;
    if (c.poligono_estimado && c.poligono_estimado.length >= 3) return c.poligono_estimado;
    return [];
  }

  const coresAmbiente = {
    sala: '#eadcc6', cozinha: '#d8e3e8', quarto: '#e6d7e4', banheiro: '#cfe4e0',
    circulacao: '#efe9dc', servico: '#dfe4d4', garagem: '#d9dde1', varanda: '#e8dccb',
    externo: '#e3e7dd', default: '#e7e2d7',
  };

  function corAmbiente(t) { return coresAmbiente[t] || coresAmbiente.default; }

  function textoCanvas(texto, cor = '#ffffff', fundo = 'rgba(15,23,42,0.86)', borda = 'rgba(255,255,255,0.35)') {
    const linhas = String(texto).split('\n');
    const c = document.createElement('canvas');
    const ctx = c.getContext('2d');
    const fs = 44;
    ctx.font = `700 ${fs}px DejaVu Sans, Arial, sans-serif`;
    const larguraMax = Math.max(...linhas.map(l => ctx.measureText(l).width), 80);
    c.width = Math.ceil(larguraMax + 54);
    c.height = Math.ceil(linhas.length * (fs + 12) + 28);
    const g = c.getContext('2d');
    g.font = `700 ${fs}px DejaVu Sans, Arial, sans-serif`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = fundo;
    const r = 18, w = c.width, h = c.height;
    g.beginPath();
    g.moveTo(r, 0); g.lineTo(w - r, 0); g.quadraticCurveTo(w, 0, w, r);
    g.lineTo(w, h - r); g.quadraticCurveTo(w, h, w - r, h);
    g.lineTo(r, h); g.quadraticCurveTo(0, h, 0, h - r);
    g.lineTo(0, r); g.quadraticCurveTo(0, 0, r, 0); g.closePath();
    g.fill();
    g.strokeStyle = borda; g.lineWidth = 3; g.stroke();
    g.fillStyle = cor;
    linhas.forEach((l, i) => g.fillText(l, w / 2, (i + 0.5) * (h / linhas.length) + 1));
    const tex = new THREE.CanvasTexture(c);
    if ('colorSpace' in tex && THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    return { tex, aspecto: w / h };
  }

  function sprite(texto, altura = 0.62, opcoes = {}) {
    const { tex, aspecto } = textoCanvas(texto, opcoes.cor, opcoes.fundo, opcoes.borda);
    const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: opcoes.depthTest !== false });
    const sp = new THREE.Sprite(mat);
    sp.scale.set(altura * aspecto, altura, 1);
    return sp;
  }

  function liberarGrupo(g) {
    if (!g) return;
    g.traverse(o => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) {
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        mats.forEach(mt => {
          if (mt.map) mt.map.dispose();
          mt.dispose();
        });
      }
    });
  }

  // ---------------------------------------------------------------------------
  // Construção da cena a partir do projeto
  // ---------------------------------------------------------------------------
  function construir(projeto) {
    if (state.cenaAtual) {
      scene.remove(state.cenaAtual.raiz);
      liberarGrupo(state.cenaAtual.raiz);
    }
    state.cenaAtual = null;

    const raiz = new THREE.Group();
    scene.add(raiz);
    const p = projeto || {};
    const terreno = p.terreno || {};
    const casa = p.casa || {};
    const polyTerreno = (terreno.poligono || []).map(q => [Number(q[0]), Number(q[1])]);
    const fp = poligonoCasa(p);
    const rooms = casa.ambientes || [];
    const refPolys = polyTerreno.length >= 3 ? [polyTerreno] : (fp.length >= 3 ? [fp] : []);
    if (!refPolys.length && rooms.length) {
      refPolys.push(rooms.flatMap(a => [[a.x, a.y], [a.x + a.largura, a.y], [a.x + a.largura, a.y + a.profundidade], [a.x, a.y + a.profundidade]]));
    }
    const bb = caixaDe(refPolys.length ? refPolys : [[[0, 0], [20, 0], [20, 20], [0, 20]]]);
    const largura = Math.max(bb.x2 - bb.x1, 4);
    const prof = Math.max(bb.y2 - bb.y1, 4);
    const centro = v3((bb.x1 + bb.x2) / 2, (bb.y1 + bb.y2) / 2, 0);
    const tamanho = Math.max(largura, prof, 12);

    // Luz e sombra
    const sc = Math.max(tamanho * 1.2, 30);
    sunLight.shadow.camera.left = -sc; sunLight.shadow.camera.right = sc;
    sunLight.shadow.camera.top = sc; sunLight.shadow.camera.bottom = -sc;
    sunLight.shadow.camera.near = 1; sunLight.shadow.camera.far = 320;
    sunLight.shadow.camera.updateProjectionMatrix();

    // Terreno do entorno
    const matEntorno = new THREE.MeshStandardMaterial({ color: 0xc7c0ad, roughness: 1 });
    const entorno = new THREE.Mesh(new THREE.PlaneGeometry(Math.max(tamanho * 5, 180), Math.max(tamanho * 5, 180)), matEntorno);
    entorno.rotation.x = -Math.PI / 2;
    entorno.position.set(centro.x, -0.03, centro.z);
    entorno.receiveShadow = true;
    raiz.add(entorno);

    // Lote
    if (polyTerreno.length >= 3) {
      const shape = new THREE.Shape();
      polyTerreno.forEach((q, i) => i ? shape.lineTo(q[0], q[1]) : shape.moveTo(q[0], q[1]));
      shape.closePath();
      const geoLote = new THREE.ShapeGeometry(shape);
      geoLote.rotateX(-Math.PI / 2);
      const lote = new THREE.Mesh(geoLote, new THREE.MeshStandardMaterial({ color: 0xdcd6c3, roughness: 0.98 }));
      lote.position.y = 0.005;
      lote.receiveShadow = true;
      raiz.add(lote);
      const pts = polyTerreno.map(q => v3(q[0], q[1], 0.03));
      pts.push(pts[0].clone());
      const linha = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x334155 }));
      raiz.add(linha);
    }

    // Casa
    const grupoTelhado = new THREE.Group();
    const grupoComodos = new THREE.Group();
    raiz.add(grupoTelhado, grupoComodos);
    const temCasa = (casa.tipo !== 'vazia' || rooms.length) && (fp.length >= 3 || rooms.length);
    let casaCentro = centro.clone();
    if (temCasa) {
      const footprint = fp.length >= 3 ? fp : (() => {
        const w = Number(casa.paredes_m || 0.15);
        const b = caixaDe([rooms.map(a => [[a.x, a.y], [a.x + a.largura, a.y + a.profundidade]])]);
        return [[b.x1 - w, b.y1 - w], [b.x2 + w, b.y1 - w], [b.x2 + w, b.y2 + w], [b.x1 - w, b.y2 + w]];
      })();
      const b = caixaDe([footprint]);
      casaCentro = v3((b.x1 + b.x2) / 2, (b.y1 + b.y2) / 2, 0);
      const pe = Number(casa.pe_direito_m || 2.8);
      const paredeT = Number(casa.paredes_m || 0.15);
      const pisoY = 0.10;
      const alturaParede = pe + 0.20;
      const topoParede = pisoY + alturaParede;

      // Laje/piso
      const sh = new THREE.Shape();
      footprint.forEach((q, i) => i ? sh.lineTo(q[0], q[1]) : sh.moveTo(q[0], q[1]));
      sh.closePath();
      const geoLaje = new THREE.ExtrudeGeometry(sh, { depth: 0.10, bevelEnabled: false });
      geoLaje.rotateX(-Math.PI / 2);
      const corParede = casa.tipo === 'projetada' ? 0xdfe9f3 : 0xe9e3d7;
      const matLaje = new THREE.MeshStandardMaterial({ color: 0xcac3b6, roughness: 0.95 });
      const laje = new THREE.Mesh(geoLaje, matLaje);
      laje.position.y = 0.0;
      laje.receiveShadow = true; laje.castShadow = true;
      raiz.add(laje);

      // Paredes externas segmentadas (interior fica vazado para vista superior)
      const matParede = new THREE.MeshStandardMaterial({ color: corParede, roughness: 0.9 });
      const n = footprint.length;
      for (let i = 0; i < n; i++) {
        const a = footprint[i], c = footprint[(i + 1) % n];
        const dx = c[0] - a[0], dy = c[1] - a[1];
        const len = Math.hypot(dx, dy);
        if (len < 1e-4) continue;
        const seg = new THREE.Mesh(new THREE.BoxGeometry(len + paredeT, alturaParede, paredeT), matParede);
        seg.position.copy(v3((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, pisoY + alturaParede / 2));
        seg.rotation.y = Math.atan2(dy, dx);
        seg.castShadow = true; seg.receiveShadow = true;
        raiz.add(seg);
      }

      // Piso e rótulos dos ambientes
      const matLabel = [];
      rooms.forEach(a => {
        const w = Number(a.largura || 0), d = Number(a.profundidade || 0);
        if (!(w > 0 && d > 0)) return;
        const piso = new THREE.Mesh(new THREE.BoxGeometry(w - 0.02, 0.025, d - 0.02), new THREE.MeshStandardMaterial({ color: corAmbiente(a.tipo), roughness: 0.85 }));
        piso.position.copy(v3(Number(a.x) + w / 2, Number(a.y) + d / 2, pisoY + 0.015));
        piso.receiveShadow = true;
        grupoComodos.add(piso);
        const area = Number(a.area_m2 || w * d).toFixed(2).replace('.', ',');
        const sp = sprite(`${a.nome || 'Ambiente'}\n${area} m²`, 0.52, { fundo: 'rgba(30,41,59,0.86)' });
        sp.position.copy(v3(Number(a.x) + w / 2, Number(a.y) + d / 2, pisoY + 0.55));
        grupoComodos.add(sp);
        matLabel.push(sp);
      });

      // Cobertura
      const cob = casa.cobertura || {};
      const tipoCob = cob.tipo || 'duas_aguas';
      if (tipoCob !== 'nenhuma') {
        if (tipoCob === 'laje' || tipoCob === 'plana') {
          const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.14, bevelEnabled: false });
          geo.rotateX(-Math.PI / 2);
          const lajeCob = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xcfc8bb, roughness: 0.9 }));
          lajeCob.position.y = topoParede;
          lajeCob.castShadow = true; lajeCob.receiveShadow = true;
          grupoTelhado.add(lajeCob);
        } else {
          const beiral = Number(cob.beiral_m ?? 0.45);
          const dx = b.x2 - b.x1, dy = b.y2 - b.y1;
          let ridge = cob.ridge || 'auto';
          if (ridge === 'auto') ridge = dx >= dy ? 'x' : 'y';
          const x1 = b.x1 - beiral, x2 = b.x2 + beiral, y1 = b.y1 - beiral, y2 = b.y2 + beiral;
          let vao, cumeeiraAlt;
          const pct = Number(cob.inclinacao_pct ?? 25);
          if (cob.altura_cumeeira_m && Number(cob.altura_cumeeira_m) > topoParede + 0.1) cumeeiraAlt = Number(cob.altura_cumeeira_m);
          if (ridge === 'y') {
            vao = x2 - x1;
            if (!cumeeiraAlt) cumeeiraAlt = topoParede + (pct / 100) * (vao / 2);
            const xm = (x1 + x2) / 2;
            const q1 = [[x1, y1, topoParede], [x1, y2, topoParede], [xm, y2, cumeeiraAlt], [xm, y1, cumeeiraAlt]];
            const q2 = [[xm, y1, cumeeiraAlt], [xm, y2, cumeeiraAlt], [x2, y2, topoParede], [x2, y1, topoParede]];
            adicionarTelhado(grupoTelhado, [q1, q2], cob.cor || '#b4533a');
            adicionarEmpena(grupoTelhado, [[b.x1, b.y1, topoParede], [b.x2, b.y1, topoParede], [(b.x1 + b.x2) / 2, b.y1, cumeeiraAlt]], matParede);
            adicionarEmpena(grupoTelhado, [[b.x1, b.y2, topoParede], [b.x2, b.y2, topoParede], [(b.x1 + b.x2) / 2, b.y2, cumeeiraAlt]], matParede);
          } else {
            vao = y2 - y1;
            if (!cumeeiraAlt) cumeeiraAlt = topoParede + (pct / 100) * (vao / 2);
            const ym = (y1 + y2) / 2;
            const q1 = [[x1, y1, topoParede], [x2, y1, topoParede], [x2, ym, cumeeiraAlt], [x1, ym, cumeeiraAlt]];
            const q2 = [[x1, ym, cumeeiraAlt], [x2, ym, cumeeiraAlt], [x2, y2, topoParede], [x1, y2, topoParede]];
            adicionarTelhado(grupoTelhado, [q1, q2], cob.cor || '#b4533a');
            adicionarEmpena(grupoTelhado, [[b.x1, b.y1, topoParede], [b.x1, b.y2, topoParede], [b.x1, (b.y1 + b.y2) / 2, cumeeiraAlt]], matParede);
            adicionarEmpena(grupoTelhado, [[b.x2, b.y1, topoParede], [b.x2, b.y2, topoParede], [b.x2, (b.y1 + b.y2) / 2, cumeeiraAlt]], matParede);
          }
        }
      }
    }

    // Propostas / estudos
    const grupoPropostas = new THREE.Group();
    raiz.add(grupoPropostas);
    (p.propostas || []).forEach(pr => {
      const poly = (pr.poligono || []).map(q => [Number(q[0]), Number(q[1])]);
      if (poly.length < 3) return;
      const cor = new THREE.Color(pr.cor || '#2563eb');
      const altura = Number(pr.altura_m || 2.8);
      const sh = new THREE.Shape();
      poly.forEach((q, i) => i ? sh.lineTo(q[0], q[1]) : sh.moveTo(q[0], q[1]));
      sh.closePath();
      const cobertura = (pr.tipo || 'volume') === 'cobertura';
      const prof = cobertura ? 0.16 : altura;
      const geo = new THREE.ExtrudeGeometry(sh, { depth: prof, bevelEnabled: false });
      geo.rotateX(-Math.PI / 2);
      const mat = new THREE.MeshStandardMaterial({ color: cor, transparent: true, opacity: cobertura ? 0.72 : 0.42, roughness: 0.8, side: THREE.DoubleSide });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.y = cobertura ? altura : 0.02;
      mesh.castShadow = true;
      grupoPropostas.add(mesh);
      if (cobertura) {
        const matPoste = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.85 });
        poly.forEach(q => {
          const poste = new THREE.Mesh(new THREE.BoxGeometry(0.18, altura, 0.18), matPoste);
          poste.position.copy(v3(q[0], q[1], altura / 2));
          poste.castShadow = true;
          grupoPropostas.add(poste);
        });
      }
      const bordas = new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color: cor }));
      bordas.position.copy(mesh.position);
      grupoPropostas.add(bordas);
      const c = centroide2(poly);
      const sp = sprite(pr.nome || pr.id || 'Proposta', 0.62, { fundo: 'rgba(37,99,235,0.9)' });
      sp.position.copy(v3(c[0], c[1], (cobertura ? altura : altura) + 0.8));
      grupoPropostas.add(sp);
    });

    // Infraestrutura
    const grupoInfra = new THREE.Group();
    raiz.add(grupoInfra);
    (p.infraestrutura || []).forEach(item => {
      const tipo = item.tipo || 'linha';
      if ((tipo === 'linha' || tipo === 'canal') && (item.polilinha || []).length >= 2) {
        const larg = Math.max(Number(item.largura_m || 1), 0.25);
        const pts = item.polilinha.map(q => [Number(q[0]), Number(q[1])]);
        const mat = new THREE.MeshStandardMaterial({ color: 0x2f86b8, roughness: 0.4, metalness: 0.05, transparent: true, opacity: 0.92 });
        for (let i = 0; i < pts.length - 1; i++) {
          const a = pts[i], c = pts[i + 1];
          const dx = c[0] - a[0], dy = c[1] - a[1];
          const len = Math.hypot(dx, dy);
          if (len < 1e-4) continue;
          const seg = new THREE.Mesh(new THREE.BoxGeometry(len, 0.06, larg), mat);
          seg.position.copy(v3((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0.035));
          seg.rotation.y = Math.atan2(dy, dx);
          seg.receiveShadow = true;
          grupoInfra.add(seg);
        }
        const meio = pts[Math.floor(pts.length / 2)];
        const sp = sprite(item.nome || 'Canal', 0.56, { fundo: 'rgba(3,105,161,0.92)' });
        sp.position.copy(v3(meio[0], meio[1], 0.9));
        grupoInfra.add(sp);
      } else if (tipo === 'fossa') {
        const w = Number(item.largura_m || item.comprimento_m || 1.5);
        const d = Number(item.profundidade_m || 2.0);
        const x = Number(item.x || 0), y = Number(item.y || 0);
        const box = new THREE.Mesh(new THREE.BoxGeometry(w, 0.35, d), new THREE.MeshStandardMaterial({ color: 0xb91c1c, transparent: true, opacity: 0.7 }));
        box.position.copy(v3(x, y, 0.2));
        box.castShadow = true;
        grupoInfra.add(box);
        const sp = sprite(item.nome || 'Fossa', 0.56, { fundo: 'rgba(185,28,28,0.92)' });
        sp.position.copy(v3(x, y, 0.8));
        grupoInfra.add(sp);
      } else if (tipo === 'ponto') {
        const x = Number(item.x || 0), y = Number(item.y || 0);
        const marco = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 1.2, 10), new THREE.MeshStandardMaterial({ color: 0xf59e0b }));
        marco.position.copy(v3(x, y, 0.6));
        marco.castShadow = true;
        grupoInfra.add(marco);
        const sp = sprite(item.nome || 'Ponto', 0.52, { fundo: 'rgba(146,64,14,0.92)' });
        sp.position.copy(v3(x, y, 1.6));
        grupoInfra.add(sp);
      }
    });

    // Sol: caminho do dia
    const grupoSol = new THREE.Group();
    raiz.add(grupoSol);
    const solMesh = new THREE.Mesh(new THREE.SphereGeometry(Math.max(tamanho * 0.035, 0.9), 20, 16), new THREE.MeshBasicMaterial({ color: 0xffe08a }));
    raiz.add(solMesh);

    state.cenaAtual = {
      raiz, centro, bb, tamanho, casaCentro, temCasa,
      grupos: { telhado: grupoTelhado, comodos: grupoComodos, propostas: grupoPropostas, infra: grupoInfra, sol: grupoSol },
      solMesh,
    };

    // Aplica camadas
    grupoTelhado.visible = state.mostrarTelhado;
    grupoComodos.visible = state.mostrarComodos;
    grupoPropostas.visible = state.mostrarPropostas;
    grupoInfra.visible = state.mostrarInfra;
    grupoSol.visible = state.solLigado;
    solMesh.visible = state.solLigado;

    desenharCaminhoSol();
    atualizarSol();
    atualizarPainel();
  }

  function centroide2(poly) {
    let sx = 0, sy = 0;
    poly.forEach(q => { sx += q[0]; sy += q[1]; });
    return [sx / poly.length, sy / poly.length];
  }

  function adicionarTelhado(grupo, quads, cor) {
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(cor), roughness: 0.88, side: THREE.DoubleSide });
    quads.forEach(q => {
      const pts = q.map(([x, y, z]) => v3(x, y, z));
      const pos = new Float32Array(pts.flatMap(v => [v.x, v.y, v.z]));
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      geo.setIndex([0, 1, 2, 0, 2, 3]);
      geo.computeVertexNormals();
      const mesh = new THREE.Mesh(geo, mat);
      mesh.castShadow = true; mesh.receiveShadow = true;
      grupo.add(mesh);
    });
  }

  function adicionarEmpena(grupo, pts3, mat) {
    const pts = pts3.map(([x, y, z]) => v3(x, y, z));
    const pos = new Float32Array(pts.flatMap(v => [v.x, v.y, v.z]));
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setIndex([0, 1, 2]);
    geo.computeVertexNormals();
    const matDS = mat.clone();
    matDS.side = THREE.DoubleSide;
    const mesh = new THREE.Mesh(geo, matDS);
    mesh.castShadow = true;
    grupo.add(mesh);
  }

  // ---------------------------------------------------------------------------
  // Sol (posição aproximada NOAA)
  // ---------------------------------------------------------------------------
  function posicaoSol(lat, lon, fuso, data, horas) {
    const rad = Math.PI / 180;
    const inicio = new Date(data.getFullYear(), 0, 1);
    const doy = Math.floor((data - inicio) / 86400000) + 1;
    const g = 2 * Math.PI / 365 * (doy - 1 + (horas - fuso - 12) / 24);
    const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
    const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
    const minutoLocal = horas * 60;
    const tst = minutoLocal + eq + 4 * lon - 60 * fuso;
    const H = (tst / 4 - 180) * rad;
    const phi = lat * rad;
    const leste = -Math.cos(decl) * Math.sin(H);
    const norte = Math.cos(phi) * Math.sin(decl) - Math.sin(phi) * Math.cos(decl) * Math.cos(H);
    const cima = Math.sin(phi) * Math.sin(decl) + Math.cos(phi) * Math.cos(decl) * Math.cos(H);
    const elevacao = Math.asin(Math.max(-1, Math.min(1, cima))) / rad;
    let azimute = Math.atan2(leste, norte) / rad;
    if (azimute < 0) azimute += 360;
    return { elevacao, azimute, leste, norte, cima };
  }

  function direcaoCardinal(az) {
    const d = ['N', 'NE', 'L', 'SE', 'S', 'SO', 'O', 'NO'];
    return d[Math.round(((az % 360) + 360) % 360 / 45) % 8];
  }

  function latLonFuso(p) {
    const loc = p.localizacao || {};
    const lat = loc.lat != null ? Number(loc.lat) : -15.79;
    const lon = loc.lon != null ? Number(loc.lon) : -47.88;
    const fuso = loc.fuso != null ? Number(loc.fuso) : Math.round(lon / 15);
    return { lat, lon, fuso };
  }

  function desenharCaminhoSol() {
    if (!state.cenaAtual) return;
    const grupo = state.cenaAtual.grupos.sol;
    while (grupo.children.length) {
      const o = grupo.children.pop();
      if (o.geometry) o.geometry.dispose();
      if (o.material) o.material.dispose();
    }
    const p = state.projeto;
    const { lat, lon, fuso } = latLonFuso(p);
    const c = state.cenaAtual.centro;
    const R = state.cenaAtual.tamanho * 1.8 + 20;
    const pts = [];
    for (let h = 0; h <= 24; h += 0.25) {
      const s = posicaoSol(lat, lon, fuso, state.data, h);
      if (s.elevacao > -2) {
        pts.push(new THREE.Vector3(c.x + s.leste * R, Math.max(0.1, s.cima * R), c.z - s.norte * R));
      }
    }
    if (pts.length > 1) {
      const linha = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xfbbf24, transparent: true, opacity: 0.75 }));
      grupo.add(linha);
    }
  }

  function atualizarSol() {
    if (!state.cenaAtual) return;
    const p = state.projeto;
    const { lat, lon, fuso } = latLonFuso(p);
    const s = posicaoSol(lat, lon, fuso, state.data, state.hora);
    const c = state.cenaAtual.centro;
    const dir = new THREE.Vector3(s.leste, s.cima, -s.norte);
    const ligado = state.solLigado && s.elevacao > 0.5;
    const intensidade = ligado ? Math.min(2.2, 0.5 + 1.8 * Math.max(s.cima, 0)) : 0.0;
    sunLight.intensity = ligado ? intensidade : 0.05;
    sunLight.position.copy(c).addScaledVector(dir, 160);
    sunLight.target.position.copy(c);
    sunLight.target.updateMatrixWorld();

    const sol = state.cenaAtual.solMesh;
    sol.position.copy(c).addScaledVector(dir, 220);
    sol.visible = state.solLigado && s.elevacao > -1;
    state.cenaAtual.grupos.sol.visible = state.solLigado;

    // céu
    const alt = Math.max(-10, Math.min(90, s.elevacao));
    const noite = new THREE.Color(0x0b1426);
    const crep = new THREE.Color(0xf0b27a);
    const dia = new THREE.Color(0x9fc8e8);
    let ceu = new THREE.Color();
    if (alt <= 0) ceu.copy(noite).lerp(crep, Math.max(0, 1 + alt / 10));
    else if (alt < 14) ceu.copy(crep).lerp(dia, alt / 14);
    else ceu.copy(dia);
    scene.background.copy(ceu);
    if (scene.fog) scene.fog.color.copy(ceu);
    hemi.intensity = alt > 0 ? 0.45 + 0.55 * Math.min(s.cima, 1) : 0.28;
    sunLight.color.set(alt < 15 ? 0xffb47a : 0xfff3dc);

    const h = Math.floor(state.hora), mnt = Math.round((state.hora - h) * 60);
    $('hora-label').textContent = `${String(h).padStart(2, '0')}:${String(mnt % 60).padStart(2, '0')}`;
    $('leitura-sol').textContent = s.elevacao > 0
      ? `Sol: ${s.elevacao.toFixed(0)}° alto · azimute ${s.azimute.toFixed(0)}° (${direcaoCardinal(s.azimute)})`
      : `Sol abaixo do horizonte (${s.elevacao.toFixed(0)}°)`;
  }

  // ---------------------------------------------------------------------------
  // Câmera e vistas
  // ---------------------------------------------------------------------------
  function frenteVetor(p) {
    const f = String((p.orientacao || {}).frente || 'O').toUpperCase()[0];
    return { O: [-1, 0], L: [1, 0], N: [0, 1], S: [0, -1] }[f] || [-1, 0];
  }

  function definirOrbit(pos, alvo) {
    orbit.alvo.copy(alvo);
    const d = pos.clone().sub(alvo);
    orbit.raio = Math.max(d.length(), 0.5);
    orbit.theta = Math.atan2(d.x, d.z);
    orbit.phi = Math.acos(Math.max(-1, Math.min(1, d.y / orbit.raio)));
    if (orbit.phi < 0.08) orbit.phi = 0.08;
    if (orbit.phi > 1.56) orbit.phi = 1.56;
  }

  function vista(nome) {
    if (!state.cenaAtual) return;
    const c = state.cenaAtual.centro;
    const cb = state.cenaAtual.casaCentro;
    const T = state.cenaAtual.tamanho;
    const p = state.projeto;
    const fv = frenteVetor(p);
    if (nome === 'interior') {
      const rooms = (p.casa || {}).ambientes || [];
      if (!rooms.length) return;
      const a = rooms[0];
      const alvo = v3(Number(a.x) + Number(a.largura) / 2, Number(a.y) + Number(a.profundidade) / 2, 0);
      // olha para o centro do cômodo a partir de uma parede
      const pos = v3(Number(a.x) + 0.5, Number(a.y) + 0.5, 1.65);
      camera.position.copy(pos);
      const d = alvo.clone().sub(pos);
      passeio.yaw = Math.atan2(-d.x, -d.z);
      passeio.pitch = -0.04;
      entrarPasseio(); return;
    }
    if (nome === 'frente' || nome === 'fundos') {
      const sinal = nome === 'frente' ? 1 : -1;
      const fx = fv[0] * sinal, fy = fv[1] * sinal;
      const dist = Math.max(T * 0.62, 18);
      const alvo = new THREE.Vector3(cb.x, 1.8, cb.z);
      const pos = new THREE.Vector3(cb.x + fx * dist, 6.5, cb.z - fy * dist);
      definirOrbit(pos, alvo);
    } else if (nome === 'topo') {
      const alvo = new THREE.Vector3(c.x, 0, c.z);
      const pos = new THREE.Vector3(c.x + 0.01, T * 1.55, c.z + 0.01);
      definirOrbit(pos, alvo);
    } else if (nome === 'casa') {
      const alvo = new THREE.Vector3(cb.x, 2.0, cb.z);
      const pos = new THREE.Vector3(cb.x + Math.max(T * 0.32, 10) * 0.8, 8.5, cb.z + Math.max(T * 0.32, 10) * 0.75);
      definirOrbit(pos, alvo);
    } else {
      const alvo = new THREE.Vector3(c.x, 1.0, c.z);
      const pos = new THREE.Vector3(c.x - T * 0.7, T * 0.62, c.z + T * 0.72);
      definirOrbit(pos, alvo);
    }
  }

  function atualizarCameraOrbit() {
    if (state.passeio) return;
    const sp = Math.sin(orbit.phi), cp = Math.cos(orbit.phi);
    camera.position.set(
      orbit.alvo.x + orbit.raio * sp * Math.sin(orbit.theta),
      orbit.alvo.y + orbit.raio * cp,
      orbit.alvo.z + orbit.raio * sp * Math.cos(orbit.theta)
    );
    camera.lookAt(orbit.alvo);
  }

  function entrarPasseio() {
    state.passeio = true;
    $('btn-passeio').classList.add('ativo');
    $('dica-passeio').classList.add('visivel');
    camera.rotation.order = 'YXZ';
    camera.rotation.set(passeio.pitch, passeio.yaw, 0, 'YXZ');
    if (state.cenaAtual) state.cenaAtual.grupos.comodos.visible = true;
  }

  function sairPasseio() {
    state.passeio = false;
    passeio.teclas.clear();
    $('btn-passeio').classList.remove('ativo');
    $('dica-passeio').classList.remove('visivel');
    vista('geral');
  }

  // ---------------------------------------------------------------------------
  // Interação
  // ---------------------------------------------------------------------------
  let pointerAtivo = null, ultimoX = 0, ultimoY = 0, botoes = 0, mexeu = false;
  const pointers = new Map();
  let pinchDist = 0;
  canvas.addEventListener('pointerdown', e => {
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (state.passeio) {
      pointerAtivo = e.pointerId; ultimoX = e.clientX; ultimoY = e.clientY; botoes = 1; mexeu = false;
      return;
    }
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinchDist = Math.hypot(a.x - b.x, a.y - b.y);
      pointerAtivo = null;
      return;
    }
    pointerAtivo = e.pointerId; ultimoX = e.clientX; ultimoY = e.clientY; botoes = e.buttons; mexeu = false;
  });
  canvas.addEventListener('pointermove', e => {
    if (pointers.has(e.pointerId)) pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (state.passeio && pointerAtivo === e.pointerId) {
      const dx = e.clientX - ultimoX, dy = e.clientY - ultimoY;
      ultimoX = e.clientX; ultimoY = e.clientY;
      passeio.yaw -= dx * 0.0045;
      passeio.pitch = Math.max(-1.35, Math.min(1.35, passeio.pitch - dy * 0.004));
      camera.rotation.set(passeio.pitch, passeio.yaw, 0, 'YXZ');
      return;
    }
    if (!state.passeio && pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      if (pinchDist > 0) orbit.raio = Math.max(3, Math.min(400, orbit.raio * pinchDist / Math.max(d, 1)));
      pinchDist = d;
      return;
    }
    if (pointerAtivo !== e.pointerId) return;
    const dx = e.clientX - ultimoX, dy = e.clientY - ultimoY;
    ultimoX = e.clientX; ultimoY = e.clientY;
    if (Math.abs(dx) + Math.abs(dy) > 1) mexeu = true;
    if (botoes & 2 || botoes & 4 || e.shiftKey) {
      const dir = new THREE.Vector3();
      camera.getWorldDirection(dir);
      const direita = new THREE.Vector3().crossVectors(dir, camera.up).normalize();
      const escala = orbit.raio * 0.0014;
      orbit.alvo.addScaledVector(direita, -dx * escala);
      orbit.alvo.addScaledVector(new THREE.Vector3(dir.x, 0, dir.z).normalize(), dy * escala);
    } else {
      orbit.theta -= dx * 0.006;
      orbit.phi = Math.max(0.06, Math.min(1.55, orbit.phi - dy * 0.005));
    }
  });
  const soltarPointer = e => {
    pointers.delete(e.pointerId);
    if (pointerAtivo === e.pointerId) pointerAtivo = null;
    if (pointers.size < 2) pinchDist = 0;
  };
  canvas.addEventListener('pointerup', soltarPointer);
  canvas.addEventListener('pointercancel', soltarPointer);
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('wheel', e => {
    if (state.passeio) return;
    e.preventDefault();
    orbit.raio = Math.max(2.5, Math.min(420, orbit.raio * (e.deltaY > 0 ? 1.1 : 0.9)));
  }, { passive: false });

  window.addEventListener('keydown', e => {
    if (!state.passeio) return;
    const k = e.key.toLowerCase();
    if (k === 'escape') { sairPasseio(); return; }
    if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'shift'].includes(k)) {
      passeio.teclas.add(k);
      e.preventDefault();
    }
  });
  window.addEventListener('keyup', e => { passeio.teclas.delete(e.key.toLowerCase()); });
  window.addEventListener('blur', () => passeio.teclas.clear());

  // ---------------------------------------------------------------------------
  // Painel e snapshots
  // ---------------------------------------------------------------------------
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }

  function atualizarPainel() {
    const p = state.projeto;
    const t = p.terreno || {}, c = p.casa || {};
    const frente = { O: 'Oeste', L: 'Leste', N: 'Norte', S: 'Sul' }[(p.orientacao || {}).frente || 'O'] || '—';
    const dados = [];
    const areaT = t.area_calculada_m2 || t.area_m2;
    if (areaT) dados.push(['Terreno', `${Number(areaT).toFixed(2).replace('.', ',')} m²`]);
    if (t.perimetro_calculado_m || t.perimetro_m) dados.push(['Perímetro', `${Number(t.perimetro_calculado_m || t.perimetro_m).toFixed(2).replace('.', ',')} m`]);
    dados.push(['Frente', frente]);
    const loc = p.localizacao || {};
    if (loc.lat != null) dados.push(['Coordenadas', `${Number(loc.lat).toFixed(5)}, ${Number(loc.lon).toFixed(5)}`]);
    if (c.tipo === 'vazia' && !(c.ambientes || []).length) dados.push(['Casa', 'Terreno vazio']);
    else {
      dados.push(['Casa', c.tipo === 'existente' ? 'Existente' : c.tipo === 'projetada' ? 'Projetada' : c.tipo || '—']);
      if (c.area_projecao_m2) dados.push(['Projeção', `${Number(c.area_projecao_m2).toFixed(2).replace('.', ',')} m²`]);
      if (c.area_interna_m2) dados.push(['Área interna', `${Number(c.area_interna_m2).toFixed(2).replace('.', ',')} m²`]);
      if ((c.ambientes || []).length) dados.push(['Ambientes', String(c.ambientes.length)]);
    }
    if ((p.propostas || []).length) dados.push(['Propostas', String(p.propostas.length)]);
    $('painel-dados').innerHTML = dados.map(([k, v]) => `<div class="dado"><span>${esc(k)}</span><strong>${esc(v)}</strong></div>`).join('');
    const notas = p.notas || [];
    $('painel-notas').innerHTML = notas.length
      ? notas.slice(0, 8).map(n => `<li class="${esc(n.status || 'estimativa')}">${esc(n.texto || '')}</li>`).join('')
      : '<li>Sem notas cadastradas.</li>';
    const btnInt = $('btn-interior');
    btnInt.style.display = ((c.ambientes || []).length && c.tipo !== 'vazia') ? '' : 'none';
  }

  function carregarProjetoDe(chave) {
    state.chaveSnapshot = chave;
    state.projeto = chave && M.snapshots && M.snapshots[chave] ? M.snapshots[chave] : M.projeto;
    state.data = new Date();
    $('data-sol').value = dataISO(state.data);
    if (state.passeio) { state.passeio = false; $('btn-passeio').classList.remove('ativo'); $('dica-passeio').classList.remove('visivel'); }
    construir(state.projeto);
    vista('geral');
    const aviso = $('aviso-snapshot');
    if (chave) {
      $('aviso-texto').textContent = `Versão histórica: ${chave}`;
      aviso.classList.add('visivel');
    } else {
      aviso.classList.remove('visivel');
    }
    $('titulo').textContent = (state.projeto.nome || 'Terreno') + (chave ? ' · ' + chave : '');
    document.body.dataset.snapshot = chave || '';
  }

  function dataISO(d) {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }

  // ---------------------------------------------------------------------------
  // Inicialização e loop
  // ---------------------------------------------------------------------------
  function ajustarTopbar() {
    const barra = document.querySelector('.topbar');
    if (barra) document.documentElement.style.setProperty('--topbar-h', barra.offsetHeight + 'px');
  }
  function redimensionar() {
    const w = window.innerWidth, h = window.innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    ajustarTopbar();
  }
  window.addEventListener('resize', redimensionar);
  redimensionar();
  ajustarTopbar();

  const selSnap = $('snapshotSelect');
  selSnap.add(new Option('Projeto atual', ''));
  Object.keys(M.snapshots || {}).forEach(nome => selSnap.add(new Option('Versão · ' + nome, nome)));
  selSnap.onchange = () => carregarProjetoDe(selSnap.value);
  $('btn-voltar-atual').onclick = () => { selSnap.value = ''; carregarProjetoDe(''); };

  document.querySelectorAll('#vistas [data-view]').forEach(btn => {
    btn.onclick = () => vista(btn.dataset.view);
  });
  $('chk-telhado').onchange = e => {
    state.mostrarTelhado = e.target.checked;
    if (state.cenaAtual) state.cenaAtual.grupos.telhado.visible = e.target.checked;
  };
  $('chk-comodos').onchange = e => {
    state.mostrarComodos = e.target.checked;
    if (state.cenaAtual) state.cenaAtual.grupos.comodos.visible = e.target.checked;
  };
  $('chk-propostas').onchange = e => {
    state.mostrarPropostas = e.target.checked;
    if (state.cenaAtual) state.cenaAtual.grupos.propostas.visible = e.target.checked;
  };
  $('chk-infra').onchange = e => {
    state.mostrarInfra = e.target.checked;
    if (state.cenaAtual) state.cenaAtual.grupos.infra.visible = e.target.checked;
  };
  $('chk-sol').onchange = e => {
    state.solLigado = e.target.checked;
    $('barra-sol').classList.toggle('oculta', !e.target.checked);
    if (state.cenaAtual) state.cenaAtual.grupos.sol.visible = e.target.checked;
    atualizarSol();
  };
  $('btn-passeio').onclick = () => {
    if (state.passeio) sairPasseio();
    else {
      const rooms = (state.projeto.casa || {}).ambientes || [];
      if (!rooms.length) {
        // posiciona no centro do terreno olhando para a casa
        camera.position.copy(v3(state.cenaAtual.centro.x, state.cenaAtual.centro.y, 1.65));
        const d = state.cenaAtual.casaCentro.clone().sub(camera.position);
        passeio.yaw = Math.atan2(-d.x, -d.z);
        passeio.pitch = -0.03;
      } else vista('interior');
      if (!state.passeio) entrarPasseio();
    }
  };
  $('data-sol').value = dataISO(state.data);
  $('data-sol').onchange = e => {
    const [y, m, d] = e.target.value.split('-').map(Number);
    if (y && m && d) { state.data = new Date(y, m - 1, d); desenharCaminhoSol(); atualizarSol(); }
  };
  $('hora-sol').value = state.hora;
  $('hora-sol').oninput = e => {
    state.hora = parseFloat(e.target.value);
    state.tocandoSol = false;
    $('btn-play-sol').classList.remove('ativo');
    atualizarSol();
  };
  $('btn-play-sol').onclick = () => {
    state.tocandoSol = !state.tocandoSol;
    $('btn-play-sol').classList.toggle('ativo', state.tocandoSol);
  };
  $('btn-painel').onclick = () => $('painel').classList.toggle('oculto');

  // Estado inicial
  carregarProjetoDe('');
  vista('geral');

  const clock = new THREE.Clock();
  function loop() {
    requestAnimationFrame(loop);
    const dt = Math.min(clock.getDelta(), 0.05);
    if (state.tocandoSol) {
      state.hora += dt * 1.6;
      if (state.hora > 21) state.hora = 4;
      $('hora-sol').value = state.hora;
      atualizarSol();
    }
    if (state.passeio) {
      const vel = (passeio.teclas.has('shift') ? 7 : 3.2) * dt;
      const f = (passeio.teclas.has('w') || passeio.teclas.has('arrowup') ? 1 : 0) - (passeio.teclas.has('s') || passeio.teclas.has('arrowdown') ? 1 : 0);
      const r = (passeio.teclas.has('d') || passeio.teclas.has('arrowright') ? 1 : 0) - (passeio.teclas.has('a') || passeio.teclas.has('arrowleft') ? 1 : 0);
      if (f || r) {
        const frente = new THREE.Vector3(-Math.sin(passeio.yaw), 0, -Math.cos(passeio.yaw));
        const direita = new THREE.Vector3(Math.cos(passeio.yaw), 0, -Math.sin(passeio.yaw));
        camera.position.addScaledVector(frente, f * vel).addScaledVector(direita, r * vel);
        camera.position.y = 1.65;
      }
    } else {
      atualizarCameraOrbit();
    }
    renderer.render(scene, camera);
    if (!document.body.dataset.pronto) {
      document.body.dataset.pronto = '1';
    }
  }
  try {
    loop();
  } catch (err) {
    document.body.dataset.erro = String(err && err.message || err);
    const box = $('erro');
    box.textContent = 'Erro no modelo 3D: ' + (err && err.message || err);
    box.style.display = 'block';
    throw err;
  }
  window.addEventListener('error', e => {
    document.body.dataset.erro = e.message || 'erro';
    const box = $('erro');
    box.textContent = 'Erro: ' + (e.message || '');
    box.style.display = 'block';
  });
})();
