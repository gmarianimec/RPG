import { AJUSTE } from '../motor/ajuste';
import type { Erro, Evento, IdPassagem, Mundo, Quem } from '../motor/tipos';
import type { Resumo } from '../motor/motor';

export const NOME: Record<Quem, string> = { caelan: 'Caelan', lyara: 'Lyara' };
export const MUNDO: Record<Mundo, string> = { E: 'Elyndor', V: 'Vaelora' };
export const PASSAGEM: Record<IdPassagem, string> = { P: 'Ponte', a: 'Comercial', b: 'Residencial', c: 'Arqueológica' };

export type Tom = '' | 'forte' | 'ruim';

/** Texto de um evento para o registro. null = não vale uma linha. */
export function narrar(ev: Evento): [string, Tom] | null {
  switch (ev.t) {
    case 'Moveu': case 'Alternou': return null;
    case 'SinoTocado':
      return ev.respondeu
        ? [`O sino ${ev.id} soa em ${MUNDO[ev.mundo]}. Do outro lado, algo responde.`, '']
        : [`O sino ${ev.id} soa em ${MUNDO[ev.mundo]}. Nada responde do outro lado.`, ''];
    case 'PortaoMudou':
      return [`O portão ${ev.sino.toUpperCase()} em ${MUNDO[ev.mundo]} ${ev.aberto ? 'destrava e abre' : 'fecha'}.`, ''];
    case 'PortaoImpedido': return [`O portão ${ev.sino.toUpperCase()} não fecha: há alguém no vão.`, ''];
    case 'AlavancaArmada': return [`Lado de ${MUNDO[ev.mundo]} da passagem ${PASSAGEM[ev.passagem]} armado.`, ''];
    case 'PassagemAberta': return [`A passagem ${PASSAGEM[ev.id]} abre. Conexões: ${ev.abertas}/${AJUSTE.capacidade}.`, 'forte'];
    case 'Sobrecarga': return [`SOBRECARGA: ${ev.abertas} passagens abertas, acima do que a Âncora sustenta. A deriva corre ${AJUSTE.taxaDeriva[Math.min(ev.abertas, AJUSTE.taxaDeriva.length - 1)]}× mais rápido enquanto passarem de ${AJUSTE.capacidade}.`, 'ruim'];
    case 'Atravessou': return [`${NOME[ev.quem]} atravessa a ${PASSAGEM[ev.id]} para ${MUNDO[ev.para]}.`, ''];
    case 'PassagemSelada': return [`A passagem ${PASSAGEM[ev.id]} foi selada. Não abre mais.`, 'forte'];
    case 'SuprimentosGarantidos': return ['Os dois juntos nas placas: o celeiro abre. Suprimentos garantidos.', 'forte'];
    case 'EvacuacaoIniciada': return ['O abrigo abre. As famílias começam a sair pela passagem Residencial — mantenha-a aberta.', 'forte'];
    case 'EvacuacaoConcluida': return ['Todas as famílias atravessaram.', 'forte'];
    case 'EvacuacaoInterrompida': return [`A rota fechou. ${ev.salvas} de ${AJUSTE.familias} famílias atravessaram.`, 'ruim'];
    case 'ConhecimentoObtido': return ['Lyara decifra a inscrição: o procedimento de estabilização da Âncora.', 'forte'];
    case 'InscricaoIlegivel': return ['Caelan reconhece os traços, mas não consegue ler. Lyara conseguiria.', ''];
    case 'AncoraTocada': return [`${NOME[ev.quem]} toca a Âncora. Ela ainda sustenta a região.`, ''];
    case 'DerivaAviso': return [`A deriva chegou a ${ev.nivel}%.`, ev.nivel >= 75 ? 'ruim' : 'forte'];
    case 'Fim': return null;
  }
}

export const RECUSA: Record<Erro, string> = {
  'fim-de-jogo': '',
  'bloqueado': '',
  'ocupado': '',
  'sem-passagem': 'Não há passagem aqui.',
  'passagem-fechada': 'Esta passagem não está aberta.',
  'destino-ocupado': 'Do outro lado, alguém ocupa exatamente este ponto.',
  'longe-da-ancora': 'É preciso estar junto da Âncora.',
  'sem-conhecimento': 'Ninguém sabe o procedimento. A inscrição da ruína o descreve.',
  'precisa-dos-dois-lados': 'A Âncora precisa de um de vocês em cada mundo, junto dela.',
  'conexoes-demais': `A Âncora só estabiliza com até ${AJUSTE.capacidade} passagens abertas.`,
};

export function epilogo(r: Resumo): { titulo: string; itens: string[] } {
  const titulo = r.fim === 'estabilizado' ? 'A região foi estabilizada'
    : r.fim === 'selado' ? 'A região foi selada' : 'Os mundos colidiram';
  const itens: string[] = [];
  if (r.fim === 'colisao') itens.push('A deriva chegou ao limite. Tudo o que estava aberto foi destruído.');
  if (r.fim === 'selado') itens.push('Todas as passagens foram fechadas de uma vez. Rápido e seguro — e nada ficou ligado.');
  if (r.fim === 'estabilizado')
    itens.push(r.passagensMantidas.length
      ? `Ficaram abertas e estáveis: ${r.passagensMantidas.map((p) => PASSAGEM[p]).join(' e ')}.`
      : 'A Âncora está estável, mas nenhuma passagem restou aberta.');
  itens.push(r.suprimentos ? 'Os suprimentos chegaram a quem precisava.' : 'Os suprimentos ficaram na câmara.');
  itens.push(r.familiasSalvas === r.familiasTotal ? 'Todas as famílias saíram do abrigo.'
    : r.familiasSalvas > 0 ? `${r.familiasSalvas} de ${r.familiasTotal} famílias saíram do abrigo.`
    : 'Nenhuma família saiu do abrigo.');
  itens.push(r.conhecimento ? 'O procedimento dos antigos foi lido e não se perde mais.' : 'A inscrição não foi lida.');
  itens.push(r.juntos ? `Caelan e Lyara estão juntos em ${MUNDO[r.juntos]}.`
    : r.podemSeReencontrar ? 'Caelan e Lyara terminaram em mundos diferentes, mas ainda há por onde atravessar.'
    : 'Caelan e Lyara terminaram em mundos diferentes, sem passagem entre eles.');
  return { titulo, itens };
}

/** O que se vê ao entrar numa câmara fechada: descrição do lugar, não instrução. */
export const AO_ENTRAR: Record<'suprimentos' | 'familias' | 'conhecimento', string> = {
  suprimentos: 'Câmara do celeiro, em Elyndor. Duas placas no chão; o mecanismo é pesado demais para uma pessoa só.',
  familias: 'Abrigo de Vaelora. As famílias estão presas aqui dentro. A alavanca E abre o abrigo; a única saída é a passagem por onde você entrou.',
  conhecimento: 'Ruína de Vaelora. Uma inscrição cobre a parede, numa escrita antiga.',
};
