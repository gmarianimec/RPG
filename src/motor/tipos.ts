/** Tipos do motor. Tudo aqui é dado puro: serializável, sem funções. */

export type Mundo = 'E' | 'V'; // Elyndor | Vaelora
export type Quem = 'caelan' | 'lyara';
export type IdPassagem = 'P' | 'a' | 'b' | 'c';
export type IdSino = 'x' | 'y' | 'z';
export type Dir = 'n' | 's' | 'l' | 'o';

export type Celula =
  | { t: 'chao' }
  | { t: 'parede' }
  | { t: 'vazio' }
  | { t: 'passagem'; id: IdPassagem }
  | { t: 'alavanca'; passagem: IdPassagem }
  | { t: 'sino'; id: IdSino }
  | { t: 'portao'; sino: IdSino }
  | { t: 'placa' }
  | { t: 'evacuar' }
  | { t: 'inscricao' }
  | { t: 'ancora' };

export interface Mapa {
  w: number;
  h: number;
  celulas: Record<Mundo, Celula[][]>; // [y][x]
  inicio: Record<Quem, Pos>;
}

export interface Pos {
  mundo: Mundo;
  x: number;
  y: number;
}

/** fechada: nunca abriu · aberta · selada: fechada de propósito, para sempre · destruída: colisão */
export type EstadoPassagem = 'fechada' | 'aberta' | 'selada' | 'destruida';

export interface Passagem {
  estado: EstadoPassagem;
  /** lei IX: cada lado precisa ser armado no seu próprio mundo */
  armada: Record<Mundo, boolean>;
}

export type TipoFim = 'estabilizado' | 'selado' | 'colisao';

export interface Estado {
  v: 1;
  ativo: Quem;
  pers: Record<Quem, Pos>;
  passagens: Record<IdPassagem, Passagem>;
  /** chave `${mundo}:${sino}` → aberto? */
  portoes: Record<string, boolean>;
  deriva: number;
  acoes: number;
  suprimentos: boolean;
  conhecimento: boolean;
  evacuacao: { iniciada: boolean; progresso: number; interrompida: boolean };
  fim: TipoFim | null;
}

export type Comando =
  | { t: 'mover'; dir: Dir }
  | { t: 'alternar' }
  | { t: 'atravessar' }
  | { t: 'selar' }
  | { t: 'esperar' }
  | { t: 'selagemBruta' }
  | { t: 'estabilizar' };

export type Evento =
  | { t: 'Moveu'; quem: Quem; para: Pos }
  | { t: 'Alternou'; ativo: Quem }
  | { t: 'SinoTocado'; mundo: Mundo; id: IdSino; respondeu: boolean }
  | { t: 'PortaoMudou'; mundo: Mundo; sino: IdSino; aberto: boolean }
  | { t: 'PortaoImpedido'; mundo: Mundo; sino: IdSino }
  | { t: 'AlavancaArmada'; mundo: Mundo; passagem: IdPassagem }
  | { t: 'PassagemAberta'; id: IdPassagem; abertas: number }
  | { t: 'Sobrecarga'; abertas: number }
  | { t: 'Atravessou'; quem: Quem; de: Mundo; para: Mundo; id: IdPassagem }
  | { t: 'PassagemSelada'; id: IdPassagem }
  | { t: 'SuprimentosGarantidos' }
  | { t: 'EvacuacaoIniciada' }
  | { t: 'EvacuacaoConcluida' }
  | { t: 'EvacuacaoInterrompida'; salvas: number }
  | { t: 'ConhecimentoObtido' }
  | { t: 'InscricaoIlegivel' }
  | { t: 'AncoraTocada'; quem: Quem }
  | { t: 'DerivaAviso'; nivel: 50 | 75 | 90 }
  | { t: 'Fim'; tipo: TipoFim };

/** Recusa é resposta normal de jogo, não exceção. */
export type Erro =
  | 'fim-de-jogo'
  | 'bloqueado'
  | 'ocupado'
  | 'sem-passagem'
  | 'passagem-fechada'
  | 'destino-ocupado'
  | 'longe-da-ancora'
  | 'sem-conhecimento'
  | 'precisa-dos-dois-lados'
  | 'conexoes-demais';

export type Resultado = { estado: Estado; eventos: Evento[] } | { erro: Erro };
