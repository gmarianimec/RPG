/** Um rosto desenhado em código, só para o exemplo: mostra as cinco formas da boca e as expressões sem depender de arte. */
import type { Boca } from '../silabas.js';

export interface PoseRosto { boca: Boca; olhos: number; expr: string }

const SOBRANCELHA: Record<string, [number, number]> = {
  // [altura, inclinação do lado de dentro]: > 0 sobe
  calma: [0, 0], paz: [0, 0], sorriso: [0.1, 0], riso: [0.25, 0], surpresa: [0.9, 0.1], tristeza: [-0.05, 0.7], raiva: [-0.5, -0.8],
  receio: [0.2, 0.7], firmeza: [-0.3, -0.3], duvida: [0.3, 0.4], vergonha: [0, 0.4], fala: [0, 0],
};
const SORRISO: Record<string, number> = { sorriso: 0.55, riso: 0.9, paz: 0.3, vergonha: 0.2, tristeza: -0.35, raiva: -0.2, receio: -0.15, firmeza: 0.05 };

export function desenharRosto(g: CanvasRenderingContext2D, cx: number, cy: number, s: number, p: PoseRosto): void {
  const { boca } = p, sorri = SORRISO[p.expr] ?? 0.05, [sobe, dentro] = SOBRANCELHA[p.expr] ?? [0, 0];
  g.save();
  g.translate(cx, cy);
  g.scale(s, s);
  // cabeça, cabelo, orelhas
  g.fillStyle = '#c98f6b';
  g.beginPath(); g.ellipse(-0.98, 0.05, 0.14, 0.22, 0, 0, Math.PI * 2); g.ellipse(0.98, 0.05, 0.14, 0.22, 0, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(0, 0, 1, 1.18, 0, 0, Math.PI * 2); g.fill();
  g.fillStyle = '#3b2a20';
  g.beginPath(); g.ellipse(0, -0.62, 1.04, 0.66, 0, Math.PI, Math.PI * 2); g.quadraticCurveTo(0.5, -0.78, 0, -0.66); g.quadraticCurveTo(-0.6, -0.8, -1.04, -0.62); g.fill();
  // olhos
  for (const lado of [-1, 1]) {
    const x = lado * 0.38, y = -0.12;
    g.fillStyle = '#f4efe6';
    g.beginPath(); g.ellipse(x, y, 0.17, 0.12 * Math.max(0.08, p.olhos), 0, 0, Math.PI * 2); g.fill();
    if (p.olhos > 0.25) {
      g.fillStyle = '#4a3020';
      g.beginPath(); g.arc(x, y, 0.085 * Math.min(1, p.olhos * 1.2), 0, Math.PI * 2); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 0.03, y - 0.035, 0.022, 0, Math.PI * 2); g.fill();
    }
    // sobrancelha
    g.strokeStyle = '#3b2a20'; g.lineWidth = 0.06; g.lineCap = 'round';
    const by = -0.34 - sobe * 0.12;
    g.beginPath(); g.moveTo(x + lado * 0.2, by + 0.02); g.lineTo(x - lado * 0.16, by - dentro * 0.08); g.stroke();
  }
  // nariz
  g.strokeStyle = '#a8724f'; g.lineWidth = 0.04;
  g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(0.09, 0.22, -0.02, 0.27); g.stroke();
  // boca: largura pelo estica e pelo bico, altura pelo abre; aperta fecha e engrossa; morde mostra os dentes de cima sobre o lábio
  const L = 0.3 * (1 + 0.35 * boca.estica + 0.25 * Math.max(0, sorri)) * (1 - 0.45 * boca.bico), H = Math.max(0.012, 0.26 * boca.abre * (1 - 0.8 * boca.aperta));
  const my = 0.52, canto = -0.06 * sorri;
  g.fillStyle = '#5a1f1f'; g.strokeStyle = '#8f4a44'; g.lineWidth = 0.035 + 0.03 * boca.aperta + 0.02 * boca.bico;
  g.beginPath();
  g.moveTo(-L, my + canto);
  g.quadraticCurveTo(0, my - H - 0.02 * sorri, L, my + canto);
  g.quadraticCurveTo(0, my + H + 0.06 * Math.max(0, sorri), -L, my + canto);
  g.closePath(); g.fill(); g.stroke();
  if (boca.morde > 0.2 || boca.abre > 0.35) {
    g.fillStyle = '#efe9dc';
    g.fillRect(-L * 0.55, my - H * 0.9 + 0.005, L * 1.1, Math.max(0.025, H * 0.35 + 0.04 * boca.morde));
  }
  g.restore();
}
