import type { Celula, IdPassagem, IdSino, Mapa, Mundo, Pos, Quem } from './tipos';

/**
 * A ESTAÇÃO — dois mundos, mesmas coordenadas (lei V: correspondência).
 *
 *   #  parede          .  chão             ~  vazio
 *   P  a  b  c         Passagens (mesma célula nos dois mundos)
 *   1  2  3            alavanca que arma o lado LOCAL da passagem a / b / c
 *   x  y  z            sinos (estruturas correspondentes: mesma célula nos dois)
 *   X  Y  Z            portão destravado pelo sino x / y / z tocado NO OUTRO mundo
 *   o                  placa de pressão        E  alavanca de evacuação
 *   I                  inscrição ancestral     A  Âncora
 *   C  L               início de Caelan / Lyara
 *
 * O que é câmara fechada num mundo é corredor no outro: só se entra na câmara
 * de um mundo atravessando a Passagem a partir do outro.
 */
const ELYNDOR = [
  '#########################',
  '#.....#.................#',
  '#.o.o.#...........b.....#',
  '#..a..#......c..........#',
  '#.....#.............###Z#',
  '#######.............#.3.#',
  '#...................#####',
  '#..1...x....A......y....#',
  '#.......................#',
  '#.....###Y#.....z.......#',
  '######.2..#......########',
  '~~~~~#####..P...#~~~~~~~~',
  '~~~~~~~~#.......#~~~~~~~~',
  '~~~~~~~~#.C.....#~~~~~~~~',
  '~~~~~~~~#########~~~~~~~~',
];

const VAELORA = [
  '#########################',
  '#...........#...#.......#',
  '#...........#.I.#.b..E..#',
  '#..a........#c..#.......#',
  '#...........#############',
  '#.......................#',
  '####X####...............#',
  '#.1...#x....A......y..2.#',
  '#######.................#',
  '#...............z...#Z###',
  '#########.......#####.3.#',
  '~~~~~~~~#...P...#########',
  '~~~~~~~~#.......#~~~~~~~~',
  '~~~~~~~~#.....L.#~~~~~~~~',
  '~~~~~~~~#########~~~~~~~~',
];

function celula(ch: string): Celula {
  switch (ch) {
    case '#': return { t: 'parede' };
    case '~': return { t: 'vazio' };
    case '.': case 'C': case 'L': return { t: 'chao' };
    case 'P': case 'a': case 'b': case 'c': return { t: 'passagem', id: ch as IdPassagem };
    case '1': return { t: 'alavanca', passagem: 'a' };
    case '2': return { t: 'alavanca', passagem: 'b' };
    case '3': return { t: 'alavanca', passagem: 'c' };
    case 'x': case 'y': case 'z': return { t: 'sino', id: ch as IdSino };
    case 'X': case 'Y': case 'Z': return { t: 'portao', sino: ch.toLowerCase() as IdSino };
    case 'o': return { t: 'placa' };
    case 'E': return { t: 'evacuar' };
    case 'I': return { t: 'inscricao' };
    case 'A': return { t: 'ancora' };
    default: throw new Error(`símbolo de mapa desconhecido: ${ch}`);
  }
}

function achar(linhas: string[], ch: string, mundo: Mundo): Pos {
  for (let y = 0; y < linhas.length; y++) {
    const x = linhas[y].indexOf(ch);
    if (x >= 0) return { mundo, x, y };
  }
  throw new Error(`mapa sem ${ch}`);
}

export function montarMapa(e: string[], v: string[]): Mapa {
  const h = e.length;
  const w = e[0].length;
  for (const l of [...e, ...v]) if (l.length !== w) throw new Error(`linha com largura ${l.length}, esperado ${w}`);
  if (v.length !== h) throw new Error('mundos com alturas diferentes');
  const inicio: Record<Quem, Pos> = { caelan: achar(e, 'C', 'E'), lyara: achar(v, 'L', 'V') };
  return {
    w, h, inicio,
    celulas: { E: e.map((l) => [...l].map(celula)), V: v.map((l) => [...l].map(celula)) },
  };
}

export const ESTACAO: Mapa = montarMapa(ELYNDOR, VAELORA);

export function outroMundo(m: Mundo): Mundo {
  return m === 'E' ? 'V' : 'E';
}

/** Todas as posições de um tipo de célula num mundo. */
export function posicoes(mapa: Mapa, mundo: Mundo, filtro: (c: Celula) => boolean): Pos[] {
  const out: Pos[] = [];
  for (let y = 0; y < mapa.h; y++)
    for (let x = 0; x < mapa.w; x++)
      if (filtro(mapa.celulas[mundo][y][x])) out.push({ mundo, x, y });
  return out;
}
