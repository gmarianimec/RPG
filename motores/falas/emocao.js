/* ===== Emoção na fala =====
   Cada frase de uma página pode ter uma expressão (as de marcas.js: EXPRESSOES), uma intensidade 0..1 e um tom (nuance livre).
   emocaoDe(expressão, intensidade, tom) dá os números que dirigem quem fala: sorriso, olhos (apertam), meio (sobrancelha de dentro),
   sobe (sobrancelha; < 0 baixa), inclina e queixo (rad; > 0 sobe), lembra (chance de o olhar desviar), baixo (para onde: 1 baixo,
   −1 cima), aceno e ritmo (força e frequência dos acenos), fala (falar sorrindo: boca.js, bocaTom); vel e pausa: a gravação
   (ferramentas/voz/gera.py: velocidade do sintetizador na frase e silêncio depois dela, s). A intensidade escala o que mexe (e
   aproxima aceno, ritmo e vel de 1 e a pausa de 0,35 s); TONS somam por cima.
   emocaoFala(EMO, D, meta, aleatorio) escolhe, a cada quadro, a emoção da frase que está sendo dita; conversaDe(CONV, D, dt, o,
   aleatorio) dá os eventos do corpo na conversa (acenos, batidas, fim de frase). Os dois servem a qualquer desenho: um avatar 3D
   (avatar.js: emocao, conversa) ou quadros de um sprite. */
import { frasesDe, LETRA, ACENTO } from './silabas.js';
const { min, max, floor } = Math;

export const EMOCOES = {
  calma:    { sorriso:0.06, olhos:0.05, meio:0,    sobe:0,     inclina:0.02,  queixo:0,      lembra:0.15, baixo:0,    aceno:0.9,  ritmo:0.9,  fala:0,    vel:1,    pausa:0.38 },
  paz:      { sorriso:0.3,  olhos:0.5,  meio:0.1,  sobe:0,     inclina:0.04,  queixo:0.005,  lembra:0.2,  baixo:0.4,  aceno:0.7,  ritmo:0.7,  fala:0.2,  vel:0.95, pausa:0.5 },
  sorriso:  { sorriso:0.5,  olhos:0.45, meio:0,    sobe:0.1,   inclina:0.04,  queixo:0.01,   lembra:0.15, baixo:0,    aceno:1.05, ritmo:1.05, fala:0.45, vel:1,    pausa:0.38 },
  riso:     { sorriso:0.85, olhos:0.75, meio:0,    sobe:0.3,   inclina:0.07,  queixo:0.02,   lembra:0.1,  baixo:-0.3, aceno:1.3,  ritmo:1.3,  fala:0.6,  vel:1.04, pausa:0.32 },
  surpresa: { sorriso:0.1,  olhos:0,    meio:0.2,  sobe:0.9,   inclina:0.02,  queixo:0.03,   lembra:0.05, baixo:0,    aceno:0.8,  ritmo:1.1,  fala:0,    vel:1.03, pausa:0.35 },
  tristeza: { sorriso:0,    olhos:0,    meio:0.75, sobe:-0.1,  inclina:0.04,  queixo:-0.04,  lembra:0.8,  baixo:1,    aceno:0.5,  ritmo:0.6,  fala:0,    vel:0.92, pausa:0.55 },
  raiva:    { sorriso:0,    olhos:0.15, meio:0,    sobe:-0.6,  inclina:0,     queixo:-0.02,  lembra:0,    baixo:0,    aceno:1.4,  ritmo:1.1,  fala:0,    vel:1.03, pausa:0.35 },
  receio:   { sorriso:0,    olhos:0,    meio:0.8,  sobe:0.2,   inclina:0.03,  queixo:-0.015, lembra:0.3,  baixo:0.6,  aceno:0.75, ritmo:1.1,  fala:0,    vel:0.97, pausa:0.45 },
  firmeza:  { sorriso:0.06, olhos:0.12, meio:0,    sobe:-0.25, inclina:0,     queixo:0.012,  lembra:0,    baixo:0,    aceno:1.3,  ritmo:0.8,  fala:0,    vel:0.97, pausa:0.45 },
  duvida:   { sorriso:0,    olhos:0.1,  meio:0.35, sobe:0.3,   inclina:0.08,  queixo:0,      lembra:0.5,  baixo:-0.6, aceno:0.7,  ritmo:0.8,  fala:0,    vel:0.96, pausa:0.45 },
  vergonha: { sorriso:0.2,  olhos:0.2,  meio:0.4,  sobe:0,     inclina:0.05,  queixo:-0.04,  lembra:0.7,  baixo:1,    aceno:0.6,  ritmo:0.8,  fala:0.15, vel:0.95, pausa:0.42 } };
export const TONS = {   /* nuances (metadados da fala: tom), somadas à expressão já com a intensidade */
  carinho:    { meio:0.25, inclina:0.03, olhos:0.1, aceno:-0.15, ritmo:-0.2, vel:-0.03, pausa:0.04 },
  animo:      { sobe:0.2, aceno:0.2, ritmo:0.2, vel:0.03, pausa:-0.04 },
  brincadeira:{ sorriso:0.1, inclina:0.04, lembra:0.2, baixo:-0.5, ritmo:0.1 },
  orgulho:    { queixo:0.03, lembra:0.5, baixo:-1 },
  saudade:    { sorriso:0.15, meio:0.2, lembra:0.4, baixo:0.5, ritmo:-0.2, vel:-0.02, pausa:0.05 },
  alivio:     { sorriso:0.22, olhos:0.15 },
  lembranca:  { lembra:0.5, baixo:0.6 } };
export const ROSTO_EMO = ['sorriso', 'olhos', 'meio', 'sobe', 'inclina', 'queixo', 'lembra', 'fala'];
export function emocaoDe(e, i, tom){ const B = EMOCOES[e] || EMOCOES.calma, N = TONS[tom] || {}, o = {}; i = Math.max(0, Math.min(1, i ?? 0.6));
  for(const n of ROSTO_EMO) o[n] = B[n]*i; o.baixo = B.baixo; for(const n of ['aceno', 'ritmo', 'vel']) o[n] = 1 + (B[n] - 1)*i; o.pausa = 0.35 + (B.pausa - 0.35)*i;
  for(const n in N) o[n] = (o[n] || 0) + N[n]; o.baixo = Math.max(-1, Math.min(1, o.baixo)); o.lembra = Math.min(1, o.lembra); return o; }

/* ---------- a emoção da frase que está sendo dita ----------
   EMO: um objeto vazio guardado por quem chama (estado de apresentação). D: o de boca.js ({ fala, escreve }). meta: os metadados
   da página ({ frases:[{ e, i, tom }] }, uma por frase), uma função texto → metadados, ou null (então valem as marcas [expressão]
   do texto, com intensidade 0,6). A expressão troca quando a fala chega à frase (já na pausa do ponto da anterior: o rosto vem
   antes da palavra) e numa marca no meio da frase. A cada troca, um sorteio de força (0,85–1,15) e de lado.
   Devolve a emoção de agora (e põe em D.tom, que a boca usa) ou null sem página. */
export function emocaoFala(EMO, D, meta, o = {}){ const aleatorio = o.aleatorio || Math.random;
  const F = D && D.fala, E = F && F.E || D && D.escreve;
  if(!E){ EMO.E = null; if(D) D.tom = null; return null; }
  if(EMO.E !== E){ EMO.E = E; EMO.fr = frasesDe(E.txt); const m = typeof meta === 'function' ? meta(E.txt) : meta; EMO.meta = m && m.frases || null; EMO.k = ''; EMO.n = EMO.n || 0; }
  /* a frase de agora pelo relógio da boca; na pausa depois do ponto, já a seguinte */
  const c = F ? (F.k < 0 ? 0 : F.k >= F.S.length ? E.total : F.S[F.k].i + 1) : E.c, fr = EMO.fr;
  let i = fr.findIndex(f => c <= f[1]); if(i < 0) i = fr.length - 1;
  if(F && F.espera > 0 && i < fr.length - 1 && !/[aeiouà-öø-ÿ]/i.test(E.txt.slice(c, fr[i][1]))) i++;
  /* a marca [expressão] mais recente até aqui (a de dentro da frase de agora troca a expressão no ponto dela) */
  const ini = fr[i][0] + (E.txt.slice(fr[i][0]).length - E.txt.slice(fr[i][0]).trimStart().length), lim = i > EMO.fr.findIndex(f => c <= f[1]) ? ini : c;
  let mk = null; for(const m of E.marcas) if(m.at <= lim) mk = m;
  const M = EMO.meta && EMO.meta[min(i, EMO.meta.length - 1)], dentro = mk && mk.at > ini;
  const e = M ? (dentro ? mk.e : M.e) : (mk ? mk.e : 'calma'), it = M ? M.i : 0.6, tom = M && !dentro ? M.tom : null, chave = i + '|' + e;
  if(chave !== EMO.k){ EMO.k = chave; const k = 0.85 + aleatorio()*0.3, x = EMO.o = emocaoDe(e, it*k, tom);
    x.e = e; x.tom = tom; x.frase = ++EMO.n; x.lado = aleatorio() < 0.5 ? -1 : 1; x.calmo = !!o.calmo; }
  D.tom = EMO.o; return EMO.o; }

/* ---------- o corpo na conversa ----------
   Lê a fala (D.fala, o relógio da boca; sem ele, a escrita D.escreve) e diz, por quadro, se está falando, se a frase de agora é
   pergunta ou exclamação e quanto dela já foi, e os eventos do quadro: batida (sílaba forte: começo de palavra longa ou acentuada,
   no máximo uma a cada 0,3 s) e fim (pontuação: ',', '.', '!' ou '?'). Pular o texto só conta a última pontuação.
   CONV: objeto guardado por quem chama ({} no começo). o: { calmo, bracos (há espaço para gesto de mão), ouvinte (há alguém
   ouvindo), aleatorio }. Devolve { fala, batida, fim, calmo, bracos, pergunta, exclama, frac, ouveAcena } ou null sem página:
   ouveAcena diz se quem ouve acena neste fim de frase (60% das vezes). */
export function conversaDe(CONV, D, dt, o = {}){ const aleatorio = o.aleatorio || Math.random;
  if(CONV.tb == null) CONV.tb = 1;
  const ev = { fala:0, batida:0, fim:'', calmo:!!o.calmo, bracos:o.bracos !== false }; CONV.tb += dt;
  const corre = (E, a, b) => { const tx = E.txt, i0 = floor(a), i1 = floor(b); if(i1 <= i0) return;
    if(i1 - i0 > 12){ for(let j = i1 - 1; j >= i0; j--){ const ch = tx[j]; if(ch === ' ' || ch === '\n') continue; if(',;:'.includes(ch)) ev.fim = ','; else if('.!?…'.includes(ch)) ev.fim = ch === '…' ? '.' : ch; break; } return; }
    for(let j = i0; j < i1; j++){ const ch = tx[j];
      if(LETRA.test(ch) && !LETRA.test(tx[j - 1] || ' ')){ let k = j; while(k < tx.length && LETRA.test(tx[k])) k++; const w = tx.slice(j, k), n = w.length, ac = ACENTO.test(w);
        if((n >= 5 || ac || (n >= 3 && aleatorio() < 0.25)) && CONV.tb > 0.3){ ev.batida = max(ev.batida, min(1, 0.45 + n*0.07 + (ac ? 0.15 : 0))); CONV.tb = 0; } }
      else if(',;:'.includes(ch) && !ev.fim) ev.fim = ',';
      else if('.!?…'.includes(ch) && !'.!?…'.includes(tx[j + 1] || ' ')) ev.fim = ch === '…' ? '.' : ch; } };
  const F = D && D.fala, E = F && F.E || D && D.escreve;
  if(!E && !CONV.E) return null;
  const falaC = F ? (F.k < 0 ? 0 : F.k >= F.S.length || F.tFim >= 2 ? E.total : F.S[F.k].i + 1) : E && E.c;
  if(CONV.E && CONV.E !== E){ corre(CONV.E, CONV.c, CONV.E.total); CONV.E = null; }
  if(E){ if(CONV.E !== E){ CONV.E = E; CONV.c = 0; CONV.fr = frasesDe(E.txt); } corre(E, CONV.c, falaC); CONV.c = max(CONV.c, falaC);
    const c = floor(falaC), f = CONV.fr.find(f => c <= f[1]) || CONV.fr[CONV.fr.length - 1];
    if(f){ ev.pergunta = f[2] === '?'; ev.exclama = f[2] === '!'; ev.frac = (falaC - f[0])/max(1, f[1] - f[0]); }
    ev.fala = (F ? F.k < F.S.length && F.tFim < 2 && !(F.espera > 0) : E.c < E.total && !(E.pausa > 0)) ? 1 : 0; }
  ev.ouveAcena = !!o.ouvinte && '.!?'.includes(ev.fim || '-') && aleatorio() < 0.6;
  return ev; }
