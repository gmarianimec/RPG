# ---------------- avental de couro de oficina (ferreiro, fundidor), peças comuns dos figurinos ----------------
# Executado por um figurino_<papel>.py depois das camadas tronco.py e acessorios.py (exec no mesmo namespace).
#   avental_peito(mat, ...)  peito do avental: camada de couro recortada por cima da camisa (do peito até a barra), bolso
#                            costurado por cima (opcional) e alças que sobem pela frente e passam nos ombros até as costas do
#                            avental (folha de referência de um avental de ferreiro) ou sobem para o pescoço e se encontram na nuca (folha do Tibério).
#   avental_saia(mat, sup, ...)  saia de couro grosso caindo da cintura até o joelho na frente e dos lados (abre em volta da
#                            frente): couro quase sem dobras, barra um pouco irregular; anda com as coxas (saia_avental).
#   avental_cinto(...)       cinto largo de couro por cima do avental, com fivela de ferro na frente e passadores.
#   avental_costas(...)      costas do avental: peça trapezoidal de couro entre as alças e o cinto (folha de referência de um avental de ferreiro).
#   gola_camisa(mat, ...)    gola deitada da camisa de oficina, aberta na frente, por cima das alças do avental.

def avental_peito(mat_, topo=1.34, larg=0.125, bolso=None, mat_bolso=None, x_alca=0.095, alca_ate=1.02, larg_alca=0.03, esp=0.004,
                  alca='ombros', alca_fim=None, nome='avental'):
    """bolso = (meia largura, z de baixo, z de cima) do bolso do peito, ou None; alca = 'ombros' (alças pelos ombros, descendo
       pelas costas até alca_ate, onde ficam em x = alca_fim: a quina de cima das costas do avental, se houver) ou 'pescoco'
       (as alças sobem para o pescoço e se encontram na nuca)"""
    def _reg(c, wa, dg, dm):
        if wa > 0.35: return None
        return 'avental' if c.y < -0.02 and c.z < topo and abs(c.x) < larg else None
    _bol = None
    if bolso:
        bx, b0, b1 = bolso
        _bol = lambda c, wa, dg, dm: 'bolso' if c.y < -0.02 and wa < 0.35 and abs(c.x) < bx and b0 < c.z < b1 else None
    cz = (topo,) + ((bolso[1], bolso[2]) if bolso else ()); cx = (larg,) + ((bolso[0],) if bolso else ())
    xf = x_alca - 0.02 if alca_fim is None else alca_fim
    costas = [(x_alca + 0.004, 1.40), (x_alca - 0.004, 1.30), (x_alca - 0.012, 1.18), (x_alca - 0.018, 1.08)]
    costas = [(x_, z_) for x_, z_ in costas if z_ > alca_ate + 0.02] + [(xf, alca_ate)]
    alcas = [[(s_*x_alca, topo - 0.03, 'f'), (s_*(x_alca + 0.002), topo + 0.03, 'f'), (s_*(x_alca + 0.004), topo + 0.07, 'f')] +
             [(s_*x_, z_, 't') for x_, z_ in costas] for s_ in (1, -1)]
    if alca == 'pescoco':                                                                  # as duas se encontram no meio da nuca
        alcas = [[(s_*x_alca, topo - 0.03, 'f'), (s_*(x_alca - 0.006), topo + 0.035, 'f'), (s_*0.072, 1.43, 'f'), (s_*0.056, 1.49, 't'), (s_*0.025, 1.486, 't'), (0.0, 1.485, 't')] for s_ in (1, -1)]   # atrás, por baixo da gola
    return peito(nome, {'avental': mat_}, _reg, cortes_z=cz, cortes_x=cx, folga=0.005, esp=esp, forro=mat_, alcas=alcas,
                 larg_alca=larg_alca, mat_alca=mat_, bolso=_bol, mat_bolso=mat_bolso or mat_)

def avental_saia(mat_, sup, z_top=0.99, z_bar=None, abre=1.3, esp=0.004, dobras=3, amp=0.003, flare=0.03, rigido=True, nome='avental_saia'):
    """rigido: pesos de couro grosso (pesos_avental) em vez dos do pano atrás de cada ponto"""
    KZ = (rig.matrix_world @ rig.data.bones['canela.L'].head_local).z
    sa = saia_avental(z_top, z_bar if z_bar is not None else KZ - 0.03, mat_, sup, abre=abre, esp=esp, dobras=dobras, amp=amp, flare=flare, nome=nome)
    if rigido: pesos_avental(sa['ob'], sa['cx'], z_top)
    sup.poe(sa['ob']); return sa

def avental_cinto(z, mat_, mat_fivela, sup, alt=0.05, esp=0.006, passadores=None, nome='cinto'):
    ci = cinto(z, mat_, alt=alt, esp=esp, sup=sup, fivela=mat_fivela, ang_fivela=-math.pi/2, passadores=passadores, nome=nome)
    sup.poe(ci['ob']); sup.poe(ci['ob_fivela']); return ci

def pesos_avental(ob, cx, z_top, desce=0.22, xw=0.07, max_coxa=1.0):
    """couro grosso: a saia anda como uma peça só — da cintura (quadris) passa às coxas descendo 'desce' m, e de uma coxa à outra
       numa faixa larga no meio (±xw em volta de cx): na frente de cada joelho ela segue a coxa (o joelho não fura), entre as
       pernas a passagem é lisa (sem a dobra fina que abria uma fresta no meio do avental andando)"""
    Mw = ob.matrix_world
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    gq, gl, gr = (ob.vertex_groups.new(name=n) for n in ('quadris', 'coxa.L', 'coxa.R'))
    for v in ob.data.vertices:
        p = Mw @ v.co; tv = max_coxa*_bb_ss(z_top - 0.02, z_top - desce, p.z); sl = _bb_ss(-xw, xw, p.x - cx)
        for g, w in ((gq, 1 - tv), (gl, tv*sl), (gr, tv*(1 - sl))):
            if w > 1e-4: g.add([v.index], w, 'REPLACE')
    print('avental: pesos de couro grosso em %s (%d vértices)' % (ob.name, len(ob.data.vertices)))

def avental_costas(mat_, z0, z1, w0, w1, folga=0.005, esp=0.004, nome='avental_costas'):
    """costas do avental (a peça de couro trapezoidal entre as alças e o cinto, como na folha de referência de um avental de ferreiro): de z0 (embaixo,
       meia largura w0) a z1 (em cima, meia largura w1), recortada da camisa por planos inclinados (lados retos, sem escadinha).
       Fazer antes de avental_peito, para as alças assentarem por cima dela."""
    w_ = lambda z: w0 + (w1 - w0)*(z - z0)/(z1 - z0)
    def _reg(c, wa, dg, dm):
        return 'costas' if wa < 0.35 and c.y > 0.0 and z0 < c.z < z1 and abs(c.x) < w_(c.z) else None
    planos = [((s_*w0, 0.0, z0), (z1 - z0, 0.0, -s_*(w1 - w0)), lambda c: c.y > -0.03) for s_ in (1, -1)]
    return camada_pano(nome, _reg, {'costas': mat_}, folga=folga, esp=esp, forro=mat_, cortes_z=(z0, z1), planos=planos)

def gola_camisa(mat_, alt=0.028, cai=0.038, esp=0.003, abre=0.30, nome='gola_camisa'):
    """gola deitada da camisa (pé e folha virada) em volta do decote da camiseta-base, aberta na frente (abre = meio ângulo da
       abertura em volta do pescoço, rad); assenta por cima das camadas já feitas (alças do avental)"""
    bm = _recorta(lambda c, wa, dg, dm: 'g' if wa < 0.35 and c.z > 1.30 else None, ['g'])
    yc = _PESC.y; dec = [p for p in _decote(bm, False) if abre < math.atan2(p.x, -(p.y - yc)) % (2*math.pi) < 2*math.pi - abre]; bm.free()
    if len(dec) < 6: print('gola: decote curto demais (%d pontos)' % len(dec)); return None
    gb = _gola(dec, 'deitada', 0, alt, cai, esp, None, False, _bvh_sup())
    print('gola da camisa: %d pontos no decote, de x=%+.3f a x=%+.3f' % (len(dec), dec[0].x, dec[-1].x))
    return _finaliza(nome, gb, [mat_], 0.0, None, False)
