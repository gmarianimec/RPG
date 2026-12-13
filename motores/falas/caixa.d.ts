import type { VistaDialogo } from './dialogo.js';
export declare const CSS: string;
export declare function criarCaixa(o?: { pai?: HTMLElement; dica?: string }): {
  el: HTMLDivElement; mostrar(v: VistaDialogo): void; aoAvancar(fn: () => void): void; remover(): void;
};
