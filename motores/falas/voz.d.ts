import type { Escrita } from './escrita.js';
import type { Silaba } from './silabas.js';
/** Uma entrada do índice de vozes (ferramentas/voz/gera.py). */
export interface EntradaVoz {
  /** arquivo sem extensão (.webm e .mp3) */
  a: string;
  /** duração (s) */
  d: number;
  /** por sílaba: [início, início da vogal, fim] em centésimos de segundo */
  s: number[];
  /** envelope a 100 Hz, 0..35 em base 36 */
  e: string;
}
export type IndiceVozes = Record<string, EntradaVoz>;
export interface Gravacao { b?: AudioBuffer; falhou?: boolean }
export interface TocadorVoz {
  destravar(): void;
  ligado(): boolean;
  contexto(): AudioContext | null;
  carregar(a: string): Gravacao;
  tocar(buffer: AudioBuffer, aoAcabar: () => void): AudioBufferSourceNode;
  volume(v: number): void;
}
export interface Voz {
  R: EntradaVoz; E: Escrita; S: Silaba[]; env: Float32Array; t: number; vivo: boolean; fim: boolean; espera: number; kc: number;
  sim: boolean; P: Gravacao | null; fonte: AudioBufferSourceNode | null; t0: number; tocador: TocadorVoz | null;
}
export declare function vozDaPagina(R: EntradaVoz | null | undefined, E: Escrita | null | undefined, tocador?: TocadorVoz | null): Voz | null;
export declare function passoVoz(V: Voz, dt: number): boolean;
export declare function pararVoz(V: Voz | null | undefined): void;
export declare function criarTocadorVoz(o?: { base?: string; ligado?: () => boolean }): TocadorVoz;
