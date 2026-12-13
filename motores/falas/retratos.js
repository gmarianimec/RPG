/* ===== Retratos: o rosto de quem fala, em quadros de um atlas =====
   Um retrato é { imagem | arq, colunas, quadros, camadas?, cor? }:
     imagem: qualquer fonte de drawImage (canvas, imagem carregada); arq: a URL de uma imagem (para CSS ou para carregar);
     colunas: quantos quadros por linha; quadros: os nomes na ordem do atlas (normalmente EXPRESSOES, de marcas.js);
     camadas: { quadro: base } — quadros que no atlas são só uma região com transparência em volta, desenhados por cima de outro
       (o padrão: paz e fala são os olhos fechados e a boca aberta por cima do rosto calmo);
     cor: a cor de fundo do quadro.
   Todos os quadros na mesma escala e com os olhos no mesmo ponto: a troca não faz o rosto pular.
   Em calma o rosto é vivo (rostoVivo): a boca mexe enquanto o texto aparece e os olhos piscam. */
export { EXPRESSOES } from './marcas.js';
export const CAMADAS = { paz:'calma', fala:'calma' };

/* posição do quadro da expressão no atlas, para background-size/background-position em % (null: o retrato não tem essa) */
export function quadroDe(R, e){ const i = R.quadros.indexOf(e); if(i < 0) return null;
  const C = R.colunas, L = Math.ceil(R.quadros.length/C), c = i % C, l = Math.floor(i/C);
  return { tam:(C*100) + '% ' + (L*100) + '%', pos:(C > 1 ? c/(C - 1)*100 : 0) + '% ' + (L > 1 ? l/(L - 1)*100 : 0) + '%' }; }

/* o fundo CSS do quadro: background-image, -size e -position, com duas camadas quando o quadro é desenhado sobre outro */
export function fundoDe(R, e){ const q = quadroDe(R, e); if(!q) return null; const b = R.camadas && R.camadas[e], qb = b && quadroDe(R, b), url = 'url("' + R.arq + '")';
  return qb ? { img:url + ', ' + url, tam:q.tam + ', ' + qb.tam, pos:q.pos + ', ' + qb.pos } : { img:url, tam:q.tam, pos:q.pos }; }

/* o mesmo para canvas: os recortes do atlas (largura W, altura H, em pixels), de baixo para cima — [base?, quadro] */
export function recortesDe(R, e, W, H){ const um = n => { const i = R.quadros.indexOf(n); if(i < 0) return null;
    const C = R.colunas, L = Math.ceil(R.quadros.length/C), sw = W/C, sh = H/L; return { sx:(i % C)*sw, sy:Math.floor(i/C)*sh, sw, sh }; };
  const q = um(e); if(!q) return null; const b = R.camadas && R.camadas[e], qb = b && um(b); return qb ? [qb, q] : [q]; }

/* desenha o quadro e do retrato no retângulo (x, y, w, h) de um contexto 2D; false se a imagem ainda não está pronta */
export function desenharRetrato(g, R, e, x, y, w, h){ const im = R.imagem; if(!im) return false;
  const W = im.naturalWidth || im.width, H = im.naturalHeight || im.height; if(!W || !H) return false;
  const rs = recortesDe(R, e, W, H); if(!rs) return false;
  for(const r of rs) g.drawImage(im, r.sx, r.sy, r.sw, r.sh, x, y, w, h); return true; }

/* o rosto vivo: na expressão calma, a boca abre e fecha enquanto o texto aparece e os olhos piscam a cada 2,5–6 s; em outra
   expressão (e com movimento reduzido: calmo) fica parado. D: { rosto, escreve, vivo } (dialogo.js). Devolve o quadro a mostrar. */
export function rostoVivo(D, dt, calmo = false, aleatorio = Math.random){ if(D.rosto !== 'calma' || calmo) return D.rosto;
  const V = D.vivo || (D.vivo = { pisca:1.5 + aleatorio()*3, fechado:0, boca:0, aberta:false });
  if((V.pisca -= dt) <= 0){ V.fechado = 0.13; V.pisca = 2.5 + aleatorio()*3.5; }
  if(D.escreve && !(D.escreve.pausa > 0)){ if((V.boca -= dt) <= 0){ V.aberta = !V.aberta; V.boca = V.aberta ? 0.09 + aleatorio()*0.07 : 0.06 + aleatorio()*0.06; } }
  else V.aberta = false;                                                                          /* (o texto terminou: a boca fecha) */
  return (V.fechado -= dt) > 0 ? 'paz' : V.aberta ? 'fala' : 'calma'; }
