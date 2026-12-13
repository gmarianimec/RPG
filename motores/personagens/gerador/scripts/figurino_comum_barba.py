# ---------------- barba e cabeça calva (peças comuns dos figurinos de homem com barba) ----------------
# Executado por um figurino_<papel>.py (exec no mesmo namespace do extra.py). Chame barba() e calva() de dentro do
# POS_CABELO do figurino: lá o sorriso (Mc, WM, a forma 'sorriso' do corpo) e as mechas do penteado já estão prontos.
#   barba(cor, ...)  casca com volume sobre a pele do rosto: costeletas, bochechas abaixo da maçã, bigode, queixo e embaixo do
#                    queixo até o pescoço; a boca fica de fora (elipse em volta dos lábios). A casca nasce da pele (mesmas
#                    faces do corpo, subdivididas), sai pela normal com a espessura do lugar (cheia no queixo, rala na
#                    bochecha) e afina até a pele na borda, que é irregular. Tufos em faixas verticais (sulcos entre mechas) e
#                    pontas soltas embaixo. Presa ao osso da cabeça; ganha a forma 'sorriso' (a dos lábios mais perto, para o
#                    bigode e o queixo acompanharem a boca). O nome tem 'tufos': o avatar.js dá o material de cabelo (brilho de
#                    fio) e o compactador não mexe nela. uv: v = 0 na raiz (em cima) e 1 na ponta.
#   calva(...)       tira a casca de cabelo acima de uma linha (topo calvo, fica a coroa de lado e atrás) e afina a casca até a
#                    pele junto do corte; tira as mechas do penteado que nascem acima da linha. Com abaixo=True tira a de baixo
#                    (laterais e nuca raspadas).
from mathutils.kdtree import KDTree as _KDb
from mathutils.bvhtree import BVHTree as _BVb2

def _bb_ss(a, b, x):
    t_ = max(0.0, min(1.0, (x - a)/(b - a))) if a != b else float(x >= b); return t_*t_*(3 - 2*t_)
def _bb_interp(tab, x):
    if x <= tab[0][0]: return tab[0][1]
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if x <= b: t_ = (x - a)/max(1e-9, b - a); t_ = t_*t_*(3 - 2*t_); return va + (vb - va)*t_
    return tab[-1][1]
def _bb_ruido(x, y, z, s=1.0):
    return (math.sin(x*61.0*s + 1.3)*math.sin(z*47.0*s + 0.4) + math.sin(y*53.0*s + 2.1)*math.sin(x*37.0*s - z*29.0*s) + math.sin(z*83.0*s + x*71.0*s))/3

def _bb_cabeca():
    """medidas da cabeça na pose de repouso: centro em y, boca (Mc, meia largura WM), orelha (y da frente, z do meio)"""
    gn = {g.index: g.name for g in corpo.vertex_groups}
    def dono(v): return gn[max(v.groups, key=lambda g: g.weight).group].split('.')[0] if v.groups else ''
    cab = [v.co.copy() for v in corpo.data.vertices if dono(v) == 'cabeca']
    YC = (min(p.y for p in cab) + max(p.y for p in cab))/2
    Mc_ = globals().get('Mc'); WM_ = globals().get('WM', 0.024)
    if Mc_ is None:
        fr = [p for p in cab if abs(p.x) < 0.004]; zq = min(p.z for p in cab); Mc_ = min((p for p in fr if zq + 0.06 < p.z < zq + 0.11), key=lambda p: p.y)
    xo = max(abs(p.x) for p in cab if abs(p.z - (Mc_.z + 0.06)) < 0.02)                  # orelha: a parte mais larga da cabeça na altura dela
    orelha = [p for p in cab if abs(p.x) > xo - 0.012 and abs(p.z - (Mc_.z + 0.06)) < 0.03]
    yo = min(p.y for p in orelha) if orelha else YC
    return dict(YC=YC, Mc=Mc_.copy(), WM=WM_, xo=xo, yo=yo, cab=cab, dono=dono)

def barba(cor, cheia=0.02, bochecha=0.006, bigode=0.006, queixo_desce=0.085, borda=0.008, maca=(0.030, 0.042, 0.068),
          bigode_alto=0.016, labio=(0.0075, 0.0085, -0.0135), tufos=26, tufo_amp=0.2, pontas=0.003, ruido=0.0015, borda_ruido=0.0018,
          liso=2, rugosidade=0.7, nome='barba_tufos'):
    """cheia: espessura no queixo (m); bochecha/bigode: nas bochechas e no bigode; queixo_desce: até quanto abaixo da boca a
       barba cobre o pescoço na frente; maca = (alto da barba a 30°, a 60° e a 85° em volta da cabeça, acima da boca);
       bigode_alto: alto do bigode acima da boca; labio = (folga em volta dos cantos, alto do lábio de cima, baixo do de baixo)
       medidos da boca; tufos: faixas em volta (tufo_amp: fundura dos sulcos); pontas: o quanto as pontas de baixo descem a mais.
       A borda é a curva de nível zero de um campo liso (distância para dentro da região, com ruído miúdo: borda de pelos): a
       casca passa a 2,5 mm por baixo da pele fora dela, então a borda que se vê é lisa e irregular, não a das faces do corpo."""
    H = _bb_cabeca(); Mc_, YC, WM_ = H['Mc'], H['YC'], H['WM']
    def ang(p): return math.degrees(math.atan2(abs(p.x), -(p.y - YC)))
    def topo(a): return Mc_.z + _bb_interp([(0, bigode_alto), (14, bigode_alto + 0.002), (30, maca[0]), (60, maca[1]), (85, maca[2]), (100, maca[2] + 0.01)], a)
    def fundo(a): return Mc_.z - _bb_interp([(0, queixo_desce), (40, queixo_desce - 0.008), (75, queixo_desce - 0.03), (95, 0.035)], a)
    mx, hc, hh = WM_ + labio[0], (labio[1] + labio[2])/2, (labio[1] - labio[2])/2
    def f_boca(p):                                                                        # > 0 fora da elipse da boca (m, aproximado)
        if p.y > Mc_.y + 0.025: return 1.0
        return (math.sqrt((p.x/mx)**2 + ((p.z - Mc_.z - hc)/hh)**2) - 1.0)*hh
    def f_fora(p):                                                                        # > 0 dentro da região da barba (m, aproximado)
        a = ang(p)
        return min(topo(a) - p.z, p.z - fundo(a), (H['yo'] - 0.004 - p.y) if a > 60 else 1.0, Mc_.y + 0.08 - p.y, (105 - a)*0.0015)
    ok = [H['dono'](v) in ('cabeca', 'pescoco') and f_fora(v.co) > -0.007 and f_boca(v.co) > -0.006 for v in corpo.data.vertices]
    bm = bmesh.new(); mp = {}
    for pg in corpo.data.polygons:
        m_ = corpo.data.materials[pg.material_index] if pg.material_index < len(corpo.data.materials) else None
        if m_ is not None and m_.name != 'pele': continue
        if all(ok[i] for i in pg.vertices):
            try: bm.faces.new([mp.setdefault(i, bm.verts.new(corpo.data.vertices[i].co.copy())) for i in pg.vertices])
            except ValueError: pass
    if not bm.faces: print('barba: nenhuma face no rosto'); bm.free(); return None
    bm.faces.ensure_lookup_table(); vistos, ilhas = set(), []                              # pedaços soltos (junto do nariz, da orelha) saem
    for f0 in bm.faces:
        if f0.index in vistos: continue
        pilha, ilha = [f0], []; vistos.add(f0.index)
        while pilha:
            f = pilha.pop(); ilha.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in vistos: vistos.add(g.index); pilha.append(g)
        ilhas.append(ilha)
    soltas = [f for il in ilhas if len(il) < 0.05*len(bm.faces) for f in il]
    if soltas:
        bmesh.ops.delete(bm, geom=soltas, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        print('barba: %d faces soltas removidas' % len(soltas))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    me0 = corpo.data; P0 = [v.co.copy() for v in me0.vertices]; bvp = _BVb2.FromPolygons(P0, [p.vertices[:] for p in me0.polygons])
    for v in bm.verts:                                                                    # os vértices novos da subdivisão vão para a pele
        h = bvp.find_nearest(v.co)
        if h[0] is not None: v.co = h[0]
    bm.normal_update(); bm.verts.ensure_lookup_table()
    NB = [v.normal.copy() for v in bm.verts]
    for _ in range(3):                                                                    # normais lisas (a pele tem relevo miúdo)
        NB = [(NB[v.index]*2 + sum((NB[e.other_vert(v).index] for e in v.link_edges), Vector())).normalized() for v in bm.verts]
    rng = __import__('random').Random(5); fase = [rng.uniform(0, 6.283) for _ in range(4)]
    novo = []
    for v in bm.verts:
        p = v.co; a = ang(p); h = p.z - Mc_.z; u_ = math.copysign(a, p.x)/180.0
        cima = _bb_interp([(0, bigode), (16, bigode*0.9), (30, bochecha*1.1), (60, bochecha), (90, bochecha*0.8)], a)
        baixo = _bb_interp([(0, cheia), (30, cheia*0.85), (55, cheia*0.55), (75, bochecha*1.2), (95, bochecha)], a)
        base = cima + (baixo - cima)*_bb_ss(-0.006, -0.03, h)
        k_ = _bb_ss(-0.004, borda, f_fora(p) + borda_ruido*_bb_ruido(p.x, p.y, p.z, 2.3))*_bb_ss(-0.0025, 0.0025, f_boca(p) + 0.6*borda_ruido*_bb_ruido(p.z, p.x, p.y, 2.9))
        tufo = 0.5 + 0.5*math.sin(u_*math.pi*tufos + fase[0] + 0.8*math.sin(h*90 + fase[1]))  # faixas de tufos em volta (sulcos entre mechas)
        t_ = -0.0025 + (0.0025 + base*(1 - tufo_amp + tufo_amp*2*tufo) + ruido*_bb_ruido(p.x, p.y, p.z))*k_
        if h < -0.035 and a < 70: t_ += pontas*k_*max(0.0, math.sin(u_*math.pi*tufos*1.7 + fase[2]))**3   # pontas soltas embaixo
        novo.append(p + NB[v.index]*t_)
    for v, q in zip(bm.verts, novo): v.co = q
    for _ in range(liso):                                                                 # alisa sem encolher (a borda fica)
        for f_ in (0.5, -0.52):
            P_ = {v: v.co.copy() for v in bm.verts}
            for v in bm.verts:
                if v.is_boundary or not v.link_edges: continue
                m_ = sum((P_[e.other_vert(v)] for e in v.link_edges), Vector())/len(v.link_edges); v.co = P_[v] + (m_ - P_[v])*f_
    uvl = bm.loops.layers.uv.new('UV')
    for f in bm.faces:
        for lp in f.loops:
            p = lp.vert.co; a = ang(p); t0, t1 = topo(a), fundo(a)
            lp[uvl].uv = (0.5 + math.copysign(a, p.x)/180.0*1.5, max(0.0, min(1.0, (t0 - p.z)/max(0.02, t0 - t1))))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
    if sum((f.normal.dot(f.calc_center_median() - Vector((0, YC, Mc_.z + 0.03)))) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    PB = [v.co.copy() for v in bm.verts]
    ob = _peca(nome, bm, _mat('barba', cor, rugosidade), 'cabeca')
    # forma 'sorriso': cada vértice anda como os vértices da pele mais perto (média por distância dos 4 mais perto)
    sk = corpo.data.shape_keys; kb = sk.key_blocks.get('sorriso') if sk else None
    if kb is not None:
        bas = sk.key_blocks[0]; kd = _KDb(len(bas.data))
        for i, d_ in enumerate(bas.data): kd.insert(d_.co, i)
        kd.balance(); ob.shape_key_add(name='Basis', from_mix=False); ks = ob.shape_key_add(name='sorriso', from_mix=False); n_ = 0
        for i, p in enumerate(PB):
            viz = kd.find_n(p, 4); w_ = [1.0/max(1e-4, d) for _c, _j, d in viz]; d_ = sum(((kb.data[j].co - bas.data[j].co)*w for (_c, j, _d), w in zip(viz, w_)), Vector())/sum(w_)
            ks.data[i].co = p + d_
            if d_.length > 1e-5: n_ += 1
        print('barba: forma sorriso em %d vértices' % n_)
    print('barba: %d vértices, %d faces; boca em z=%.3f y=%.3f, meia largura %.1f cm' % (len(PB), len(ob.data.polygons), Mc_.z, Mc_.y, 100*WM_))
    return ob

def calva(linha, afina=0.02, folga_mecha=0.004, rente=1.0, abaixo=False):
    """linha(p) -> altura z acima da qual não há cabelo, no ponto p (quadro de 1,75 m); a casca acima sai, a que fica afina até a
       pele em 'afina' m do corte, e as mechas (ilhas de cabelo_mechas) com raiz acima da linha saem. abaixo=True: o contrário,
       sai o cabelo ABAIXO da linha (laterais e nuca raspadas, fica o alto)"""
    if abaixo:
        _l0 = linha; linha = lambda p: -_l0(Vector((p.x, p.y, -p.z)))                       # espelho em z: 'acima' de -linha
        _calva_espelho(linha, afina, folga_mecha, rente); return
    _calva_espelho(linha, afina, folga_mecha, rente, espelho=False)

def _calva_espelho(linha, afina, folga_mecha, rente, espelho=True):
    """calva() feita num espelho em z (espelho=True: os vértices trocam z por -z na conta, então 'acima' vira 'abaixo')"""
    E_ = Matrix.Diagonal((1.0, 1.0, -1.0, 1.0)) if espelho else Matrix.Identity(4)
    cas = bpy.data.objects.get('cabelo')
    if cas is None: print('calva: sem casca'); return
    Mw = E_ @ cas.matrix_world; Mi = Mw.inverted()
    bm = bmesh.new(); bm.from_mesh(cas.data); bm.transform(Mw)
    sai = [f for f in bm.faces if f.calc_center_median().z > linha(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=sai, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for v in bm.verts:                                                                    # borda do corte sobre a linha (sem escadinha)
        if v.is_boundary and v.co.z > linha(v.co) - 0.012: v.co.z = min(v.co.z, linha(v.co))
    corte = [v.co.copy() for v in bm.verts if v.is_boundary and v.co.z > linha(v.co) - 0.006]
    bvp = _BVb2.FromPolygons([E_ @ corpo.matrix_world @ v.co for v in corpo.data.vertices], [p.vertices[:] for p in corpo.data.polygons])
    if rente < 1.0:                                                                       # cabelo mais rente: a casca chega mais perto da pele
        for v in bm.verts:
            h = bvp.find_nearest(v.co)
            if h[0] is not None and (v.co - h[0]).length < 0.05: v.co = h[0] + (v.co - h[0])*rente
    if corte:
        kd = _KDb(len(corte))
        for i, c in enumerate(corte): kd.insert(c, i)
        kd.balance()
        for v in bm.verts:
            d = kd.find(v.co)[2]
            if d >= afina: continue
            h = bvp.find_nearest(v.co)
            if h[0] is None: continue
            k_ = _bb_ss(0.0, afina, d); alvo = h[0] + (v.co - h[0]).normalized()*0.0008 if (v.co - h[0]).length > 1e-6 else v.co
            v.co = alvo.lerp(v.co, k_)
    bm.transform(Mi); bm.to_mesh(cas.data); n_ = len(sai); bm.free(); cas.data.update()
    me_ = bpy.data.objects.get('cabelo_mechas'); nm = 0
    if me_ is not None:
        bm = bmesh.new(); bm.from_mesh(me_.data); bm.transform(E_ @ me_.matrix_world); bm.faces.ensure_lookup_table(); vistos, tira = set(), []
        for f0 in bm.faces:
            if f0.index in vistos: continue
            pilha, ilha = [f0], []; vistos.add(f0.index)
            while pilha:
                f = pilha.pop(); ilha.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in vistos: vistos.add(g.index); pilha.append(g)
            vs = {v for f in ilha for v in f.verts}
            if sum(1 for v in vs if v.co.z > linha(v.co) + folga_mecha) > 0.15*len(vs): tira += ilha; nm += 1
        bmesh.ops.delete(bm, geom=tira, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.transform((E_ @ me_.matrix_world).inverted()); bm.to_mesh(me_.data); bm.free(); me_.data.update()
    print('calva: %d faces da casca e %d mechas acima da linha removidas' % (n_, nm))

def casca_lisa(cor):
    """casca de cabelo sem a textura castanha fixa dos fios: no motor (pessoa.js, sem penteado e sem cartões) a cor da casca
       multiplica a textura, e cabelo grisalho ou muito escuro saía castanho; sem ela fica a cor pedida, com as conchas de fios"""
    m_ = M.get('cabelo')
    if not (m_ and m_.use_nodes): return
    b_ = m_.node_tree.nodes['Principled BSDF']
    for l_ in list(b_.inputs['Base Color'].links): m_.node_tree.links.remove(l_)
    _cor(m_, cor)
