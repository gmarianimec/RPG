/**
 * Dicas sob demanda, em três níveis para a mesma situação:
 *   1 independente — uma pergunta que aponta o princípio, sem nomear peças;
 *   2 contextual   — nomeia as peças envolvidas e a regra que as liga;
 *   3 orientado    — a ação exata, com personagem e lugar.
 * Função pura do estado: não decide nada no jogo, não aparece sozinha.
 * `chave` identifica a situação; a tela volta ao nível 1 quando ela muda.
 * `passo` é a mesma ação do nível 3 em forma de dado (usada pelos testes).
 */
import { AJUSTE } from './ajuste';
import { ESTACAO, posicoes } from './mapas';
import { abertas, caminho, juntoDaAncora } from './motor';
import type { Celula, Estado, IdPassagem, IdSino, Mundo, Pos, Quem } from './tipos';

export type Faz = 'usar' | 'ir' | 'atravessar' | 'selar' | 'estabilizar';
export interface Passo { quem: Quem; faz: Faz; x: number; y: number }
export interface Dica { chave: string; textos: [string, string, string]; passo: Passo | null }

const NOME: Record<Quem, string> = { caelan: 'Caelan', lyara: 'Lyara' };
const MUNDO: Record<Mundo, string> = { E: 'Elyndor', V: 'Vaelora' };
const PASS: Record<IdPassagem, string> = { P: 'Ponte', a: 'Comercial (a)', b: 'Residencial (b)', c: 'Arqueológica (c)' };
const ALAV: Record<IdPassagem, string> = { P: '', a: '1', b: '2', c: '3' };

function uma(m: Mundo, f: (c: Celula) => boolean): Pos {
  const ps = posicoes(ESTACAO, m, f);
  if (ps.length !== 1) throw new Error('mapa: esperava uma célula');
  return ps[0];
}
const passagem = (id: IdPassagem) => uma('E', (c) => c.t === 'passagem' && c.id === id);
const alavanca = (m: Mundo, id: IdPassagem) => uma(m, (c) => c.t === 'alavanca' && c.passagem === id);
const sino = (id: IdSino) => uma('E', (c) => c.t === 'sino' && c.id === id);
const PLACAS = posicoes(ESTACAO, 'E', (c) => c.t === 'placa');
const EVACUAR = uma('V', (c) => c.t === 'evacuar');
const INSCRICAO = uma('V', (c) => c.t === 'inscricao');
const ANCORA = uma('E', (c) => c.t === 'ancora');

// ------------------------------------------------------------ deslocamento

const ambos: Quem[] = ['caelan', 'lyara'];
const alcanca = (e: Estado, q: Quem, m: Mundo, x: number, y: number) =>
  e.pers[q].mundo === m && caminho(e, ESTACAO, q, x, y) !== null;

/** Um passo que aproxima q do mundo m (atravessar), ou null se não há como. */
function mudarDeMundo(e: Estado, q: Quem, m: Mundo): Passo | null {
  const aqui = e.pers[q].mundo;
  const ordem: IdPassagem[] = ['P', 'a', 'b', 'c'];
  for (const id of ordem) {
    if (e.passagens[id].estado !== 'aberta') continue;
    const p = passagem(id);
    if (!alcanca(e, q, aqui, p.x, p.y)) continue;
    const o = e.pers[q === 'caelan' ? 'lyara' : 'caelan'];
    if (o.mundo !== aqui && o.x === p.x && o.y === p.y) continue; // lei VII: o outro está do lado de lá
    if (aqui !== m || id !== 'P') return { quem: q, faz: 'atravessar', x: p.x, y: p.y };
  }
  return null;
}

/** Quem faz `faz` em (m, x, y): quem já alcança; senão, o preferido dá um passo para chegar lá. */
function fazerEm(e: Estado, m: Mundo, x: number, y: number, faz: Faz, pref: Quem, so?: Quem): Passo | null {
  const ordem = so ? [so] : [pref, ...ambos.filter((q) => q !== pref)];
  for (const q of ordem) if (alcanca(e, q, m, x, y)) return { quem: q, faz, x, y };
  for (const q of ordem) {
    const p = mudarDeMundo(e, q, m);
    if (p) return p;
  }
  return null;
}

const minuscula = (t: string) => t[0].toLowerCase() + t.slice(1);
const LUGAR: Record<IdPassagem, string> = { P: 'a Ponte', a: 'a passagem a', b: 'a passagem b', c: 'a passagem c' };

function passagemEm(x: number, y: number): IdPassagem {
  const c = ESTACAO.celulas.E[y][x];
  return c.t === 'passagem' ? c.id : 'P';
}

/**
 * Monta a dica. O nível 3 diz a ação-alvo; se antes for preciso mudar de mundo,
 * diz primeiro esse deslocamento e depois o alvo.
 */
function dica(chave: string, n1: string, n2: string, p: Passo | null, faz: Faz, alvo: string): Dica {
  let n3: string;
  if (!p) n3 = 'Nenhum dos dois consegue chegar lá agora: alguma passagem necessária foi fechada.';
  else if (p.faz === faz) n3 = `Com ${NOME[p.quem]}, ${minuscula(alvo)}.`;
  else n3 = `Com ${NOME[p.quem]}, atravesse ${LUGAR[passagemEm(p.x, p.y)]} (Espaço). Depois: ${minuscula(alvo)}.`;
  return { chave, textos: [n1, n2, n3], passo: p };
}

// ------------------------------------------------------------ abrir uma passagem

function abrirPassagem(e: Estado, id: Exclude<IdPassagem, 'P'>, prefE: Quem, prefV: Quem): Dica | null {
  const pa = e.passagens[id];
  if (pa.estado !== 'fechada') return null;
  // quais portões guardam cada alavanca, e qual sino os abre
  const guarda: Record<Exclude<IdPassagem, 'P'>, Partial<Record<Mundo, IdSino>>> = { a: { V: 'x' }, b: { E: 'y' }, c: { E: 'z', V: 'z' } };
  const ladoFalta = (['E', 'V'] as Mundo[]).filter((m) => !pa.armada[m]);
  const prefere = (m: Mundo) => (m === 'E' ? prefE : prefV);
  const n1 = `A passagem ${PASS[id]} existe nos dois mundos. O que precisa acontecer de cada lado para ela abrir?`;
  for (const m of ladoFalta) {
    const lev = alavanca(m, id);
    const s = guarda[id][m];
    const outro: Mundo = m === 'E' ? 'V' : 'E';
    if (s && !e.portoes[`${m}:${s}`]) {
      const sp = sino(s);
      return dica(`abrir-${id}-sino-${m}`,
        `A alavanca de ${MUNDO[m]} está atrás de um portão. O que, em ${MUNDO[outro]}, consegue mandar um sinal para lá?`,
        `O portão ${s.toUpperCase()} de ${MUNDO[m]} destrava quando o sino ${s} toca em ${MUNDO[outro]}. O sinal atravessa; as pessoas, não.`,
        fazerEm(e, outro, sp.x, sp.y, 'usar', prefere(outro)), 'usar',
        `Toque o sino ${s} (círculo amarelo) em ${MUNDO[outro]}`);
    }
    return dica(`abrir-${id}-alavanca-${m}`, n1,
      `Cada passagem tem uma alavanca ${ALAV[id]} em cada mundo. Ela só abre com as duas puxadas${pa.armada[outro] ? `; a de ${MUNDO[outro]} já está` : ''}.`,
      fazerEm(e, m, lev.x, lev.y, 'usar', prefere(m)), 'usar',
      `Puxe a alavanca ${ALAV[id]} (quadrado cinza) de ${MUNDO[m]}`);
  }
  return null;
}

// ------------------------------------------------------------ objetivos

type Obj = 'conhecimento' | 'suprimentos' | 'familias';
const PASSAGEM_DE: Record<Obj, Exclude<IdPassagem, 'P'>> = { suprimentos: 'a', familias: 'b', conhecimento: 'c' };

function feito(e: Estado, o: Obj): boolean {
  if (o === 'suprimentos') return e.suprimentos;
  if (o === 'conhecimento') return e.conhecimento;
  return e.evacuacao.iniciada; // a partir daí é só esperar com a b aberta
}
function perdido(e: Estado, o: Obj): boolean {
  if (feito(e, o)) return false;
  const est = e.passagens[PASSAGEM_DE[o]].estado;
  return est === 'selada' || est === 'destruida';
}

function passoObjetivo(e: Estado, o: Obj): Dica | null {
  const id = PASSAGEM_DE[o];
  if (e.passagens[id].estado === 'fechada') {
    const pref: Record<Obj, [Quem, Quem]> = { suprimentos: ['caelan', 'lyara'], familias: ['caelan', 'lyara'], conhecimento: ['caelan', 'lyara'] };
    return abrirPassagem(e, id, ...pref[o]);
  }
  const p = passagem(id);
  if (o === 'suprimentos') {
    const livres = PLACAS.filter((pl) => !ambos.some((q) => e.pers[q].mundo === 'E' && e.pers[q].x === pl.x && e.pers[q].y === pl.y));
    for (const q of ambos) {
      const eu = e.pers[q];
      if (eu.mundo === 'E' && PLACAS.some((pl) => pl.x === eu.x && pl.y === eu.y)) continue;
      const alvo = livres[0];
      const n1 = 'A câmara dos suprimentos fica em Elyndor, mas não tem porta para Elyndor. Por onde se entra?';
      const n2 = 'A câmara só se alcança atravessando a passagem a a partir de Vaelora. As duas placas precisam de alguém em cima ao mesmo tempo.';
      if (alcanca(e, q, 'E', alvo.x, alvo.y))
        return dica('sup-placa', n1, n2, { quem: q, faz: 'ir', x: alvo.x, y: alvo.y }, 'ir', 'Fique em cima de uma placa (quadrado vazado) da câmara');
      if (alcanca(e, q, 'V', p.x, p.y))
        return dica('sup-entrar', n1, n2, { quem: q, faz: 'atravessar', x: p.x, y: p.y }, 'atravessar', 'Atravesse a passagem a de Vaelora para Elyndor: ela leva para dentro da câmara');
      return dica('sup-ir-v', n1, n2, mudarDeMundo(e, q, 'V'), 'atravessar', 'Passe para Vaelora pela Ponte, para depois entrar na câmara pela passagem a');
    }
    return null;
  }
  if (o === 'familias') {
    const n1 = 'O abrigo fica em Vaelora, mas fechado para Vaelora. Quem chega até ele, e por onde?';
    const n2 = 'Entra-se no abrigo atravessando a passagem b a partir de Elyndor. Lá dentro, a alavanca E abre o abrigo; as famílias saem enquanto a b ficar aberta.';
    for (const q of ambos) if (alcanca(e, q, 'V', EVACUAR.x, EVACUAR.y))
      return dica('fam-alavanca', n1, n2, { quem: q, faz: 'usar', x: EVACUAR.x, y: EVACUAR.y }, 'usar', 'Puxe a alavanca E (laranja) do abrigo');
    for (const q of ambos) if (alcanca(e, q, 'E', p.x, p.y))
      return dica('fam-entrar', n1, n2, { quem: q, faz: 'atravessar', x: p.x, y: p.y }, 'atravessar', 'Atravesse a passagem b de Elyndor para Vaelora: ela leva para dentro do abrigo');
    return dica('fam-ir-e', n1, n2, mudarDeMundo(e, 'caelan', 'E') ?? mudarDeMundo(e, 'lyara', 'E'), 'atravessar', 'Passe para Elyndor pela Ponte, para depois entrar no abrigo pela passagem b');
  }
  // conhecimento: só Lyara lê
  const n1 = 'A inscrição fica numa ruína de Vaelora que não tem entrada em Vaelora. E quem consegue lê-la?';
  const n2 = 'Só Lyara lê a escrita antiga. A ruína se alcança atravessando a passagem c a partir de Elyndor.';
  if (alcanca(e, 'lyara', 'V', INSCRICAO.x, INSCRICAO.y))
    return dica('con-ler', n1, n2, { quem: 'lyara', faz: 'usar', x: INSCRICAO.x, y: INSCRICAO.y }, 'usar', 'Leia a inscrição I (roxa) na ruína');
  if (alcanca(e, 'lyara', 'E', p.x, p.y))
    return dica('con-entrar', n1, n2, { quem: 'lyara', faz: 'atravessar', x: p.x, y: p.y }, 'atravessar', 'Atravesse a passagem c de Elyndor para Vaelora: ela leva para dentro da ruína');
  return dica('con-ir-e', n1, n2, mudarDeMundo(e, 'lyara', 'E'), 'atravessar', 'Passe para Elyndor pela Ponte, para depois entrar na ruína pela passagem c');
}

// ------------------------------------------------------------ fechar e encerrar

/** Qual passagem aberta pode ser selada sem perder nada que ainda está em jogo. */
function dispensavel(e: Estado): IdPassagem | null {
  const ev = e.evacuacao;
  const bLivre = !ev.iniciada || ev.interrompida || ev.progresso >= AJUSTE.ticksEvacuacao;
  const cand: [IdPassagem, boolean][] = [['a', e.suprimentos], ['c', e.conhecimento], ['b', ev.iniciada && bLivre]];
  for (const [id, ok] of cand) if (ok && e.passagens[id].estado === 'aberta') return id;
  return null;
}

/** Em que mundo fica a câmara fechada de cada passagem: selar por dentro prende quem selou. */
const CAMARA: Partial<Record<IdPassagem, Mundo>> = { a: 'E', b: 'V', c: 'V' };
const PONTE = passagem('P');

function selar(e: Estado, id: IdPassagem, chave: string, n1: string, n2: string): Dica {
  const p = passagem(id);
  const dentro = CAMARA[id];
  const alvo = `Fique sobre a passagem ${PASS[id]} pelo lado de fora e sele (X, duas vezes para confirmar)`;
  if (dentro) {
    // quem ainda está na câmara sai primeiro, senão fica preso para sempre
    for (const q of ambos) {
      if (e.pers[q].mundo !== dentro || alcanca(e, q, dentro, PONTE.x, PONTE.y)) continue;
      return dica(chave, n1, n2, { quem: q, faz: 'atravessar', x: p.x, y: p.y }, 'atravessar',
        `Saia da câmara pela própria passagem ${PASS[id]} antes de selar: quem sela por dentro fica preso`);
    }
  }
  const fora: Mundo = dentro === 'E' ? 'V' : 'E';
  return dica(chave, n1, n2, fazerEm(e, fora, p.x, p.y, 'selar', 'lyara'), 'selar', alvo);
}

function encerrar(e: Estado): Dica {
  const n1 = 'Vocês têm o procedimento. Do que a Âncora precisa para segurar a região sem fechar tudo?';
  const n2 = 'Estabilizar pede um de vocês em cada mundo, os dois junto do losango A, e no máximo duas passagens abertas.';
  const [c, l] = [e.pers.caelan, e.pers.lyara];
  if (c.mundo === l.mundo) {
    const quem: Quem = c.mundo === 'E' ? 'lyara' : 'caelan';
    return dica('fim-separar', n1, n2, mudarDeMundo(e, quem, c.mundo === 'E' ? 'V' : 'E'), 'atravessar',
      `Passe para ${MUNDO[c.mundo === 'E' ? 'V' : 'E']} pela Ponte`);
  }
  // quem já tem caminho até a Âncora vai primeiro: libera a passagem para o outro
  const fila = ambos.filter((q) => !juntoDaAncora(e, ESTACAO, q))
    .sort((p, q) => Number(alcanca(e, q, e.pers[q].mundo, ANCORA.x, ANCORA.y)) - Number(alcanca(e, p, e.pers[p].mundo, ANCORA.x, ANCORA.y)));
  for (const q of fila) {
    const m = e.pers[q].mundo;
    const passo = alcanca(e, q, m, ANCORA.x, ANCORA.y) ? { quem: q, faz: 'ir' as Faz, x: ANCORA.x, y: ANCORA.y } : mudarDeMundo(e, q, m);
    return dica('fim-ancora', n1, n2, passo, 'ir', `Vá até o lado do losango A, em ${MUNDO[m]}`);
  }
  return dica('fim-estabilizar', n1, n2, { quem: e.ativo, faz: 'estabilizar', x: ANCORA.x, y: ANCORA.y }, 'estabilizar',
    'Use o botão Estabilizar, no painel que aparece junto da Âncora');
}

// ------------------------------------------------------------ escolha da situação

export function proximaDica(e: Estado): Dica | null {
  if (e.fim) return null;
  const nAb = abertas(e).length;

  if (nAb > AJUSTE.capacidade) {
    const id = dispensavel(e) ?? (['a', 'c', 'b'] as IdPassagem[]).find((p) => e.passagens[p].estado === 'aberta')!;
    return selar(e, id, 'sobrecarga',
      'A rede está sustentando mais do que aguenta. O que ainda precisa ficar aberto, e o que já cumpriu seu papel?',
      `Com ${nAb} passagens abertas a deriva corre ${AJUSTE.taxaDeriva[Math.min(nAb, AJUSTE.taxaDeriva.length - 1)]} vezes mais rápido. Selar uma devolve a rede ao limite, mas é para sempre.`);
  }

  const encerravel = e.conhecimento && (e.suprimentos || e.evacuacao.iniciada);
  if (encerravel || e.deriva >= AJUSTE.derivaMax * 0.85) {
    if (e.conhecimento) return encerrar(e);
    const passo = fazerEm(e, 'E', ANCORA.x, ANCORA.y, 'ir', e.ativo);
    return dica('fim-bruta',
      'A deriva está quase no limite. Onde se decide como isto termina?',
      'Sem o procedimento da inscrição, a única saída junto da Âncora é a selagem bruta, que fecha tudo.',
      passo, 'ir', 'Vá até o losango A e use a selagem bruta (duas vezes para confirmar)');
  }

  const ordem: Obj[] = ['conhecimento', 'suprimentos', 'familias'];
  const pendentes = ordem.filter((o) => !feito(e, o) && !perdido(e, o));
  // um objetivo que o jogador já começou vem antes dos outros
  const comecado = pendentes.find((o) => {
    const pa = e.passagens[PASSAGEM_DE[o]];
    return pa.estado === 'aberta' || pa.armada.E || pa.armada.V;
  });
  const foco = comecado ?? pendentes[0];
  if (!foco) return e.conhecimento ? encerrar(e) : null;

  // abrir mais uma passagem estouraria a rede: primeiro liberar uma vaga
  if (e.passagens[PASSAGEM_DE[foco]].estado === 'fechada' && nAb >= AJUSTE.capacidade) {
    const id = dispensavel(e);
    if (id) return selar(e, id, 'liberar',
      'A Âncora só sustenta duas passagens, e as duas vagas estão ocupadas. Alguma delas já fez o que precisava?',
      `A passagem ${PASS[id]} já cumpriu seu papel. Selá-la abre vaga sem sobrecarga; abrir uma terceira sem selar acelera a deriva.`);
  }
  return passoObjetivo(e, foco);
}
