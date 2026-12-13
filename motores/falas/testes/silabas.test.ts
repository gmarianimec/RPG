import { describe, expect, test } from 'vitest';
import { frasesDe, paginasDe, pesosFala, silabas, chaveVoz } from '../silabas.js';
import { lerMarcas, semMarcas } from '../marcas.js';
import { novaEscrita, passoEscrita } from '../escrita.js';
import { emocaoDe } from '../emocao.js';
import { bocaFala } from '../boca.js';
import { semente } from './apoio';

const vogais = (t: string) => silabas(t).map((s) => t[s.i]).join('');

describe('sílabas e boca', () => {
  test('núcleos: ditongo junto, u mudo de que/gui fora, ão como um só', () => {
    expect(silabas('casa').length).toBe(2);
    expect(silabas('pão').length).toBe(1);
    expect(silabas('queijo').length).toBe(2);
    expect(silabas('guia').length).toBe(2);
    expect(vogais('mapa')).toBe('aa');
    expect(silabas('Oi, tudo bem?').map((s) => s.pausa)).toEqual([0.12, 0, 0, 0.28]);
  });

  test('ataques: m/b/p apertam, f/v mordem, vogal inicial abre pela metade', () => {
    const [ma] = silabas('ma'), [fa] = silabas('fa'), [a] = silabas('a');
    expect(ma.o.aperta).toBe(1);
    expect(fa.o.morde).toBe(1);
    expect(a.o.abre).toBeCloseTo(0.5);
  });

  test('tônica: acento manda; sem acento, paroxítona em vogal', () => {
    const t = 'café casa';
    const W = pesosFala(silabas(t), t);
    expect(W.map((w) => w.p)).toEqual([0.92, 1.12, 1.12, 0.72]);
  });

  test('frases, páginas, chave da voz e marcas', () => {
    expect(frasesDe('Oi. Tudo bem? Sim')).toEqual([[0, 2, '.'], [3, 12, '?'], [13, 17, '']]);
    const longo = Array.from({ length: 12 }, (_, i) => `Esta é a frase número ${i} do teste.`).join(' ');
    const pags = paginasDe(longo);
    expect(pags.length).toBeGreaterThan(1);
    for (const p of pags) expect(p.length).toBeLessThanOrEqual(240);
    expect(chaveVoz('  Olá   Mundo ')).toBe('olá mundo');
    expect(lerMarcas('Oi. [sorriso]Que bom.')).toEqual({ txt: 'Oi. Que bom.', marcas: [{ at: 4, e: 'sorriso' }] });
    expect(semMarcas('[raiva]Não.')).toBe('Não.');
  });

  test('escrita: 62 letras/s, pausa no ponto, rosto na marca', () => {
    const E = novaEscrita('Oi. [surpresa]Você!');
    const r1 = passoEscrita(E, 0.1);
    expect(E.c).toBe(3);
    expect(E.pausa).toBeCloseTo(0.28);
    expect(r1.rostos).toEqual([]);
    passoEscrita(E, 0.3);
    const r = passoEscrita(E, 0.05);
    expect(r.rostos).toEqual(['surpresa']);
  });

  test('a mesma semente dá a mesma boca', () => {
    const roda = () => {
      const D = { escreve: novaEscrita('Bom dia, viajante. Vamos?') }, rnd = semente(3), out: number[] = [];
      for (let i = 0; i < 200; i++) { if (D.escreve) passoEscrita(D.escreve, 1 / 60); const b = bocaFala(D, 1 / 60, rnd); out.push(b.abre, b.bico, b.aperta); }
      return out;
    };
    expect(roda()).toEqual(roda());
  });

  test('emoção: intensidade escala, tom soma', () => {
    const o = emocaoDe('sorriso', 1, 'alivio');
    expect(o.sorriso).toBeCloseTo(0.72);
    expect(emocaoDe('calma', 0).aceno).toBe(1);
  });
});
