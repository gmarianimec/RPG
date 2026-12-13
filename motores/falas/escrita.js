/* ===== A escrita de uma página =====
   novaEscrita(pagina) → E: { txt, total, c, pausa, som, marcas, mk }. A página pode ter marcas [expressão] e tags simples; o texto
   visível (E.txt) é o que se escreve. passoEscrita(E, dt) anda a escrita a 62 letras/s, parando 0,12 s depois de vírgula, ponto e
   vírgula ou dois-pontos e 0,28 s depois de ponto, '!', '?' ou reticências (seguidos de espaço). Devolve { letra, rostos }:
   letra = hora do tique de máquina de escrever (a cada 0,07 s enquanto escreve), rostos = as expressões cujas marcas a escrita
   acabou de passar, na ordem. Com voz gravada, quem anda a escrita é vozEscrita (o áudio), e não o relógio. Puro: sem DOM. */
import { lerMarcas } from './marcas.js';
const { min, max, floor } = Math;

export function novaEscrita(pagina){ const { txt, marcas } = lerMarcas(pagina);
  return { txt, total:txt.length, c:0, som:0, pausa:0, marcas, mk:0 }; }

/* as expressões que a escrita já passou desde a última chamada */
export function rostosPassados(E){ const r = []; while(E.mk < E.marcas.length && E.marcas[E.mk].at <= E.c) r.push(E.marcas[E.mk++].e); return r; }

export function passoEscrita(E, dt){
  if(E.pausa > 0) E.pausa -= dt;
  else { const c0 = floor(E.c); E.c = min(E.total, E.c + dt*62);
    for(let j = c0; j < floor(E.c); j++){ const ch = E.txt[j], seg = E.txt[j + 1]; if(j + 1 >= E.total || !(seg === ' ' || seg === '\n')) continue;
      const p = ',;:'.includes(ch) ? 0.12 : '.!?…'.includes(ch) ? 0.28 : 0; if(p){ E.c = j + 1; E.pausa = p; break; } } }
  const rostos = rostosPassados(E);
  let letra = false; if((E.som += dt) > 0.07 && E.c < E.total && !(E.pausa > 0)){ E.som = 0; letra = true; }
  return { letra, rostos }; }

/* a escrita acompanha o áudio, 80 ms à frente: entre o começo de uma sílaba e o da seguinte, as letras entre as duas (V: voz.js) */
export function vozEscrita(V, E){ const t = V.t + 0.08, s3 = V.R.s, S = V.S, n = S.length; let k = V.kc;
  while(k + 1 < n && s3[3*(k + 1)]/100 <= t) k++; V.kc = k; if(k < 0) return;
  const a = S[k].i, ta = s3[3*k]/100, b = k + 1 < n ? S[k + 1].i : E.total, tb = (k + 1 < n ? s3[3*(k + 1)] : s3[3*k + 2])/100;
  E.c = max(E.c, min(E.total, a + (b - a)*min(1, max(0, (t - ta)/max(0.01, tb - ta))))); if(V.fim) E.c = E.total; }
