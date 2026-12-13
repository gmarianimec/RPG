import { test } from 'vitest';
import { L, Partida, roteiroConhecimento, roteiroEvacuacao, roteiroSuprimentos } from './apoio';
import { AJUSTE } from '../src/motor/ajuste';
import { resumo } from '../src/motor/motor';

/** Rota "quero tudo": os três objetivos e estabilização, selando a para abrir vaga. */
export function roteiroTudo(p: Partida, limite = Infinity): Partida {
  const passo = (f: () => void) => { if (!p.e.fim && p.e.acoes < limite) f(); };
  try {
    passo(() => roteiroSuprimentos(p));
    // voltam a Vaelora pela a e a selam por fora
    passo(() => { p.ir('caelan', L.a.x, L.a.y).atravessar('caelan'); p.ir('caelan', L.a.x + 1, L.a.y); });
    passo(() => { p.ir('lyara', L.a.x, L.a.y).atravessar('lyara').cmd({ t: 'selar' }); });
    passo(() => { p.ir('caelan', L.ponte.x, L.ponte.y).atravessar('caelan'); });
    passo(() => roteiroEvacuacao(p));
    passo(() => { p.ir('caelan', L.b.x, L.b.y).atravessar('caelan'); });
    passo(() => roteiroConhecimento(p));
    passo(() => { p.ir('lyara', L.c.x, L.c.y).atravessar('lyara').ir('lyara', L.ponte.x, L.ponte.y).atravessar('lyara'); });
    passo(() => { p.ir('lyara', L.ancora.x, L.ancora.y); p.ir('caelan', L.ancora.x, L.ancora.y); });
  } catch (err) {
    if (!p.e.fim) throw err;
  }
  return p;
}

test('medição de custo dos roteiros (informativo)', () => {
  const linhas: string[] = [];
  for (const [nome, r] of [['suprimentos', roteiroSuprimentos], ['evacuação', roteiroEvacuacao], ['conhecimento', roteiroConhecimento]] as const) {
    const p = r(new Partida());
    linhas.push(`${nome}: ${p.e.acoes} ações, deriva ${p.e.deriva}/${AJUSTE.derivaMax}`);
  }
  const p = roteiroTudo(new Partida());
  linhas.push(`tudo: ${p.e.acoes} ações, deriva ${p.e.deriva}, fim=${p.e.fim} ${JSON.stringify(resumo(p.e))}`);
  console.log(linhas.join('\n'));
});
