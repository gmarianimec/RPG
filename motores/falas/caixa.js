/* ===== Caixa de diálogo em DOM =====
   criarCaixa(o) põe no documento (uma vez) a caixa e a CSS dela e devolve { el, mostrar(vista), aoAvancar(fn), remover() }.
   mostrar(vista) desenha a vista de dialogo.js: nome, texto escrito, ▼/■ e o retrato (num canvas, por retratos.js).
   Clique ou toque na caixa chamam aoAvancar; o teclado fica com o jogo (Enter, Espaço ou E seguem; Esc pula: ligue no seu
   tratador de teclas, porque o jogo sabe quando a caixa está aberta).
   o: { pai (elemento; padrão document.body), dica (texto pequeno no canto, padrão 'clique ou Enter') }.
   As cores vêm de variáveis CSS com padrão nas do greybox: --dl-fundo, --dl-borda, --dl-texto, --dl-nome-fundo, --dl-nome-texto,
   --dl-fraco. Troque-as na sua CSS (#dialogo{--dl-borda:#...}). */
import { desenharRetrato } from './retratos.js';

export const CSS = `
#dialogo{--dl-fundo:rgba(20,22,26,.97);--dl-borda:var(--aviso,#e5b84a);--dl-texto:var(--texto,#d9dde3);--dl-nome-fundo:var(--aviso,#e5b84a);
  --dl-nome-texto:#1d1a10;--dl-fraco:var(--fraco,#8a919c);
  position:fixed;z-index:20;left:50%;transform:translateX(-50%);bottom:calc(env(safe-area-inset-bottom,0px) + 22px);width:min(760px,calc(100vw - 32px));
  box-sizing:border-box;padding:24px 26px 20px;border-radius:14px;background:var(--dl-fundo);border:2px solid var(--dl-borda);
  box-shadow:0 14px 40px rgba(0,0,0,.55);color:var(--dl-texto);cursor:pointer;user-select:none;-webkit-user-select:none;animation:dlSobe .25s ease-out}
#dialogo[hidden]{display:none}
#dl-nome{position:absolute;left:20px;top:0;transform:translateY(-55%);background:var(--dl-nome-fundo);color:var(--dl-nome-texto);font-weight:700;font-size:15px;
  padding:4px 12px;border-radius:999px;box-shadow:0 4px 12px rgba(0,0,0,.35)}
#dl-nome:empty{display:none}
#dl-texto{margin:0;font-size:18px;line-height:1.55;min-height:3.1em;white-space:pre-wrap;text-wrap:pretty}
#dl-rosto{display:none;position:absolute;left:14px;bottom:14px;width:140px;height:140px;border-radius:12px;overflow:hidden;border:2px solid var(--dl-borda);
  background:radial-gradient(circle at 50% 36%,rgba(255,255,255,.22),rgba(255,255,255,0) 64%),var(--rosto-cor,#4A5A6A)}
#dl-rosto canvas{position:absolute;inset:0;width:100%;height:100%}
#dl-rosto canvas.troca{animation:rostoTroca .2s ease-out}
@keyframes rostoTroca{from{transform:translateY(3px) scale(.95);filter:brightness(1.18)}to{transform:none;filter:none}}
#dialogo.com-rosto{padding-left:174px;min-height:132px}
#dialogo.com-rosto #dl-rosto{display:block}
#dialogo.com-rosto #dl-nome{left:168px}
#dl-mais{position:absolute;right:20px;bottom:12px;color:var(--dl-borda);font-size:16px;animation:dlQuica 1s ease-in-out infinite}
#dl-dica{position:absolute;right:44px;bottom:13px;font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--dl-fraco);opacity:.75}
#dialogo.escrevendo #dl-mais,#dialogo.escrevendo #dl-dica{visibility:hidden}
@keyframes dlQuica{0%,100%{transform:translateY(0)}50%{transform:translateY(4px)}}
@keyframes dlSobe{from{transform:translate(-50%,10px);opacity:0}to{transform:translate(-50%,0);opacity:1}}
@media (pointer:coarse){ #dl-dica{display:none} }
@media (max-width:520px){ #dialogo{padding:22px 16px 18px} #dl-texto{font-size:16px}
  #dialogo.com-rosto{padding:30px 16px 18px;min-height:0}
  #dl-rosto{left:12px;top:-64px;bottom:auto;width:88px;height:88px} #dialogo.com-rosto #dl-nome{left:110px} }
@media (prefers-reduced-motion:reduce){ #dialogo{animation:none} #dl-mais{animation:none} #dl-rosto canvas.troca{animation:none} }
`;

export function criarCaixa(o = {}){ const doc = document, pai = o.pai || doc.body;
  if(!doc.getElementById('dialogo-css')){ const st = doc.createElement('style'); st.id = 'dialogo-css'; st.textContent = CSS; doc.head.appendChild(st); }
  const el = doc.createElement('div'); el.id = 'dialogo'; el.hidden = true; el.setAttribute('role', 'dialog'); el.setAttribute('aria-live', 'polite'); el.setAttribute('aria-label', 'Diálogo');
  el.innerHTML = '<div id="dl-rosto" aria-hidden="true"><canvas width="256" height="256"></canvas></div><span id="dl-nome"></span><p id="dl-texto"></p>'
    + '<span id="dl-mais" aria-hidden="true">▼</span><span id="dl-dica" aria-hidden="true"></span>';
  pai.appendChild(el);
  const $ = s => el.querySelector(s), cv = $('#dl-rosto canvas'), g = cv.getContext('2d'); $('#dl-dica').textContent = o.dica ?? 'clique ou Enter';
  let aoAvancar = null, ultimo = { quadro:null, retrato:null };
  el.addEventListener('click', () => { if(aoAvancar) aoAvancar(); });
  function mostrar(v){ el.hidden = !v.aberto; if(!v.aberto){ ultimo = { quadro:null, retrato:null }; return; }
    const n = $('#dl-nome'); if(n.textContent !== v.nome) n.textContent = v.nome;
    const t = $('#dl-texto'); if(t.textContent !== v.texto) t.textContent = v.texto;
    $('#dl-mais').textContent = v.mais; el.classList.toggle('escrevendo', v.escrevendo);
    const R = v.retrato; el.classList.toggle('com-rosto', !!R);
    if(R){ if(ultimo.retrato !== R) $('#dl-rosto').style.setProperty('--rosto-cor', R.cor || '#4A5A6A');
      if(ultimo.quadro !== v.quadro || ultimo.retrato !== R){ g.clearRect(0, 0, cv.width, cv.height); if(desenharRetrato(g, R, v.quadro, 0, 0, cv.width, cv.height)) ultimo = { quadro:v.quadro, retrato:R }; }
      if(v.trocou){ cv.classList.remove('troca'); void cv.offsetWidth; cv.classList.add('troca'); } }
    else ultimo = { quadro:null, retrato:null }; }
  return { el, mostrar, aoAvancar(fn){ aoAvancar = fn; }, remover(){ el.remove(); } }; }
