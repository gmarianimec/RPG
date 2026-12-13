/**
 * Equivalência com o jogo de origem: só roda com ORIGEM=<pasta do repositório de origem> (fora disso, é pulado).
 * Lê as funções originais do jogo.js e do retratos.js de lá, em memória, e compara com as deste motor: sílabas, tônicas, frases,
 * páginas, emoção, a escrita, a boca (com e sem voz gravada, com e sem tom), a emoção da frase e o corpo na conversa, quadro a
 * quadro, com o mesmo sorteio. O corpo de texto são as cadeias do próprio jogo.js (lidas, nunca copiadas para cá) e frases novas.
 */
import { describe, expect, test } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';
import { frasesDe, paginasDe, pesosFala, silabas, chaveVoz } from '../silabas.js';
import { lerMarcas } from '../marcas.js';
import { novaEscrita, passoEscrita, vozEscrita } from '../escrita.js';
import { bocaFala } from '../boca.js';
import { EMOCOES, TONS, emocaoDe, emocaoFala, conversaDe } from '../emocao.js';
import { vozDaPagina, passoVoz } from '../voz.js';
import { semente } from './apoio';

const ORIGEM = process.env.ORIGEM;
const PROPRIAS = [
  'Bom dia, viajante. Vamos? A estrada é longa, mas o sol ajuda.',
  'Quem guia o pão quente até a feira? Ninguém sabe… ou sabe?',
  'Oi! [sorriso]Que bom te ver. [firmeza]Agora, ao trabalho.',
  'Fique aqui, perto da porta; eu volto logo, prometo. [tristeza]Talvez.',
];

type Fn = (...a: any[]) => any;

describe.skipIf(!ORIGEM)('equivalência com o jogo de origem', () => {
  const src = ORIGEM ? fs.readFileSync(path.join(ORIGEM, 'jogo.js'), 'utf8') : '';
  function trecho(ini: string) {
    const a = src.indexOf(ini); if (a < 0) throw new Error('não achei ' + ini);
    const k = /^const /.test(ini); let n = 0, viu = false;
    for (let j = a; j < src.length; j++) {
      const ch = src[j];
      if (ch === "'") { j = src.indexOf("'", j + 1); continue; }
      if (ch === '{') { n++; viu = true; } else if (ch === '}') { n--; if (viu && n === 0 && !k) return src.slice(a, j + 1); } else if (ch === ';' && n === 0 && k) return src.slice(a, j + 1);
    }
    throw new Error('fim de ' + ini);
  }
  const corpus = !ORIGEM ? [] : (() => {
    const vistos = new Set<string>();
    for (const m of src.matchAll(/'([^'\\\n]{25,})'/g)) {
      const s = m[1];
      if (/[a-zà-ú]{3,} [a-zà-ú]{2,}/i.test(s) && !/[{}=;]|=>|\.js|https?:/.test(s)) vistos.add(s);
      if (vistos.size >= 400) break;
    }
    const meta = path.join(ORIGEM!, 'falas', 'meta.js');   // as páginas ditas no jogo, se o arquivo existir
    if (fs.existsSync(meta)) for (const m of fs.readFileSync(meta, 'utf8').matchAll(/"?txt"?:\s*(['"])([^'"\\\n]{8,})\1/g)) {
      vistos.add(m[2]); if (vistos.size >= 900) break;
    }
    return [...PROPRIAS, ...vistos];
  })();

  function origem() {
    const ret = fs.readFileSync(path.join(ORIGEM!, 'retratos.js'), 'utf8').replace(/^export /gm, '');
    const { semMarcas } = new Function(ret + '\nreturn { semMarcas };')() as { semMarcas: Fn };
    const nomes = ['function paginasDe(', 'const VOGAL =', 'const LETRA =', 'function silabas(', 'const ATONAS =', 'function pesosFala(', 'const ACENTO =',
      'function frasesDe(', 'const EMOCOES =', 'const TONS =', 'const ROSTO_EMO =', 'function emocaoDe(', 'function vozBoca(', 'function bocaFala(',
      'function bocaTom(', 'function vozEscrita(', 'function passoDialogo(', 'function emocaoFala(', 'function corpoConversa('];
    const ctx: any = { DLG: { atual: null }, BAT: { ativa: false, som: { toca: (k: string) => ctx.toques.push(k) } }, FALAS_META: {}, EMOCAO_3D: new Set(['quem']),
      CONV: { E: null, c: 0, tb: 1, fr: null, q: null, bracos: true }, jog: { inst: null }, toques: [], rostos: [] };
    const corpo = `const { min, max, abs, floor } = Math; const { DLG, BAT, FALAS_META, EMOCAO_3D, CONV, jog } = ctx; const CALMO = false, trocando = false;
      const presente = q => !!q, bracosLivres = () => true, chaveVoz = t => String(t).toLowerCase().split(/\\s+/).filter(Boolean).join(' ');
      const EMO = { E:null, fr:null, meta:null, k:'', o:null, n:0 }, $ = () => ({ classList:{ remove(){}, add(){} } });
      function vivoRosto(){}
      function vozPasso(D, dt){ const V = D.voz; if(!V.vivo){ V.vivo = true; V.t = 0; return; } V.t += dt; if(V.t >= V.R.d) V.fim = true; }
      function passoRosto(E){ while(E.mk < E.marcas.length && E.marcas[E.mk].at <= E.c) ctx.rostos.push(E.marcas[E.mk++].e); }
      ${nomes.map(trecho).join('\n')}
      return { paginasDe, silabas, pesosFala, frasesDe, emocaoDe, bocaFala, vozEscrita, passoDialogo, emocaoFala, corpoConversa, EMOCOES, TONS };`;
    const O = new Function('semMarcas', 'ctx', corpo)(semMarcas, ctx) as Record<string, Fn> & { EMOCOES: object; TONS: object };
    return { O, ctx };
  }
  /** roda fn com Math.random trocado por r (as funções de origem sorteiam pelo Math.random) */
  function com<T>(r: () => number, fn: () => T): T { const m = Math.random; Math.random = r; try { return fn(); } finally { Math.random = m; } }
  const num = (o: object) => JSON.parse(JSON.stringify(o));

  test('tabelas, sílabas, tônicas, frases, páginas e emoção', () => {
    const { O } = origem();
    expect(num(EMOCOES)).toEqual(num(O.EMOCOES));
    expect(num(TONS)).toEqual(num(O.TONS));
    let n = 0;
    for (const s of corpus) {
      const t = lerMarcas(s).txt;
      expect(num(silabas(t))).toEqual(num(O.silabas(t)));
      expect(pesosFala(silabas(t), t)).toEqual(O.pesosFala(O.silabas(t), t));
      expect(frasesDe(t)).toEqual(O.frasesDe(t));
      expect(paginasDe(s)).toEqual(O.paginasDe(s));
      n++;
    }
    for (const e of [...Object.keys(EMOCOES), 'nada']) for (const i of [0, 0.3, 0.6, 1, undefined]) for (const tom of [null, ...Object.keys(TONS)])
      expect(emocaoDe(e, i, tom)).toEqual(O.emocaoDe(e, i, tom));
    expect(n).toBeGreaterThan(400);
  });

  test('escrita, boca, emoção da frase e corpo na conversa, quadro a quadro', () => {
    const { O, ctx } = origem();
    let quadros = 0;
    const EMO2 = {};   // como na origem, a contagem de frases (frase) segue de uma fala para a outra
    corpus.forEach((s, idx) => {
      for (const pag of paginasDe(s)) {
        const E1 = novaEscrita(pag), E2 = novaEscrita(pag), txt = E1.txt;
        const fr = frasesDe(txt), exprs = ['sorriso', 'tristeza', 'surpresa', 'firmeza', 'calma'], tons = [null, 'animo', 'carinho', null];
        const meta = idx % 2 ? { frases: fr.map((_, k) => ({ e: exprs[(k + idx) % exprs.length], i: 0.5 + 0.1 * (k % 4), tom: tons[k % tons.length] })) } : null;
        ctx.FALAS_META[chaveVoz(txt)] = meta; ctx.rostos.length = 0; ctx.toques.length = 0;
        const quem: any = { inst: { emocao: (o: object) => { quem.emo = num(o); }, conversa: (ev: object) => { quem.ev = num(ev); } } };
        const D1: any = { nome: 'quem', quem, escreve: Object.assign(E1, { nos: [[{ nodeValue: '' }, txt]] }) };
        const D2: any = { escreve: E2 }, CONV2 = {};
        ctx.DLG.atual = D1; Object.assign(ctx.CONV, { E: null, c: 0, tb: 1, fr: null, q: null, bracos: true });
        const b1 = semente(idx + 1), b2 = semente(idx + 1), e1 = semente(idx + 99), e2 = semente(idx + 99), c1 = semente(idx + 7), c2 = semente(idx + 7);
        const rostos2: string[] = []; let toques2 = 0;
        for (let f = 0; f < 60 * 12; f++) {
          const dt = f % 7 ? 1 / 60 : 1 / 30;
          O.passoDialogo(dt);
          const boca1 = num(com(b1, () => O.bocaFala(D1, dt)));
          com(e1, () => O.emocaoFala());
          com(c1, () => O.corpoConversa(dt));
          if (D2.escreve) { const r = passoEscrita(D2.escreve, dt); rostos2.push(...r.rostos); if (r.letra) toques2++; if (D2.escreve.c >= D2.escreve.total) D2.escreve = null; }
          const boca2 = num(bocaFala(D2, dt, b2));
          const emo2 = emocaoFala(EMO2, D2, (t: string) => ctx.FALAS_META[chaveVoz(t)], { aleatorio: e2 });
          const ev2 = conversaDe(CONV2, D2, dt, { aleatorio: c2 });
          expect(D2.escreve ? D2.escreve.c : -1).toBe(D1.escreve ? D1.escreve.c : -1);
          expect(boca2).toEqual(boca1);
          expect(emo2 ? num(emo2) : undefined).toEqual(quem.emo);
          if (ev2) { const { ouveAcena, ...resto } = ev2; expect(ouveAcena).toBe(false); expect(resto).toEqual(quem.ev); }
          quadros++;
        }
        expect(rostos2).toEqual(ctx.rostos);
        expect(toques2).toBe(ctx.toques.length);
      }
    });
    expect(quadros).toBeGreaterThan(100000);
  }, 120000);

  test('com voz gravada: a escrita e a boca seguem o relógio do áudio', () => {
    const { O, ctx } = origem();
    corpus.slice(0, 120).forEach((s, idx) => {
      const pag = paginasDe(s)[0], E1 = novaEscrita(pag), E2 = novaEscrita(pag), S = silabas(E1.txt);
      if (!S.length) return;
      // um índice inventado: sílabas de 0,12–0,2 s com vãos e um envelope qualquer
      const r = semente(idx + 500), tempos: number[] = []; let t = 5;
      for (const _ of S) { const a = t, v = a + 3 + Math.floor(r() * 5), f = v + 6 + Math.floor(r() * 8); tempos.push(a, v, f); t = f + (r() < 0.2 ? 15 : 0); }
      const R = { a: 'x', d: (t + 10) / 100, s: tempos, e: Array.from({ length: t + 10 }, () => Math.floor(r() * 36).toString(36)).join('') };
      const V2 = vozDaPagina(R, E2)!;
      const V1 = { ...V2, E: Object.assign(E1, { nos: [[{ nodeValue: '' }, E1.txt]] }), env: V2.env.slice() };
      const D1: any = { escreve: E1, voz: V1, quem: null }, D2: any = { escreve: E2, voz: V2 };
      ctx.DLG.atual = D1;
      for (let f = 0; f < 60 * 10; f++) {
        const dt = 1 / 60;
        O.passoDialogo(dt);
        const boca1 = num(O.bocaFala(D1, dt));
        passoVoz(V2, dt);
        if (D2.escreve) { if (V2.vivo) vozEscrita(V2, D2.escreve); if (D2.escreve.c >= D2.escreve.total) D2.escreve = null; }
        expect(num(bocaFala(D2, dt))).toEqual(boca1);
        expect(D2.escreve ? D2.escreve.c : -1).toBe(D1.escreve ? D1.escreve.c : -1);
      }
    });
  });
});
