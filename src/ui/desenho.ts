import { celulaEm, portaoAberto } from '../motor/motor';
import { camaras, outroMundo, type Camara, type Objetivo } from '../motor/mapas';
import type { Estado, Mapa, Mundo, Quem } from '../motor/tipos';

export interface Vista {
  /** retângulo de cada mundo desenhado, em px CSS */
  quadros: Partial<Record<Mundo, { x: number; y: number; s: number }>>;
}

const COR = {
  chao: { E: '#3a473c', V: '#4b4036' },
  parede: { E: '#232b25', V: '#2c2620' },
  quem: { caelan: '#6fbf73', lyara: '#f0954b' } as Record<Quem, string>,
};
const TITULO = { E: 'ELYNDOR', V: 'VAELORA' };

/** Cor de cada objetivo: a mesma na câmara do mapa e no topo da tela. */
export const COR_OBJETIVO: Record<Objetivo, string> = { suprimentos: '#d98fb4', familias: '#e58b4a', conhecimento: '#a98be0' };
const ROTULO: Record<Objetivo, string> = { suprimentos: 'Suprimentos', familias: 'Famílias', conhecimento: 'Conhecimento' };
const cacheCamaras = new WeakMap<Mapa, Camara[]>();
export function camarasDe(mapa: Mapa): Camara[] {
  let c = cacheCamaras.get(mapa);
  if (!c) { c = camaras(mapa); cacheCamaras.set(mapa, c); }
  return c;
}

export function desenhar(cv: HTMLCanvasElement, e: Estado, mapa: Mapa, soUm: boolean): Vista {
  const dpr = window.devicePixelRatio || 1;
  const larg = cv.clientWidth;
  const mundoAtivo = e.pers[e.ativo].mundo;
  const mundos: Mundo[] = soUm ? [mundoAtivo] : ['E', 'V'];
  const cabec = 26, vao = 14;
  // lado a lado se couber com célula decente; senão empilha
  const ladoALado = !soUm && larg >= 760;
  const cols = ladoALado ? 2 : 1;
  const linhas = mundos.length / cols;
  const palco = cv.parentElement!;
  const emLinha = getComputedStyle(palco.parentElement!).flexDirection === 'row';
  const altDisp = emLinha ? palco.clientHeight : Infinity;
  let s = Math.floor((larg - vao * (cols - 1)) / (mapa.w * cols));
  s = Math.max(8, Math.min(s, Math.floor((altDisp - linhas * cabec - vao * (linhas - 1)) / (mapa.h * linhas)), 44));
  const alt = linhas * (mapa.h * s + cabec) + vao * (linhas - 1) + 2;
  if (cv.width !== Math.round(larg * dpr) || cv.height !== Math.round(alt * dpr)) {
    cv.width = Math.round(larg * dpr);
    cv.height = Math.round(alt * dpr);
  }
  cv.style.height = `${alt}px`;
  const g = cv.getContext('2d')!;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, larg, alt);

  const vista: Vista = { quadros: {} };
  const largTotal = cols * mapa.w * s + vao * (cols - 1);
  const x0 = Math.floor((larg - largTotal) / 2);
  mundos.forEach((m, i) => {
    const ox = x0 + (ladoALado ? i * (mapa.w * s + vao) : 0);
    const oy = cabec + (ladoALado ? 0 : i * (mapa.h * s + cabec + vao));
    vista.quadros[m] = { x: ox, y: oy, s };
    desenharMundo(g, e, mapa, m, ox, oy, s, m === mundoAtivo);
  });
  return vista;
}

function desenharMundo(g: CanvasRenderingContext2D, e: Estado, mapa: Mapa, m: Mundo, ox: number, oy: number, s: number, ativo: boolean): void {
  g.save();
  g.globalAlpha = ativo ? 1 : 0.78;
  g.font = '600 13px system-ui, sans-serif';
  g.textBaseline = 'alphabetic';
  g.textAlign = 'left';
  g.fillStyle = ativo ? '#d9dde3' : '#8a919c';
  const aqui = (['caelan', 'lyara'] as Quem[]).filter((q) => e.pers[q].mundo === m).map((q) => (q === 'caelan' ? 'Caelan' : 'Lyara'));
  g.fillText(`${TITULO[m]}${aqui.length ? '  ·  ' + aqui.join(' e ') : ''}`, ox + 2, oy - 8);

  const letra = (t: string, cx: number, cy: number, cor: string) => {
    g.fillStyle = cor;
    g.font = `600 ${Math.max(9, Math.round(s * 0.5))}px system-ui, sans-serif`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(t, cx, cy + 1);
  };

  for (let y = 0; y < mapa.h; y++) {
    for (let x = 0; x < mapa.w; x++) {
      const c = celulaEm(mapa, { mundo: m, x, y });
      const px = ox + x * s, py = oy + y * s, cx = px + s / 2, cy = py + s / 2;
      if (c.t === 'vazio') continue;
      g.fillStyle = c.t === 'parede' ? COR.parede[m] : COR.chao[m];
      g.fillRect(px, py, s, s);
      if (c.t !== 'parede') { g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = 1; g.strokeRect(px + 0.5, py + 0.5, s - 1, s - 1); }
      switch (c.t) {
        case 'passagem': {
          const est = e.passagens[c.id].estado;
          const cor = est === 'aberta' ? '#5fd0e0' : est === 'destruida' ? '#e0564b' : '#7d8794';
          g.strokeStyle = cor;
          g.lineWidth = est === 'aberta' ? 3 : 2;
          g.setLineDash(est === 'fechada' ? [3, 3] : []);
          if (est === 'aberta') { g.fillStyle = 'rgba(95,208,224,.22)'; g.beginPath(); g.arc(cx, cy, s * 0.42, 0, 7); g.fill(); }
          g.beginPath(); g.arc(cx, cy, s * 0.42, 0, 7); g.stroke();
          g.setLineDash([]);
          if (est === 'selada' || est === 'destruida') {
            g.beginPath(); g.moveTo(px + s * 0.25, py + s * 0.25); g.lineTo(px + s * 0.75, py + s * 0.75);
            g.moveTo(px + s * 0.75, py + s * 0.25); g.lineTo(px + s * 0.25, py + s * 0.75); g.stroke();
          } else letra(c.id, cx, cy, cor);
          break;
        }
        case 'alavanca': {
          const armada = e.passagens[c.passagem].armada[m];
          g.fillStyle = armada ? '#e5d36a' : '#c9ced6';
          g.fillRect(px + s * 0.15, py + s * 0.15, s * 0.7, s * 0.7);
          letra(c.passagem === 'a' ? '1' : c.passagem === 'b' ? '2' : '3', cx, cy, '#111');
          break;
        }
        case 'sino':
          g.fillStyle = '#d9b648'; g.beginPath(); g.arc(cx, cy, s * 0.4, 0, 7); g.fill();
          letra(c.id, cx, cy, '#111');
          break;
        case 'portao': {
          const aberto = portaoAberto(e, m, c.sino);
          if (aberto) { g.strokeStyle = '#8a6a45'; g.lineWidth = 2; g.strokeRect(px + 2, py + 2, s - 4, s - 4); }
          else { g.fillStyle = '#8a6a45'; g.fillRect(px + 1, py + 1, s - 2, s - 2); }
          letra(c.sino.toUpperCase(), cx, cy, aberto ? '#8a6a45' : '#111');
          break;
        }
        case 'placa':
          g.fillStyle = '#7d8794'; g.fillRect(px + s * 0.2, py + s * 0.2, s * 0.6, s * 0.6);
          g.fillStyle = COR.chao[m]; g.fillRect(px + s * 0.3, py + s * 0.3, s * 0.4, s * 0.4);
          break;
        case 'evacuar':
          g.fillStyle = e.evacuacao.iniciada ? '#8a5a35' : '#e58b4a'; g.fillRect(px + s * 0.12, py + s * 0.12, s * 0.76, s * 0.76);
          letra('E', cx, cy, '#111');
          break;
        case 'inscricao':
          g.fillStyle = e.conhecimento ? '#5d4d80' : '#a98be0'; g.fillRect(px + s * 0.12, py + s * 0.12, s * 0.76, s * 0.76);
          letra('I', cx, cy, '#111');
          break;
        case 'ancora':
          g.fillStyle = '#fff'; g.beginPath();
          g.moveTo(cx, py + 2); g.lineTo(px + s - 2, cy); g.lineTo(cx, py + s - 2); g.lineTo(px + 2, cy); g.closePath(); g.fill();
          letra('A', cx, cy, '#111');
          break;
      }
    }
  }

  // câmaras fechadas: área tingida com a cor do objetivo e o nome dele sobre a parede de cima
  for (const cam of camarasDe(mapa)) {
    if (cam.mundo !== m) continue;
    const cor = COR_OBJETIVO[cam.objetivo];
    g.fillStyle = cor; g.globalAlpha = (ativo ? 1 : 0.78) * 0.16;
    for (const p of cam.celulas) g.fillRect(ox + p.x * s, oy + p.y * s, s, s);
    g.globalAlpha = ativo ? 1 : 0.78;
    const xs = cam.celulas.map((p) => p.x), ys = cam.celulas.map((p) => p.y);
    const cx = ox + ((Math.min(...xs) + Math.max(...xs) + 1) / 2) * s, ty = oy + Math.min(...ys) * s - s / 2;
    g.font = `700 ${Math.max(9, Math.min(12, Math.round(s * 0.55)))}px system-ui, sans-serif`;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    const w = g.measureText(ROTULO[cam.objetivo]).width + 8;
    g.fillStyle = 'rgba(15,17,20,.85)'; g.fillRect(cx - w / 2, ty - 7, w, 14);
    g.fillStyle = cor; g.fillText(ROTULO[cam.objetivo], cx, ty + 1);
  }

  // personagens deste mundo; e o "eco" de quem está no outro, na célula correspondente
  for (const q of ['caelan', 'lyara'] as Quem[]) {
    const p = e.pers[q];
    const cx = ox + p.x * s + s / 2, cy = oy + p.y * s + s / 2;
    if (p.mundo === m) {
      g.fillStyle = COR.quem[q]; g.beginPath(); g.arc(cx, cy, s * 0.36, 0, 7); g.fill();
      if (q === e.ativo) { g.strokeStyle = '#fff'; g.lineWidth = 2.5; g.beginPath(); g.arc(cx, cy, s * 0.36 + 2.5, 0, 7); g.stroke(); }
      letra(q === 'caelan' ? 'C' : 'L', cx, cy, '#111');
    } else if (p.mundo === outroMundo(m)) {
      g.strokeStyle = COR.quem[q]; g.lineWidth = 1.5; g.setLineDash([2, 3]);
      g.beginPath(); g.arc(cx, cy, s * 0.3, 0, 7); g.stroke(); g.setLineDash([]);
    }
  }
  if (ativo) { g.strokeStyle = COR.quem[e.ativo]; g.lineWidth = 2; g.strokeRect(ox - 1, oy - 1, mapa.w * s + 2, mapa.h * s + 2); }
  g.restore();
}
