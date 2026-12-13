import type { Boca, Silaba, Peso } from './silabas.js';
import type { Escrita } from './escrita.js';
import type { Voz } from './voz.js';
import type { Emocao } from './emocao.js';
/** O relógio da boca (criado por bocaFala dentro de D.fala). */
export interface RelogioFala {
  E: Escrita; S: Silaba[]; k: number; u: number; dur: number; amp: number; espera: number; pausou: boolean; tFim: number; out: Boca;
  pesos?: Peso[]; ultA?: number;
}
/** O estado de apresentação de quem fala. */
export interface Falante { escreve?: Escrita | null; fala?: RelogioFala; voz?: Voz | null; tom?: Emocao | null }
export declare function bocaFala(D: Falante, dt: number, aleatorio?: () => number): Boca;
export declare function vozBoca(F: RelogioFala, V: Voz): Boca;
export declare function bocaTom(T: Emocao, F: RelogioFala, alvo: Boca, f: number, g: number, k: number, dt: number): Boca;
