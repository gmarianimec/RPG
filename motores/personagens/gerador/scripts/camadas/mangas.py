# ---------------- camada de MANGAS E LUVAS (executado pelos figurinos: exec(open(.../camadas/mangas.py).read())) ----------------
# Peças de malha própria por cima da pele ou da manga do pano, com pesos do esqueleto tirados da camada de baixo (vértice a
# vértice ou interpolados na face de baixo): dobram com a mão, o pulso e o cotovelo na animação (nada de cilindro preso a
# um osso só). Roda em pose de repouso, no quadro de 1,75 m (Z para cima, frente = -Y), depois de figurino_comum.py.
#   luva(lado, mat, dedos=True|False, ...)   luva inteira ou sem dedos: a pele da mão copiada com os mesmos pesos, afastada
#        e alisada; corte limpo no pulso e, sem dedos, na base de cada dedo; a pele coberta sai do corpo (não tem o que furar).
#        punho=dict(modo='fora'|'dentro', comp, abre, esp, mat): cano de luva de neve por cima da barra da manga, ou punho
#        de malha rente ao pulso (por baixo da manga).
#   manga_dobrada(lado, mat, ...)    rolo de pano com volume na barra da manga, na altura pedida (corta a manga se preciso).
#   punho_dobrado(lado, mat, mat_filete, ...)  punho largo virado de casaco, aberto em cima, com filete na borda.
#   remendo_cotovelo(lado, mat, ...)  remendo oval atrás do cotovelo, assentado na manga.
#   despinta_pele(nome_mat), repinta_manga({mat_a: mat_b}): desfazem a pintura antiga (pinta_pele / pinta_camisa) por baixo.
# Eixo do braço: s = distância ao cotovelo ao longo do braço (+ para o pulso e a mão, − para o ombro); ângulo em volta do
# eixo a partir da frente. As faixas (rolo, punho, cano da luva) são anéis em volta desse eixo, com o raio medido por raios
# contra a manga e a pele (envoltória que só cresce: nunca entra na camada de baixo).
from mathutils.bvhtree import BVHTree as _MG_BVH
from mathutils.interpolate import poly_3d_calc as _MG_poly
_MG_NOMES = [g.name for g in corpo.vertex_groups]
_MG_IDX = {n: i for i, n in enumerate(_MG_NOMES)}
def _mg_ss(a, b, x):
    t_ = max(0.0, min(1.0, (x - a)/(b - a))) if a != b else float(x >= b); return t_*t_*(3 - 2*t_)

# ---------- eixo do braço ----------
def _mg_eixo(lado):
    W_ = rig.matrix_world; b_ = rig.data.bones
    om, co = W_ @ b_['braco.' + lado].head_local, W_ @ b_['antebraco.' + lado].head_local
    pu, pt = W_ @ b_['mao.' + lado].head_local, W_ @ b_['mao.' + lado].tail_local
    db, da, dm = (co - om).normalized(), (pu - co).normalized(), (pt - pu).normalized(); La = (pu - co).length
    def centro(s):
        if s < 0: return co + db*s
        if s <= La: return co + da*s
        return pu + dm*(s - La)
    def tang(s):
        t_ = db.lerp(da, _mg_ss(-0.03, 0.03, s)); t_ = t_.lerp(dm, _mg_ss(La - 0.015, La + 0.025, s)); return t_.normalized()
    def quadro(s):                                                                        # (t, u, w): u = frente, w = t × u
        t_ = tang(s); f_ = Vector((0, -1, 0)); u_ = (f_ - t_*f_.dot(t_)).normalized(); return t_, u_, t_.cross(u_)
    def s_de(p):                                                                          # parâmetro do ponto mais perto no eixo
        cands = [max(-0.6, min(0.0, (p - co).dot(db))), max(0.0, min(La, (p - co).dot(da))), La + max(0.0, min(0.3, (p - pu).dot(dm)))]
        return min(cands, key=lambda s: (p - centro(s)).length)
    def dir_ang(s, a):
        t_, u_, w_ = quadro(s); return u_*math.cos(a) + w_*math.sin(a)
    def ang_de(s, d):
        t_, u_, w_ = quadro(s); return math.atan2(d.dot(w_), d.dot(u_)) % (2*math.pi)
    return dict(om=om, co=co, pu=pu, pt=pt, La=La, db=db, da=da, dm=dm, centro=centro, quadro=quadro, s_de=s_de, dir=dir_ang, ang=ang_de)

# ---------- camada de baixo: BVH para os raios e pesos para interpolar ----------
def _mg_fonte(ob, filtro=None):
    """malha de referência (pele, pano ou luva): faces cujos vértices passam no filtro(i, p, pesos) — pesos {índice do grupo no corpo: w}"""
    me = ob.data; Mw = ob.matrix_world; P = [Mw @ v.co for v in me.vertices]
    gm = [_MG_IDX.get(g.name) for g in ob.vertex_groups]
    W_ = [{gm[g.group]: g.weight for g in v.groups if g.group < len(gm) and gm[g.group] is not None and g.weight > 0} for v in me.vertices]
    ok = [filtro(i, P[i], W_[i]) if filtro else True for i in range(len(P))]
    F = [p.vertices[:] for p in me.polygons if all(ok[i] for i in p.vertices)]
    return dict(P=P, F=F, W=W_, bvh=_MG_BVH.FromPolygons(P, F) if F else None, ob=ob)
def _mg_braco(lado, ossos=('braco', 'antebraco', 'mao'), minimo=0.5):
    ids = {_MG_IDX[o + '.' + lado] for o in ossos if o + '.' + lado in _MG_IDX}
    return lambda i, p, w: sum(x for g, x in w.items() if g in ids) > minimo
def _mg_peso_em(fonte, fi, q):
    vs = fonte['F'][fi]; cs = _MG_poly([fonte['P'][i] for i in vs], q); acc = {}
    for i, c_ in zip(vs, cs):
        for g, w in fonte['W'][i].items(): acc[g] = acc.get(g, 0.0) + w*c_
    return acc
def _mg_norm(acc, n=4):
    it = sorted(((w, g) for g, w in acc.items() if w > 0.004), reverse=True)[:n]; t_ = sum(w for w, g in it) or 1.0
    return {g: w/t_ for w, g in it}
def _mg_mistura(a, b, t):
    out = {g: w*(1 - t) for g, w in a.items()}
    for g, w in b.items(): out[g] = out.get(g, 0.0) + w*t
    return out

# ---------- objeto com esqueleto (pesos na camada 'deform' do bmesh, na ordem dos grupos do corpo) ----------
def _mg_objeto(nome, bm, mats, liso=True, borda=0.0):
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m_)
    for p in me.polygons: p.use_smooth = liso
    ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob)
    for n_ in _MG_NOMES: ob.vertex_groups.new(name=n_)
    if borda > 0:                                                                         # espessura na borda aberta (como o pano)
        so = ob.modifiers.new('esp', 'SOLIDIFY'); so.thickness = borda; so.offset = -1; so.use_rim_only = True
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier='esp')
        for p in me.polygons: p.use_smooth = liso
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
    am_ = ob.modifiers.new('esqueleto', 'ARMATURE'); am_.object = rig
    return ob
def _mg_grava_pesos(bm, pesos):
    dl = bm.verts.layers.deform.verify(); bm.verts.ensure_lookup_table()
    for v, ws in zip(bm.verts, pesos):
        for g, w in _mg_norm(ws).items(): v[dl][g] = w

# ---------- corte de malha por campo escalar: F > 0 sai (a borda segue a curva F = 0, sem dente de face) ----------
def _mg_corta(bm, F, apaga=True):
    eps = 1e-5
    for v in bm.verts:
        if abs(F[v]) < eps: F[v] = -eps
    novos = set()
    for e in list(bm.edges):
        a_, b_ = e.verts; fa, fb = F[a_], F[b_]
        if (fa > 0) != (fb > 0):
            t_ = fa/(fa - fb); ne, nv = bmesh.utils.edge_split(e, a_, t_); F[nv] = 0.0; novos.add(nv)
    for f in list(bm.faces):
        vs = [v for v in f.verts if v in novos]
        if len(vs) == 2 and not any(vs[1] in e.verts for e in f.edges if vs[0] in e.verts):
            try: bmesh.utils.face_split(f, vs[0], vs[1])
            except Exception: pass
    if not apaga: return
    fora = [f for f in bm.faces if sum(F[v] for v in f.verts)/len(f.verts) > 0]
    bmesh.ops.delete(bm, geom=fora, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# ---------- dedos na pose original (antes de dobrar): de cada vértice da mão, o dedo mais perto e quanto passa da junta da base ----------
def _mg_dedos(lado, corte_dedo, corte_polegar, eixo, palma=0.008, raio=0.020, raio_pol=0.017, liso=2):
    """F_dedo por vértice do corpo: > 0 = parte do dedo além do corte (fica de fora na luva sem dedos). Medido na mão da malha
       original (dedos retos e abertos, antes de dobrar). Cada dedo é uma cápsula em volta do esqueleto dele, da junta da base
       (polegar: a do meio) para a ponta, com 'raio' m: F_f = min(avanço além da base − corte − palma·(lado da palma), raio −
       distância ao esqueleto); F = máx dos dedos — contínua, a borda sai lisa e sem fresta entre dedos."""
    vid = corpo.data.attributes.get('vid'); lo = lado.lower(); out = [-1.0]*len(corpo.data.vertices)
    if vid is None or 'J' not in globals() or 'V' not in globals():                       # sem a malha original: corte reto a 8,5 cm do pulso
        for v in corpo.data.vertices: out[v.index] = (corpo.matrix_world @ v.co - eixo['pu']).dot(eixo['dm']) - 0.085
        return out
    P_ = {f: [Vector(J[f'{lo}-finger-{f}-{k}']) for k in range(1, 5)] for f in range(1, 6)}
    for f in P_: P_[f].append(P_[f][3] + (P_[f][3] - P_[f][2]).normalized()*0.03)
    mc = Vector(J[f'{lo}-hand'])
    along = (P_[3][1] - mc).normalized(); across = (P_[2][0] - P_[5][0]).normalized()
    npal = (along.cross(across)*(1 if lo == 'l' else -1)).normalized()                    # sai da palma (como no gerador)
    def dseg(q, a_, b_):
        ab = b_ - a_; t_ = max(0.0, min(1.0, (q - a_).dot(ab)/ab.length_squared)); c_ = a_ + ab*t_; return (q - c_).length, c_
    mao_ = set()
    for v in corpo.data.vertices:
        q = Vector(conv(V[vid.data[v.index].value]))
        if (q - mc).length > 0.25: continue
        mao_.add(v.index); melhor = -1.0
        for f in range(1, 6):
            k0 = 1 if f == 1 else 0                                                       # polegar: a partir da junta do meio (metacarpo coberto)
            dd, c_ = min((dseg(q, P_[f][k], P_[f][k + 1]) for k in range(k0, 4)), key=lambda x: x[0])
            b0 = P_[f][k0]; d0 = (P_[f][k0 + 1] - b0).normalized()
            lp = _mg_ss(-0.4, 0.6, (q - c_).normalized().dot(npal)) if dd > 1e-6 else 0.5
            ff = min((q - b0).dot(d0) - (corte_polegar if f == 1 else corte_dedo) - palma*lp, (raio_pol if f == 1 else raio) - dd)
            melhor = max(melhor, ff)
        out[v.index] = melhor
    viz = defaultdict(list)
    for e in corpo.data.edges:
        a_, b_ = e.vertices
        if a_ in mao_ and b_ in mao_: viz[a_].append(b_); viz[b_].append(a_)
    for _ in range(liso):
        out = [((out[i] + sum(out[j] for j in viz[i])/len(viz[i]))/2 if viz.get(i) else out[i]) for i in range(len(out))]
    return out

def _mg_lisa(bm, vezes, fator=0.5, fixo=None):
    """Taubin: tira o relevo miúdo (unha, dobra de pele) sem encolher"""
    for _ in range(vezes):
        for f_ in (fator, -fator*1.04):
            P_ = {v: v.co.copy() for v in bm.verts}
            for v in bm.verts:
                if (fixo and fixo(v)) or not v.link_edges: continue
                m_ = sum((P_[e.other_vert(v)] for e in v.link_edges), Vector())/len(v.link_edges); v.co = P_[v] + (m_ - P_[v])*f_

# ======================================== luva ========================================
def luva(lado, mat_, dedos=True, espessura=0.002, cano=0.04, corte_dedo=0.010, corte_polegar=0.012, alisa=3, tira_pele=True,
         faixa_pele=0.02, punho=None, afasta_manga=0.002, nome='luva', borda=0.0025, pele_fixa=False):
    """luva ajustada à mão (lado 'L' ou 'R'): a pele da mão e do pulso (até 'cano' m acima do pulso) copiada com os mesmos pesos
       e afastada 'espessura' m; dedos=False corta cada dedo 'corte_dedo' m além da junta da base (polegar: corte_polegar);
       tira_pele apaga a pele coberta (fica uma faixa de faixa_pele m na boca da luva e nas aberturas dos dedos);
       punho: dict(modo='fora' (cano largo por cima da barra da manga) | 'dentro' (punho de malha rente ao pulso),
       comp=0.07, abre=0.008, esp=0.004, mat=mat_); afasta_manga: a barra da manga que desce perto da luva (amassado da
       simulação) é levada para fora dela com essa folga (m); pele_fixa: o corpo não muda — onde a pele chega perto da casca
       é a luva que se afasta (em vez de a pele ir para dentro dela). Devolve o objeto da luva."""
    E = _mg_eixo(lado); ids_ = {_MG_IDX.get('antebraco.' + lado), _MG_IDX.get('mao.' + lado)}
    gl_ = {g.index: _MG_IDX[g.name] for g in corpo.vertex_groups}
    Pw = [corpo.matrix_world @ v.co for v in corpo.data.vertices]
    noBraco = [sum(g.weight for g in v.groups if gl_.get(g.group) in ids_) > 0.5 for v in corpo.data.vertices]
    sP = E['La'] - cano                                                                    # boca da luva no eixo
    Fd = _mg_dedos(lado, corte_dedo, corte_polegar, E) if not dedos else None
    F0 = []
    for i, p in enumerate(Pw):
        if not noBraco[i]: F0.append(1.0); continue
        s_ = (p - E['co']).dot(E['da']); f_ = sP - s_
        if Fd is not None: f_ = max(f_, Fd[i])
        F0.append(f_)
    # ---- cópia da pele coberta ----
    bm = bmesh.new(); bm.from_mesh(corpo.data); bm.transform(corpo.matrix_world); bm.verts.ensure_lookup_table()
    for lay in list(bm.verts.layers.shape.values()): bm.verts.layers.shape.remove(lay)
    F = {v: F0[v.index] for v in bm.verts}
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if F[v] > 0.02 or not noBraco[v.index]], context='VERTS')
    F = {v: F[v] for v in bm.verts}
    _mg_corta(bm, F)
    bm.normal_update()
    N_ = {v: v.normal.copy() for v in bm.verts}
    for _ in range(3):
        N_ = {v: (N_[v]*2 + sum((N_[e.other_vert(v)] for e in v.link_edges), Vector())).normalized() for v in bm.verts}
    for v in bm.verts: v.co = v.co + N_[v]*espessura
    _mg_lisa(bm, alisa, 0.5, fixo=lambda v: v.is_boundary)
    # folga mínima até a pele (a mão inteira do lado, não só a parte copiada)
    pele = _mg_fonte(corpo, _mg_braco(lado, ('antebraco', 'mao')))
    n_fora = 0
    for v in bm.verts:
        q, nq, fi, dd = pele['bvh'].find_nearest(v.co)
        if q is None: continue
        d_ = (v.co - q).dot(nq)
        if d_ < espessura*0.7: v.co = v.co + nq*(espessura*0.7 - d_); n_fora += 1
    ob = _mg_objeto(nome + '_' + lado, bm, mat_, borda=borda)
    print('mangas: %s com %d vértices (%s), %d empurrados para fora da pele' % (ob.name, len(ob.data.vertices), 'inteira' if dedos else 'sem dedos', n_fora))
    # ---- a pele coberta sai do corpo (fica uma faixa na boca e nas aberturas) ----
    cob = [F0[i] < 0 for i in range(len(F0))]
    vid_ = corpo.data.attributes.get('vid')
    cob_vid = {vid_.data[i].value for i, c_ in enumerate(cob) if c_} if vid_ else None
    if tira_pele:
        import heapq as _hqm
        viz = defaultdict(list)
        for e in corpo.data.edges:
            a_, b_ = e.vertices; L_ = (Pw[a_] - Pw[b_]).length; viz[a_].append((b_, L_)); viz[b_].append((a_, L_))
        d_ = {i: 0.0 for i in range(len(cob)) if cob[i] and any(not cob[j] for j, _ in viz[i])}; h_ = [(0.0, i) for i in d_]
        while h_:
            dd, i = _hqm.heappop(h_)
            if dd > d_.get(i, 1e9) or dd > faixa_pele: continue
            for j, L_ in viz[i]:
                if cob[j] and dd + L_ < d_.get(j, 1e9): d_[j] = dd + L_; _hqm.heappush(h_, (dd + L_, j))
        fundo = [cob[i] and d_.get(i, 1e9) > faixa_pele for i in range(len(cob))]
        bmc = bmesh.new(); bmc.from_mesh(corpo.data); bmc.faces.ensure_lookup_table()
        sai = [f for f in bmc.faces if all(fundo[v.index] for v in f.verts)]
        nk = len(corpo.data.shape_keys.key_blocks) if corpo.data.shape_keys else 0
        bmesh.ops.delete(bmc, geom=sai, context='FACES'); bmesh.ops.delete(bmc, geom=[v for v in bmc.verts if not v.link_faces], context='VERTS')
        bmc.to_mesh(corpo.data); bmc.free(); corpo.data.update()
        nk2 = len(corpo.data.shape_keys.key_blocks) if corpo.data.shape_keys else 0
        print('mangas: %d faces de pele sob %s removidas (formas %d -> %d)' % (len(sai), ob.name, nk, nk2))
    # a pele que fica coberta (faixa das bocas) vai para dentro da luva, pelo menos 1 mm (nada aparece numa ruga da casca)
    if cob_vid is not None and pele_fixa:                                                  # a luva cede: cada face que passa a menos de 1 mm
        vid_ = corpo.data.attributes.get('vid'); me_ = ob.data; Mo = ob.matrix_world; Mi_o = Mo.inverted(); n_ = 0   # da pele (ou abaixo dela) sobe
        Pp = [corpo.matrix_world @ v.co for v in corpo.data.vertices if vid_.data[v.index].value in cob_vid]
        bmg = bmesh.new(); bmg.from_mesh(me_); bd_ = {v.index for v in bmg.verts if v.is_boundary}; bmg.free()   # a boca fica (como acima)
        for _ in range(4):
            Pg = [Mo @ v.co for v in me_.vertices]; bvg = _MG_BVH.FromPolygons(Pg, [p.vertices[:] for p in me_.polygons]); sobe = {}
            bvb = _MG_BVH.FromPolygons([Pg[i] for i in bd_], [(k, k, k) for k in range(len(bd_))]) if bd_ else None
            for p in Pp:
                q, nq, fi, dd = bvg.find_nearest(p, 0.01)
                if q is None or (bvb and bvb.find_nearest(q, 0.003)[0] is not None): continue
                d0 = (p - q).dot(nq)
                if -0.0012 < d0 < 0.004:
                    for i in me_.polygons[fi].vertices:
                        if i not in sobe or sobe[i].length < d0 + 0.0012: sobe[i] = nq*(d0 + 0.0012)
            if not sobe: break
            for i, x in sobe.items(): v = me_.vertices[i]; v.co = Mi_o @ (Mo @ v.co + x)
            me_.update(); n_ += len(sobe)
        if n_: print('mangas: %d vértices de %s afastados da pele (o corpo fica como está)' % (n_, ob.name))
    elif cob_vid is not None:
        vid_ = corpo.data.attributes.get('vid'); me_ = ob.data; Pg = [ob.matrix_world @ v.co for v in me_.vertices]
        bvg = _MG_BVH.FromPolygons(Pg, [p.vertices[:] for p in me_.polygons])
        bd_ = set()
        bmg = bmesh.new(); bmg.from_mesh(me_)
        for v in bmg.verts:
            if v.is_boundary: bd_.add(v.index)
        bmg.free()
        bvb = _MG_BVH.FromPolygons([Pg[i] for i in bd_], [(k, k, k) for k in range(len(bd_))]) if bd_ else None
        kbs = corpo.data.shape_keys.key_blocks if corpo.data.shape_keys else []
        Mi = corpo.matrix_world.inverted(); n_ = 0
        for v in corpo.data.vertices:
            if vid_.data[v.index].value not in cob_vid: continue
            p = corpo.matrix_world @ v.co; q, nq, fi, dd = bvg.find_nearest(p, 0.01)
            if q is None or (bvb and bvb.find_nearest(q, 0.003)[0] is not None): continue
            d0 = (p - q).dot(nq)
            if -0.001 < d0 < 0.004:
                dl_ = Mi.to_3x3() @ (nq*(-0.001 - d0)); v.co += dl_; n_ += 1
                for kb in kbs: kb.data[v.index].co += dl_
        corpo.data.update()
        if n_: print('mangas: %d vértices de pele levados para dentro de %s' % (n_, ob.name))
    if afasta_manga: _mg_afasta(cam, ob, lado, afasta_manga)
    if punho:
        pp = dict(punho); pp.setdefault('cano', cano)
        _luva_punho(lado, ob, pp, pp.get('mat', mat_), nome)
    return ob

def _mg_afasta(baixo, peca, lado, folga, fundo=0.008, alcance=0.02):
    """vértices do braço de 'baixo' (pano) que ficaram a menos de 'folga' da peça (ou até 'fundo' m dentro dela: mais fundo é
       pano escondido no braço) vão para fora dela, na normal da peça"""
    me = peca.data; P = [peca.matrix_world @ v.co for v in me.vertices]; bv = _MG_BVH.FromPolygons(P, [p.vertices[:] for p in me.polygons])
    gb = {g.index for g in baixo.vertex_groups if g.name in {o + '.' + lado for o in ('braco', 'antebraco', 'mao')}}
    Mw = baixo.matrix_world; Mi = Mw.inverted(); n = 0
    for v in baixo.data.vertices:
        if sum(g.weight for g in v.groups if g.group in gb) < 0.5: continue
        p = Mw @ v.co; q, nq, fi, dd = bv.find_nearest(p, alcance)
        if q is None: continue
        d_ = (p - q).dot(nq)
        if -fundo < d_ < folga: v.co = Mi @ (p + nq*(folga - d_)); n += 1
    baixo.data.update()
    if n: print('mangas: %d vértices de %s afastados de %s' % (n, baixo.name, peca.name))

def _luva_punho(lado, gl, pp, mat_, nome):
    """'fora': cano largo da barra da manga (mediana) até comp m acima, por cima dela, afinando até a luva além da barra (afina m);
       o pano por baixo sai. 'dentro': punho de malha rente à luva, do pulso até comp m acima (no máximo o cano da luva)."""
    E = _mg_eixo(lado); modo = pp.get('modo', 'fora'); comp = pp.get('comp', 0.07); esp = pp.get('esp', 0.004); abre = pp.get('abre', 0.008)
    fl = _mg_fonte(gl)
    if modo == 'fora':
        mg = _mg_fonte(cam, _mg_braco(lado))
        sb = _mg_barra(lado, E)
        if sb is None: print('mangas: punho de luva sem manga no braço', lado); modo = 'dentro'
    if modo == 'fora':
        s_top = sb[1] - comp; afina = pp.get('afina', 0.022); s_bot = sb[2] + afina
        G = _mg_grade(E, s_top - 0.02, s_bot + 0.02, [(mg, 0.002, 'manga'), (fl, 0.0015, 'luva')], [(fl, 0.0)], na=48,
                      prolonga=('manga', sb[2], afina))
        ob = _mg_faixa(nome + '_punho_' + lado, E, G, s_top, s_bot, esp, mat_, abre=abre, dentro_top=-0.004, dentro_bot=-0.001,
                       barriga=0.15, sulcos=pp.get('sulcos', (0.55,)))
        if pp.get('corta_manga', True): _mg_corta_manga(lado, E, s_top + 0.012)
    else:
        comp = min(comp, pp['cano'] - 0.004); s_top = E['La'] - comp; s_bot = E['La'] + 0.006
        G = _mg_grade(E, s_top - 0.02, s_bot + 0.02, [(fl, 0.0008, 'luva')], [(fl, -0.0008)], na=48)
        ob = _mg_faixa(nome + '_malha_' + lado, E, G, s_top, s_bot, esp, mat_, abre=0.0, dentro_top=-0.0015, dentro_bot=-0.001,
                       barriga=0.1, sulcos=pp.get('sulcos', (0.33, 0.66)))
        _mg_afasta(cam, ob, lado, 0.002)
    return ob

# ---------- barra da manga do pano: s da borda aberta no braço (mín, mediana, máx) ----------
def _mg_barra(lado, E):
    bm = bmesh.new(); bm.from_mesh(cam.data); bm.transform(cam.matrix_world)
    gm = {g.index: g.name for g in cam.vertex_groups}; dl = bm.verts.layers.deform.active
    bones = {o + '.' + lado for o in ('braco', 'antebraco', 'mao')}
    ss_ = []; todos = []
    for v in bm.verts:
        w_ = sum(x for g, x in v[dl].items() if gm.get(g) in bones) if dl else 0
        if w_ > 0.5 and (v.co - E['co']).length < 0.45:
            todos.append(v.co.copy())
            if v.is_boundary: ss_.append(E['s_de'](v.co))
    bm.free()
    if len(ss_) < 6 and todos:                                                            # manga fechada (camada com casca, tronco.py: a borda é a
        NB = 24; mx = [None]*NB                                                           # volta da espessura): a ponta da manga em cada ângulo
        for p in todos:
            s = E['s_de'](p)
            if s < 0.02: continue
            d_ = p - E['centro'](s)
            if d_.length < 1e-6: continue
            k = int(E['ang'](s, d_.normalized())/(2*math.pi)*NB) % NB; mx[k] = s if mx[k] is None else max(mx[k], s)
        ss_ = [x for x in mx if x is not None]
    if len(ss_) < 6: return None
    ss_.sort(); n = len(ss_)
    # a borda de dentro do pano (casca da espessura) também é borda: o que vale é a volta mais baixa
    return (ss_[0], ss_[n//2], ss_[-1])

# ---------- grade de anéis em volta do eixo: envoltória (raio de fora), raio de dentro e pesos ----------
def _mg_grade(E, s0, s1, fora, dentro, na=48, ds=0.004, prolonga=None, janela=0.012):
    """fora: [(fonte, folga, rótulo)] — o raio de fora em cada (s, ângulo) é o maior acerto + folga; dentro: [(fonte, folga)]
       (o menor acerto); prolonga=(rótulo, s_fim, comp): além de s_fim a fonte rotulada continua com o raio da última volta,
       afinando até sumir em comp m (cano que afina da manga para a luva)"""
    ns = max(3, int(round((s1 - s0)/ds)) + 1); S_ = [s0 + (s1 - s0)*j/(ns - 1) for j in range(ns)]
    env = [[None]*na for _ in S_]; inn = [[None]*na for _ in S_]; pes = [[None]*na for _ in S_]; rot = [[None]*na for _ in S_]
    ult = {}
    for j, s in enumerate(S_):
        c_ = E['centro'](s)
        for k in range(na):
            a_ = 2*math.pi*k/na; d_ = E['dir'](s, a_)
            for fonte, folga, rotulo in fora:
                if fonte['bvh'] is None: continue
                h = fonte['bvh'].ray_cast(c_ + d_*0.2, -d_, 0.2)
                if h[0] is None: continue
                r_ = 0.2 - h[3] + folga
                if prolonga and rotulo == prolonga[0]:
                    if s <= prolonga[1]: ult[k] = (r_, _mg_peso_em(fonte, h[2], h[0]))
                if env[j][k] is None or r_ > env[j][k]:
                    env[j][k] = r_; pes[j][k] = _mg_peso_em(fonte, h[2], h[0]); rot[j][k] = rotulo
            for fonte, folga in dentro:
                if fonte['bvh'] is None: continue
                h = fonte['bvh'].ray_cast(c_ + d_*0.2, -d_, 0.2)
                if h[0] is None: continue
                r_ = 0.2 - h[3] + folga
                if inn[j][k] is None or r_ < inn[j][k]: inn[j][k] = r_
    if prolonga:                                                                          # cano que afina além da barra da manga
        rot_, s_fim, comp = prolonga
        for j, s in enumerate(S_):
            if s <= s_fim: continue
            t_ = _mg_ss(s_fim, s_fim + comp, s)
            for k in range(na):
                if k not in ult: continue
                rr = ult[k][0]*(1 - t_) + (env[j][k] or 0.0)*t_
                if env[j][k] is None or rr > env[j][k]: env[j][k] = rr; pes[j][k] = ult[k][1] if pes[j][k] is None else pes[j][k]
    def enche(G):                                                                         # buracos: o vizinho mais perto em s, depois em ângulo
        for k in range(na):
            col = [G[j][k] for j in range(ns)]
            for j in range(ns):
                if col[j] is None:
                    vz = [(abs(jj - j), col[jj]) for jj in range(ns) if col[jj] is not None]
                    if vz: G[j][k] = min(vz, key=lambda x: x[0])[1]
        for j in range(ns):
            for k in range(na):
                if G[j][k] is None:
                    vz = [G[j][(k + sg*dk) % na] for dk in range(1, na//2) for sg in (1, -1) if G[j][(k + sg*dk) % na] is not None]
                    if vz: G[j][k] = vz[0]
    enche(env); enche(inn); enche(pes)
    for j in range(ns):                                                                   # suaviza em volta sem encolher
        r_ = env[j]
        if any(x is None for x in r_): continue
        for _ in range(3): r_ = [max(r_[k], (r_[k - 1] + r_[(k + 1) % na])/2) for k in range(na)]
        env[j] = r_
    jn = max(1, int(round(janela/ds)))                                                    # pano dobrado é firme: não acompanha ruga miúda
    env = [[max(env[jj][k] for jj in range(max(0, j - jn), min(ns, j + jn + 1)) if env[jj][k] is not None) for k in range(na)] for j in range(ns)]
    for _ in range(2): env = [[(env[max(0, j - 1)][k] + 2*env[j][k] + env[min(ns - 1, j + 1)][k])/4 for k in range(na)] for j in range(ns)]
    return dict(S=S_, env=env, inn=inn, pes=pes, rot=rot, na=na, ds=(s1 - s0)/(ns - 1), s0=s0)
def _mg_g(G, chave, s, k):
    f_ = (s - G['s0'])/G['ds']; j = max(0, min(len(G['S']) - 2, int(math.floor(f_)))); t_ = max(0.0, min(1.0, f_ - j))
    a_, b_ = G[chave][j][k], G[chave][j + 1][k]
    if chave == 'pes': return _mg_mistura(a_ or {}, b_ or {}, t_)
    if a_ is None or b_ is None: return a_ if b_ is None else b_
    return a_*(1 - t_) + b_*t_

# ---------- faixa fechada em volta do braço (rolo, punho, cano): seção arredondada varrida em volta do eixo ----------
def _mg_faixa(nome, E, G, s_top, s_bot, esp, mats, abre=0.0, dentro_top=-0.003, dentro_bot=None, barriga=0.25, sulcos=(),
              filete=None, liso=True):
    """seção: face de fora (v = 0 embaixo, no s_bot, até v = 1 em cima, no s_top) a env + esp·perfil(v) + abre·v²,
       dobra de cima arredondada até dentro (env + dentro_top: por baixo da manga), face de dentro e dobra de baixo
       (até inn + dentro_bot se dado, senão env − esp). Os pesos vêm da grade (camada de baixo)."""
    na = G['na']; s_tops = list(s_top) if isinstance(s_top, (list, tuple)) else [s_top]*na
    def perfil(v):
        b_ = 1 - barriga + barriga*math.sin(math.pi*v)
        for sv in sulcos: b_ -= 0.35*math.exp(-((v - sv)/0.07)**2)
        return b_
    def pt(s, r_, k): return E['centro'](s) + E['dir'](s, 2*math.pi*k/na)*r_
    rodas = 5; nf = 14
    secs = []                                                                             # por ângulo: lista de (ponto, s)
    for k in range(na):
        lin = []; s_top = s_tops[k]
        rin = lambda s: (_mg_g(G, 'inn', s, k) + dentro_bot) if dentro_bot is not None and _mg_g(G, 'inn', s, k) is not None else _mg_g(G, 'env', s, k) - esp
        rout = lambda v: _mg_g(G, 'env', s_bot + (s_top - s_bot)*v, k) + esp*perfil(v) + abre*v*v
        # dobra de baixo: de dentro para fora, meia volta que passa um pouco além de s_bot
        ri0, ro0 = rin(s_bot), rout(0.0); mb = min(esp*0.9, max(0.002, (ro0 - ri0)/2))
        for q in range(rodas + 1):
            a_ = math.pi*q/rodas; rm = (ri0 + ro0)/2; rr = (ro0 - ri0)/2
            lin.append((pt(s_bot + mb*math.sin(a_)*(1 if s_bot > s_top else -1), rm - rr*math.cos(a_), k), s_bot))
        for q in range(1, nf):
            v = q/nf; s = s_bot + (s_top - s_bot)*v; lin.append((pt(s, rout(v), k), s))
        ro1 = rout(1.0); ri1 = _mg_g(G, 'env', s_top, k) + dentro_top; mt = min(esp*0.9, max(0.002, (ro1 - ri1)/2))
        for q in range(rodas + 1):
            a_ = math.pi*q/rodas; rm = (ri1 + ro1)/2; rr = (ro1 - ri1)/2
            lin.append((pt(s_top - mt*math.sin(a_)*(1 if s_bot > s_top else -1), rm + rr*math.cos(a_), k), s_top))
        for q in range(1, 4):                                                             # face de dentro, de cima para baixo
            v = 1 - q/4; s = s_bot + (s_top - s_bot)*v; r_ = (_mg_g(G, 'env', s, k) + dentro_top)*v + rin(s)*(1 - v)
            lin.append((pt(s, r_, k), s))
        secs.append(lin)
    nm = len(secs[0]); bm = bmesh.new(); VV = [[bm.verts.new(p) for p, s in lin] for lin in secs]
    for k in range(na):
        for m in range(nm):
            try: bm.faces.new((VV[k][m], VV[(k + 1) % na][m], VV[(k + 1) % na][(m + 1) % nm], VV[k][(m + 1) % nm]))
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _mg_grava_pesos(bm, [_mg_g(G, 'pes', s, k) for k in range(na) for p, s in secs[k]])
    ob = _mg_objeto(nome, bm, mats, liso=liso)
    if filete:                                                                            # filete: tubinho na quina de cima, por fora
        mat_f, rf = filete; bm2 = bmesh.new(); nt = 8; anel = []
        for k in range(na):
            s_top = s_tops[k]; s = s_top + rf*0.2*(1 if s_bot > s_top else -1); ro1 = _mg_g(G, 'env', s_top, k) + esp*perfil(1.0) + abre
            c2 = E['centro'](s); d2 = E['dir'](s, 2*math.pi*k/na); t2 = E['quadro'](s)[0]
            cc = c2 + d2*(ro1 - rf*0.35)
            anel.append([bm2.verts.new(cc + (d2*math.cos(2*math.pi*q/nt) + t2*math.sin(2*math.pi*q/nt))*rf) for q in range(nt)])
        for k in range(na):
            for q in range(nt): bm2.faces.new((anel[k][q], anel[(k + 1) % na][q], anel[(k + 1) % na][(q + 1) % nt], anel[k][(q + 1) % nt]))
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
        _mg_grava_pesos(bm2, [_mg_g(G, 'pes', s_tops[k], k) for k in range(na) for q in range(nt)])
        _mg_objeto(nome + '_filete', bm2, mat_f)
    return ob

# ======================================== manga dobrada (rolo) ========================================
def manga_dobrada(lado, mat_, abaixo_cotovelo=None, largura=0.045, esp=0.007, voltas=2, corta_manga=True, sobra=0.012, segue_barra=False, nome='manga_rolo'):
    """rolo de pano na barra da manga: a dobra de baixo fica abaixo_cotovelo m abaixo do cotovelo (no antebraço; None = na
       barra que o pano já tem) e o rolo sobe 'largura' m por cima da manga, em 'voltas' gomos. A borda de cima tem de
       ficar acima da barra do pano em toda a volta (senão aparece pele entre a manga e o rolo): gere a roupa com manga= que
       chegue abaixo da dobra. segue_barra: onde a barra fica acima da borda de cima, a borda sobe junto (rolo enviesado).
       corta_manga: o pano por baixo do rolo sai (fica 'sobra' m por dentro da dobra de cima) — a barra amassada da simulação
       some e nada fura o rolo; com o rolo todo no antebraço, uma sobra maior (~3 cm) segura a manga por baixo dele quando o
       cotovelo dobra muito (a manga sobe e não abre fresta)."""
    E = _mg_eixo(lado); sb = _mg_barra(lado, E)
    if sb is None: print('mangas: braço', lado, 'sem manga para dobrar'); return None
    s_bot = sb[2] + 0.002 if abaixo_cotovelo is None else abaixo_cotovelo; s_top = s_bot - largura
    mg = _mg_fonte(cam, _mg_braco(lado)); pl = _mg_fonte(corpo, _mg_braco(lado))
    G = _mg_grade(E, s_top - (0.05 if segue_barra else 0.02), s_bot + 0.02, [(mg, 0.0015, 'manga'), (pl, 0.003, 'pele')], [(pl, 0.0)], na=48)
    na = G['na']; tops = []
    for k in range(na if segue_barra else 0):                                                                   # onde a manga (por fora da pele) acaba, neste ângulo
        fim = None
        for j, sj in enumerate(G['S']):
            if G['rot'][j][k] == 'manga': fim = sj
            elif fim is not None and sj > fim + 0.012: break
        tops.append(min(s_top, (fim if fim is not None else s_top) - 0.008))
    if segue_barra:
        for _ in range(2): tops = [min(tops[k], (tops[k - 1] + tops[(k + 1) % na])/2) for k in range(na)]   # sobe sem degrau
        for _ in range(3): tops = [(tops[k - 1] + 2*tops[k] + tops[(k + 1) % na])/4 for k in range(na)]
        tops = [min(t_, s_bot - 0.02) for t_ in tops]
    else:
        tops = [s_top]*na
        if s_top > sb[0] - 0.002: print('mangas: AVISO braço %s: a barra do pano sobe até s=%.3f, acima da borda do rolo (%.3f) — pele à mostra entre manga e rolo' % (lado, sb[0], s_top))
    sulcos = [k/voltas for k in range(1, voltas)]
    ob = _mg_faixa(nome + '_' + lado, E, G, tops, s_bot, esp, mat_, abre=0.0, dentro_top=-0.004, dentro_bot=0.0025, barriga=0.3, sulcos=sulcos)
    if corta_manga: _mg_corta_manga(lado, E, [t_ + sobra for t_ in tops] if segue_barra else s_top + sobra)
    _mg_confere_pele(lado, E, s_bot + 0.01, s_bot + 0.04)
    print('mangas: %s de s=%s a %.3f (barra da manga %.3f–%.3f; cotovelo em s=0)' % (ob.name, ('%.3f' % s_top) if not segue_barra else '%.3f–%.3f' % (min(tops), max(tops)), s_bot, sb[0], sb[2]))
    return ob
def _mg_confere_pele(lado, E, s0, s1):
    """avisa se falta pele no braço entre s0 e s1 (o pano apagou a pele por baixo da manga: gerar com manga= mais curta)"""
    pl = _mg_fonte(corpo, _mg_braco(lado)); falta = 0; n = 0
    for j in range(5):
        s = s0 + (s1 - s0)*j/4; c_ = E['centro'](s)
        for k in range(12):
            d_ = E['dir'](s, 2*math.pi*k/12); n += 1
            if pl['bvh'] is None or pl['bvh'].ray_cast(c_ + d_*0.2, -d_, 0.2)[0] is None: falta += 1
    if falta > n*0.1: print('mangas: AVISO braço %s sem pele entre s=%.3f e %.3f (%d de %d raios): a manga do pano é comprida demais para dobrar aí' % (lado, s0, s1, falta, n))
def _mg_corta_manga(lado, E, s_corte):
    """corta a manga do pano além de s_corte (número, ou lista de 'na' valores por ângulo em volta do eixo)"""
    bm = bmesh.new(); bm.from_mesh(cam.data); dl = bm.verts.layers.deform.active; Mw = cam.matrix_world
    gm = {g.index: g.name for g in cam.vertex_groups}; bones = {o + '.' + lado for o in ('braco', 'antebraco', 'mao')}
    lim = list(s_corte) if isinstance(s_corte, (list, tuple)) else None
    F = {}
    for v in bm.verts:
        w_ = sum(x for g, x in v[dl].items() if gm.get(g) in bones) if dl else 0
        if w_ <= 0.5: F[v] = -1.0; continue
        p = Mw @ v.co; sv = E['s_de'](p)
        if lim:
            d_ = p - E['centro'](sv); a_ = E['ang'](sv, d_.normalized()) if d_.length > 1e-6 else 0.0
            f_ = a_/(2*math.pi)*len(lim); k0 = int(f_) % len(lim); t_ = f_ - int(f_); sc = lim[k0]*(1 - t_) + lim[(k0 + 1) % len(lim)]*t_
        else: sc = s_corte
        F[v] = sv - sc
    n0 = len(bm.faces); _mg_corta(bm, F)
    print('mangas: manga %s cortada em s=%s (%d faces a menos)' % (lado, ('%.3f–%.3f' % (min(lim), max(lim))) if lim else '%.3f' % s_corte, n0 - len(bm.faces)))
    bm.to_mesh(cam.data); bm.free(); cam.data.update()

# ======================================== punho dobrado de casaco ========================================
def punho_dobrado(lado, mat_, mat_filete=None, largura=0.066, esp=0.005, abre=0.009, filete=0.0028, corta_manga=True, nome='punho'):
    """punho largo virado na barra da manga (casaco): da barra sobe 'largura' m por cima da manga, abrindo 'abre' m em cima;
       filete (raio em m) de mat_filete na quina de cima; corta_manga tira o pano por baixo do punho"""
    E = _mg_eixo(lado); sb = _mg_barra(lado, E)
    if sb is None: print('mangas: braço', lado, 'sem manga para o punho'); return None
    s_bot = sb[2] + 0.003; s_top = s_bot - largura
    mg = _mg_fonte(cam, _mg_braco(lado)); pl = _mg_fonte(corpo, _mg_braco(lado))
    G = _mg_grade(E, s_top - 0.02, s_bot + 0.02, [(mg, 0.0015, 'manga')], [(pl, 0.0)], na=48, prolonga=('manga', sb[0], 0.5))
    ob = _mg_faixa(nome + '_' + lado, E, G, s_top, s_bot, esp, mat_, abre=abre, dentro_top=-0.004, dentro_bot=None, barriga=0.12,
                   filete=(mat_filete, filete) if mat_filete else None)
    if corta_manga: _mg_corta_manga(lado, E, s_top + 0.012)
    print('mangas: %s de s=%.3f a %.3f (barra %.3f–%.3f)' % (ob.name, s_top, s_bot, sb[0], sb[2]))
    return ob

# ======================================== remendo no cotovelo ========================================
def remendo_cotovelo(lado, mat_, larg=0.075, alt=0.10, desce=0.005, esp=0.0016, borda=0.002, mat_costura=None, costura=0.007, giro=0.0,
                     alisa=2, nome='remendo', so_fora=False):
    """remendo oval atrás do cotovelo: o pano da manga dentro da elipse ('alt' m ao longo do braço, 'larg' m em volta,
       centro 'desce' m abaixo do cotovelo, girado 'giro' graus para fora) copiado com os mesmos pesos e afastado esp m,
       com borda de 'borda' m de altura; segue cada ruga da manga e dobra junto com ela. mat_costura: faixa de 'costura' m
       na volta de fora (pesponto). so_fora: a manga é uma camada com casca (tronco.py): só a face de fora é copiada."""
    E = _mg_eixo(lado); s0 = desce; t_, u_, w_ = E['quadro'](s0)
    tras = Vector((0, 1, 0)); tras = (tras - t_*tras.dot(t_)).normalized()
    fora_ = Vector((1 if lado == 'L' else -1, 0, 0))                                      # lado de fora do braço
    a0 = E['ang'](s0, (tras + (fora_ - t_*fora_.dot(t_)).normalized()*math.tan(math.radians(giro))).normalized())
    mg = _mg_fonte(cam, _mg_braco(lado))
    h0 = mg['bvh'].ray_cast(E['centro'](s0) + E['dir'](s0, a0)*0.2, -E['dir'](s0, a0), 0.2)
    if h0[0] is None: print('mangas: remendo sem manga no cotovelo', lado); return None
    r0 = 0.2 - h0[3]
    bm = bmesh.new(); bm.from_mesh(cam.data); bm.transform(cam.matrix_world)
    for lay in list(bm.verts.layers.shape.values()): bm.verts.layers.shape.remove(lay)
    dl = bm.verts.layers.deform.active; gm = {g.index: _MG_IDX.get(g.name) for g in cam.vertex_groups}
    ok_ = _mg_braco(lado)
    F = {}
    for v in bm.verts:
        w_ = {gm[g]: x for g, x in v[dl].items() if gm.get(g) is not None}
        if not ok_(0, v.co, w_): F[v] = 9.0; continue
        sv = E['s_de'](v.co); c_ = E['centro'](sv); d_ = v.co - c_; tt = E['quadro'](sv)[0]; d_ -= tt*d_.dot(tt)
        if d_.length < 1e-6: F[v] = 9.0; continue
        da_ = (E['ang'](sv, d_.normalized()) - a0 + math.pi) % (2*math.pi) - math.pi
        F[v] = ((sv - s0)/(alt/2))**2 + (da_*r0/(larg/2))**2 - 1
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if F[v] > 0.6], context='VERTS')
    if so_fora:                                                                           # a casca de dentro (forro, normal para o eixo) sai
        bm.normal_update()
        dentro_ = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - E['centro'](E['s_de'](f.calc_center_median()))) < 0]
        bmesh.ops.delete(bm, geom=dentro_, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    F = {v: F[v] for v in bm.verts}
    _mg_corta(bm, F)
    bm.normal_update(); N_ = {v: v.normal.copy() for v in bm.verts}
    for _ in range(4): N_ = {v: (N_[v]*2 + sum((N_[e.other_vert(v)] for e in v.link_edges), Vector())).normalized() for v in bm.verts}
    if sum(N_[v].dot(v.co - E['centro'](E['s_de'](v.co))) for v in bm.verts) < 0: N_ = {v: -n_ for v, n_ in N_.items()}
    for v in bm.verts: v.co = v.co + N_[v]*esp
    _mg_lisa(bm, alisa, 0.4, fixo=lambda v: v.is_boundary)
    if mat_costura:                                                                       # volta da costura: corte limpo na elipse de dentro
        k_ = 1 - costura/min(alt, larg)*2
        F2 = {}
        for v in bm.verts:
            sv = E['s_de'](v.co); c_ = E['centro'](sv); d_ = v.co - c_; tt = E['quadro'](sv)[0]; d_ -= tt*d_.dot(tt)
            da_ = (E['ang'](sv, d_.normalized()) - a0 + math.pi) % (2*math.pi) - math.pi
            F2[v] = ((sv - s0)/(alt/2*k_))**2 + (da_*r0/(larg/2*k_))**2 - 1
        _mg_corta(bm, F2, apaga=False)
        for f in bm.faces: f.material_index = 1 if sum(F2.get(v, 0.0) for v in f.verts)/len(f.verts) > 0 else 0
    dl2 = bm.verts.layers.deform.active
    for v in bm.verts:                                                                    # pesos na ordem dos grupos do corpo (os do corte já vêm interpolados)
        ws = {g: x for g, x in v[dl2].items()}; v[dl2].clear()
        for g, x in _mg_norm({gm[g]: x for g, x in ws.items() if gm.get(g) is not None}).items(): v[dl2][g] = x
    ob = _mg_objeto(nome + '_' + lado, bm, [mat_, mat_costura] if mat_costura else mat_, borda=borda)
    print('mangas: %s (%.0f×%.0f cm) atrás do cotovelo, %d vértices, raio da manga %.3f' % (ob.name, alt*100, larg*100, len(ob.data.vertices), r0))
    return ob

# ======================================== desfaz a pintura antiga ========================================
def despinta_pele(nome_mat):
    """faces do corpo pintadas com nome_mat (pinta_pele) voltam a ser pele"""
    ip = next((i for i, m_ in enumerate(corpo.data.materials) if m_ and m_.name == 'pele'), None)
    il = {i for i, m_ in enumerate(corpo.data.materials) if m_ and m_.name.split('.')[0] == nome_mat}
    if ip is None or not il: return 0
    n = 0
    for p in corpo.data.polygons:
        if p.material_index in il: p.material_index = ip; n += 1
    return n
def repinta_manga(troca):
    """no pano da camisa, só nas mangas: faces do material a passam ao material b (troca = {nome a: nome b})"""
    ib = {m_.name: i for i, m_ in enumerate(cam.data.materials)}
    gb = {g.index for g in cam.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
    n = 0
    for p in cam.data.polygons:
        if sum(sum(g.weight for g in cam.data.vertices[i].groups if g.group in gb) for i in p.vertices)/len(p.vertices) < 0.35: continue
        for a_, b_ in troca.items():
            if p.material_index == ib.get(a_) and b_ in ib: p.material_index = ib[b_]; n += 1
    return n
