/* ===== Voz gravada =====
   O índice de vozes (ferramentas/voz/gera.py escreve) é { chave: { a, d, s, e } }, com a chave de silabas.js (chaveVoz: o texto
   visível da página em minúsculas, espaços juntos): a é o arquivo sem extensão (.webm Opus, .mp3 de reserva), d a duração (s),
   s por sílaba de silabas() [início, início da vogal, fim] em centésimos de segundo, e o envelope do áudio a 100 Hz, 0..35 em
   base 36. Uma página com gravação toca o áudio, e a boca (boca.js), a escrita (escrita.js: vozEscrita) e o corpo seguem o
   relógio do áudio em vez do relógio de sílabas. Se as sílabas da página não casam com o índice (o texto mudou e o áudio não
   foi refeito), a página fica sem voz.
   vozDaPagina e passoVoz são puros (o relógio vem do tocador ou, simulado, do dt). criarTocadorVoz é a parte do navegador
   (WebAudio): só toca depois de um gesto do jogador; se a gravação não chega em 0,8 s, a página segue sem ela. */
import { silabas } from './silabas.js';
const { max } = Math;

/* a voz da página E (escrita.js), ou null: R é a entrada do índice; tocador: o de criarTocadorVoz, ou null para simular (o relógio
   anda com o dt, sem som: serve para teste e para quem não quer áudio mas quer a boca no tempo da gravação) */
export function vozDaPagina(R, E, tocador = null){ if(!R || !E) return null; const S = silabas(E.txt); if(R.s.length !== 3*S.length) return null;
  const env = new Float32Array(R.e.length); for(let i = 0; i < env.length; i++) env[i] = parseInt(R.e[i], 36)/35;
  return { R, E, S, env, t:0, vivo:false, fim:false, espera:0, kc:-1, sim:!tocador, P:tocador ? tocador.carregar(R.a) : null, fonte:null, t0:0, tocador }; }

/* por quadro: começa o áudio quando a gravação está pronta e anda o relógio (V.t, s); V.vivo: tocando. Devolve false quando a voz
   desistiu (som desligado, gravação que não veio): quem chama tira a voz da página (pararVoz) e segue sem ela. */
export function passoVoz(V, dt){ const T = V.tocador;
  if(T && !T.ligado()) return false;                                                                 /* som desligado no meio: segue sem a voz */
  if(!V.vivo){ if(V.sim){ V.vivo = true; V.t = 0; return true; }
    const ac = T.contexto(); if(V.P.falhou || !ac || (V.espera += dt) > 0.8) return false;               /* não chegou: a página segue sem a voz */
    if(!V.P.b || ac.state !== 'running') return true;
    V.fonte = T.tocar(V.P.b, () => { V.fim = true; }); V.t0 = ac.currentTime; V.vivo = true; V.t = 0; return true; }
  if(V.sim) V.t += dt; else { const ac = T.contexto(); V.t = max(V.t, ac.currentTime - V.t0 - (ac.outputLatency || ac.baseLatency || 0)); }
  if(V.t >= V.R.d) V.fim = true;
  return true; }

export function pararVoz(V){ if(V && V.fonte){ try{ V.fonte.stop(); }catch(e){} V.fonte.disconnect(); V.fonte = null; } }

/* o tocador do navegador. o: { base (pasta das gravações, com / no fim), ligado: () => bool (o botão de som do jogo; padrão: sempre) }.
   { destravar() (chame num gesto: pointerdown/keydown), ligado(), contexto(), carregar(a), tocar(buffer, aoAcabar) → fonte, volume(v) } */
export function criarTocadorVoz(o = {}){ const base = o.base || '', som = o.ligado || (() => true);
  const VOZ = { ac:null, g:null, buf:{}, gesto:false };
  function contexto(){ if(VOZ.ac == null){ try{ const AC = globalThis.AudioContext || globalThis.webkitAudioContext; const ac = new AC(); VOZ.g = ac.createGain(); VOZ.g.connect(ac.destination); VOZ.ac = ac; }catch(e){ VOZ.ac = false; } }
    if(VOZ.ac && VOZ.ac.state === 'suspended') VOZ.ac.resume().catch(() => {}); return VOZ.ac || null; }
  /* a gravação decodificada (uma vez por arquivo): { b:AudioBuffer } quando pronta, { falhou:true } se nem o .webm nem o .mp3 servirem */
  function carregar(a){ if(VOZ.buf[a]) return VOZ.buf[a]; const ac = contexto(), P = VOZ.buf[a] = {}; if(!ac){ P.falhou = true; return P; }
    const dec = ext => fetch(base + a + ext).then(r => { if(!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(x => new Promise((ok, erro) => ac.decodeAudioData(x, ok, erro)));
    dec('.webm').catch(() => dec('.mp3')).then(b => { P.b = b; }, () => { P.falhou = true; }); return P; }
  function tocar(buffer, aoAcabar){ const ac = contexto(), f = ac.createBufferSource(); f.buffer = buffer; f.connect(VOZ.g); f.onended = aoAcabar; f.start(); return f; }
  return { destravar(){ VOZ.gesto = true; if(som()) contexto(); }, ligado:() => !!(VOZ.gesto && som()), contexto, carregar, tocar,
    volume(v){ if(contexto()) VOZ.g.gain.value = v; } }; }
