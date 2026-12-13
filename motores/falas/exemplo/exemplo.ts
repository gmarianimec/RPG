/** Exemplo do motor de falas: eventos do motor de jogo → momentos → diálogo → caixa, rosto e voz. */
import { criarDialogo, falasDe, EXPRESSOES, type Momento, type Retrato, type IndiceVozes, type Expressao } from '../index.js';
import { criarCaixa } from '../caixa.js';
import { criarTocadorVoz } from '../voz.js';
import type { Evento } from '../../../src/motor/tipos';
import { desenharRosto } from './rosto';

const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T;

// ---- as falas são uma tabela de momentos: o motor emite eventos, a tela escolhe e enfileira (texto genérico de exemplo)
const MOMENTOS: Momento<Evento>[] = [
  { id: 'sino', quando: { t: 'SinoTocado', respondeu: true }, quem: 'Viajante',
    linhas: 'Bom dia! [sorriso]Que bom que você chegou. A estrada até aqui é longa, e o vento não ajuda.' },
  { id: 'sobrecarga', quando: { t: 'Sobrecarga' }, vez: 'sempre', quem: 'Viajante',
    linhas: 'Veja: cada sílaba mexe a boca de um jeito. [surpresa]Mapa, fivela, sol, uva… percebe a diferença?' },
  { id: 'fim', quando: (ev) => ev.t === 'Fim' && ev.tipo === 'selado', quem: 'Viajante',
    linhas: ['[firmeza]É isso. As falas saem dos eventos do jogo; a caixa só mostra.', '[sorriso]Até a próxima!'] },
];
const EVENTOS: Record<string, Evento> = {
  sino: { t: 'SinoTocado', mundo: 'E', id: 'x', respondeu: true },
  sino2: { t: 'SinoTocado', mundo: 'E', id: 'x', respondeu: true },
  sobrecarga: { t: 'Sobrecarga', abertas: 3 },
  fim: { t: 'Fim', tipo: 'selado' },
};

// ---- um retrato cujo atlas é desenhado aqui mesmo (12 quadros, 4 × 3): a arte de verdade entraria no lugar
function atlas(): HTMLCanvasElement {
  const q = 128, c = document.createElement('canvas'); c.width = q * 4; c.height = q * 3;
  const g = c.getContext('2d')!;
  EXPRESSOES.forEach((e, i) => {
    const x = (i % 4) * q, y = Math.floor(i / 4) * q;
    const boca = e === 'fala' ? { abre: 0.7, bico: 0, estica: 0.1, aperta: 0, morde: 0 } : e === 'surpresa' ? { abre: 0.5, bico: 0.5, estica: 0, aperta: 0, morde: 0 }
      : e === 'riso' ? { abre: 0.45, bico: 0, estica: 0.5, aperta: 0, morde: 0 } : { abre: 0, bico: 0, estica: 0, aperta: 0.2, morde: 0 };
    desenharRosto(g, x + q / 2, y + q * 0.55, q * 0.36, { boca, olhos: e === 'paz' ? 0 : 1, expr: e });
  });
  return c;
}
const RETRATO: Retrato = { imagem: atlas(), colunas: 4, quadros: EXPRESSOES, cor: '#3f5a4a' };

// ---- o motor
const tocador = criarTocadorVoz({ base: './voz/' });
let vozes: IndiceVozes = {};
const dialogo = criarDialogo({ retratos: { Viajante: RETRATO }, vozes: (k) => vozes[k], tocador,
  calmo: () => matchMedia('(prefers-reduced-motion: reduce)').matches });
const caixa = criarCaixa();
caixa.aoAvancar(() => dialogo.avancar());
let jaDitas: string[] = [];

function emitir(ev: Evento): void {
  const r = falasDe([ev], jaDitas, MOMENTOS);
  jaDitas = r.jaDitas;
  const li = document.createElement('li');
  li.textContent = `${ev.t} → ${r.falas.map((f) => f.id).join(', ') || '(nenhuma fala: já dita)'}`;
  $('#log').prepend(li);
  for (const f of r.falas) void dialogo.falar(f.quem, f.linhas);
}
document.querySelectorAll<HTMLButtonElement>('[data-ev]').forEach((b) => b.addEventListener('click', () => emitir(EVENTOS[b.dataset.ev!])));
addEventListener('keydown', (e) => {
  if (!dialogo.aberto()) return;
  if (e.key === 'Escape') { dialogo.avancar(true); e.preventDefault(); }
  else if (e.key === 'Enter' || e.key === ' ' || e.key.toLowerCase() === 'e') { dialogo.avancar(); e.preventDefault(); }
});
for (const ev of ['pointerdown', 'keydown']) addEventListener(ev, () => tocador.destravar(), { passive: true });

$('#comecar').addEventListener('click', () => { $('#intro').hidden = true; tocador.destravar(); emitir(EVENTOS.sino); });

// ---- barras das cinco formas da boca
const NOMES = ['abre', 'bico', 'estica', 'aperta', 'morde'] as const;
$('#bocas').innerHTML = NOMES.map((n) => `<span>${n}</span><i data-b="${n}"></i>`).join('');

// ---- tique da escrita (som sintetizado, sem arquivo)
let ac: AudioContext | null = null;
function tique(): void {
  try { ac ??= new AudioContext(); } catch { return; }
  if (ac.state !== 'running') return;
  const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime;
  o.frequency.value = 1250; o.type = 'square'; g.gain.setValueAtTime(0.008, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.02);
  o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 0.03);
}

// ---- laço
const tela = $<HTMLCanvasElement>('#rosto'), g = tela.getContext('2d')!;
let antes = performance.now(), pisca = 2, fechado = 0;
function quadro(agora: number): void {
  const dt = Math.min(0.1, (agora - antes) / 1000); antes = agora;
  const v = dialogo.passo(dt);
  caixa.mostrar(v);
  if (v.letra && !v.voz) tique();
  if ((pisca -= dt) <= 0) { fechado = 0.13; pisca = 2.5 + Math.random() * 3.5; }
  fechado -= dt;
  const expr: Expressao = dialogo.atual()?.rosto ?? 'calma';
  g.fillStyle = '#1d2026'; g.fillRect(0, 0, tela.width, tela.height);
  desenharRosto(g, tela.width / 2, tela.height * 0.5, tela.height * 0.3, { boca: v.boca, olhos: fechado > 0 ? 0 : 1, expr });
  g.fillStyle = '#8a919c'; g.font = '14px system-ui'; g.fillText(`expressão: ${expr}${v.voz ? ' · voz gerada' : v.aberto ? ' · relógio de sílabas' : ''}`, 14, 24);
  for (const n of NOMES) $<HTMLElement>(`[data-b="${n}"]`).style.width = `${Math.round(v.boca[n] * 100)}%`;
  requestAnimationFrame(quadro);
}
fetch('./voz/vozes.json').then((r) => r.json()).then((j: IndiceVozes) => { vozes = j; }).catch(() => {});
requestAnimationFrame(quadro);
