import type { Expressao } from './marcas.js';
export { EXPRESSOES } from './marcas.js';
export interface Retrato {
  imagem?: CanvasImageSource & { width: number | SVGAnimatedLength; height: number | SVGAnimatedLength; naturalWidth?: number; naturalHeight?: number };
  arq?: string;
  colunas: number;
  quadros: string[];
  camadas?: Record<string, string>;
  cor?: string;
}
export interface Recorte { sx: number; sy: number; sw: number; sh: number }
export declare const CAMADAS: Record<string, string>;
export declare function quadroDe(R: Retrato, e: string): { tam: string; pos: string } | null;
export declare function fundoDe(R: Retrato, e: string): { img: string; tam: string; pos: string } | null;
export declare function recortesDe(R: Retrato, e: string, W: number, H: number): Recorte[] | null;
export declare function desenharRetrato(g: CanvasRenderingContext2D, R: Retrato, e: string, x: number, y: number, w: number, h: number): boolean;
export declare function rostoVivo(D: { rosto: Expressao | null; escreve?: { pausa: number } | null; vivo?: object }, dt: number, calmo?: boolean, aleatorio?: () => number): Expressao | null;
