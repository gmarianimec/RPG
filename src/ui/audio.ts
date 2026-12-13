// Sons sintetizados em WebAudio — zero assets. Só toca depois de um gesto do jogador.
let ctx: AudioContext | null = null;

export function destravarAudio(): void {
  try {
    ctx ??= new AudioContext();
    if (ctx.state === 'suspended') void ctx.resume();
  } catch {
    ctx = null; // sem áudio o jogo segue igual
  }
}

function parcial(freq: number, dur: number, vol: number, quando: number, tipo: OscillatorType = 'sine'): void {
  if (!ctx) return;
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.type = tipo;
  o.frequency.value = freq;
  const t = ctx.currentTime + quando;
  g.gain.setValueAtTime(0, t);
  g.gain.linearRampToValueAtTime(vol, t + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(ctx.destination);
  o.start(t);
  o.stop(t + dur + 0.05);
}

/** Sino: parciais inarmônicos de bronze. `longe` = a resposta que vem do outro mundo. */
export function sino(base: number, longe = false, quando = 0): void {
  const v = longe ? 0.035 : 0.09;
  const d = longe ? 2.6 : 1.8;
  for (const [mult, peso] of [[1, 1], [2.0, 0.6], [2.76, 0.45], [5.4, 0.25], [8.9, 0.12]] as const)
    parcial(base * mult, d / Math.sqrt(mult), v * peso, quando);
}

const TOM: Record<string, number> = { x: 392, y: 440, z: 523.25 };

export function tocarSino(id: string, respondeu: boolean): void {
  const f = TOM[id] ?? 440;
  sino(f);
  if (respondeu) sino(f * 0.75, true, 0.55); // uma quarta abaixo, do lado de lá
}

export function som(nome: 'abre' | 'sela' | 'atravessa' | 'sobrecarga' | 'bom' | 'colisao' | 'nao'): void {
  switch (nome) {
    case 'abre': [523, 659, 784, 1047].forEach((f, i) => parcial(f, 0.9, 0.05, i * 0.09)); break;
    case 'sela': parcial(110, 0.7, 0.12, 0, 'triangle'); parcial(82, 0.9, 0.1, 0.05, 'triangle'); break;
    case 'atravessa': parcial(660, 0.25, 0.05, 0); parcial(990, 0.35, 0.04, 0.07); break;
    case 'sobrecarga': parcial(233, 0.8, 0.07, 0, 'sawtooth'); parcial(247, 0.8, 0.07, 0, 'sawtooth'); break;
    case 'bom': [659, 880].forEach((f, i) => parcial(f, 0.6, 0.06, i * 0.12)); break;
    case 'colisao': for (let i = 0; i < 6; i++) parcial(50 + i * 13, 2.2, 0.09, i * 0.05, 'sawtooth'); break;
    case 'nao': parcial(160, 0.12, 0.05, 0, 'square'); break;
  }
}
