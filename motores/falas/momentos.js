/* ===== Falas por evento: o motor de jogo fala, o diálogo só escuta =====
   As falas de uma cena são uma tabela de momentos. Cada momento junta um padrão de evento do motor de jogo, quantas vezes vale
   e o que é dito:
     { id:'primeiroSino', quando:{ t:'SinoTocado', respondeu:true }, vez:'primeira', quem:'lyara', linhas:['…'] }
   quando: um objeto (todos os campos dados precisam ser iguais aos do evento) ou uma função evento → bool.
   vez: 'primeira' (padrão: só uma vez na partida) ou 'sempre'.
   quem e linhas: o que vai para dialogo.falar(quem, linhas). linhas pode ser uma função evento → linhas (para citar o evento).
   falasDe(eventos, jaDitas, momentos) é pura: recebe os eventos que aplicar() devolveu e o conjunto (array) de ids já ditos, e
   devolve { falas, jaDitas } — as falas a tocar, na ordem dos eventos, e o novo conjunto. Para cada evento vale o primeiro momento
   da tabela que casa e ainda vale (a ordem da tabela é a prioridade; um 'sempre' depois de um 'primeira' faz de reserva). Nada aqui lê ou muda o estado do jogo: os ids já ditos são estado de
   apresentação e saem de novo de refazerJaDitas(todosOsEventos, momentos), o que serve para recomeçar, desfazer e replay. */

export function casa(quando, ev){ if(typeof quando === 'function') return !!quando(ev); if(!quando || !ev) return false;
  for(const k of Object.keys(quando)) if(ev[k] !== quando[k]) return false; return true; }

export function falasDe(eventos, jaDitas, momentos){ const ditas = new Set(jaDitas || []), falas = [];
  for(const ev of eventos || []) for(const m of momentos){ if(!casa(m.quando, ev)) continue;
    if((m.vez || 'primeira') === 'primeira' && ditas.has(m.id)) continue;
    ditas.add(m.id); falas.push({ id:m.id, quem:m.quem, linhas:typeof m.linhas === 'function' ? m.linhas(ev) : m.linhas, evento:ev }); break; }
  return { falas, jaDitas:[...ditas] }; }

export function refazerJaDitas(eventos, momentos){ return falasDe(eventos, [], momentos).jaDitas; }
