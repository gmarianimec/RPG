/* ===== O diálogo: fila de falas, páginas, escrita, rosto, boca e voz =====
   criarDialogo(o) → { falar, avancar, passo, aberto, atual, limpar }. Não toca em DOM: passo(dt) devolve uma vista que a tela
   desenha (caixa.js em DOM, ou o seu canvas). É estado de apresentação: nada aqui é regra de jogo, e o motor de jogo não precisa
   saber que ele existe (momentos.js liga os eventos do motor às falas).
   o: { retratos: { nome: retrato } (retratos.js), vozes: índice { chave: { a, d, s, e } } ou função chave → entrada (voz.js),
        tocador: criarTocadorVoz(...) ou null, simularVoz: true (o relógio da gravação anda com o dt, sem som),
        meta: metadados de emoção por página (emocao.js: emocaoFala), calmo: bool ou () => bool (movimento reduzido),
        aleatorio: () => número em [0, 1) (padrão Math.random; com semente, tudo se repete) }
   falar(nome, linhas, quem?) → Promise que resolve quando o jogador passa da última página. Textos longos viram páginas.
   avancar(tudo?) — clique/Enter/Espaço/E: com a escrita no meio, completa a página; senão vai para a próxima página ou fala.
     tudo = true (Esc): encerra a fala atual.
   passo(dt) → vista { aberto, nome, texto, mais ('▼' há mais, '■' fim), escrevendo, retrato, quadro, trocou, boca, letra, emocao, voz }:
     texto: o que já foi escrito da página; quadro: a expressão a desenhar do retrato (ou null); trocou: o rosto mudou neste passo
     (para a animação de troca); boca: { abre, bico, estica, aperta, morde }; letra: hora do tique de escrita; voz: a página tem voz. */
import { paginasDe, chaveVoz, BOCA0 } from './silabas.js';
import { lerMarcas } from './marcas.js';
import { novaEscrita, passoEscrita, rostosPassados, vozEscrita } from './escrita.js';
import { quadroDe, rostoVivo } from './retratos.js';
import { bocaFala } from './boca.js';
import { emocaoFala } from './emocao.js';
import { vozDaPagina, passoVoz, pararVoz } from './voz.js';
const { floor } = Math;

export function criarDialogo(o = {}){
  const aleatorio = o.aleatorio || Math.random, retratos = o.retratos || {}, vozes = o.vozes || null, tocador = o.tocador || null, simula = !!o.simularVoz;
  const calmo = () => typeof o.calmo === 'function' ? !!o.calmo() : !!o.calmo;
  const DLG = { fila:[], atual:null }, EMO = {};
  const vista = { aberto:false, nome:'', texto:'', mais:'■', escrevendo:false, retrato:null, quadro:null, trocou:false, boca:BOCA0, letra:false, emocao:null, voz:false };
  const vozDe = t => !vozes ? null : typeof vozes === 'function' ? vozes(chaveVoz(t)) : vozes[chaveVoz(t)] || null;
  const vozLigada = () => simula || !!(tocador && tocador.ligado());

  function falar(nome, linhas, quem){ return new Promise(ok => { const pags = [].concat(linhas).filter(Boolean).flatMap(l => paginasDe(String(l)));
    if(!pags.length){ ok(); return; }
    if(tocador && !simula && tocador.ligado()) for(const p of pags){ const R = vozDe(lerMarcas(p).txt); if(R) tocador.carregar(R.a); }   /* baixa antes */
    DLG.fila.push({ nome:nome || '', pags, ok, quem:quem || null }); if(!DLG.atual) prox(); }); }

  function semVoz(D){ if(!D || !D.voz) return; pararVoz(D.voz); D.voz = null; if(D.fala) D.fala.espera = 0; }
  function prox(){ semVoz(DLG.atual); const D = DLG.atual = DLG.fila.shift() || null;
    if(!D){ vista.aberto = false; vista.escrevendo = false; vista.boca = BOCA0; return; }
    D.i = 0; D.rosto = null; D.quadro = null; D.ret = retratos[D.nome] || null;
    vista.aberto = true; vista.nome = D.nome; vista.retrato = D.ret; vista.quadro = null;
    if(D.ret) poeRosto('calma', false);
    mostraPagina(); }
  function poeRosto(e, anima = true){ const D = DLG.atual; if(!D || !D.ret || !quadroDe(D.ret, e) || D.rosto === e) return; D.rosto = e; vista.quadro = e; if(anima) vista.trocou = true; }
  function mostraPagina(){ const D = DLG.atual; D.escreve = novaEscrita(D.pags[D.i]); D.txt = D.escreve.txt;
    semVoz(D); const R = vozLigada() && vozDe(D.escreve.txt); if(R) D.voz = vozDaPagina(R, D.escreve, simula ? null : tocador);
    for(const e of rostosPassados(D.escreve)) poeRosto(e);
    vista.texto = ''; vista.escrevendo = true; vista.voz = !!D.voz;
    vista.mais = D.i < D.pags.length - 1 || DLG.fila.length ? '▼' : '■'; }

  function passo(dt){ const D = DLG.atual; vista.letra = false; vista.trocou = false;
    if(!D){ vista.aberto = false; return vista; }
    if(D.voz && !passoVoz(D.voz, dt)) semVoz(D);
    const V = D.voz, E = D.escreve;
    if(D.ret) vista.quadro = rostoVivo(D, dt, calmo(), aleatorio);
    if(o.meta !== undefined) vista.emocao = emocaoFala(EMO, D, o.meta, { aleatorio, calmo:calmo() });
    vista.boca = bocaFala(D, dt, aleatorio);
    if(E){
      if(V){ if(V.vivo) vozEscrita(V, E); for(const e of rostosPassados(E)) poeRosto(e); }        /* com a voz: a escrita segue o áudio */
      else { const r = passoEscrita(E, dt); for(const e of r.rostos) poeRosto(e); vista.letra = r.letra; }
      vista.texto = E.txt.slice(0, floor(E.c));
      if(E.c >= E.total){ D.escreve = null; vista.escrevendo = false; } }
    else vista.texto = D.txt;
    vista.mais = D.i < D.pags.length - 1 || DLG.fila.length ? '▼' : '■';
    return vista; }

  function avancar(tudo = false){ const D = DLG.atual; if(!D) return null;
    if(D.escreve && !tudo){ D.escreve.c = D.escreve.total; passo(0); return 'completou'; }
    if(!tudo && ++D.i < D.pags.length){ mostraPagina(); return 'pagina'; }
    D.ok(); prox(); return DLG.atual ? 'proxima' : 'fim'; }

  /* tira tudo da fila (sem resolver as promessas) e fecha: para recomeçar a partida */
  function limpar(){ semVoz(DLG.atual); DLG.fila.length = 0; DLG.atual = null; vista.aberto = false; vista.escrevendo = false; vista.boca = BOCA0; }

  return { falar, avancar, passo, limpar, aberto:() => !!DLG.atual, atual:() => DLG.atual, fila:() => DLG.fila.length, vista }; }
