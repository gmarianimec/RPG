import { describe, expect, it } from 'vitest';
import { proximaDica, type Dica } from '../src/motor/dicas';
import { AJUSTE } from '../src/motor/ajuste';
import { criarEstado } from '../src/motor/motor';
import { Partida, roteiroConhecimento } from './apoio';

/** Executa o passo do nível 3 de uma dica, como um jogador que só segue dicas orientadas. */
function seguir(p: Partida, d: Dica) {
  const s = d.passo!;
  switch (s.faz) {
    case 'usar': p.usar(s.quem, s.x, s.y); break;
    case 'ir':
      p.ir(s.quem, s.x, s.y);
      if (d.chave === 'fim-bruta') p.cmd({ t: 'selagemBruta' });
      break;
    case 'atravessar': p.ir(s.quem, s.x, s.y).atravessar(s.quem); break;
    case 'selar': p.ir(s.quem, s.x, s.y).com(s.quem).cmd({ t: 'selar' }); break;
    case 'estabilizar': p.com(s.quem).cmd({ t: 'estabilizar' }); break;
  }
}

function soDicas(p: Partida, limite = 200): string[] {
  const chaves: string[] = [];
  for (let i = 0; i < limite && !p.e.fim; i++) {
    const d = proximaDica(p.e);
    expect(d, `sem dica em ${JSON.stringify(p.e.pers)}`).not.toBeNull();
    expect(d!.passo, `dica ${d!.chave} sem passo`).not.toBeNull();
    for (const t of d!.textos) expect(t.length).toBeGreaterThan(10);
    chaves.push(d!.chave);
    seguir(p, d!);
  }
  return chaves;
}

describe('dicas', () => {
  it('quem só segue o nível 3 estabiliza a região com dois objetivos', () => {
    const p = new Partida();
    const chaves = soDicas(p);
    expect(p.e.fim).toBe('estabilizado');
    expect(p.e.conhecimento).toBe(true);
    expect(p.e.suprimentos || p.e.evacuacao.iniciada).toBe(true);
    expect(p.e.deriva).toBeLessThan(AJUSTE.derivaMax);
    expect(chaves.length).toBeGreaterThan(5);
  });

  it('retoma um objetivo começado e pede para liberar vaga antes de abrir a terceira', () => {
    const p = roteiroConhecimento(new Partida());
    expect(proximaDica(p.e)!.chave).not.toBe('sobrecarga');
    soDicas(p);
    expect(p.e.fim).toBe('estabilizado');
    expect(p.e.passagens.c.estado === 'aberta' || p.e.passagens.c.estado === 'selada').toBe(true);
  });

  it('é determinística e não existe depois do fim', () => {
    const e = criarEstado();
    expect(proximaDica(e)).toEqual(proximaDica(structuredClone(e)));
    const p = new Partida();
    soDicas(p);
    expect(proximaDica(p.e)).toBeNull();
  });
});
