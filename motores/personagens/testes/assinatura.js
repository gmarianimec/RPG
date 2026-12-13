/* Assinatura de um objeto 3D para comparar dois motores: por malha (na ordem do percurso), o nome, o tipo do material, as contagens e a
   soma de cada atributo e de cada forma (morph), e o número de instâncias com a soma das matrizes. Somas em float64, arredondadas. */
const r = v => Math.round(v*1e4)/1e4;
function soma(at){ if(!at) return null; let s = 0, a = 0; const n = at.count*at.itemSize, d = at.array; for(let i = 0; i < n; i++){ s += d[i]; a += Math.abs(d[i]); } return [at.count, r(s), r(a)]; }
export function assinatura(raiz){ const out = [];
  raiz.updateMatrixWorld(true);
  raiz.traverse(o => { if(!o.isMesh && !o.isLine && !o.isPoints && !o.isSprite) return; const g = o.geometry, ms = [].concat(o.material || []);
    const e = { n:o.name, t:o.type, m:ms.map(m => m && (m.type + ':' + (m.name || ''))).join('|') };
    if(g){ e.a = {}; for(const [k, at] of Object.entries(g.attributes)) e.a[k] = soma(at); if(g.index) e.i = soma(g.index);
      if(g.morphAttributes && g.morphAttributes.position) e.f = g.morphAttributes.position.map(at => [at.name, ...soma(at)]); }
    if(o.isInstancedMesh){ e.k = o.count; e.im = soma(o.instanceMatrix); }
    const p = o.getWorldPosition(new o.position.constructor()); e.p = [r(p.x), r(p.y), r(p.z)]; out.push(e); });
  return out; }
/* diferenças entre duas assinaturas (lista de textos; vazia = iguais) */
export function compara(A, B){ const d = []; if(A.length !== B.length) d.push('malhas: ' + A.length + ' × ' + B.length);
  for(let i = 0; i < Math.min(A.length, B.length); i++){ const a = JSON.stringify(A[i]), b = JSON.stringify(B[i]); if(a !== b) d.push('#' + i + ' ' + (A[i].n || '') + ': ' + a.slice(0, 300) + ' ≠ ' + b.slice(0, 300)); }
  return d; }
