export type Expressao = 'calma' | 'sorriso' | 'riso' | 'surpresa' | 'tristeza' | 'raiva' | 'receio' | 'firmeza' | 'duvida' | 'vergonha' | 'paz' | 'fala';
export declare const EXPRESSOES: Expressao[];
export declare function semMarcas(s: string): string;
export declare function semMarcas(s: null | undefined): null | undefined;
export declare function marcasEmHtml(s: string): string;
export interface Marca { at: number; e: Expressao }
export declare function lerMarcas(pagina: string): { txt: string; marcas: Marca[] };
