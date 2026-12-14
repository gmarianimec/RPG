import { AJUSTE } from './motor/ajuste';
import { proximaDica } from './motor/dicas';
import { ESTACAO } from './motor/mapas';
import {
  abertas, aplicar, caminho, celulaEm, criarEstado, familiasSalvas, impedimentoEstabilizar,
  juntoDaAncora, outro, resumo, taxaDeriva,
} from './motor/motor';
import type { Comando, Dir, Estado, Evento, IdPassagem, Mundo } from './motor/tipos';
import { destravarAudio, som, tocarSino } from './ui/audio';
import { camarasDe, COR_OBJETIVO, desenhar, type Vista } from './ui/desenho';
import { AO_ENTRAR, epilogo, MUNDO, narrar, NOME, PASSAGEM, RECUSA, type Tom } from './ui/narrar';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const tela = $<HTMLCanvasElement>('tela');

let estado: Estado = criarEstado();
let historico: Estado[] = [];
let comandos: Comando[] = []; // a partida inteira: serve de replay e de relatório
let soUm = false;
let vista: Vista = { quadros: {} };
let fila: Dir[] = [];
let relogioFila = 0;
let confirmar: { que: 'selar' | 'bruta'; ate: number } | null = null;
/** Dicas pedidas na partida. Desfazer não apaga: o pedido aconteceu. */
let dicas: { chave: string; nivel: number; acao: number }[] = [];
/** O que o jogador fez de fato, para o relatório. Como as dicas, desfazer não apaga. */
const marcasVazias = () => ({ abriu: [] as string[], atravessou: [] as string[], sobrecarga: [] as number[], selou: [] as string[], maxAbertas: 1, desfeitos: 0 });
let marcas = marcasVazias();
let dicaAberta: { chave: string; nivel: number } | null = null;
const NIVEL = ['independente', 'contextual', 'orientado'];

// ------------------------------------------------------------------ comandos

function executar(cmd: Comando, daFila = false): boolean {
  if (!daFila) pararFila();
  const r = aplicar(estado, cmd);
  if ('erro' in r) {
    if (RECUSA[r.erro]) { dizer(RECUSA[r.erro], ''); som('nao'); }
    return false;
  }
  if (cmd.t !== 'alternar') historico.push(estado);
  comandos.push(cmd);
  estado = r.estado;
  r.eventos.forEach(reagir);
  atualizar();
  return true;
}

function reagir(ev: Evento): void {
  const t = estado.acoes;
  switch (ev.t) {
    case 'PassagemAberta': marcas.abriu.push(`${ev.id}@${t}`); marcas.maxAbertas = Math.max(marcas.maxAbertas, ev.abertas); break;
    case 'Atravessou': marcas.atravessou.push(`${ev.id}${ev.de}>${ev.para}@${t}`); break;
    case 'Sobrecarga': marcas.sobrecarga.push(t); break;
    case 'PassagemSelada': marcas.selou.push(`${ev.id}@${t}`); break;
  }
  const linha = narrar(ev);
  if (linha) dizer(...linha);
  switch (ev.t) {
    case 'SinoTocado': tocarSino(ev.id, ev.respondeu); break;
    case 'PassagemAberta': som('abre'); break;
    case 'Sobrecarga': som('sobrecarga'); break;
    case 'PassagemSelada': som('sela'); break;
    case 'Atravessou': {
      som('atravessa');
      const p = estado.pers[ev.quem];
      const cam = camarasDe(ESTACAO).find((c) => c.mundo === p.mundo && c.celulas.some((q) => q.x === p.x && q.y === p.y));
      if (cam) dizer(AO_ENTRAR[cam.objetivo], 'forte');
      break;
    }
    case 'SuprimentosGarantidos': case 'ConhecimentoObtido': case 'EvacuacaoConcluida': som('bom'); break;
    case 'Fim': if (ev.tipo === 'colisao') som('colisao'); mostrarFim(); break;
  }
}

function dizer(texto: string, tom: Tom): void {
  const li = document.createElement('li');
  li.textContent = texto;
  if (tom) li.className = tom;
  const log = $('log');
  log.prepend(li);
  while (log.children.length > 60) log.lastChild!.remove();
}

/** Ações irreversíveis pedem um segundo toque. */
function comConfirmacao(que: 'selar' | 'bruta', cmd: Comando, aviso: string): void {
  if (confirmar?.que === que && performance.now() < confirmar.ate) {
    confirmar = null;
    executar(cmd);
  } else {
    confirmar = { que, ate: performance.now() + 4000 };
    dizer(aviso, 'forte');
    atualizar();
    setTimeout(() => { if (confirmar && performance.now() >= confirmar.ate) { confirmar = null; atualizar(); } }, 4100);
  }
}

function selar(): void {
  const c = celulaEm(ESTACAO, estado.pers[estado.ativo]);
  if (c.t !== 'passagem' || estado.passagens[c.id].estado !== 'aberta') { executar({ t: 'selar' }); return; }
  comConfirmacao('selar', { t: 'selar' }, `Selar a ${PASSAGEM[c.id]} é para sempre. Repita para confirmar.`);
}

function desfazer(): void {
  pararFila();
  const anterior = historico.pop();
  if (!anterior) return;
  marcas.desfeitos++;
  // tira do registro tudo até (e incluindo) o último comando que gastou tempo
  while (comandos.length && comandos.pop()!.t === 'alternar') { /* segue */ }
  estado = anterior;
  $('fim').hidden = true;
  dizer('Desfeito.', '');
  atualizar();
}

function reiniciar(): void {
  pararFila();
  estado = criarEstado();
  historico = [];
  comandos = [];
  confirmar = null;
  dicas = [];
  marcas = marcasVazias();
  dicaAberta = null;
  $('log').replaceChildren();
  $('fim').hidden = true;
  dizer('Caelan está em Elyndor; Lyara, em Vaelora. A Ponte está aberta.', '');
  atualizar();
}

// ------------------------------------------------------------------ dicas (só quando pedidas)

/** Cada pedido na mesma situação sobe um nível; situação nova recomeça do nível 1. */
function pedirDica(): void {
  pararFila();
  const d = proximaDica(estado);
  if (!d) return;
  const nivel = dicaAberta?.chave === d.chave ? Math.min(dicaAberta.nivel + 1, 3) : 1;
  if (dicaAberta?.chave === d.chave && dicaAberta.nivel === 3) { mostrarDica(); return; } // já no último: não conta de novo
  dicaAberta = { chave: d.chave, nivel };
  dicas.push({ chave: d.chave, nivel, acao: estado.acoes });
  mostrarDica();
}

function mostrarDica(): void {
  const d = proximaDica(estado);
  // a situação mudou desde o pedido: a dica antiga sai de cena
  if (!d || !dicaAberta || d.chave !== dicaAberta.chave) dicaAberta = null;
  $('dica').hidden = !dicaAberta;
  const bt = $('btDica');
  bt.firstChild!.textContent = dicaAberta && dicaAberta.nivel < 3 ? 'Dica mais detalhada ' : 'Pedir dica ';
  $<HTMLButtonElement>('btDica').disabled = !!estado.fim || (dicaAberta?.nivel === 3);
  if (!dicaAberta || !d) return;
  $('dicaNivel').textContent = `Dica ${dicaAberta.nivel}/3 — ${NIVEL[dicaAberta.nivel - 1]}`;
  $('dicaTexto').textContent = d.textos[dicaAberta.nivel - 1];
}

// ------------------------------------------------------------------ andar por toque

function pararFila(): void {
  fila = [];
  clearInterval(relogioFila);
}

function andarAte(x: number, y: number): void {
  pararFila();
  const dirs = caminho(estado, ESTACAO, estado.ativo, x, y);
  if (!dirs) { som('nao'); return; }
  const p = estado.pers[estado.ativo];
  // célula sólida (sino, alavanca…): depois de chegar ao lado, esbarra nela
  const solida = !['chao', 'passagem', 'placa'].includes(celulaEm(ESTACAO, { mundo: p.mundo, x, y }).t);
  fila = dirs;
  const passo = () => {
    const dir = fila.shift();
    if (dir) { if (!executar({ t: 'mover', dir }, true)) pararFila(); return; }
    pararFila();
    if (solida) {
      const q = estado.pers[estado.ativo];
      const d: Dir | null = x > q.x ? 'l' : x < q.x ? 'o' : y > q.y ? 's' : y < q.y ? 'n' : null;
      if (d && Math.abs(x - q.x) + Math.abs(y - q.y) === 1) executar({ t: 'mover', dir: d });
    }
  };
  passo();
  if (fila.length || solida) relogioFila = window.setInterval(passo, 70);
}

tela.addEventListener('click', (ev) => {
  destravarAudio();
  if (estado.fim) return;
  const r = tela.getBoundingClientRect();
  const mx = ev.clientX - r.left, my = ev.clientY - r.top;
  for (const m of ['E', 'V'] as Mundo[]) {
    const q = vista.quadros[m];
    if (!q) continue;
    const x = Math.floor((mx - q.x) / q.s), y = Math.floor((my - q.y) / q.s);
    if (x < 0 || y < 0 || x >= ESTACAO.w || y >= ESTACAO.h) continue;
    // tocar no outro mundo troca para quem está lá (se houver alguém)
    if (m !== estado.pers[estado.ativo].mundo) {
      if (estado.pers[outro(estado.ativo)].mundo === m) executar({ t: 'alternar' });
      return;
    }
    andarAte(x, y);
    return;
  }
});

// ------------------------------------------------------------------ tela

function atualizar(): void {
  vista = desenhar(tela, estado, ESTACAO, soUm);

  const pct = (estado.deriva / AJUSTE.derivaMax) * 100;
  const n = abertas(estado).length;
  const sobre = n > AJUSTE.capacidade;
  const barra = $('deriva');
  barra.style.width = `${pct}%`;
  barra.className = sobre ? 'sobre' : pct >= 75 ? 'alto' : '';
  $('derivaTxt').textContent = `${Math.round(pct)}%  +${taxaDeriva(estado)}`;
  const nAb = $('nAbertas');
  nAb.textContent = `${n}/${AJUSTE.capacidade}`;
  nAb.className = sobre ? 'sobre' : '';
  $('chips').replaceChildren(...(['P', 'a', 'b', 'c'] as IdPassagem[]).map((id) => {
    const s = document.createElement('span');
    s.className = `chip ${estado.passagens[id].estado}`;
    s.textContent = PASSAGEM[id];
    return s;
  }));

  const ev = estado.evacuacao;
  const obj = (txt: string, cls: string, cor: string) => {
    const s = document.createElement('span'); s.textContent = txt; s.className = cls; s.style.borderBottom = `2px solid ${cor}`; return s;
  };
  $('objetivos').replaceChildren(
    obj(`${estado.suprimentos ? '✓' : '○'} Suprimentos`, estado.suprimentos ? 'ok' : '', COR_OBJETIVO.suprimentos),
    obj(`${ev.progresso >= AJUSTE.ticksEvacuacao ? '✓' : ev.interrompida ? '✕' : '○'} Famílias ${familiasSalvas(estado)}/${AJUSTE.familias}`,
      ev.progresso >= AJUSTE.ticksEvacuacao ? 'ok' : ev.interrompida ? 'perdido' : '', COR_OBJETIVO.familias),
    obj(`${estado.conhecimento ? '✓' : '○'} Conhecimento`, estado.conhecimento ? 'ok' : '', COR_OBJETIVO.conhecimento),
  );

  const eu = estado.pers[estado.ativo];
  const vez = $('vez');
  vez.className = estado.ativo;
  vez.innerHTML = '';
  vez.append(`${NOME[estado.ativo]} em ${MUNDO[eu.mundo]}`);
  const sub = document.createElement('small');
  const o = estado.pers[outro(estado.ativo)];
  sub.textContent = `${NOME[outro(estado.ativo)]} está em ${MUNDO[o.mundo]} · ${estado.acoes} ações`;
  vez.append(sub);

  const aqui = celulaEm(ESTACAO, eu);
  const naAberta = aqui.t === 'passagem' && estado.passagens[aqui.id].estado === 'aberta';
  $<HTMLButtonElement>('btAtravessar').disabled = !naAberta;
  const btSelar = $<HTMLButtonElement>('btSelar');
  btSelar.disabled = !naAberta;
  btSelar.classList.toggle('confirma', confirmar?.que === 'selar');
  $<HTMLButtonElement>('btDesfazer').disabled = historico.length === 0;
  $('btMundo').firstChild!.textContent = soUm ? 'Ver os dois mundos ' : 'Ver um mundo só ';

  const naAncora = !estado.fim && juntoDaAncora(estado, ESTACAO, estado.ativo);
  $('ancora').hidden = !naAncora;
  if (naAncora) {
    const imp = impedimentoEstabilizar(estado);
    const bt = $<HTMLButtonElement>('btEstabilizar');
    bt.disabled = imp !== null;
    bt.textContent = imp ? `Estabilizar — ${RECUSA[imp]}` : 'Estabilizar — mantém as passagens abertas';
    $('btBruta').classList.toggle('confirma', confirmar?.que === 'bruta');
  }
  mostrarDica();
}

function linhaDicas(): string {
  if (!dicas.length) return 'dicas solicitadas: 0 · nível de auxílio: nenhum';
  const por = [1, 2, 3].map((n) => dicas.filter((d) => d.nivel === n).length);
  const max = Math.max(...dicas.map((d) => d.nivel));
  const situacoes = new Set(dicas.map((d) => d.chave)).size;
  return `dicas solicitadas: ${dicas.length} (independente ${por[0]}, contextual ${por[1]}, orientado ${por[2]}) · nível máximo: ${NIVEL[max - 1]} · situações: ${situacoes} · primeira na ação ${dicas[0].acao}\n` +
    `dicas em ordem: ${dicas.map((d) => `${d.chave}@${d.acao}:${d.nivel}`).join(' ')}`;
}

function mostrarFim(): void {
  const r = resumo(estado);
  const { titulo, itens } = epilogo(r);
  $('fimTitulo').textContent = titulo;
  const ul = document.createElement('ul');
  ul.append(...itens.map((t) => { const li = document.createElement('li'); li.textContent = t; return li; }));
  $('fimTexto').replaceChildren(ul);
  const trocas = comandos.filter((c) => c.t === 'alternar').length;
  $<HTMLTextAreaElement>('relatorio').value = [
    'ENTRE DOIS MUNDOS — greybox da Estação — relatório de partida',
    `fim: ${r.fim} · ações: ${r.acoes} · deriva: ${estado.deriva}/${AJUSTE.derivaMax} · trocas de personagem: ${trocas}`,
    `suprimentos: ${r.suprimentos ? 'sim' : 'não'} · famílias: ${r.familiasSalvas}/${r.familiasTotal} · conhecimento: ${r.conhecimento ? 'sim' : 'não'}`,
    `passagens: ${(['P', 'a', 'b', 'c'] as IdPassagem[]).map((id) => `${PASSAGEM[id]}=${estado.passagens[id].estado}`).join(', ')}`,
    linhaDicas(),
    `passagens abertas: ${marcas.abriu.join(' ') || 'nenhuma'} · máximo simultâneo: ${marcas.maxAbertas} · sobrecarga a partir da ação: ${marcas.sobrecarga.join(', ') || 'nunca'}`,
    `travessias: ${marcas.atravessou.length} (${marcas.atravessou.join(' ') || '—'}) · selou: ${marcas.selou.join(' ') || 'nada'} · desfez: ${marcas.desfeitos}`,
    `protagonistas: ${r.juntos ? 'juntos em ' + MUNDO[r.juntos] : 'separados'}${r.podemSeReencontrar ? '' : ' (sem passagem)'}`,
    `ajuste: capacidade ${AJUSTE.capacidade}, derivaMax ${AJUSTE.derivaMax}, taxa ${AJUSTE.taxaDeriva.join('/')}, evacuação ${AJUSTE.ticksEvacuacao}`,
  ].join('\n');
  $('fim').hidden = false;
}

// ------------------------------------------------------------------ entrada

const TECLA_DIR: Record<string, Dir> = {
  ArrowUp: 'n', ArrowDown: 's', ArrowLeft: 'o', ArrowRight: 'l', w: 'n', s: 's', a: 'o', d: 'l',
};

window.addEventListener('keydown', (ev) => {
  if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
  if (!$('intro').hidden) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); comecar(); } return; }
  const k = ev.key.length === 1 ? ev.key.toLowerCase() : ev.key;
  if (k === 'z') { ev.preventDefault(); desfazer(); return; }
  if (estado.fim) return;
  const dir = TECLA_DIR[k];
  if (dir) { ev.preventDefault(); executar({ t: 'mover', dir }); return; }
  switch (k) {
    case 'Tab': case 'q': ev.preventDefault(); executar({ t: 'alternar' }); break;
    case ' ': case 'e': ev.preventDefault(); executar({ t: 'atravessar' }); break;
    case 'x': selar(); break;
    case '.': executar({ t: 'esperar' }); break;
    case 'v': soUm = !soUm; atualizar(); break;
    case 'h': pedirDica(); break;
  }
});

const clique = (id: string, f: () => void) => $(id).addEventListener('click', () => { destravarAudio(); f(); });
clique('btAlternar', () => executar({ t: 'alternar' }));
clique('btAtravessar', () => executar({ t: 'atravessar' }));
clique('btSelar', selar);
clique('btEsperar', () => executar({ t: 'esperar' }));
clique('btDesfazer', desfazer);
clique('btMundo', () => { soUm = !soUm; atualizar(); });
clique('btReiniciar', reiniciar);
clique('btDeNovo', reiniciar);
clique('btEstabilizar', () => executar({ t: 'estabilizar' }));
clique('btBruta', () => comConfirmacao('bruta', { t: 'selagemBruta' }, 'A selagem bruta fecha tudo e encerra. Repita para confirmar.'));
clique('btComecar', comecar);
clique('btDica', pedirDica);
clique('btCopiar', () => {
  const area = $<HTMLTextAreaElement>('relatorio');
  area.select();
  navigator.clipboard?.writeText(area.value).then(
    () => { $('btCopiar').textContent = 'Copiado'; },
    () => { $('btCopiar').textContent = 'Selecionado — copie com Ctrl+C'; },
  );
});
document.querySelectorAll<HTMLButtonElement>('.dpad button').forEach((b) =>
  b.addEventListener('click', () => { destravarAudio(); if (!estado.fim) executar({ t: 'mover', dir: b.dataset.dir as Dir }); }));

function comecar(): void {
  destravarAudio();
  $('intro').hidden = true;
}

window.addEventListener('resize', atualizar);
reiniciar();

// gancho para testes de navegador e para reproduzir partidas pelo console
Object.assign(window, { __jogo: { estado: () => estado, comandos: () => comandos, dicas: () => dicas, dica: () => proximaDica(estado), executar } });
