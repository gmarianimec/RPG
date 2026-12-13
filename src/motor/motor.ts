/**
 * Núcleo do jogo: aplicar(estado, comando) → { estado, eventos } | { erro }.
 * Função pura — sem relógio, sem aleatório, sem tela. O mapa é dado estático;
 * tudo que muda vive em Estado. A mesma lista de comandos reproduz a mesma
 * partida, então replay, save e teste saem de graça.
 */
import { AJUSTE } from './ajuste';
import { ESTACAO, outroMundo, posicoes } from './mapas';
import type {
  Celula, Comando, Dir, Erro, Estado, Evento, IdPassagem, IdSino, Mapa, Mundo, Pos, Quem, Resultado,
} from './tipos';

const PASSAGENS: IdPassagem[] = ['P', 'a', 'b', 'c'];
const DELTA: Record<Dir, [number, number]> = { n: [0, -1], s: [0, 1], l: [1, 0], o: [-1, 0] };

export function criarEstado(mapa: Mapa = ESTACAO): Estado {
  const fechada = () => ({ estado: 'fechada' as const, armada: { E: false, V: false } });
  return {
    v: 1,
    ativo: 'caelan',
    pers: { caelan: { ...mapa.inicio.caelan }, lyara: { ...mapa.inicio.lyara } },
    // a Ponte já está aberta: é o sintoma da crise, e ocupa uma das duas vagas
    passagens: { P: { estado: 'aberta', armada: { E: true, V: true } }, a: fechada(), b: fechada(), c: fechada() },
    portoes: {},
    deriva: 0,
    acoes: 0,
    suprimentos: false,
    conhecimento: false,
    evacuacao: { iniciada: false, progresso: 0, interrompida: false },
    fim: null,
  };
}

// ---------------------------------------------------------------- consultas

export function outro(q: Quem): Quem {
  return q === 'caelan' ? 'lyara' : 'caelan';
}

export function abertas(e: Estado): IdPassagem[] {
  return PASSAGENS.filter((id) => e.passagens[id].estado === 'aberta');
}

export function taxaDeriva(e: Estado): number {
  const t = AJUSTE.taxaDeriva;
  return t[Math.min(abertas(e).length, t.length - 1)];
}

export function familiasSalvas(e: Estado): number {
  return Math.floor((e.evacuacao.progresso / AJUSTE.ticksEvacuacao) * AJUSTE.familias);
}

export function celulaEm(mapa: Mapa, p: Pos): Celula {
  return mapa.celulas[p.mundo][p.y]?.[p.x] ?? { t: 'vazio' };
}

export function portaoAberto(e: Estado, mundo: Mundo, sino: IdSino): boolean {
  return e.portoes[`${mundo}:${sino}`] === true;
}

/** Dá para ficar em cima desta célula? (ignora personagens) */
export function pisavel(e: Estado, mapa: Mapa, p: Pos): boolean {
  const c = celulaEm(mapa, p);
  switch (c.t) {
    case 'chao': case 'passagem': case 'placa': return true;
    case 'portao': return portaoAberto(e, p.mundo, c.sino);
    default: return false;
  }
}

function mesma(a: Pos, b: Pos): boolean {
  return a.mundo === b.mundo && a.x === b.x && a.y === b.y;
}

export function juntoDaAncora(e: Estado, mapa: Mapa, q: Quem): boolean {
  const p = e.pers[q];
  return (Object.values(DELTA) as [number, number][]).some(
    ([dx, dy]) => celulaEm(mapa, { mundo: p.mundo, x: p.x + dx, y: p.y + dy }).t === 'ancora',
  );
}

/** Por que `estabilizar` seria recusado agora? null = pode. */
export function impedimentoEstabilizar(e: Estado, mapa: Mapa = ESTACAO): Erro | null {
  if (!juntoDaAncora(e, mapa, e.ativo)) return 'longe-da-ancora';
  if (!e.conhecimento) return 'sem-conhecimento';
  const o = outro(e.ativo);
  // lei IX: a operação é coordenada — um de cada lado, ao mesmo tempo
  if (e.pers[o].mundo === e.pers[e.ativo].mundo || !juntoDaAncora(e, mapa, o)) return 'precisa-dos-dois-lados';
  if (abertas(e).length > AJUSTE.capacidade) return 'conexoes-demais';
  return null;
}

/** Menor caminho no mundo atual do personagem até ficar EM (x,y) ou, se a célula for sólida, ao lado dela. */
export function caminho(e: Estado, mapa: Mapa, q: Quem, x: number, y: number): Dir[] | null {
  const de = e.pers[q];
  const bloqueio = e.pers[outro(q)];
  const alvoSolido = !pisavel(e, mapa, { mundo: de.mundo, x, y });
  const chave = (px: number, py: number) => py * mapa.w + px;
  const veio = new Map<number, { de: number; dir: Dir } | null>([[chave(de.x, de.y), null]]);
  const fila: [number, number][] = [[de.x, de.y]];
  const chegou = (px: number, py: number) =>
    alvoSolido ? Math.abs(px - x) + Math.abs(py - y) === 1 : px === x && py === y;
  while (fila.length) {
    const [cx, cy] = fila.shift()!;
    if (chegou(cx, cy)) {
      const dirs: Dir[] = [];
      let k = chave(cx, cy);
      for (let passo = veio.get(k); passo; passo = veio.get(k)) { dirs.unshift(passo.dir); k = passo.de; }
      return dirs;
    }
    for (const dir of Object.keys(DELTA) as Dir[]) {
      const nx = cx + DELTA[dir][0], ny = cy + DELTA[dir][1];
      const p = { mundo: de.mundo, x: nx, y: ny };
      if (veio.has(chave(nx, ny)) || !pisavel(e, mapa, p) || mesma(p, bloqueio)) continue;
      veio.set(chave(nx, ny), { de: chave(cx, cy), dir });
      fila.push([nx, ny]);
    }
  }
  return null;
}

export interface Resumo {
  fim: Estado['fim'];
  suprimentos: boolean;
  conhecimento: boolean;
  familiasSalvas: number;
  familiasTotal: number;
  passagensMantidas: IdPassagem[];
  juntos: Mundo | null; // null = separados
  podemSeReencontrar: boolean;
  acoes: number;
}

export function resumo(e: Estado): Resumo {
  const mantidas = abertas(e);
  const juntos = e.pers.caelan.mundo === e.pers.lyara.mundo ? e.pers.caelan.mundo : null;
  return {
    fim: e.fim,
    suprimentos: e.suprimentos,
    conhecimento: e.conhecimento,
    familiasSalvas: familiasSalvas(e),
    familiasTotal: AJUSTE.familias,
    passagensMantidas: mantidas,
    juntos,
    podemSeReencontrar: juntos !== null || mantidas.length > 0,
    acoes: e.acoes,
  };
}

// ---------------------------------------------------------------- reducer

export function aplicar(estado: Estado, cmd: Comando, mapa: Mapa = ESTACAO): Resultado {
  if (estado.fim) return { erro: 'fim-de-jogo' };
  const e: Estado = structuredClone(estado);
  const ev: Evento[] = [];
  const eu = e.pers[e.ativo];

  switch (cmd.t) {
    case 'alternar':
      e.ativo = outro(e.ativo);
      ev.push({ t: 'Alternou', ativo: e.ativo });
      return { estado: e, eventos: ev }; // trocar de ponto de vista não gasta tempo

    case 'esperar':
      break;

    case 'mover': {
      const [dx, dy] = DELTA[cmd.dir];
      const alvo: Pos = { mundo: eu.mundo, x: eu.x + dx, y: eu.y + dy };
      if (mesma(alvo, e.pers[outro(e.ativo)])) return { erro: 'ocupado' };
      if (pisavel(e, mapa, alvo)) {
        eu.x = alvo.x; eu.y = alvo.y;
        ev.push({ t: 'Moveu', quem: e.ativo, para: { ...eu } });
        break;
      }
      const usou = usar(e, mapa, alvo, ev);
      if (usou === 'nada') return { erro: 'bloqueado' };
      if (usou === 'gratis') return { estado: e, eventos: ev };
      break;
    }

    case 'atravessar': {
      const c = celulaEm(mapa, eu);
      if (c.t !== 'passagem') return { erro: 'sem-passagem' };
      if (e.passagens[c.id].estado !== 'aberta') return { erro: 'passagem-fechada' };
      const destino: Pos = { ...eu, mundo: outroMundo(eu.mundo) };
      // lei VII: duas coisas não ocupam a mesma posição
      if (mesma(destino, e.pers[outro(e.ativo)])) return { erro: 'destino-ocupado' };
      ev.push({ t: 'Atravessou', quem: e.ativo, de: eu.mundo, para: destino.mundo, id: c.id });
      eu.mundo = destino.mundo;
      break;
    }

    case 'selar': {
      const c = celulaEm(mapa, eu);
      if (c.t !== 'passagem') return { erro: 'sem-passagem' };
      if (e.passagens[c.id].estado !== 'aberta') return { erro: 'passagem-fechada' };
      e.passagens[c.id].estado = 'selada'; // lei VIII: não reabre
      ev.push({ t: 'PassagemSelada', id: c.id });
      break;
    }

    case 'selagemBruta': {
      if (!juntoDaAncora(e, mapa, e.ativo)) return { erro: 'longe-da-ancora' };
      for (const id of abertas(e)) {
        e.passagens[id].estado = 'selada';
        ev.push({ t: 'PassagemSelada', id });
      }
      return encerrar(e, ev, 'selado');
    }

    case 'estabilizar': {
      const imp = impedimentoEstabilizar(e, mapa);
      if (imp) return { erro: imp };
      return encerrar(e, ev, 'estabilizado');
    }
  }

  // toda ação que chega aqui custou tempo
  verificarPlacas(e, mapa, ev);
  passarTempo(e, ev);
  return { estado: e, eventos: ev };
}

/** Esbarrar numa célula sólida. 'tempo' = gastou ação · 'gratis' = só informou · 'nada' = parede. */
function usar(e: Estado, mapa: Mapa, alvo: Pos, ev: Evento[]): 'tempo' | 'gratis' | 'nada' {
  const c = celulaEm(mapa, alvo);
  switch (c.t) {
    case 'alavanca': {
      const p = e.passagens[c.passagem];
      if (p.armada[alvo.mundo]) return 'nada';
      p.armada[alvo.mundo] = true;
      ev.push({ t: 'AlavancaArmada', mundo: alvo.mundo, passagem: c.passagem });
      if (p.estado === 'fechada' && p.armada.E && p.armada.V) {
        p.estado = 'aberta';
        const n = abertas(e).length;
        ev.push({ t: 'PassagemAberta', id: c.passagem, abertas: n });
        if (n > AJUSTE.capacidade) ev.push({ t: 'Sobrecarga', abertas: n });
      }
      return 'tempo';
    }
    case 'sino': {
      // lei X: o sinal atravessa; matéria não. Ele só destrava o que já tem força local.
      const la = outroMundo(alvo.mundo);
      const portoes = posicoes(mapa, la, (k) => k.t === 'portao' && k.sino === c.id);
      ev.push({ t: 'SinoTocado', mundo: alvo.mundo, id: c.id, respondeu: portoes.length > 0 });
      if (portoes.length) {
        const chave = `${la}:${c.id}`;
        const fechando = e.portoes[chave] === true;
        const alguemNoVao = portoes.some((g) => mesma(g, e.pers.caelan) || mesma(g, e.pers.lyara));
        if (fechando && alguemNoVao) ev.push({ t: 'PortaoImpedido', mundo: la, sino: c.id });
        else {
          e.portoes[chave] = !fechando;
          ev.push({ t: 'PortaoMudou', mundo: la, sino: c.id, aberto: !fechando });
        }
      }
      return 'tempo';
    }
    case 'evacuar':
      if (e.evacuacao.iniciada) return 'nada';
      e.evacuacao.iniciada = true;
      ev.push({ t: 'EvacuacaoIniciada' });
      return 'tempo';
    case 'inscricao':
      if (e.conhecimento) return 'nada';
      if (e.ativo !== 'lyara') { ev.push({ t: 'InscricaoIlegivel' }); return 'gratis'; }
      e.conhecimento = true;
      ev.push({ t: 'ConhecimentoObtido' });
      return 'tempo';
    case 'ancora':
      ev.push({ t: 'AncoraTocada', quem: e.ativo });
      return 'gratis';
    default:
      return 'nada';
  }
}

function verificarPlacas(e: Estado, mapa: Mapa, ev: Evento[]): void {
  if (e.suprimentos) return;
  const placas = posicoes(mapa, 'E', (c) => c.t === 'placa');
  const ocupada = (p: Pos) => mesma(p, e.pers.caelan) || mesma(p, e.pers.lyara);
  if (placas.length && placas.every(ocupada)) {
    e.suprimentos = true;
    ev.push({ t: 'SuprimentosGarantidos' });
  }
}

function passarTempo(e: Estado, ev: Evento[]): void {
  e.acoes += 1;

  const ev0 = e.evacuacao;
  if (ev0.iniciada && !ev0.interrompida && ev0.progresso < AJUSTE.ticksEvacuacao) {
    if (e.passagens.b.estado === 'aberta') {
      ev0.progresso += 1;
      if (ev0.progresso === AJUSTE.ticksEvacuacao) ev.push({ t: 'EvacuacaoConcluida' });
    } else {
      ev0.interrompida = true;
      ev.push({ t: 'EvacuacaoInterrompida', salvas: familiasSalvas(e) });
    }
  }

  const antes = e.deriva / AJUSTE.derivaMax;
  e.deriva = Math.min(AJUSTE.derivaMax, e.deriva + taxaDeriva(e));
  const depois = e.deriva / AJUSTE.derivaMax;
  for (const nivel of [50, 75, 90] as const)
    if (antes < nivel / 100 && depois >= nivel / 100) ev.push({ t: 'DerivaAviso', nivel });

  if (e.deriva >= AJUSTE.derivaMax) {
    for (const id of abertas(e)) e.passagens[id].estado = 'destruida';
    if (ev0.iniciada && ev0.progresso < AJUSTE.ticksEvacuacao && !ev0.interrompida) {
      ev0.interrompida = true;
      ev.push({ t: 'EvacuacaoInterrompida', salvas: familiasSalvas(e) });
    }
    e.fim = 'colisao';
    ev.push({ t: 'Fim', tipo: 'colisao' });
  }
}

function encerrar(e: Estado, ev: Evento[], tipo: 'selado' | 'estabilizado'): Resultado {
  const ev0 = e.evacuacao;
  if (ev0.iniciada && ev0.progresso < AJUSTE.ticksEvacuacao && !ev0.interrompida) {
    if (tipo === 'estabilizado' && e.passagens.b.estado === 'aberta') {
      // a rota fica aberta e estável: o resto das famílias sai sem pressa
      ev0.progresso = AJUSTE.ticksEvacuacao;
      ev.push({ t: 'EvacuacaoConcluida' });
    } else {
      ev0.interrompida = true;
      ev.push({ t: 'EvacuacaoInterrompida', salvas: familiasSalvas(e) });
    }
  }
  e.acoes += 1;
  e.fim = tipo;
  ev.push({ t: 'Fim', tipo });
  return { estado: e, eventos: ev };
}
