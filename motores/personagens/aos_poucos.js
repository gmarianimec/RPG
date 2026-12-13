/* ===== Trabalho aos poucos: geradores rodados em fatias de poucos ms, nos intervalos entre os quadros =====
   Extraído do avatar.js (o mesmo código). Os motores que montam coisa pesada (personagem, fios de cabelo, terreno) usam esta fila. */
/* ---------- trabalho aos poucos: geradores rodados em fatias de poucos ms, nos intervalos entre os quadros ----------
   aosPoucos(gerador, prio, nome) devolve uma promessa (com .urgente(), .agora(), .cancelar() e .prioridade(n)); menor prio sai antes.
   O jogo ajusta AOS_POUCOS.orcamento (ms por fatia) e pausa a fila enquanto monta o essencial. feitos: [nome, ms de CPU, ms de relógio, maior pedaço]. */
const FILA = []; let marcado = false;
const agora_ = () => performance.now(), ocioso = typeof requestIdleCallback === 'function';
export const AOS_POUCOS = { orcamento:8, urgente:30, pausado:false, feitos:[], pendentes:() => FILA.length,
  pausar(){ this.pausado = true; }, seguir(){ this.pausado = false; agenda(); } };
function passoDe(it, fim){ const t0 = agora_(); it.t0 = it.t0 || t0;
  try{ for(;;){ const t1 = agora_(), r = it.gen.next(), dt = agora_() - t1; if(dt > it.maior) it.maior = dt; if(r.done){ it.feito = true; it.valor = r.value; break; } if(agora_() >= fim) break; } }
  catch(e){ it.feito = true; it.falhou = e; }
  it.ms += agora_() - t0;
  if(it.feito){ const i = FILA.indexOf(it); if(i >= 0) FILA.splice(i, 1); AOS_POUCOS.feitos.push([it.nome, Math.round(it.ms), Math.round(agora_() - it.t0), Math.round(it.maior)]); if(it.falhou) it.erro(it.falhou); else it.ok(it.valor); } }
function bombeia(dl){ marcado = false; if(AOS_POUCOS.pausado) return;
  const urg = FILA.some(i => i.urg), livre = dl && !dl.didTimeout ? Math.min(40, dl.timeRemaining()) : 0, fim = agora_() + Math.max(urg ? AOS_POUCOS.urgente : AOS_POUCOS.orcamento, livre);
  while(FILA.length && agora_() < fim){ FILA.sort((a, b) => a.prio - b.prio); const it = FILA[0]; if(it.cancelado){ FILA.shift(); it.ok(null); continue; } passoDe(it, fim); }
  agenda(); }
function agenda(){ if(marcado || AOS_POUCOS.pausado || !FILA.length) return; marcado = true; if(ocioso) requestIdleCallback(bombeia, { timeout:60 }); else setTimeout(bombeia, 1); }
export function aosPoucos(gen, prio = 1, nome = ''){ let ok, erro; const p = new Promise((a, b) => { ok = a; erro = b; });
  const it = { gen, prio, nome, ok, erro, ms:0, maior:0, feito:false, cancelado:false }; FILA.push(it); agenda();
  p.urgente = () => { if(!it.feito){ it.prio = Math.min(it.prio, -1); it.urg = true; agenda(); } return p; };
  p.agora = () => { while(!it.feito && !it.cancelado) passoDe(it, Infinity); return p; };
  p.cancelar = () => { it.cancelado = true; }; p.prioridade = n => { it.prio = Math.min(it.prio, n); return p; }; return p; }
