/* ===== Avatar: carrega uma pessoa do gerador (gerador/: <base><nome>.txt = GLB em base64) com pele, olhos, cabelo em
   mechas e fios finos, piscar, olhar, sorriso, fala (boca articulada: abre, bico, estica, aperta, morde), expressões, corpo na conversa,
   rabo de cavalo e andar/correr. Precisa do pessoa.js carregado antes (window.PESSOA: carregar.js).
     carregarPessoa(nome, ambiente, base = 'pessoa/') → Promise<inst>; configurarRostos({...}) — ver abaixo, antes do carregarPessoa. ===== */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const { max, min } = Math, lim = (v, a, b) => max(a, min(b, v));
const cacheGLB = {}, cacheBin = {};
import { aosPoucos, AOS_POUCOS } from './aos_poucos.js';
export { aosPoucos, AOS_POUCOS };   /* (a fila mora em aos_poucos.js; o avatar reexporta, como antes) */
/* download do personagem (texto base64) com progresso: baixarPessoa começa cedo, carregarPessoa reaproveita */
export function baixarPessoa(nome, base = 'pessoa/'){ const url = base + nome + '.txt'; if(cacheBin[url]) return cacheBin[url];
  const pr = fetch(url).then(async r => { if(!r.ok) throw new Error('personagem ' + r.status);
    const tot = +r.headers.get('content-length') || 0; let txt;
    if(tot && r.body && r.body.getReader){ const rd = r.body.getReader(), partes = []; let n = 0;
      for(;;){ const { done, value } = await rd.read(); if(done) break; partes.push(value); n += value.length; pr.progresso = Math.min(1, n/tot); }
      const tudo = new Uint8Array(n); let k = 0; for(const q of partes){ tudo.set(q, k); k += q.length; } txt = new TextDecoder().decode(tudo); }
    else txt = await r.text();
    pr.progresso = 1; txt = txt.trim();
    if(Uint8Array.fromBase64) try{ return Uint8Array.fromBase64(txt).buffer; }catch(e){}
    const bin = atob(txt), u = new Uint8Array(bin.length); for(let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u.buffer; });   /* o .glb vai em base64: a hospedagem não serve .glb */
  pr.progresso = 0; pr.catch(() => { delete cacheBin[url]; }); return (cacheBin[url] = pr); }
export const progressoPessoa = (nome, base = 'pessoa/') => { const p = cacheBin[base + nome + '.txt']; return p ? p.progresso : 0; };
/* ambiente: textura do céu (reflexos de olhos e cabelo); base: pasta dos personagens */
/* ---------- fios de cabelo: centenas de fios finos por mecha, gerados aqui a partir da própria mecha ----------
   Cada mecha do gerador é um tubo (u em volta, v da raiz à ponta). Os tubos são separados pelas ligações dos triângulos, os anéis
   pelo valor de v; de cada anel sai o centro e a elipse do corte. Os fios nascem em pontos sorteados dentro do corte (mais perto
   da casca, um pouco para fora dela, para cobrir o contorno), acompanham a mecha com um leve frisado, param em comprimentos
   diferentes (ponta desfiada) e alguns escapam (fios rebeldes). Cada fio é uma fita virada para a câmera, com largura mínima
   de meio pixel, sombreada como fio (difusa e brilho de Kajiya-Kay pelas tangentes), raiz e miolo mais escuros. */
function* fiosDeMecha(o, cor, dens = 1){ const g = o.geometry, P = g.attributes.position, U = g.attributes.uv, I = g.index, AO = g.attributes._ao; if(!U || !I) return null;
  const n = P.count, pai = new Int32Array(n); for(let i = 0; i < n; i++) pai[i] = i;
  const ach = i => { while(pai[i] !== i){ pai[i] = pai[pai[i]]; i = pai[i]; } return i; }, une = (a, b) => { a = ach(a); b = ach(b); if(a !== b) pai[b] = a; };
  for(let k = 0; k < I.count; k += 3){ une(I.getX(k), I.getX(k + 1)); une(I.getX(k), I.getX(k + 2)); }
  /* vértices iguais na costura do uv (u = 0 e u = 1) também ligam */
  const chave = new Map(); for(let i = 0; i < n; i++){ const k = (P.getX(i)*1e5 | 0) + ',' + (P.getY(i)*1e5 | 0) + ',' + (P.getZ(i)*1e5 | 0); const j = chave.get(k); if(j == null) chave.set(k, i); else une(j, i); }
  g.computeBoundingBox(); const centro = /mechas/.test(o.name) ? g.boundingBox.getCenter(new THREE.Vector3()) : null;   /* mechas da cabeça: os fios ficam na metade de fora (a de dentro some sob a casca) */
  const comps = new Map(); for(let i = 0; i < n; i++){ const r = ach(i); let c = comps.get(r); if(!c) comps.set(r, c = []); c.push(i); }
  yield;
  let sem = 12345; const rnd = () => (sem = (sem*16807) % 2147483647)/2147483647;
  const pos = [], tan = [], lado = [], tt = [], vari = [], nvo = [], idx = []; let nv = 0, nf = 0;
  const v3 = () => new THREE.Vector3();
  for(const vs of comps.values()){ if(vs.length < 12) continue; yield;
    const anel = new Map(); for(const i of vs){ const k = Math.round(U.getY(i)*2000); let a = anel.get(k); if(!a) anel.set(k, a = []); a.push(i); }
    const ks = [...anel.keys()].sort((a, b) => b - a); if(ks.length < 3) continue;          /* no GLB o v vem invertido (1 na raiz): anéis da raiz para a ponta */
    const C = [], L = [], Cm = [], W = [], Th = [], V = [], AOr = []; const p = v3();
    for(const k of ks){ const a = anel.get(k), c = v3(); let ao = 0; for(const i of a){ c.add(p.fromBufferAttribute(P, i)); ao += AO ? AO.getX(i) : 1; } c.multiplyScalar(1/a.length); C.push(c); V.push(1 - k/2000); AOr.push(ao/a.length); }
    for(let r = 0; r < C.length; r++){ const tg = C[Math.min(C.length - 1, r + 1)].clone().sub(C[Math.max(0, r - 1)]); if(tg.lengthSq() < 1e-14) tg.set(0, 1, 0); tg.normalize();
      let far = null, dmax = 0; for(const i of anel.get(ks[r])){ p.fromBufferAttribute(P, i).sub(C[r]); p.addScaledVector(tg, -p.dot(tg)); const d = p.length(); if(d > dmax){ dmax = d; far = p.clone(); } }
      const l = far && dmax > 1e-6 ? far.normalize() : (r ? L[r - 1].clone() : v3().set(1, 0, 0)); if(r && l.dot(L[r - 1]) < 0) l.negate();   /* eixo do corte sem virar de um anel para o outro */
      const cm = v3().crossVectors(tg, l).normalize(); let tmax = 0;
      for(const i of anel.get(ks[r])){ p.fromBufferAttribute(P, i).sub(C[r]); tmax = Math.max(tmax, Math.abs(p.dot(cm))); }
      L.push(l); Cm.push(cm); W.push(dmax); Th.push(Math.max(tmax, dmax*0.25)); }
    for(let it = 0; it < 4; it++) for(let k = 1; k < AOr.length - 1; k++) AOr[k] = (AOr[k - 1] + 2*AOr[k] + AOr[k + 1])/4;   /* oclusão lisa ao longo da mecha (o ruído de anel para anel virava risco) */
    const tomM = rnd(); const w0 = Math.max(...W), ns = Math.max(3, Math.round(dens*w0/0.00032)), t0 = V[0], tf = V[V.length - 1];
    /* submechas: 2–4 feixes por mecha, cada um com centro no corte, comprimento e ondulação próprios; os fios do feixe se juntam
       para a ponta (ponta fina), ficam mais escuros na borda do feixe (vão entre feixes) e param em comprimentos espalhados */
    const SUB = window.__SUBMECHA ?? 1, nSub = SUB ? (w0 > 0.008 ? 3 + (rnd() < 0.4 ? 1 : 0) : 2) : 1, subs = [];
    for(let j = 0; j < nSub; j++){ const ang = (j + 0.3*rnd())/nSub*2*Math.PI, rr = nSub > 1 ? 0.55 + 0.3*rnd() : 0;
      subs.push({ ca:rr*Math.cos(ang), cb:rr*Math.sin(ang)*0.7, comp:0.78 + 0.22*rnd(), fase:rnd()*6.28, amp:(0.0018 + 0.003*rnd())*SUB, junta:(0.72 + 0.22*rnd())*SUB, abre:(rnd() - 0.5)*0.9*SUB }); }
    for(let s = 0; s < ns; s++){ const sb = subs[Math.floor(rnd()*nSub)], la = (rnd()*2 - 1), lb = (rnd()*2 - 1), lr = Math.min(1, Math.hypot(la, lb)), r0 = Math.pow(rnd(), 0.4)*1.06,
        r = SUB ? Math.min(1.06, r0)*(1 - 0.5*lr*lr) : r0, an = rnd()*2*Math.PI, a0 = SUB ? sb.ca + la*(nSub > 1 ? 0.5 : 1.0) : r0*Math.cos(an), b0 = SUB ? sb.cb + lb*(nSub > 1 ? 0.45 : 1.0) : r0*Math.sin(an),
        corte = SUB ? sb.comp*(1 - 0.5*Math.pow(rnd(), 2.2)) : 0.72 + 0.28*rnd(), rebelde = rnd() < 0.035, fase = rnd()*6.28, fr = 0.0005 + 0.0007*rnd();
      const dRb = v3().set(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize(), tom = 0.8*tomM + 0.2*rnd(), pts = [];
      for(let k = 0; k < C.length; k += (k === 0 || k >= C.length - 3 ? 1 : 2)){ const t = V[k]; if(k > 0 && (t - t0)/(tf - t0 + 1e-6) > corte) break;   /* um anel sim, um não (as pontas inteiras) */
        const ft = Math.min(1, t), jn = 1 - sb.junta*Math.pow(ft, 1.3), a = SUB ? sb.ca*(1 + sb.abre*ft) + (a0 - sb.ca)*jn : a0, b = SUB ? sb.cb + (b0 - sb.cb)*jn : b0;   /* o fio converge para o centro do feixe */
        const bo = centro ? Math.abs(b)*Math.sign(Cm[k].dot(p.copy(C[k]).sub(centro)) || 1) : b, q = C[k].clone().addScaledVector(L[k], W[k]*a).addScaledVector(Cm[k], Th[k]*bo);
        q.addScaledVector(L[k], Math.sin(ft*11 + fase)*fr*ft + Math.sin(ft*5 + sb.fase)*sb.amp*ft).addScaledVector(Cm[k], Math.cos(ft*8 + fase)*fr*ft + Math.cos(ft*4 + sb.fase)*sb.amp*0.6*ft);   /* ondulação: do fio e, maior, do feixe */
        if(rebelde){ const sai = ft*ft*0.018; q.addScaledVector(dRb, sai).addScaledVector(Cm[k], sai*0.6*Math.sin(ft*4 + fase)); } const nq = v3().copy(L[k]).multiplyScalar(a).addScaledVector(Cm[k], bo); if(centro) nq.normalize().multiplyScalar(0.35).add(p.copy(C[k]).sub(centro).normalize());   /* normal do volume: quase toda para fora da cabeça (a do corte da mecha só tempera, senão os fios vizinhos acendem e apagam) */ pts.push([q, t, AOr[k], nq.normalize()]); }   /* rebelde: sai devagar e curva, sem agulha reta; nq: normal do volume */
      if(pts.length < 2) continue;
      const base = nv; for(let k = 0; k < pts.length; k++){ const [q, t, aoK, nq] = pts[k], d = pts[Math.min(pts.length - 1, k + 1)][0].clone().sub(pts[Math.max(0, k - 1)][0]).normalize(), tFio = k === pts.length - 1 ? 1 : t;
        for(const sd of [-1, 1]){ pos.push(q.x, q.y, q.z); tan.push(d.x, d.y, d.z); lado.push(sd); tt.push(Math.min(1, k === pts.length - 1 ? Math.max(t, 0.97) : t)); vari.push(tom, Math.min(1, r), aoK); nvo.push(nq.x, nq.y, nq.z); nv++; } }
      for(let k = 0; k < pts.length - 1; k++){ const a0 = base + k*2; idx.push(a0, a0 + 1, a0 + 2, a0 + 1, a0 + 3, a0 + 2); nf += 2; } } }
  if(!nv) return null;
  const ge = new THREE.BufferGeometry(); ge.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); ge.setAttribute('aTan', new THREE.Float32BufferAttribute(tan, 3));
  ge.setAttribute('aLado', new THREE.Float32BufferAttribute(lado, 1)); ge.setAttribute('aT', new THREE.Float32BufferAttribute(tt, 1)); ge.setAttribute('aVar', new THREE.Float32BufferAttribute(vari, 3)); ge.setAttribute('aNv', new THREE.Float32BufferAttribute(nvo, 3));
  ge.setIndex(nv > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
  const m = materialFios(cor), me = new THREE.Mesh(ge, m); me.frustumCulled = false; me.castShadow = false; me.receiveShadow = false; me.name = 'cabelo_fios_finos'; me.userData.noPick = true; me.onBeforeRender = r => { m.uniforms.uRes.value = r.domElement.height; }; return me; }
/* fios curtos na casca (a capa lisa do couro cabeludo): nascem em pontos sorteados pela área, deitam na pele seguindo um
   penteado que sai do redemoinho (topo, atrás) e cai um pouco com o peso, sem entrar na cabeça (distância do centro mantida) */
/* distância de cada vértice até a borda da casca (a linha do cabelo), andando pelas arestas: a casca usa para desfiar a linha do
   cabelo (fica no carregamento) e os fios curtos não passam dela */
function bordaDaCasca(o){ const g = o.geometry, P = g.attributes.position, I = g.index; if(!g.attributes.normal) g.computeVertexNormals();
  const nt = I ? I.count/3 : P.count/3, tri = i => I ? [I.getX(i*3), I.getX(i*3 + 1), I.getX(i*3 + 2)] : [i*3, i*3 + 1, i*3 + 2];
  const borda = new Float32Array(P.count).fill(1); if(I){ const ar = new Map(), viz = Array.from({ length:P.count }, () => []);
    for(let i = 0; i < nt; i++){ const t3 = tri(i); for(let k = 0; k < 3; k++){ const x = t3[k], y = t3[(k + 1) % 3], key = x < y ? x + '_' + y : y + '_' + x; ar.set(key, (ar.get(key) || 0) + 1); viz[x].push(y); } }
    const dist = new Float32Array(P.count).fill(1), fila = []; for(const [key, c2] of ar) if(c2 === 1){ for(const v of key.split('_')){ dist[+v] = 0; fila.push(+v); } }
    const pa = new THREE.Vector3(), pb = new THREE.Vector3(); for(let h = 0; h < fila.length; h++){ const x = fila[h]; pa.fromBufferAttribute(P, x);
      for(const y of viz[x]){ const dd = dist[x] + pa.distanceTo(pb.fromBufferAttribute(P, y)); if(dd < dist[y] - 1e-5){ dist[y] = dd; fila.push(y); } } }
    borda.set(dist); }
  if(I) g.setAttribute('aBordaC', new THREE.BufferAttribute(borda, 1));                              /* a casca usa para desfiar a linha do cabelo */
  return borda; }
function* fiosDaCasca(o, cor, dens = 1, guias = null, sobBone = 0, borda){ const g = o.geometry, P = g.attributes.position, I = g.index; const N = g.attributes.normal;
  g.computeBoundingBox(); const bb = g.boundingBox, H = bb.getCenter(new THREE.Vector3()), dz = bb.max.z - bb.min.z, coroa = new THREE.Vector3(H.x, bb.max.y, H.z - 0.28*dz);
  const nt = I ? I.count/3 : P.count/3, tri = i => I ? [I.getX(i*3), I.getX(i*3 + 1), I.getX(i*3 + 2)] : [i*3, i*3 + 1, i*3 + 2];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), area = new Float32Array(nt); let tot = 0;
  for(let i = 0; i < nt; i++){ const [i0, i1, i2] = tri(i); a.fromBufferAttribute(P, i0); b.fromBufferAttribute(P, i1); c.fromBufferAttribute(P, i2); tot += a.sub(c).cross(b.sub(c)).length()*0.5; area[i] = tot; }
  yield;
  /* direção do penteado em cada vértice da casca: a da amostra de mecha mais próxima (até 7 cm) */
  const G = new Float32Array(P.count*3).fill(0); if(guias){ const v = new THREE.Vector3(); for(let i = 0; i < P.count; i++){ v.fromBufferAttribute(P, i); let dm = 0.07*0.07, mel = null;
      for(const [pp, dd] of guias){ const d2 = pp.distanceToSquared(v); if(d2 < dm){ dm = d2; mel = dd; } } if(mel){ const w = 1 - Math.sqrt(dm)/0.07; G[i*3] = mel.x*w; G[i*3 + 1] = mel.y*w; G[i*3 + 2] = mel.z*w; } if(i % 200 === 199) yield; } }
  const gq = new THREE.Vector3();
  const ns = Math.min(30000, Math.round(dens*tot/(0.0021*0.0021))); let sem = 777; const rnd = () => (sem = (sem*16807) % 2147483647)/2147483647;
  const pos = [], tan = [], lado = [], tt = [], vari = [], nvo = [], idx = []; let nv = 0; const q = new THREE.Vector3(), n = new THREE.Vector3(), d = new THREE.Vector3(), NS = 4;
  for(let s = 0; s < ns; s++){ if(s % 1500 === 1499) yield; const r0 = rnd()*tot; let lo = 0, hi = nt - 1; while(lo < hi){ const m = (lo + hi) >> 1; if(area[m] < r0) lo = m + 1; else hi = m; }
    const [i0, i1, i2] = tri(lo); let u = rnd(), v = rnd(); if(u + v > 1){ u = 1 - u; v = 1 - v; }
    a.fromBufferAttribute(P, i0); b.fromBufferAttribute(P, i1); c.fromBufferAttribute(P, i2); q.copy(a).multiplyScalar(1 - u - v).addScaledVector(b, u).addScaledVector(c, v);
    if(sobBone && (q.y > bb.max.y - sobBone || (q.z > H.z + 0.01 && q.y > H.y - 0.01))) continue;                                            /* boné: o alto da cabeça fica sem fios */
    n.fromBufferAttribute(N, i0).multiplyScalar(1 - u - v).addScaledVector(b.fromBufferAttribute(N, i1), u).addScaledVector(c.fromBufferAttribute(N, i2), v).normalize();
    gq.set(G[i0*3], G[i0*3 + 1], G[i0*3 + 2]).multiplyScalar(1 - u - v).add(new THREE.Vector3(G[i1*3], G[i1*3 + 1], G[i1*3 + 2]).multiplyScalar(u)).add(new THREE.Vector3(G[i2*3], G[i2*3 + 1], G[i2*3 + 2]).multiplyScalar(v));
    const db = borda[i0]*(1 - u - v) + borda[i1]*u + borda[i2]*v, R0 = q.distanceTo(H) + 0.0006 + 0.0018*rnd(), L = Math.min(0.012 + 0.022*rnd(), 0.15*0.012 + 0.85*db), tom = rnd(), fase = rnd()*6.28, pts = [];
    for(let k = 0; k <= NS; k++){ const t = k/NS; if(k){ d.copy(q).sub(coroa); d.y -= 0.35*d.length(); d.normalize(); if(gq.lengthSq() > 1e-6) d.lerp(gq.clone().normalize(), Math.min(0.9, gq.length()*1.6)); const nr = q.clone().sub(H).normalize(); d.addScaledVector(nr, -d.dot(nr));
        if(d.lengthSq() < 1e-10) d.set(rnd() - 0.5, 0, rnd() - 0.5); d.normalize(); d.applyAxisAngle(nr, 0.25*Math.sin(fase + t*3)); q.addScaledVector(d, L/NS); q.sub(H).setLength(R0 + 0.0012*t).add(H); }
      pts.push(q.clone()); }
    const base = nv; for(let k = 0; k <= NS; k++){ const t = k/NS, dd = pts[Math.min(NS, k + 1)].clone().sub(pts[Math.max(0, k - 1)]).normalize();
      for(const sd of [-1, 1]){ pos.push(pts[k].x, pts[k].y, pts[k].z); tan.push(dd.x, dd.y, dd.z); lado.push(sd); tt.push(0.35 + 0.65*t); vari.push(tom, 0.75 + 0.25*rnd(), 0.85); const nc = pts[k].clone().sub(H).normalize(); nvo.push(nc.x, nc.y, nc.z); nv++; } }
    for(let k = 0; k < NS; k++){ const a0 = base + k*2; idx.push(a0, a0 + 1, a0 + 2, a0 + 1, a0 + 3, a0 + 2); } }
  if(!nv) return null; const ge = new THREE.BufferGeometry(); ge.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); ge.setAttribute('aTan', new THREE.Float32BufferAttribute(tan, 3));
  ge.setAttribute('aLado', new THREE.Float32BufferAttribute(lado, 1)); ge.setAttribute('aT', new THREE.Float32BufferAttribute(tt, 1)); ge.setAttribute('aVar', new THREE.Float32BufferAttribute(vari, 3)); ge.setAttribute('aNv', new THREE.Float32BufferAttribute(nvo, 3));
  ge.setIndex(nv > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
  const m = materialFios(cor), me = new THREE.Mesh(ge, m); me.frustumCulled = false; me.castShadow = false; me.name = 'cabelo_fios_casca'; me.onBeforeRender = r => { m.uniforms.uRes.value = r.domElement.height; }; return me; }
/* amostras do penteado: pontos da metade de cima das mechas (perto da raiz) com a direção do fio, no espaço da casca */
function guiasDoPenteado(root, mechas, casca){ root.updateMatrixWorld(true); const out = [], p = new THREE.Vector3(), d = new THREE.Vector3(), inv = casca.matrixWorld.clone().invert();
  for(const m of mechas){ const P = m.geometry.attributes.position, F = m.geometry.attributes.aFio, U = m.geometry.attributes.uv; if(!F) continue; const M = m.matrixWorld, passo = Math.max(1, Math.round(P.count/1500));
    for(let i = 0; i < P.count; i += passo){ if(U && U.getY(i) < 0.55) continue; d.fromBufferAttribute(F, i).negate(); if(d.lengthSq() < 1e-12) continue;   /* aFio aponta para a raiz (v invertido) */
      out.push([p.fromBufferAttribute(P, i).applyMatrix4(M).applyMatrix4(inv).clone(), d.transformDirection(M).transformDirection(inv).clone()]); } }
  return out.length ? out : null; }
/* os fios só existem perto da câmera (até 3,2 m): de longe a mecha basta e o celular não desenha milhões de triângulos.
   A mecha, que é desenhada sempre, decide antes de cada quadro (vale no quadro seguinte). E só são gerados quando precisam:
   na primeira vez que a câmera chega a 1,8× essa distância (ou quando o jogo pede, antes de um close), em fatias por quadro. */
const _pW = new THREE.Vector3(), _pD = new THREE.Vector3(), CELULAR = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
function pertoSo(dono, F){ const ls = dono.userData.fios || (dono.userData.fios = []); if(dono.userData.sentinela) return; dono.userData.sentinela = true;
  dono.onBeforeRender = (r, sc, cam) => { const lim = window.__FIOS_DIST || (CELULAR ? 2.2 : 3.2), d = cam.getWorldPosition(_pW).distanceTo(dono.getWorldPosition(_pD)), v = d < lim;
    for(const f of ls) f.visible = v; if(d < lim*1.8) F.pedir(v); }; }
/* fios de uma pessoa: a lista do que gerar (dono, gerador) e o estado; pedir(urgente) põe na fila, liberar() devolve a memória */
function fiosSobDemanda(nome){ const F = { lista:[], feitos:[], item:null, pronto:false };
  F.poe = (dono, fazer, rot) => { F.lista.push([dono, fazer, rot]); pertoSo(dono, F); };
  F.pedir = (urgente = false, prio = 2) => { if(F.pronto || !F.lista.length) return Promise.resolve();
    if(!F.item) F.item = aosPoucos((function*(){ for(const [dono, fazer, rot] of F.lista){ try{ const f = yield* fazer(); if(f){ f.visible = false; dono.add(f); dono.userData.fios.push(f); F.feitos.push(f); } }catch(e){ console.warn(rot + ':', e && e.message); } } F.pronto = true; })(), prio, 'fios ' + nome);
    else F.item.prioridade(prio); if(urgente) F.item.urgente(); return F.item; };
  F.liberar = () => { if(F.item && !F.pronto) F.item.cancelar(); for(const f of F.feitos){ if(f.parent) f.parent.remove(f); f.geometry.dispose(); } for(const [dono] of F.lista) dono.userData.fios.length = 0;
    F.feitos = []; F.item = null; F.pronto = false; };
  return F; }
const MAT_FIOS = new Map();
function materialFios(cor){ const k = cor.getHexString(); if(MAT_FIOS.has(k)) return MAT_FIOS.get(k);
  const m = new THREE.ShaderMaterial({ lights:true, side:THREE.DoubleSide,
    uniforms:THREE.UniformsUtils.merge([THREE.UniformsLib.lights, { uCor:{ value:cor.clone() }, uLarg:{ value:0.00011 }, uRes:{ value:600 } }]),
    vertexShader:`attribute vec3 aTan, aNv, aVar; attribute float aLado, aT; uniform float uLarg, uRes; varying float vT; varying vec3 vVar, vNv; varying vec3 vTan, vPosV;
void main(){ vec4 mv = modelViewMatrix*vec4(position, 1.0); vec3 T = normalize((modelViewMatrix*vec4(aTan, 0.0)).xyz), V = normalize(-mv.xyz), S = normalize(cross(T, V));
  float w = uLarg*(1.0 - 0.75*aT*aT), px = 1.0/(projectionMatrix[1][1]*uRes*0.5)*(-mv.z);   /* tamanho de um pixel nessa profundidade */
  w = max(w, px*0.55); mv.xyz += S*w*aLado; vT = aT; vVar = aVar; vNv = normalize((modelViewMatrix*vec4(aNv, 0.0)).xyz); vTan = T; vPosV = mv.xyz; gl_Position = projectionMatrix*mv; }`,
    fragmentShader:`#include <common>
#include <lights_pars_begin>
uniform vec3 uCor; varying float vT; varying vec3 vVar, vNv; varying vec3 vTan, vPosV;
void main(){ vec3 T = normalize(vTan), Vv = normalize(-vPosV);
  float fundo = smoothstep(0.25, 1.05, vVar.y), raiz = smoothstep(0.0, 0.3, vT);
  vec3 escuro = uCor*vec3(0.34, 0.22, 0.13), claro = uCor*vec3(1.06, 1.24, 1.12);                     /* camadas de baixo e raiz puxam para castanho-avermelhado; fios de cima, para o cobre claro */
  vec3 base = uCor*vec3(1.0, 1.04, 1.0)*mix(0.68, 1.12, vVar.x)*mix(0.8, 1.0, fundo)*mix(0.6, 1.0, raiz);   /* claro/escuro por mecha (vVar.x vem da mecha), pouco por fio */   /* tom do fio, raiz e miolo mais escuros */
  vec3 col = ambientLightColor*base;
  #if NUM_HEMI_LIGHTS > 0
  vec3 Nv = normalize(vNv); float ao = clamp(vVar.z, 0.0, 1.0), aoK = mix(0.4, 1.05, smoothstep(0.08, 0.85, ao));   /* oclusão cozida no Blender: inteira */
  for(int i = 0; i < NUM_HEMI_LIGHTS; i++){ float hy = dot(Nv, hemisphereLights[i].direction)*0.5 + 0.5; col += base*mix(hemisphereLights[i].groundColor, hemisphereLights[i].skyColor, hy)*0.45*aoK; }
  #endif
  #if NUM_DIR_LIGHTS > 0
  for(int i = 0; i < NUM_DIR_LIGHTS; i++){ vec3 L = directionalLights[i].direction; float tl = dot(T, L), dif = sqrt(max(0.0, 1.0 - tl*tl));
    vec3 H = normalize(L + Vv); float th = dot(T, H), s1 = pow(sqrt(max(0.0, 1.0 - (th + 0.08)*(th + 0.08))), 140.0), s2 = pow(sqrt(max(0.0, 1.0 - (th - 0.16)*(th - 0.16))), 14.0);
    float somb = mix(0.75, 1.0, fundo)*aoK*mix(0.18, 1.0, smoothstep(-0.35, 0.55, dot(Nv, L)));   /* lado da cabeça virado para a luz × oclusão */
    col += directionalLights[i].color*somb*(base*(0.25 + 0.75*dif)*0.42 + vec3(s1)*0.12*vVar.y + base*vec3(1.0, 1.3, 1.35)*s2*1.1*vVar.y); }
  #endif
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}` });
  MAT_FIOS.set(k, m); return m; }

/* ---------- boca de falar: forma 'fala' feita aqui na carga, para todo o elenco (os GLBs não têm boca aberta nem osso de mandíbula) ----------
   A mandíbula gira num eixo de orelha a orelha, atrás e um pouco acima da boca (perto da articulação, onde a abertura da fala gira):
   o lábio de baixo, o queixo e a parte de baixo do rosto descem e recuam um pouco; o lábio de cima fica quase parado e os cantos
   acompanham pouco. Perto da boca, quem é de cima e quem é de baixo vem da distância NA MALHA até um ponto de cada lábio, como no
   sorriso do gerador (extra.py): o lado de dentro de cada lábio vai com o seu lábio e o vão abre de verdade, mostrando o
   interior escuro da boca (material 'boca' e a sombra de contato do _AO lá dentro). Os pontos dos lábios saem da própria forma
   'sorriso' (no lábio de cima ela sobe, no de baixo desce); as proporções (onde fica a articulação, quanto mede o queixo) vêm do
   _REF, o lugar de cada vértice na cabeça de referência do motor. Longe dos lábios o peso cai suave com a altura (bochecha), para
   trás (até a articulação) e para baixo (pescoço). Os dentes de baixo e a gengiva descem inteiros com a mandíbula; barba e bigode
   seguem a pele mais perto. Devolve os ms gastos (ou null sem a forma 'sorriso' para achar a boca). */
const DENTE_FALA = [0.9, 0.6, 0.25];                                                      /* sombra dos dentes falando: no meio, para os cantos (o que tira), na parte alta (o que tira) */
/* ---------- dentição nova refeita na carga (o '_dentes' do gerador, extra.py: fileira contínua de dentes de cantos redondos, a
   gengiva contínua, a cor nos vértices), para mexer na gengiva e na cor sem regerar o GLB. A conta é a do gerador, no quadro dele
   (x, y para trás, z para cima); Mc é o meio da boca do gerador no quadro do corpo [x, y, z] e WM a meia largura dela. Sem op, sai igual
   ao GLB (a 0,003 mm). op: pap [frente, trás] (m, o quanto a gengiva desce entre os dentes), papRedonda (o expoente da papila
   redonda; sem ele, a ponta do gerador), colo (a fração da altura do dente onde a gengiva começa, os da frente), junta (vezes a
   largura de cada coroa: encostam uma na outra, sem o risco escuro entre elas) e cor (o degradê do
   dente: colo, mais quente e escuro, e borda, mais clara; e a gengiva). Devolve, por peça, pos, cor, idx e o atributo extra: _alt nos
   dentes (0 na borda, 1 no colo), _gp na gengiva (0 na margem, 1 no fundo) */
const DENTE_GER = { cima:[[0.0085, 0.0066, 0.0076, 0.0070, 0.0066, 0.0100], [0.0105, 0.0090, 0.0100, 0.0080, 0.0075, 0.0070], [0, 0.0008, 0.0003, 0.0007, 0.0009, 0.0011]],
  baixo:[[0.0052, 0.0058, 0.0066, 0.0070, 0.0070, 0.0110], [0.0090, 0.0090, 0.0100, 0.0080, 0.0078, 0.0070], [0, 0, 0, 0, 0, 0]] };
function dentesGerador(Mc, WM, op = {}){ const s3 = (a, b, x) => { const t = lim((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t); }, pw = (c, e) => Math.sign(c)*Math.abs(c)**e;
  const linC = h => [0, 2, 4].map(i => ((parseInt(h.slice(i, i + 2), 16)/255 + 0.055)/1.055)**2.4), mix = (a, b, t) => a.map((v, i) => v + (b[i] - v)*t);
  const C = op.cor || {}, ESMALTE = linC('F2F0EA'), COLO = linC(C.colo || 'ECE5D6'), PONTA = linC(C.ponta || 'E2E6EA'), GENG = linC(C.gengiva || 'EC9C9A');
  const MY = -Mc[2], MZ = Mc[1], ESMy = MY + 0.0075, A_ = 0.026, D_ = 0.034;   /* (no quadro do gerador: y = -z do corpo, z = y) */
  const canto = (x, z, sg) => 1 - max(0.45*s3(0.6*WM, 0.95*WM, Math.abs(x))*s3(0.001, 0.004, sg*(z - MZ)), 0.5*s3(0.72*WM, 0.92*WM, Math.abs(x)));
  const R = {};
  for(const cima of [true, false]){ const [larg, alt, sobe] = DENTE_GER[cima ? 'cima' : 'baixo'], sg = cima ? 1 : -1, A2 = cima ? A_ : A_*0.94, borda = MZ - (cima ? 0.0016 : 0.0035);
    const arco = s => [s*A2*(1 - 0.07*s*s), ESMy + (cima ? 0 : 0.0016) + D_*s*s];
    const quadro = s => { const c = arco(s), a = arco(s + 0.001), b = arco(s - 0.001); let tx = a[0] - b[0], ty = a[1] - b[1]; const l = Math.hypot(tx, ty); tx /= l; ty /= l;
      let nx = ty, ny = -tx; if(ny > 0){ nx = -nx; ny = -ny; } return { c, nx, ny }; };   /* n: para fora (a frente, y < 0) */
    const lims = [0]; for(const w of larg){ const s0 = lims[lims.length - 1], a0 = arco(s0); let s = s0; while(Math.hypot(arco(s)[0] - a0[0], arco(s)[1] - a0[1]) < w && s < 1.2) s += 0.002; lims.push(s); }
    const esps = larg.map((_, k) => k < 2 ? 0.0055 : k < 3 ? 0.0075 : 0.008);
    /* dentes: esferas uv (16 × 12, como o create_uvsphere do Blender) moldadas vértice a vértice; e: -1 no colo, 1 na borda */
    const pos = [], cor = [], idx = [], alts = []; const U = 16, Vv = 12;
    for(const lado of [1, -1]) for(let k = 0; k < larg.length; k++){ const w = larg[k], h = alt[k], su = sobe[k], esp = esps[k], { c, nx, ny } = quadro((lims[k] + lims[k + 1])/2*lado);
      const ex = [-ny, nx], ey = [-nx, -ny], base = pos.length/3, oz = borda + sg*(su + h/2);   /* colunas da base: (-n)×z, -n, z */
      const vert = (x, y, z) => { const e = -sg*z; let X = pw(x, 0.5), Y = pw(y, y < 0 ? 0.85 : 0.7); const Z = pw(z, e > 0 ? (k === 2 ? 0.62 : 0.45) : 0.8);
        if(y < 0) Y *= 1 - 0.22*X*X; X *= 1 - 0.18*max(0, -e); if(k === 2) X *= 1 - 0.3*max(0, e)**2; Y *= 1 - (k < 3 ? 0.45 : 0.2)*max(0, e);
        const lx = X*w/2*(op.junta || 1), ly = Y*esp/2, lz = Z*h/2, px = c[0] + lx*ex[0] + ly*ey[0], py = c[1] + lx*ex[1] + ly*ey[1], pz = oz + lz;
        let col = mix(ESMALTE, COLO, (C.mColo || 0.6)*s3(0, -0.7, e)); if(k < 3 || C.pontaTodos) col = mix(col, PONTA, (C.mPonta || 0.3)*s3(C.pontaDe || 0.75, 1, e));
        const f = (1 - 0.06*s3(0.6, 1, Math.abs(x)))*(1 - 0.15*s3(0, 1, y))*(k === 5 ? 0.93 : 1)*canto(px, pz, sg)*(1 - (C.escColo || 0)*s3(0.2, -0.9, e));
        pos.push(px, py, pz); cor.push(col[0]*f, col[1]*f, col[2]*f); alts.push((1 - e)/2); };
      vert(0, 0, 1); for(let i = 1; i < Vv; i++){ const th = Math.PI*i/Vv; for(let j = 0; j < U; j++){ const ph = 2*Math.PI*j/U; vert(Math.sin(th)*Math.cos(ph), Math.sin(th)*Math.sin(ph), Math.cos(th)); } } vert(0, 0, -1);
      const anel = (i, j) => base + 1 + (i - 1)*U + (j % U), sul = base + 1 + (Vv - 1)*U;
      for(let j = 0; j < U; j++){ idx.push(base, anel(1, j), anel(1, j + 1)); idx.push(sul, anel(Vv - 1, j + 1), anel(Vv - 1, j)); }
      for(let i = 1; i < Vv - 1; i++) for(let j = 0; j < U; j++){ const a = anel(i, j), b = anel(i, j + 1), c2 = anel(i + 1, j + 1), d = anel(i + 1, j); idx.push(a, d, c2, a, c2, b); } }
    R[cima ? 'dentes_cima' : 'dentes_baixo'] = { pos, cor, idx, extra:['_alt', alts] };
    /* gengiva: anéis de 8 pontos ao longo da arcada; o contorno desce entre os dentes (papila). No gerador, 1 − sen^0,7: a papila em
       ponta; com papRedonda, cos² na volta de cada dente (a ponta vira arco e a margem em volta da coroa, um festão liso) */
    const cen = larg.map((_, k) => (lims[k] + lims[k + 1])/2), interp = (s, v) => { if(s <= cen[0]) return v[0]; for(let k = 0; k < cen.length - 1; k++) if(s <= cen[k + 1]){ const u = (s - cen[k])/(cen[k + 1] - cen[k]); return v[k]*(1 - u) + v[k + 1]*u; } return v[v.length - 1]; };
    const fc0 = op.colo && cima ? op.colo : [0.82, 0.82], PP = op.pap || [0.0035, 0.0024];
    const colo = alt.map((h, k) => borda + sg*(sobe[k] + (k < 2 ? fc0[0] : k < 3 ? (fc0[0] + fc0[1])/2 : fc0[1])*h)), topo = alt.map((h, k) => borda + sg*(sobe[k] + h + 0.0012)), pap = larg.map((_, k) => k < 3 ? PP[0] : PP[1]);
    const S1 = lims[lims.length - 1], N = Math.max(30, Math.floor(S1/0.02)), gp = [], gc = [], gi = [], gq = [], GP = [0, 0.15, 0.45, 0.8, 1, 1, 1, 1];
    for(let i = -N; i <= N; i++){ const s = S1*i/N, sa = Math.abs(s); let k = 0; for(let j = 0; j < larg.length; j++) if(lims[j] <= sa + 1e-9) k = j; k = min(larg.length - 1, k);
      const fr = lim((sa - lims[k])/(lims[k + 1] - lims[k]), 0, 1), dip = interp(sa, pap)*(op.papRedonda ? (Math.cos(Math.PI*fr)**2)**op.papRedonda : 1 - max(0, Math.sin(Math.PI*fr))**0.7);
      const { c, nx, ny } = quadro(s), r = interp(sa, esps)/2 + 0.0003, zn = interp(sa, colo), zT = interp(sa, topo), zm = zn - sg*dip, zl = zn - sg*0.4*dip, zG = zT + sg*0.002, H = zG - zm;
      const prof = [[r - 0.0003, zm], [r + 0.0005, zm + 0.2*H], [r + 0.0008, zm + 0.55*H], [r + 0.0004, zm + 0.9*H], [0.4*r, zG], [-0.6*r, zG], [-(r + 0.0006), zl + 0.6*(zG - zl)], [-(r - 0.0003), zl]];
      const fg = 1 - 0.35*s3(0.45, 1, sa/S1);
      prof.forEach(([o2, zz], j) => { const px = c[0] + nx*o2, py = c[1] + ny*o2, fc = fg*(j >= 5 ? 0.82 : 1)*canto(px, zz, sg); gp.push(px, py, zz); gc.push(GENG[0]*fc, GENG[1]*fc, GENG[2]*fc); gq.push(GP[j]); }); }
    const NA = 2*N + 1; for(let a = 0; a < NA - 1; a++) for(let j = 0; j < 7; j++){ const p0 = a*8 + j, p1 = a*8 + j + 1, q1 = (a + 1)*8 + j + 1, q0 = (a + 1)*8 + j; gi.push(p0, p1, q1, p0, q1, q0); }
    for(const [a, rev] of [[0, true], [NA - 1, false]]){ let cx = 0, cy = 0, cz = 0; for(let j = 0; j < 8; j++){ cx += gp[(a*8 + j)*3]; cy += gp[(a*8 + j)*3 + 1]; cz += gp[(a*8 + j)*3 + 2]; }
      const vc = gp.length/3; gp.push(cx/8, cy/8, cz/8); gc.push(gc[(a*8 + 3)*3], gc[(a*8 + 3)*3 + 1], gc[(a*8 + 3)*3 + 2]); gq.push(1);
      for(let j = 0; j < 7; j++) rev ? gi.push(a*8 + j + 1, a*8 + j, vc) : gi.push(a*8 + j, a*8 + j + 1, vc); }
    /* a volta das faces: a de cima de tudo (a crista no meio) com a normal para cima nos de cima (para baixo nos de baixo), como o gerador */
    { const mid = N*8 + 4, nb = (N*8 + 5); const a = gp.slice(mid*3, mid*3 + 3), b = gp.slice(nb*3, nb*3 + 3), c2 = gp.slice(((N + 1)*8 + 5)*3, ((N + 1)*8 + 5)*3 + 3);
      const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c2[0] - a[0], c2[1] - a[1], c2[2] - a[2]], nz = e1[0]*e2[1] - e1[1]*e2[0];
      if(nz*sg < 0) for(let t = 0; t < gi.length; t += 3){ const x = gi[t]; gi[t] = gi[t + 1]; gi[t + 1] = x; } }
    R[cima ? 'dentes_cima_gengiva' : 'dentes_baixo_gengiva'] = { pos:gp, cor:gc, idx:gi, extra:['_gp', gq] }; }
  return R; }
/* refazDentes: troca a dentição nova do GLB pela da dentesGerador com op, no mesmo lugar. O meio da boca do gerador sai do centro de
   massa dos dentes de cima (o do GLB contra o refeito sem op, a partir de M); confere vértice a vértice (sem bater a 0,2 mm, fica a do
   GLB e devolve null). A geometria de cada peça passa ao quadro do seu nó (o nó não muda); antes da 5c e da 6 da formaFala */
function refazDentes(root, cs, op, M, WM = 0.03){ const pecas = {}; root.traverse(o => { if(o.isMesh && /^dentes_(cima|baixo)(_gengiva)?$/.test(o.name)) pecas[o.name] = o; });
  const dc = pecas.dentes_cima; if(!dc || !dc.geometry.attributes.color) return null;
  const sk = cs[0].skeleton, desl = new THREE.Matrix4().copy(cs[0].bindMatrix).invert(), v = new THREE.Vector3(); root.updateMatrixWorld(true);
  const quadroDe = o => { let b = o.parent; while(b && !b.isBone) b = b.parent; const ib = b ? sk.bones.indexOf(b) : -1; if(ib < 0) return null;
    return new THREE.Matrix4().copy(b.matrixWorld).multiply(sk.boneInverses[ib]).invert().premultiply(desl).multiply(o.matrixWorld); };
  const T = quadroDe(dc); if(!T) return null;
  const P = dc.geometry.attributes.position, G = new Float32Array(P.count*3);
  for(let i = 0; i < P.count; i++){ v.fromBufferAttribute(P, i).applyMatrix4(T); G[i*3] = v.x; G[i*3 + 1] = -v.z; G[i*3 + 2] = v.y; }   /* corpo → gerador */
  const cen = Q => { const c = [0, 0, 0]; for(let i = 0; i < Q.length; i += 3){ c[0] += Q[i]; c[1] += Q[i + 1]; c[2] += Q[i + 2]; } return c.map(x => x*3/Q.length); };
  let Mc = [0, M.y, M.z], R0 = dentesGerador(Mc, WM); const cg = cen(G), c0 = cen(R0.dentes_cima.pos);
  Mc = [0, Mc[1] + (cg[2] - c0[2]), Mc[2] - (cg[1] - c0[1])]; R0 = dentesGerador(Mc, WM); const Q = R0.dentes_cima.pos;
  if(Q.length !== G.length) return null;
  let pior = 0; for(let i = 0; i < G.length; i += 21){ let m = 1e9; for(let j = 0; j < Q.length; j += 3){ const d = (G[i] - Q[j])**2 + (G[i + 1] - Q[j + 1])**2 + (G[i + 2] - Q[j + 2])**2; if(d < m) m = d; } pior = max(pior, Math.sqrt(m)); }
  if(pior > 0.0002){ console.warn('refazDentes: a dentição do GLB não bate com a do gerador (' + (pior*1000).toFixed(2) + ' mm); fica a do GLB'); return null; }
  const R = dentesGerador(Mc, WM, op);
  for(const [nome, D] of Object.entries(R)){ const o = pecas[nome]; if(!o) continue; const Ti = quadroDe(o); if(!Ti) continue; Ti.invert();
    const g = new THREE.BufferGeometry(), Pn = new Float32Array(D.pos.length);
    for(let i = 0; i < D.pos.length; i += 3){ v.set(D.pos[i], D.pos[i + 2], -D.pos[i + 1]).applyMatrix4(Ti); Pn[i] = v.x; Pn[i + 1] = v.y; Pn[i + 2] = v.z; }   /* gerador → corpo → nó */
    g.setAttribute('position', new THREE.BufferAttribute(Pn, 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(D.cor), 3));
    g.setAttribute(D.extra[0], new THREE.BufferAttribute(new Float32Array(D.extra[1]), 1)); g.setIndex(D.idx); g.computeVertexNormals();
    o.geometry.dispose(); o.geometry = g; }
  return { Mc:Mc.map(x => +x.toFixed(5)), pior:+(pior*1000).toFixed(3) }; }
const FALA_ANG = 0.09;                                                                      /* giro da mandíbula com a forma inteira (rad, ~5°: mais que isso, a fala parecia boca escancarada); a fala usa 25–80% */
/* ---------- articulação: as formas dos lábios que somam à 'fala' (a mandíbula) para cada som; o jogo (bocaFala) dá o peso de cada
   uma a cada quadro, por falar({ abre, bico, estica, aperta, morde }). São poucas e discretas (milímetros), feitas sobre os mesmos
   nós da malha soldada da formaFala (a costura das partes não abre) e com o mesmo lábio de cima/de baixo pela distância na malha:
   - bico (o, u, ão): os cantos vêm para o meio e os lábios para a frente, seguindo a curva do rosto (o canto não afunda na bochecha);
   - estica (i, e, s): os cantos vão um pouco para fora e para trás;
   - aperta (m, b, p): os lábios se encostam um no outro e entram um pouco (ficam mais finos), com a mandíbula fechada;
   - morde (f, v): o lábio de baixo sobe e recua para baixo dos dentes de cima.
   Peso pela distância à boca numa elipse (meia largura a da risca da boca na pele; acima da boca cai antes, para o nariz não ir junto)
   e pela profundidade (a parede de dentro da boca fica). Devolve, por nó, o deslocamento de cada forma (no espaço da malha do corpo). */
const FALA_VIS = ['bico', 'estica', 'aperta', 'morde'];
/* as medidas das formas da boca de todo o elenco (VOGAIS0); ROSTO_FORTE (abaixo) troca por pessoa:
   - ang: o giro da mandíbula (vezes FALA_ANG);
   - abreLabio: quanto o lábio de cima sobe com a 'fala' inteira (m: mostra os dentes de cima no a);
   - redondo: quanto o lábio de baixo desce dos lados com ela (m: a abertura fica oval, não em V);
   - bico: [cantos para o meio (fração de x), lábios à frente (m), lábios virados para fora (m: o de cima sobe e o de baixo desce, no
     meio), lábios que se fecham perto dos cantos (m: a abertura do o e do u fica redonda)];
   - estica: [cantos para fora (fração de x), cantos para cima (m), lábio de cima sobe (m), lábio de baixo desce (m)] */
const VOGAIS0 = { ang:1, abreLabio:0, redondo:0, bico:[0.27, 0.005, 0, 0], estica:[0.125, 0, 0, 0] };
function formasBoca(nos, dU, dL, M, s, V = VOGAIS0){ const ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); }, n = nos.length;
  const cw = 0.028;   /* meia largura da boca (normalizada pelo _REF: a risca da boca da pele, pessoa.js, mede 0,0285) */
  const C = 0.36/cw, out = FALA_VIS.map(() => new Float32Array(n*3)), sobe = new Float32Array(n), desce = new Float32Array(n);   /* C: curva do rosto na boca (z cai ~C·x² para os lados: o canto fica ~1 cm atrás do meio) */
  for(let i = 0; i < n; i++){ const P = nos[i], X = P.x/s, Y = (P.y - M.y)/s, Z = (P.z - M.z)/s;
    const e = Math.hypot(X/cw, Y/(Y > 0 ? 0.011 : 0.014)), la = (1 - ss(1.0, 1.7, e))*ss(-0.045, -0.024, Z); if(la < 1e-4 && !(V.bicoLargo && e < 1.7 + V.bicoLargo)) continue;
    const u = dU[i], l = dL[i], baixo = u > 1e8 || l > 1e8 ? (Y < 0 ? 1 : 0) : ss(0.3, 0.7, u/(u + l)), cx = Math.min(1, Math.abs(X)/cw), k = i*3;
    const lab = la*(1 - ss(0.004, 0.012, Math.abs(Y)))*(1 - cx*cx)*ss(-0.03, -0.012, Z);   /* (o meio dos lábios, para os fatores por pessoa) */
    sobe[i] = (1 - baixo)*lab; desce[i] = baixo*la*ss(0.08, 0.4, cx)*(1 - ss(0.6, 0.95, cx))*(1 - ss(0.004, 0.012, Math.abs(Y)));   /* (desce: o lábio de baixo dos lados, para a abertura ficar redonda e não em V) */
    const lB = V.bicoLargo ? (1 - ss(1.0, 1.7 + V.bicoLargo, e))*ss(-0.045, -0.024, Z) : la;   /* (bicoLargo: a pele de fora do canto acompanha o bico, sem a dobra) */
    let dx = -V.bico[0]*X*lB; out[0][k] = dx*s; out[0][k + 2] = (V.bico[1]*(1 - 0.55*cx*cx)*lB - 2*C*X*dx)*s; out[0][k + 1] = ((1 - 2*baixo)*V.bico[2]*lab + (2*baixo - 1)*V.bico[3]*(V.bicoLargo ? lB : la)*ss(0.15, 0.65, cx)*(1 - ss(V.bicoY ? V.bicoY[0] : 0.006, V.bicoY ? V.bicoY[1] : 0.014, Math.abs(Y))))*s;   /* bico */
    dx = V.estica[0]*X*la; out[1][k] = dx*s; out[1][k + 2] = (-2*C*X*dx - 0.0018*cx*la)*s; out[1][k + 1] = (V.estica[1]*cx*cx*la + (1 - baixo)*V.estica[2]*lab - baixo*V.estica[3]*lab)*s;   /* estica */
    const lb = la*(1 - ss(0.007, 0.015, Math.abs(Y)))*(1 - 0.5*cx*cx); out[2][k + 1] = (2*baixo - 1)*0.0014*lb*s; out[2][k + 2] = -0.0012*lb*s;   /* aperta */
    const ll = la*baixo*(1 - ss(0.010, 0.022, -Y)); out[3][k + 1] = 0.0022*ll*s; out[3][k + 2] = -0.0035*ll*s; }                  /* morde */
  return { d:out, sobe, desce }; }
/* ---------- marcos da boca (só quem tem 'marcos' em ROSTO_FORTE; o perfil de referência, se configurado) ----------
   Pontos de referência fixos nos lábios, como a parte da boca de um esquema de marcos do rosto: 12 no contorno de fora (os 2 cantos,
   o meio do lábio de cima, os 2 picos do arco do cupido, 2 no meio do de cima, o meio do de baixo, 2 no meio e 2 nos lados do de baixo),
   8 na linha de dentro (onde os lábios se encostam: meio e lados de cada um, e os 2 cantos de dentro), a maçã da bochecha e um ponto
   do sulco nasolabial de cada lado. Achados na carga sobre a malha soldada da formaFala (nós, distâncias aos lábios dU/dL, _boca).
   Cada pose é uma tabela de deslocamentos em mm no mundo por marco ([x para fora, y para cima, z para a frente]; o par de um lado e
   do outro usa a mesma linha, com o x espelhado). A forma vem da tabela espalhada pela pele em volta de cada marco pela distância
   na malha (geodésica), com peso que cai suave até o raio do marco; os marcos do lábio de cima só puxam o lado de cima e os do de
   baixo só o de baixo (nada atravessa a boca); entre marcos, a média dos pesos (soma 1: a pele entre dois marcos mistura os dois);
   fora deles, o peso total (até metade da soma, inteiro) cai a zero. As vogais (A, E, I, O, U) dizem o que os lábios fazem além do queixo; as formas que o
   jogo mexe ('fala' no lábio, 'fala_bico', 'fala_estica') saem delas por mínimos quadrados com os pesos típicos de cada vogal. A que
   está em MC.formula fica na fórmula de antes (formasBoca): na referência, o 'bico' (o O e o U), que pelos marcos rasgava nos cantos (o
   bico leva o canto ~11 mm à frente, e o peso dos marcos cai rápido demais para isso).
   Limites (marcos.limites) seguram as tabelas: o recuo máximo do canto, a espessura mínima do lábio e o vão máximo no meio do sorriso. */
const MARCOS = [['canto_e', 'canto', 'ambos'], ['canto_d', 'canto', 'ambos'], ['sup_centro', 'sup_centro', 'cima'], ['sup_arco_e', 'sup_arco', 'cima'], ['sup_arco_d', 'sup_arco', 'cima'],
  ['sup_meio_e', 'sup_meio', 'cima'], ['sup_meio_d', 'sup_meio', 'cima'], ['inf_centro', 'inf_centro', 'baixo'], ['inf_meio_e', 'inf_meio', 'baixo'], ['inf_meio_d', 'inf_meio', 'baixo'],
  ['inf_lado_e', 'inf_lado', 'baixo'], ['inf_lado_d', 'inf_lado', 'baixo'], ['int_sup_centro', 'int_sup_centro', 'cima'], ['int_sup_e', 'int_sup', 'cima'], ['int_sup_d', 'int_sup', 'cima'],
  ['int_inf_centro', 'int_inf_centro', 'baixo'], ['int_inf_e', 'int_inf', 'baixo'], ['int_inf_d', 'int_inf', 'baixo'], ['int_canto_e', 'int_canto', 'ambos'], ['int_canto_d', 'int_canto', 'ambos'],
  ['boch_e', 'boch', 'pele'], ['boch_d', 'boch', 'pele'], ['sulco_e', 'sulco', 'pele'], ['sulco_d', 'sulco', 'pele']];
function rigMarcos(C){ const { cs, mapa, nos, viz, geod, dU, dL, BO, W, M, s, giro, up, dn, k, MC } = C, n = nos.length, V = THREE.Vector3, ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); };
  const mm = v => v/1000/k, X = j => nos[j].x, Y = j => nos[j].y - M.y, Z = j => nos[j].z - M.z, cima = j => dU[j] < dL[j], Cz = 0.36/0.028/s;
  const melhor = (ok, nota) => { let b = -1, bv = -Infinity; for(let j = 0; j < n; j++){ if(!ok(j)) continue; const v = nota(j); if(v > bv){ bv = v; b = j; } } return b; };
  const perto = (x, y, z) => melhor(() => true, j => -((X(j) - x)**2 + (Y(j) - y)**2 + (Z(j) - z)**2));
  /* o canto: onde a 'sorriso' do gerador mais mexe, na altura da boca (de cada lado) */
  const canto = [-1, -1], pico = [0, 0], q = new V(); cs.forEach((o, c) => { const g = o.geometry, A = g.morphAttributes.position[o.morphTargetDictionary.sorriso], m = mapa[c];
    for(let i = 0; i < m.length; i++){ const j = m[i]; if(j < 0 || Math.abs(Y(j)) > 0.004*s) continue; const L = q.fromBufferAttribute(A, i).length(), l = X(j) > 0 ? 0 : 1; if(L > pico[l]){ pico[l] = L; canto[l] = j; } } });
  const WM = lim((Math.abs(X(canto[0])) + Math.abs(X(canto[1])))/2, 0.02*s, 0.032*s);
  /* frente: o nó mais à frente numa caixa (pele de fora: _boca baixo) */
  const frente = (x, y, tx, ty, lado) => { for(let e = 1; e <= 4; e *= 2){ const j = melhor(i => BO[i] < 0.3 && (lado == null || cima(i) === lado) && Math.abs(X(i) - x) < tx*e && Math.abs(Y(i) - y) < ty*e, Z); if(j >= 0) return j; } return perto(x, y, 0); };
  const iU = perto(up.p.x - M.x, up.p.y - M.y, up.p.z - M.z), iD = perto(dn.p.x - M.x, dn.p.y - M.y, dn.p.z - M.z), yU = Y(iU), yD = Y(iD);
  const sC = melhor(j => cima(j) && BO[j] < 0.3 && Math.abs(X(j)) < 0.0012*s && Y(j) > yU && Y(j) < yU + 0.014*s, Z), iC = melhor(j => !cima(j) && BO[j] < 0.3 && Math.abs(X(j)) < 0.0012*s && Y(j) < yD && Y(j) > yD - 0.016*s, Z);
  const yS = Y(sC), yI = Y(iC), t = 0.0015*s;
  /* a linha de dentro: na coluna x, o nó mais baixo do lábio de cima (ou o mais alto do de baixo) ainda na frente da boca */
  const dentro = (x, lado) => { for(let e = 1; e <= 4; e *= 2){ const j = melhor(i => (lado == null || cima(i) === lado) && Math.abs(X(i) - x) < t*e && Z(i) > -Cz*x*x - 0.006*s && Math.abs(Y(i)) < 0.012*s, i => lado === true ? -Y(i) : lado === false ? Y(i) : -Math.abs(Y(i))); if(j >= 0) return j; } return perto(x, 0, -Cz*x*x); };
  const xs = WM + 0.005*s, xSul = xs + (0.019*s - xs)*0.5, acha = { canto_e:canto[0], canto_d:canto[1], sup_centro:sC, inf_centro:iC, int_sup_centro:dentro(0, true), int_inf_centro:dentro(0, false) };
  for(const [l, sx] of [['e', 1], ['d', -1]]){ acha['sup_arco_' + l] = frente(sx*0.3*WM, yS + 0.0004*s, t, 0.002*s, true); acha['sup_meio_' + l] = frente(sx*0.62*WM, 0.7*yS, t, 0.002*s, true);
    acha['inf_meio_' + l] = frente(sx*0.42*WM, 0.85*yI, t, 0.002*s, false); acha['inf_lado_' + l] = frente(sx*0.75*WM, 0.5*yI, t, 0.002*s, false);
    acha['int_sup_' + l] = dentro(sx*0.55*WM, true); acha['int_inf_' + l] = dentro(sx*0.55*WM, false); acha['int_canto_' + l] = dentro(sx*0.88*WM, true);
    acha['boch_' + l] = frente(sx*0.034*s, 0.030*s, 0.003*s, 0.003*s, null); acha['sulco_' + l] = frente(sx*xSul, 0.013*s, 0.002*s, 0.002*s, null); }
  /* um vértice de cada malha que cai no nó (para medir) e a distância na malha a partir de cada marco */
  const MK = MARCOS.map(([nome, chave, lado]) => { const j = acha[nome]; let ref = null; cs.forEach((o, c) => { if(ref) return; const m = mapa[c]; for(let i = 0; i < m.length; i++) if(m[i] === j){ ref = [c, i]; break; } });
    const r = MC.raio[lado === 'pele' ? 'pele' : chave === 'canto' || chave === 'int_canto' ? 'canto' : 'labio'];
    return { nome, chave, lado, j, ref, sx:X(j) < 0 ? -1 : 1, r:mm(r), D:geod(j) }; });
  const baixo = new Float32Array(n); for(let i = 0; i < n; i++){ const u = dU[i], l = dL[i]; baixo[i] = u > 1e8 || l > 1e8 ? (Y(i) < 0 ? 1 : 0) : ss(0.3, 0.7, u/(u + l)); }
  const eps = 0.0015*s;
  /* espalha uma tabela {chave:[x, y, z] mm} pela pele: pesos que caem até o raio, os de cima só em cima e os de baixo só embaixo; média
     ponderada (os marcos sem linha na tabela seguram a pele no lugar) e, fora dos marcos, a soma dos pesos (até 1) leva a zero */
  const espalha = (tab, itB = 0) => { const D = new Float32Array(n*3), del = MK.map(mk => { const v = tab[mk.chave]; return v ? [mk.sx*mm(v[0]), mm(v[1]), mm(v[2])] : null; });
    for(let i = 0; i < n; i++){ let sw = 0, sf = 0, ax = 0, ay = 0, az = 0;
      for(let a = 0; a < MK.length; a++){ const mk = MK[a], d = mk.D[i]; if(d >= mk.r) continue; let f = 1 - (d/mk.r)**2; f = f*f*f*(mk.lado === 'cima' ? 1 - baixo[i] : mk.lado === 'baixo' ? baixo[i] : 1); if(f <= 1e-5) continue;
        sf += f; const w = f/((d + eps)**2); sw += w; const v = del[a]; if(v){ ax += w*v[0]; ay += w*v[1]; az += w*v[2]; } }
      if(sw <= 0) continue; const F = Math.min(1, 2*sf)/sw; D[i*3] = ax*F; D[i*3 + 1] = ay*F; D[i*3 + 2] = az*F; }
    return liso(D, itB); };
  /* a média ponderada faz um platô em volta de cada marco, e a borda do lábio de cima ondula entre eles: MC.liso passadas de média
     com os vizinhos na pele de fora do lábio de cima e acima dele (não dentro da boca; e só com vizinhos de cima: a fresta não fecha).
     O de baixo só no sorriso_a (itB = MC.lisoAberto passadas, só com vizinhos de baixo, só no lábio e acima de yI - 8 mm): a borda de
     dentro vira um crescente liso sob os dentes de cima. A pele do queixo não entra: espalhar a subida dela leva o queixo para a
     frente da gengiva de baixo */
  const liso = (D, itB) => { const it = MC.liso | 0, w = new Float32Array(n), wB = new Float32Array(n);
    for(let i = 0; i < n; i++){ const perto = 1 - ss(0.03*s, 0.045*s, Math.hypot(X(i), Y(i)));
      w[i] = baixo[i] > 0.5 ? 0 : 0.5*(1 - BO[i])*perto; wB[i] = baixo[i] > 0.5 ? 0.5*perto*ss(yI - 0.008*s, yI - 0.004*s, Y(i)) : 0; }
    const passa = (W, n0, ladoB) => { for(let r = 0; r < n0; r++){ const E = D.slice();
      for(let i = 0; i < n; i++){ if(W[i] <= 0) continue; const vz = viz[i]; let c = 0, ax = 0, ay = 0, az = 0;
        for(let q = 0; q < vz.length; q += 2){ const j = vz[q]; if((baixo[j] > 0.5) !== ladoB) continue; ax += E[j*3]; ay += E[j*3 + 1]; az += E[j*3 + 2]; c++; }
        if(c){ D[i*3] += W[i]*(ax/c - E[i*3]); D[i*3 + 1] += W[i]*(ay/c - E[i*3 + 1]); D[i*3 + 2] += W[i]*(az/c - E[i*3 + 2]); } } } };
    passa(w, it, false); passa(wB, itB | 0, true); return D; };
  /* limites: o canto não recua mais que recuoCanto (mm); cada lábio fica com pelo menos labioMin da espessura dele (pares de fora e
     de dentro, no meio e nos lados); no sorriso, o vão no meio (de dentro de cima a de dentro de baixo) não passa de vaoMax (mm) */
  const L = MC.limites || {}, limitado = [], P0 = nome => MK.find(mk => mk.nome === nome), copia = T => JSON.parse(JSON.stringify(T || {}));
  const pares = [['sup_centro', 'int_sup_centro', 1], ['sup_meio', 'int_sup', 1], ['inf_centro', 'int_inf_centro', -1], ['inf_meio', 'int_inf', -1]];
  const segura = (nome, T, base = {}) => { const v = (c, e) => ((T[c] || [0, 0, 0])[e] || 0) + ((base[c] || [0, 0, 0])[e] || 0);
    if(L.recuoCanto != null && v('canto', 2) < -L.recuoCanto){ const z = -L.recuoCanto - ((base.canto || [0, 0, 0])[2] || 0); limitado.push(nome + ': canto z ' + v('canto', 2).toFixed(1) + ' → ' + (-L.recuoCanto)); (T.canto = T.canto || [0, 0, 0])[2] = z; }
    if(L.labioMin != null) for(const [fo, de, sg] of pares){ const a = P0(fo.includes('centro') ? fo : fo + '_e'), b = P0(de.includes('centro') ? de : de + '_e'), e0 = sg*(Y(a.j) - Y(b.j))*1000*k;
      const e1 = e0 + sg*(v(fo, 1) - v(de, 1)); if(e1 < L.labioMin*e0){ const falta = L.labioMin*e0 - e1; limitado.push(nome + ': ' + fo + ' espessura ' + e1.toFixed(1) + ' → ' + (L.labioMin*e0).toFixed(1) + ' mm'); (T[fo] = T[fo] || [0, 0, 0])[1] += sg*falta; } }
    return T; };
  const PS = MC.poses, out = { marcos:MK.map(mk => ({ nome:mk.nome, lado:mk.lado, no:mk.j, ref:mk.ref, p:[X(mk.j), Y(mk.j), Z(mk.j)].map(v => +(v*1000*k).toFixed(2)), queixo:giro(nos[mk.j], W[mk.j], new V()).toArray().map(v => +(v*1000*k).toFixed(2)) })), WM:+(WM*1000*k).toFixed(2), limitado };
  if(!PS) return out;
  const f = segura('sorriso_f', copia(PS.sorriso_f)), a = segura('sorriso_a', copia(PS.sorriso_a), f);
  if(L.vaoMax != null){ const g = c => ((f[c] || [0, 0, 0])[1] || 0) + ((a[c] || [0, 0, 0])[1] || 0), v0 = (Y(acha.int_sup_centro) - Y(acha.int_inf_centro))*1000*k, vao = v0 + g('int_sup_centro') - g('int_inf_centro');
    if(vao > L.vaoMax){ const fa = lim((L.vaoMax - v0 - ((f.int_sup_centro || [0, 0, 0])[1] || 0) + ((f.int_inf_centro || [0, 0, 0])[1] || 0))/Math.max(1e-6, ((a.int_sup_centro || [0, 0, 0])[1] || 0) - ((a.int_inf_centro || [0, 0, 0])[1] || 0)), 0, 1);
      limitado.push('sorriso_a: vão ' + vao.toFixed(1) + ' → ' + L.vaoMax + ' mm (aberto vezes ' + fa.toFixed(2) + ')'); for(const c in a) if(/^(int_|sup_|inf_)/.test(c)) a[c] = a[c].map((x, e) => e === 1 ? x*fa : x); } }
  out.sorriso_f = espalha(f); out.sorriso_a = espalha(a, MC.lisoAberto); if(MC.falaSorriso){ const FSo = MC.falaSorriso, D = new Float32Array(n*3), sen2 = v => { const u = Math.min(1, v); return Math.sin(Math.PI*u)**2; };
    /* fala sorrindo: sem marcos (entre eles a borda ficava reta), uma curva lisa no lábio de baixo, por x (t, de 0 no meio a 1 no canto)
       e pela altura no lábio (u, de 0 na linha de dentro a 1 na borda de fora, a do labios.baixo): a borda de dentro desce nos lados
       (dentro [mm, até onde em t]: a abertura em U, não em V) e a de fora sobe (fora [mm, até onde]: o fundo redondo, sem a quina) */
    for(let i = 0; i < n; i++){ if(baixo[i] <= 0.5) continue; const t = Math.abs(X(i))/WM; if(t >= 1.2) continue;
      const yB = yI*Math.pow(Math.max(1 - Math.pow(Math.min(t, 1), 3.2), 0.05), 0.8), u = BO[i] > 0.5 ? 0 : Math.max(0, Y(i)/yB);
      const dy = -FSo.dentro[0]*sen2(t/FSo.dentro[1])*(1 - ss(0, 0.6, u)) + FSo.fora[0]*sen2(t/FSo.fora[1])*ss(0.2, 1, u)*(1 - ss(1.2, 2.6, u));
      D[i*3 + 1] = mm(dy); }
    out.fala_sorriso = D; } out.tabelas = { sorriso_f:f, sorriso_a:a };
  /* vogais: as formas por mínimos quadrados (para cada marco e eixo) com os pesos típicos [fala, bico, estica] de cada vogal; as que
     ficam na fórmula (MC.formula, ex. ['bico']) saem da conta, e as vogais que dependem delas também (o O e o U, pelo bico) */
  const fora = MC.formula || [], act = [0, 1, 2].filter(r => !fora.includes(['fala', 'bico', 'estica'][r])), VS = ['A', 'E', 'I', 'O', 'U'].filter(v => PS[v] && MC.pesos[v].every((w, r) => act.includes(r) || !w));
  if(VS.length >= act.length){ const T = {}; for(const v of VS) T[v] = segura(v, copia(PS[v]));
    const na = act.length, N = act.map(r => act.map(c => VS.reduce((a, v) => a + MC.pesos[v][r]*MC.pesos[v][c], 0)));
    const resolve = b => { const A = N.map((row, r) => [...row, b[r]]); for(let c = 0; c < na; c++){ let pv = c; for(let r = c + 1; r < na; r++) if(Math.abs(A[r][c]) > Math.abs(A[pv][c])) pv = r; [A[c], A[pv]] = [A[pv], A[c]];
        for(let r = 0; r < na; r++) if(r !== c){ const f = A[r][c]/A[c][c]; for(let e = c; e <= na; e++) A[r][e] -= f*A[c][e]; } } return A.map((row, r) => row[na]/row[r]); };
    const chaves = [...new Set(MARCOS.map(m => m[1]))], base = [{}, {}, {}], res = {};
    for(const ch of chaves){ const B = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
      for(let e = 0; e < 3; e++){ const b = act.map(r => VS.reduce((a, v) => a + MC.pesos[v][r]*((T[v][ch] || [0, 0, 0])[e] || 0), 0)), x = resolve(b); act.forEach((r, q) => { B[r][e] = x[q]; }); }
      for(const r of act) if(B[r].some(x => Math.abs(x) > 1e-4)) base[r][ch] = B[r].map(x => +x.toFixed(3)); }
    for(const v of VS){ const w = MC.pesos[v]; let m = 0, onde = ''; for(const ch of chaves) for(let e = 0; e < 3; e++){ const y = ((T[v][ch] || [0, 0, 0])[e] || 0), r = act.reduce((a, q) => a + w[q]*((base[q][ch] || [0, 0, 0])[e]), 0);
      if(Math.abs(r - y) > m){ m = Math.abs(r - y); onde = ch + ' ' + 'xyz'[e]; } } res[v] = [+m.toFixed(2), onde]; }
    const nomes = ['abre', 'bico', 'estica'], tb = {}; for(const r of act){ out[nomes[r]] = espalha(base[r]); tb[['fala', 'bico', 'estica'][r]] = base[r]; }
    out.tabelas.base = tb; out.residuo = res; out.formula = fora; Object.assign(out.tabelas, T); }
  return out; }
function formaFala(root, VG = VOGAIS0){ const t0 = performance.now(), V = THREE.Vector3, ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); };
  const cs = []; root.traverse(o => { if(o.isSkinnedMesh && o.morphTargetDictionary && o.morphTargetDictionary.sorriso != null) cs.push(o); }); if(!cs.length) return null;
  /* 1. os dois lábios pela forma 'sorriso' (na linha do meio): o que mais sobe e o que mais desce, os mais à frente entre os quase iguais */
  let up = null, dn = null; const p = new V(), q = new V();
  const pos0 = g => g.userData.pos0 ? new THREE.BufferAttribute(g.userData.pos0, 3) : g.attributes.position;   /* o repouso do GLB, antes da modelaLabios */
  const delta = (g, i, k) => { const A = g.morphAttributes.position[k]; q.fromBufferAttribute(A, i); if(!g.morphTargetsRelative) q.sub(p); return q; };
  const linha = (escolhe, ok = () => true) => { let m = null; for(const o of cs){ const g = o.geometry, P = pos0(g), k = o.morphTargetDictionary.sorriso;
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); if(Math.abs(p.x) > 0.003 || !ok(p)) continue; const dy = escolhe*delta(g, i, k).y;
      if(dy > 0 && (!m || dy > m.dy*1.1 || (dy > m.dy*0.9 && p.z > m.p.z))) m = { dy, p:p.clone() }; } } return m; };
  dn = linha(-1); if(dn) up = linha(1, pt => pt.y > dn.p.y && pt.y < dn.p.y + 0.025 && pt.z > dn.p.z - 0.012);   /* o de baixo desce mais que tudo; o de cima, logo acima dele */
  if(!up || !dn || up.dy < 1e-4 || dn.dy < 1e-4) return null;
  const M = up.p.clone().add(dn.p).multiplyScalar(0.5); M.x = 0;
  /* 2. escala da cabeça pelo _REF (mínimos quadrados em volta da boca): cabeça de criança, de adulto, maior ou menor */
  let s = 1; { let sr = 0, rr = 0, n = 0; const cp = new V(), cr = new V(), ac = [];
    for(const o of cs){ const g = o.geometry, P = pos0(g), R = g.attributes._ref; if(!R) continue;
      for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); if(p.distanceToSquared(M) > 0.01) continue; q.fromBufferAttribute(R, i); ac.push(p.clone(), q.clone()); cp.add(p); cr.add(q); n++; } }
    if(n > 50){ cp.divideScalar(n); cr.divideScalar(n); for(let j = 0; j < ac.length; j += 2){ const a = ac[j].sub(cp), b = ac[j + 1].sub(cr); sr += a.dot(b); rr += b.lengthSq(); } s = lim(sr/rr, 0.6, 1.4); } }
  const piv = new V(0, M.y + 0.022*s, M.z - 0.085*s), cosA = Math.cos(FALA_ANG*VG.ang) - 1, sinA = Math.sin(FALA_ANG*VG.ang);
  const giro = (pt, w, out) => { const ry = pt.y - piv.y, rz = pt.z - piv.z; return out.set(0, (ry*cosA - rz*sinA)*w, (ry*sinA + rz*cosA)*w); };
  /* 3. malha soldada perto da boca (as partes do corpo por material repetem os vértices da costura) e distância na malha a cada lábio */
  const R2 = (0.075*s)**2, chave = new Map(), nos = [], mapa = cs.map(() => null), viz = [], tris = [];
  const no = (x, y, z) => { const k = (Math.round((x - M.x)*2e5) + 16000)*1.024e9 + (Math.round((y - M.y)*2e5) + 16000)*32000 + Math.round((z - M.z)*2e5) + 16000; let j = chave.get(k); if(j == null){ j = nos.length; chave.set(k, j); nos.push(new V(x, y, z)); viz.push([]); } return j; };
  cs.forEach((o, c) => { const g = o.geometry, P = g.attributes.position, m = mapa[c] = new Int32Array(P.count).fill(-1);
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); if(p.distanceToSquared(M) < R2) m[i] = no(p.x, p.y, p.z); }
    const I = g.index; if(!I) return; for(let t = 0; t < I.count; t += 3){ const a = m[I.getX(t)], b = m[I.getX(t + 1)], d = m[I.getX(t + 2)]; if(a < 0 || b < 0 || d < 0) continue;
      if(a !== b && b !== d && d !== a) tris.push(a, b, d);
      for(const [x, y] of [[a, b], [b, d], [d, a]]) if(x !== y){ const L = nos[x].distanceTo(nos[y]); viz[x].push(y, L); viz[y].push(x, L); } } });
  const perto = pt => { let j = -1, dm = 1e9; for(let i = 0; i < nos.length; i++){ const d = nos[i].distanceToSquared(pt); if(d < dm){ dm = d; j = i; } } return j; };
  let nArestas = 0; for(const vz of viz) nArestas += vz.length/2;
  const geod = semente => { const D = new Float64Array(nos.length).fill(1e9), HK = new Float64Array(nArestas + 2), HI = new Int32Array(nArestas + 2); let n = 0;   /* Dijkstra com heap em vetores */
    const poe = (d, i) => { let k = n++; while(k){ const pai = (k - 1) >> 1; if(HK[pai] <= d) break; HK[k] = HK[pai]; HI[k] = HI[pai]; k = pai; } HK[k] = d; HI[k] = i; };
    D[semente] = 0; poe(0, semente);
    while(n){ const d = HK[0], i = HI[0], ud = HK[--n], ui = HI[n]; let k = 0;
      for(;;){ const a = 2*k + 1; if(a >= n) break; const m = a + 1 < n && HK[a + 1] < HK[a] ? a + 1 : a; if(HK[m] >= ud) break; HK[k] = HK[m]; HI[k] = HI[m]; k = m; } HK[k] = ud; HI[k] = ui;
      if(d > D[i]) continue; const vz = viz[i];
      for(let k = 0; k < vz.length; k += 2){ const j = vz[k], nd = d + vz[k + 1]; if(nd < D[j]){ D[j] = nd; poe(nd, j); } } }
    return D; };
  const dU = geod(perto(up.p)), dL = geod(perto(dn.p));
  const VIS = formasBoca(nos, dU, dL, M, s, VG);   /* as formas da articulação (bico, estica, aperta, morde), por nó */
  /* 4. peso de cada ponto da pele (1 = vai com a mandíbula) */
  const pesoPos = pt => Math.abs(pt.x) > 0.13*s || pt.y > M.y + 0.004*s || pt.y < M.y - 0.10*s ? 0 : ss(M.y + 0.004*s, M.y - 0.022*s, pt.y)*ss(piv.z - 0.015*s, piv.z + 0.02*s, pt.z)*ss(M.y - 0.10*s, M.y - 0.058*s, pt.y)*(1 - ss(0.11*s, 0.13*s, pt.distanceTo(M)));
  const W = new Float32Array(nos.length); for(let i = 0; i < nos.length; i++){ const u = dU[i], l = dL[i], wp = pesoPos(nos[i]);
    if(u > 1e8 || l > 1e8){ W[i] = wp; continue; } const wl = ss(0.3, 0.85, u/(u + l)), b = 1 - ss(0.025*s, 0.045*s, Math.min(u, l)); W[i] = b*wl + (1 - b)*wp; }
  /* 5. o lado de dentro da boca: o que fica escondido com a boca fechada (raios do vértice para a frente, reto, um pouco para cima e
     para baixo, todos batem na própria pele, como o material 'boca' do gerador), suavizado pelos vizinhos. Vira o atributo _boca,
     que a pele (pessoa.js) escurece para a mucosa na sombra: com a boca aberta, entre os lábios aparece o escuro, não pele clara */
  const BO = new Float32Array(nos.length); { const C = 0.004, cel = new Map(), ck = (x, y) => Math.floor(x/C)*65536 + Math.floor(y/C), visto = new Int32Array(tris.length/3), e1 = new V(), e2 = new V(), pv = new V(), tv = new V(), qv = new V();
    for(let t = 0; t < tris.length; t += 3){ const A = nos[tris[t]], B = nos[tris[t + 1]], D = nos[tris[t + 2]]; if(Math.max(A.z, B.z, D.z) < M.z - 0.09*s) continue;
      const x0 = Math.floor(Math.min(A.x, B.x, D.x)/C), x1 = Math.floor(Math.max(A.x, B.x, D.x)/C), y0 = Math.floor(Math.min(A.y, B.y, D.y)/C), y1 = Math.floor(Math.max(A.y, B.y, D.y)/C);
      for(let x = x0; x <= x1; x++) for(let y = y0; y <= y1; y++){ const k = x*65536 + y; let l = cel.get(k); if(!l) cel.set(k, l = []); l.push(t); } }
    let carimbo = 0; const bate = (o, d, i) => { carimbo++; let ka = NaN; for(let z = 0; z <= 0.03; z += C){ const kc = ck(o.x + d.x*z/d.z, o.y + d.y*z/d.z); if(kc === ka) continue; ka = kc; const l = cel.get(kc); if(!l) continue;
        for(const t of l){ if(visto[t/3] === carimbo) continue; visto[t/3] = carimbo; const a = tris[t], b = tris[t + 1], c = tris[t + 2]; if(a === i || b === i || c === i) continue;   /* Möller–Trumbore */
          e1.subVectors(nos[b], nos[a]); e2.subVectors(nos[c], nos[a]); pv.crossVectors(d, e2); const det = e1.dot(pv); if(Math.abs(det) < 1e-12) continue; const inv = 1/det;
          tv.subVectors(o, nos[a]); const u = tv.dot(pv)*inv; if(u < 0 || u > 1) continue; qv.crossVectors(tv, e1); const v = d.dot(qv)*inv; if(v < 0 || u + v > 1) continue; if(e2.dot(qv)*inv > 1e-4) return true; } }
      return false; };
    const dirs = [new V(0, 0, 1), new V(0, 0.3, 1).normalize(), new V(0, -0.3, 1).normalize()];
    for(let i = 0; i < nos.length; i++){ const n = nos[i]; if(Math.abs(n.x) > 0.04*s || Math.abs(n.y - M.y) > 0.03*s || n.z > M.z + 0.003) continue; const fresta = Math.abs(n.y - M.y) < 0.012*s;
      if(!bate(n, dirs[0], i)){ if(fresta) BO[i] = (bate(n, dirs[1], i) + bate(n, dirs[2], i))*0.3; continue; }   /* o reto escapou: fora da fresta é pele de fora */
      const k = 1 + bate(n, dirs[1], i) + bate(n, dirs[2], i); BO[i] = k === 3 ? 1 : fresta ? k*0.3 : 0; }   /* a fresta (o reto escapa pelo vão, os inclinados batem no outro lábio) escurece pela metade */
    for(let it = 0; it < 2; it++){ const B2 = BO.slice(); for(let i = 0; i < nos.length; i++){ const vz = viz[i]; if(!vz.length) continue; let a = 0; for(let k = 0; k < vz.length; k += 2) a += B2[vz[k]]; BO[i] = 0.5*B2[i] + 0.5*a/(vz.length/2); } } }
  /* 5b. os marcos da boca (VG.marcos, rigMarcos acima): com tabelas, o lábio da 'fala', o 'bico' e o 'estica' vêm delas */
  let RIG = null; if(VG.marcos){ try{ RIG = rigMarcos({ cs, mapa, nos, viz, geod, dU, dL, BO, W, M, s, giro, up, dn, k:root.scale.x, MC:VG.marcos }); if(RIG.bico) VIS.d[0] = RIG.bico; if(RIG.estica) VIS.d[1] = RIG.estica; }catch(e){ console.warn('marcos da boca:', e); RIG = null; } }
  if(RIG) root.userData.marcos = { marcos:RIG.marcos, WM:RIG.WM, limitado:RIG.limitado, tabelas:RIG.tabelas || null, residuo:RIG.residuo || null, formula:RIG.formula || [] };
  const d3 = new V(); let nv = 0;
  /* fala sorrindo (marcos.falaSorriso, ver rigMarcos): a forma 'fala_sorriso' que o avatar soma com o peso fala × sorriso (a borda
     de baixo da abertura em U, não em trapézio; sem sorrir, nada muda) */
  const FS = RIG && RIG.fala_sorriso;
  const poeForma = (o, g, nome, A) => { const at = new THREE.Float32BufferAttribute(A, 3); at.name = nome; g.morphAttributes.position.push(at); o.morphTargetDictionary[nome] = g.morphAttributes.position.length - 1; o.morphTargetInfluences.push(0); };
  cs.forEach((o, c) => { const g = o.geometry, P = g.attributes.position, m = mapa[c], A = new Float32Array(P.count*3), B = new Float32Array(P.count);
    for(let i = 0; i < P.count; i++) if(m[i] >= 0) B[i] = BO[m[i]]; g.setAttribute('_boca', new THREE.BufferAttribute(B, 1)); if(o.material && o.material.userData && o.material.userData.ref != null) o.material.userData.boca = true;
    const ab = RIG && RIG.abre;   /* (com os marcos: o lábio da 'fala' é a tabela, não o abreLabio/redondo) */
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); const j = m[i], w = j >= 0 ? W[j] : pesoPos(p), su = j >= 0 && !ab ? (VG.abreLabio*VIS.sobe[j] - VG.redondo*VIS.desce[j])*s : 0, mexe = ab && j >= 0 && (ab[j*3] || ab[j*3 + 1] || ab[j*3 + 2]); if(w < 1e-4 && !su && !mexe) continue;
      giro(p, w, d3); A[i*3 + 1] = d3.y + su; A[i*3 + 2] = d3.z; if(mexe){ A[i*3] += ab[j*3]; A[i*3 + 1] += ab[j*3 + 1]; A[i*3 + 2] += ab[j*3 + 2]; } nv++; }
    const at = new THREE.Float32BufferAttribute(A, 3); at.name = 'fala'; g.morphAttributes.position.push(at); o.morphTargetDictionary.fala = g.morphAttributes.position.length - 1; o.morphTargetInfluences.push(0);
    FALA_VIS.forEach((nome, v) => { const D = VIS.d[v], B = new Float32Array(P.count*3); for(let i = 0; i < P.count; i++){ const j = m[i]; if(j >= 0){ B[i*3] = D[j*3]; B[i*3 + 1] = D[j*3 + 1]; B[i*3 + 2] = D[j*3 + 2]; } } poeForma(o, g, 'fala_' + nome, B); });
    if(FS){ const B = new Float32Array(P.count*3); for(let i = 0; i < P.count; i++){ const j = m[i]; if(j >= 0){ B[i*3] = FS[j*3]; B[i*3 + 1] = FS[j*3 + 1]; B[i*3 + 2] = FS[j*3 + 2]; } } poeForma(o, g, 'fala_sorriso', B); } });
  /* 5b2. dentição refeita (VG.dentes.gera: as opções da dentesGerador, a gengiva e a cor), antes de mexer nos nós (5c) e de pôr as formas (6) */
  if(VG.dentes && VG.dentes.gera) root.userData.dentesRefeitos = refazDentes(root, cs, VG.dentes.gera, M);
  /* 5c. arcada mais à frente (VG.dentes: frente, m na cabeça de referência, vezes s; largo, fração a mais na largura; baixo, a fração
     disso na arcada de baixo): dentes e gengiva de cima avançam juntos (e os de baixo, pela fração), no espaço da malha do corpo; o
     fundo da boca (7) vai junto. Antes da 6: os de baixo descem com a mandíbula a partir do lugar novo */
  const DF = (VG.dentes && VG.dentes.frente || 0)*s, DL = VG.dentes && VG.dentes.largo || 0, DB = VG.dentes && VG.dentes.baixo != null ? VG.dentes.baixo : 1;
  if(DF || DL){ const sk0 = cs[0].skeleton, desl0 = new THREE.Matrix4().copy(cs[0].bindMatrix).invert(); root.updateMatrixWorld(true); const mov = [];
    root.traverse(o => { if(!o.isMesh || !/^dentes_(cima|baixo)/.test(o.name)) return; let b = o.parent; while(b && !b.isBone) b = b.parent; const ib = b ? sk0.bones.indexOf(b) : -1; if(ib >= 0) mov.push([o, b, ib]); });
    for(const [o, b, ib] of mov){ const Tp = new THREE.Matrix4().copy(b.matrixWorld).multiply(sk0.boneInverses[ib]).invert().premultiply(desl0).multiply(o.parent.matrixWorld);
      /* no quadro do corpo: escala em x em volta do meio da boca e avança em z; de volta ao quadro do pai */
      const f = /^dentes_baixo/.test(o.name) ? DB : 1; if(!f) continue;
      const C = new THREE.Matrix4().makeTranslation(-M.x*DL*f, 0, DF*f).multiply(new THREE.Matrix4().makeScale(1 + DL*f, 1, 1));
      o.updateMatrix(); new THREE.Matrix4().copy(Tp).invert().multiply(C).multiply(Tp).multiply(o.matrix).decompose(o.position, o.quaternion, o.scale); o.updateMatrixWorld(true); }
    root.userData.dentesFrente = { frente:+(DF*root.scale.x*1000).toFixed(2), largo:DL, baixo:DB }; }
  /* 6. dentes de baixo e gengiva (inteiros), barba e bigode (o peso da pele mais perto): presos ao osso da cabeça; a conta é feita no
     espaço da malha do corpo na pose de ligação (osso na pose de ligação = inverso da matriz inversa dele no esqueleto do corpo) */
  const sk = cs[0].skeleton; root.updateMatrixWorld(true);
  const grade = new Map(), G = 0.018*s, gk = (x, y, z) => (x + 512)*1048576 + (y + 512)*1024 + z + 512;   /* células do tamanho do raio de busca: basta olhar as 27 em volta */
  for(let i = 0; i < nos.length; i++){ const n = nos[i], k = gk(Math.floor(n.x/G), Math.floor(n.y/G), Math.floor(n.z/G)); let l = grade.get(k); if(!l) grade.set(k, l = []); l.push(i); }
  /* soCima: o bigode fica sobre o lábio de cima e segue só a pele do lado de cima (senão a franja dele, encostada no lábio de baixo, rasgava) */
  const R3 = 0.075*s + 0.02;
  let bocaPerto = 0, noPerto = -1;   /* (o _boca e o nó da pele mais perto na última consulta) */
  const pesoPele = (pt, soCima) => { bocaPerto = 0; noPerto = -1; if(Math.abs(pt.x - M.x) > R3 || Math.abs(pt.y - M.y) > R3 || Math.abs(pt.z - M.z) > R3) return pesoPos(pt); let dm = (0.018*s)**2, w = -1; const cx = Math.floor(pt.x/G), cy = Math.floor(pt.y/G), cz = Math.floor(pt.z/G);
    for(let a = -1; a <= 1; a++) for(let b = -1; b <= 1; b++) for(let e = -1; e <= 1; e++){ const l = grade.get(gk(cx + a, cy + b, cz + e)); if(l) for(const i of l){ if(soCima && !(dU[i] < dL[i])) continue; const d = nos[i].distanceToSquared(pt); if(d < dm){ dm = d; w = W[i]; bocaPerto = BO[i]; noPerto = i; } } }
    return w < 0 ? pesoPos(pt) : w; };
  /* o nó do lábio de baixo mais perto (fios da barba entre os lábios: no 'morde' o lábio de baixo passa por trás deles e eles vão junto) */
  const pertoBaixo = pt => { let dm = (0.018*s)**2, j = -1; const cx = Math.floor(pt.x/G), cy = Math.floor(pt.y/G), cz = Math.floor(pt.z/G);
    for(let a = -1; a <= 1; a++) for(let b = -1; b <= 1; b++) for(let e = -1; e <= 1; e++){ const l = grade.get(gk(cx + a, cy + b, cz + e)); if(l) for(const i of l){ if(!(dL[i] < dU[i])) continue; const d = nos[i].distanceToSquared(pt); if(d < dm){ dm = d; j = i; } } }
    return j; };
  const extras = []; root.traverse(o => { if(o.isMesh && !o.isSkinnedMesh && /^(dentes_baixo|barba|bigode)/.test(o.name)) extras.push(o); });
  const desliga = new THREE.Matrix4().copy(cs[0].bindMatrix).invert();
  for(const o of extras){ let b = o.parent; while(b && !b.isBone) b = b.parent; const ib = b ? sk.bones.indexOf(b) : -1; if(ib < 0) continue;
    /* como o three desenha a pele presa só ao osso b (modo 'attached'): mundo = (osso.matrixWorld·inversa do osso)·bindMatrix·v; daí o v da pele que cai no mesmo ponto do dente */
    const T = new THREE.Matrix4().copy(b.matrixWorld).multiply(sk.boneInverses[ib]).invert().premultiply(desliga).multiply(o.matrixWorld), Tl = new THREE.Matrix3().setFromMatrix4(new THREE.Matrix4().copy(T).invert());
    const g = o.geometry, P = g.attributes.position, A = new Float32Array(P.count*3), inteiro = /^dentes/.test(o.name), bigode = /^bigode/.test(o.name);
    /* barba ou bigode que entra entre os lábios (a pele mais perto é o lado de dentro da boca): com a boca aberta aparecia como lascas
       brancas no vão; o _ao dele (que escurece o fio no sombreador do cabelo) vai a quase zero, como o resto do lado de dentro */
    const AO = !inteiro && g.attributes._ao; let escureceu = false; const AV = inteiro ? [] : FALA_VIS.map(() => new Float32Array(P.count*3));   /* (barba e bigode: as formas da articulação da pele mais perto) */
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i).applyMatrix4(T); const w = inteiro ? 1 : pesoPele(p, bigode);
      if(AO && bocaPerto > 0.15){ AO.setX(i, AO.getX(i)*(1 - 0.92*ss(0.15, 0.5, bocaPerto))); escureceu = true; }
      if(!inteiro && noPerto >= 0){ const jb = bocaPerto > 0.15 && !bigode ? pertoBaixo(p) : -1; AV.forEach((B, v) => { d3.fromArray(VIS.d[v], (v === 3 && jb >= 0 ? jb : noPerto)*3).applyMatrix3(Tl).toArray(B, i*3); }); }
      if(w < 1e-4) continue; giro(p, w, d3).applyMatrix3(Tl); A[i*3] = d3.x; A[i*3 + 1] = d3.y; A[i*3 + 2] = d3.z; }
    if(escureceu) AO.needsUpdate = true;
    const at = new THREE.Float32BufferAttribute(A, 3); at.name = 'fala';
    if(!g.morphAttributes.position){ g.morphAttributes.position = [at]; g.morphTargetsRelative = true; AV.forEach((B, v) => { const a = new THREE.Float32BufferAttribute(B, 3); a.name = 'fala_' + FALA_VIS[v]; g.morphAttributes.position.push(a); }); o.updateMorphTargets(); }
    else { if(!g.morphTargetsRelative) continue; g.morphAttributes.position.push(at); o.morphTargetDictionary.fala = g.morphAttributes.position.length - 1; o.morphTargetInfluences.push(0); AV.forEach((B, v) => poeForma(o, g, 'fala_' + FALA_VIS[v], B)); } }
  /* 6b. dentição nova (cor nos vértices): a sombra de dentro da boca para a fala, atributo _sombra (0..1) que multiplica a luz do dente
     quando os de cima aparecem falando sem sorrir (sombraDentes, na carga). Iluminados como no sorriso, apareciam brancos demais pelo
     vão estreito, e os dos lados, até o canto, viravam lascas claras: escurece para os cantos (o corredor da bochecha), na parte alta
     (sob o lábio de cima) e um pouco no todo */
  root.traverse(o => { if(!o.isMesh || !/^dentes_(cima|baixo)$/.test(o.name) || !o.geometry.attributes.color || o.geometry.attributes._sombra) return;
    let b = o.parent; while(b && !b.isBone) b = b.parent; const ib = b ? sk.bones.indexOf(b) : -1; if(ib < 0) return;
    const T = new THREE.Matrix4().copy(b.matrixWorld).multiply(sk.boneInverses[ib]).invert().premultiply(desliga).multiply(o.matrixWorld), P = o.geometry.attributes.position, S = new Float32Array(P.count);
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i).applyMatrix4(T); const X = Math.abs(p.x - M.x)/s, Y = (p.y - M.y)/s;
      S[i] = DENTE_FALA[0]*(1 - DENTE_FALA[1]*ss(0.009, 0.024, X))*(1 - DENTE_FALA[2]*ss(-0.0005, 0.004, Y)); }
    o.geometry.setAttribute('_sombra', new THREE.BufferAttribute(S, 1)); });
  /* o material 'boca' do gerador (parede de dentro, vermelho escuro) brilhava refletindo o céu e virava lilás claro: fosco e sem reflexo */
  root.traverse(o => { if(o.isMesh && o.material && o.material.name === 'boca'){ o.material.roughness = 0.9; o.material.envMapIntensity = 0.15; if(o.material.metalness) o.material.metalness = 0; } });
  /* 7. fundo da boca: a cavidade do MakeHuman não fecha atrás (pela boca aberta via-se a pele de dentro da cabeça, clara); um
     elipsoide escuro, sem luz, preso à cabeça atrás dos dentes, tampa a vista; só aparece com a boca aberta (como os dentes) */
  { const cab = sk.bones.find(b => /^cabeca$/.test(b.name)); if(cab){ const ib = sk.bones.indexOf(cab), K = new THREE.Matrix4().copy(cab.matrixWorld).multiply(sk.boneInverses[ib]).invert().premultiply(desliga).multiply(cab.matrixWorld);
    const gF = new THREE.SphereGeometry(1, 16, 10), cF = new Float32Array(gF.attributes.position.count*3), c1 = new THREE.Color(VG.fundo ? VG.fundo[0] : 0x1a0708), c2 = new THREE.Color(VG.fundo ? VG.fundo[1] : 0x4a1a1e), cc = new THREE.Color();   /* em cima quase preto, embaixo a língua na sombra */
    for(let i = 0; i < cF.length/3; i++){ cc.copy(c1).lerp(c2, ss(0.1, -0.6, gF.attributes.position.getY(i))).toArray(cF, i*3); } gF.setAttribute('color', new THREE.BufferAttribute(cF, 3));
    const fundo = new THREE.Mesh(gF, new THREE.MeshBasicMaterial({ vertexColors:true })); fundo.name = 'dentes_fundo'; fundo.castShadow = fundo.receiveShadow = false; fundo.userData.noPick = true;
    K.invert().multiply(new THREE.Matrix4().compose(new V(0, M.y - 0.004*s, M.z - 0.05*s + DF), new THREE.Quaternion(), new V(0.026*s, 0.02*s, 0.022*s))).decompose(fundo.position, fundo.quaternion, fundo.scale); cab.add(fundo); } }
  root.userData.fala = { boca:M.toArray().map(v => +v.toFixed(4)), escala:+s.toFixed(3), pivo:piv.toArray().map(v => +v.toFixed(4)), nos:nos.length, mexe:nv };
  BOCA_NOS.set(root, { cs, mapa, nos, dU, dL, M, s, RIG });   /* (para o sorriso marcado: formasSorriso) */
  return performance.now() - t0; }
/* forma 'sobrancelha' (feita na carga, como a 'fala'; o jogo a abre na conversa: conversa(), abaixo): a pele da sobrancelha sobe
   ~3 mm com a forma inteira, deslizando sobre a testa (na direção da superfície, sem sair dela); a testa acima acompanha menos, a
   pálpebra não mexe (os cílios não têm a forma) e as têmporas também não. As regiões vêm do _REF, o mesmo quadro em que a pele
   (pessoa.js) pinta a sobrancelha: a pintura vai junto com a pele. Devolve os ms gastos (ou null sem _ref). */
const SOB_ALTA = 0.004;                                                                     /* quanto a sobrancelha sobe com a forma inteira (no quadro de referência, ~m) */
function formaSobrancelha(root, ex){ const t0 = performance.now(), ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); };
  const cs = []; root.traverse(o => { if(o.isSkinnedMesh && o.morphTargetDictionary && o.geometry.attributes._ref && o.geometry.morphTargetsRelative) cs.push(o); }); if(!cs.length) return null;
  const sobe = (ex.sobrancelha && ex.sobrancelha[2]) || 0, yb = 1.6428 + sobe + 0.0045;   /* meio da faixa da sobrancelha (pessoa.js: sbB + metade de sbH) */
  const peso = (x, y, z) => { const ax = Math.abs(x); if(z < 0.07 || ax > 0.085 || y < yb - 0.011 || y > yb + 0.08) return 0;
    return ss(yb - 0.0105, yb - 0.003, y)*(1 - 0.6*ss(yb + 0.006, yb + 0.04, y))*(1 - ss(yb + 0.05, yb + 0.078, y))
      *(1 - ss(0.058, 0.08, ax))*(0.8 + 0.2*ss(0.004, 0.02, ax))*ss(0.075, 0.1, z); };
  /* escala da malha em relação ao _ref, perto das sobrancelhas */
  let s = 1; { let a = 0, b = 0; const cp = new THREE.Vector3(), cr = new THREE.Vector3(), L = []; const p = new THREE.Vector3(), r = new THREE.Vector3();
    for(const o of cs){ const P = o.geometry.attributes.position, R = o.geometry.attributes._ref; for(let i = 0; i < P.count; i++){ r.fromBufferAttribute(R, i); if(peso(r.x, r.y, r.z) <= 0) continue; p.fromBufferAttribute(P, i); L.push(p.clone(), r.clone()); cp.add(p); cr.add(r); } }
    if(L.length > 40){ cp.divideScalar(L.length/2); cr.divideScalar(L.length/2); for(let j = 0; j < L.length; j += 2){ a += L[j].sub(cp).lengthSq(); b += L[j + 1].sub(cr).lengthSq(); } s = lim(Math.sqrt(a/b), 0.6, 1.4); } else return null; }
  const n = new THREE.Vector3(), d = new THREE.Vector3(); let nv = 0;
  for(const o of cs){ const g = o.geometry, P = g.attributes.position, R = g.attributes._ref, N = g.attributes.normal, A = new Float32Array(P.count*3);
    for(let i = 0; i < P.count; i++){ const w = peso(R.getX(i), R.getY(i), R.getZ(i)); if(w < 1e-4) continue;
      d.set(0, 1, 0); if(N){ n.fromBufferAttribute(N, i).normalize(); d.addScaledVector(n, -n.y); if(d.lengthSq() < 0.25) d.set(0, 1, 0); else d.normalize(); }   /* para cima, rente à pele */
      d.multiplyScalar(SOB_ALTA*s*w); A[i*3] = d.x; A[i*3 + 1] = d.y; A[i*3 + 2] = d.z; nv++; }
    const at = new THREE.Float32BufferAttribute(A, 3); at.name = 'sobrancelha'; g.morphAttributes.position.push(at);
    o.morphTargetDictionary.sobrancelha = g.morphAttributes.position.length - 1; o.morphTargetInfluences.push(0); }
  root.userData.sobrancelha = { yb:+yb.toFixed(4), escala:+s.toFixed(3), mexe:nv };
  return performance.now() - t0; }
/* formas da emoção (feitas na carga, como a 'sobrancelha', no mesmo quadro _REF e na mesma escala; o jogo as abre pelo tom da frase:
   emocao(), abaixo): 'sobrancelha_meio': só o lado de dentro das sobrancelhas sobe (~3,5 mm) e chega um pouco para o meio (~0,6 mm),
   a ponta de fora fica: a sobrancelha oblíqua da ternura e da preocupação; 'bochecha': a maçã do rosto sobe ~1,6 mm e vem ~0,5 mm
   à frente, levando a pálpebra de baixo (até a borda dela; a de cima e o olho não mexem): os olhos que se apertam com o sorriso.
   Devolve os ms gastos (ou null sem a 'sobrancelha', de onde vêm a faixa e a escala). */
const EMO_MEIO = 0.0035, EMO_BOCH = 0.0016, EMO_PALP = 1.6185;   /* (EMO_PALP: a borda da pálpebra de baixo no _REF: onde a forma 'piscar' fecha o olho, ~1,619) */
function formasEmocao(root, ex){ const t0 = performance.now(), ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); }, S = root.userData.sobrancelha;
  if(!S) return null; const yb = S.yb, s = S.escala;
  const cs = []; root.traverse(o => { if(o.isSkinnedMesh && o.morphTargetDictionary && o.geometry.attributes._ref && o.geometry.morphTargetsRelative) cs.push(o); }); if(!cs.length) return null;
  const pesoMeio = (x, y, z) => { const ax = Math.abs(x); if(z < 0.07 || ax > 0.05 || y < yb - 0.011 || y > yb + 0.08) return 0;
    return ss(yb - 0.0105, yb - 0.003, y)*(1 - 0.6*ss(yb + 0.006, yb + 0.04, y))*(1 - ss(yb + 0.05, yb + 0.078, y))*(1 - ss(0.014, 0.042, ax))*ss(0.075, 0.1, z); };
  const pesoBoch = (x, y, z) => { const ax = Math.abs(x); if(z < 0.08) return 0; const e = Math.hypot((ax - 0.037)/0.026, (y - 1.598)/0.02); if(e >= 1) return 0;
    return (1 - ss(0.45, 1, e))*(1 - ss(EMO_PALP - 0.0025, EMO_PALP + 0.0004, y)); };
  const n = new THREE.Vector3(), d = new THREE.Vector3(), cima = (N, i) => { d.set(0, 1, 0); if(N){ n.fromBufferAttribute(N, i).normalize(); d.addScaledVector(n, -n.y); if(d.lengthSq() < 0.25) d.set(0, 1, 0); else d.normalize(); } return d; };
  let nm = 0, nb = 0;
  for(const o of cs){ const g = o.geometry, P = g.attributes.position, R = g.attributes._ref, N = g.attributes.normal, A = new Float32Array(P.count*3), B = new Float32Array(P.count*3);
    for(let i = 0; i < P.count; i++){ const x = R.getX(i), y = R.getY(i), z = R.getZ(i);
      const wm = pesoMeio(x, y, z); if(wm > 1e-4){ cima(N, i).multiplyScalar(EMO_MEIO*s*wm); A[i*3] = d.x - Math.sign(x)*0.0006*s*wm*ss(0.003, 0.012, Math.abs(x)); A[i*3 + 1] = d.y; A[i*3 + 2] = d.z; nm++; }
      const wb = pesoBoch(x, y, z); if(wb > 1e-4){ cima(N, i).multiplyScalar(EMO_BOCH*s*wb); if(N) d.addScaledVector(n, 0.0005*s*wb); B[i*3] = d.x; B[i*3 + 1] = d.y; B[i*3 + 2] = d.z; nb++; } }
    for(const [nome, X] of [['sobrancelha_meio', A], ['bochecha', B]]){ const at = new THREE.Float32BufferAttribute(X, 3); at.name = nome; g.morphAttributes.position.push(at);
      o.morphTargetDictionary[nome] = g.morphAttributes.position.length - 1; o.morphTargetInfluences.push(0); } }
  root.userData.emocao = { meio:nm, bochecha:nb };
  return performance.now() - t0; }
/* ---------- rosto mais marcado, por pessoa (ROSTO_FORTE[nome]: perfis medidos à mão, configurarRostos; as outras mulheres do elenco entram na carga por bocaMulher, só a boca) ----------
   sorriso: em vez da forma 'sorriso' do GLB (que abre os lábios desde o começo e, na referência, ia só a 72%: sorriso_max), duas formas
   feitas aqui na carga, sobre os mesmos nós da malha soldada da formaFala (BOCA_NOS) e, para a maçã do rosto e a pálpebra de baixo,
   no quadro _REF (como a 'bochecha' da emoção):
   - 'sorriso_f' (o sorriso de boca fechada, inteiro na metade da curva; medido na referência, no mundo): cantos ~6 mm para cima, ~4,5 mm
     para trás e ~4 mm para fora, lábios esticados para os lados e mais finos (a borda de cada um vem para a risca, rentes aos dentes),
     a bochecha sobe (~3 mm na maçã do rosto), a pele de fora do sulco nasolabial sobe ~4 mm e vem ~2 mm à frente e a linha dele afunda
     um pouco (o sulco marcado), a pálpebra de baixo sobe um pouco e o 'piscar_meio' aperta os olhos (olhoS, abaixo);
   - 'sorriso_a' (só no fim da curva, por cima da 'sorriso_f'): o lábio de cima sobe ~5 mm no meio (mostra a fileira de cima até a
     gengiva) e o de baixo desce ~2,5 mm e estica (os de baixo quase não aparecem); cantos (~7 mm para cima), bochecha e sulco um pouco
     mais. As duas somem antes dos cantos da boca (o canto fica fechado: aberto, deixava ver o lado de dentro da bochecha).
   As duas levam a mudança das normais (morphAttributes.normal; as outras formas vão com zero): sem isso a luz não via a bochecha
   subir nem o sulco. Devolve os ms gastos (ou null sem a formaFala). */
const ROSTO_FORTE = {};   /* nome do personagem → perfil (configurarRostos({ perfis })); as mulheres sem perfil próprio ganham um na carga
   (bocaMulher), a partir do perfil de referência, quando ele foi configurado */
/* modelaLabios(root, LB): o volume dos lábios da pessoa (só quem tem 'labios' em ROSTO_FORTE), mudando a pose de repouso na carga,
   antes da formaFala (as formas da boca, os marcos e o sorriso saem já da boca nova; o centro da boca e a escala, de onde as caixas
   dos marcos partem, saem do repouso do GLB, guardado em geometry.userData.pos0, e os marcos caem nos mesmos vértices). Tudo no
   espaço do modelo da própria pessoa (no _ref, a cabeça de referência, o lábio da referência anda de 1 a 3 mm de um vértice para o outro,
   e os sinos e o contorno ondulavam). LB.forma.cima afina o lábio de cima: comprime na vertical pelo estômio (est: [y no meio, quanto
   sobe até o canto, x do canto], o estômio indo como t²), por k até 'alto' mm acima dele, e a diferença some em 'fim' mm no filtro,
   antes do nariz; 'lado' [mm] tira o efeito nos cantos. LB.forma.baixo faz o mesmo no de baixo, para baixo do estômio (o lábio mais
   baixo e menos cheio). As outras partes são sinos ([x, y] em m, raios em mm; com x ≠ 0 vale nos dois lados, espelhado) que levam os
   vértices de [x, y, z] mm, e um terceiro [z0, z1] (mm) opcional: só a pele mais à frente que z1, sumindo até z0 (não o lado de dentro
   do lábio, que fica junto dos dentes): o tubérculo, o recuo do de cima (a frente dele, para o perfil), os lobos do lábio de baixo (para trás), o sulco do
   queixo (para a frente) e os cantos (para dentro e para trás: o modíolo). Os vértices repetidos na costura das partes do corpo estão no mesmo lugar e vão
   juntos (a malha não abre). As normais: a mudança da normal de cada nó (soldado entre as partes, pela média das faces pela área)
   somada à normal do GLB. O repouso novo fica no atributo _lb (o pessoa.js desenha o contorno nele). Devolve { mm, n, ms } */
function modelaLabios(root, LB){ const t0 = performance.now(), F = LB.forma, malhas = [], J = LB.janela || [1.525, 1.595, 0.045, 0.12];   /* janela: [y0, y1, |x|, z] da região mexida (a da referência; nas outras, a delas) */
  root.traverse(o => { if(o.isMesh && o.geometry && o.geometry.attributes._ref && o.geometry.index) malhas.push(o); });
  const { cima, baixo, ...resto } = F, partes = Object.values(resto), ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); }, sino = (x, y, c) => { const ex = (x - c[0]/1000)/(c[2]/1000), ey = (y - c[1])/(c[3]/1000); const e = ex*ex + ey*ey; return e > 9 ? 0 : Math.exp(-e); };
  let mm = 0, n = 0; const movidas = [];
  for(const o of malhas){ const g = o.geometry, P = g.attributes.position, D = new Float32Array(P.count*3); let algum = false;
    for(let i = 0; i < P.count; i++){ const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if(Math.abs(x) > J[2] || y < J[0] || y > J[1] || z < J[3]) continue;
      let dx = 0, dy = 0, dz = 0;
      if(cima){ const [e0, e1, xc] = cima.est, ye = e0 + e1*(x/xc)**2, alto = cima.alto/1000, wx = 1 - ss(cima.lado[0]/1000, cima.lado[1]/1000, Math.abs(x));
        if(y > ye) dy += 1000*wx*(cima.k - 1)*(y < ye + alto ? y - ye : alto*(1 - ss(ye + alto, ye + alto + cima.fim/1000, y))); }
      if(baixo){ const [e0, e1, xc] = baixo.est, dd = e0 + e1*(x/xc)**2 - y, alto = baixo.alto/1000, wx = 1 - ss(baixo.lado[0]/1000, baixo.lado[1]/1000, Math.abs(x));
        if(dd > 0) dy -= 1000*wx*(baixo.k - 1)*(dd < alto ? dd : alto*(1 - ss(alto, alto + baixo.fim/1000, dd))); }
      for(const [c, d, zr] of partes){ const lados = c[0] ? [1, -1] : [1], wz = zr ? ss(zr[0]/1000, zr[1]/1000, z) : 1; if(!wz) continue;
        for(const sg of lados){ const w = sino(sg*x, y, c)*wz; if(!w) continue; dx += sg*d[0]*w; dy += d[1]*w; dz += d[2]*w; } }
      if(!dx && !dy && !dz) continue; D[i*3] = dx/1000; D[i*3 + 1] = dy/1000; D[i*3 + 2] = dz/1000; algum = true; n++; mm = Math.max(mm, Math.hypot(dx, dy, dz)); }
    if(algum) movidas.push([o, D]); }
  if(!movidas.length) return null;
  /* normais: nós soldados pela posição de antes, normal (soma das faces, pela área) antes e depois */
  const chave = (P, i) => Math.round(P.getX(i)*1e5) + ',' + Math.round(P.getY(i)*1e5) + ',' + Math.round(P.getZ(i)*1e5), id = new Map(), ids = [];
  for(const o of malhas){ const g = o.geometry, P = g.attributes.position, a = new Int32Array(P.count).fill(-1);
    for(let i = 0; i < P.count; i++){ const x = P.getX(i), y = P.getY(i); if(Math.abs(x) > J[2] + 0.005 || y < J[0] - 0.01 || y > J[1] + 0.01) continue; const k = chave(P, i); if(!id.has(k)) id.set(k, id.size); a[i] = id.get(k); } ids.push(a); }
  const N0 = new Float64Array(id.size*3), N1 = new Float64Array(id.size*3), V = THREE.Vector3, a = new V(), b = new V(), c = new V(), e1 = new V(), e2 = new V();
  const soma = (NN, desl) => malhas.forEach((o, mi) => { const g = o.geometry, P = g.attributes.position, I = g.index.array, A = ids[mi], D = desl && (movidas.find(m => m[0] === o) || [])[1];
    const pt = (v, i) => { v.fromBufferAttribute(P, i); if(D){ v.x += D[i*3]; v.y += D[i*3 + 1]; v.z += D[i*3 + 2]; } return v; };
    for(let t = 0; t < I.length; t += 3){ const i0 = I[t], i1 = I[t + 1], i2 = I[t + 2]; if(A[i0] < 0 && A[i1] < 0 && A[i2] < 0) continue;
      pt(a, i0); pt(b, i1); pt(c, i2); e1.subVectors(b, a); e2.subVectors(c, a); e1.cross(e2);
      for(const i of [i0, i1, i2]){ const j = A[i]; if(j < 0) continue; NN[j*3] += e1.x; NN[j*3 + 1] += e1.y; NN[j*3 + 2] += e1.z; } } });
  soma(N0, false); soma(N1, true);
  for(const [o, D] of movidas){ const g = o.geometry, P = g.attributes.position, N = g.attributes.normal, A = ids[malhas.indexOf(o)]; g.userData.pos0 = P.array.slice();
    for(let i = 0; i < P.count; i++){ if(D[i*3] || D[i*3 + 1] || D[i*3 + 2]) P.setXYZ(i, P.getX(i) + D[i*3], P.getY(i) + D[i*3 + 1], P.getZ(i) + D[i*3 + 2]); }
    P.needsUpdate = true; }
  /* (a normal muda também nos vizinhos de quem andou: todos os nós da região, em todas as partes) */
  malhas.forEach((o, mi) => { const N = o.geometry.attributes.normal, A = ids[mi]; if(!N) return; let mudou = false;
    for(let i = 0; i < N.count; i++){ const j = A[i]; if(j < 0) continue; const l0 = Math.hypot(N0[j*3], N0[j*3 + 1], N0[j*3 + 2]), l1 = Math.hypot(N1[j*3], N1[j*3 + 1], N1[j*3 + 2]); if(!l0 || !l1) continue;
      const dx = N1[j*3]/l1 - N0[j*3]/l0, dy = N1[j*3 + 1]/l1 - N0[j*3 + 1]/l0, dz = N1[j*3 + 2]/l1 - N0[j*3 + 2]/l0; if(Math.abs(dx) + Math.abs(dy) + Math.abs(dz) < 1e-7) continue;
      a.set(N.getX(i) + dx, N.getY(i) + dy, N.getZ(i) + dz).normalize(); N.setXYZ(i, a.x, a.y, a.z); mudou = true; }
    if(mudou) N.needsUpdate = true; });
  for(const o of malhas) o.geometry.setAttribute('_lb', new THREE.BufferAttribute(o.geometry.attributes.position.array.slice(), 3));   /* o repouso novo, onde a pele desenha o contorno */
  return { mm:+mm.toFixed(2), n, ms:+(performance.now() - t0).toFixed(1) }; }
/* medeBoca(root): os marcos simples da boca no repouso do GLB (antes da modelaLabios), no espaço do modelo, para levar a boca da referência
   a outra cabeça: M (o meio entre os lábios, como a formaFala: o de baixo é o que a 'sorriso' do gerador mais desce, o de cima logo
   acima dele), o canto [x, y, z] (onde a 'sorriso' mais mexe na altura da boca, a média dos dois lados), no perfil do meio [y, z]:
   a frente do lábio de cima (sup) e do de baixo (inf), o estômio (est), o sulco do queixo (sul) e o fundo sob o nariz (sn), e s (a
   escala da cabeça pelo _ref, como a formaFala) */
function medeBoca(root){ const V = THREE.Vector3, cs = []; root.traverse(o => { if(o.isSkinnedMesh && o.morphTargetDictionary && o.morphTargetDictionary.sorriso != null) cs.push(o); }); if(!cs.length) return null;
  const p = new V(), q = new V(), pos0 = g => g.userData.pos0 ? new THREE.BufferAttribute(g.userData.pos0, 3) : g.attributes.position;
  const dY = (g, i, k) => { const A = g.morphAttributes.position[k]; return g.morphTargetsRelative ? A.getY(i) : A.getY(i) - p.y; };
  const linha = (esc, ok = () => true) => { let m = null; for(const o of cs){ const g = o.geometry, P = pos0(g), k = o.morphTargetDictionary.sorriso;
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); if(Math.abs(p.x) > 0.003 || !ok(p)) continue; const dy = esc*dY(g, i, k);
      if(dy > 0 && (!m || dy > m.dy*1.1 || (dy > m.dy*0.9 && p.z > m.p.z))) m = { dy, p:p.clone() }; } } return m; };
  const dn = linha(-1), up = dn && linha(1, pt => pt.y > dn.p.y && pt.y < dn.p.y + 0.025 && pt.z > dn.p.z - 0.012); if(!dn || !up) return null;
  const M = up.p.clone().add(dn.p).multiplyScalar(0.5); M.x = 0;
  let s = 1; { let sr = 0, rr = 0, n = 0; const cp = new V(), cr = new V(), ac = [];
    for(const o of cs){ const g = o.geometry, P = pos0(g), R = g.attributes._ref; if(!R) continue;
      for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); if(p.distanceToSquared(M) > 0.01) continue; q.fromBufferAttribute(R, i); ac.push(p.clone(), q.clone()); cp.add(p); cr.add(q); n++; } }
    if(n > 50){ cp.divideScalar(n); cr.divideScalar(n); for(let j = 0; j < ac.length; j += 2){ const a = ac[j].sub(cp), b = ac[j + 1].sub(cr); sr += a.dot(b); rr += b.lengthSq(); } s = lim(sr/rr, 0.6, 1.4); } }
  const canto = [[0, 0, 0], [0, 0, 0]], pico = [0, 0]; for(const o of cs){ const g = o.geometry, P = pos0(g), A = g.morphAttributes.position[o.morphTargetDictionary.sorriso];
    for(let i = 0; i < P.count; i++){ p.fromBufferAttribute(P, i); if(Math.abs(p.y - M.y) > 0.004*s || Math.abs(p.x) < 0.01*s || p.z < M.z - 0.02*s) continue; q.fromBufferAttribute(A, i); if(!g.morphTargetsRelative) q.sub(p);
      const L = q.length(), l = p.x > 0 ? 0 : 1; if(L > pico[l]){ pico[l] = L; canto[l] = [Math.abs(p.x), p.y, p.z]; } } }
  /* o perfil do meio (o corte da pele no plano x = 0): o ponto mais à frente a cada 0,5 mm de altura; dele, a frente de cada lábio, o
     estômio (o fundo entre eles), o sulco do queixo e o fundo sob o nariz */
  const dy = 0.0005*s, perf = new Map(), a = new V(), b = new V(), c = new V(), e = [];
  const poe = (y, z) => { if(Math.abs(y - M.y) > 0.032*s || z < M.z - 0.02*s) return; const k = Math.round((y - M.y)/dy), z0 = perf.get(k); if(z0 == null || z > z0) perf.set(k, z); };
  for(const o of cs){ const P = pos0(o.geometry), I = o.geometry.index; if(!I) continue;
    for(let t = 0; t < I.count; t += 3){ a.fromBufferAttribute(P, I.getX(t)); b.fromBufferAttribute(P, I.getX(t + 1)); c.fromBufferAttribute(P, I.getX(t + 2));
      if(Math.min(a.x, b.x, c.x) > 0 || Math.max(a.x, b.x, c.x) < 0 || Math.abs(a.y - M.y) > 0.04) continue; e.length = 0;
      for(const [u, v] of [[a, b], [b, c], [c, a]]) if((u.x <= 0) !== (v.x <= 0)){ const f = u.x/(u.x - v.x); e.push(u.y + (v.y - u.y)*f, u.z + (v.z - u.z)*f); }
      if(e.length < 4) continue; const n = Math.max(1, Math.floor(Math.hypot(e[2] - e[0], e[3] - e[1])/(0.25*dy)));
      for(let k = 0; k <= n; k++) poe(e[0] + (e[2] - e[0])*k/n, e[1] + (e[3] - e[1])*k/n); } }
  const pico2 = (y0, y1, sg) => { let m = null; for(const [k, z] of perf){ const y = M.y + k*dy; if(y < y0 || y > y1) continue; if(!m || sg*z > sg*m[1]) m = [y, z]; } return m; };
  const inf = pico2(M.y - 0.010*s, M.y + 0.002*s, 1), sup = pico2(M.y + 0.003*s, M.y + 0.018*s, 1); if(!sup || !inf) return null;
  const est = pico2(inf[0], sup[0], -1), sul = pico2(inf[0] - 0.016*s, inf[0], -1), sn = pico2(sup[0], sup[0] + 0.014*s, -1); if(!est || !sul || !sn) return null;
  const r = v => +v.toFixed(5);
  return { M:[0, r(M.y), r(M.z)], s:r(s), canto:[r((canto[0][0] + canto[1][0])/2), r((canto[0][1] + canto[1][1])/2), r((canto[0][2] + canto[1][2])/2)], sup:sup.map(r), inf:inf.map(r), est:est.map(r), sul:sul.map(r), sn:sn.map(r), up:[r(up.p.y), r(up.p.z)], dn:[r(dn.p.y), r(dn.p.z)] }; }
/* dentesNovos(root, Mc, WM, op): a dentição nova do gerador (dentesGerador, acima: fileira contínua de dentes de cantos redondos e a
   gengiva contínua, a cor nos vértices) feita aqui na carga para quem veio com a antiga (elipsoides sem cor: o elenco gerado antes dela),
   já com as opções op (a gengiva e o degradê da referência, referencia.dentes.gera). Mc: o meio da boca do gerador no
   quadro do corpo [x, y, z] (o da formaFala mais DENTE_MC, medido em modelos do gerador que têm as duas), WM a meia largura dela. Troca
   a geometria e o material (o mesmo, com a cor dos vértices) de dentes_cima/_baixo e das gengivas; o nó passa a valer o quadro do
   corpo (a pose de ligação). Devolve o número de peças trocadas */
function dentesNovos(root, Mc, WM, op){ const cs = []; root.traverse(o => { if(o.isSkinnedMesh && o.morphTargetDictionary && o.morphTargetDictionary.sorriso != null) cs.push(o); }); if(!cs.length) return 0;
  const pecas = {}; root.traverse(o => { if(o.isMesh && /^dentes_(cima|baixo)(_gengiva)?$/.test(o.name)) pecas[o.name] = o; });
  const sk = cs[0].skeleton, desl = new THREE.Matrix4().copy(cs[0].bindMatrix).invert(); root.updateMatrixWorld(true); let n = 0;
  for(const [nome, D] of Object.entries(dentesGerador(Mc, WM, op))){ const o = pecas[nome]; if(!o) continue; let b = o.parent; while(b && !b.isBone) b = b.parent; const ib = b ? sk.bones.indexOf(b) : -1; if(ib < 0) continue;
    const g = new THREE.BufferGeometry(), P = new Float32Array(D.pos.length); for(let i = 0; i < D.pos.length; i += 3){ P[i] = D.pos[i]; P[i + 1] = D.pos[i + 2]; P[i + 2] = -D.pos[i + 1]; }   /* gerador → corpo */
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(D.cor), 3));
    g.setAttribute(D.extra[0], new THREE.BufferAttribute(new Float32Array(D.extra[1]), 1)); g.setIndex(D.idx); g.computeVertexNormals();
    /* o nó no quadro do corpo: a matriz local = (do pai para o corpo)⁻¹ */
    const Tp = new THREE.Matrix4().copy(b.matrixWorld).multiply(sk.boneInverses[ib]).invert().premultiply(desl).multiply(o.parent.matrixWorld);
    Tp.invert().decompose(o.position, o.quaternion, o.scale); o.updateMatrixWorld(true);
    const m0 = [].concat(o.material)[0], m = m0.clone(); m.vertexColors = true; m.color.set(0xffffff); m.roughness = /gengiva/.test(o.name) ? 0.32 : 0.25; m.metalness = 0; m.map = null;
    o.geometry.dispose(); o.geometry = g; o.material = m; n++; }
  return n; }
/* bocaMulher(nome, ex, root, k): a boca de referência (CFG_ROSTO.referencia) levada a outra mulher do elenco (perfil 'mulher' sem
   ROSTO_FORTE próprio): o sorriso em dois níveis, os marcos, as vogais, a fala sorrindo, a sombra dos dentes e da gengiva, a cor e o
   volume dos lábios e os dentes perto do lábio. Nada da referência vai em coordenada da referência: o que está no modelo dela (labios) passa
   pelos marcos simples da boca (medeBoca) dela (BOCA_REF, medidos no GLB dela) e da pessoa, e as tabelas em mm no mundo (marcos)
   pela escala da cabeça no mundo e pela largura da boca. Fica de cada uma: a espessura dos lábios (a da malha, o rf_labio do gerador:
   o volume da referência entra sem afinar, cima.k e baixo.k = 1), a cor (a mucosa e a pele dela, pela razão com as da referência, amaciada),
   o limite do sorriso aberto (sorriso_max: abaixo do da referência, o aberto abre menos) e, nas mais velhas (idade), menos gengiva e um
   sorriso mais contido. Quem veio com a dentição antiga ganha a nova (dentesNovos). Sem os marcos simples, null (fica na fórmula de
   antes). Devolve o perfil, no formato de ROSTO_FORTE[nome] (sem olhos) */
/* BOCA_REF: a medeBoca no GLB da referência (m, no modelo dela), a escala da raiz (k), o sorriso_max e a razão mucosa ÷ pele (linear) */
let BOCA_REF = null;   /* configurarRostos({ bocaRef }): a medeBoca no modelo de referência (ver rosto_referencia.js) */
/* DENTE_MC: o meio da boca do gerador (de onde a dentição sai) em relação ao estômio do perfil [y, z], vezes s: medido em modelos do gerador e na
   uma personagem (a dentição do GLB delas e a refeita aqui coincidem a 0,003 mm, com esse meio a 0,1 mm); a meia largura do gerador, 3 cm
   (o máximo dele: as duas o têm). DENTE_FRENTE: o avanço da arcada por pessoa, quando a medida pediu outro que o da referência (numa pessoa: o lábio de baixo dela, esticado no sorriso aberto, é fino, e a gengiva de baixo furava a pele; a arcada de baixo recua) */
const DENTE_MC = [0.00008, -0.00057, 0.03], DENTE_FRENTE = {};   /* configurarRostos({ dentesFrente:{ nome:{ baixo, frente, largo } } }) */
function bocaMulher(nome, ex, root, k){ const B = medeBoca(root), R = BOCA_REF, I = CFG_ROSTO.referencia; if(!B || !R || !I) return null;
  const ks = B.s/R.s, kw = ks*k/R.k, kx = B.canto[0]/R.canto[0], kxw = kx*k/R.k, copia = T => JSON.parse(JSON.stringify(T)), ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); };
  /* altura: por trechos entre os marcos do perfil (sulco, lábio de baixo, estômio, lábio de cima, sob o nariz), da referência para a pessoa */
  const AY = ['sul', 'inf', 'est', 'sup', 'sn'], ya = AY.map(c => R[c][0]), yb = AY.map(c => B[c][0]);
  const Y = y => { if(y <= ya[0]) return yb[0] + (y - ya[0])*ks; for(let i = 0; i < 4; i++) if(y <= ya[i + 1]) return yb[i] + (y - ya[i])*(yb[i + 1] - yb[i])/(ya[i + 1] - ya[i]); return yb[4] + (y - ya[4])*ks; };
  const dzC = (B.sup[1] - B.M[2]) - (R.sup[1] - R.M[2])*ks, dzB = (B.inf[1] - B.M[2]) - (R.inf[1] - R.M[2])*ks, Z = (z, dz) => B.M[2] + (z - R.M[2])*ks + dz;   /* a frente: pelo lábio de cima ou de baixo */
  /* o contorno da referência está no repouso dela depois da forma (os lábios afinados por cima.k e baixo.k): volta ao de antes, que a outra
     (sem afinar) tem; ye: a altura do estômio de cada forma */
  const L = I.labios, F = L.forma, xr = L.canto[0];
  const antes = (x, y) => { const c = F.cima, b = F.baixo, xa = Math.abs(x);
    const yc = c.est[0] + c.est[1]*(xa/c.est[2])**2, wc = 1 - ss(c.lado[0]/1000, c.lado[1]/1000, xa); if(y > yc) return yc + (y - yc)/(1 + wc*(c.k - 1));
    const yd = b.est[0] + b.est[1]*(xa/b.est[2])**2, wd = 1 - ss(b.lado[0]/1000, b.lado[1]/1000, xa); if(y < yd) return yd - (yd - y)/(1 + wd*(b.k - 1)); return y; };
  const yA = (x, y) => Y(antes(x, y));
  const lb = copia(L), r5 = v => +v.toFixed(5);
  lb.canto = [r5(xr*kx), r5(yA(xr, L.canto[1]))]; lb.estomio = [r5(yA(0, L.estomio[0])), L.estomio[1]]; lb.pico = [r5(L.pico[0]*kx), r5(yA(L.pico[0], L.pico[1]))]; lb.arco = r5(yA(0, L.arco));
  lb.baixo = [r5(yA(0, L.baixo[0])), L.baixo[1], L.baixo[2]]; lb.zMin = r5(Z(L.zMin, 0)); lb.vMacio = r5(L.vMacio*ks); lb.borda = L.borda.map(v => r5(v*ks));
  lb.janela = [r5(Y(1.525)), r5(Y(1.595)), r5(0.045*kx), r5(Z(0.12, 0))];
  /* o volume: sem afinar (k = 1: a espessura é a da malha dela); os sinos vão pelos marcos (x pela largura, y pelos trechos, raios e
     deslocamentos pela cabeça); as faixas de z (mm), pela frente do lábio de cima (o recuo) ou do de baixo (os lobos) */
  /* nas mais velhas (idade), o lábio menos projetado: o tubérculo e os lobos (o volume que a referência ganha) vão a 1 − 0,4·velha */
  const velha = ss(0.35, 0.8, ex.idade || 0), vol = 1 - 0.4*velha;
  const sino = ([c, d, zr], dz, v0 = 1) => [[r5(c[0]*kx), r5(Y(c[1])), +(c[2]*kx).toFixed(2), +(c[3]*ks).toFixed(2)], d.map(v => +(v*ks*v0).toFixed(3)), ...(zr ? [zr.map(v => +(1000*Z(v/1000, dz)).toFixed(2))] : [])];
  lb.forma = { tuberculo:sino(F.tuberculo, 0, vol), lobos:sino(F.lobos, dzB, vol), sulco:sino(F.sulco), recuo:sino(F.recuo, dzC), cantos:sino(F.cantos) };
  /* a cor: o lábio é a pele vezes corCima (o de cima) e corBaixo (o de baixo); vão pela razão mucosa ÷ pele dela sobre a da referência (raiz:
     amaciada; limitada a 0,75..1,3) */
  const cor = n => { let c = null; root.traverse(o => { if(!c && o.isMesh) for(const m of [].concat(o.material)) if(m && m.name === n && m.color) c = m.color; }); return c; };
  const muc = cor('mucosa'), pele = ex.pele_npc || ex.pele ? new THREE.Color(ex.pele_npc || ex.pele) : cor('pele');
  if(muc && pele){ const f = ['r', 'g', 'b'].map((c, i) => lim(Math.sqrt((muc[c]/max(pele[c], 1e-3))/R.razao[i]), 0.75, 1.3)); lb.corCima = L.corCima.map((v, i) => r5(v*f[i])); lb.corBaixo = [0.93, 0.68, 0.77].map((v, i) => r5(v*f[i])); }
  /* sorriso: o aberto pelo sorriso_max dela (o da referência, 0,72, é o inteiro); as mais velhas, menos (e o lábio de cima sobe menos: menos gengiva) */
  const abre = lim((ex.sorriso_max || 1)/R.sm, 0.45, 1)*(1 - 0.3*velha), gen = 1 - 0.5*velha;
  const MC = copia(I.marcos), esc = v => [+(v[0]*kxw).toFixed(2), +(v[1]*kw).toFixed(2), +(v[2]*kw).toFixed(2)];
  for(const [p, T] of Object.entries(MC.poses)) for(const ch of Object.keys(T)){ T[ch] = esc(T[ch]); if(p === 'sorriso_a'){ T[ch] = T[ch].map(v => +(v*abre).toFixed(2)); if(/sup/.test(ch)) T[ch][1] = +(T[ch][1]*gen).toFixed(2); } }
  for(const c of Object.keys(MC.raio)) MC.raio[c] = +(MC.raio[c]*kw).toFixed(2);
  MC.falaSorriso = { dentro:[+(MC.falaSorriso.dentro[0]*kw).toFixed(2), MC.falaSorriso.dentro[1]], fora:[+(MC.falaSorriso.fora[0]*kw).toFixed(2), MC.falaSorriso.fora[1]] };
  MC.limites.recuoCanto = +(MC.limites.recuoCanto*kw).toFixed(2); MC.limites.vaoMax = +(MC.limites.vaoMax*kw*abre).toFixed(2);
  const SR = copia(I.sorriso); SR.a.cima *= abre*gen; SR.a.baixo *= abre; SR.olho = SR.olho.map(v => v*(1 - 0.3*velha));
  /* dentes: a dentição nova para quem não tem; a arcada de cima à frente como na referência (DENTE_FRENTE[nome]: o que a medida pediu) */
  let antigos = false; root.traverse(o => { if(o.isMesh && o.name === 'dentes_cima' && !o.geometry.attributes.color) antigos = true; });
  /* a gengiva e o degradê da referência (gera); nas mais velhas, menos gengiva à mostra: a margem mais alta na coroa e a papila mais curta */
  const G0 = I.dentes.gera, gera = { ...G0, pap:G0.pap.map(v => v*(1 - 0.3*velha)), colo:G0.colo.map(v => v + (0.82 - v)*velha) };
  const nNovos = antigos ? dentesNovos(root, [0, B.est[0] + DENTE_MC[0]*B.s, B.est[1] + DENTE_MC[1]*B.s], DENTE_MC[2], gera) : 0;
  const dentes = { ...I.dentes, ...(DENTE_FRENTE[nome] || {}), gera:nNovos ? null : gera };   /* (feita aqui, a formaFala não refaz) */
  root.userData.bocaMulher = { ks:+ks.toFixed(3), kx:+kx.toFixed(3), kw:+kw.toFixed(3), abre:+abre.toFixed(2), velha:+velha.toFixed(2), dentesNovos:nNovos, frente:dentes.frente };
  return { sorriso:SR, vogais:copia(I.vogais), dentes, marcos:MC, labios:lb }; }
const BOCA_NOS = new WeakMap();
function formasSorriso(root, SR){ const t0 = performance.now(), ss = (a, b, x) => { const u = lim((x - a)/(b - a), 0, 1); return u*u*(3 - 2*u); }, B = BOCA_NOS.get(root), S = root.userData.sobrancelha;
  if(!B) return null; const { cs, mapa, nos, dU, dL, M, s } = B, n = nos.length, V = THREE.Vector3, p = new V(), q = new V();
  /* meia largura da boca: o canto é onde a 'sorriso' do gerador mais mexe (o pico dela fica no canto), na altura da boca */
  let WM = 0, mx = 0; cs.forEach((o, c) => { const g = o.geometry, P = g.attributes.position, A = g.morphAttributes.position[o.morphTargetDictionary.sorriso], m = mapa[c];
    for(let i = 0; i < P.count; i++){ if(m[i] < 0) continue; p.fromBufferAttribute(P, i); if(Math.abs(p.y - M.y) > 0.004*s) continue; const L = q.fromBufferAttribute(A, i).length(); if(L > mx){ mx = L; WM = Math.abs(p.x); } } });
  WM = lim(WM, 0.02*s, 0.032*s); const Cz = 0.36/0.028/s;   /* Cz: a curva do rosto na boca (formasBoca): o lábio recua ~Cz·x² para os lados */
  const F = new Float32Array(n*3), A = new Float32Array(n*3);
  for(let i = 0; i < n; i++){ const P = nos[i], X = P.x, rx = Math.abs(X), sx = X < 0 ? -1 : 1, ry = P.y - M.y, rz = P.z - M.z, zf = rz + Cz*rx*rx, k = i*3;
    const fora = 1 - ss(0.055*s, 0.072*s, P.distanceTo(M)); if(fora <= 0) continue;   /* (some antes da borda dos nós) */
    const u = dU[i], l = dL[i], cima = u > 1e8 || l > 1e8 ? (ry > 0 ? 1 : 0) : ss(0.35, 0.65, l/(u + l));
    const reg = 1 - ss(0.028*s, 0.06*s, Math.hypot(rx*0.85, ry)), ci = Math.exp(-((rx - WM)**2 + ry*ry)/(0.011*s)**2)*reg, lat = reg*ss(0, WM, rx);
    const labios = (1 - ss(0.75*WM, 1.05*WM, rx))*ss(-0.007*s, -0.003*s, zf), perto = 1 - ss(0.007*s, 0.018*s, Math.abs(ry));
    const ch = Math.exp(-((rx - 0.034*s)**2/((0.013*s)**2) + (ry - 0.03*s)**2/((0.016*s)**2)));
    /* sulco nasolabial: a linha vai da asa do nariz (x ~1,9 cm, 2,6 cm acima da boca) até um pouco por fora do canto e segue abaixo dele */
    const t = ry/(0.026*s), xs = WM + 0.005*s, xf = xs + (0.019*s - xs)*lim(t, -0.5, 1), uN = rx - xf, ao = ss(-0.6, -0.1, t)*(1 - ss(0.85, 1.15, t))*ss(-0.02*s, -0.01*s, zf);
    const lado = ss(-0.001*s, 0.006*s, uN)*(1 - ss(0.018*s, 0.03*s, uN))*ao, vinco = Math.exp(-((uN/(0.0025*s))**2))*ao;
    for(const [D, K] of [[F, SR.f], [A, SR.a]]){
      let dx = sx*(K.canto[0]*ci + K.estica*lat + K.boch[0]*ch), dy = K.canto[1]*ci + K.boch[1]*ch + K.sulco[0]*lado, dz = K.canto[2]*ci + K.boch[2]*ch + K.sulco[1]*lado - K.sulco[2]*vinco;
      if(D === F){ dy -= K.fino*ry*perto*labios; dz -= K.achata*perto*labios; }   /* lábios mais finos (a borda de cada um vem para a risca) e rentes */
      else { const fr = ss(-0.012*s, -0.006*s, zf);   /* o lábio e o lado de dentro dele, não a parede do fundo */
        dy += K.cima*cima*(1 - ss(0.55*WM, 0.9*WM, rx))*(1 - ss(0.006*s, 0.02*s, ry))*fr - K.baixo*(1 - cima)*(1 - ss(0.5*WM, 0.85*WM, rx))*(1 - ss(0.01*s, 0.028*s, -ry))*fr; }
      D[k] = dx*s*fora; D[k + 1] = dy*s*fora; D[k + 2] = dz*s*fora; } }
  if(B.RIG && B.RIG.sorriso_f){ F.set(B.RIG.sorriso_f); A.set(B.RIG.sorriso_a); }   /* (com os marcos: boca, bochecha e sulco vêm das tabelas; a maçã do rosto, abaixo, continua) */
  /* maçã do rosto e pálpebra de baixo, no _REF (a região da 'bochecha', mais larga para baixo) */
  const pesoMaca = (x, y, z) => { const ax = Math.abs(x); if(z < 0.08) return 0; const e = Math.hypot((ax - 0.036)/0.028, (y - 1.597)/(y < 1.597 ? 0.026 : 0.021)); if(e >= 1) return 0;
    return (1 - ss(0.4, 1, e))*(1 - ss(EMO_PALP - 0.0025, EMO_PALP + 0.0004, y)); };
  const sR = S ? S.escala : s, nrm = new V();
  const normais = (g, D) => { const P = g.attributes.position, I = g.index, N = P.count, NB = new Float32Array(N*3), ND = new Float32Array(N*3), out = new Float32Array(N*3); if(!I) return out;
    const a = new V(), b = new V(), c = new V(), e1 = new V(), e2 = new V(), f = new V(), mexe = i => D[i*3] || D[i*3 + 1] || D[i*3 + 2];
    for(let t = 0; t < I.count; t += 3){ const i0 = I.getX(t), i1 = I.getX(t + 1), i2 = I.getX(t + 2); if(!mexe(i0) && !mexe(i1) && !mexe(i2)) continue;
      for(const [Nn, d] of [[NB, 0], [ND, 1]]){ a.fromBufferAttribute(P, i0); b.fromBufferAttribute(P, i1); c.fromBufferAttribute(P, i2);
        if(d){ a.x += D[i0*3]; a.y += D[i0*3 + 1]; a.z += D[i0*3 + 2]; b.x += D[i1*3]; b.y += D[i1*3 + 1]; b.z += D[i1*3 + 2]; c.x += D[i2*3]; c.y += D[i2*3 + 1]; c.z += D[i2*3 + 2]; }
        f.crossVectors(e1.subVectors(b, a), e2.subVectors(c, a)); for(const j of [i0, i1, i2]){ Nn[j*3] += f.x; Nn[j*3 + 1] += f.y; Nn[j*3 + 2] += f.z; } } }
    for(let i = 0; i < N; i++){ const j = i*3, lb = Math.hypot(NB[j], NB[j + 1], NB[j + 2]), ld = Math.hypot(ND[j], ND[j + 1], ND[j + 2]); if(lb < 1e-20 || ld < 1e-20) continue;
      out[j] = ND[j]/ld - NB[j]/lb; out[j + 1] = ND[j + 1]/ld - NB[j + 1]/lb; out[j + 2] = ND[j + 2]/ld - NB[j + 2]/lb; }
    return out; };
  let nv = 0; cs.forEach((o, c) => { const g = o.geometry, P = g.attributes.position, R = g.attributes._ref, Nr = g.attributes.normal, m = mapa[c], novas = {};
    for(const [nome, D, K] of [['sorriso_f', F, SR.f], ['sorriso_a', A, SR.a]]){ const X = new Float32Array(P.count*3);
      for(let i = 0; i < P.count; i++){ const j = m[i], k = i*3; if(j >= 0){ X[k] = D[j*3]; X[k + 1] = D[j*3 + 1]; X[k + 2] = D[j*3 + 2]; }
        const w = R && P.getY(i) > M.y - 0.15*s ? pesoMaca(R.getX(i), R.getY(i), R.getZ(i)) : 0; if(w > 1e-4){ nrm.set(0, 0, 1);   /* (só na cabeça: numa pessoa, um vértice da mão tem o _ref na bochecha) */ if(Nr) nrm.fromBufferAttribute(Nr, i).normalize();
          X[k + 1] += K.maca[0]*sR*w*(1 - 0.3*Math.abs(nrm.y)); X[k + 2] += K.maca[1]*sR*w; X[k] += nrm.x*K.maca[1]*sR*w; }
        if(X[k] || X[k + 1] || X[k + 2]) nv++; }
      const at = new THREE.Float32BufferAttribute(X, 3); at.name = nome; g.morphAttributes.position.push(at); o.morphTargetDictionary[nome] = g.morphAttributes.position.length - 1; o.morphTargetInfluences.push(0); novas[nome] = X; }
    /* as normais das formas: as novas mudam a luz; as outras, zero (a forma da normal tem de existir para todas) */
    const NA = g.morphAttributes.normal || []; g.morphAttributes.normal = g.morphAttributes.position.map((at, k) => NA[k] || new THREE.Float32BufferAttribute(novas[at.name] ? normais(g, novas[at.name]) : new Float32Array(P.count*3), 3)); });
  root.userData.sorrisoForte = { meia:+WM.toFixed(4), mexe:nv };
  return performance.now() - t0; }
/* ---------- configuração dos rostos (o que no jogo de origem era fixo por nome de personagem) ----------
   configurarRostos({ perfis, referencia, bocaRef, dentesFrente, manterRoupa }):
     perfis: { nome: perfil } — rosto marcado medido à mão para uma pessoa (o formato de ROSTO_REFERENCIA em rosto_referencia.js:
       olhos, narinas, sorriso, vogais, dentes, marcos, labios; todos opcionais);
     referencia + bocaRef: o perfil de referência e a medeBoca no modelo em que ele foi medido. Com os dois, toda pessoa de perfil
       'mulher' sem perfil próprio ganha na carga a boca da referência levada à malha dela (bocaMulher). Sem eles (o padrão), essas
       pessoas usam a boca do gerador, como os homens;
     dentesFrente: { nome: { baixo, frente, largo } } — o avanço da arcada por pessoa, quando a medida pediu outro;
     manterRoupa(nome, extras) → true mantém a roupa e os tênis do GLB (o padrão: o gerador já pinta a roupa); false troca pelos
       tecidos genéricos do pessoa.js.
   Chame antes de carregar as pessoas (o que já está em cache não muda). Devolve a configuração atual. */
const CFG_ROSTO = { referencia:null, manterRoupa:() => true };
export function configurarRostos(o = {}){
  if(o.perfis) Object.assign(ROSTO_FORTE, o.perfis);
  if(o.referencia !== undefined) CFG_ROSTO.referencia = o.referencia;
  if(o.bocaRef !== undefined) BOCA_REF = o.bocaRef;
  if(o.dentesFrente) Object.assign(DENTE_FRENTE, o.dentesFrente);
  if(typeof o.manterRoupa === 'function') CFG_ROSTO.manterRoupa = o.manterRoupa;
  return { perfis:Object.keys(ROSTO_FORTE), referencia:!!CFG_ROSTO.referencia, bocaRef:!!BOCA_REF, dentesFrente:{ ...DENTE_FRENTE } }; }
export function carregarPessoa(nome, ambiente = null, base = 'pessoa/'){ const scene = { environment:ambiente }; return pessoa(nome);
function pessoa(nome){ return cacheGLB[nome] || (cacheGLB[nome] = baixarPessoa(nome, base).then(buf => new Promise((ok, erro) => {
  const G = globalThis, cib = G.createImageBitmap; try{ G.createImageBitmap = undefined; }catch(e){}                 /* texturas embutidas chegam como data: */
  new GLTFLoader().parse(buf, '', gltf => { try{ G.createImageBitmap = cib; }catch(e){}
    const root = gltf.scene; let ex = {}; root.traverse(o => { if(o.userData && o.userData.perfil && !ex.perfil) ex = o.userData; });
    const F = fiosSobDemanda(nome);
    /* as mulheres do elenco sem ROSTO_FORTE próprio: a boca da referência pela malha de cada uma (bocaMulher; antes da pele, que desenha os lábios) */
    if(ex.perfil === 'mulher' && (!ROSTO_FORTE[nome] || ROSTO_FORTE[nome].mulher)) try{ const t0 = performance.now(), P = bocaMulher(nome, ex, root, ex.escala || 1.75/max(0.1, (b => b.max.y - b.min.y)(new THREE.Box3().setFromObject(root))));
      if(P){ ROSTO_FORTE[nome] = { ...P, mulher:true }; root.userData.bocaMulher.ms = +(performance.now() - t0).toFixed(1); } else delete ROSTO_FORTE[nome]; }catch(e){ delete ROSTO_FORTE[nome]; console.warn('boca da mulher:', e); }
    root.traverse(o => { if(!o.isMesh) return; o.castShadow = true; o.frustumCulled = false;
      if(/tufos|^cabelo_mecha$/.test(o.name) && o.material) o.material.name = 'cabelo_tufo'; });   /* só os tufos de cabelo rígido (as mechas do gerador se chamam cabelo_mechas e cabelo_raboN) */                  /* tufos rígidos: fora das conchas de cabelo */
    const bb = new THREE.Box3().setFromObject(root), k = ex.escala || 1.75/max(0.1, bb.max.y - bb.min.y), perfil = ex.perfil || 'homem';
    /* pele, olhos, sobrancelha e cabelo de gente (pessoa.js, extraído do motor da maquete); quem tem manterRoupa fica com a roupa do GLB */
    if(window.PESSOA) try{ window.PESSOA.realcar(root, {}, { esc:k, cab:ex.cabeca, sob:ex.sobrancelha, sobQ:ex.sobrancelha_forma, palp:ex.palpebra, palpC:ex.palpebra_curva, cilios:perfil === 'homem' ? 0.8 : 1, olhos:(ROSTO_FORTE[nome] || {}).olhos || (perfil === 'mulher' && window.PESSOA.olhosMulher ? window.PESSOA.olhosMulher(nome, ex.idade) : null),
      barba:ex.barba, maq:ex.maquiagem || 0, sardas:ex.sardas || 0, rubor:ex.rubor || 0, sobFios:ex.sob_fios || 0, relevo:ex.relevo || 0, idade:ex.idade || 0, esclera:ex.esclera || null, olhoV:ex.olho_vivo || 0, pele:ex.pele_npc || (perfil !== 'homem' && ex.pele ? ex.pele : null), labios:(ROSTO_FORTE[nome] || {}).labios || null, narinas:(ROSTO_FORTE[nome] || {}).narinas || null, raiz:perfil === 'homem' ? 0.024 : 0.009, roupa:!CFG_ROSTO.manterRoupa(nome, ex), ambiente:scene.environment }); }catch(e){ console.warn('realce da pessoa:', e); }
    /* cabelo em mechas (gerador cabelo.py): fios pintados ao longo de cada mecha (raiz escura, pontas claras e desfiadas), brilho
       em faixa ao longo dos fios (anisotropia nas tangentes), sombra de contato do atributo _ao e a casca embaixo na mesma cor */
    { let texF = null; const fios = () => texF || (texF = (() => { const W = 128, H = 512, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g2 = cv.getContext('2d');
        /* fios ao longo de v: raiz mais escura, miolo claro, pontas desfiadas em comprimentos diferentes; cada fio com tom próprio */
        const gr = g2.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#5a5a5a'); gr.addColorStop(0.16, '#c8c8c8'); gr.addColorStop(0.55, '#f2f2f2'); gr.addColorStop(1, '#ffffff'); g2.fillStyle = gr; g2.fillRect(0, 0, W, H);
        let sem = 7; const rnd = () => (sem = (sem*16807) % 2147483647)/2147483647;
        for(let i = 0; i < 420; i++){ const x = rnd()*W, esc = rnd() < 0.55; g2.strokeStyle = esc ? 'rgba(0,0,0,' + (0.08 + rnd()*0.22).toFixed(2) + ')' : 'rgba(255,255,255,' + (0.08 + rnd()*0.25).toFixed(2) + ')';
          g2.lineWidth = 0.6 + rnd()*1.4; const y0 = rnd()*40, y1 = H*(0.7 + rnd()*0.3); g2.beginPath(); g2.moveTo(x, y0); g2.bezierCurveTo(x + rnd()*8 - 4, H*0.35, x + rnd()*8 - 4, H*0.7, x + rnd()*6 - 3, y1); g2.stroke(); }
        const im = g2.getImageData(0, 0, W, H); for(let x = 0; x < W; x++){ const corte = H*(0.8 + 0.2*(0.5 + 0.5*Math.sin(x*1.9)*Math.sin(x*0.41 + 1.3))*(0.6 + 0.4*Math.sin(x*0.13)));
          for(let y = Math.floor(H*0.72); y < H; y++){ const k2 = (y*W + x)*4, f = (y - corte)/(H*0.03); if(f > 0) im.data[k2 + 3] = Math.max(0, 255*(1 - f)); } }
        g2.putImageData(im, 0, 0); const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.wrapS = THREE.RepeatWrapping; tx.repeat.set(2, 1); tx.anisotropy = 8; return tx; })());
      /* cartão de franja: 3 mechas lado a lado; os fios de cada mecha saem espalhados da raiz e se juntam numa ponta fina, em
         comprimentos diferentes; borda da mecha mais escura e vão entre mechas transparente (aparece o que está embaixo); raiz escura */
      let texK = null; const cartaoTex = () => texK || (texK = (() => { const W = 256, H = 512, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g2 = cv.getContext('2d');
        let sem = 11; const rnd = () => (sem = (sem*16807) % 2147483647)/2147483647; const NM = 3;
        for(let m = 0; m < NM; m++){ const cx = (m + 0.5)/NM*W + (rnd() - 0.5)*10, wr = W/NM*1.3, L = H*(0.74 + 0.24*rnd()), tx = cx + (rnd() - 0.5)*W*0.08, curva = (rnd() - 0.5)*18;
          for(let i = 0; i < 110; i++){ const r = rnd(), lado = Math.abs(r - 0.5)*2, x0 = cx + (r - 0.5)*wr, comp = L*(1 - 0.22*lado*lado - 0.08*rnd()), x1 = tx + (r - 0.5)*wr*0.1;
            const tom = Math.round(255*(1.0 - 0.5*Math.pow(lado, 1.6) - 0.12*rnd())); g2.strokeStyle = 'rgba(' + tom + ',' + tom + ',' + tom + ',' + (0.75 + 0.25*rnd()).toFixed(2) + ')'; g2.lineWidth = 1.3 + 1.6*rnd()*(1 - 0.5*lado);
            g2.beginPath(); g2.moveTo(x0, -2); g2.bezierCurveTo(x0 + curva*0.3, comp*0.35, (x0 + x1)/2 + curva, comp*0.7, x1, comp); g2.stroke(); } }
        g2.globalCompositeOperation = 'source-atop'; const gr = g2.createLinearGradient(0, 0, 0, H*0.3); gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g2.fillStyle = gr; g2.fillRect(0, 0, W, H*0.3);
        const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; return tx; })());
      /* material de cabelo: brilho de fio (Kajiya-Kay) com duas faixas, uma branca e deslocada para a ponta e outra tingida e mais larga,
         que correm atravessadas aos fios (a direção do fio vem das derivadas do uv: não depende de tangentes no GLB); tom que varia
         de mecha a mecha, sombra de contato do _ao e contorno de luz atravessando as pontas */
      const fazCabelo = (cor, comMapa, casca = false, mapa = null) => { const m = new THREE.MeshPhysicalMaterial({ name:'cabelo_mecha', color:cor.clone(), map:mapa || (comMapa ? fios() : null), alphaTest:comMapa ? 0.5 : 0, alphaToCoverage:!!comMapa,
          roughness:0.62, sheen:0.25, sheenRoughness:0.5, sheenColor:cor.clone().multiplyScalar(1.6), side:THREE.DoubleSide }); m.userData.casca = casca;
        m.defines = { USE_UV:'' }; if(m.userData.casca) m.defines.CASCA = '';
        m.onBeforeCompile = sh => {
          sh.vertexShader = 'attribute float _ao; attribute vec3 aFio; varying float vAO; varying vec3 vCabO; varying vec3 vFio;\n#ifdef CASCA\nattribute float aBordaC; varying float vBordaC;\n#endif\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvAO = _ao; vCabO = position; vFio = (modelViewMatrix*vec4(aFio, 0.0)).xyz;\n#ifdef CASCA\nvBordaC = aBordaC;\n#endif');
          sh.fragmentShader = 'varying float vAO; varying vec3 vCabO; varying vec3 vFio;\n#ifdef CASCA\nvarying float vBordaC;\n#endif\nfloat cabH(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x + p.y + p.z)); }\nfloat cabN(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.0 - 2.0*f); return mix(mix(mix(cabH(i), cabH(i + vec3(1,0,0)), f.x), mix(cabH(i + vec3(0,1,0)), cabH(i + vec3(1,1,0)), f.x), f.y), mix(mix(cabH(i + vec3(0,0,1)), cabH(i + vec3(1,0,1)), f.x), mix(cabH(i + vec3(0,1,1)), cabH(i + vec3(1,1,1)), f.x), f.y), f.z); }\n' + sh.fragmentShader
            .replace('#include <color_fragment>', '#include <color_fragment>\n#ifdef CASCA\nif(vBordaC < 0.007*(0.35 + 0.9*cabN(vCabO*vec3(900.0, 120.0, 900.0)))) discard;\ndiffuseColor.rgb *= mix(0.55, 1.0, smoothstep(0.0, 0.012, vBordaC));\n#endif\n' + (m.userData.fundo ? 'if(vUv.y < 0.3 - 0.12*cabN(vCabO*300.0)) discard;\n' : '') + '{ float v1 = cabN(vCabO*60.0), v2 = cabN(vCabO*12.0 + 3.1); diffuseColor.rgb *= ' + (m.userData.fundo ? 'mix(1.0, vAO, 0.6)*(0.96 + 0.06*v1)*(0.95 + 0.1*v2)' : 'vAO*(0.9 + 0.14*v1)*(0.9 + 0.18*v2)') + '; }' + (m.userData.fundo ? '\ndiffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb/max(0.35, sampledDiffuseColor.r), 0.6);' : '') + '')
            .replace('#include <opaque_fragment>', '#define BRILHO_K ' + (m.userData.fundo ? '0.3' : m.userData.casca ? '0.25' : mapa ? (window.__CARTAO_K ?? 0.12).toFixed(2) : '1.0') + '\n' + `{
  vec3 Tf = length(vFio) > 1e-6 ? normalize(vFio) : normalize((viewMatrix*vec4(0.0, 1.0, 0.0, 0.0)).xyz);
  vec3 Nh = normalize(normal), Vh = normalize(vViewPosition); float desl = (cabN(vCabO*45.0) - 0.5)*0.4;
  vec3 T1 = normalize(Tf + Nh*(0.10 + desl)), T2 = normalize(Tf + Nh*(-0.22 + desl));
  vec3 base = diffuseColor.rgb, brilho = vec3(0.0);
  #if NUM_DIR_LIGHTS > 0
  { vec3 Lh = directionalLights[0].direction, Hh = normalize(Lh + Vh); float t1 = dot(T1, Hh), t2 = dot(T2, Hh);
    float s1 = pow(sqrt(max(0.0, 1.0 - t1*t1)), 110.0), s2 = pow(sqrt(max(0.0, 1.0 - t2*t2)), 26.0), luz = smoothstep(-0.1, 0.4, dot(Nh, Lh));
    brilho += directionalLights[0].color*luz*(s1*0.2 + s2*0.2*base*2.2); }
  #endif
  { vec3 Lc = normalize((viewMatrix*vec4(0.0, 1.0, 0.25, 0.0)).xyz), Hc = normalize(Lc + Vh); float tc = dot(T2, Hc); brilho += base*1.6*pow(sqrt(max(0.0, 1.0 - tc*tc)), 18.0)*0.10; }
  float fr = pow(1.0 - clamp(abs(dot(Nh, Vh)), 0.0, 1.0), 3.0); brilho += base*fr*0.14;
  outgoingLight += brilho*vAO*(0.35 + 0.65*smoothstep(0.08, 0.3, 1.0 - vUv.y))*BRILHO_K;
}
#include <opaque_fragment>`); };
        m.customProgramCacheKey = () => 'cabelo-mecha-6' + (comMapa ? 'm' : '') + (m.userData.fundo ? 'f' : '') + (m.userData.casca ? 'c' : '') + (mapa ? 'k' : ''); return m; };
      /* direção do fio em cada vértice: dP/dv (v corre da raiz à ponta), média dos triângulos em volta; sem uv, o eixo mais longo da peça */
      const direcaoFio = geo => { if(geo.attributes.aFio) return; const P = geo.attributes.position, U = geo.attributes.uv, n = P.count, F = new Float32Array(n*3), I = geo.index ? geo.index.array : null;
        if(U){ const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3(), t = new THREE.Vector3(), nt = I ? I.length/3 : n/3;
          for(let k = 0; k < nt; k++){ const i0 = I ? I[k*3] : k*3, i1 = I ? I[k*3 + 1] : k*3 + 1, i2 = I ? I[k*3 + 2] : k*3 + 2; a.fromBufferAttribute(P, i0); b.fromBufferAttribute(P, i1); c.fromBufferAttribute(P, i2);
            e1.subVectors(b, a); e2.subVectors(c, a); const du1 = U.getX(i1) - U.getX(i0), dv1 = U.getY(i1) - U.getY(i0), du2 = U.getX(i2) - U.getX(i0), dv2 = U.getY(i2) - U.getY(i0), det = du1*dv2 - du2*dv1;
            if(Math.abs(det) < 1e-12) continue; t.copy(e2).multiplyScalar(du1).addScaledVector(e1, -du2).multiplyScalar(1/det);
            for(const i of [i0, i1, i2]){ F[i*3] += t.x; F[i*3 + 1] += t.y; F[i*3 + 2] += t.z; } } }
        geo.setAttribute('aFio', new THREE.BufferAttribute(F, 3)); };
      root.traverse(o => { if(!o.isMesh || o.name !== 'cabelo_cartoes' || !o.material) return; const mk = fazCabelo(o.material.color.clone().multiplyScalar(window.__CARTAO ?? 1.0), true, false, cartaoTex());
        mk.alphaTest = 0.45; mk.alphaToCoverage = false; mk.specularIntensity = window.__CARTAO_ESP ?? 0.15; mk.sheen = 0.06; mk.roughness = 0.72;   /* plano visto de raspão: reflexo do ambiente forte vira mancha clara */ const ob0 = mk.onBeforeCompile; mk.onBeforeCompile = sh => { ob0(sh); sh.fragmentShader = sh.fragmentShader.replace('#include <alphatest_fragment>', '#include <alphatest_fragment>\ndiffuseColor.a = 1.0;'); };   /* opaco onde passa: sem meia-transparência mostrando o fundo da página */ if(!o.geometry.attributes._ao) o.geometry.setAttribute('_ao', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1)); direcaoFio(o.geometry); o.material = mk; });   /* cartões: sem fios finos por cima */
      let mm = null; const mechasFios = [];
      /* camadas lisas de baixo (cabelo.py: calota sob as mechas rentes, miolo do rabo): brilho de fio na direção do penteado, sem textura nem fios por cima */
      root.traverse(o => { if(!o.isMesh || !o.material || o.material.name !== 'cabelo_mecha' || !/^cabelo_(calota|nucleo\d)$/.test(o.name)) return;
        if(!o.geometry.attributes._ao) o.geometry.setAttribute('_ao', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1));
        direcaoFio(o.geometry); o.material = fazCabelo(o.material.color.clone().multiplyScalar(window.__BASE_CAB ?? 0.8), false); });
      root.traverse(o => { if(!o.isMesh || !o.material || o.material.name !== 'cabelo_mecha' || o.name === 'cabelo' || o.name === 'cabelo_cartoes' || /^cabelo_(calota|nucleo\d)$/.test(o.name)) return;
        if(!mm) mm = fazCabelo(o.material.color, true);
        if(!o.geometry.attributes._ao) o.geometry.setAttribute('_ao', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1));
        direcaoFio(o.geometry); o.material = mm; mechasFios.push(o); });
      /* fios finos por cima de cada mecha; a mecha fica por baixo, mais escura, dando volume */
      if(mm && window.__FIOS !== 0){ mm.color.multiplyScalar(window.__FUNDO ?? 0.76); mm.userData.fundo = true; const cF = mm.color.clone().multiplyScalar(1.02/(window.__FUNDO ?? 0.76)), dF = window.__FIOS || (CELULAR ? 1.5 : 2.6);
        for(const o of mechasFios) F.poe(o, () => fiosDeMecha(o, cF, dF), 'fios do cabelo'); }
      if(mm) root.traverse(o => { if(o.isMesh && o.name === 'cabelo'){ const m2 = fazCabelo(mm.color.clone().multiplyScalar(0.72), false, true);
        if(!o.geometry.attributes.aBordaC) o.geometry.setAttribute('aBordaC', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1));
        if(!o.geometry.attributes._ao) o.geometry.setAttribute('_ao', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1));
        if(!o.geometry.attributes.uv) o.geometry.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count*2), 2)); direcaoFio(o.geometry); o.material = m2; if(window.__FIOS !== 0) try{ const borda = bordaDaCasca(o), guias = guiasDoPenteado(root, mechasFios, o), cC = mm.color.clone().multiplyScalar(0.74/(window.__FUNDO ?? 0.76));
          F.poe(o, () => fiosDaCasca(o, cC, CELULAR ? 0.45 : 0.7, guias, 0, borda), 'fios da casca'); }catch(e){ console.warn('fios da casca:', e && e.message); } } });
      /* tufos rígidos (cabelo rígido): o mesmo brilho de fio, sem a textura */
      root.traverse(o => { if(o.isMesh && o.material && o.material.name === 'cabelo_tufo' && o.geometry.attributes.uv){ const c0 = o.material.map ? new THREE.Color(0.05, 0.03, 0.019) : o.material.color.clone();   /* o tom do cabelo de cabelo rígido está na textura (castanho fixo); a mecha azul tem cor própria */
        if(!o.geometry.attributes._ao) o.geometry.setAttribute('_ao', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1)); o.geometry.setAttribute('aFio', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count*3), 3)); o.material = fazCabelo(c0, false);   /* tufos: fio na vertical (as pontas finas davam direção sem sentido e o brilho acendia a ponta toda) */
        if(o.name === 'cabelo' && window.__FIOS !== 0) try{ const borda = bordaDaCasca(o), cT = c0.clone().multiplyScalar(1.5); F.poe(o, () => fiosDaCasca(o, cT, CELULAR ? 0.45 : 0.7, null, 0.05, borda), 'fios da casca'); }catch(e){} } }); }
    const pivosRabo = []; root.traverse(o => { const m3 = /^pivo_rabo(_(\d))?$/.exec(o.name); if(m3) pivosRabo.push([+(m3[2] || 1), o, o.quaternion.clone()]); }); pivosRabo.sort((a, b) => a[0] - b[0]);
    let tR = 0; const eR = new THREE.Euler(), qR = new THREE.Quaternion();
    const balanca = (dt, vel) => { if(!pivosRabo.length) return; tR += dt*(2 + vel*2.2); const v = Math.min(1, vel/3);   /* rabo de cavalo em onda: a ponta atrasa em relação à base */
      pivosRabo.forEach(([n, o, q0], i) => { const fase = tR - i*0.7, k2 = i ? 0.8 : 1;
        eR.set(k2*(0.05*Math.sin(fase*1.3) + v*(0.12 + 0.08*Math.sin(fase*2))), 0, k2*(0.05*Math.sin(fase*0.9) + v*0.12*Math.sin(fase))); o.quaternion.copy(q0).multiply(qR.setFromEuler(eR)); }); };
    root.scale.setScalar(k); root.position.y = -bb.min.y*k;
    /* piscar (formas 'piscar' e 'piscar_meio') e olhar vivo (pequenos saltos do olhar), como no motor */
    const piscam = []; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.piscar != null) piscam.push([o, d.piscar, d.piscar_meio]); });
    let tP = 0, proxP = 1 + Math.random()*3;
    const piscar = dt => { if(!piscam.length) return; let k2 = 0; tP += dt;
      if(tP >= proxP){ const s2 = tP - proxP; if(s2 < 0.075){ const u = s2/0.075; k2 = u*u; } else if(s2 < 0.11) k2 = 1; else if(s2 < 0.26){ const u = (s2 - 0.11)/0.15; k2 = (1 - u)*(1 - u); } else { tP = 0; proxP = Math.random() < 0.12 ? 0.18 : 2 + Math.random()*4.5; } }
      const meio = k2 <= 0.5 ? 2*k2 : 2 - 2*k2, cheio = k2 <= 0.5 ? 0 : 2*k2 - 1;
      const aq = EM.v.olhos > 0 || olhoS > 0 ? (0.22*EM.v.olhos + olhoS)*(1 - k2) : 0;   /* (a emoção e o sorriso marcado: os olhos um pouco apertados com o sorriso) */
      for(const [o, iC, iM] of piscam){ o.morphTargetInfluences[iC] = iM != null ? cheio : k2 + aq*0.5; if(iM != null) o.morphTargetInfluences[iM] = meio + aq; } };
    const pivos = []; root.traverse(o => { if(!o.isMesh || !o.material || o.material.name !== 'esclera' || !o.parent || !o.parent.parent) return;
      const no = o.parent.isBone ? o : o.parent; if(no.userData.pivoOlho || !no.parent) return; o.geometry.computeBoundingSphere();
      const c = o.geometry.boundingSphere.center.clone(); if(no !== o) c.applyMatrix4(o.matrix); no.updateMatrix(); c.applyMatrix4(no.matrix);
      const piv = new THREE.Group(); piv.position.copy(c); no.userData.pivoOlho = true; pivos.push([piv, no]); });
    for(const [piv, no] of pivos){ no.parent.add(piv); no.position.sub(piv.position); piv.add(no); }
    /* sorriso: forma 'sorriso' do corpo (lábios, cantos e bochechas) e os dentes, que só aparecem com a boca aberta */
    /* a forma 'fala' (e o fundo escuro da boca, que entra na lista dos dentes) antes de juntar quem sorri */
    const RF = ROSTO_FORTE[nome] || null;
    if(RF && RF.labios && RF.labios.forma) try{ root.userData.labios = modelaLabios(root, RF.labios); }catch(e){ console.warn('lábios:', e); }
    let msFala = null; try{ msFala = formaFala(root, RF && RF.vogais ? { ...RF.vogais, ...(RF.marcos ? { marcos:RF.marcos } : {}), ...(RF.dentes ? { dentes:RF.dentes } : {}) } : VOGAIS0); }catch(e){ console.warn('boca de falar:', e); }
    let msSob = null; try{ msSob = formaSobrancelha(root, ex); }catch(e){ console.warn('sobrancelha:', e); }
    let msEmo = null; try{ msEmo = formasEmocao(root, ex); }catch(e){ console.warn('emoção:', e); }
    let msSorr = null; if(RF && RF.sorriso) try{ msSorr = formasSorriso(root, RF.sorriso); }catch(e){ console.warn('sorriso marcado:', e); }
    const malhasS = []; root.traverse(o => { if(o.isMesh && o.geometry && o.geometry.attributes._lb) malhasS.push(o); });   /* (a pele com lábios: o peso do sorriso aberto vai para o shader; o material é trocado ao vestir, então é lido a cada quadro) */
    const falaSo = [], gengD = { value:0 }; let wfS = 0; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.fala_sorriso != null) falaSo.push([o, d.fala_sorriso]); });   /* (a 'fala_sorriso': peso fala × sorriso, posto aqui e na fala) */   /* (a pele com lábios: o peso do sorriso aberto vai para o shader; o material é trocado ao vestir, então é lido a cada quadro) */
    const sorri = [], dentes = [], sorriF = []; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.sorriso != null) sorri.push([o, d.sorriso]); if(d && d.sorriso_f != null) sorriF.push([o, d.sorriso_f, d.sorriso_a]); if(o.isMesh && /^dentes/.test(o.name)) dentes.push(o); });
    /* sorrir(seg, nivel): o sorriso vai a 'nivel' (1 = o inteiro) por seg segundos. Com o sorriso marcado (sorriF): até a metade da
       curva, o de boca fechada ('sorriso_f'); da metade ao fim, o aberto ('sorriso_a') por cima; a forma 'sorriso' do GLB fica parada.
       olhoS: o quanto os olhos apertam com ele (piscar, acima, soma no 'piscar_meio'); falando, a 'sorriso_a' vai no máximo a SR.falaA */
    const SR = RF && RF.sorriso, escuro = RF && RF.vogais && RF.vogais.escuro;
    let sorr = 0, tSorr = 0, nivelS = 1, olhoS = 0, falaS = 0; const sorrir = dt => { if(!sorri.length) return; tSorr = max(0, tSorr - dt); const alvo = tSorr > 0 ? nivelS : 0; sorr += (alvo - sorr)*min(1, dt*(alvo > sorr ? 7 : 4));
      const sE = max(sorr, EM.s); const fala = falaV > 0.02 || visV.some(v => v > 0.02);
      let baixoFala = false;   /* (com o sorriso marcado, os de baixo também aparecem falando no sorriso aberto e no e/i esticado: o vão é largo) */
      if(sorriF.length){ falaS += ((fala ? 1 : 0) - falaS)*min(1, dt*8);   /* (falaS: falando, suavizado; a 'sorriso_a' desce a SR.falaA) */
        const u = min(1, sE/0.5), wf = u*(2 - u), wa = sE > 0.5 ? (sE - 0.5)/0.5 : 0, wA = wa*wa*(3 - 2*wa)*(1 - falaS*(1 - SR.falaA)); olhoS = SR.olho[0]*wf + SR.olho[1]*wA; baixoFala = (SR.baixoFala && wA > 0.3) || visV[1] > 0.3;
        for(const [o, i] of sorri) o.morphTargetInfluences[i] = 0; for(const [o, iF, iA] of sorriF){ o.morphTargetInfluences[iF] = wf; o.morphTargetInfluences[iA] = wA; } wfS = wf; gengD.value = SR.gengiva ? SR.gengiva[0]*wf : 0; for(const [o, i] of falaSo) o.morphTargetInfluences[i] = falaV*wf; for(const o of malhasS) for(const m of [].concat(o.material)) if(m && m.userData && m.userData.uLbS) m.userData.uLbS.value = wA; }
      else for(const [o, i] of sorri) o.morphTargetInfluences[i] = sE*(ex.sorriso_max || 1);
      for(const o of dentes) o.visible = o.name === 'dentes_fundo' ? sorr > 0.04 || fala : /^dentes_baixo/.test(o.name) ? (sorr > 0.04 && !fala) || (fala && baixoFala) : sorr > 0.04 || (fala && dentNova);
      sombraD.value = max(1 - min(1, sorr*1.5), sorriF.length ? SR.dentes.sombra : 0); bicoD.value = sorriF.length ? 0.95*lim((visV[0] - 0.15)/0.45, 0, 1)*(1 - min(1, sorr*2)) : 0; };   /* (o bico: a boca redonda, dentes na sombra) */
    /* falando, o escuro da boca e, com a dentição nova (extra.py: fileira contínua, cor nos vértices), os de cima, que a boca
       aberta descobre um pouco; na dentição antiga (elipsoides) as pontas viravam presas, e eles só aparecem sorrindo. Os de baixo
       ficam escondidos falando: pelo vão estreito, as pontas viravam um dente solto */
    const dentNova = dentes.some(o => o.name === 'dentes_cima' && o.geometry.attributes.color);
    /* sombraDentes: a luz do dente vezes a _sombra (formaFala, 6b), mais quente onde é mais escura (a luz que volta da boca; cinza,
       o canto parecia esverdeado), com o peso sombraD:
       1 falando sem sorrir, 0 sorrindo (o sorriso fica como era; no sorriso marcado, SR.dentes.sombra, e a cor vezes SR.dentes.tom:
       dentes menos brancos e mais escuros para os cantos e a gengiva). Material próprio desta pessoa (outra com o mesmo GLB pode estar sorrindo) */
    const sombraD = { value:0 }, bicoD = { value:0 }, tomD = { value:new THREE.Vector3(1, 1, 1) }, escD = { value:new THREE.Vector3(0.012, 0.003, 0.003) }, mDente = {};
    if(sorriF.length){ tomD.value.fromArray(SR.dentes.tom); if(escuro) escD.value.fromArray(escuro); }
    for(const o of dentes){ if(!o.geometry.attributes._sombra || !o.material || o.material.isShaderMaterial) continue; const m0 = o.material;
      if(!mDente[m0.uuid]){ const m = mDente[m0.uuid] = m0.clone();
        m.onBeforeCompile = sh => { sh.uniforms.uSombraD = sombraD; sh.uniforms.uBicoD = bicoD; sh.uniforms.uTomD = tomD; sh.uniforms.uEscD = escD;
          sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float _sombra; varying float vSombraD;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSombraD = _sombra;');
          sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uSombraD; uniform float uBicoD; uniform vec3 uTomD; uniform vec3 uEscD; varying float vSombraD;')
            .replace('#include <tonemapping_fragment>', 'gl_FragColor.rgb *= mix(vec3(1.0), vSombraD*mix(vec3(0.92, 0.66, 0.58), vec3(1.0, 0.94, 0.88), smoothstep(0.3, 0.75, vSombraD)), uSombraD);\ngl_FragColor.rgb *= uTomD;\ngl_FragColor.rgb = mix(gl_FragColor.rgb, uEscD, uBicoD);\n#include <tonemapping_fragment>'); };
        m.customProgramCacheKey = () => 'dente_fala'; }
      o.material = mDente[m0.uuid]; }
    /* gengiva de cima no sorriso (SR.gengiva [força, r, g, b linear]): sob o lábio ela fica na sombra; rosada e com as papilas em ponta
       do gerador, viravam triângulos entre os dentes de cima (com a dentição refeita, a papila é redonda e só o fundo escurece). Com o peso do sorriso, vai para o escuro da boca (sem sorrir, nada muda). Material desta pessoa */
    if(sorriF.length && SR.gengiva){ const mG = {}, cor = new THREE.Vector3(SR.gengiva[1], SR.gengiva[2], SR.gengiva[3]);
      root.traverse(o => { if(!o.isMesh || !/^dentes_cima_gengiva/.test(o.name) || !o.material || o.material.isShaderMaterial) return; const m0 = o.material;
        /* com a dentição refeita (_gp: 0 na margem, 1 no fundo), só o fundo vai para o escuro (SR.gengiva[4..5]: de onde a onde em _gp);
           a margem, onde a luz bate perto do lábio, fica rosada; e úmida (SR.gengiva[6]: a rugosidade) */
        const gp = !!o.geometry.attributes._gp && SR.gengiva.length > 4;
        if(!mG[m0.uuid]){ const m = mG[m0.uuid] = m0.clone(); if(gp && SR.gengiva[6] != null) m.roughness = SR.gengiva[6];
          m.onBeforeCompile = sh => { sh.uniforms.uGengD = gengD; sh.uniforms.uGengC = { value:cor };
            if(gp){ sh.uniforms.uGengP = { value:new THREE.Vector2(SR.gengiva[4], SR.gengiva[5]) };
              sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float _gp; varying float vGp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGp = _gp;'); }
            sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uGengD; uniform vec3 uGengC;' + (gp ? ' uniform vec2 uGengP; varying float vGp;' : ''))
              .replace('#include <tonemapping_fragment>', 'gl_FragColor.rgb = mix(gl_FragColor.rgb, uGengC, uGengD' + (gp ? '*smoothstep(uGengP.x, uGengP.y, vGp)' : '') + ');\n#include <tonemapping_fragment>'); };
          m.customProgramCacheKey = () => gp ? 'gengiva_sorriso_gp' : 'gengiva_sorriso'; }
        o.material = mG[m0.uuid]; }); }
    for(const o of dentes) o.visible = false;
    /* fala: a forma 'fala' (formaFala, acima) aberta pelo jogo a cada quadro com falar(0..1); sem pedido no quadro, a boca fecha */
    const falam = []; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.fala != null) falam.push([o, d.fala]); });
    let falaV = 0, falaA = 0; const falarP = dt => { if(!falam.length) return; falaV += (falaA - falaV)*min(1, dt*(falaA > falaV ? 30 : 18)); falaA = 0; if(falaV < 1e-3) falaV = 0;
      for(const [o, i] of falam) o.morphTargetInfluences[i] = falaV; for(const [o, i] of falaSo) o.morphTargetInfluences[i] = falaV*wfS; articula(dt); };
    /* articulação: as formas dos lábios (formasBoca) com o peso que o jogo pede por quadro em falar({ ... }), suavizadas como a 'fala' */
    const artic = []; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.fala_bico != null) artic.push([o, FALA_VIS.map(n => d['fala_' + n])]); });
    const visV = FALA_VIS.map(() => 0), visA = FALA_VIS.map(() => 0);
    const articula = dt => { if(!artic.length) return; let mud = false; for(let k = 0; k < visV.length; k++){ const a = visA[k], v0 = visV[k]; visV[k] += (a - v0)*min(1, dt*(a > v0 ? 30 : 18)); if(visV[k] < 1e-3) visV[k] = 0; visA[k] = 0; if(visV[k] !== v0) mud = true; }
      if(mud) for(const [o, ix] of artic) for(let k = 0; k < ix.length; k++) o.morphTargetInfluences[ix[k]] = visV[k]; };
    const falar = v => { if(typeof v === 'number'){ falaA = max(falaA, lim(v, 0, 1)); return; } if(!v) return; falaA = max(falaA, lim(v.abre || 0, 0, 1)); for(let k = 0; k < visA.length; k++) visA[k] = max(visA[k], lim(v[FALA_VIS[k]] || 0, 0, 1)); };
    const gM = new THREE.Matrix4(), gN = new THREE.Matrix3(), gR = new THREE.Matrix3(); let oT = 0, oProx = 1.5, oY = 0, oX = 0, aY = 0, aX = 0;
    const olhar = dt => { if(!pivos.length) return; oT += dt;
      if(oT >= oProx){ oT = 0; oProx = 0.8 + Math.random()*2.7; const perto = Math.random() < 0.6 ? 0.35 : 1; aY = (Math.random()*2 - 1)*0.087*perto; aX = (Math.random()*2 - 1)*0.044*perto; }
      const k3 = min(1, dt/0.07); oY += (aY - oY)*k3; oX += (aX - oX)*k3; for(const [piv] of pivos) piv.rotation.set(oX + CF.gx, oY + CF.gy, 0);
      if(root.userData.giroOlho){ const [piv, no] = pivos[0]; gN.setFromMatrix4(no.matrix); const e = gN.elements, kk = 1/Math.hypot(e[0], e[1], e[2]); for(let i = 0; i < 9; i++) e[i] *= kk;
        gR.setFromMatrix4(gM.makeRotationFromEuler(piv.rotation)); root.userData.giroOlho.copy(gN).transpose().multiply(gR).multiply(gN); } };
    const mixer = new THREE.AnimationMixer(root), clip = n => gltf.animations.find(a => a.name === n), aA = mixer.clipAction(clip('andar')), aC = mixer.clipAction(clip('correr')), aP = mixer.clipAction(clip('parado'));
    for(const a of [aA, aC]){ a.play(); a.setEffectiveWeight(0); a.timeScale = 0; } aP.play(); aP.setEffectiveWeight(1);
    const fv = 0.6 + 0.4*min(1, k), durA = aA.getClip().duration, durC = aC.getClip().duration, passadaA = (ex.passo || 1.3)*durA, passadaC = (ex.passoCorrida || 2.6)*durC; let pw = 0, pc = 0, fase = 0;
    /* andar e correr misturados pela velocidade, numa fase comum do ciclo (mesma regra do motor da maquete) */
    /* postura de batalha e gestos (lançar a cápsula, chamar a criatura de volta): rotações somadas por cima da animação, por osso.
       Cada pose é {osso:[x, y, z]} em radianos no espaço do osso; window.__POSES substitui para ajuste. */
    const OS = {}; root.traverse(q => { if(q.isBone) OS[q.name.replace(/[.\s]/g, '')] = q; });
    /* rot: rotação somada no espaço do osso (tronco e pernas: x da coxa < 0 leva a perna à frente, x da canela > 0 dobra o joelho, x da coluna > 0 inclina à frente);
       mira: direção para onde o osso aponta, no espaço do corpo (x = esquerda do personagem, y = cima, z = frente) — braços, independente do eixo de cada osso */
    const POSES = {
      batalha:{ rot:{ coluna:[0.1, 0, 0], peito:[0.04, 0, 0], cabeca:[-0.1, 0, 0], coxaL:[-0.22, 0, 0], coxaR:[-0.22, 0, 0], canelaL:[0.42, 0, 0], canelaR:[0.42, 0, 0], peL:[-0.18, 0, 0], peR:[-0.18, 0, 0] },
        mira:{ bracoR:[-0.25, -0.92, 0.3], antebracoR:[0.25, 0.35, 0.9], bracoL:[0.25, -0.92, 0.3], antebracoL:[-0.25, 0.35, 0.9] } },
      lancar_atras:{ rot:{ coluna:[-0.06, 0.35, 0] }, mira:{ bracoR:[-0.45, 0.45, -0.75], antebracoR:[-0.1, 0.95, 0.2] } },
      lancar_frente:{ rot:{ coluna:[0.15, -0.3, 0] }, mira:{ bracoR:[-0.1, 0.25, 0.97], antebracoR:[-0.05, 0.1, 1] } },
      chamar:{ rot:{ coluna:[0.04, -0.15, 0] }, mira:{ bracoR:[-0.2, 0.12, 1], antebracoR:[-0.05, 0.12, 1] } } };
    const poseDe = n => (window.__POSES && window.__POSES[n]) || POSES[n];
    let wBat = 0, alvoBat = 0, gesto = null; const qT = new THREE.Quaternion(), qA = new THREE.Quaternion(), qP = new THREE.Quaternion(), eT = new THREE.Euler(), vA = new THREE.Vector3(), vB = new THREE.Vector3(), vD = new THREE.Vector3(), qI = new THREE.Quaternion();
    const ORDEM = ['coluna', 'peito', 'pescoco', 'cabeca', 'coxaL', 'coxaR', 'canelaL', 'canelaR', 'peL', 'peR', 'bracoL', 'antebracoL', 'bracoR', 'antebracoR'];
    const aplica = (pose, w) => { if(!pose || w < 0.001) return; root.updateMatrixWorld(true);
      for(const n of ORDEM){ const b = OS[n]; if(!b) continue;
        const r = pose.rot && pose.rot[n]; if(r){ eT.set(r[0]*w, r[1]*w, r[2]*w); b.quaternion.multiply(qT.setFromEuler(eT)); b.updateMatrixWorld(true); }
        const m = pose.mira && pose.mira[n]; if(m){ const c = b.children.find(q => q.isBone); if(!c) continue;
          b.getWorldPosition(vA); c.getWorldPosition(vB); vB.sub(vA).normalize(); vD.set(m[0], m[1], m[2]).normalize().transformDirection(root.matrixWorld);
          qT.setFromUnitVectors(vB, vD); qP.slerpQuaternions(qI, qT, w); b.getWorldQuaternion(qA); qA.premultiply(qP); b.parent.getWorldQuaternion(qP); b.quaternion.copy(qP.invert().multiply(qA)); b.updateMatrixWorld(true); } } };
    const suaveK = x => x*x*(3 - 2*x);
    const posturas = dt => { wBat += (alvoBat - wBat)*min(1, dt*5); aplica(poseDe('batalha'), wBat);
      if(gesto){ gesto.t += dt; const t = gesto.t/gesto.dur;
        if(gesto.tipo === 'lancar'){ const a = t < 0.45 ? suaveK(t/0.45) : 1 - suaveK(min(1, (t - 0.45)/0.2)), f = t < 0.45 ? 0 : t < 0.65 ? suaveK((t - 0.45)/0.2) : 1 - suaveK(min(1, (t - 0.65)/0.35));
          aplica(poseDe('lancar_atras'), a); aplica(poseDe('lancar_frente'), f); }
        else { const w = t < 0.25 ? suaveK(t/0.25) : t < 0.75 ? 1 : 1 - suaveK((t - 0.75)/0.25); aplica(poseDe('chamar'), w); }
        if(t >= 1) gesto = null; } };
    /* olhar para alguém (a conversa): a cabeça (65%) e o pescoço (35%) giram por cima da animação até o ponto pedido no quadro, no
       máximo ~43° de lado e ~20° para cima ou para baixo; sem pedido, voltam devagar. Atrás das costas, não vira. */
    let olhaP = null, olhaW = 0, oyA = 0, opA = 0; const vOl = new THREE.Vector3(), vOh = new THREE.Vector3(), vOa = new THREE.Vector3(), qOr = new THREE.Quaternion(), qOl = new THREE.Quaternion(), qOf = new THREE.Quaternion(), eOl = new THREE.Euler(0, 0, 0, 'YXZ');
    /* se nenhuma animação escreveu no osso desde o último quadro (pose parada, sem trilha da cabeça), desfaz o giro de antes: senão ele se somava */
    const olhaOs = [[OS.pescoco, 0.35], [OS.cabeca, 0.65]].filter(([b]) => b), olhaAntes = olhaOs.map(() => [new THREE.Quaternion(), new THREE.Quaternion(), false]);
    const olharPara = dt => { olhaOs.forEach(([b], i) => { const A = olhaAntes[i]; if(A[2] && b.quaternion.equals(A[1])) b.quaternion.copy(A[0]); A[2] = false; });
      const alvo = olhaP; olhaP = null; olhaW += ((alvo ? 1 : 0) - olhaW)*min(1, dt*(alvo ? 4 : 2.5)); if(olhaW < 0.002){ olhaW = 0; oyA = opA = 0; return; }
      const cab = OS.cabeca; if(!cab) return; root.updateWorldMatrix(true, true);
      if(alvo){ cab.getWorldPosition(vOh); root.worldToLocal(vOh); vOa.copy(alvo); root.worldToLocal(vOa).sub(vOh); const lado = Math.atan2(vOa.x, vOa.z);
        const y = Math.abs(lado) > 1.9 ? 0 : lim(lado, -0.75, 0.75), pt = lim(Math.atan2(vOa.y, Math.hypot(vOa.x, vOa.z)), -0.35, 0.3), k = min(1, dt*6); oyA += (y - oyA)*k; opA += (pt - opA)*k; }
      root.getWorldQuaternion(qOr); qOl.setFromEuler(eOl.set(-opA*olhaW, oyA*olhaW, 0)); qOl.premultiply(qOr).multiply(qOf.copy(qOr).invert());
      olhaOs.forEach(([b, f], i) => { const A = olhaAntes[i]; A[0].copy(b.quaternion); qOf.identity().slerp(qOl, f); b.getWorldQuaternion(qT); qT.premultiply(qOf); b.parent.getWorldQuaternion(qP); b.quaternion.copy(qP.invert().multiply(qT)); A[1].copy(b.quaternion); A[2] = true; b.updateMatrixWorld(true); }); };
    /* conversa (o jogo chama conversa() a cada quadro com o estado do texto: jogo.js, corpoConversa): o que acompanha a fala fora da
       boca, somado por cima da animação e do olhar (olharPara). Cabeça: balanço lento enquanto fala, um aceno curto nas sílabas fortes
       e um mais fundo no ponto final; na pergunta o queixo sobe e a cabeça inclina chegando ao fim da frase. Sobrancelhas (forma
       'sobrancelha'): sobem na pergunta, na exclamação e em algumas ênfases. Olhos: piscam nas pausas da pontuação (além do piscar de
       sempre) e, em frase longa, desviam um instante e voltam. Braços: de vez em quando (não a cada frase) um antebraço sobe com a mão
       virando para cima, ou os dois, ou os ombros sobem na pergunta; entra e sai macio. Quem ouve acena no fim das frases. Tudo é giro
       de osso em eixos do corpo (x = esquerda do personagem, y = cima, z = frente). Movimento reduzido (calmo): só sobrancelha e piscar. */
    const sobram = []; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.sobrancelha != null) sobram.push([o, d.sobrancelha]); });
    const CF = { vem:0, w:0, t:Math.random()*40, fala:0, fs:0, perg:0, excl:0, frac:0, calmo:false, pulsos:[], q:0, qSeg:0, lado:1, e:0, sob:0,
      gx:0, gy:0, hy:0, fora:0, ax:0, ay:0, frase:0, pisca:-1, g:null, semG:3, bracos:true, os:new Map() };
    const rnd = (a, b) => a + Math.random()*(b - a), umOu = () => Math.random() < 0.5 ? -1 : 1, sK = x => { x = lim(x, 0, 1); return x*x*(3 - 2*x); };
    const pulso = (ax, A, T, ate = 0) => { if(CF.pulsos.length < 12) CF.pulsos.push({ ax, A, T, t:-ate }); };
    const piscaJa = (p, ate) => { if(Math.random() < p && CF.pisca < 0) CF.pisca = ate; };
    const livre = n => { const b = OS[n]; let ok = !!b; if(b) b.traverse(c => { if(c !== b && c.isMesh) ok = false; }); return ok; };   /* mão que segura algo (cajado, bengala) não gesticula */
    const gestoC = (tipo, dur) => { if(CF.g || CF.calmo || !CF.bracos || gesto || wBat > 0.01) return; const L = livre('maoL'), R = livre('maoR');
      if(!L && !R && tipo !== 'ombros') return; if(tipo === 'ambas' && !(L && R)) tipo = 'mao'; const lado = !L ? -1 : !R ? 1 : Math.random() < 0.65 ? -1 : 1;
      CF.g = { tipo, t:0, dur, lado, L, R, A:rnd(0.8, 1.1) }; CF.semG = 0; };
    const conversa = o => { CF.vem = 0.25; CF.calmo = !!o.calmo; CF.bracos = o.bracos !== false; CF.fala = o.fala ? 1 : 0; CF.perg = o.pergunta ? 1 : 0; CF.excl = o.exclama ? 1 : 0; CF.frac = o.frac || 0;
      const b = o.batida || 0, m = CF.calmo ? 0 : 1, eA = EM.on ? EM.aceno : 1;
      if(b > 0 && EM.on) batidaTom(b, m);                                                              /* com tom (emoção): o aceno varia */
      else if(b > 0){ pulso('p', m*(0.024 + 0.026*b)*rnd(0.8, 1.2), rnd(0.26, 0.36)); if(Math.random() < 0.3) pulso('r', m*umOu()*0.014, 0.45);
        if(b > 0.75 && Math.random() < 0.35) pulso('s', 0.45, 0.6);
        if(b > 0.7 && CF.semG > 4.5 && CF.fala && Math.random() < 0.3) gestoC(Math.random() < 0.6 ? 'mao' : 'ambas', rnd(1.3, 1.7)); }
      if(o.fim === ','){ pulso('p', m*0.018, 0.3); piscaJa(0.3, 0.04); }
      else if(o.fim === '.'){ pulso('p', m*0.06*eA, 0.55, 0.04); piscaJa(0.7, 0.08); CF.frase = 0; }
      else if(o.fim === '!'){ pulso('p', m*0.055*eA, 0.42); pulso('s', 0.5, 0.7); piscaJa(0.5, 0.1); CF.frase = 0; }
      else if(o.fim === '?'){ CF.qSeg = 0.9; piscaJa(0.45, 0.25); CF.frase = 0; if(CF.semG > 3 && Math.random() < 0.45) gestoC('ombros', rnd(0.95, 1.2)); }
      if(o.ouve && !CF.calmo) pulso('p', rnd(0.04, 0.055), rnd(0.45, 0.6), rnd(0.1, 0.25)); };
    /* giro no eixo do corpo (eixo no espaço da raiz), por cima do que o osso já tem; guarda o antes e o depois para desfazer no próximo
       quadro se nenhuma animação escrever no osso (como o olharPara) */
    const vC = new THREE.Vector3(), vC2 = new THREE.Vector3(), qC = new THREE.Quaternion(), qC2 = new THREE.Quaternion(), qC3 = new THREE.Quaternion(), qC4 = new THREE.Quaternion(), qCr = new THREE.Quaternion(), eC = new THREE.Euler(0, 0, 0, 'YXZ');
    const marca = b => { let A = CF.os.get(b); if(!A) CF.os.set(b, A = [new THREE.Quaternion(), new THREE.Quaternion(), false]); if(!A[2]){ A[0].copy(b.quaternion); A[2] = true; } };
    const giraMundo = (b, qW) => { marca(b); b.getWorldQuaternion(qC2); qC2.premultiply(qW); b.parent.getWorldQuaternion(qC3); b.quaternion.copy(qC3.invert().multiply(qC2)); b.updateMatrixWorld(true); };
    const giraCorpo = (b, x, y, z, ang) => { if(!b || Math.abs(ang) < 1e-5) return; vC.set(x, y, z).applyQuaternion(qCr); giraMundo(b, qC.setFromAxisAngle(vC, ang)); };
    const desfazConversa = () => { for(const [b, A] of CF.os){ if(A[2] && b.quaternion.equals(A[1])) b.quaternion.copy(A[0]); A[2] = false; } };
    const braco = (L, k, ab, ante, sup) => { const s = L ? 1 : -1, br = OS[L ? 'bracoL' : 'bracoR'], an = OS[L ? 'antebracoL' : 'antebracoR'], mo = OS[L ? 'maoL' : 'maoR'];
      giraCorpo(br, 1, 0, 0, -0.1*k); giraCorpo(br, 0, 0, 1, s*ab*k); giraCorpo(an, 1, 0, 0, -ante*k);
      if(mo && an && sup){ an.getWorldPosition(vC); mo.getWorldPosition(vC2); vC2.sub(vC); if(vC2.lengthSq() > 1e-10) giraMundo(mo, qC.setFromAxisAngle(vC2.normalize(), -s*sup*k)); giraCorpo(mo, 1, 0, 0, -0.25*k); } };
    const corpoFala = (dt, vel) => { CF.t += dt; CF.vem -= dt; if(CF.vem <= 0){ CF.vem = 0; CF.fala = CF.perg = CF.excl = 0; }
      const on = CF.vem > 0 ? 1 : 0; CF.w += (on - CF.w)*min(1, dt*(on ? 3 : 2)); CF.fs += (CF.fala - CF.fs)*min(1, dt*4); CF.semG += dt;
      if(CF.w < 0.002 && !CF.pulsos.length && !CF.g && CF.sob < 0.002 && Math.abs(CF.gy) + Math.abs(CF.gx) < 1e-4 && EM.quieto) return;
      /* pergunta: o queixo sobe e a cabeça inclina chegando ao fim da frase, e segura um pouco depois do '?' */
      CF.qSeg -= dt; const qA = max(CF.perg ? sK((CF.frac - 0.3)/0.65) : 0, CF.qSeg > 0 ? 1 : 0); if(qA > 0 && CF.q < 0.01) CF.lado = umOu();
      CF.q += (qA - CF.q)*min(1, dt*(qA > CF.q ? 3 : 1.8)); const eA = CF.excl ? sK((CF.frac - 0.4)/0.6) : 0; CF.e += (eA - CF.e)*min(1, dt*3);
      let p = 0, r = 0, y = 0, sb = 0.7*CF.q + 0.4*CF.e;
      for(let i = CF.pulsos.length - 1; i >= 0; i--){ const P = CF.pulsos[i]; P.t += dt; if(P.t >= P.T){ CF.pulsos.splice(i, 1); continue; } if(P.t <= 0) continue;
        const u = P.t/P.T, v = P.A*(u < 0.35 ? sK(u/0.35) : 1 - sK((u - 0.35)/0.65)); if(P.ax === 'p') p += v; else if(P.ax === 'r') r += v; else if(P.ax === 'y') y += v; else if(P.ax === 's') sb += v; }
      /* olhos: piscar na pausa e desvio em frase longa */
      if(CF.pisca >= 0 && (CF.pisca -= dt) < 0 && tP < proxP && tP > 0.7) proxP = tP;
      if(CF.fala) CF.frase += dt; if(CF.fora > 0){ if((CF.fora -= dt) <= 0) CF.ax = CF.ay = 0; }
      else if(!CF.calmo && CF.fala && CF.frase > 1.8 && Math.random() < dt*0.7){ CF.fora = rnd(0.5, 1.1); CF.ay = umOu()*rnd(0.17, 0.27); CF.ax = rnd(0.03, 0.07); CF.frase = -1.2; }
      const kO = min(1, dt/0.07); CF.gx += (CF.ax - CF.gx)*kO; CF.gy += (CF.ay - CF.gy)*kO; CF.hy += (CF.gy*0.3 - CF.hy)*min(1, dt*3);
      /* sobrancelhas */
      CF.sob += (min(1, sb) - CF.sob)*min(1, dt*(sb > CF.sob ? 10 : 4)); for(const [o, i] of sobram) o.morphTargetInfluences[i] = CF.sob + EM.v.sobe;
      if(CF.calmo){ CF.g = null; return; }
      /* cabeça: balanço lento enquanto fala + acenos + pergunta + o olhar que desvia */
      const sw = CF.w*(0.35 + 0.65*CF.fs), t = CF.t;
      p += sw*(0.012*Math.sin(t*1.31) + 0.006*Math.sin(t*2.7 + 1)) - 0.045*CF.q - EM.v.queixo; y += sw*0.016*Math.sin(t*0.73 + 1.3) + CF.hy; r += sw*0.011*Math.sin(t*0.53 + 2) + 0.055*CF.q*CF.lado + EM.v.inclina;
      root.updateWorldMatrix(true, true); root.getWorldQuaternion(qCr);
      if(Math.abs(p) + Math.abs(y) + Math.abs(r) > 1e-5){ qC.setFromEuler(eC.set(p, y, r)); qC.premultiply(qCr).multiply(qC3.copy(qCr).invert());
        for(const [b, f] of olhaOs) giraMundo(b, qC4.identity().slerp(qC, f)); }
      /* braços: um gesto de cada vez, só parado e fora da batalha */
      if(CF.g && (vel > 0.05 || gesto || wBat > 0.01)) CF.g = null;
      if(CF.g){ const G = CF.g; G.t += dt; const u = G.t/G.dur; if(u >= 1) CF.g = null;
        else { const ent = G.tipo === 'ombros' ? 0.25 : 0.3, k = G.A*(u < ent ? sK(u/ent) : u > 0.6 ? 1 - sK((u - 0.6)/0.4) : 1)*(1 + 0.04*Math.sin(G.t*7));
          if(G.tipo === 'mao') braco(G.lado > 0, k, 0.07, 0.7, 0.55);
          else if(G.tipo === 'ambas'){ braco(true, k, 0.09, 0.45, 0.45); braco(false, k, 0.09, 0.45, 0.45); }
          else { if(G.L){ giraCorpo(OS.claviculaL, 0, 0, 1, 0.11*k); braco(true, k, 0.0, 0.35, 0.6); } if(G.R){ giraCorpo(OS.claviculaR, 0, 0, 1, -0.11*k); braco(false, k, 0.0, 0.35, 0.6); } }   /* (o ombro de quem segura algo também fica: subindo, levava o objeto junto) */ } }
      for(const [b, A] of CF.os) if(A[2]) A[1].copy(b.quaternion); };
    /* emoção (o tom da frase, dado pelo jogo a cada quadro: jogo.js, emocaoFala): camadas sutis por cima da conversa. emocao({ sorriso,
       olhos, meio, sobe, inclina, queixo, lado, lembra, baixo, aceno, ritmo, frase, calmo }); sem pedido, volta ao neutro em ~1 s.
       Rosto (também com movimento reduzido): o sorriso de base (forma 'sorriso', que respira devagar, ±8%), os olhos que se apertam
       com ele (forma 'bochecha' e um pouco de 'piscar_meio'), o meio da sobrancelha ('sobrancelha_meio') e a sobrancelha inteira
       ('sobrancelha', somada à da conversa). Cabeça e olhar (não com movimento reduzido): inclinação para o lado sorteado na frase,
       o queixo, e o olhar que desvia ao lembrar (no começo de parte das frases, conforme lembra: para cima e para o lado, ou para
       baixo no tom triste; a cabeça acompanha um terço, como no desvio da frase longa). Acenos (batidaTom): a força e a frequência
       vêm do tom e o tipo varia (aceno, inclinação rápida, meia virada, só a sobrancelha ou nada), em vez de um aceno a cada ênfase. */
    const emoMeio = [], emoBoch = []; root.traverse(o => { const d = o.isMesh && o.morphTargetDictionary; if(d && d.sobrancelha_meio != null) emoMeio.push([o, d.sobrancelha_meio]); if(d && d.bochecha != null) emoBoch.push([o, d.bochecha]); });
    const EMV = ['sorriso', 'olhos', 'meio', 'sobe', 'inclina', 'queixo'];
    const EM = { vem:0, on:false, quieto:true, a:{}, v:{}, s:0, aceno:1, ritmo:1, lembra:0, baixo:0, calmo:false, frase:-1, t:-1, d:null };   /* t < 0: a fase da respiração do sorriso só é sorteada quando a emoção liga (não gasta sorteio na carga) */
    for(const n of EMV) EM.a[n] = EM.v[n] = 0;
    const emocao = o => { if(!o) return; EM.vem = 0.3; EM.on = true; if(EM.t < 0) EM.t = Math.random()*20; for(const n of EMV) EM.a[n] = o[n] || 0; EM.a.inclina *= o.lado || 1;
      EM.aceno = o.aceno ?? 1; EM.ritmo = o.ritmo ?? 1; EM.lembra = o.lembra || 0; EM.baixo = o.baixo || 0; EM.calmo = !!o.calmo;
      if(o.frase != null && o.frase !== EM.frase){ EM.frase = o.frase;
        if(!EM.calmo && Math.random() < EM.lembra){ const cima = max(0, -EM.baixo), baixo = max(0, EM.baixo);
          EM.d = { em:rnd(0.12, 0.45), dur:rnd(0.7, 1.5), ay:umOu()*rnd(0.14, 0.26), ax:baixo*rnd(0.07, 0.11) - cima*rnd(0.05, 0.09) + (1 - baixo - cima)*rnd(-0.02, 0.04) }; } } };
    const emocaoP = dt => { if((EM.vem -= dt) <= 0){ EM.vem = 0; if(EM.on){ EM.on = false; for(const n of EMV) EM.a[n] = 0; EM.frase = -1; EM.d = null; EM.aceno = EM.ritmo = 1; } }
      if(EM.quieto && !EM.on) return;
      let q = !EM.on; for(const n of EMV){ EM.v[n] += (EM.a[n] - EM.v[n])*min(1, dt*(EM.on ? 2.2 : 1.5)); if(Math.abs(EM.v[n]) > 1e-3) q = false; }
      if(q) for(const n of EMV) EM.v[n] = 0; EM.quieto = q;
      EM.t += dt; EM.s = max(0, EM.v.sorriso*(1 + 0.08*Math.sin(EM.t*0.9) + 0.04*Math.sin(EM.t*2.3 + 1)));
      for(const [o, i] of emoMeio) o.morphTargetInfluences[i] = max(0, EM.v.meio); for(const [o, i] of emoBoch) o.morphTargetInfluences[i] = max(0, EM.v.olhos);
      if(EM.d && !CF.calmo){ const d = EM.d; if((d.em -= dt) <= 0){ if(CF.fora <= 0){ CF.fora = d.dur; CF.ax = d.ax; CF.ay = d.ay; CF.frase = -1.2; } EM.d = null; } } };   /* (o desvio é o da frase longa: corpoFala) */
    const batidaTom = (b, m) => { const r = Math.random(), pN = min(0.85, 0.5*EM.ritmo), T = 1/Math.sqrt(EM.ritmo), A = m*EM.aceno;
      if(r < pN) pulso('p', A*(0.02 + 0.028*b)*rnd(0.7, 1.3), rnd(0.24, 0.38)*T);                                   /* aceno, com força sorteada */
      else if(r < pN + 0.14) pulso('r', A*umOu()*rnd(0.014, 0.024), rnd(0.4, 0.6)*T);                               /* inclinação rápida */
      else if(r < pN + 0.24) pulso('y', A*umOu()*rnd(0.012, 0.02), rnd(0.45, 0.65)*T);                              /* meia virada */
      else if(r < pN + 0.36) pulso('s', rnd(0.3, 0.5), 0.55);                                                        /* só a sobrancelha */
      if(b > 0.75 && Math.random() < 0.3) pulso('s', 0.4, 0.6);
      if(b > 0.7 && CF.semG > 4.5 && CF.fala && Math.random() < 0.3*EM.ritmo) gestoC(Math.random() < 0.6 ? 'mao' : 'ambas', rnd(1.3, 1.7)); };
    const atualizar = (dt, vel) => { pw +=((vel > 0.05 ? 1 : 0) - pw)*min(1, dt*8); pc += (lim((vel/fv - 1.9)/0.8, 0, 1) - pc)*min(1, dt*5);
      const fA = lim(vel/passadaA, 0.5, 2.2), fC = lim(vel/passadaC, 1.1, 1.9); fase = (fase + dt*(fA + (fC - fA)*pc)) % 1;
      aA.time = fase*durA; aA.setEffectiveWeight(pw*(1 - pc)); aC.time = fase*durC; aC.setEffectiveWeight(pw*pc); aP.setEffectiveWeight(1 - pw); mixer.update(dt); desfazConversa(); posturas(dt); olharPara(dt); emocaoP(dt); corpoFala(dt, vel); piscar(dt); olhar(dt); falarP(dt); sorrir(dt); balanca(dt, vel); };
    /* postura(true/false) entra e sai da posição de batalha; gesto('lancar'|'chamar') devolve uma promessa que resolve no instante em que a cápsula sai da mão */
    /* fios finos: prepararFios(urgente) gera em fatias (o jogo pede antes de um close), fiosAgora() gera tudo já (visualizador), liberarFios() solta a memória */
    /* sorrir(seg, nivel = 1): sorri por seg segundos; nivel (0..1) só vale com o sorriso marcado (ROSTO_FORTE): 0,5 = boca fechada, 1 = aberto; msSorr: o custo dele na carga */
    /* falar(v): abertura da boca neste quadro (0..1), ou a articulação { abre, bico, estica, aperta, morde } (0..1 cada); olharPara(ponto do mundo): vira a cabeça para lá neste quadro; msFala: o custo da forma na carga */
    /* conversa({ fala, pergunta, exclama, frac, batida, fim, ouve, calmo, bracos }): o corpo na conversa neste quadro (ver corpoFala); msSob: o custo da forma 'sobrancelha' na carga */
    const inst = { root, atualizar, fv, sorrir:(seg, nivel = 1) => { if(!sorriF.length) nivel = 1; nivelS = tSorr > 0 ? max(nivelS, nivel) : nivel; tSorr = max(tSorr, seg); }, temSorriso:sorri.length > 0, falar, temFala:falam.length > 0, temArticula:artic.length > 0, msFala, msSorr,
      olharPara:v => { olhaP = v ? vOl.copy(v) : null; },
      conversa, msSob, emocao, msEmo, emocaoEstado:() => EM.on || !EM.quieto ? { s:+EM.s.toFixed(3), ...Object.fromEntries(EMV.map(n => [n, +EM.v[n].toFixed(4)])), frase:EM.frase } : null,
      prepararFios:(urg, prio) => F.pedir(urg, prio), fiosAgora:() => { const p = F.pedir(); if(p.agora) p.agora(); return p; }, liberarFios:() => F.liberar(), fiosProntos:() => F.pronto || !F.lista.length,
      postura:on => { alvoBat = on ? 1 : 0; }, mao:v => OS.maoR ? OS.maoR.getWorldPosition(v) : null, gesto:(tipo, dur = tipo === 'lancar' ? 0.85 : 0.7) => { gesto = { tipo, t:0, dur }; return new Promise(r => setTimeout(r, dur*(tipo === 'lancar' ? 0.55 : 0.3)*1000)); } };
    root.userData.inst = inst; mixer.update(0); ok(inst); }, erro); })));
}
}
