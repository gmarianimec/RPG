import { aplicar, caminho, criarEstado } from '../src/motor/motor';
import { ESTACAO, posicoes } from '../src/motor/mapas';
import type { Celula, Comando, Estado, Evento, Mundo, Quem } from '../src/motor/tipos';

/** Partida roteirizada: guarda estado e eventos, falha alto se um comando for recusado. */
export class Partida {
  e: Estado = criarEstado();
  eventos: Evento[] = [];

  cmd(c: Comando): this {
    const r = aplicar(this.e, c);
    if ('erro' in r) throw new Error(`comando ${JSON.stringify(c)} recusado: ${r.erro}`);
    this.e = r.estado;
    this.eventos.push(...r.eventos);
    return this;
  }

  tenta(c: Comando) {
    return aplicar(this.e, c);
  }

  com(q: Quem): this {
    if (this.e.ativo !== q) this.cmd({ t: 'alternar' });
    return this;
  }

  /** anda até (x,y); se a célula for sólida, para ao lado dela */
  ir(q: Quem, x: number, y: number): this {
    this.com(q);
    const dirs = caminho(this.e, ESTACAO, q, x, y);
    if (!dirs) throw new Error(`${q} não alcança (${x},${y}) em ${this.e.pers[q].mundo}`);
    for (const dir of dirs) this.cmd({ t: 'mover', dir });
    return this;
  }

  /** anda até ficar ao lado e esbarra (usa) */
  usar(q: Quem, x: number, y: number): this {
    this.ir(q, x, y);
    const p = this.e.pers[q];
    const dir = x > p.x ? 'l' : x < p.x ? 'o' : y > p.y ? 's' : 'n';
    return this.cmd({ t: 'mover', dir });
  }

  atravessar(q: Quem): this {
    return this.com(q).cmd({ t: 'atravessar' });
  }

  esperar(n: number): this {
    for (let i = 0; i < n; i++) this.cmd({ t: 'esperar' });
    return this;
  }

  houve(t: Evento['t']): boolean {
    return this.eventos.some((ev) => ev.t === t);
  }
}

export function onde(mundo: Mundo, filtro: (c: Celula) => boolean) {
  const ps = posicoes(ESTACAO, mundo, filtro);
  if (ps.length !== 1) throw new Error(`esperava 1 célula, achei ${ps.length}`);
  return ps[0];
}

export const L = {
  ponte: onde('E', (c) => c.t === 'passagem' && c.id === 'P'),
  a: onde('E', (c) => c.t === 'passagem' && c.id === 'a'),
  b: onde('E', (c) => c.t === 'passagem' && c.id === 'b'),
  c: onde('E', (c) => c.t === 'passagem' && c.id === 'c'),
  sino: (id: string) => onde('E', (c) => c.t === 'sino' && c.id === id),
  alavanca: (m: Mundo, p: string) => onde(m, (c) => c.t === 'alavanca' && c.passagem === p),
  placas: posicoes(ESTACAO, 'E', (c) => c.t === 'placa'),
  evacuar: onde('V', (c) => c.t === 'evacuar'),
  inscricao: onde('V', (c) => c.t === 'inscricao'),
  ancora: onde('E', (c) => c.t === 'ancora'),
};

// ---- roteiros reutilizados pelos testes e pela medição de custo

/** Abre a Passagem a (comercial) e junta os dois nas placas da câmara de Elyndor. */
export function roteiroSuprimentos(p: Partida): Partida {
  p.usar('caelan', L.alavanca('E', 'a').x, L.alavanca('E', 'a').y);
  p.usar('caelan', L.sino('x').x, L.sino('x').y); // abre o portão X em Vaelora
  p.usar('lyara', L.alavanca('V', 'a').x, L.alavanca('V', 'a').y);
  p.ir('lyara', L.a.x, L.a.y).atravessar('lyara');
  p.ir('lyara', L.placas[0].x, L.placas[0].y);
  p.ir('caelan', L.ponte.x, L.ponte.y).atravessar('caelan');
  p.ir('caelan', L.a.x, L.a.y).atravessar('caelan');
  p.ir('caelan', L.placas[1].x, L.placas[1].y);
  return p;
}

/** Abre a Passagem b (residencial) e puxa a alavanca de evacuação no abrigo de Vaelora. */
export function roteiroEvacuacao(p: Partida): Partida {
  p.usar('lyara', L.alavanca('V', 'b').x, L.alavanca('V', 'b').y);
  p.usar('lyara', L.sino('y').x, L.sino('y').y); // abre o portão Y em Elyndor
  p.usar('caelan', L.alavanca('E', 'b').x, L.alavanca('E', 'b').y);
  p.ir('caelan', L.b.x, L.b.y).atravessar('caelan');
  p.usar('caelan', L.evacuar.x, L.evacuar.y);
  return p;
}

/** Abre a Passagem c (arqueológica) e leva Lyara à inscrição na ruína de Vaelora. */
export function roteiroConhecimento(p: Partida): Partida {
  p.usar('caelan', L.sino('z').x, L.sino('z').y); // abre o portão Z em Vaelora
  p.usar('lyara', L.sino('z').x, L.sino('z').y); // abre o portão Z em Elyndor
  p.usar('lyara', L.alavanca('V', 'c').x, L.alavanca('V', 'c').y);
  p.usar('caelan', L.alavanca('E', 'c').x, L.alavanca('E', 'c').y);
  p.ir('lyara', L.ponte.x, L.ponte.y).atravessar('lyara');
  p.ir('lyara', L.c.x, L.c.y).atravessar('lyara');
  p.usar('lyara', L.inscricao.x, L.inscricao.y);
  return p;
}
