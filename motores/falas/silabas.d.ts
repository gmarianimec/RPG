/** Formas da boca, de 0 a 1. */
export interface Boca { abre: number; bico: number; estica: number; aperta: number; morde: number }
export interface Silaba {
  /** posição da vogal no texto */
  i: number;
  /** pausa depois dela (s): 0,12 na vírgula, 0,28 no ponto */
  pausa: number;
  /** ataque (consoante) */
  o: Boca;
  /** vogal */
  v: Boca;
  /** segunda vogal do ditongo */
  v2: Boca | null | undefined;
}
export interface Peso { p: number; ini: boolean; fim: boolean }
/** a frase: [início, fim (índice da pontuação), pontuação] */
export type Frase = [number, number, string];
export declare const VOGAL: Record<string, [number, number, number]>;
export declare const LETRA: RegExp;
export declare const BOCA0: Boca;
export declare const ATONAS: Set<string>;
export declare const ACENTO: RegExp;
export declare function silabas(texto: string): Silaba[];
export declare function pesosFala(S: Silaba[], texto: string): Peso[];
export declare function frasesDe(texto: string): Frase[];
export declare function paginasDe(texto: string): string[];
export declare function chaveVoz(texto: string): string;
