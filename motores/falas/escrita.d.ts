import type { Expressao, Marca } from './marcas.js';
import type { Voz } from './voz.js';
export interface Escrita { txt: string; total: number; c: number; som: number; pausa: number; marcas: Marca[]; mk: number }
export declare function novaEscrita(pagina: string): Escrita;
export declare function rostosPassados(E: Escrita): Expressao[];
export declare function passoEscrita(E: Escrita, dt: number): { letra: boolean; rostos: Expressao[] };
export declare function vozEscrita(V: Voz, E: Escrita): void;
