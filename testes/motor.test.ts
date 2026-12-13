import { describe, expect, test } from 'vitest';
import { AJUSTE } from '../src/motor/ajuste';
import { abertas, aplicar, criarEstado, familiasSalvas, resumo, taxaDeriva } from '../src/motor/motor';
import type { Comando } from '../src/motor/tipos';
import { L, Partida, roteiroConhecimento, roteiroEvacuacao, roteiroSuprimentos } from './apoio';
import { roteiroTudo } from './medir.test';

describe('regras básicas', () => {
  test('alternar personagem não gasta tempo; andar gasta', () => {
    const p = new Partida().cmd({ t: 'alternar' });
    expect(p.e.acoes).toBe(0);
    expect(p.e.ativo).toBe('lyara');
    p.cmd({ t: 'mover', dir: 'n' });
    expect(p.e.acoes).toBe(1);
    expect(p.e.deriva).toBe(1);
  });

  test('parede recusa sem mudar nada; o estado original nunca é mutado', () => {
    const e = criarEstado();
    const copia = structuredClone(e);
    expect(aplicar(e, { t: 'mover', dir: 's' })).toEqual({ erro: 'bloqueado' });
    aplicar(e, { t: 'mover', dir: 'n' });
    expect(e).toEqual(copia);
  });

  test('determinismo: os mesmos comandos produzem a mesma partida', () => {
    const a = roteiroSuprimentos(new Partida());
    const b = roteiroSuprimentos(new Partida());
    expect(a.e).toEqual(b.e);
    expect(a.eventos).toEqual(b.eventos);
  });
});

describe('sinais e passagens', () => {
  test('lei X — o sino só age no OUTRO mundo, e só onde há portão ligado a ele', () => {
    const p = new Partida().usar('caelan', L.sino('x').x, L.sino('x').y);
    expect(p.e.portoes['V:x']).toBe(true);
    expect(p.e.portoes['E:x']).toBeUndefined();
    // sino x tocado em Vaelora: não há portão X em Elyndor — ninguém responde
    p.usar('lyara', L.sino('x').x, L.sino('x').y);
    const ultimo = p.eventos.filter((ev) => ev.t === 'SinoTocado').at(-1);
    expect(ultimo).toMatchObject({ mundo: 'V', respondeu: false });
  });

  test('lei IX — a passagem só abre com os dois lados armados', () => {
    const p = new Partida().usar('caelan', L.alavanca('E', 'a').x, L.alavanca('E', 'a').y);
    expect(p.e.passagens.a.estado).toBe('fechada');
    p.usar('caelan', L.sino('x').x, L.sino('x').y).usar('lyara', L.alavanca('V', 'a').x, L.alavanca('V', 'a').y);
    expect(p.e.passagens.a.estado).toBe('aberta');
    expect(abertas(p.e)).toEqual(['P', 'a']);
    expect(p.houve('Sobrecarga')).toBe(false);
  });

  test('lei VII — não se atravessa para uma célula ocupada', () => {
    const p = new Partida().ir('caelan', L.ponte.x, L.ponte.y).ir('lyara', L.ponte.x, L.ponte.y);
    expect(p.com('caelan').tenta({ t: 'atravessar' })).toEqual({ erro: 'destino-ocupado' });
  });

  test('lei VIII — passagem selada não reabre nem deixa atravessar', () => {
    const p = new Partida().ir('caelan', L.ponte.x, L.ponte.y).cmd({ t: 'selar' });
    expect(p.e.passagens.P.estado).toBe('selada');
    expect(p.tenta({ t: 'atravessar' })).toEqual({ erro: 'passagem-fechada' });
    expect(p.tenta({ t: 'selar' })).toEqual({ erro: 'passagem-fechada' });
  });
});

describe('capacidade e deriva', () => {
  test('a terceira passagem aberta sobrecarrega a rede e acelera a deriva', () => {
    const p = roteiroConhecimento(new Partida());
    expect(taxaDeriva(p.e)).toBe(1);
    p.ir('lyara', L.c.x, L.c.y).atravessar('lyara').ir('lyara', L.ponte.x, L.ponte.y).atravessar('lyara');
    roteiroEvacuacao(p);
    expect(abertas(p.e)).toHaveLength(3);
    expect(p.houve('Sobrecarga')).toBe(true);
    expect(taxaDeriva(p.e)).toBe(AJUSTE.taxaDeriva[3]);
  });

  test('selar devolve a rede à capacidade', () => {
    const p = roteiroSuprimentos(new Partida());
    p.ir('lyara', L.a.x, L.a.y).atravessar('lyara').cmd({ t: 'selar' });
    expect(abertas(p.e)).toEqual(['P']);
    expect(taxaDeriva(p.e)).toBe(1);
  });

  test('deriva no máximo é colisão: destrói o que estava aberto e encerra', () => {
    const p = new Partida();
    const esperar: Comando = { t: 'esperar' };
    while (!p.e.fim) p.cmd(esperar);
    expect(p.e.fim).toBe('colisao');
    expect(p.e.acoes).toBe(AJUSTE.derivaMax);
    expect(p.e.passagens.P.estado).toBe('destruida');
    expect(p.tenta(esperar)).toEqual({ erro: 'fim-de-jogo' });
    expect(resumo(p.e).podemSeReencontrar).toBe(false);
  });
});

describe('objetivos', () => {
  test('suprimentos: exige os dois juntos nas placas de Elyndor', () => {
    const p = roteiroSuprimentos(new Partida());
    expect(p.e.suprimentos).toBe(true);
    expect(p.e.pers.caelan.mundo).toBe('E');
    expect(p.e.pers.lyara.mundo).toBe('E');
  });

  test('evacuação: só progride com a passagem b aberta, e leva tempo', () => {
    const p = roteiroEvacuacao(new Partida());
    expect(p.e.evacuacao.iniciada).toBe(true);
    p.esperar(AJUSTE.ticksEvacuacao / 2);
    expect(familiasSalvas(p.e)).toBe(AJUSTE.familias / 2);
    p.esperar(AJUSTE.ticksEvacuacao / 2);
    expect(p.houve('EvacuacaoConcluida')).toBe(true);
    expect(familiasSalvas(p.e)).toBe(AJUSTE.familias);
  });

  test('evacuação: selar b antes do fim deixa famílias para trás', () => {
    const p = roteiroEvacuacao(new Partida()).esperar(10);
    p.ir('caelan', L.b.x, L.b.y).atravessar('caelan').cmd({ t: 'selar' }).esperar(1);
    expect(p.e.evacuacao.interrompida).toBe(true);
    const salvas = familiasSalvas(p.e);
    expect(salvas).toBeGreaterThan(0);
    expect(salvas).toBeLessThan(AJUSTE.familias);
    p.esperar(20);
    expect(familiasSalvas(p.e)).toBe(salvas);
  });

  test('conhecimento: só Lyara lê a inscrição', () => {
    const p = roteiroConhecimento(new Partida());
    expect(p.e.conhecimento).toBe(true);
    expect(p.e.pers.lyara.mundo).toBe('V');
  });
});

describe('desfechos', () => {
  test('selagem bruta: disponível a qualquer um junto da Âncora, fecha tudo', () => {
    const p = new Partida().ir('caelan', L.ancora.x, L.ancora.y).cmd({ t: 'selagemBruta' });
    const r = resumo(p.e);
    expect(r.fim).toBe('selado');
    expect(r.passagensMantidas).toEqual([]);
    expect(r.juntos).toBeNull();
    expect(r.podemSeReencontrar).toBe(false);
  });

  test('estabilizar: recusa sem conhecimento, sem os dois lados, ou com conexões demais', () => {
    const p = new Partida().ir('caelan', L.ancora.x, L.ancora.y);
    expect(p.tenta({ t: 'estabilizar' })).toEqual({ erro: 'sem-conhecimento' });
    p.e.conhecimento = true;
    expect(p.tenta({ t: 'estabilizar' })).toEqual({ erro: 'precisa-dos-dois-lados' });
    p.ir('lyara', L.ancora.x, L.ancora.y);
    p.e.passagens.a.estado = 'aberta';
    p.e.passagens.b.estado = 'aberta';
    expect(p.tenta({ t: 'estabilizar' })).toEqual({ erro: 'conexoes-demais' });
    p.e.passagens.b.estado = 'fechada';
    expect(p.tenta({ t: 'estabilizar' })).toMatchObject({ estado: { fim: 'estabilizado' } });
  });

  test('estabilizar exige um em cada mundo, mas mantém as passagens: podem se reencontrar', () => {
    const p = roteiroConhecimento(new Partida());
    p.ir('lyara', L.c.x, L.c.y).atravessar('lyara').ir('lyara', L.ponte.x, L.ponte.y).atravessar('lyara');
    p.ir('lyara', L.ancora.x, L.ancora.y).ir('caelan', L.ancora.x, L.ancora.y).cmd({ t: 'estabilizar' });
    const r = resumo(p.e);
    expect(r.fim).toBe('estabilizado');
    expect(r.passagensMantidas).toEqual(['P', 'c']);
    expect(r.juntos).toBeNull();
    expect(r.podemSeReencontrar).toBe(true);
  });

  test('calibração: querer tudo sem selar nada estoura a deriva antes do fim', () => {
    const p = roteiroTudo(new Partida());
    expect(p.e.fim).toBe('colisao');
    expect(p.e.suprimentos).toBe(true);
  });

  test('calibração: dois objetivos e estabilização cabem com folga', () => {
    const p = roteiroSuprimentos(new Partida());
    p.ir('caelan', L.a.x, L.a.y).atravessar('caelan').ir('caelan', L.a.x + 1, L.a.y);
    p.ir('lyara', L.a.x, L.a.y).atravessar('lyara').cmd({ t: 'selar' });
    p.ir('caelan', L.ponte.x, L.ponte.y).atravessar('caelan');
    roteiroConhecimento(p);
    p.ir('lyara', L.c.x, L.c.y).atravessar('lyara').ir('lyara', L.ponte.x, L.ponte.y).atravessar('lyara');
    p.ir('lyara', L.ancora.x, L.ancora.y).ir('caelan', L.ancora.x, L.ancora.y).cmd({ t: 'estabilizar' });
    expect(p.e.fim).toBe('estabilizado');
    expect(p.e.deriva).toBeLessThan(AJUSTE.derivaMax * 0.8);
    console.log(`dois objetivos + estabilização: ${p.e.acoes} ações, deriva ${p.e.deriva}`);
  });
});
