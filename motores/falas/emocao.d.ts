import type { Expressao } from './marcas.js';
import type { Falante } from './boca.js';
export interface NumerosEmocao {
  sorriso: number; olhos: number; meio: number; sobe: number; inclina: number; queixo: number; lembra: number; baixo: number;
  aceno: number; ritmo: number; fala: number; vel: number; pausa: number;
}
export type Tom = 'carinho' | 'animo' | 'brincadeira' | 'orgulho' | 'saudade' | 'alivio' | 'lembranca';
export interface Emocao extends NumerosEmocao { e?: Expressao; tom?: string | null; frase?: number; lado?: -1 | 1; calmo?: boolean }
export interface MetaPagina { frases: { e: Expressao; i: number; tom?: string }[] }
export declare const EMOCOES: Record<Exclude<Expressao, 'fala'>, NumerosEmocao>;
export declare const TONS: Record<Tom, Partial<NumerosEmocao>>;
export declare const ROSTO_EMO: (keyof NumerosEmocao)[];
export declare function emocaoDe(e: Expressao | string, i?: number | null, tom?: string | null): Emocao;
export declare function emocaoFala(EMO: object, D: Falante | null, meta: MetaPagina | null | ((txt: string) => MetaPagina | null | undefined),
  o?: { aleatorio?: () => number; calmo?: boolean }): Emocao | null;
export interface EventoConversa {
  fala: 0 | 1; batida: number; fim: '' | ',' | '.' | '!' | '?'; calmo: boolean; bracos: boolean;
  pergunta?: boolean; exclama?: boolean; frac?: number; ouveAcena: boolean;
}
export declare function conversaDe(CONV: object, D: Falante | null, dt: number,
  o?: { calmo?: boolean; bracos?: boolean; ouvinte?: boolean; aleatorio?: () => number }): EventoConversa | null;
