// paginas.mjs: as páginas que a caixa de diálogo mostra para as falas de um JSON, com as sílabas de cada uma e a emoção de cada
// frase, pelas mesmas funções do motor (silabas.js, marcas.js, emocao.js). O gera.py chama; dá para rodar à mão para conferir:
//   node motores/falas/ferramentas/voz/paginas.mjs falas.json > paginas.json
// Saída: [{ quem, chave, txt, frases:[{ txt, e, i, tom, vel, pausa }] | null, silabas:[{ i, iv, c, pausa }] }]
//   (iv: a primeira vogal da sílaba; c: essa vogal; vel e pausa: emocaoDe, a velocidade da frase e o silêncio depois dela)
import fs from 'node:fs';
import { paginasDe, silabas, frasesDe, chaveVoz } from '../../silabas.js';
import { lerMarcas } from '../../marcas.js';
import { emocaoDe } from '../../emocao.js';

const arq = process.argv[2];
if(!arq){ console.error('uso: node paginas.mjs <falas.json>'); process.exit(1); }
const falas = JSON.parse(fs.readFileSync(arq, 'utf8')), out = [];
for(const f of falas) for(const p of paginasDe(String(f.texto))){ const { txt } = lerMarcas(p), fm = f.frases;
  const frases = fm && fm.length ? frasesDe(txt).map(([a, b], k) => { const x = fm[Math.min(k, fm.length - 1)], o = emocaoDe(x.e, x.i, x.tom);
    return { txt:txt.slice(a, b + 1).trim(), e:x.e, i:x.i ?? null, tom:x.tom || null, vel:+o.vel.toFixed(3), pausa:+o.pausa.toFixed(3) }; }).filter(x => x.txt) : null;
  out.push({ quem:f.quem, chave:chaveVoz(txt), txt, frases,
    silabas:silabas(txt).map(s => { const iv = s.v2 ? s.i - 1 : s.i; return { i:s.i, iv, c:txt[iv], pausa:s.pausa }; }) }); }
process.stdout.write(JSON.stringify(out, null, 1));
