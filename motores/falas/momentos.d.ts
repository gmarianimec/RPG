/** Um momento: quando um evento do motor de jogo casa com `quando`, `quem` diz `linhas`. */
export interface Momento<E extends { t: string }> {
  id: string;
  quando: ({ t: E['t'] } & Record<string, unknown>) | ((ev: E) => boolean);
  vez?: 'primeira' | 'sempre';
  quem: string;
  linhas: string | string[] | ((ev: E) => string | string[]);
}
export interface FalaEscolhida<E> { id: string; quem: string; linhas: string | string[]; evento: E }
export declare function casa<E extends { t: string }>(quando: Momento<E>['quando'], ev: E): boolean;
export declare function falasDe<E extends { t: string }>(eventos: readonly E[], jaDitas: readonly string[] | null | undefined, momentos: readonly Momento<E>[]):
  { falas: FalaEscolhida<E>[]; jaDitas: string[] };
export declare function refazerJaDitas<E extends { t: string }>(eventos: readonly E[], momentos: readonly Momento<E>[]): string[];
