import type { Boca } from './silabas.js';
import type { Expressao } from './marcas.js';
import type { Retrato } from './retratos.js';
import type { EntradaVoz, IndiceVozes, TocadorVoz } from './voz.js';
import type { Emocao, MetaPagina } from './emocao.js';
import type { Falante } from './boca.js';
export interface VistaDialogo {
  aberto: boolean; nome: string; texto: string; mais: '▼' | '■'; escrevendo: boolean;
  retrato: Retrato | null; quadro: Expressao | null; trocou: boolean; boca: Boca; letra: boolean; emocao: Emocao | null; voz: boolean;
}
export interface OpcoesDialogo {
  retratos?: Record<string, Retrato>;
  vozes?: IndiceVozes | ((chave: string) => EntradaVoz | null | undefined) | null;
  tocador?: TocadorVoz | null;
  simularVoz?: boolean;
  meta?: MetaPagina | null | ((txt: string) => MetaPagina | null | undefined);
  calmo?: boolean | (() => boolean);
  aleatorio?: () => number;
}
export interface FalaAtual extends Falante { nome: string; pags: string[]; i: number; quem: unknown; rosto: Expressao | null; txt: string }
export interface Dialogo {
  falar(nome: string, linhas: string | string[], quem?: unknown): Promise<void>;
  avancar(tudo?: boolean): 'completou' | 'pagina' | 'proxima' | 'fim' | null;
  passo(dt: number): VistaDialogo;
  limpar(): void;
  aberto(): boolean;
  atual(): FalaAtual | null;
  fila(): number;
  vista: VistaDialogo;
}
export declare function criarDialogo(o?: OpcoesDialogo): Dialogo;
