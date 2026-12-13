/* ===== Marcas de expressão no texto =====
   Uma marca [expressão] antes de um trecho troca o rosto de quem fala quando a escrita chega nela:
     'Você voltou. [sorriso]Que bom. [firmeza]Agora vamos.'
   Sem marca, fica a expressão anterior (a conversa começa em calma). Fora da caixa de diálogo (registro, avisos), use semMarcas. */
export const EXPRESSOES = ['calma', 'sorriso', 'riso', 'surpresa', 'tristeza', 'raiva', 'receio', 'firmeza', 'duvida', 'vergonha', 'paz', 'fala'];

const MARCA = new RegExp('\\[(' + EXPRESSOES.join('|') + ')\\]\\s*', 'g');
export const semMarcas = s => s == null ? s : String(s).replace(MARCA, '');
/* as marcas viram <i data-rosto> vazios no HTML (para uma caixa em DOM que conte as letras até cada uma) */
export const marcasEmHtml = s => String(s).replace(MARCA, (m, e) => '<i data-rosto="' + e + '"></i>');

/* o texto visível de uma página (sem tags; &nbsp; &amp; &lt; &gt; decodificados) e a posição de cada marca nele:
   { txt, marcas:[{ at, e }] } — at é a letra em que a expressão e começa a valer */
export function lerMarcas(pagina){ const marcas = []; let txt = '';
  const partes = marcasEmHtml(pagina).split(/(<i data-rosto="[a-z]+"><\/i>)/);
  for(const p of partes){ const m = /^<i data-rosto="([a-z]+)"><\/i>$/.exec(p);
    if(m) marcas.push({ at:txt.length, e:m[1] });
    else txt += p.replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'); }
  return { txt, marcas }; }
