/* ===== Perfil de rosto de referência (opcional) =====
   Dados numéricos, sem código: um perfil de rosto marcado (sorriso em dois níveis, vogais, dentes e gengiva, marcos da boca, lábios
   desenhados e modelados, olhos e narinas) medido à mão num modelo feminino do gerador de personagens (gerador/, perfil
   'mulher'), e BOCA_REFERENCIA, as medidas simples da boca (medeBoca do avatar.js) nesse mesmo modelo: meio da boca M, escala s,
   canto, lábio de cima e de baixo, estômio, sulco, subnasal [y, z] (m), a escala da raiz k, o sorriso_max sm e a razão
   mucosa ÷ pele (linear).

   O avatar.js NÃO usa nada disto sozinho. Para ligar a "boca de referência" (toda pessoa de perfil 'mulher' sem perfil próprio
   recebe esta boca adaptada à malha dela, pelos marcos da boca dela e desta referência):
     import { configurarRostos } from './avatar.js';
     import { ROSTO_REFERENCIA, BOCA_REFERENCIA } from './rosto_referencia.js';
     configurarRostos({ referencia:ROSTO_REFERENCIA, bocaRef:BOCA_REFERENCIA });
   As coordenadas de `labios` estão no espaço do modelo de referência; as tabelas de `marcos` estão em mm no mundo. Para outro
   estilo de rosto, meça o seu modelo e troque os dois objetos (docs: README, "Rostos"). */
export const ROSTO_REFERENCIA = {
  /* olhos (pessoa.js, olhosPele): olheira [olh, sombra sob a pálpebra do olho vivo, arco do rubor, olh2 do relevo, sombra quente
     junto à pálpebra de baixo] (pesos; 1 = como nas outras pessoas); palpebra: vinco [força, altura sobre a margem no meio (m),
     meia largura (m)], dobra (a sombra 'pal' e a da maquiagem), vincoReto (a risca reta antiga), tampa (a pálpebra móvel clareia),
     orbita (a sombra do relevo na pálpebra de cima); cilios: cima [força, largura em graus, o quanto engrossa para fora, onde
     acaba (1 = o canto de fora)] e baixo [força, largura] (o contorno pela margem de verdade, atributo _palp), reto [de cima, de
     baixo] (as elipses antigas) */
  olhos:{ olheira:[0.25, 0.35, 0.2, 0.2, 0.25], palpebra:{ vinco:[0.65, 0.0048, 0.0008], dobra:0.2, vincoReto:0, tampa:0.06, orbita:0.3 },
          cilios:{ cima:[1.0, 2.8, 1.8, 1.2], baixo:[0.45, 2.2], reto:[0, 0] } },
  /* narinas (pessoa.js, relevo): a sombra pintada das narinas [força, largura, altura, tom (0 = castanho, 1 = sombra neutra)]. A de
     sempre (0,75, castanha) lia de frente como duas manchinhas marrons sob o nariz; a arte mostra só uma sombra leve na base */
  narinas:[0.35, 1, 1, 1],
  /* sorriso: f (fechado) e a (o que abre, por cima), em m: canto [para fora, para cima, para trás], estica (lábios para os lados), fino
     (o quanto cada lábio afina, fração), achata (lábios rentes, m), boch [fora, cima, frente], sulco [lado sobe, lado à frente, vinco],
     maca [cima, frente] (_REF); no a, cima/baixo: o quanto o lábio de cima sobe e o de baixo desce (os dentes que aparecem).
     olho: o 'piscar_meio' no fechado e a mais no aberto; falaA: o máximo da 'sorriso_a' falando (a boca não vira careta);
     dentes: sombra (o quanto a sombra da fala, para os cantos e a gengiva, fica no sorriso: 0 = dentes de luz inteira) e tom (vezes a cor;
     mais vermelho que verde: no tom de luz da cena, ACES, o branco puxava para o verde-acinzentado); gengiva: [força, r, g, b linear] o
     escuro da gengiva de cima no sorriso e, com a dentição refeita, [4..5] de onde a onde (no _gp, 0 na margem, 1 no fundo) ele entra
     e [6] a rugosidade (úmida);
     baixoFala: os dentes de baixo aparecem falando no sorriso aberto. Com os marcos (abaixo), a boca, a bochecha e o sulco de f e a
     saem das tabelas dos marcos; daqui valem a maca (a maçã do rosto e a pálpebra) e o resto (olho, falaA, dentes, baixoFala) */
  sorriso:{ f:{ canto:[0.0018, 0.0064, -0.0031], estica:0.0013, fino:0.07, achata:0.0006, boch:[0.0008, 0.0040, 0.0020], sulco:[0.0019, 0.0014, 0.0005], maca:[0.0026, 0.0007] },
            a:{ cima:0.0030, baixo:0.0024, canto:[0.0009, 0.0012, -0.0006], estica:0.0009, boch:[0, 0.0014, 0.0007], sulco:[0.0006, 0.0005, 0.0002], maca:[0.0010, 0.0003] },
            olho:[0.10, 0.05], falaA:0.4, dentes:{ sombra:0.45, tom:[1.16, 1.0, 0.94] }, gengiva:[0.85, 0.2, 0.09, 0.09, 0.2, 0.9, 0.22], baixoFala:false },
  /* vogais: como VOGAIS0, mais bicoLargo (até onde, além do canto, a pele vai com o bico e os lábios se fecham), bicoY (a altura do lábio que
     se fecha perto dos cantos: mais alta, o lábio desce inteiro e não faz degrau), escuro (a cor da boca redonda no o e no u: os dentes vão para ela) e fundo (as duas cores do fundo da boca) */
  vogais:{ ang:1.3, abreLabio:0.0016, redondo:0.0022, bico:[0.41, 0.008, 0.0008, 0.0045], bicoLargo:0.5, bicoY:[0.008, 0.022], estica:[0.16, 0.0022, 0.0009, 0.0011], escuro:[0.04, 0.010, 0.009], fundo:[0x3a1416, 0x5c2227] },
  /* dentes: a arcada de cima (dentes, gengiva e o fundo da boca) mais à frente, rente à face de dentro do lábio (formaFala, 5c): frente
     (m na cabeça de referência), largo (fração a mais na largura, para os caninos irem com os cantos) e baixo (a fração disso nos de
     baixo: 0, já ficam rente ao lábio de baixo, que no sorriso aberto estica e afina; mais à frente, furavam o lábio) */
  dentes:{ frente:0.0011, largo:0.05, baixo:0,
    /* gera: a dentição refeita na carga (dentesGerador): a papila redonda e mais baixa, a gengiva da frente um pouco mais sobre a coroa
       (a margem festonada aparece no sorriso aberto) e o degradê do dente (o colo mais quente e um pouco mais escuro, a borda mais clara) */
    gera:{ pap:[0.0018, 0.0013], papRedonda:0.9, colo:[0.74, 0.78], junta:1.05, cor:{ colo:'E8D9C0', mColo:0.8, escColo:0.15, ponta:'F2F5F8', mPonta:0.5, pontaDe:0.55, pontaTodos:true, gengiva:'E08A88' } } },
  /* marcos da boca (rigMarcos): raio (mm) de cada tipo de marco, liso (passadas de média na pele, contra a borda ondulada entre os
     marcos; lisoAberto, as do lábio de baixo no sorriso_a), falaSorriso (a forma 'fala_sorriso': dentro e fora [mm, até onde em t],
     ver rigMarcos), limites (labioMin 0,45: no sorriso aberto o lábio de baixo estica e afina
     ~25-30% no meio), pesos típicos [fala, bico, estica] de cada vogal e as poses (no sorriso_a, o arco sobe junto com o meio e o
     centro; o lábio de baixo: a borda de fora sobe mais que a de dentro, e mais nos lados, que vão com os cantos para cima e para trás;
     no meio ele não recua: puxada para trás, a pele do queixo deixava a gengiva de baixo aparecer) */
  marcos:{ raio:{ labio:11, canto:12, pele:22 }, liso:12, lisoAberto:10, falaSorriso:{ dentro:[1.4, 1.0], fora:[3.6, 1.3] }, formula:['bico'], limites:{ recuoCanto:4.0, labioMin:0.45, vaoMax:5.5 },
    pesos:{ A:[0.77, 0, 0.05], E:[0.52, 0, 0.49], I:[0.35, 0, 0.87], O:[0.52, 0.63, 0], U:[0.31, 0.97, 0] },
    /* as poses, em mm no mundo por marco: [x para fora, y para cima, z para a frente] (o par e/d usa a mesma linha). sorriso_f e
       sorriso_a são as formas inteiras (a 'sorriso_a' por cima da 'sorriso_f'); as vogais, o que os lábios fazem além do queixo */
    poses:{
      sorriso_f:{ canto:[2.8, 5.7, -2.7], sup_centro:[0, -0.4, -0.3], sup_arco:[0.2, -0.2, -0.1], sup_meio:[1, 0.3, -0.8], inf_centro:[0, 0.5, 0], inf_meio:[0.7, 0.7, -0.3], inf_lado:[1.6, 2.6, -1.7], int_sup_centro:[0, -0.25, 0], int_sup:[1, 0.9, -0.5], int_inf_centro:[0, -0.25, 0], int_inf:[1, 0.9, -0.5], int_canto:[2.4, 4.3, -2.2], boch:[1.4, 5.1, 2.2], sulco:[1.8, 2.6, -0.5] },
      sorriso_a:{ canto:[1.6, 1.1, -0.5], sup_centro:[0, 2.2, 0], sup_arco:[0.2, 2.5, 0], sup_meio:[0.6, 2.9, -0.1], inf_centro:[0, 2.4, 0], inf_meio:[1.0, 2.7, 0], inf_lado:[1.7, 2.3, -0.4], int_sup_centro:[0, 3.8, 0], int_sup:[0.5, 3.7, -0.1], int_inf_centro:[0, -2.4, 0], int_inf:[0.7, -2.4, -0.1], int_canto:[1.4, 0.9, -0.4], boch:[0.5, 1.8, 0.8], sulco:[1, 0.7, -0.1] },
      A:{ canto:[0.2, 0.1, -0.2], sup_meio:[0.1, 0.2, -0.1], inf_meio:[0.1, -0.8, -0.1], inf_lado:[0.1, -1.1, -0.1], int_sup_centro:[0, 1.2, 0], int_sup:[0.1, 0.7, -0.1], int_inf:[0.1, -1, -0.1], int_canto:[0.2, 0.1, -0.2] },
      E:{ canto:[2, 0.9, -2.3], sup_arco:[0.3, 0, -0.2], sup_meio:[1.2, 0.6, -1], inf_centro:[0, -0.2, 0], inf_meio:[1, -0.5, -0.8], inf_lado:[1.4, -0.5, -1.3], int_sup_centro:[0, 1.2, 0], int_sup:[1.1, 1, -0.9], int_inf_centro:[0, -0.5, 0], int_inf:[1.3, -0.5, -1.1], int_canto:[1.8, 0.9, -2], sulco:[0.3, 0.1, -0.3] },
      I:{ canto:[3.6, 1.7, -4.1], sup_arco:[0.6, 0.1, -0.4], sup_meio:[2.2, 0.9, -1.8], inf_centro:[0, -0.3, 0], inf_meio:[1.8, -0.2, -1.4], inf_lado:[2.5, 0, -2.3], int_sup_centro:[0, 1.2, 0], int_sup:[2, 1.2, -1.6], int_inf_centro:[0, -0.8, 0], int_inf:[2.2, -0.1, -1.9], int_canto:[3.2, 1.5, -3.5], sulco:[0.5, 0.2, -0.5] },
      O:{ canto:[-7, -0.2, 7.4], sup_centro:[0, 0, 4.6], sup_arco:[-1.6, -0.3, 3.9], sup_meio:[-4.1, -2.2, 5.5], inf_centro:[0, -0.2, 4.6], inf_meio:[-3.3, 1.4, 5.2], inf_lado:[-4.7, 1.3, 5.8], int_sup_centro:[0, 1.2, 4.6], int_sup:[-3.6, -1.6, 5.3], int_inf_centro:[0, -0.4, 4.6], int_inf:[-4.2, 1, 5.5], int_canto:[-6.3, -0.2, 6.6], sulco:[-3.8, -0.5, 4] },
      U:{ canto:[-10.7, -0.3, 11.4], sup_centro:[0, 0, 7], sup_arco:[-2.5, -0.4, 6], sup_meio:[-6.3, -3.6, 8.4], inf_centro:[0, -0.3, 7.1], inf_meio:[-5.1, 2.6, 8], inf_lado:[-7.2, 2.8, 8.9], int_sup_centro:[0, 1.2, 7.1], int_sup:[-5.6, -2.9, 8.2], int_inf_centro:[0, -0.7, 7.1], int_inf:[-6.4, 2.2, 8.5], int_canto:[-9.7, -0.3, 10.1], sulco:[-5.9, -0.8, 6.1] } } },
  /* lábios (modelaLabios, abaixo, e a pele do pessoa.js), em m no repouso do próprio modelo de referência (o espaço do modelo, depois da forma; não o
     _ref), seguindo a malha dela: a crista do lábio de cima, o estômio e a dobra de baixo. canto [x, y] (a comissura); estomio [y no
     meio, expoente: sobe até o canto como t^e]; pico [x, y] e arco (o V no meio) da borda de cima, vMacio (o quanto o V arredonda,
     m), descida (expoente do pico ao canto: maior, mais fino perto do canto); baixo [y no meio, a, b] (a borda de baixo:
     (1 - t^a)^b do canto ao meio); zMin (só a frente do rosto); borda [de cima, de baixo] (meia largura da transição: a de baixo
     macia); tom (quanto da cor); corCima (vezes a pele no lábio de cima; o de baixo é o rosado da arte, lábio ÷ pele ~ 0,93, 0,68,
     0,77); rolo (a linha clara fora da borda); linha (o escuro do estômio); cantoSombra (o modíolo); queixo (a sombra sob o lábio e no
     sulco do queixo); brilho [de baixo, no meio; de cima]; relevo, rugas e filtro (a crista, as linhas finas e as colunas do filtro).
     forma: o volume (ver modelaLabios). (Nada recua no sulco do queixo: a gengiva de baixo fica a poucos mm atrás da pele e furava
     no sorriso; o sulco é preenchido para a frente, e o lábio de baixo recua só na pele de fora, z ≥ 153 mm.) */
  labios:{ canto:[0.0255, 1.5652], estomio:[1.5608, 1.3], pico:[0.0070, 1.5728], arco:1.5705, vMacio:0.0010, descida:1.3, baixo:[1.5502, 3.2, 0.8],
    zMin:0.138, borda:[0.00022, 0.0005], tom:1, corCima:[0.88, 0.64, 0.72], rolo:0.035, linha:0.5, cantoSombra:0.14, queixo:0.07, brilho:[0.30, 0.10],
    relevo:1, rugas:1, filtro:1,
    forma:{ cima:{ est:[1.5610, 0.0040, 0.0255], k:0.78, alto:13.5, fim:9, lado:[20, 29] }, tuberculo:[[0, 1.5650, 5.5, 3.0], [0, 0, 0.25]],
      baixo:{ est:[1.5610, 0.0040, 0.0255], k:0.82, alto:12, fim:12, lado:[20, 29] }, lobos:[[6.5, 1.5530, 8, 4], [0, 0, -1.3], [153, 156]],
      sulco:[[0, 1.5450, 11, 3], [0, 0, 1.3]], recuo:[[0, 1.5665, 13, 3], [0, 0, -0.7], [156, 159]], cantos:[[25.5, 1.5655, 3.5, 2.8], [-0.2, 0, -0.35]] } } };
export const BOCA_REFERENCIA = { M:[0, 1.55667, 0.15883], s:1.01018, canto:[0.03025, 1.55959, 0.14397], sup:[1.56879, 0.16408], inf:[1.55465, 0.16080], est:[1.56122, 0.15817],
  sul:[1.54202, 0.15083], sn:[1.57889, 0.16146], k:0.91204, sm:0.72, razao:[0.6736, 0.5198, 0.7174] };
