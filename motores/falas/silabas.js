/* ===== Sílabas, tônicas, frases e páginas (português) =====
   A base da sincronia da boca (boca.js) e da escrita (escrita.js). Puro: sem DOM, sem relógio, sem sorteio.
   silabas(texto) → [{ i, pausa, o, v, v2 }]: i é a posição da vogal no texto; o, v e v2 são formas de boca
   { abre, bico, estica, aperta, morde } (0..1) do ataque (a consoante), da vogal e da segunda vogal do ditongo; pausa (s) vem da
   pontuação logo depois (0,12 na vírgula, 0,28 no ponto). */
import { semMarcas } from './marcas.js';
const { max } = Math;

/* a boca de cada vogal: [abre, bico, estica] */
export const VOGAL = { a:[1, 0, 0.05], 'á':[1, 0, 0.05], 'à':[1, 0, 0.05], 'â':[0.75, 0, 0.05], 'ã':[0.7, 0.05, 0], e:[0.55, 0, 0.5], 'é':[0.7, 0, 0.35], 'ê':[0.5, 0, 0.55],
  i:[0.35, 0, 0.9], 'í':[0.38, 0, 0.9], o:[0.55, 0.65, 0], 'ó':[0.7, 0.45, 0], 'ô':[0.48, 0.8, 0], 'õ':[0.5, 0.7, 0], u:[0.3, 1, 0], 'ú':[0.32, 1, 0] };
export const LETRA = /[a-zà-öø-ÿ]/i, BOCA0 = { abre:0, bico:0, estica:0, aperta:0, morde:0 };
/* separa em sílabas pelo núcleo vocálico: o ataque é a consoante (ou o grupo pr, bl, ch, lh, nh, qu, gu) logo antes da vogal.
   m, b, p fecham e apertam os lábios; f, v põem o lábio de baixo sob os dentes; s, z, x, j, ç, ch (e c, g antes de e, i) esticam;
   t, d, n, l, r abrem pouco. O bico e o sorriso da vogal já aparecem na consoante. */
export function silabas(tx){ const t = tx.toLowerCase(), S = [], vog = j => VOGAL[t[j]] != null && !(t[j] === 'u' && /[qg]/.test(t[j - 1] || '') && VOGAL[t[j + 1]] != null);   /* (o u de que/gui não soa) */
  let on = '';
  for(let j = 0; j < t.length; j++){ const ch = t[j];
    if(vog(j)){ let v2 = null; const b = t[j + 1];   /* ditongo decrescente (ai, ei, oi, ui, au, eu, iu, ou, ão, õe, ãe): a segunda vai junto */
      if(vog(j + 1) && b !== ch && ((b === 'i' || b === 'u') || (/[ãõ]/.test(ch) && /[oe]/.test(b)))){ v2 = b; j++; }
      const c = on.length > 1 && /^([pbtdcgfv][rl]|ch|lh|nh|qu|gu)$/.test(on.slice(-2)) ? on.slice(-2) : on.slice(-1), c0 = c[0] || '', c1 = c[1] || t[j - (v2 ? 1 : 0)] || '', V = VOGAL[ch];
      let o = { abre:0.25, bico:0, estica:0, aperta:0, morde:0 };
      if(!c) o.abre = V[0]*0.5;                                                                     /* sílaba que começa na vogal */
      else if(/[mbp]/.test(c0)) o = { abre:0, bico:0, estica:0, aperta:1, morde:0 };
      else if(/[fv]/.test(c0)) o = { abre:0.08, bico:0, estica:0, aperta:0, morde:1 };
      else if(/[szxjç]/.test(c0) || c === 'ch' || /[cg]/.test(c0) && /[eéêií]/.test(c1)) o = { abre:0.12, bico:0, estica:0.4, aperta:0, morde:0 };
      else if(/[tdnlr]/.test(c0)) o.abre = 0.22;
      o.bico = max(o.bico, V[1]*0.6); o.estica = max(o.estica, V[2]*0.4);                             /* o bico e o sorriso da vogal já na consoante */
      const W2 = v2 && VOGAL[v2];
      S.push({ i:j, pausa:0, o, v:{ abre:V[0], bico:V[1], estica:V[2], aperta:0, morde:0 }, v2:W2 && { abre:(V[0] + W2[0])*0.5, bico:W2[1], estica:W2[2], aperta:0, morde:0 } }); on = ''; }
    else if(LETRA.test(ch)) on += ch;
    else { on = ''; const p = ',;:'.includes(ch) ? 0.12 : '.!?…'.includes(ch) ? 0.28 : 0; if(p && S.length) S[S.length - 1].pausa = max(S[S.length - 1].pausa, p); } }
  return S; }

/* força de cada sílaba pela tônica da palavra: acento gráfico (ou til); sem ele, a penúltima nas palavras em a, e, o (com s), em, ens,
   am, e a última nas outras; monossílabo átono (artigo, preposição, pronome) fraco. { p: peso, ini: começa a palavra, fim: última
   palavra antes de ponto, '!' ou '?' } */
export const ATONAS = new Set('a o e as os de do da dos das em no na nos nas num numa um uns que se me te lhe lhes vos por pra pro com sem ou mas meu teu seu'.split(' '));
export function pesosFala(S, tx){ const t = tx.toLowerCase(), W = S.map(() => ({ p:1, ini:false, fim:false })), n = S.length;
  for(let a = 0; a < n;){ let b = a + 1; while(b < n && !/[^a-zà-öø-ÿ]/.test(t.slice(S[b - 1].i + 1, S[b].i))) b++;   /* a palavra: S[a..b) */
    let i0 = S[a].i, i1 = S[b - 1].i; while(i0 > 0 && LETRA.test(t[i0 - 1])) i0--; while(i1 + 1 < t.length && LETRA.test(t[i1 + 1])) i1++;
    const p = t.slice(i0, i1 + 1), m = b - a; let ton = -1;
    const ac = p.search(/[áéíóúâêô]/), ti = ac < 0 ? p.search(/[ãõ]/) : ac;
    if(ti >= 0){ for(let k = a; k < b; k++) if(S[k].i >= i0 + ti){ ton = S[k].i === i0 + ti || (S[k].v2 && S[k].i - 1 === i0 + ti) ? k : max(a, k - 1); break; } if(ton < 0) ton = b - 1; }
    else ton = m > 1 && /([aeo]s?|em|ens|am)$/.test(p) ? b - 2 : b - 1;
    const fim = /^\s*[.!?…]/.test(t.slice(i1 + 1));
    for(let k = a; k < b; k++){ W[k].ini = k === a; W[k].p = m === 1 ? (ATONAS.has(p) ? 0.82 : 1.05) : k === ton ? 1.12 : k < ton ? 0.92 : 0.72;
      if(fim){ W[k].fim = true; W[k].p *= 0.85; } }
    a = b; }
  return W; }

export const ACENTO = /[áéíóúâêôãõà]/i;
/* as frases do texto: [início, fim (o índice da pontuação), pontuação] */
export function frasesDe(tx){ const L = []; let a = 0; for(let i = 0; i < tx.length; i++) if('.!?…'.includes(tx[i]) && !'.!?…'.includes(tx[i + 1] || ' ')){ L.push([a, i, tx[i]]); a = i + 1; }
  if(a < tx.length) L.push([a, tx.length, '']); return L; }

/* páginas: um texto com mais de 230 letras (sem marcas e sem tags) é cortado em frases, em páginas de até ~210 letras */
export function paginasDe(html){ const so = h => semMarcas(h.replace(/<[^>]+>/g, '')); if(so(html).length <= 230) return [html];
  const partes = html.match(/[^.!?…]+[.!?…]+["”»)]*\s*|[^.!?…]+$/g) || [html], out = []; let cur = '';
  for(const p of partes){ if(cur && so(cur + p).length > 210){ out.push(cur.trim()); cur = p; } else cur += p; } if(cur.trim()) out.push(cur.trim()); return out; }

/* a chave de uma página no índice de vozes: minúsculas, espaços juntos */
export const chaveVoz = t => String(t).toLowerCase().split(/\s+/).filter(Boolean).join(' ');
