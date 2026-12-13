/* ===== Pessoa: pele, olhos, sobrancelhas, cabelo e roupa de gente para os GLB do gerador de pessoas =====
   Extraído do motor da maquete-3d (motor.js, "pessoa em GLB") para servir ao jogo e à maquete com o mesmo código.
   window.PESSOA.realcar(root, cores, opc) — troca os materiais lisos do GLB pelos materiais físicos do motor:
     pele (luz que atravessa na borda da sombra, lábios, bochechas, nariz, olheira, poros de perto, sobrancelha pintada),
     olhos (íris desenhada, córnea que reflete o céu, pálpebra e cílios), cabelo (conchas e raiz na pele), tecido e tênis.
     opc vem dos extras do GLB: {esc, cab, sob, palp, palpC, cilios, barba, pele, raiz, olhoV} e opc.ambiente (textura do céu para a
     córnea refletir); opc.roupa = false mantém a roupa
     e os tênis do GLB (personagem com cores próprias, como os personagens do gerador).
   Chame ANTES de escalar a raiz (as regiões do rosto são medidas no quadro de 1,75 m do gerador). */
(function(){
'use strict';
const THREE = window.THREE; if(!THREE) return;
let envTex = null;                                                                         /* reflexo do céu nos olhos: opc.ambiente (no motor, o envCeu) */
function canvasTex(draw, w, h){
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const PRNG = sd => () => (sd = (sd*16807) % 2147483647)/2147483647;
/* ---------- pessoa 3D (escala e modo 3ª pessoa) ----------
   Figura própria de 1,75 m, pés em y = 0, olhando para +z; articulações em quadril, joelho, ombro e cotovelo.
   Fica fora da colisão, da seleção e das medições (userData.noPick). */
/* ---------- pessoa em GLB: pele, olhos (e roupa/cabelo, ver abaixo) ----------
   Os materiais do GLB vêm lisos (cor chapada). Aqui viram materiais físicos com o que faz parecer gente:
   pele — luz que atravessa na borda da sombra (difuso "embrulhado", mais no vermelho), cor por região (lábios, bochechas,
   nariz, orelhas, mãos, sombra da barba, olheira), manchas finas, poros (só de perto) e brilho maior na zona T; olhos —
   íris desenhada (fibras, anel escuro, coroa clara) e córnea com verniz que reflete o céu. Sobrancelhas pintadas na pele
   (forma masculina sobre o rebordo da órbita, pelos inclinados como crescem, fios só de perto), cor da faixa 'sobrancelha'. As regiões são medidas na pose
   de repouso da malha (atributo position, antes do esqueleto): a textura acompanha o corpo quando ele anda. */
const PELE_GLSL = `
float pHash(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x + p.y + p.z)); }
float pRuido(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.0 - 2.0*f);
  return mix(mix(mix(pHash(i), pHash(i + vec3(1,0,0)), f.x), mix(pHash(i + vec3(0,1,0)), pHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(pHash(i + vec3(0,0,1)), pHash(i + vec3(1,0,1)), f.x), mix(pHash(i + vec3(0,1,1)), pHash(i + vec3(1,1,1)), f.x), f.y), f.z); }
float pElip(vec3 p, vec3 c, vec3 r){ return 1.0 - smoothstep(0.35, 1.0, length((p - c)/r)); }
/* fios de sobrancelha num grupo de direção 'ang': fileiras a cada 0,34 mm (duas camadas defasadas), fios de 5–9 mm (×L) com
   começo sorteado por fileira; devolve (cobertura dos fios, mecha riscada no sentido dos pelos) */
vec2 sbFios(vec2 q, float ang, float sd, float L){ vec2 d = vec2(cos(ang), sin(ang)); float al = dot(q, d), at = dot(q, vec2(-d.y, d.x)), fio = 0.0;
  for(int k = 0; k < 2; k++){ float fk = float(k), f = at/0.00034 + 0.5*fk, id = floor(f), r = pHash(vec3(id, sd + 4.4*fk, 1.3));
    float g = fract(al/((0.005 + 0.004*r)*L) + pHash(vec3(id, sd + 2.1 + 4.4*fk, 9.1)));
    fio = max(fio, (1.0 - 0.2*fk)*(1.0 - smoothstep(0.14, 0.34, abs(fract(f) - 0.5)))*smoothstep(0.0, 0.2, g)*(1.0 - smoothstep(0.55, 1.0, g))); }
  return vec2(fio, pRuido(vec3(at*1400.0, al*150.0, sd))); }
/* mechas da sobrancelha (distância de retrato, pixel de ~0,5 mm: o fio de 0,1 mm não aparece, mas a sobrancelha não é mancha):
   tufos de ~1,1 mm de largura no sentido dos pelos, de 6–11 mm, com começo e força sorteados por fileira */
float sbMecha(vec2 q, float ang, float sd){ vec2 d = vec2(cos(ang), sin(ang)); float al = dot(q, d), at = dot(q, vec2(-d.y, d.x));
  float f = at/0.0011, id = floor(f), r = pHash(vec3(id, sd, 2.7)), g = fract(al/(0.006 + 0.005*r) + pHash(vec3(id, sd + 3.1, 5.2)));
  return (1.0 - smoothstep(0.2, 0.5, abs(fract(f) - 0.5)))*smoothstep(0.0, 0.22, g)*(1.0 - smoothstep(0.6, 1.0, g))*(0.55 + 0.45*r); }`;
/* sobrancelha de fios desenhados (extras 'sob_fios'): a forma é a mesma das mechas (uSobP/uSobQ/uSobR); cada fio nasce
   dentro dela, com a direção do pelo naquele ponto (espinha de peixe: cabeça em pé, de baixo subindo, de cima deitando,
   cauda caindo), e vai de 4 a 7 mm, afinando na ponta e curvando um pouco. Os fios ficam em 4 grupos de direção fixa com
   fileiras retas (células compridas no sentido do fio); cada fio só existe no grupo mais perto da direção do ponto onde
   nasce (sorteio pelo peso), então não há costura entre grupos. Cobertura com filtro de caixa do tamanho do pixel. */
const SOB_FIOS_GLSL = `
vec3 sbForma(float ax, float y, float a){ float sbU = (ax - 0.0125 - uSobR.x)/(0.047*uSobQ.w), sbS = clamp(sbU, 0.0, 1.0), pk = uSobQ.x;
  float sbB = 1.6428 + uSobP.z + (0.0036 + uSobP.y)*sin(1.5708*min(sbS/pk, 1.0)) - (0.0042 + uSobP.y*0.8)*uSobQ.y*smoothstep(pk, 1.0, sbS) + uSobQ.z*0.01*sbS;
  float sbH = (0.0092 - 0.0016*smoothstep(0.15, 0.6, sbS) - 0.0054*uSobR.y*smoothstep(0.55, 1.0, sbS))*uSobP.x, sbV = (y - sbB)/sbH;
  float m = smoothstep(-0.08 - a, 0.10, sbV)*(1.0 - smoothstep(0.80, 1.0 + a, sbV))*smoothstep(-0.10, 0.10, sbU)*(1.0 - smoothstep(0.86, 1.02, sbU));
  return vec3(m, sbU, clamp(sbV, 0.0, 1.0)); }
float sbAng(float u, float v){ float a = mix(mix(0.50, -0.06, smoothstep(0.30, 0.80, v)), -0.36, smoothstep(0.62, 0.98, u)); return mix(1.25, a, smoothstep(0.02, 0.26, u)); }
float sbCaixa(float d, float w, float e){ return max(0.0, min(d + 0.5*e, 0.5*w) - max(d - 0.5*e, -0.5*w))/e; }
vec2 sbFio(vec2 q, float ag, float g, float e){                      /* grupo de direção ag: (cobertura acumulada, tom médio) */
  const float WC = 0.00006, LC = 0.0034; vec2 d = vec2(cos(ag), sin(ag)), n = vec2(-d.y, d.x);
  float al = dot(q, d), at = dot(q, n), ci = floor(at/WC), cj = floor(al/LC), um = 1.0, tom = 0.0, pt = 0.0;
  for(int dj = -2; dj <= 0; dj++) for(int di = -1; di <= 1; di++){
    vec2 c = vec2(ci + float(di), cj + float(dj)); float h1 = pHash(vec3(c, g)), h2 = pHash(vec3(c, g + 17.3)), h3 = pHash(vec3(c.yx, g + 5.1));
    float alr = (c.y + h1)*LC, atr = (c.x + 0.15 + 0.7*h2)*WC; vec2 r = d*alr + n*atr;
    vec3 f = sbForma(r.x + 0.0125, r.y + 1.6475 + uSobP.z, 0.0); float ar = sbAng(f.y, f.z);
    float wg = clamp(1.0 - abs(ar - ag)/0.42, 0.0, 1.0);                                    /* peso do grupo para a direção onde o fio nasce */
    if(!(f.x > 0.05) || h3 > smoothstep(0.15, 0.85, f.x)*wg*0.95*uSobP.w) continue;     /* (o hash pode dar 0 exato: fio solto fora da sobrancelha) */
    float h4 = pHash(vec3(c, g + 31.7)), h5 = pHash(vec3(c, g + 47.9)), L = (0.0042 + 0.003*h4)*mix(0.75, 1.0, smoothstep(0.0, 0.3, f.y));
    float s = (al - alr)/L; if(s < 0.0 || s > 1.0) continue;
    float off = L*((h5 - 0.5)*0.16*s + (-0.05 + 0.1*h2)*s*s);                             /* inclinação e curva próprias */
    float w = 0.00012*(1.0 - 0.5*s), cv = sbCaixa(at - atr - off, w, e)*smoothstep(0.0, 0.06, s)*(1.0 - smoothstep(0.80, 1.0, s));
    cv *= 0.75 + 0.25*h4; um *= 1.0 - cv; tom += cv*(0.65 + 0.6*h5)*(0.85 + 0.3*s); pt += cv; }   /* raiz mais escura */
  return vec2(1.0 - um, pt > 0.0 ? tom/pt : 1.0); }`;
/* opc (extras do GLB): esc = escala da raiz (o pixel vira unidade da malha), cab = [z0, z1, S, zc] da cabeça aumentada da
   criança (as regiões do rosto são medidas no quadro do adulto: desfaz a conta), sob = [grossura, arco a mais, sobe, densidade]
   da sobrancelha, barba = 0 tira a sombra da barba */
/* sombra do sol na pele: o mapa de sombra tem texel de 1–2 mm e, de raspão no pescoço, o contorno da mandíbula virava riscos
   escuros (serrilhado esticado). Na pele a sombra é a média de 5 amostras em ~2 texels (a pele espalha a luz: penumbra macia)
   e some onde a luz chega de raspão (pTerm: lá a sombra da própria malha é o "terminador" serrilhado). */
const luzPele = THREE.ShaderChunk.lights_fragment_begin.replace(/getShadow\( directionalShadowMap\[ i \], ([^;]*?), vDirectionalShadowCoord\[ i \] \)/g, (t, a) => {
  const S = 'directionalLightShadow.shadowMapSize', C = 'vDirectionalShadowCoord[ i ]', g = c => `getShadow( directionalShadowMap[ i ], ${a}, ${c} )`;
  return 'pTerm( geometryNormal, directLight.direction, 0.2*( ' + g(C) + [[1.9, 0.7], [-0.7, 1.9], [-1.9, -0.7], [0.7, -1.9]].map(([x, y]) => ' + ' + g(`${C} + vec4( vec2( ${x.toFixed(1)}, ${y.toFixed(1)} )/${S}, 0.0, 0.0 )`)).join('') + ' ) )'; });
/* lábios desenhados (opc.labios: só quem tem 'labios' em ROSTO_FORTE no avatar.js; o perfil de referência, se configurado). O contorno do vermelhão é uma curva
   no espaço do repouso da própria pessoa (atributo _lb, a posição de repouso depois da modelaLabios: acompanha a pele quando a boca
   mexe), avaliada no pixel, então a borda fica nítida sem depender do tamanho dos triângulos (~2–3 mm na boca). (No _ref, a cabeça
   de referência, a borda ondulava: da referência para a referência o lábio anda de 1 a 3 mm de um vértice para o outro, e a curva quebrava
   em cada vértice.) As curvas seguem a crista, o estômio e a dobra de baixo da malha:
   - de cima: o arco do cupido (o V macio no meio, em yArco, e os dois picos em ±xPico, yPico) descendo até o canto (xc, yc);
   - de baixo: do canto ao meio (yBaixo), cheio no meio (1 - t^a)^b; o estômio vai de ys no meio a yc no canto (t^e).
   Dentro: o rosado natural da arte (o de cima um tom mais escuro), mais fundo junto ao estômio; forma pela luz: o de cima com a
   metade de cima mais clara (vira para a luz) e a de baixo entrando; o de baixo mais claro no meio, mais escuro para os cantos e
   para a borda de baixo, com um brilho macio pequeno no meio. Fora da borda de cima, o rolinho branco (uma crista fina que pega
   luz); a linha escura do estômio, a sombra macia do canto (o modíolo), a sombra sob o lábio e no sulco do queixo; as colunas do
   filtro (que descem até os picos) e o sulco entre elas; bem de perto, as linhas finas do lábio. Os números vêm em LB (m, no
   repouso da pessoa), ver ROSTO_FORTE.labios */
const LABIOS_GLSL = `
uniform vec4 uLb0, uLb1, uLb2, uLb3, uLb4, uLb5, uLb6, uLb7; uniform float uLbS; varying vec3 vLB;
float lbCima(float x){ x = abs(x); float xc = uLb0.x, xp = uLb0.w, e = uLb6.z;
  if(x < xp){ float t = (sqrt(x*x + e*e) - e)/(sqrt(xp*xp + e*e) - e); return uLb1.x + (uLb1.y - uLb1.x)*(1.0 - (1.0 - t)*(1.0 - t)); }
  float u = clamp((x - xp)/(xc - xp), 0.0, 1.0); return uLb0.y + (uLb1.y - uLb0.y)*pow(max(cos(u*1.5707963), 0.0), uLb1.z); }
float lbBaixo(float x){ float t = clamp(abs(x)/uLb0.x, 0.0, 1.0); return uLb0.y - (uLb0.y - uLb1.w)*pow(max(1.0 - pow(t, uLb2.x), 0.0), uLb6.x); }
float lbEst(float x){ float t = clamp(abs(x)/uLb0.x, 0.0, 1.0); return uLb0.z + (uLb0.y - uLb0.z)*pow(t, uLb5.w); }
vec4 lbDist(vec2 p){ const float e = 0.00015; float yu = lbCima(p.x), yl = lbBaixo(p.x);   /* distância com sinal à borda (m): + dentro do vermelhão */
  float su = (lbCima(p.x + e) - lbCima(p.x - e))/(2.0*e), sl = (lbBaixo(p.x + e) - lbBaixo(p.x - e))/(2.0*e);
  return vec4((yu - p.y)/sqrt(1.0 + su*su), (p.y - yl)/sqrt(1.0 + sl*sl), yu, yl); }
float lbFiltro(vec3 p, float yu){ float ax = abs(p.x), fy = smoothstep(yu + 0.0004, yu + 0.0040, p.y)*(1.0 - smoothstep(uLb1.y + 0.008, uLb1.y + 0.013, p.y)), fu = clamp((p.y - yu)/0.012, 0.0, 1.0);
  float fx = mix(uLb0.w, uLb0.w*0.6, fu);                                                                          /* as colunas saem dos picos e se aproximam subindo para o nariz */
  return fy*(exp(-pow((ax - fx)/0.0017, 2.0)) - 0.6*exp(-pow(p.x/0.0022, 2.0))); }`;
function labiosNoShader(fs){ const troca = (de, para) => { if(!fs.includes(de)) { console.warn('lábios: trecho do shader não achado', de.slice(0, 60)); return; } fs = fs.replace(de, para); };
  troca('uniform float uBarba,', LABIOS_GLSL + '\nuniform float uBarba,');
  /* a cor antiga (elipses largas, sem borda) sai; entra o contorno desenhado */
  troca('pc = mix(pc, pc*vec3(0.86, 0.54, 0.54), lab*0.8);', `float lbEsS = 0.0, lbV = 0.0, lbB = 0.0, lbG = 0.0, lbDU = -1.0, lbDL = -1.0, lbEs = 0.0, lbYU = 0.0; vec3 lP = vLB;
  float lbWc = (1.0 - smoothstep(uLb2.y - 0.004, uLb2.y - 0.001, lP.z))*(1.0 - smoothstep(uLb0.x - 0.002, uLb0.x + 0.004, abs(lP.x)))*(1.0 - smoothstep(0.010, 0.016, abs(lP.y - uLb0.z)));
  lbWc = max(lbWc, smoothstep(0.02, 0.2, vBoca)*(1.0 - smoothstep(uLb2.y - 0.003, uLb2.y - 0.0005, lP.z)));
  lbWc *= uLb2.w; pc = mix(pc, vec3(0.20, 0.065, 0.07), 0.85*lbWc);                                              /* a pele de dentro da boca (atrás do zMin: no meio do rosto, ou onde o _boca já viu a fresta) que aparecia clara no canto: escura e fosca como a mucosa na sombra */
  if(abs(lP.x) < uLb0.x + 0.008 && lP.z > uLb2.y && abs(lP.y - uLb0.y) < 0.03){
    vec4 dd = lbDist(lP.xy); lbDU = dd.x; lbDL = dd.y; lbYU = dd.z; float ax = abs(lP.x), xc = uLb0.x, ponta = smoothstep(xc - 0.006, xc, ax);
    lbEs = lbEst(lP.x); lbB = 1.0 - smoothstep(-0.0004, 0.0004, lP.y - lbEs);                                     /* lbB: 1 no lábio de baixo */
    float w = mix(uLb2.z, uLb6.y, lbB) + pTam*0.7 + 0.0012*ponta, d = min(min(dd.x, dd.y), xc - ax);              /* a borda de baixo, macia; no canto, mais macia ainda */
    lbV = smoothstep(-w, w, d)*(1.0 - 0.4*ponta);                                                                  /* os dois lábios afinam e somem no canto, sem ponta dura */
    float su = clamp((lP.y - lbEs)/max(dd.z - lbEs, 0.001), 0.0, 1.0), sl = clamp((lbEs - lP.y)/max(lbEs - dd.w, 0.001), 0.0, 1.0);
    vec3 t = mix(vec3(uLb5.x, uLb5.y, uLb5.z), uLb7.xyz, lbB);   /* o rosado da arte: lábio ÷ pele ~ (0,93, 0,68, 0,77) (uLb7: corBaixo, de cada uma); de cima um tom mais escuro */
    t = mix(t, vec3(0.70, 0.45, 0.52), (1.0 - smoothstep(0.0008, 0.0030, abs(lP.y - lbEs)))*0.45);                  /* mais fundo junto ao estômio */
    t *= mix(0.94 + 0.10*smoothstep(0.3, 0.85, su), 1.0, lbB);                                                     /* o de cima: a metade de cima vira para a luz */
    t *= 1.0 + lbB*(0.07*exp(-pow(lP.x/0.009, 2.0))*exp(-pow((sl - 0.4)/0.3, 2.0)) - 0.10*smoothstep(0.45, 0.95, ax/xc) - 0.09*smoothstep(0.6, 1.0, sl));   /* o de baixo: claro no meio, mais escuro para os cantos e para baixo */
    lbEsS = uLbS*lbB*exp(-pow(lP.x/0.011, 2.0))*(1.0 - smoothstep(0.6, 1.0, sl));
    t = mix(t, vec3(1.0), 0.2*lbEsS);                                                                                /* no sorriso aberto (uLbS) o meio do de baixo estica: menos sangue, mais pálido */
    pc = mix(pc, pc*t, lbV*uLb2.w);
    lbG = lbB*exp(-pow(lP.x/0.0075, 2.0))*exp(-pow((sl - 0.33)/0.17, 2.0));                                        /* brilho macio e pequeno no meio do de baixo */
    float cimaW = smoothstep(-0.0004, 0.0004, lP.y - lbEs), fo = max(-dd.x, 0.0), foL = max(-dd.y, 0.0);
    float rolo = exp(-pow((fo - 0.00015)/0.0002, 2.0))*(1.0 - lbV)*cimaW*(1.0 - smoothstep(xc - 0.007, xc - 0.002, ax));
    float roloL = exp(-pow((foL - 0.0003)/0.0004, 2.0))*(1.0 - lbV)*(1.0 - cimaW)*(1.0 - smoothstep(xc - 0.009, xc - 0.003, ax));
    pc *= 1.0 + uLb3.x*(rolo + 0.35*roloL);                                                                          /* rolinho branco: uma linha fina e clara logo fora da borda */
    float fl = lbFiltro(lP, dd.z); pc *= 1.0 + uLb6.w*(0.025*max(fl, 0.0) + 0.05*min(fl, 0.0));                     /* colunas do filtro um pouco claras, o sulco um pouco escuro */
    float ln = (1.0 - smoothstep(0.0002, 0.0006 + pTam, abs(lP.y - lbEs)))*(1.0 - smoothstep(xc - 0.007, xc - 0.0005, ax));
    pc = mix(pc, pc*vec3(0.45, 0.30, 0.31), ln*uLb3.y);                                                             /* estômio: a linha escura onde os lábios se encostam (some antes do canto) */
    vec2 cq = vec2((ax - xc + 0.0006)/0.0040, (lP.y - uLb0.y)/0.0022);
    pc *= 1.0 - uLb3.z*exp(-dot(cq, cq));                                                                            /* canto: sombra macia e alongada (o modíolo), sem entalhe */
    float fc = (1.0 - smoothstep(0.0003, 0.0014, abs(lP.y - lbEs)))*smoothstep(xc - 0.008, xc - 0.003, ax)*(1.0 - smoothstep(xc + 0.0005, xc + 0.0025, ax));
    pc *= 1.0 - 2.5*uLb3.z*fc;                                                                                       /* a fresta junto do canto: sombra macia, não a pele clara de dentro */
    float yl = dd.w, sob = exp(-pow((yl - lP.y - 0.0009)/0.0011, 2.0))*(1.0 - smoothstep(xc*0.5, xc*0.9, ax))*smoothstep(0.0, 0.0004, yl - lP.y);
    float me = exp(-pow((yl - lP.y - 0.0045)/0.0032, 2.0))*exp(-pow(lP.x/0.012, 2.0));
    pc *= 1.0 - uLb3.w*(0.7*sob + me); }                                                                             /* sombra sob o lábio de baixo e no sulco do queixo */`);
  troca('pc = mix(pc, vec3(0.20, 0.065, 0.07), vBoca);', 'pc = mix(pc, vec3(0.20, 0.065, 0.07), vBoca); pc *= 1.0 - 0.8*uLbS*vBoca*smoothstep(0.4*uLb0.x, 0.85*uLb0.x, abs(vLB.x));');   /* no sorriso aberto (uLbS, o peso da sorriso_a): o lado de dentro dos lábios perto dos cantos fica na sombra (o corredor escuro do sorriso), não rosa aceso */
  troca('pc = mix(pc, pc*vec3(0.42, 0.26, 0.27), pElip(pP, vec3(0.0, 1.5507, 0.150), vec3(0.0285, 0.0013, 0.03))*0.6);', '');
  troca('pc = mix(pc, pc*vec3(0.90, 0.62, 0.62), clamp((lab*0.6 + lb2*0.5)*smoothstep(1.5385, 1.5435, pP.y), 0.0, 1.0)*uMaq);', '');
  troca('pc = mix(pc, pc*vec3(0.84, 0.56, 0.57), clamp(lbs*1.1, 0.0, 1.0)*uMaq);', '');
  troca('- 0.14*lab - 0.05*lab*uMaq', '- lbV*mix(uLb4.y, (0.06 + uLb4.x*lbG)*(1.0 - 0.4*lbEsS), lbB) + 0.6*lbWc');                               /* o de baixo um pouco mais liso, e o brilho só no meio */
  /* relevo da luz: a crista fina do rolinho branco, as colunas do filtro com o sulco no meio e as linhas do lábio */
  troca('normal = normalize(abs(fD)*normal - sign(fD)*(dH.x*R1 + dH.y*R2)); } }', `normal = normalize(abs(fD)*normal - sign(fD)*(dH.x*R1 + dH.y*R2)); } }
  if(lbDU > -0.5){ float am2 = (1.0 - smoothstep(0.0004, 0.0013, pTam))*uLb4.z;
    if(am2 > 0.0){ float cimaW = smoothstep(-0.0004, 0.0004, lP.y - lbEs), ax = abs(lP.x);
      float h = exp(-pow((lbDU + 0.0001)/0.00025, 2.0))*0.00008*cimaW*(1.0 - smoothstep(uLb0.x - 0.007, uLb0.x - 0.002, ax))
              + exp(-pow((lbDL + 0.0003)/0.0006, 2.0))*0.00006*(1.0 - cimaW)*(1.0 - smoothstep(uLb0.x - 0.009, uLb0.x - 0.003, ax));
      h += 0.0005*uLb6.w*lbFiltro(lP, lbYU);
      float am3 = 1.0 - smoothstep(0.00012, 0.0004, pTam);
      if(am3 > 0.0) h += lbV*uLb4.w*am3*0.000012*(pRuido(vec3(lP.x*2600.0, lP.y*160.0, 3.0)) - 0.5)*(1.0 - smoothstep(0.0, 0.0012, -min(lbDU, lbDL) + 0.0012));
      vec3 sX = dFdx(-vViewPosition), sY = dFdy(-vViewPosition), R1 = cross(sY, normal), R2 = cross(normal, sX); float fD = dot(sX, R1);
      vec2 dH = vec2(dFdx(h), dFdy(h))*am2; normal = normalize(abs(fD)*normal - sign(fD)*(dH.x*R1 + dH.y*R2)); } }`);
  return fs; }
function pelePessoa(m0, corDada, opc = {}){
  if(!corDada) m0.color.set(opc.pele || 0xC49A80);                                           /* tom padrão (homem: menos alaranjado que o do GLB) */
  const m = new THREE.MeshPhysicalMaterial({name:m0.name, color:m0.color.clone(), roughness:0.5, metalness:0, sheen:0.18, sheenRoughness:0.6,
    sheenColor:new THREE.Color(0.5, 0.42, 0.4), specularIntensity:0.5});
  if(opc.labios) m.userData.uLbS = { value:0 };                                                   /* o peso do sorriso aberto (avatar.js põe a cada quadro): o corredor escuro dos cantos */
  const lin = 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseContribution ) * ( 1.0 - F );';
  m.onBeforeCompile = sh => {
    const temCab = !!(sh.vertexShader && m.userData.cabelo), temRef = !!m.userData.ref;   /* _ref (GLB com anatomia do MakeHuman): onde o vértice ficava na cabeça em que as regiões do rosto foram ajustadas */
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPB; varying float vCab;' + (temCab ? ' attribute float aCabelo;' : '') + (temRef ? ' attribute vec3 _ref;' : '') + (m.userData.ao ? ' attribute float _ao;' : '') + (m.userData.palp ? ' attribute vec3 _palp;' : '') + ' varying float vAoP; varying vec2 vPalp; varying float vBoca;' + (m.userData.boca ? ' attribute float _boca;' : ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPB = ' + (temRef ? '_ref' : 'position') + '; vCab = ' + (temCab ? 'aCabelo' : '0.0') + '; vAoP = ' + (m.userData.ao ? '_ao' : '1.0') + '; vPalp = ' + (m.userData.palp ? '_palp.xy' : 'vec2(40.0)') + '; vBoca = ' + (m.userData.boca ? '_boca' : '0.0') + ';');
    let ch = THREE.ShaderChunk.lights_physical_pars_fragment;
    if(ch.includes(lin)) ch = ch.replace(lin, `{ float nl0 = dot( geometryNormal, directLight.direction ); vec3 W = vec3(0.42, 0.18, 0.12);   /* luz que atravessa: o vermelho contorna a borda da sombra */
      vec3 wr = saturate( ( vec3( nl0 ) + W ) / ( 1.0 + W ) ); reflectedLight.directDiffuse += wr * directLight.color * BRDF_Lambert( material.diffuseContribution ) * ( 1.0 - F ); }`);
    sh.uniforms.uSob = {value:m.userData.corSob || new THREE.Color(0x33241A)};
    const cb = opc.cab || [0, 0, 1, 0], sb = opc.sob || [1, 0, 0, 1];
    sh.uniforms.uCabP = {value:new THREE.Vector4(cb[0], cb[1], cb[2], cb[3])}; sh.uniforms.uSobP = {value:new THREE.Vector4(sb[0], sb[1], sb[2], sb[3])};
    const sq = opc.sobQ || [];                                                                     /* forma da sobrancelha: pico do arco, queda da cauda, inclinação, comprimento, início, afinamento */
    sh.uniforms.uSobQ = {value:new THREE.Vector4(sq[0] ?? 0.68, sq[1] ?? 1, sq[2] ?? 0, sq[3] ?? 1)}; sh.uniforms.uSobR = {value:new THREE.Vector4(sq[4] ?? 0, sq[5] ?? 1, 0, 0)};
    sh.uniforms.uBarba = {value:opc.barba == null ? 1 : opc.barba}; sh.uniforms.uEsc = {value:opc.esc || 1}; sh.uniforms.uMaq = {value:opc.maq || 0}; sh.uniforms.uSarda = {value:opc.sardas || 0}; sh.uniforms.uRubor = {value:opc.rubor || 0}; sh.uniforms.uSobFios = {value:opc.sobFios || 0}; sh.uniforms.uRelevo = {value:opc.relevo || 0}; sh.uniforms.uIdade = {value:opc.idade || 0}; sh.uniforms.uOlhoV = {value:opc.olhoV || 0};
    const nr = opc.narinas || [];                                                                  /* narinas pintadas do relevo: força, largura, altura, tom (0 = castanho, 1 = sombra neutra); o padrão é o de sempre */
    sh.uniforms.uNar = {value:new THREE.Vector4(nr[0] ?? 0.75, nr[1] ?? 1, nr[2] ?? 1, nr[3] ?? 0)};
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPB; varying float vCab; varying float vAoP; varying vec2 vPalp; varying float vBoca; uniform vec3 uSob; uniform vec4 uCabP, uSobP, uSobQ, uSobR; uniform float uBarba, uEsc, uMaq, uSarda, uRubor, uSobFios, uRelevo, uIdade, uOlhoV; uniform vec4 uNar;\nfloat pTerm(vec3 n, vec3 l, float s){ return mix(1.0, s, smoothstep(0.0, 0.3, dot(n, l))); }\nfloat pSeg(vec2 p, vec2 a, vec2 b, float w){ vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba)/dot(ba, ba), 0.0, 1.0); return 1.0 - smoothstep(w*0.3, w, length(pa - ba*h)); }' + PELE_GLSL + SOB_FIOS_GLSL)
      .replace('#include <lights_physical_pars_fragment>', ch)
      .replace('#include <lights_fragment_begin>', luzPele)
      .replace('#include <color_fragment>', `#include <color_fragment>
  vec3 pP = vPB, pVq = vViewPosition; float pS = 1.0;
  if(uCabP.z != 1.0){ float y0 = pP.y <= uCabP.y ? pP.y : uCabP.y + (pP.y - uCabP.y)/uCabP.z;     /* cabeça de criança: volta ao quadro do adulto */
    pS = 1.0 + (uCabP.z - 1.0)*smoothstep(uCabP.x, uCabP.y, y0); pP = vec3(pP.x/pS, y0, uCabP.w + (pP.z - uCabP.w)/pS); }
  vec3 pA = vec3(abs(pP.x), pP.yz);
  float pTam = length(vec2(fwidth(pVq.x/pVq.z), fwidth(pVq.y/pVq.z)))*length(pVq)/max(0.3, abs(dot(normalize(vNormal), normalize(pVq))))/(uEsc*pS);   /* pixel na pele, em unidades da malha (contínuo entre triângulos) */
  float lab = pElip(pP, vec3(0.0, 1.5505, 0.157), vec3(0.029, 0.0125, 0.022));
  float boc = pElip(pA, vec3(0.047, 1.574, 0.128), vec3(0.032, 0.026, 0.045)), nar = pElip(pP, vec3(0.0, 1.58, 0.168), vec3(0.018, 0.02, 0.022));
  float ore = pElip(pA, vec3(0.084, 1.616, 0.054), vec3(0.022, 0.06, 0.045)), mao = smoothstep(0.97, 0.90, pP.y)*smoothstep(0.60, 0.66, pP.y)*step(0.12, abs(pP.x));   /* mãos (perna de bermuda fica de fora) */
  float bar = smoothstep(1.565, 1.545, pP.y)*smoothstep(1.47, 1.5, pP.y)*smoothstep(0.06, 0.1, pP.z)*(1.0 - lab);
  bar *= (1.0 - pElip(pP, vec3(0.0, 1.5, 0.13), vec3(0.06, 0.02, 0.06))*0.3)*uBarba;
  float olh = pElip(pA, vec3(0.034, 1.607, 0.14), vec3(0.02, 0.008, 0.02)), pal = pElip(pA, vec3(0.033, 1.636, 0.139), vec3(0.016, 0.003, 0.015));
  float cil = pElip(pA, vec3(0.0325, 1.6295, 0.143), vec3(0.0145, 0.0022, 0.012)), cilI = pElip(pA, vec3(0.033, 1.6168, 0.141), vec3(0.012, 0.0014, 0.012));   /* linha dos cílios */
  vec3 pc = diffuseColor.rgb;
  pc *= mix(vec3(1.0), vec3(1.06, 0.84, 0.82), clamp(boc*0.55 + nar*0.5 + ore*0.55 + mao*0.35, 0.0, 1.0));   /* sangue perto da pele */
  pc = mix(pc, pc*vec3(0.86, 0.54, 0.54), lab*0.8);                                                          /* lábios (tom discreto: forte, somado ao volume, dava boca beiçuda) */
  pc = mix(pc, pc*vec3(0.42, 0.26, 0.27), pElip(pP, vec3(0.0, 1.5507, 0.150), vec3(0.0285, 0.0013, 0.03))*0.6);        /* risca da boca: os lábios fechados não têm vão para a sombra de contato pegar */
  pc = mix(pc, pc*vec3(0.78, 0.78, 0.84), bar*0.38);                                                         /* sombra da barba */
  pc *= 1.0 - olh*0.12 - pal*0.12;                                                                           /* olheira e dobra da pálpebra */
  pc *= 1.0 - 0.34*pElip(pA, vec3(0.0328, 1.6338, 0.141), vec3(0.0150, 0.0010, 0.013));                      /* vinco da pálpebra de cima: risca fina ~4 mm acima dos cílios (sem ele o olho parece recortado na pele) */
  if(uOlhoV > 0.0 && vPalp.x + vPalp.y < 79.0){                                                            /* olho vivo (extras 'olho_vivo'): pálpebras com volume, pela distância às margens (atributo _palp, graus sobre o globo) */
    float pa = vPalp.x, pb = vPalp.y;
    float tampa = smoothstep(1.0, 3.5, pa)*(1.0 - smoothstep(6.0, 10.0, pa)), vinco = smoothstep(8.5, 12.0, pa)*(1.0 - smoothstep(14.0, 20.0, pa));   /* de cima: a parte que se move clareia; sombra macia sob a dobra */
    float rolo = smoothstep(0.6, 2.0, pb)*(1.0 - smoothstep(3.5, 6.5, pb)), sobR = smoothstep(5.0, 8.0, pb)*(1.0 - smoothstep(10.0, 15.0, pb));   /* de baixo: rolinho claro junto aos cílios, sombra macia embaixo dele */
    pc *= 1.0 + (0.08*rolo - 0.07*sobR + 0.06*tampa - 0.12*vinco)*uOlhoV; }
  pc = mix(pc, vec3(0.012, 0.008, 0.006), clamp(cil*0.85 + cilI*0.35, 0.0, 0.9));                            /* cílios: contorno escuro do olho */
  if(uMaq > 0.0){                                                                                            /* maquiagem leve (extras 'maquiagem'): lábio rosado com borda, blush, delineado com asinha, sombra quente na pálpebra */
    float lb2 = pElip(pP, vec3(0.0, 1.5505, 0.157), vec3(0.025, 0.0105, 0.022)), bl = pElip(pA, vec3(0.047, 1.592, 0.128), vec3(0.019, 0.011, 0.03));
    float lbs = (1.0 - smoothstep(0.45, 1.0, length(vec2(pP.x/0.023, (pP.y - 1.5566 - 0.0007*smoothstep(0.0, 0.0045, abs(pP.x))*(1.0 - smoothstep(0.006, 0.02, abs(pP.x))))/0.0052))))*smoothstep(0.13, 0.15, pP.z);   /* lábio de cima: faixa com o arco do cupido */
    pc = mix(pc, pc*vec3(0.90, 0.62, 0.62), clamp((lab*0.6 + lb2*0.5)*smoothstep(1.5385, 1.5435, pP.y), 0.0, 1.0)*uMaq);   /* a cor para na borda de baixo do lábio */   /* rosado queimado, não coral */
    pc = mix(pc, pc*vec3(0.84, 0.56, 0.57), clamp(lbs*1.1, 0.0, 1.0)*uMaq);                                  /* lábio de cima um tom mais escuro (como no natural: recebe menos luz) */
    pc = mix(pc, pc*vec3(1.02, 0.88, 0.87), bl*0.38*uMaq);
    vec2 aq = vec2(pA.x - 0.0462, pP.y - 1.6308 - 0.35*(pA.x - 0.0462));                                       /* asinha: sobe para fora a partir do canto do olho */
    float asa = (1.0 - smoothstep(0.35, 1.0, length(aq/vec2(0.0062, 0.0011))))*smoothstep(0.040, 0.0435, pA.x)*smoothstep(0.10, 0.12, pP.z);
    pc = mix(pc, vec3(0.025, 0.016, 0.014), clamp(cil*0.25 + asa*0.0, 0.0, 0.85)*uMaq);                     /* (a asinha virou malha presa à pálpebra: cilios.py/delineado) */
    pc = mix(pc, pc*vec3(0.86, 0.70, 0.66), pal*0.55*uMaq); }
  if(uRubor > 0.0){                                                                                          /* rubor natural (extras 'rubor'): pele clara deixa ver o sangue — maçãs, ponta e asas do nariz, orelhas e
       queixo mais quentes, em manchas largas e irregulares; olheira suave (arco frio e um pouco mais escuro sob o olho) */
    float rMot = 0.7 + 0.6*pRuido(pP*55.0 + 3.1);
    float rMa = (pElip(pA, vec3(0.044, 1.586, 0.126), vec3(0.040, 0.030, 0.06))*0.75 + 0.25*pElip(pA, vec3(0.020, 1.594, 0.15), vec3(0.03, 0.012, 0.05)))*rMot;   /* maçãs, passando de leve pelo dorso do nariz */
    float rNa = pElip(pP, vec3(0.0, 1.584, 0.172), vec3(0.012, 0.012, 0.02)) + 0.8*pElip(pA, vec3(0.012, 1.580, 0.158), vec3(0.008, 0.009, 0.02));
    float rQx = pElip(pP, vec3(0.0, 1.512, 0.14), vec3(0.018, 0.012, 0.04));
    float rFa = pElip(pA, vec3(0.03, 1.59, 0.12), vec3(0.06, 0.06, 0.08))*smoothstep(0.35, 0.8, pRuido(pP*30.0 + 9.0));   /* manchas largas de tom no rosto todo */
    float rr = clamp(rMa*0.85 + rNa*0.85 + ore*1.0 + rQx*0.3 + rFa*0.25, 0.0, 1.0)*uRubor;
    pc *= mix(vec3(1.0), vec3(1.03, 0.82, 0.80), rr);
    float rOl = pElip(pA, vec3(0.034, 1.600, 0.142), vec3(0.019, 0.007, 0.03))*(1.0 - pElip(pA, vec3(0.034, 1.607, 0.142), vec3(0.016, 0.005, 0.03)));
    pc *= mix(vec3(1.0), vec3(0.92, 0.86, 0.90), clamp(rOl, 0.0, 1.0)*uRubor); }
  if(uSarda > 0.0){                                                                                          /* sardas (extras 'sardas'): pintas castanho-alaranjadas no dorso do nariz e nas maçãs (asa de borboleta),
       mais densas no meio e em grupos, de 3 tamanhos (~0,9 a 2,4 mm), redondas mas não perfeitas, umas mais fortes que outras.
       Filtradas pelo pixel: de perto, pintas nítidas; de longe, as menores somem primeiro e o que sobra é um salpicado leve */
    float sNz = pElip(pP, vec3(0.0, 1.600, 0.166), vec3(0.013, 0.024, 0.03));
    float sBo = pElip(pA, vec3(0.038, 1.591, 0.134), vec3(0.032, 0.019, 0.05));
    float sm = max(sNz*1.15, sBo)*smoothstep(0.095, 0.125, pP.z)*(1.0 - pElip(pA, vec3(0.033, 1.614, 0.142), vec3(0.020, 0.010, 0.03)))
             *(1.0 - pElip(pA, vec3(0.011, 1.5772, 0.158), vec3(0.008, 0.005, 0.02)));                     /* fora das pálpebras e das narinas */
    float sG = smoothstep(0.30, 0.75, pRuido(pP*130.0 + 7.0));                                               /* grupos */
    float sd = 0.0;
    for(int k = 0; k < 3; k++){
      float fk = float(k), fr = k == 0 ? 420.0 : (k == 1 ? 640.0 : 960.0);
      vec2 fq = pP.xy*fr + fk*17.0, fi = floor(fq), ff = fract(fq);
      vec2 h = fract(sin(vec2(dot(fi, vec2(127.1, 311.7)), dot(fi, vec2(269.5, 183.3))) + fk*3.7)*43758.5453);
      float h2 = fract(sin(dot(fi, vec2(41.3, 289.1)) + fk)*15731.743), h3 = fract(h2*91.7 + h.x*13.1);
      float pres = step(1.0 - sm*(0.20 + 0.55*sG)*(k == 0 ? 0.55 : 1.0), h.y);                              /* presença: mais no meio da área e nos grupos */
      vec2 dq = ff - (0.25 + 0.5*h); float ang = 6.2832*h3; dq = mat2(cos(ang), sin(ang), -sin(ang), cos(ang))*dq;
      float rr = (0.17 + 0.16*h2)*(1.0 + 0.18*(pRuido(vec3(fq*3.0, fk)) - 0.5)), dd = length(dq*vec2(1.0, 1.25));
      float e = pTam*fr;                                                                                     /* pixel em células */
      float cv = (1.0 - smoothstep(rr - 0.5*e - 0.03, rr + 0.5*e + 0.03, dd))*min(1.0, rr*rr*3.0/max(e*e, 1e-6));
      sd = max(sd, pres*cv*(0.55 + 0.45*h3)); }
    vec3 sCor = pc*vec3(0.76, 0.54, 0.40);
    pc = mix(pc, sCor, clamp(sd, 0.0, 1.0)*0.85*uSarda); }
  if(uRelevo > 0.0){                                                                                        /* relevo pintado (extras 'relevo'): a luz da maquete é quase toda ambiente e o rosto fica chapado —
       órbita funda, canto do olho junto ao nariz, lateral do nariz, sulco sob a maçã do rosto e o maxilar escurecem; dorso do nariz e maçã clareiam */
    float orb = pElip(pA, vec3(0.033, 1.639, 0.146), vec3(0.028, 0.013, 0.03)) + 0.6*pElip(pA, vec3(0.020, 1.628, 0.14), vec3(0.010, 0.016, 0.03));   /* pálpebra de cima até a dobra, e o canto de dentro */
    float cin = pElip(pA, vec3(0.017, 1.617, 0.13), vec3(0.008, 0.012, 0.04)), olh2 = pElip(pA, vec3(0.035, 1.604, 0.145), vec3(0.022, 0.008, 0.03));
    float lnz = pElip(pA, vec3(0.0135, 1.595, 0.15), vec3(0.006, 0.026, 0.03))*smoothstep(0.006, 0.011, pA.x);
    float sul = pElip(pA, vec3(0.060, 1.560, 0.10), vec3(0.020, 0.024, 0.05)), mxl = pElip(pA, vec3(0.062, 1.515, 0.06), vec3(0.022, 0.03, 0.07));
    float nas = pElip(pA, vec3(0.022, 1.565, 0.14), vec3(0.008, 0.016, 0.04)), nrn = pElip(pA, vec3(0.0110, 1.5772, 0.158), vec3(0.0052*uNar.y, 0.0026*uNar.z, 0.014));   /* narinas: vistas de frente, sombra escura */
    float dorso = pElip(pP, vec3(0.0, 1.600, 0.165), vec3(0.0045, 0.022, 0.03)), maca = pElip(pA, vec3(0.048, 1.590, 0.125), vec3(0.018, 0.010, 0.04));
    float esc = orb*0.75 + cin*0.6 + olh2*0.35 + lnz*0.45 + sul*0.35 + mxl*0.3 + nas*0.3;
    pc *= mix(vec3(1.0), vec3(0.58, 0.47, 0.46), clamp(esc*uRelevo, 0.0, 0.8));
    pc *= 1.0 + (dorso*0.10 + maca*0.06)*uRelevo; pc = mix(pc, pc*mix(vec3(0.42, 0.28, 0.27), vec3(0.62, 0.55, 0.54), uNar.w), nrn*uNar.x*uRelevo);
    pc = mix(pc, vec3(dot(pc, vec3(0.3, 0.55, 0.15))), 0.10*uRelevo); }                                     /* um pouco menos saturada */
  if(uIdade > 0.0){                                                                                         /* idade (extras 'idade'): rugas finas como sulcos escuros com borda clara em cima */
    float tst = smoothstep(0.10, 0.135, pP.z)*(1.0 - smoothstep(0.046, 0.062, pA.x));
    float rg = 0.0;
    for(int i = 0; i < 3; i++){ float yy = 1.682 + float(i)*0.0105 + 0.0025*sin(pA.x*90.0 + float(i)); rg += (1.0 - smoothstep(0.00035, 0.0011, abs(pP.y - yy)))*tst*(0.75 - 0.15*float(i)); }   /* testa */
    rg += pSeg(pP.xy, vec2(-0.006, 1.652), vec2(-0.003, 1.668), 0.0011)*0.6 + pSeg(pP.xy, vec2(0.006, 1.652), vec2(0.003, 1.668), 0.0011)*0.6;   /* entre as sobrancelhas */
    for(int i = 0; i < 3; i++){ float an = -0.5 + float(i)*0.45; vec2 a0 = vec2(0.054, 1.628); rg += pSeg(pA.xy, a0, a0 + vec2(cos(an), sin(an))*0.011, 0.0009)*smoothstep(0.09, 0.12, pP.z)*0.75; }   /* pés de galinha */
    float nl = pSeg(pA.xy, vec2(0.024, 1.579), vec2(0.031, 1.561), 0.0016) + pSeg(pA.xy, vec2(0.031, 1.561), vec2(0.033, 1.546), 0.0016);   /* sulco do nariz à boca */
    rg += clamp(nl, 0.0, 1.0)*smoothstep(0.12, 0.145, pP.z)*0.9;
    float bol = pElip(pA, vec3(0.034, 1.606, 0.145), vec3(0.016, 0.004, 0.03)) - pElip(pA, vec3(0.034, 1.611, 0.145), vec3(0.014, 0.0035, 0.03));   /* olheira: arco embaixo do olho */
    rg += clamp(bol, 0.0, 1.0)*0.55;
    pc = mix(pc, pc*vec3(0.62, 0.52, 0.50), clamp(rg, 0.0, 1.0)*0.55*uIdade);
    pc = mix(pc, vec3(dot(pc, vec3(0.3, 0.55, 0.15)))*vec3(1.04, 0.98, 0.96), 0.14*uIdade); }                /* pele mais apagada, levemente rosada */
  float mch = pRuido(pP*38.0)*0.6 + pRuido(pP*110.0)*0.4; pc *= 0.93 + 0.14*mch;                             /* manchas finas */
  { float rz = smoothstep(0.0, 0.8, vCab)*(0.7 + 0.6*pRuido(pP*1800.0)); pc = mix(pc, mix(pc*vec3(0.62, 0.55, 0.52), uSob*1.5, 0.55), clamp(rz*0.8, 0.0, 0.8)); }   /* raiz do cabelo: a pele puxa para a COR do cabelo (só escurecer dava um diadema escura na testa de quem tem cabelo claro) */
  { float sbU = (pA.x - 0.0125 - uSobR.x)/(0.047*uSobQ.w);                                     /* sobrancelhas: 0 junto ao nariz → 1 na cauda (início e comprimento por personagem) */
    if(sbU > -0.2 && sbU < 1.2 && pP.z > 0.095 && abs(pP.y - 1.648 - uSobP.z) < 0.016 + uSobP.y + abs(uSobQ.z)*0.012 + 0.004*max(0.0, uSobQ.y - 1.0)){
      float sbS = clamp(sbU, 0.0, 1.0), pk = uSobQ.x;
      float sbB = 1.6428 + uSobP.z + (0.0036 + uSobP.y)*sin(1.5708*min(sbS/pk, 1.0)) - (0.0042 + uSobP.y*0.8)*uSobQ.y*smoothstep(pk, 1.0, sbS) + uSobQ.z*0.01*sbS;   /* borda de baixo: sobe até o pico e cai na cauda; inclinação por personagem */
      float sbH = (0.0092 - 0.0016*smoothstep(0.15, 0.6, sbS) - 0.0054*uSobR.y*smoothstep(0.55, 1.0, sbS))*uSobP.x;   /* altura: cabeça grossa, cauda fina (afinamento por personagem) */
      float sbT = sbB + sbH + (pRuido(vec3(pA.x*700.0, 0.0, 5.0)) - 0.5)*0.0009, sbV = clamp((pP.y - sbB)/sbH, 0.0, 1.0);
      float sbM = smoothstep(sbB - 0.0006, sbB + 0.0009, pP.y)*(1.0 - smoothstep(sbT - 0.0024, sbT + 0.0006, pP.y))
                * smoothstep(-0.16, 0.10, sbU)*(1.0 - smoothstep(0.90, 1.06, sbU));
      float sbD = mix(0.55, 0.95, smoothstep(0.0, 0.28, sbU))*(1.0 - 0.35*smoothstep(0.75, 1.0, sbS))*(1.0 - 0.25*sbV*sbV)*uSobP.w;
      /* pelos em espinha de peixe: os de baixo sobem, os de cima descem, a cabeça em pé, a cauda caindo. Cada grupo tem
         fileiras retas (um campo de direções curvo faria as fileiras se cruzarem e picotar os fios) e os grupos se misturam */
      vec2 sbQ = vec2(pA.x - 0.0125, pP.y - 1.6475 - uSobP.z);
      vec2 sbF = mix(sbFios(sbQ, 0.32, 3.7, 1.0), sbFios(sbQ, -0.06, 8.1, 1.0), smoothstep(0.30, 0.75, sbV));
      sbF = mix(sbF, sbFios(sbQ, -0.30, 6.6, 0.8), smoothstep(0.62, 0.92, sbS));
      sbF = mix(sbFios(sbQ, 0.95, 5.5, 0.6), sbF, smoothstep(0.03, 0.24, sbU));
      float sbLf = 1.0 - smoothstep(0.00008, 0.00022, pTam), sbLt = 1.0 - smoothstep(0.0006, 0.0018, pTam);   /* fios só em macro (fileira ≥ 3 px), mechas até a distância de retrato, mancha macia de longe */
      float sbK = mix(sbMecha(sbQ, 0.32, 3.7), sbMecha(sbQ, -0.06, 8.1), smoothstep(0.30, 0.75, sbV));         /* mechas nos mesmos grupos de direção dos fios */
      sbK = mix(sbK, sbMecha(sbQ, -0.30, 6.6), smoothstep(0.62, 0.92, sbS)); sbK = mix(sbMecha(sbQ, 0.95, 5.5), sbK, smoothstep(0.03, 0.24, sbU));
      float sbW = smoothstep(sbB - 0.0022, sbB - 0.0002, pP.y)*(1.0 - smoothstep(sbT - 0.0008, sbT + 0.0024, pP.y))   /* faixa mais larga: só as mechas passam da borda (contorno desfiado, não régua) */
                * smoothstep(-0.22, 0.06, sbU)*(1.0 - smoothstep(0.94, 1.14, sbU));
      float sbMm = mix(sbM, max(sbM*(0.80 + 0.32*sbK), sbW*sbK*0.9), sbLt*(1.0 - sbLf));          /* miolo cheio (com 0,55 ficava ralo, pele aparecendo), mechas marcando por cima */
      float sbC = mix(0.86, mix(0.86 + 0.4*sbK, 1.35*sbF.x, sbLf), sbLt);
      if(uSobFios > 0.0){                                                                     /* fios desenhados (extras 'sob_fios') */
        float e = clamp(pTam, 0.00002, 0.00015), lod = smoothstep(0.0002, 0.0004, pTam);   /* fios só de perto (as 3 fileiras vistas por pixel não cobrem um pixel maior); depois mechas, de longe a cobertura média */
        vec3 f0 = sbForma(pA.x, pP.y, 0.3*lod);                                         /* de longe um pouco mais alta: não some em 2 px */ float cov = 0.0, tom = 1.0;
        if(lod < 1.0){ vec2 a = sbFio(sbQ, 1.25, 1.0, e), b = sbFio(sbQ, 0.50, 2.0, e), c = sbFio(sbQ, 0.08, 3.0, e), dd = sbFio(sbQ, -0.36, 4.0, e);
          cov = 1.0 - (1.0 - a.x)*(1.0 - b.x)*(1.0 - c.x)*(1.0 - dd.x); tom = (a.x*a.y + b.x*b.y + c.x*c.y + dd.x*dd.y)/max(1e-4, a.x + b.x + c.x + dd.x); }
        float med = f0.x*0.75*min(1.0, uSobP.w);
        cov = mix(cov, med*mix(1.0, 0.78 + 0.42*sbK, sbLt), lod); tom = mix(tom, mix(1.0, 0.85 + 0.3*sbF.y, sbLt), lod);
        pc = mix(pc, uSob*1.2, f0.x*0.28*uSobFios);                          /* pele sob a sobrancelha puxando para a cor dos pelos */
        pc = mix(pc, uSob*tom, clamp(cov, 0.0, 0.95)*uSobFios); }
      else pc = mix(pc, uSob*(0.8 + 0.4*sbF.y*sbLt), clamp(sbMm*sbD*sbC, 0.0, 0.92)); } }
  pc *= mix(vec3(0.50, 0.30, 0.27), vec3(1.0), smoothstep(0.0, 1.0, vAoP));                                  /* sombra de contato (_ao): dobras e cavidades escurecem puxando para o vermelho */
  pc = mix(pc, vec3(0.20, 0.065, 0.07), vBoca);                                                              /* dentro da boca (_boca, avatar.js): mucosa na sombra, só aparece com a boca aberta */
  diffuseColor.rgb = pc;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
  { float tz = pElip(pP, vec3(0.0, 1.625, 0.15), vec3(0.03, 0.045, 0.04)); roughnessFactor = clamp(roughnessFactor - 0.12*(nar + tz) - 0.14*lab - 0.05*lab*uMaq + 0.08*bar
      + 0.1*(pRuido(pP*700.0) - 0.5), 0.25, 0.9); roughnessFactor = mix(roughnessFactor, 0.85, vBoca); }`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
  { float am = 1.0 - smoothstep(0.0006, 0.0018, pTam);                                                       /* poros: só de perto (some antes de cintilar) */
    if(am > 0.0){ float hh = pRuido(pP*1300.0); vec3 sX = dFdx(-vViewPosition), sY = dFdy(-vViewPosition);
      vec3 R1 = cross(sY, normal), R2 = cross(normal, sX); float fD = dot(sX, R1); vec2 dH = vec2(dFdx(hh), dFdy(hh))*0.00005*am;
      normal = normalize(abs(fD)*normal - sign(fD)*(dH.x*R1 + dH.y*R2)); } }`);
    const LB = opc.labios; if(LB){ const u = (i, v) => sh.uniforms['uLb' + i] = { value:new THREE.Vector4(...v) }; sh.uniforms.uLbS = m.userData.uLbS;
      u(0, [LB.canto[0], LB.canto[1], LB.estomio[0], LB.pico[0]]); u(1, [LB.arco, LB.pico[1], LB.descida, LB.baixo[0]]); u(2, [LB.baixo[1], LB.zMin, LB.borda[0], LB.tom]);
      u(3, [LB.rolo, LB.linha, LB.cantoSombra, LB.queixo]); u(4, [LB.brilho[0], LB.brilho[1], LB.relevo, LB.rugas]); u(5, [...LB.corCima, LB.estomio[1]]);
      u(6, [LB.baixo[2], LB.borda[1], LB.vMacio, LB.filtro]);
      u(7, [...(LB.corBaixo || [0.93, 0.68, 0.77]), 0]);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 _lb; varying vec3 vLB;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvLB = _lb;');
      sh.fragmentShader = labiosNoShader(sh.fragmentShader); }
  };
  m.customProgramCacheKey = () => 'pele-pessoa-14' + (opc.labios ? 'L2' : '') + (opc.maq ? 'm' : '') + (opc.sardas ? 's' : '') + (opc.rubor ? 'b' : '') + (opc.sobFios ? 'f' : '') + (opc.relevo ? 'r' : '') + (opc.idade ? 'i' : '') + (m.userData.cabelo ? 'c' : '') + (m.userData.ref ? 'r' : '') + (m.userData.ao ? 'a' : '') + (m.userData.boca ? 'k' : '') + (m.userData.palp ? 'p' : ''); return m; }
/* distância de cada vértice à borda aberta da peça (gola, mangas, barra, cós) na pose de repouso: faixas de acabamento */
function bordaPessoa(geo){
  const P = geo.attributes.position, idx = geo.index, n = P.count, chave = i => Math.round(P.getX(i)*2e4) + ',' + Math.round(P.getY(i)*2e4) + ',' + Math.round(P.getZ(i)*2e4);
  const id = new Int32Array(n), mapa = new Map(); for(let i = 0; i < n; i++){ const k = chave(i); if(!mapa.has(k)) mapa.set(k, mapa.size); id[i] = mapa.get(k); }
  const ar = new Map(), tri = idx ? idx.array : Array.from({length:n}, (_, i) => i);
  for(let t = 0; t < tri.length; t += 3) for(let e = 0; e < 3; e++){ const a = id[tri[t + e]], b = id[tri[t + (e + 1) % 3]], k = a < b ? a + '_' + b : b + '_' + a; ar.set(k, (ar.get(k) || 0) + 1); }
  const bordas = new Set(); for(const [k, c] of ar) if(c === 1){ const [a, b] = k.split('_'); bordas.add(+a); bordas.add(+b); }
  const pts = []; const rep = new Map(); for(let i = 0; i < n; i++) if(bordas.has(id[i]) && !rep.has(id[i])){ rep.set(id[i], 1); pts.push([P.getX(i), P.getY(i), P.getZ(i)]); }
  const d = new Float32Array(n); for(let i = 0; i < n; i++){ let m = 1e9; const x = P.getX(i), y = P.getY(i), z = P.getZ(i);
    for(const q of pts){ const dd = (q[0] - x)**2 + (q[1] - y)**2 + (q[2] - z)**2; if(dd < m) m = dd; } d[i] = pts.length ? Math.sqrt(m) : 1; }
  geo.setAttribute('aBorda', new THREE.BufferAttribute(d, 1)); geo.userData.borda = pts; return pts; }
/* calça de corte reto: na pose de repouso, cada fatia da perna se abre em volta do próprio centro até o raio mínimo de
   um jeans reto (joelho ~6,6 cm, barra ~6 cm) — sem isso a malha justa ao corpo parece legging. A barra cai sobre o tênis. */
function calcaReta(geo){
  /* calça jeans de corte reto como tecido sobre a perna: em volta de um eixo reto por perna, o raio do tecido em cada
     altura e ângulo é o casco convexo da perna (o pano não entra nas concavidades), as cavidades de até ~8 cm de altura são
     pontes (atrás do joelho, acima da panturrilha), tudo suavizado, com folga mínima por altura; da coxa para cima a
     forma do corpo fica (transição entre 0,70 e 0,80 m). Embaixo, a barra desce até a gola do tênis e abre em volta dele. */
  const P = geo.attributes.position, n = P.count, YM = 0.80, NH = 82, DH = 0.01, NA = 36;
  const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a)/(b - a))); return t*t*(3 - 2*t); };
  const rmin = y => y > 0.62 ? 0 : y > 0.52 ? 0.060*ss(0.62, 0.55, y) : y > 0.42 ? 0.060 : 0.059 - 0.002*Math.max(0, 0.30 - y)/0.2;   /* joelho e canela: tecido reto */
  const novo = new Float32Array(n*3); for(let i = 0; i < n; i++){ novo[3*i] = P.getX(i); novo[3*i + 1] = P.getY(i); novo[3*i + 2] = P.getZ(i); }
  for(const sd of [-1, 1]){
    const ids = []; for(let i = 0; i < n; i++){ const x = P.getX(i), y = P.getY(i); if(y <= YM + 0.02 && (Math.sign(x) || 1) === sd) ids.push(i); }
    if(ids.length < 30) continue;
    /* eixo: centro da caixa de cada fatia de 2 cm; reta por mínimos quadrados entre 0,12 e 0,66 m; em cima segue o corpo */
    const F = 0.02, NF = Math.ceil((YM + 0.02)/F) + 1, mn = Array.from({length:NF}, () => [1e9, 1e9]), mx = Array.from({length:NF}, () => [-1e9, -1e9]);
    for(const i of ids){ const f = Math.max(0, Math.min(NF - 1, Math.floor(P.getY(i)/F))), x = P.getX(i), z = P.getZ(i);
      mn[f][0] = Math.min(mn[f][0], x); mx[f][0] = Math.max(mx[f][0], x); mn[f][1] = Math.min(mn[f][1], z); mx[f][1] = Math.max(mx[f][1], z); }
    let cen = mn.map((a, f) => a[0] < 1e8 ? [(a[0] + mx[f][0])/2, (a[1] + mx[f][1])/2] : null);
    for(let f = 0; f < NF; f++) if(!cen[f]){ const a = cen.slice(0, f).reverse().find(Boolean), b = cen.slice(f + 1).find(Boolean); cen[f] = (a || b) ? [...(a || b)] : [0, 0]; }
    for(let it = 0; it < 3; it++) cen = cen.map((v, f) => { const a = cen[Math.max(0, f - 1)], b = cen[Math.min(NF - 1, f + 1)]; return [(a[0] + 2*v[0] + b[0])/4, (a[1] + 2*v[1] + b[1])/4]; });
    let sw = 0, sy = 0, syy = 0, sx = 0, sxy = 0, sz = 0, szy = 0;
    for(let f = 0; f < NF; f++){ const y = (f + 0.5)*F; if(y < 0.12 || y > 0.66) continue; sw++; sy += y; syy += y*y; sx += cen[f][0]; sxy += cen[f][0]*y; sz += cen[f][1]; szy += cen[f][1]*y; }
    const den = sw*syy - sy*sy || 1, bx = (sw*sxy - sy*sx)/den, ax = (sx - bx*sy)/sw, bz = (sw*szy - sy*sz)/den, az = (sz - bz*sy)/sw;
    const cenEm = y => { const t = Math.max(0, Math.min(NF - 1.001, y/F - 0.5)), f = Math.floor(t), u = t - f; return [cen[f][0] + (cen[f + 1][0] - cen[f][0])*u, cen[f][1] + (cen[f + 1][1] - cen[f][1])*u]; };
    const eixo = y => { const w = ss(0.66, 0.80, y), c = cenEm(y); return [ax + bx*y + (c[0] - ax - bx*y)*w, az + bz*y + (c[1] - az - bz*y)*w]; };
    /* raio máximo por altura (1 cm) e ângulo (10°), pelos anéis de corte da malha (os vértices não ficam em anéis horizontais) */
    const R = Array.from({length:NH}, () => new Float32Array(NA).fill(-1)), pol = new Map(), daPerna = new Set(ids);
    for(const i of ids){ const y = P.getY(i), [cx, cz] = eixo(y), dx = P.getX(i) - cx, dz = P.getZ(i) - cz; pol.set(i, [Math.hypot(dx, dz), Math.atan2(dz, dx)]); }
    const marca = (x, y, z) => { const h = Math.round(y/DH); if(h < 0 || h >= NH) return; const [cx, cz] = eixo(y), dx = x - cx, dz = z - cz, r = Math.hypot(dx, dz);
      const a = ((Math.round(Math.atan2(dz, dx)/(2*Math.PI)*NA) % NA) + NA) % NA; if(r > R[h][a]) R[h][a] = r; };
    const Ix = geo.index ? geo.index.array : Array.from({length:n}, (_, k) => k);
    for(let t = 0; t < Ix.length; t += 3){ const tri = [Ix[t], Ix[t + 1], Ix[t + 2]]; if(!tri.every(k => daPerna.has(k))) continue;
      for(let e = 0; e < 3; e++){ const p = tri[e], q = tri[(e + 1) % 3], yp = P.getY(p), yq = P.getY(q);
        const h0 = Math.ceil(Math.min(yp, yq)/DH), h1 = Math.floor(Math.max(yp, yq)/DH);
        for(let h = h0; h <= h1; h++){ const y = h*DH, u = Math.abs(yq - yp) < 1e-9 ? 0 : (y - yp)/(yq - yp);
          marca(P.getX(p) + (P.getX(q) - P.getX(p))*u, y, P.getZ(p) + (P.getZ(q) - P.getZ(p))*u); } } }
    for(const row of R){ if(row.every(v => v < 0)) continue;                                   /* buracos em ângulo: interpola na volta */
      for(let a = 0; a < NA; a++) if(row[a] < 0){ let k1 = 1, k2 = 1; while(row[(a - k1 + NA) % NA] < 0) k1++; while(row[(a + k2) % NA] < 0) k2++;
        const r1 = row[(a - k1 + NA) % NA], r2 = row[(a + k2) % NA]; row[a] = -(r1 + (r2 - r1)*k1/(k1 + k2)) - 1e-6; }
      for(let a = 0; a < NA; a++) if(row[a] < 0) row[a] = -row[a]; }
    for(let h = 0; h < NH; h++) if(R[h].every(v => v < 0)){ let a = h - 1, b = h + 1; while(a >= 0 && R[a].every(v => v < 0)) a--; while(b < NH && R[b].every(v => v < 0)) b++;
      const A0 = a >= 0 ? R[a] : R[b], B0 = b < NH ? R[b] : R[a]; if(!A0 || !B0) continue; const u = a >= 0 && b < NH ? (h - a)/(b - a) : 0; R[h] = A0.map((v, k) => v + (B0[k] - v)*u); }
    /* casco convexo de cada anel (o pano passa reto sobre as concavidades) */
    const casco = row => { const pts = Array.from(row, (r, a) => { const t = a/NA*2*Math.PI; return [r*Math.cos(t), r*Math.sin(t)]; }).sort((p, q) => p[0] - q[0] || p[1] - q[1]);
      const cr = (o, a, b) => (a[0] - o[0])*(b[1] - o[1]) - (a[1] - o[1])*(b[0] - o[0]), lo = [], up = [];
      for(const p of pts){ while(lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
      for(let k = pts.length - 1; k >= 0; k--){ const p = pts[k]; while(up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
      const H = lo.slice(0, -1).concat(up.slice(0, -1));
      return Float32Array.from({length:NA}, (_, a) => { const t = a/NA*2*Math.PI, d = [Math.cos(t), Math.sin(t)]; let best = row[a];
        for(let k = 0; k < H.length; k++){ const p = H[k], q = H[(k + 1) % H.length], e = [q[0] - p[0], q[1] - p[1]], den2 = d[0]*e[1] - d[1]*e[0]; if(Math.abs(den2) < 1e-9) continue;
          const s2 = (p[0]*e[1] - p[1]*e[0])/den2, u2 = (p[0]*d[1] - p[1]*d[0])/den2; if(s2 > 0 && u2 >= -1e-6 && u2 <= 1 + 1e-6) best = Math.max(best, s2); }
        return best; }); };
    let C = R.map(casco);
    /* pontes na vertical (fechamento de ±4 cm) e suavização */
    const K = 4, dil = C.map((_, h) => C[h].map((__, a) => { let m = 0; for(let k = -K; k <= K; k++){ const hh = h + k; if(hh >= 0 && hh < NH) m = Math.max(m, C[hh][a]); } return m; }));
    C = dil.map((_, h) => dil[h].map((__, a) => { let m = 1e9; for(let k = -K; k <= K; k++){ const hh = h + k; if(hh >= 0 && hh < NH) m = Math.min(m, dil[hh][a]); } return m; }));
    for(let it = 0; it < 3; it++) C = C.map((row, h) => row.map((v, a) => (C[Math.max(0, h - 1)][a] + 2*v + C[Math.min(NH - 1, h + 1)][a])/4));
    for(let it = 0; it < 2; it++) C = C.map(row => row.map((v, a) => (row[(a + NA - 1) % NA] + 2*v + row[(a + 1) % NA])/4));
    const raio = (y, th) => { const t = Math.max(0, Math.min(NH - 1.001, y/DH)), h = Math.floor(t), u = t - h, ta = ((th/(2*Math.PI)*NA) % NA + NA) % NA, a = Math.floor(ta) % NA, v = ta - Math.floor(ta), a2 = (a + 1) % NA;
      const r0 = C[h][a] + (C[h][a2] - C[h][a])*v, r1 = C[h + 1][a] + (C[h + 1][a2] - C[h + 1][a])*v; return r0 + (r1 - r0)*u; };
    for(const i of ids){ const y = P.getY(i); if(y > YM) continue; const [r, th] = pol.get(i), [cx, cz] = eixo(y);
      const alvo = Math.max(r, raio(y, th) + 0.003*ss(YM, 0.70, y), rmin(y)), w = ss(YM, 0.70, y);             /* em cima vale o corpo */
      const rr = r + (alvo - r)*w, hb = ss(0.17, 0.105, y), desce = 0.024*hb, cs = Math.cos(th), sn = Math.sin(th);
      const ex = rr*cs*(1 + 0.07*hb), ez = rr*sn*(1 + (sn > 0 ? 0.16 : 0.2)*hb);                                /* barra: desce até a gola do tênis e abre em volta dele, mais na frente e atrás */
      novo[3*i] = cx + ex; novo[3*i + 1] = y - desce; novo[3*i + 2] = cz + ez; }
  }
  for(let i = 0; i < n; i++) P.setXYZ(i, novo[3*i], novo[3*i + 1], novo[3*i + 2]);
  P.needsUpdate = true;
  /* normais de novo, somando as faces de vértices na mesma posição (costuras de UV não marcam) */
  const N = geo.attributes.normal; if(N && geo.index){ const I = geo.index.array, acc = new Map(), chave = i => `${Math.round(P.getX(i)*2e4)},${Math.round(P.getY(i)*2e4)},${Math.round(P.getZ(i)*2e4)}`, ks = new Array(n);
    for(let i = 0; i < n; i++) ks[i] = chave(i);
    const va = new THREE.Vector3(), vb = new THREE.Vector3(), vc = new THREE.Vector3();
    for(let t = 0; t < I.length; t += 3){ va.fromBufferAttribute(P, I[t]); vb.fromBufferAttribute(P, I[t + 1]); vc.fromBufferAttribute(P, I[t + 2]);
      const fn = vc.sub(vb).cross(va.sub(vb)); for(const k of [I[t], I[t + 1], I[t + 2]]){ const s = acc.get(ks[k]) || [0, 0, 0]; s[0] += fn.x; s[1] += fn.y; s[2] += fn.z; acc.set(ks[k], s); } }
    for(let i = 0; i < n; i++){ const s = acc.get(ks[i]); if(!s) continue; const l = Math.hypot(s[0], s[1], s[2]) || 1; N.setXYZ(i, s[0]/l, s[1]/l, s[2]/l); }
    N.needsUpdate = true; }
  geo.computeBoundingSphere(); }
function camisaReta(o){
  /* camiseta caindo do peito: da borda do peitoral (1,31 m) para baixo o pano é o casco convexo do tronco em cada altura e só afina até 1,8 cm a
     cada 10 cm de queda (pende do peito e das dorsais e acompanha a cintura e a lombar sem colar); mangas ficam como estão */
  const geo = o.geometry, P = geo.attributes.position, n = P.count, SI = geo.attributes.skinIndex, SW = geo.attributes.skinWeight;
  if(!SI || !SW || !o.skeleton) return;
  const ehBraco = o.skeleton.bones.map(b => /^(braco|antebraco|mao|clavicula)/.test(b.name));
  const manga = new Uint8Array(n); for(let i = 0; i < n; i++){ let w = 0; for(let k = 0; k < 4; k++) if(ehBraco[SI.getComponent(i, k)]) w += SW.getComponent(i, k); manga[i] = w > 0.3 ? 1 : 0; }
  const Y0 = 0.86, Y1 = 1.31, DH = 0.01, NH = Math.round((Y1 - Y0)/DH) + 1, NA = 48;
  const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a)/(b - a))); return t*t*(3 - 2*t); };
  const ids = []; for(let i = 0; i < n; i++){ const y = P.getY(i); if(!manga[i] && y > Y0 - 0.02 && y < Y1 + 0.02) ids.push(i); }
  if(ids.length < 50) return;
  const daCamisa = new Set(ids), Ix = geo.index ? geo.index.array : Array.from({length:n}, (_, k) => k);
  /* centro de cada altura (caixa do anel de corte), suavizado */
  const cortes = Array.from({length:NH}, () => []);
  for(let t = 0; t < Ix.length; t += 3){ const tri = [Ix[t], Ix[t + 1], Ix[t + 2]]; if(!tri.every(k => daCamisa.has(k))) continue;
    for(let e = 0; e < 3; e++){ const p = tri[e], q = tri[(e + 1) % 3], yp = P.getY(p), yq = P.getY(q);
      const h0 = Math.max(0, Math.ceil((Math.min(yp, yq) - Y0)/DH)), h1 = Math.min(NH - 1, Math.floor((Math.max(yp, yq) - Y0)/DH));
      for(let h = h0; h <= h1; h++){ const y = Y0 + h*DH, u = Math.abs(yq - yp) < 1e-9 ? 0 : (y - yp)/(yq - yp); cortes[h].push([P.getX(p) + (P.getX(q) - P.getX(p))*u, P.getZ(p) + (P.getZ(q) - P.getZ(p))*u]); } } }
  for(let h = 0; h < NH; h++){ const bins = new Set(cortes[h].map(([x, z]) => Math.floor((Math.atan2(z, x) + Math.PI)/(2*Math.PI)*16)));   /* anel incompleto (barra): vale o de cima */
    if(bins.size < 13) cortes[h] = []; }
  let cz = cortes.map(c => c.length ? (Math.min(...c.map(p => p[1])) + Math.max(...c.map(p => p[1])))/2 : null);
  for(let h = 0; h < NH; h++) if(cz[h] === null){ const a = cz.slice(0, h).reverse().find(v => v !== null), b = cz.slice(h + 1).find(v => v !== null); cz[h] = a ?? b ?? 0; }
  for(let it = 0; it < 4; it++) cz = cz.map((v, h) => (cz[Math.max(0, h - 1)] + 2*v + cz[Math.min(NH - 1, h + 1)])/4);
  const czEm = y => { const t = Math.max(0, Math.min(NH - 1.001, (y - Y0)/DH)), h = Math.floor(t); return cz[h] + (cz[h + 1] - cz[h])*(t - h); };
  /* raio máximo por ângulo, casco convexo, queda do pano de cima para baixo */
  let C = cortes.map((c, h) => { const row = new Float32Array(NA).fill(-1);
    for(const [x, z] of c){ const dz = z - cz[h], r = Math.hypot(x, dz), a = ((Math.round(Math.atan2(dz, x)/(2*Math.PI)*NA) % NA) + NA) % NA; if(r > row[a]) row[a] = r; }
    if(row.every(v => v < 0)) return null;
    for(let a = 0; a < NA; a++) if(row[a] < 0){ let k1 = 1, k2 = 1; while(row[(a - k1 + NA) % NA] < 0) k1++; while(row[(a + k2) % NA] < 0) k2++;
      const r1 = row[(a - k1 + NA) % NA], r2 = row[(a + k2) % NA]; row[a] = -(Math.abs(r1) + (Math.abs(r2) - Math.abs(r1))*k1/(k1 + k2)) - 1e-6; }
    for(let a = 0; a < NA; a++) row[a] = Math.abs(row[a]);
    const pts = Array.from(row, (r, a) => [r*Math.cos(a/NA*2*Math.PI), r*Math.sin(a/NA*2*Math.PI)]).sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    const cr = (o2, a, b) => (a[0] - o2[0])*(b[1] - o2[1]) - (a[1] - o2[1])*(b[0] - o2[0]), lo = [], up = [];
    for(const p of pts){ while(lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for(let k = pts.length - 1; k >= 0; k--){ const p = pts[k]; while(up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
    const H = lo.slice(0, -1).concat(up.slice(0, -1));
    return Float32Array.from({length:NA}, (_, a) => { const t = a/NA*2*Math.PI, d = [Math.cos(t), Math.sin(t)]; let best = row[a];
      for(let k = 0; k < H.length; k++){ const p = H[k], q = H[(k + 1) % H.length], e = [q[0] - p[0], q[1] - p[1]], dn = d[0]*e[1] - d[1]*e[0]; if(Math.abs(dn) < 1e-9) continue;
        const s2 = (p[0]*e[1] - p[1]*e[0])/dn, u2 = (p[0]*d[1] - p[1]*d[0])/dn; if(s2 > 0 && u2 >= -1e-6 && u2 <= 1 + 1e-6) best = Math.max(best, s2); }
      return best; }); });
  for(let h = 0; h < NH; h++) if(!C[h]){ const b = C.slice(h + 1).find(Boolean), a = C.slice(0, h).reverse().find(Boolean); C[h] = Float32Array.from(b || a || new Float32Array(NA)); }
  for(let h = NH - 2; h >= 0; h--) for(let a = 0; a < NA; a++) C[h][a] = Math.max(C[h][a], C[h + 1][a] - 0.18*DH);   /* cai do peito (até 1,8 cm a cada 10 cm: com 1 cm o pano descia reto do peito à barra e, de cima, o tronco virava barril) */
  for(let it = 0; it < 2; it++) C = C.map(row => row.map((v, a) => (row[(a + NA - 1) % NA] + 2*v + row[(a + 1) % NA])/4));
  for(let it = 0; it < 2; it++) C = C.map((row, h) => row.map((v, a) => (C[Math.max(0, h - 1)][a] + 2*v + C[Math.min(NH - 1, h + 1)][a])/4));
  const raio = (y, th) => { const t = Math.max(0, Math.min(NH - 1.001, (y - Y0)/DH)), h = Math.floor(t), u = t - h, ta = ((th/(2*Math.PI)*NA) % NA + NA) % NA, a = Math.floor(ta) % NA, v = ta - Math.floor(ta), a2 = (a + 1) % NA;
    const r0 = C[h][a] + (C[h][a2] - C[h][a])*v, r1 = C[h + 1][a] + (C[h + 1][a2] - C[h + 1][a])*v; return r0 + (r1 - r0)*u; };
  for(const i of ids){ const y = P.getY(i), w = 1 - ss(1.25, 1.30, y); if(w <= 0) continue;
    const x = P.getX(i), c = czEm(y), dz = P.getZ(i) - c, r = Math.hypot(x, dz); if(r < 1e-5) continue;
    const alvo = Math.max(r, raio(y, Math.atan2(dz, x)) + 0.002), k = 1 + (alvo/r - 1)*w; P.setXYZ(i, x*k, y, c + dz*k); }
  P.needsUpdate = true;
  const N = geo.attributes.normal; if(N && geo.index){ const I = geo.index.array, acc = new Map(), ks = new Array(n);
    for(let i = 0; i < n; i++) ks[i] = `${Math.round(P.getX(i)*2e4)},${Math.round(P.getY(i)*2e4)},${Math.round(P.getZ(i)*2e4)}`;
    const va = new THREE.Vector3(), vb = new THREE.Vector3(), vc = new THREE.Vector3();
    for(let t = 0; t < I.length; t += 3){ va.fromBufferAttribute(P, I[t]); vb.fromBufferAttribute(P, I[t + 1]); vc.fromBufferAttribute(P, I[t + 2]);
      const fn = vc.sub(vb).cross(va.sub(vb)); for(const k of [I[t], I[t + 1], I[t + 2]]){ const s2 = acc.get(ks[k]) || [0, 0, 0]; s2[0] += fn.x; s2[1] += fn.y; s2[2] += fn.z; acc.set(ks[k], s2); } }
    for(let i = 0; i < n; i++){ const s2 = acc.get(ks[i]); if(!s2) continue; const l = Math.hypot(s2[0], s2[1], s2[2]) || 1; N.setXYZ(i, s2[0]/l, s2[1]/l, s2[2]/l); }
    N.needsUpdate = true; }
  geo.computeBoundingSphere(); }
/* roupa: 'malha' (camiseta de algodão: sheen, malha fina, dobras na cintura e nas axilas, gola e barras em ribana) e
   'jeans' (sarja diagonal, desbotado nas coxas e joelhos, dobras atrás do joelho e na virilha, costura lateral, cós e barra) */
function tecidoPessoa(m0, tipo, esc = 1, ao = false){
  const jeans = tipo === 'jeans';
  const m = new THREE.MeshPhysicalMaterial({name:m0.name, color:m0.color.clone(), roughness:jeans ? 0.82 : 0.88, metalness:0, side:jeans ? THREE.DoubleSide : THREE.FrontSide,
    sheen:jeans ? 0.45 : 0.8, sheenRoughness:jeans ? 0.7 : 0.55, sheenColor:m0.color.clone().lerp(new THREE.Color(1, 1, 1), jeans ? 0.25 : 0.35).multiplyScalar(jeans ? 0.6 : 0.7)});
  m.userData.ao = ao;
  m.onBeforeCompile = sh => { sh.uniforms.uEsc = {value:esc};
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPB; varying vec3 vNB; attribute float aBorda; varying float vBorda; varying float vAoT;' + (m.userData.ao ? ' attribute float _ao;' : ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPB = position; vNB = normal; vBorda = aBorda; vAoT = ' + (m.userData.ao ? '_ao' : '1.0') + ';');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPB; varying vec3 vNB; varying float vBorda; varying float vAoT; uniform float uEsc;' + PELE_GLSL + `
float tTri(vec3 p, vec3 n, float f){ vec3 b = pow(abs(n), vec3(4.0)); b /= b.x + b.y + b.z; return pRuido(vec3(p.zy*f, 0.0))*b.x + pRuido(vec3(p.xz*f, 3.0))*b.y + pRuido(vec3(p.xy*f, 7.0))*b.z; }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
  vec3 tP = vPB, tN = normalize(vNB), tA = vec3(abs(tP.x), tP.yz), tVq = vViewPosition;
  float tTam = length(vec2(fwidth(tVq.x/tVq.z), fwidth(tVq.y/tVq.z)))*length(tVq)/max(0.3, abs(dot(normalize(vNormal), normalize(tVq))))/uEsc;   /* pixel no pano, em unidades da malha (contínuo entre triângulos) */
  float tFino = 1.0 - smoothstep(0.0004, 0.0012, tTam), tMicro = 1.0 - smoothstep(0.0002, 0.0006, tTam);
  float tBor = 1.0 - smoothstep(${jeans ? '0.03, 0.036' : '0.016, 0.02'}, vBorda);          /* faixa junto à borda: ribana / cós / barra */
  vec3 tc = diffuseColor.rgb;
  ${jeans ? `
  float coxa = pElip(tA, vec3(0.11, 0.66, 0.08), vec3(0.07, 0.17, 0.06))*step(0.0, tN.z), joel = pElip(tA, vec3(0.115, 0.46, 0.075), vec3(0.05, 0.06, 0.05));
  float dobra = pElip(tA, vec3(0.115, 0.44, -0.04), vec3(0.06, 0.05, 0.05)) + pElip(tA, vec3(0.06, 0.8, 0.07), vec3(0.06, 0.04, 0.05))*0.6;
  float bigode = pElip(tA, vec3(0.085, 0.78, 0.09), vec3(0.06, 0.035, 0.05))*(0.5 + 0.5*sin(tP.y*420.0 + tA.x*90.0));
  tc *= 1.0 + 0.45*(coxa*0.7 + joel*0.5) + 0.3*bigode - 0.18*dobra;                              /* desbotado e vincos */
  float sLod = 1.0 - smoothstep(0.0003, 0.0009, tTam), sarja = sin((tP.y*1.0 + (tA.x + tP.z)*0.7)*1650.0)*0.5 + 0.5; tc *= mix(1.0, 0.88 + 0.2*sarja, sLod);   /* sarja diagonal (só bem de perto: de longe cintila) */
  tc *= 0.92 + 0.16*tTri(tP, tN, 160.0);
  float cost = smoothstep(0.92, 0.985, tN.x*sign(tP.x))*(1.0 - smoothstep(0.85, 0.95, tP.y));
  tc = mix(tc, tc*vec3(1.25, 1.12, 0.95), cost*0.35);                                                /* costura lateral */
  tc *= 1.0 - 0.12*tBor;` : `
  float axi = pElip(tA, vec3(0.16, 1.33, 0.02), vec3(0.05, 0.07, 0.09)), cin = smoothstep(1.02, 0.94, tP.y);
  float rug = sin(tP.y*90.0 + tTri(tP, tN, 18.0)*5.0)*0.5 + 0.5; tc *= 1.0 - 0.10*(axi + cin*0.7)*rug;   /* dobras: axila e cintura */
  tc *= 0.975 + 0.05*tTri(tP, tN, 45.0); tc *= mix(1.0, 0.95 + 0.10*tTri(tP, tN, 420.0), tFino);   /* manchado largo e suave; trama só de perto */
  float tPes = (1.0 - smoothstep(0.00025, 0.0007, abs(vBorda - 0.0165)))*(1.0 - smoothstep(0.0005, 0.0014, tTam));   /* pesponto da barra e da gola */
  tc *= (1.0 - 0.06*tBor)*(1.0 - 0.22*tPes);`}
  tc *= mix(0.45, 1.0, vAoT);                                                                    /* sombra de contato do pano (dobras, sovaco, sob a barra) */
  diffuseColor.rgb = tc;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
  { vec3 sX = dFdx(-vViewPosition), sY = dFdy(-vViewPosition), R1 = cross(sY, normal), R2 = cross(normal, sX); float fD = dot(sX, R1);
    ${jeans ? `float hh = sLod*0.5*(sin((tP.y + (tA.x + tP.z)*0.7)*1650.0)) + 3.0*dobra*sin(tP.y*140.0 + tTri(tP, tN, 25.0)*4.0) + 2.0*bigode;`
            : `float hh = 3.0*(axi + cin*0.7)*sin(tP.y*90.0 + tTri(tP, tN, 18.0)*5.0) + tMicro*0.5*tTri(tP, tN, 700.0) + 0.8*smoothstep(0.0, 0.003, vBorda)*(1.0 - smoothstep(0.0145, 0.0175, vBorda));`}   /* barra dobrada: faixa em relevo */
    vec2 dH = vec2(dFdx(hh), dFdy(hh))*0.0012; normal = normalize(abs(fD)*normal - sign(fD)*(dH.x*R1 + dH.y*R2)); }`);
  };
  m.customProgramCacheKey = () => 'tecido-pessoa-3-' + tipo + (m.userData.ao ? 'a' : ''); return m; }
/* tênis: cabedal de couro com grão fino e costuras (biqueira, ilhoses, contraforte) desenhadas pela UV do gerador
   (u = calcanhar → ponta, v = volta da seção; topo em v = 0,25); entressola fosca, solado de borracha, cadarço e língua de tecido */
function tenisPessoa(m0){
  const n = m0.name, c = m0.color.clone();
  if(n === 'tenis_cabedal'){ const m = new THREE.MeshPhysicalMaterial({name:n, color:c, roughness:0.48, clearcoat:0.25, clearcoatRoughness:0.4, sheen:0.2, sheenRoughness:0.5, sheenColor:new THREE.Color(0.4, 0.4, 0.4)});
    m.onBeforeCompile = sh => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPL; varying vec2 vUT;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPL = position; vUT = uv;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPL; varying vec2 vUT;' + PELE_GLSL + `
float tLinha(float d, float w){ return 1.0 - smoothstep(w*0.5, w, abs(d)); }
float tPesponto(float d, float ao){ return tLinha(d, 0.0016)*step(0.45, fract(ao)); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
  float tu = vUT.x, tv = fract(vUT.y), topo = sin(6.2831853*tv), lado = cos(6.2831853*tv), tw = fwidth(tu) + fwidth(tv), tLod = 1.0 - smoothstep(0.004, 0.02, tw);
  float uBiq = 0.79 + 0.035*(1.0 - max(topo, 0.0));                                             /* biqueira: curva para trás nas laterais */
  float dv = abs(tv - 0.25), ilh = step(0.36, tu)*step(tu, 0.70);
  float cost = tPesponto(tu - uBiq - 0.006, tv*90.0) + tPesponto(tu - uBiq - 0.011, tv*90.0)
             + ilh*(tPesponto(dv - 0.085, tu*120.0) + tPesponto(dv - 0.075, tu*120.0))
             + tPesponto(tu - 0.15 + 0.03*topo, tv*90.0)*step(0.0, topo);
  float costura = tLinha(tu - uBiq, 0.004) + ilh*tLinha(dv - 0.09, 0.004) + tLinha(tu - 0.145 + 0.03*topo, 0.004)*step(0.0, topo);
  float furos = step(uBiq + 0.025, tu)*step(0.0, topo)*(1.0 - smoothstep(0.25, 0.42, length(fract(vec2(tu*70.0, tv*60.0)) - 0.5)));   /* furinhos na biqueira */
  vec3 tc = diffuseColor.rgb; tc *= 1.0 - 0.35*clamp(costura, 0.0, 1.0)*tLod - 0.18*cost*tLod - 0.3*furos*tLod;
  tc *= 0.985 + 0.03*pRuido(vPL*700.0); diffuseColor.rgb = tc;`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
  { vec3 sX = dFdx(-vViewPosition), sY = dFdy(-vViewPosition), R1 = cross(sY, normal), R2 = cross(normal, sX); float fD = dot(sX, R1);
    float hh = -1.5*clamp(costura, 0.0, 1.0)*tLod + 0.15*(pRuido(vPL*1500.0) - 0.5)*tLod; vec2 dH = vec2(dFdx(hh), dFdy(hh))*0.0006; normal = normalize(abs(fD)*normal - sign(fD)*(dH.x*R1 + dH.y*R2)); }`);
    };
    m.customProgramCacheKey = () => 'tenis-cabedal-1'; return m; }
  if(n === 'tenis_entressola') return new THREE.MeshPhysicalMaterial({name:n, color:c, roughness:0.72, sheen:0.1, sheenColor:new THREE.Color(0.3, 0.3, 0.3)});
  if(n === 'tenis_solado') return new THREE.MeshStandardMaterial({name:n, color:c, roughness:0.92});
  if(n === 'tenis_detalhe') return new THREE.MeshPhysicalMaterial({name:n, color:c, roughness:0.5, clearcoat:0.3, clearcoatRoughness:0.35});
  if(n === 'tenis_cadarco' || n === 'tenis_lingua' || n === 'meia') return new THREE.MeshPhysicalMaterial({name:n, color:c, roughness:0.9, sheen:0.7, sheenRoughness:0.6, sheenColor:c.clone().lerp(new THREE.Color(1, 1, 1), 0.3).multiplyScalar(0.6)});
  return null; }
/* cabelo: casca do gerador (fios na textura, ao longo de v) + camadas de fios por cima (técnica de "conchas"): cada camada
   repete a casca um pouco mais para fora e só mostra os fios mais longos de uma máscara — volume, contorno desfiado e
   linha do cabelo macia. Brilho anisotrópico (faixa atravessando os fios) e raiz mais escura. */
function cabeloPessoa(o, conchas = true, corC = null){
  const geo = o.geometry; if(!geo.attributes.uv) return; if(!geo.attributes.aBorda) bordaPessoa(geo);
  const m0 = o.material, cor = m0.color ? m0.color.clone() : new THREE.Color(1, 1, 1), map = m0.map || null, nmap = m0.normalMap || null;
  const mascara = canvasTex((g, w, h) => { const R = PRNG(57); g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
    for(let k = 0; k < 5200; k++){ const x = R()*w, y0 = R()*h, L = (0.25 + R()*0.75)*h*0.45, v = 70 + R()*185, lw = 0.7 + R()*1.1, cv = (R() - 0.5)*6;
      const gr = g.createLinearGradient(0, y0, 0, y0 + L); gr.addColorStop(0, `rgb(${v|0},${v|0},${v|0})`); gr.addColorStop(1, 'rgb(0,0,0)');
      g.strokeStyle = gr; g.lineWidth = lw; for(const dy of [0, -h]){ g.beginPath(); g.moveTo(x, y0 + dy); g.quadraticCurveTo(x + cv, y0 + dy + L/2, x + cv*1.6, y0 + dy + L); g.stroke(); } } }, 256, 512);
  mascara.colorSpace = THREE.NoColorSpace; mascara.repeat.set(5, 2); mascara.anisotropy = 4;
  const base = new THREE.MeshPhysicalMaterial({name:'cabelo', color:cor.clone().multiplyScalar(0.75), map, normalMap:nmap, roughness:0.48, anisotropy:0.75, anisotropyRotation:0,
    sheen:0.15, sheenRoughness:0.4, sheenColor:new THREE.Color(0.35, 0.28, 0.22), side:THREE.DoubleSide});
  base.onBeforeCompile = sh => { sh.uniforms.uMasc = {value:mascara};                                 /* borda desfiada: perto da linha do cabelo só ficam fios */
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aBorda; varying float vBorda; varying vec2 vUvC;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBorda = aBorda; vUvC = uv;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uMasc; varying float vBorda; varying vec2 vUvC;')
      .replace('#include <map_fragment>', `#include <map_fragment>
  { float e = 1.0 - smoothstep(0.0, 0.019, vBorda);                                                /* linha do cabelo: 1,3 cm em que o cabelo rareia fio a fio (fios finos + grão), sem dentes de pente */
    if(e > 0.0){ float f = texture2D(uMasc, vUvC*vec2(31.0, 3.0)).g*0.55 + texture2D(uMasc, vUvC*vec2(17.0, 7.0) + 0.37).g*0.25
        + 0.2*fract(sin(dot(floor(vUvC*vec2(900.0, 260.0)), vec2(12.9898, 78.233)))*43758.5453); if(f < e*e*0.62) discard; } }`); };                                           /* (rarear mais forte não serve: a casca continua fazendo sombra inteira e a pele descoberta fica numa faixa escura) */
  base.customProgramCacheKey = () => 'cabelo-base-5';
  o.material = base;
  if(!conchas){ base.color.copy(cor).multiplyScalar(1.5); base.roughness = 0.6; base.anisotropy = 0.4;
    /* A textura da casca tem um castanho fixo (0,20 · 0,13 · 0,085) e as mechas usam a cor de cabelo da pessoa: em cabelo
       escuro as mechas da testa ficavam pretas sobre casca castanha (uma "diadema"). A casca é tingida para dar o tom médio
       das mechas, um pouco abaixo (é o fundo). */
    if(corC && map) base.color.setRGB(corC.r*0.5/0.18, corC.g*0.5/0.117, corC.b*0.5/0.077); return; }   /* com cartões de fios o volume e o contorno vêm deles: a casca é só o fundo, no mesmo tom das mechas (mais escura, aparecia como faixa na testa) */
  const N = 7, H0 = 0.0028, H1 = 0.0085, nv = geo.attributes.position.count;                       /* altura dos fios: lateral → topo */
  /* todas as camadas numa malha só (uma chamada de desenho): atributo aCam = fração da camada */
  const g2 = new THREE.BufferGeometry(), copia = (nome, k) => { const a = geo.attributes[nome], arr = new Float32Array(a.count*a.itemSize*N);
    for(let c = 0; c < N; c++) arr.set(a.array, c*a.count*a.itemSize); g2.setAttribute(nome, new THREE.BufferAttribute(arr, a.itemSize)); };
  for(const nome of ['position', 'normal', 'uv', 'aBorda']) copia(nome);
  const cam = new Float32Array(nv*N); for(let c = 0; c < N; c++) cam.fill((c + 1)/N, c*nv, (c + 1)*nv); g2.setAttribute('aCam', new THREE.BufferAttribute(cam, 1));
  if(geo.index){ const ix = geo.index.array, out = new Uint32Array(ix.length*N); for(let c = 0; c < N; c++) for(let i = 0; i < ix.length; i++) out[c*ix.length + i] = ix[i] + c*nv; g2.setIndex(new THREE.BufferAttribute(out, 1)); }
  const mf = new THREE.MeshPhysicalMaterial({name:'cabelo_fios', color:cor.clone(), map, roughness:0.5, anisotropy:0.75, anisotropyRotation:0, side:THREE.DoubleSide});
  mf.onBeforeCompile = sh => { sh.uniforms.uMasc = {value:mascara};
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aBorda; attribute float aCam; varying float vCam; varying vec2 vUvF;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
  { float alto = smoothstep(1.62, 1.72, position.y), borda = smoothstep(0.0, 0.018, aBorda);
    transformed += normalize(objectNormal)*aCam*(${H0} + ${H1 - H0}*alto)*borda; vCam = aCam; vUvF = uv; }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uMasc; varying float vCam; varying vec2 vUvF;')
      .replace('#include <map_fragment>', `#include <map_fragment>
  { float f = texture2D(uMasc, vUvF*vec2(5.0, 2.0)).g; if(f < 0.12 + 0.6*vCam) discard; diffuseColor.rgb *= 0.8 + 0.35*vCam; }`); };
  mf.customProgramCacheKey = () => 'cabelo-fios-2';
  const c = new THREE.Mesh(g2, mf); c.castShadow = false; c.receiveShadow = true; c.userData.noPick = true; c.name = 'cabelo_fios'; o.add(c);
}
/* cartões de fios (scripts/cabelo_cartoes.py): tiras com textura de mecha e transparência. u = coluna (4 desenhos),
   v = número do cartão + posição ao longo do fio (0 raiz → 1 ponta). Duas texturas feitas aqui: tom dos fios e
   cobertura (fios de comprimentos diferentes: a raiz é cheia, a ponta desfia). Corte por transparência com a borda
   afiada pela derivada (não some nem engrossa com a distância) e cobertura por amostras onde há antisserrilhado. A
   normal vem da cabeça (não vira no verso do cartão), o brilho corre atravessado aos fios. */
let CARTAO_TEX = null;
function cartaoCabelo(m0){
  if(!CARTAO_TEX){ const W = 512, H = 1024, COLS = 4, cw = W/COLS;
    const fios = (g, tom) => { const R = PRNG(73);
      if(tom){ g.fillStyle = '#8c8c8c'; g.fillRect(0, 0, W, H); } else { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); }
      for(let c = 0; c < COLS; c++){ const x0 = c*cw + 6, x1 = (c + 1)*cw - 6, n = 70 + c*10;           /* muitos fios finos: com 30 grossos o cartão lia como tira riscada */
        g.save(); g.beginPath(); g.rect(c*cw + 1, 0, cw - 2, H); g.clip();
        if(!tom){ const gr = g.createLinearGradient(0, H, 0, H*0.72); gr.addColorStop(0, 'rgba(255,255,255,0.95)'); gr.addColorStop(1, 'rgba(255,255,255,0)');   /* raiz cheia */
          g.fillStyle = gr; g.fillRect(x0 + 6, H*0.72, x1 - x0 - 12, H*0.28);
          /* corpo da mecha: fios finos sozinhos somem de longe (a média da transparência cai abaixo do corte e o cartão
             inteiro é descartado depois da raiz — sobrava só uma faixa de cabelo na testa, o resto era a casca). */
          const gc = g.createLinearGradient(0, H, 0, 0); gc.addColorStop(0, 'rgba(255,255,255,0.72)'); gc.addColorStop(0.72, 'rgba(255,255,255,0.66)'); gc.addColorStop(0.92, 'rgba(255,255,255,0)');
          g.fillStyle = gc; g.fillRect(x0 + 14, 0, x1 - x0 - 28, H); }
        for(let k = 0; k < n; k++){ const x = x0 + 8 + R()*(x1 - x0 - 16), fim = R() < 0.45 ? 0.9 + R()*0.1 : 0.5 + R()*0.45, lw = 1.2 + R()*2.2, cv = (R() - 0.5)*12, v = 135 + R()*85;
          const yA = H, yB = H*(1 - fim), gr = g.createLinearGradient(0, yA, 0, yB);
          if(tom){ gr.addColorStop(0, `rgb(${v*0.9|0},${v*0.9|0},${v*0.9|0})`); gr.addColorStop(1, `rgb(${v|0},${v|0},${v|0})`); }
          else { gr.addColorStop(0, '#fff'); gr.addColorStop(0.8, '#fff'); gr.addColorStop(1, 'rgba(255,255,255,0.15)'); }
          g.strokeStyle = gr; g.lineWidth = tom ? lw*1.6 : lw; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, yA); g.quadraticCurveTo(x + cv, (yA + yB)/2, x + cv*0.6, yB); g.stroke(); }
        g.restore(); } };
    const tom = canvasTex(g => fios(g, true), 512, 1024), cob = canvasTex(g => fios(g, false), 512, 1024);
    for(const t of [tom, cob]){ t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; t.needsUpdate = true; } cob.colorSpace = THREE.NoColorSpace;
    CARTAO_TEX = {tom, cob}; }
  const cor = m0.color ? m0.color.clone() : new THREE.Color(0x2B1D14);
  { const L = 0.2126*cor.r + 0.7152*cor.g + 0.0722*cor.b; if(L > 0 && L < 0.045) cor.multiplyScalar(Math.min(3.5, 0.045/L)); }   /* cabelo muito escuro: na sombra virava mancha preta sem fio nenhum */
  const m = new THREE.MeshPhysicalMaterial({name:'cabelo_cartao', color:cor.clone().multiplyScalar(1.12), map:CARTAO_TEX.tom, alphaMap:CARTAO_TEX.cob, alphaTest:0.5, side:THREE.DoubleSide,
    roughness:0.66, anisotropy:0.45, anisotropyRotation:0, specularIntensity:0.32, envMapIntensity:0.2, alphaToCoverage:true});   /* brilho contido: de raspão (contorno do topo) o reflexo do céu virava chuvisco claro */
  m.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vUvK;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvUvK = uv;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vUvK;')
      .replace('#include <alphamap_fragment>', `#include <alphamap_fragment>
  { float kT = fract(vUvK.y), kId = floor(vUvK.y), kR = fract(sin(mod(kId, 8.0)*12.9898 + floor(vUvK.x*4.0)*78.233)*43758.5453);
    diffuseColor.rgb *= (0.90 + 0.2*kR)*mix(0.86, 1.0, smoothstep(0.0, 0.3, kT));                         /* tom quase igual entre mechas e raiz pouco mais escura: com contraste forte cada cartão aparecia como escama */
    if(kId > 7.5) diffuseColor.a *= smoothstep(0.02, 0.30, kT);                                           /* cartão da linha do cabelo: a raiz nasce transparente (a testa vira cabelo aos poucos) */
    { float kV = abs(dot(normalize(vNormal), normalize(vViewPosition))); diffuseColor.rgb *= mix(0.55, 1.0, smoothstep(0.0, 0.45, kV)); }   /* de raspão (contorno) o cabelo escurece: sem isso o contorno do topo chuviscava claro */
    diffuseColor.a *= 1.0 - smoothstep(0.93, 0.985, kT);
    diffuseColor.a = clamp((diffuseColor.a - 0.5)/max(fwidth(diffuseColor.a), 0.0001) + 0.5, 0.0, 1.0); }`)
      .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
  #ifdef DOUBLE_SIDED
    normal *= faceDirection;                                                                              /* desfaz a virada do verso: a normal é a da cabeça */
  #endif`); };
  m.customProgramCacheKey = () => 'cabelo-cartao-7'; return m; }
/* olhos desenhados pela margem de verdade (opc.olhos: a referência pela ROSTO_FORTE em avatar.js; as outras mulheres pela OLHOS_MULHER
   abaixo; os homens não passam por aqui). Sem opc.olhos a pele
   pinta o contorno dos cílios, o vinco e a dobra da pálpebra em elipses retas no meio do olho: na referência (olho maior, cantos
   que descem) o contorno parava antes do canto de fora, o de baixo caía ~2 mm abaixo da margem (lia como um vinco sob o
   olho) e no meio piscar a mancha ficava na pele de cima. Aqui, só para quem pede: o contorno de cima segue a margem pelo
   atributo _palp (graus até ela; acompanha o piscar) do canto de dentro até um pouco além do de fora, mais forte para fora;
   o de baixo, fino e só na metade de fora; o vinco segue a curva da margem (medida no _ref) em vez da elipse reta, com a
   pálpebra móvel um pouco mais clara; a olheira (relevo, rubor e a sombra do olho vivo) fica mais fraca e quente, como na
   arte (sombra leve logo sob a pálpebra de baixo, sem faixa cinza). As elipses antigas saem pelos pesos de opc.olhos.
   uOl0: olheira (olh, sobR do olho vivo, arco do rubor, olh2 do relevo); uOl1: vinco novo, dobra (pal), vinco reto, tampa;
   uOl2: órbita do relevo, contorno reto de cima e de baixo, sombra quente sob a pálpebra; uOl3: contorno de cima (força,
   largura em graus) e de baixo; uOl4: vinco (altura sobre a margem e meia largura, m), contorno de cima (o quanto engrossa
   para fora e onde acaba, em comprimentos do olho: 1 = o canto de fora); uOl5: a sombra da maquiagem na pálpebra (sem 'maq'
   na tabela, a dobra) e onde o contorno de cima chega à força toda (cilios.inicio; sem ele 0,05, junto ao canto de dentro). Os uniformes ficam em m.userData.uOl. */
/* o contorno dos cílios precisa da distância às margens: na referência vem do atributo _palp (graus sobre o globo); nas pessoas sem ele
   (GLB sem olho_vivo) vem do _ref, onde a borda do buraco do olho é a mesma em todo mundo (os vértices da margem têm o mesmo _ref
   em três modelos do gerador), convertida em graus (~0,21 mm por grau, globo de ~12 mm) */
const olhosGLSL = palp => `
  { float oT = (pA.x - 0.0170)/0.0293, oC = clamp(oT, 0.0, 1.0), oF = smoothstep(0.128, 0.136, pP.z);   /* 0 no canto de dentro → 1 no de fora (_ref) */
    float ySu = 1.623438 + 0.001*oC*(6.808 + oC*(11.565 - oC*(12.185 + 5.896*oC)));                         /* margens no _ref (ajuste na malha da referência; iguais nas outras) */
    float yIn = 1.624006 + 0.001*oC*(-22.775 + oC*(34.317 + oC*(-29.995 + 17.579*oC)));
    ${palp ? 'float dCs = vPalp.x, dCi = vPalp.y;' : 'float oMd = 0.5*(ySu + yIn), dCs = pP.y >= oMd ? max(pP.y - ySu, 0.0)/0.00021 : 40.0, dCi = pP.y < oMd ? max(yIn - pP.y, 0.0)/0.00021 : 40.0;'}
    float oL = smoothstep(-0.12, 0.10, oT)*(1.0 - smoothstep(1.04, 1.25, oT))*oF;
    float yV = ySu + uOl4.x*(0.6 + 0.4*sin(3.1416*oC)), dV = (pP.y - yV)/uOl4.y;                            /* vinco: paralelo à margem, mais baixo nos cantos */
    pc *= mix(vec3(1.0), vec3(0.80, 0.64, 0.58), clamp(exp(-dV*dV)*oL*uOl1.x, 0.0, 1.0));
    pc *= 1.0 + uOl1.w*smoothstep(ySu + 0.0003, ySu + 0.0014, pP.y)*(1.0 - smoothstep(yV - 0.0022, yV - 0.0006, pP.y))*oL;   /* pálpebra móvel: um pouco mais clara */
    float sB = exp(-pow((pP.y - yIn + 0.0030)/0.0026, 2.0))*smoothstep(0.0, 0.3, oT)*(1.0 - smoothstep(0.95, 1.15, oT))*oF;
    pc *= mix(vec3(1.0), vec3(0.93, 0.85, 0.82), clamp(sB*uOl2.w, 0.0, 1.0));                               /* sombra quente logo sob a pálpebra de baixo */
    float lw = uOl3.y*(0.75 + uOl4.z*oC*oC), cl = (1.0 - smoothstep(0.3*lw, lw, dCs))*smoothstep(uOl5.y - 0.1, uOl5.y, oT)*(1.0 - smoothstep(1.0, uOl4.w, oT))*mix(0.55, 1.0, smoothstep(0.15, 0.85, oT))*oF;
    pc = mix(pc, vec3(0.035, 0.020, 0.015), clamp(cl*uOl3.x, 0.0, 0.92));                                    /* contorno dos cílios de cima, de canto a canto, mais grosso para fora */
    float cb = (1.0 - smoothstep(0.3*uOl3.w, uOl3.w, dCi))*smoothstep(0.2, 0.6, oT)*(1.0 - smoothstep(0.97, 1.07, oT))*oF;
    pc = mix(pc, pc*vec3(0.50, 0.38, 0.34), clamp(cb*uOl3.z, 0.0, 1.0)); }                                   /* e os de baixo, fino, na metade de fora */`;
function olhosNoShader(fs, palp){ const troca = (de, para) => { if(!fs.includes(de)) { console.warn('olhos: trecho do shader não achado', de.slice(0, 60)); return; } fs = fs.replace(de, para); };
  troca('uniform float uBarba,', 'uniform vec4 uOl0, uOl1, uOl2, uOl3, uOl4, uOl5;\nuniform float uBarba,');
  troca('pc *= 1.0 - olh*0.12 - pal*0.12;', 'pc *= 1.0 - olh*0.12*uOl0.x - pal*0.12*uOl1.y;');
  troca('pc *= 1.0 - 0.34*pElip(pA, vec3(0.0328, 1.6338, 0.141)', 'pc *= 1.0 - 0.34*uOl1.z*pElip(pA, vec3(0.0328, 1.6338, 0.141)');
  troca('- 0.07*sobR + 0.06*tampa', '- 0.07*uOl0.y*sobR + 0.06*tampa');
  troca('clamp(cil*0.85 + cilI*0.35, 0.0, 0.9));', 'clamp(cil*0.85*uOl2.y + cilI*0.35*uOl2.z, 0.0, 0.9));' + olhosGLSL(palp));
  troca('pal*0.55*uMaq); }', 'pal*0.55*uMaq*uOl5.x); }');                                                    /* sombra da maquiagem na pálpebra (uOl5.x: na referência = dobra) */
  troca('pc *= mix(vec3(1.0), vec3(0.92, 0.86, 0.90), clamp(rOl, 0.0, 1.0)*uRubor);', 'pc *= mix(vec3(1.0), vec3(0.94, 0.87, 0.85), clamp(rOl*uOl0.z, 0.0, 1.0)*uRubor);');   /* o arco da olheira, mais quente */
  troca('float esc = orb*0.75 + cin*0.6 + olh2*0.35', 'float esc = orb*0.75*uOl2.x + cin*0.6 + olh2*0.35*uOl0.w');
  return fs; }
function olhosPele(m, O){ const V4 = a => ({ value:new THREE.Vector4(...a) }), ol = O.olheira, pa = O.palpebra, ci = O.cilios, palp = !!m.userData.palp;
  const U = m.userData.uOl = [V4(ol), V4([pa.vinco[0], pa.dobra, pa.vincoReto, pa.tampa]), V4([pa.orbita, ci.reto[0], ci.reto[1], ol[4] || 0]), V4([ci.cima[0], ci.cima[1], ...ci.baixo]), V4([pa.vinco[1], pa.vinco[2], ci.cima[2], ci.cima[3]]),
    V4([pa.maq == null ? pa.dobra : pa.maq, ci.inicio == null ? 0.05 : ci.inicio, 0, 0])];
  const ant = m.onBeforeCompile, k0 = m.customProgramCacheKey;
  m.onBeforeCompile = (sh, r) => { ant(sh, r); U.forEach((u, i) => { sh.uniforms['uOl' + i] = u; }); sh.fragmentShader = olhosNoShader(sh.fragmentShader, palp); };
  m.customProgramCacheKey = () => k0() + 'o2'; }                                                         /* (o 'p' de _palp já vem na chave da pele) */
/* olhos das mulheres (perfil 'mulher' sem olhos próprios na ROSTO_FORTE): o desenho da referência (contorno dos cílios pela margem até
   o canto de fora, vinco que segue a margem, olheira mais leve e quente), um pouco mais contido (sem olho vivo nem rubor, o
   relevo pesa mais nelas). A maquiagem de cada uma fica com a força que tem (maq 1) e o contorno dos cílios com a força do
   antigo (0,85 no meio). Pela idade (extras 'idade'), a olheira, o vinco, a dobra e a órbita voltam para perto do que eram
   (olheira e vinco mais presentes que na referência, sem rejuvenescer quem é mais velha); a idade não mexe nos cílios. Ajuste por
   pessoa em OLHOS_PESSOA (mesmas chaves, só o que muda). Os campos são os da ROSTO_REFERENCIA.olhos (avatar.js). */
const OLHOS_MULHER = { olheira:[0.35, 0.35, 0.3, 0.3, 0.25], palpebra:{ vinco:[0.55, 0.0048, 0.0008], dobra:0.35, vincoReto:0, tampa:0.05, orbita:0.45, maq:1 },
  cilios:{ cima:[0.9, 2.8, 1.8, 1.03], baixo:[0.4, 2.2], reto:[0, 0], inicio:0.2 } };   /* o contorno começa onde começam os fios (sem _palp, antes deles ficava um risco solto até a carúncula) e acaba no canto */
const OLHOS_PESSOA = {};
function olhosMulher(nome, idade = 0){ const P = OLHOS_PESSOA[nome] || {}, B = OLHOS_MULHER, a = Math.min(1, Math.max(0, +idade || 0)), sobe = (v, k) => v + (1 - v)*k*a;
  const pa = Object.assign({}, B.palpebra, P.palpebra), ci = Object.assign({}, B.cilios, P.cilios), ol = (P.olheira || B.olheira).map((v, i) => i === 4 ? v*(1 + a) : sobe(v, 0.8));
  pa.vinco = [pa.vinco[0] + (1 - pa.vinco[0])*0.8*a, pa.vinco[1], pa.vinco[2]*(1 + 0.6*a)]; pa.dobra = sobe(pa.dobra, 0.7); pa.orbita = sobe(pa.orbita, 0.7); pa.tampa *= 1 - a;
  return { olheira:ol, palpebra:pa, cilios:ci }; }
/* íris: UV projetada no plano da íris (eixo = centro do globo → centro da íris) e desenho radial */
function olhosPessoa(root, palp, curva, cilF = 1, esclera = null, ov = 0){
  /* sombra da pálpebra no globo (branco, íris e pupila): a pálpebra de cima tampa a luz do céu logo abaixo da margem — faixa
     escura de ~3 mm que esmaece para baixo; a de baixo, uma sombra fraca. As margens vêm do GLB (extras 'palpebra' = graus
     sobre o globo no meio do olho; sem elas, +12°/−22°). O canto de dentro do branco é rosado (carúncula). Sem isso o olho
     parece um adesivo: branco igual de cima a baixo. */
  const yS = Math.sin(((palp && palp[0] != null ? palp[0] : 12))*Math.PI/180), yI = Math.sin(((palp && palp[1] != null ? palp[1] : -22))*Math.PI/180);
  /* Cílios pintados no globo (riscos pendurados na margem da pálpebra) foram tentados e tirados: a margem só é conhecida com
     confiança no meio do olho, e riscos sobre o branco leem como sujeira, não como cílio. Cílio de verdade pede malha presa à
     pálpebra, com as mesmas formas de piscar. uGiro desfaz o giro do olhar: a sombra fica com a pálpebra, não com o globo. */
  const giro = root.userData.giroOlho || (root.userData.giroOlho = new THREE.Matrix3());
  /* olho vivo (extras 'olho_vivo', 0..1; desligado = como antes): a sombra de contato segue a margem das pálpebras de canto a
     canto (curva 'palpebra_curva', reamostrada em 13 colunas de x/raio −1,2…1,2, já na altura do globo), mais larga e macia;
     o branco ganha degradê (mais escuro e quente nos cantos e junto às margens) e um aro escuro em volta da íris (limbo),
     que funde a borda da íris no branco; a íris fica mais funda (aro escuro, miolo que acende embaixo); o reflexo vira um
     ponto pequeno de borda macia com halo, menos estourado. */
  const PC = []; { const cv = []; if(ov > 0 && curva && curva.length >= 9) for(let i = 0; i + 2 < curva.length; i += 3) cv.push([curva[i], curva[i + 1], curva[i + 2]]);
    for(let k = 0; k < 13; k++){ const u = -1.2 + 2.4*k/12, h = Math.sqrt(Math.max(0, 1 - u*u)); let t = yS, b = yI;
      if(cv.length){ const a0 = cv[0], a1 = cv[cv.length - 1], lo = a0[0] < a1[0] ? a0 : a1, hi = a0[0] < a1[0] ? a1 : a0;
        if(u <= lo[0] || u >= hi[0]){ const e = u <= lo[0] ? lo : hi, f = Math.max(0, 1 - Math.abs(u - e[0])/0.35), m = (e[1] + e[2])/2; t = m + (e[1] - m)*f; b = m + (e[2] - m)*f; }
        else for(let j = 0; j + 1 < cv.length; j++){ const p0 = cv[j], p1 = cv[j + 1]; if((u - p0[0])*(u - p1[0]) <= 0 && p0[0] !== p1[0]){ const f = (u - p0[0])/(p1[0] - p0[0]); t = p0[1] + (p1[1] - p0[1])*f; b = p0[2] + (p1[2] - p0[2])*f; break; } } }
      PC.push(new THREE.Vector2(t*h, b*h)); } }
  const sombraOlho = (mat, cE, rE, chave) => { const ant = mat.onBeforeCompile;
    mat.onBeforeCompile = (sh, r) => { if(ant) ant(sh, r); sh.uniforms.uOC = {value:cE}; sh.uniforms.uOR = {value:rE}; sh.uniforms.uPal = {value:new THREE.Vector3(yS, yI, cE.x >= 0 ? -1 : 1)};
      sh.uniforms.uGiro = {value:giro}; sh.uniforms.uPC = {value:PC}; sh.uniforms.uOV = {value:ov}; sh.uniforms.uAxO = {value:mat.userData.eixo || new THREE.Vector3(0, 0, 1)}; sh.uniforms.uLim = {value:mat.userData.lim || new THREE.Vector2(0.89, 0.0)};
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOL = position;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vOL; uniform vec3 uOC; uniform float uOR; uniform vec3 uPal; uniform mat3 uGiro; uniform vec2 uPC[13]; uniform float uOV; uniform vec3 uAxO; uniform vec2 uLim;`)
        .replace('#include <color_fragment>', `#include <color_fragment>
  { vec3 q = uGiro*((vOL - uOC)/uOR); float mS = uPal.x, mI = uPal.y;
    if(uOV > 0.0){ float uc = clamp(-q.x*uPal.z, -1.2, 1.2), fk = (uc + 1.2)/0.2; int k0 = int(clamp(floor(fk), 0.0, 11.0)); vec2 mg = mix(uPC[k0], uPC[k0 + 1], clamp(fk - float(k0), 0.0, 1.0));
      mS = mix(mS, mg.x, uOV); mI = mix(mI, mg.y, uOV); }
    float sC = smoothstep(mS - 0.36, mS - 0.03, q.y), sB = 1.0 - smoothstep(mI + 0.02, mI + 0.2, q.y);
    if(uOV > 0.0){ float ab = max(0.02, mS - mI);
      float cC = smoothstep(mS - 0.30 - 0.25*ab, mS - 0.01, q.y), cB = 1.0 - smoothstep(mI + 0.01, mI + 0.12 + 0.12*ab, q.y);   /* contato: a pálpebra de cima tampa a luz numa faixa larga e macia; a de baixo, estreita */
      float lado = smoothstep(0.28, 0.9, abs(q.x));
      vec3 som = vec3(1.0) - vec3(0.52, 0.56, 0.58)*cC*cC*(0.55 + 0.45*cC) - vec3(0.22, 0.26, 0.28)*cB*cB;
      diffuseColor.rgb *= mix(vec3(1.0), som, uOV)*(1.0 - 0.26*lado*uOV);
      ${chave === 'e' ? `diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(1.0, 0.88, 0.83), 0.5*lado*uOV);   /* cantos mais quentes */
      float cl = dot(normalize(vOL - uOC), uAxO), lb = smoothstep(uLim.x - 0.035, uLim.x - 0.002, cl);   /* limbo: o branco escurece e esquenta junto à íris */
      diffuseColor.rgb *= mix(vec3(1.0), vec3(0.66, 0.60, 0.56), lb*0.6*uOV);
      diffuseColor.rgb *= 1.0 + uOV*(0.07*(1.0 - lado)*(1.0 - cC) - 0.06*smoothstep(0.1, -0.5, q.y));   /* meio do branco, fora da sombra, um pouco mais claro */` : ''}
      ${chave === 'i' ? `float cl = dot(normalize(vOL - uOC), uAxO), ti = clamp((cl - uLim.x)/max(1e-3, 1.0 - uLim.x), 0.0, 1.0);   /* íris: aro escuro na borda, fundindo com o limbo */
      diffuseColor.rgb *= mix(1.0, 0.42 + 0.58*smoothstep(0.0, 0.22, ti), uOV);` : ''} }
    else diffuseColor.rgb *= (1.0 - 0.62*sC*sC)*(1.0 - 0.22*sB)*(1.0 - 0.3*smoothstep(0.35, 0.8, abs(q.x)));
    ${chave === 'e' ? 'diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb*vec3(1.0, 0.70, 0.66), (0.55 - 0.15*uOV)*smoothstep(0.42, 0.78, q.x*uPal.z));' : ''}
 }`); };
    mat.customProgramCacheKey = () => 'olho-sombra-5' + chave + (cE.x >= 0 ? 'L' : 'R'); };
  /* reflexo de luz (íris e pupila): um ponto claro às 10 horas e um menor, fraco, do lado oposto — é o que dá vida ao olho.
     Pintado na cor (não emite: de noite apaga com a luz) e preso ao globo, acompanha o olhar. Na íris, o lado de baixo
     clareia (a luz atravessa a córnea e acende o lado oposto): dá fundo ao que era um disco chapado. */
  const brilhoOlho = (mat, cE, rE, eixo, iris) => { const ant = mat.onBeforeCompile, k0 = mat.customProgramCacheKey ? mat.customProgramCacheKey() : '';
    const d1 = eixo.clone().add(ov > 0 ? new THREE.Vector3(0.15, 0.13, 0) : new THREE.Vector3(0.20, 0.25, 0)).normalize(), d2 = eixo.clone().add(new THREE.Vector3(-0.16, -0.20, 0)).normalize();
    mat.onBeforeCompile = (sh, r) => { if(ant) ant(sh, r); sh.uniforms.uBC = {value:cE}; sh.uniforms.uB1 = {value:d1}; sh.uniforms.uB2 = {value:d2}; sh.uniforms.uBE = {value:eixo};
      if(!/varying vec3 vOB/.test(sh.vertexShader)) sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOB;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOB = position;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOB; uniform vec3 uBC, uB1, uB2, uBE;')
        .replace('#include <color_fragment>', `#include <color_fragment>
  { vec3 qb = normalize(vOB - uBC);
    ${iris ? 'float bx = dot(qb - uBE*dot(qb, uBE), vec3(0.0, 1.0, 0.0)); diffuseColor.rgb *= 1.0 + 0.55*smoothstep(0.05, -0.32, bx) - 0.12*smoothstep(0.0, 0.3, bx);' : ''}
    ${ov > 0 ? `float c1 = dot(qb, uB1), b1 = smoothstep(0.9982, 0.9995, c1), h1 = smoothstep(0.991, 0.9988, c1), b2 = smoothstep(0.9988, 0.9995, dot(qb, uB2));   /* reflexo macio: miolo pequeno, halo fraco */
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.5), clamp(b1*0.62 + h1*0.12 + b2*0.10, 0.0, 1.0));` : `float b1 = smoothstep(0.9968, 0.9986, dot(qb, uB1)), b2 = smoothstep(0.9986, 0.9994, dot(qb, uB2));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(2.4), clamp(b1*0.9 + b2*0.22, 0.0, 1.0));`} }`); };
    mat.customProgramCacheKey = () => k0 + 'brilho-2' + (iris ? 'i' : 'p') + (ov > 0 ? 'v' : '') + (cE.x >= 0 ? 'L' : 'R'); };
  const irisTex = {};
  const desenho = cor => irisTex[cor.getHexString()] || (irisTex[cor.getHexString()] = canvasTex((g, w, h) => { const R = PRNG(91), cx = w/2, cy = h/2, rr = w/2;
    const c0 = cor.clone().convertLinearToSRGB(), hx = (k, a = 1) => `rgba(${Math.min(255, c0.r*255*k)|0},${Math.min(255, c0.g*255*k)|0},${Math.min(255, c0.b*255*k)|0},${a})`;
    g.fillStyle = hx(1); g.fillRect(0, 0, w, h);
    const gr = g.createRadialGradient(cx, cy, 0, cx, cy, rr); gr.addColorStop(0, hx(0.5)); gr.addColorStop(0.3, hx(1.55)); gr.addColorStop(0.5, hx(1.15)); gr.addColorStop(0.82, hx(0.95)); gr.addColorStop(0.93, hx(0.45)); gr.addColorStop(1, hx(0.3));
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
    for(let k = 0; k < 420; k++){ const a = R()*Math.PI*2, r0 = rr*(0.28 + R()*0.2), r1 = rr*(0.6 + R()*0.35), cl = R() < 0.5;   /* fibras radiais */
      g.strokeStyle = cl ? hx(1.9, 0.18) : hx(0.45, 0.22); g.lineWidth = 0.6 + R()*1.4; g.beginPath(); g.moveTo(cx + Math.cos(a)*r0, cy + Math.sin(a)*r0);
      const a2 = a + (R() - 0.5)*0.12; g.lineTo(cx + Math.cos(a2)*r1, cy + Math.sin(a2)*r1); g.stroke(); }
    for(let k = 0; k < 30; k++){ const a = R()*Math.PI*2, r0 = rr*(0.5 + R()*0.3); g.fillStyle = hx(0.4, 0.25); g.beginPath(); g.arc(cx + Math.cos(a)*r0, cy + Math.sin(a)*r0, 1.5 + R()*3, 0, 7); g.fill(); }   /* criptas */
  }, 256, 256));
  const olhos = new Map();
  root.traverse(o => { if(!o.isMesh || !o.material) return; const n = o.material.name; if(!/esclera|iris|pupila/.test(n)) return;
    const k = o.parent ? o.parent.uuid : o.uuid; if(!olhos.has(k)) olhos.set(k, {}); olhos.get(k)[n.replace(/\d+$/, '')] = o; });
  for(const ol of olhos.values()){
    const centro = o => { o.geometry.computeBoundingSphere(); return o.geometry.boundingSphere.center.clone().applyMatrix4(o.matrix); };
    if(ol.esclera){ const m0 = ol.esclera.material, gE = ol.esclera.geometry; gE.computeBoundingSphere(); const cE = gE.boundingSphere.center.clone(), rE = gE.boundingSphere.radius;
      const me = new THREE.MeshPhysicalMaterial({name:m0.name, color:new THREE.Color(esclera || 0xE2DCD2), roughness:ov > 0 ? 0.4 : 0.32, clearcoat:ov > 0 ? 0.7 : 1, clearcoatRoughness:ov > 0 ? 0.08 : 0.04, envMap:envTex || null, envMapIntensity:(esclera ? 0.45 : 0.8)*(ov > 0 ? 0.6 : 1)});   /* esclera: cor do GLB quando ele pede (extras 'esclera') */
      me.userData.eixo = new THREE.Vector3(0, 0, 1); me.userData.lim = new THREE.Vector2(0.89, 0);
      sombraOlho(me, cE, rE, 'e'); ol.esclera.material = me; ol.cE = cE; ol.rE = rE; }
    if(ol.iris && ol.esclera){ const gI = ol.iris.geometry, P = gI.attributes.position, ci = new THREE.Vector3(), e = centro(ol.esclera).applyMatrix4(ol.iris.matrix.clone().invert());
      for(let i = 0; i < P.count; i++) ci.add(new THREE.Vector3().fromBufferAttribute(P, i)); ci.divideScalar(P.count);
      const ax = ci.clone().sub(e).normalize(), u = new THREE.Vector3().crossVectors(ax, Math.abs(ax.y) < 0.9 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0)).normalize(), v = new THREE.Vector3().crossVectors(ax, u);
      let rM = 1e-6; const d = new THREE.Vector3(); for(let i = 0; i < P.count; i++){ d.fromBufferAttribute(P, i).sub(ci); rM = Math.max(rM, Math.hypot(d.dot(u), d.dot(v))); }
      const uv = new Float32Array(P.count*2); for(let i = 0; i < P.count; i++){ d.fromBufferAttribute(P, i).sub(ci); uv[2*i] = 0.5 + 0.5*d.dot(u)/rM; uv[2*i + 1] = 0.5 + 0.5*d.dot(v)/rM; }
      gI.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); const m0 = ol.iris.material;
      ol.iris.material = new THREE.MeshPhysicalMaterial({name:m0.name, color:0xffffff, map:desenho(m0.color), roughness:0.4, clearcoat:1, clearcoatRoughness:ov > 0 ? 0.14 : 0.03, envMap:envTex || null, envMapIntensity:ov > 0 ? 0.55 : 1.0});
      if(ov > 0 && ol.cE){ const mi = ol.esclera.matrix.clone().invert().multiply(ol.iris.matrix), cS = ol.cE, axS = ax.clone().transformDirection(mi); let cm = 1;   /* eixo e borda da íris no espaço da esclera (limbo) */
        const q3 = new THREE.Vector3(); for(let i = 0; i < P.count; i++){ q3.fromBufferAttribute(P, i).applyMatrix4(mi).sub(cS).normalize(); cm = Math.min(cm, q3.dot(axS)); }
        ol.esclera.material.userData.eixo.copy(axS); ol.esclera.material.userData.lim.set(cm, 0); ol.iris.material.userData.eixo = axS.clone().transformDirection(mi.clone().invert()); ol.iris.material.userData.lim = new THREE.Vector2(cm, 0); }
      if(ol.cE){ const cI = ol.cE.clone().applyMatrix4(ol.esclera.matrix).applyMatrix4(ol.iris.matrix.clone().invert()); sombraOlho(ol.iris.material, cI, ol.rE, 'i'); brilhoOlho(ol.iris.material, cI, ol.rE, ax, true); ol.cI = cI; ol.ax = ax; } }
    if(ol.pupila){ const m0 = ol.pupila.material; ol.pupila.material = new THREE.MeshPhysicalMaterial({name:m0.name, color:0x050505, roughness:0.3, clearcoat:1, clearcoatRoughness:ov > 0 ? 0.14 : 0.02, envMap:envTex || null, envMapIntensity:ov > 0 ? 0.55 : 1.0});
      if(ol.cI) brilhoOlho(ol.pupila.material, ol.cI, ol.rE, ol.ax, false); }
  }
}
function realcarPessoa(root, cores = {}, opc = {}){
  if(opc.ambiente) envTex = opc.ambiente;
  const troca = new Map(); let corSob = null, temPele = false;
  root.traverse(o => { if(!o.isMesh || !o.material) return; for(const m0 of [].concat(o.material)){ if(!m0) continue;
    if(m0.name === 'sobrancelha' && m0.color) corSob = m0.color.clone(); if(m0.name === 'pele') temPele = true; } });
  if(cores.sobrancelha) corSob = new THREE.Color(cores.sobrancelha); else if(cores.cabelo) corSob = new THREE.Color(cores.cabelo).multiplyScalar(0.9);   /* acompanha o cabelo */
  root.traverse(o => { if(!o.isMesh || !o.material) return; const ms = [].concat(o.material);
    const pano = /^pano_/.test(o.name);                                                           /* peça de pano de verdade (roupa_pano.py): já vem com caimento, não passa pela calça/camiseta retas */
    if(!pano && ms.some(m0 => m0 && m0.name === 'calca') && !o.geometry.userData.calcaReta){ o.geometry.userData.calcaReta = true; try{ calcaReta(o.geometry); }catch(e){ console.warn('calça:', e && e.message); } }
    if(!pano && ms.some(m0 => m0 && m0.name === 'camisa') && !o.geometry.userData.camisaReta){ o.geometry.userData.camisaReta = true; try{ camisaReta(o); }catch(e){ console.warn('camisa:', e && e.message); } }
    if(ms.some(m0 => m0 && /^(camisa|calca)$/.test(m0.name)) && !o.geometry.attributes.aBorda){ try{ bordaPessoa(o.geometry); }catch(e){ o.geometry.setAttribute('aBorda', new THREE.BufferAttribute(new Float32Array(o.geometry.attributes.position.count).fill(1), 1)); } }
    const nv = ms.map(m0 => { if(!m0 || !m0.name) return m0; if(troca.has(m0)) return troca.get(m0); let m = null;
      if(m0.name === 'pele'){ m = pelePessoa(m0, !!cores.pele, opc); m.userData.cabelo = true; m.userData.corSob = corSob; m.userData.ref = !!o.geometry.attributes._ref; m.userData.ao = !!o.geometry.attributes._ao; m.userData.palp = !!o.geometry.attributes._palp; if(opc.olhos) olhosPele(m, opc.olhos); }
      else if(opc.roupa !== false && (m0.name === 'camisa' || m0.name === 'calca')) m = tecidoPessoa(m0, m0.name === 'calca' ? 'jeans' : 'malha', opc.esc || 1, !!o.geometry.attributes._ao);
      else if(opc.roupa !== false && /^tenis_|^meia$/.test(m0.name)) m = tenisPessoa(m0);
      else if(m0.name === 'cabelo_cartao'){ m = cartaoCabelo(m0); o.castShadow = false; o.receiveShadow = true; }
      if(m){ troca.set(m0, m); return m; } return m0; });
    o.material = Array.isArray(o.material) ? nv : nv[0];
    if(temPele && ms.length === 1 && ms[0] && ms[0].name === 'sobrancelha') o.visible = false; });   /* a pele pinta a sobrancelha: a faixa do GLB é só reserva */
  try{ olhosPessoa(root, opc.palp, opc.palpC, opc.cilios == null ? 1 : opc.cilios, opc.esclera || null, opc.olhoV || 0); }catch(e){ console.warn('olhos da pessoa:', e && e.message); }
  const cab = [], peles = []; root.traverse(o => { if(o.isMesh && o.material && o.material.name === 'cabelo') cab.push(o); if(o.isMesh && o.material && o.material.name === 'pele') peles.push(o); });
  try{ root.updateMatrixWorld(true); const bw = [];                                                /* raiz do cabelo na pele: degradê junto à linha do cabelo */
    for(const o of cab){ const pts = bordaPessoa(o.geometry); for(const q of pts) bw.push(new THREE.Vector3(...q).applyMatrix4(o.matrixWorld)); }
    for(const o of peles){ const P = o.geometry.attributes.position, a = new Float32Array(P.count), v = new THREE.Vector3();
      for(let i = 0; i < P.count; i++){ if(P.getY(i) < 1.45 || !bw.length){ a[i] = 0; continue; } v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld); let m = 1e9;
        for(const q of bw){ const d2 = v.distanceToSquared(q); if(d2 < m) m = d2; } a[i] = Math.max(0, 1 - Math.sqrt(m)/(opc.raiz || 0.024)); }
      o.geometry.setAttribute('aCabelo', new THREE.BufferAttribute(a, 1)); } }catch(e){ console.warn('raiz do cabelo:', e && e.message); }
  let temCartoes = false, corCart = null; root.traverse(o => { if(o.isMesh && o.material && o.material.name === 'cabelo_cartao'){ temCartoes = true; corCart = o.material.color; } });
  for(const o of cab) try{ cabeloPessoa(o, !temCartoes, corCart); }catch(e){ console.warn('cabelo da pessoa:', e && e.message); }
}
/* configurar({ olhosMulher, olhosPessoa }): o desenho de olhos padrão das mulheres (mesmas chaves de OLHOS_MULHER; o que vier
   substitui) e os ajustes por pessoa ({ nome:{ olheira, palpebra, cilios } }, só o que muda) */
function configurar(o = {}){ if(o.olhosMulher) Object.assign(OLHOS_MULHER, o.olhosMulher); if(o.olhosPessoa) Object.assign(OLHOS_PESSOA, o.olhosPessoa);
  return { olhosMulher:OLHOS_MULHER, olhosPessoa:Object.keys(OLHOS_PESSOA) }; }
window.PESSOA = { realcar:realcarPessoa, olhosMulher, configurar };
})();
