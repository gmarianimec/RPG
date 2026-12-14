import { describe, expect, test } from 'vitest';
import { camaras, ESTACAO, posicoes } from '../src/motor/mapas';
import { caminho, criarEstado } from '../src/motor/motor';
import type { Celula } from '../src/motor/tipos';
import { L } from './apoio';

describe('mapa da Estação', () => {
  test('lei V — estruturas correspondentes ocupam a mesma célula nos dois mundos', () => {
    const pares: ((c: Celula) => boolean)[] = [
      (c) => c.t === 'ancora',
      ...(['P', 'a', 'b', 'c'] as const).map((id) => (c: Celula) => c.t === 'passagem' && c.id === id),
      ...(['x', 'y', 'z'] as const).map((id) => (c: Celula) => c.t === 'sino' && c.id === id),
    ];
    for (const f of pares) {
      const e = posicoes(ESTACAO, 'E', f), v = posicoes(ESTACAO, 'V', f);
      expect(e).toHaveLength(1);
      expect(v).toHaveLength(1);
      expect([e[0].x, e[0].y]).toEqual([v[0].x, v[0].y]);
    }
  });

  test('câmaras são fechadas no seu mundo e alcançáveis no outro', () => {
    const e = criarEstado();
    // câmara comercial fica em Elyndor: Caelan não chega às placas andando
    expect(caminho(e, ESTACAO, 'caelan', L.placas[0].x, L.placas[0].y)).toBeNull();
    expect(caminho(e, ESTACAO, 'lyara', L.a.x, L.a.y)).not.toBeNull();
    // abrigo e ruína ficam em Vaelora: Lyara não chega, Caelan alcança as passagens
    expect(caminho(e, ESTACAO, 'lyara', L.evacuar.x, L.evacuar.y)).toBeNull();
    expect(caminho(e, ESTACAO, 'lyara', L.inscricao.x, L.inscricao.y)).toBeNull();
    expect(caminho(e, ESTACAO, 'caelan', L.b.x, L.b.y)).not.toBeNull();
    expect(caminho(e, ESTACAO, 'caelan', L.c.x, L.c.y)).not.toBeNull();
  });

  test('alavancas atrás de portão exigem o sino do outro mundo', () => {
    const e = criarEstado();
    expect(caminho(e, ESTACAO, 'lyara', L.alavanca('V', 'a').x, L.alavanca('V', 'a').y)).toBeNull();
    expect(caminho(e, ESTACAO, 'caelan', L.alavanca('E', 'b').x, L.alavanca('E', 'b').y)).toBeNull();
    expect(caminho(e, ESTACAO, 'caelan', L.alavanca('E', 'c').x, L.alavanca('E', 'c').y)).toBeNull();
    expect(caminho(e, ESTACAO, 'lyara', L.alavanca('V', 'c').x, L.alavanca('V', 'c').y)).toBeNull();
  });
});

describe('câmaras', () => {
  test('há uma câmara fechada por objetivo, cada uma com sua passagem', () => {
    const cs = camaras(ESTACAO).map((c) => `${c.objetivo}:${c.mundo}:${c.passagem}`).sort();
    expect(cs).toEqual(['conhecimento:V:c', 'familias:V:b', 'suprimentos:E:a']);
  });
});
