/* ===== A boca de quem fala =====
   bocaFala(D, dt, aleatorio) → { abre, bico, estica, aperta, morde } (0..1), o mesmo objeto a cada quadro.
   D é o estado de apresentação de quem fala (dialogo.js monta): D.escreve (a escrita da página, escrita.js), D.fala (o relógio da
   boca, criado aqui), D.voz (a voz gravada da página, voz.js; opcional) e D.tom (a emoção da frase, emocao.js; opcional).
   A página é dita no ritmo da fala, num relógio próprio, e não no da escrita (62 letras/s, rápida demais para a boca): o texto
   vira sílabas e a boca diz uma a uma, ~6 por segundo (0,13–0,18 s; a última antes de uma pausa dura 30% a mais), parando
   0,12 s na vírgula e 0,28 s no ponto. Se a escrita acaba antes, a boca continua até o fim da página (no máximo 2 s depois do
   texto inteiro) e fecha. Cada sílaba tem o ataque e a vogal (silabas.js) e no fim já vai para o ataque da seguinte
   (coarticulação; não atravessa pausa). Os pesos seguem o alvo suavizados (~30 ms), com um sorteio de força por sílaba.
   Com voz gravada (D.voz), as mesmas formas e a mesma suavização, mas no tempo do áudio e com a força pelo envelope.
   O sorteio vem de `aleatorio` (padrão Math.random): com um gerador de semente, o resultado se repete. */
import { silabas, pesosFala, BOCA0 } from './silabas.js';
const { min, max, floor } = Math;

/* a boca pela gravação: a sílaba de agora (a forma chega 40 ms antes do som), o ataque até a vogal, a vogal (a segunda do ditongo
   na segunda metade) e, no fim, já o ataque da seguinte se ela vem logo; num vão maior, repouso (F.espera). Devolve o alvo; a força
   vai em F.amp (pelo envelope do som) */
export function vozBoca(F, V){ const t = V.t + 0.04, s3 = V.R.s, S = F.S, n = S.length; F.espera = 0; F.tFim = 0; F.amp = 1;
  if(!V.vivo) return BOCA0;
  while(F.k + 1 < n && s3[3*(F.k + 1)]/100 <= t) F.k++;
  if(F.k < 0) return BOCA0;
  if(V.fim || F.k >= n - 1 && t >= s3[3*n - 1]/100){ F.k = n; return BOCA0; }
  const j = 3*F.k, tv = s3[j + 1]/100, t1 = s3[j + 2]/100, s = S[F.k], nx = S[F.k + 1], tn = nx ? s3[j + 3]/100 : 1e9;
  F.amp = min(1.1, 0.35 + 0.85*(V.env[min(V.env.length - 1, floor(V.t*100))] || 0));
  if(t < tv) return s.o;
  if(t < t1) return s.v2 && t - tv > 0.5*(t1 - tv) ? s.v2 : nx && tn - t1 < 0.1 && t > t1 - 0.03 ? nx.o : s.v;
  if(nx && tn - t1 < 0.12) return nx.o;
  F.espera = 1; return BOCA0; }

export function bocaFala(D, dt, aleatorio = Math.random){ const E = D.escreve; let F = D.fala;
  if(E && (!F || F.E !== E)) F = D.fala = { E, S:silabas(E.txt), k:-1, u:1, dur:1, amp:1, espera:0, pausou:false, tFim:0, out:F ? F.out : { ...BOCA0 } };   /* página nova: recomeça */
  if(!F) return BOCA0;
  let alvo = BOCA0; const S = F.S, V = D.voz && D.voz.E === F.E ? D.voz : null;
  if(V) alvo = vozBoca(F, V);                                                                         /* com a voz gravada: o relógio é o do áudio */
  else { if(!E || E.c >= E.total) F.tFim += dt;
  if(F.k < S.length && F.tFim < 2){
    if(F.espera > 0) F.espera -= dt;                                                                  /* pausa da pontuação: boca em repouso */
    else if((F.u += dt/F.dur) >= 1){ const s0 = S[F.k];
      if(s0 && s0.pausa && !F.pausou){ F.espera = s0.pausa; F.pausou = true; }
      else { F.k++; F.pausou = false; F.u = 0; const s = S[F.k]; F.dur = (0.13 + aleatorio()*0.05)*(s && (s.pausa || F.k === S.length - 1) ? 1.3 : 1); F.amp = 0.65 + aleatorio()*0.35; } }
    const s = S[F.k];
    if(s && E && s.i > E.c + 1) F.u = min(F.u, 0.2);                                                  /* (a fala não passa na frente da escrita) */
    if(s && !(F.espera > 0)){ const u = F.u, nx = s.pausa ? null : S[F.k + 1];
      alvo = u < 0.28 ? s.o : u < (s.v2 ? 0.55 : 0.78) ? s.v : s.v2 && u < 0.8 ? s.v2 : nx ? nx.o : BOCA0; } } }
  const k = 1 - Math.exp(-dt/0.03), O = F.out, f = alvo === BOCA0 ? 1 : F.amp, g = 0.8 + 0.2*f;
  if(D.tom) return bocaTom(D.tom, F, alvo, f, g, k, dt);                                             /* fala com tom (emocaoFala, abaixo): a boca menos mecânica */
  O.abre += ((alvo === BOCA0 ? 0 : 0.05 + 0.85*alvo.abre*f) - O.abre)*k;
  O.bico += (alvo.bico*g - O.bico)*k; O.estica += (alvo.estica*g - O.estica)*k; O.aperta += (alvo.aperta - O.aperta)*k; O.morde += (alvo.morde - O.morde)*k;
  return O; }

/* a boca na fala com tom (D.tom): a mesma forma e o mesmo tempo, mas a força varia com a tônica (pesosFala), dentro da palavra a
   boca não fecha entre as sílabas (num t, d, n, l, r, s fica ~40% da vogal de antes; m, b, p e f, v ainda fecham), no fim da frase
   ela relaxa devagar (~90 ms em vez de 30) e, no tom alegre, fala sorrindo (os cantos um pouco esticados e menos bico) */
export function bocaTom(T, F, alvo, f, g, k, dt){ const O = F.out, S = F.S, W = F.pesos || (F.pesos = pesosFala(S, F.E.txt));
  const s0 = S[F.k], ka = alvo === BOCA0 ? -1 : s0 && (alvo === s0.o || alvo === s0.v || alvo === s0.v2) ? F.k : F.k + 1, w = W[ka], ri = T.fala || 0;
  let ab = alvo === BOCA0 ? 0 : 0.05 + 0.85*alvo.abre*f*(w ? w.p : 1);
  if(w && alvo === S[ka].o && !w.ini && !alvo.aperta && !alvo.morde) ab = max(ab, 0.4*(F.ultA || 0));   /* consoante no meio da palavra: não fecha */
  if(w && alvo !== S[ka].o) F.ultA = ab;
  if(alvo === BOCA0){ if(F.k >= 0 && F.k < S.length && W[F.k] && W[F.k].fim) k = 1 - Math.exp(-dt/0.09); F.ultA = 0; }   /* fim da frase: relaxa */
  O.abre += (ab - O.abre)*k;
  O.bico += (alvo.bico*g*(1 - 0.35*ri) - O.bico)*k; O.estica += (min(1, alvo.estica*g + 0.25*ri) - O.estica)*k; O.aperta += (alvo.aperta - O.aperta)*k; O.morde += (alvo.morde - O.morde)*k;
  return O; }