import { describe, expect, test } from 'vitest';
import { L, Partida } from '../../../testes/apoio';
import type { Evento } from '../../../src/motor/tipos';
import { falasDe, refazerJaDitas, type Momento } from '../momentos.js';
import { criarDialogo } from '../dialogo.js';
import { semente } from './apoio';

// Falas de exemplo, só para o teste: as de verdade vêm do pedido 001 (direção de enredo).
const MOMENTOS: Momento<Evento>[] = [
  { id: 'sinoRespondeu', quando: { t: 'SinoTocado', respondeu: true }, quem: 'Lyara', linhas: ['(exemplo) Um sino tocou do seu lado e algo destravou aqui.'] },
  { id: 'sinoMudo', quando: { t: 'SinoTocado', respondeu: false }, quem: 'Caelan', linhas: ['(exemplo) Nada respondeu do outro lado.'] },
  { id: 'selada', quando: { t: 'PassagemSelada' }, vez: 'sempre', quem: 'Caelan', linhas: (ev) => [`(exemplo) A passagem ${ev.t === 'PassagemSelada' ? ev.id : ''} não abre mais.`] },
  { id: 'fimSelado', quando: (ev) => ev.t === 'Fim' && ev.tipo === 'selado', quem: 'Lyara', linhas: ['(exemplo) Fechou tudo. Rápido, e nada ficou ligado.'] },
];

/** O que a tela faria: guarda os ids já ditos (estado de apresentação) e enfileira as falas de cada comando. */
function tela() {
  let jaDitas: string[] = [];
  const ditas: string[] = [];
  return {
    ouvir(eventos: Evento[]) {
      const r = falasDe(eventos, jaDitas, MOMENTOS);
      jaDitas = r.jaDitas;
      ditas.push(...r.falas.map((f) => f.id));
      return r.falas;
    },
    get jaDitas() { return jaDitas; },
    ditas,
  };
}

describe('falas por evento do motor', () => {
  test('o primeiro sino que responde escolhe a fala dele; o segundo não repete', () => {
    const p = new Partida(), t = tela();
    let antes = p.eventos.length;
    p.usar('caelan', L.sino('x').x, L.sino('x').y);
    const falas = t.ouvir(p.eventos.slice(antes));
    expect(p.houve('SinoTocado')).toBe(true);
    expect(falas.map((f) => f.id)).toEqual(['sinoRespondeu']);
    expect(falas[0].quem).toBe('Lyara');
    expect(falas[0].evento).toMatchObject({ t: 'SinoTocado', mundo: 'E', id: 'x', respondeu: true });

    // tocar de novo: o evento se repete, a fala não ('primeira' é o padrão)
    antes = p.eventos.length;
    p.cmd({ t: 'mover', dir: 'n' }).usar('caelan', L.sino('x').x, L.sino('x').y);
    expect(p.eventos.slice(antes).some((ev) => ev.t === 'SinoTocado')).toBe(true);
    expect(t.ouvir(p.eventos.slice(antes))).toEqual([]);

    // o sino x em Vaelora não tem portão do outro lado: outro momento
    antes = p.eventos.length;
    p.usar('lyara', L.sino('x').x, L.sino('x').y);
    expect(t.ouvir(p.eventos.slice(antes)).map((f) => f.id)).toEqual(['sinoMudo']);
  });

  test('selagem bruta: uma fala por passagem selada (vez: sempre) e a do fim', () => {
    const p = new Partida().ir('caelan', L.ancora.x, L.ancora.y), t = tela();
    const antes = p.eventos.length;
    p.cmd({ t: 'selagemBruta' });
    const falas = t.ouvir(p.eventos.slice(antes));
    expect(falas.map((f) => f.id)).toEqual(['selada', 'fimSelado']);
    expect(falas[0].linhas).toEqual(['(exemplo) A passagem P não abre mais.']);
  });

  test('o motor de falas não guarda estado de jogo: os ids já ditos saem de novo dos eventos (replay, desfazer)', () => {
    const p = new Partida(), t = tela();
    for (const passo of [
      () => p.usar('caelan', L.sino('x').x, L.sino('x').y),
      () => p.usar('lyara', L.sino('x').x, L.sino('x').y),
    ]) { const a = p.eventos.length; passo(); t.ouvir(p.eventos.slice(a)); }
    expect(refazerJaDitas(p.eventos, MOMENTOS).sort()).toEqual([...t.jaDitas].sort());
    // e falasDe não muda o que recebe
    const jaDitas = Object.freeze(['sinoMudo']);
    falasDe(p.eventos, jaDitas, MOMENTOS);
    expect(jaDitas).toEqual(['sinoMudo']);
  });

  test('do evento à caixa: a fala escolhida é escrita inteira pelo diálogo, com relógio e sorteio injetados', async () => {
    const p = new Partida().usar('caelan', L.sino('x').x, L.sino('x').y);
    const [fala] = falasDe(p.eventos, [], MOMENTOS).falas;
    const d = criarDialogo({ aleatorio: semente(7) });
    let fim = false;
    void d.falar(fala.quem, fala.linhas).then(() => { fim = true; });
    let v = d.passo(0);
    expect(v.aberto).toBe(true);
    expect(v.nome).toBe('Lyara');
    let bocaAberta = 0;
    for (let i = 0; i < 600 && v.escrevendo; i++) { v = d.passo(1 / 60); bocaAberta = Math.max(bocaAberta, v.boca.abre); }
    expect(v.texto).toBe('(exemplo) Um sino tocou do seu lado e algo destravou aqui.');
    expect(v.mais).toBe('■');
    expect(bocaAberta).toBeGreaterThan(0.3);
    expect(d.avancar()).toBe('fim');
    await Promise.resolve();
    expect(fim).toBe(true);
    expect(d.passo(1 / 60).aberto).toBe(false);
  });
});
