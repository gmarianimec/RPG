/** Tipos do avatar.js (three.js 0.186 em tempo real). Só servem se o jogo for 3D em tempo real (pedido 002, decisão 9). */
// Sem depender dos tipos do three (o projeto não tem three como dependência): os objetos do three entram como tipos abertos.
/** um THREE.Object3D */
export type Object3D = { position: Vetor3; rotation: Vetor3; [k: string]: any };
/** um THREE.Vector3 (ou qualquer x, y, z) */
export interface Vetor3 { x: number; y: number; z: number }
/** um THREE.Texture (o ambiente para reflexos), ou null */
export type Textura = object;

/** Formas da boca, de 0 a 1 (as mesmas do motor de falas). */
export interface Boca { abre: number; bico: number; estica: number; aperta: number; morde: number }

/** O corpo na conversa neste quadro (o motor de falas calcula: conversaDe). */
export interface EventoConversa {
  fala?: number; pergunta?: boolean; exclama?: boolean; frac?: number; batida?: number; fim?: string; ouve?: number; calmo?: boolean; bracos?: boolean;
}

export interface Pessoa {
  root: Object3D;
  /** avança animações (andar/correr pela velocidade em m/s), olhar, piscar, fala, emoção e corpo */
  atualizar(dt: number, vel: number): void;
  /** fator de altura (1 = 1,75 m) */
  fv: number;
  sorrir(seg: number, nivel?: number): void;
  /** abertura da boca neste quadro (0..1) ou as cinco formas */
  falar(v: number | Boca): void;
  /** vira a cabeça para um ponto do mundo neste quadro (null: solta) */
  olharPara(v: Vetor3 | null): void;
  conversa(ev: EventoConversa): void;
  emocao(o: object): void;
  emocaoEstado(): object | null;
  prepararFios(urgente?: boolean, prio?: number): Promise<unknown>;
  fiosAgora(): Promise<unknown>;
  liberarFios(): void;
  fiosProntos(): boolean;
  postura(on: boolean): void;
  mao(v: Vetor3): Vetor3 | null;
  gesto(tipo: string, dur?: number): Promise<void>;
  temSorriso: boolean;
  temFala: boolean;
  temArticula: boolean;
}

export declare function carregarPessoa(nome: string, ambiente?: Textura | null, base?: string): Promise<Pessoa>;
export declare function baixarPessoa(nome: string, base?: string): Promise<ArrayBuffer>;
export declare function progressoPessoa(nome: string, base?: string): number;
export declare function configurarRostos(o?: {
  perfis?: Record<string, object>;
  referencia?: object | null;
  bocaRef?: object | null;
  dentesFrente?: Record<string, object>;
  manterRoupa?: (nome: string, extras: object) => boolean;
}): { perfis: string[]; referencia: boolean; bocaRef: boolean; dentesFrente: Record<string, object> };
export interface Tarefa<T> extends Promise<T> { urgente(): Tarefa<T>; agora(): Tarefa<T>; cancelar(): void; prioridade(n: number): Tarefa<T> }
export declare function aosPoucos<T>(gerador: Generator<unknown, T>, prio?: number, nome?: string): Tarefa<T>;
export declare const AOS_POUCOS: { orcamento: number; [k: string]: unknown };
