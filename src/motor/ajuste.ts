/** Números de balanceamento. Mexer aqui, nunca espalhar literais pelo motor. */
export const AJUSTE = {
  /** quantas Passagens a Âncora regional sustenta abertas com segurança */
  capacidade: 2,
  /** deriva somada por ação, indexada pelo número de Passagens abertas */
  taxaDeriva: [1, 1, 1, 4, 8],
  /** ao chegar aqui, colisão: tudo que está aberto é destruído */
  derivaMax: 400,
  /** ações com a Passagem residencial aberta para tirar todas as famílias */
  ticksEvacuacao: 40,
  familias: 12,
} as const;
