# ---------------- peças comuns dos figurinos dos NPCs (executado pelos figurino_<papel>.py) ----------------
def pinta_camisa(regras, cores, cortes_z=(), cortes_x=()):
    """repinta o pano da camisa por região: regras(c, wa, dg, dm) -> chave de cores (cores: chave -> material)"""
    bm_ = bmesh.new(); bm_.from_mesh(cam.data)
    for z_ in cortes_z: bmesh.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], plane_co=(0, 0, z_), plane_no=(0, 0, 1))
    for x_ in cortes_x:
        for s_ in (1, -1): bmesh.ops.bisect_plane(bm_, geom=bm_.verts[:] + bm_.edges[:] + bm_.faces[:], plane_co=(s_*x_, 0, 0), plane_no=(1, 0, 0))
    bm_.to_mesh(cam.data); bm_.free(); cam.data.update()
    for m_ in cores.values():
        if m_.name not in [x.name for x in cam.data.materials]: cam.data.materials.append(m_)
    ib = {m_.name: i for i, m_ in enumerate(cam.data.materials)}
    gi = {g.index for g in cam.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
    wb = [_pb(v, gi) for v in cam.data.vertices]; vbr = {i for i, w in enumerate(wb) if w > 0.5}
    dg = _borda_dist(cam, lambda c: c.z > 1.40 and abs(c.x) < 0.12); dm = _borda_dist(cam, lambda c, i: i in vbr)
    for p in cam.data.polygons:
        vs = p.vertices; c = p.center
        p.material_index = ib[cores[regras(c, sum(wb[i] for i in vs)/len(vs), min(dg[i] for i in vs), min(dm[i] for i in vs))].name]
def cor_tenis(cores):
    for n_, h_ in zip(('tenis_cabedal', 'tenis_detalhe', 'tenis_lingua', 'tenis_entressola', 'tenis_solado', 'tenis_cadarco'), cores):
        m_ = bpy.data.materials.get(n_)
        if m_ and m_.use_nodes: _cor(m_, h_)
def cor_cabelo(h):
    for m_ in (M.get('cabelo'), bpy.data.materials.get('cabelo_cartao')):
        if m_ and m_.use_nodes: _cor(m_, h)
def pinta_pele(filtro, mat_):
    """faces de pele do corpo que passam no filtro(c, base do osso) ganham outro material (meia, luva…)"""
    corpo.data.materials.append(mat_); il = len(corpo.data.materials) - 1
    mp = {i for i, m_ in enumerate(corpo.data.materials) if m_ and m_.name == 'pele'}
    gn = {g.index: g.name for g in corpo.vertex_groups}
    for p in corpo.data.polygons:
        if p.material_index not in mp: continue
        v0 = corpo.data.vertices[p.vertices[0]]; base = gn[max(v0.groups, key=lambda g: g.weight).group].split('.')[0] if v0.groups else ''
        if filtro(p.center, base): p.material_index = il
def luvas(mat_, comp=0.075, dedos=False):
    for lado in ('L', 'R'):
        ma, mb = rig.matrix_world @ rig.data.bones['mao.' + lado].head_local, rig.matrix_world @ rig.data.bones['mao.' + lado].tail_local
        ex = (mb - ma).normalized(); cm = ma.lerp(mb, 0.22); CVb = [corpo.matrix_world @ v.co for v in corpo.data.vertices]
        rr = max([((q - cm) - ex*(q - cm).dot(ex)).length for q in CVb if abs((q - cm).dot(ex)) < 0.02 and (q - cm).length < 0.07] or [0.035]) + 0.004
        _peca('luva_' + lado, _cil(cm, rr*1.05, rr, comp, 18, _alinha(ex)), mat_, 'mao.' + lado)
def lenco(mat_, mat_borda=None, ponta=0.11):
    gol = [p for p in CV if p.z > 1.42 and abs(p.x) < 0.09]
    zg = (min(p.z for p in gol) + max(p.z for p in gol))/2 if gol else 1.46
    anel = [p for p in CV if abs(p.z - zg) < 0.012 and abs(p.x) < 0.085]                       # só a gola (o ombro da camiseta alargava o aro)
    rxl = (max(abs(p.x) for p in anel) if anel else 0.06) + 0.006; yf = min(p.y for p in anel) if anel else -0.05; yt = max(p.y for p in anel) if anel else 0.05
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=28, radius1=1.0, radius2=0.92, depth=0.04)
    _xf(bm, Matrix.Diagonal((rxl, (yt - yf)/2 + 0.006, 1, 1))); _xf(bm, Matrix.Translation((0, (yf + yt)/2, zg + 0.005))); _peca('lenco_gola', bm, mat_, 'peito')
    tri = bmesh.new(); vs = [tri.verts.new(v) for v in ((-0.065, yf - 0.004, zg - 0.008), (0.065, yf - 0.004, zg - 0.008), (0.0, yf - 0.02, zg - ponta))]; tri.faces.new(vs)
    bmesh.ops.solidify(tri, geom=tri.faces[:], thickness=0.005); _peca('lenco_ponta', tri, mat_, 'peito', liso=False)
    if mat_borda:
        b_ = bmesh.new(); vs = [b_.verts.new(v) for v in ((-0.07, yf - 0.006, zg - 0.006), (0.07, yf - 0.006, zg - 0.006), (0.0, yf - 0.023, zg - ponta - 0.008))]; b_.faces.new(vs)
        bmesh.ops.solidify(b_, geom=b_.faces[:], thickness=0.003); _peca('lenco_borda', b_, mat_borda, 'peito', liso=False)
    return zg, yf
def alca_ombro(x, z_ini=1.17, nome='alca', mat_=None, larg=0.042):
    """alça de mochila: da base, sobe pela frente, passa no ombro e desce pelas costas"""
    def frente(z): return _sup(CV, lambda p: abs(p.x - x) < 0.018 and abs(p.z - z) < 0.018 and p.y < 0, lambda s: min(p.y for p in s))
    def tras(z): return _sup(CV, lambda p: abs(p.x - x) < 0.018 and abs(p.z - z) < 0.018 and p.y > 0, lambda s: max(p.y for p in s))
    def topo(y): return _sup(CV, lambda p: abs(p.x - x) < 0.02 and abs(p.y - y) < 0.015, lambda s: max(p.z for p in s))
    pts = []
    for z in [z_ini + k*0.03 for k in range(10)]:
        y = frente(z)
        if y is not None: pts.append(Vector((x, y - 0.003, z)))
    if len(pts) < 3: return None
    yt_ = _sup(CV, lambda p: abs(p.x) < 0.1 and 1.12 < p.z < 1.38, lambda s: max(p.y for p in s)); yf_ = pts[-1].y
    for k in range(1, 8):
        y = yf_ + (yt_ - yf_)*k/8; z = topo(y)
        if z is not None: pts.append(Vector((x, y, z + 0.008)))
    for z in [1.42 - k*0.03 for k in range(3)]:
        y = tras(z)
        if y is not None: pts.append(Vector((x, y + 0.008, z)))
    return _peca(nome, _fita(pts, larg, 0.008), mat_, 'peito')
def cinto_contorno(z, mats, nome='cinto', alt=0.032):
    """cinto que segue o contorno de calça e blusa na altura z"""
    sec = [p for p in PV if abs(p.z - z) < 0.02] + [p for p in CV if abs(p.z - z) < 0.02 and abs(p.x) < 0.2]
    cy = (min(p.y for p in sec) + max(p.y for p in sec))/2; N_ = 48; ra = [0.0]*N_
    for p in sec:
        i_ = int(((math.atan2(p.y - cy, p.x)/(2*math.pi)) % 1.0)*N_) % N_; ra[i_] = max(ra[i_], math.hypot(p.x, p.y - cy))
    for _ in range(3): ra = [max(ra[i], (ra[i - 1] + ra[(i + 1) % N_])/2) for i in range(N_)]
    ra = [(ra[i - 1] + 2*ra[i] + ra[(i + 1) % N_])/4 + 0.006 for i in range(N_)]
    bm = bmesh.new(); an = []
    for dz in (-alt/2, alt/2): an.append([bm.verts.new((math.cos((i + 0.5)/N_*2*math.pi)*ra[i], cy + math.sin((i + 0.5)/N_*2*math.pi)*ra[i], z + dz)) for i in range(N_)])
    for i in range(N_): bm.faces.new((an[0][i], an[0][(i + 1) % N_], an[1][(i + 1) % N_], an[1][i]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _peca(nome, bm, mats, 'quadris')
    raio = lambda ang: ra[int(((ang/(2*math.pi)) % 1.0)*N_) % N_]
    return cy, raio
def topo_cabeca():
    cab_ = bpy.data.objects.get('cabelo'); HV = [cab_.matrix_world @ v.co for v in cab_.data.vertices]
    TOPO = max(p.z for p in HV); return HV, TOPO
def capacete(cor_hex, crista=True):
    """capacete de obra por cima do cabelo (copa, aba mais larga na frente, crista); tira as mechas que ficariam por dentro.
       Devolve (RX, RY, RZ, CY, ZB): as medidas da copa, para quem quiser pôr faixa ou lanterna."""
    # capacete de obra amarelo: copa por cima das mechas + aba em volta (mais larga na frente) + crista no alto
    HV, TOPO = topo_cabeca(); ZB = TOPO - 0.088; HV0 = list(HV)
    _mc = bpy.data.objects.get('cabelo_mechas')
    anel = [p for p in HV0 if abs(p.z - (ZB + 0.01)) < 0.012]
    RX = max(abs(p.x) for p in anel) + 0.026; YF = min(p.y for p in anel) - 0.024; YT = max(p.y for p in anel) + 0.028
    CY = (YF + YT)/2; RY = (YT - YF)/2; RZ = TOPO - ZB + 0.035; ZB -= 0.008
    # a casca só cobre o couro cabeludo: a testa (pele) fica na frente dela. O capacete cresce até conter toda a cabeça acima da aba
    _dg = bpy.context.evaluated_depsgraph_get(); _ce = corpo.evaluated_get(_dg); _me = _ce.to_mesh()
    _pc = [corpo.matrix_world @ v.co for v in _me.vertices]; _ce.to_mesh_clear()
    _pc = [p for p in _pc if p.z > ZB and abs(p.x) < 0.14 and abs(p.y - CY) < 0.16]
    # alonga só o que precisa (frente-trás e lados), sem baixar a aba sobre os olhos
    for _it in range(3):
        for p in _pc:
            dz_ = ((p.z - ZB)/RZ)**2
            r_ = 0.86 - dz_ - (p.x/RX)**2
            if r_ > 0.12: RY = max(RY, abs(p.y - CY)/math.sqrt(r_))
            r_ = 0.86 - dz_ - ((p.y - CY)/RY)**2
            if r_ > 0.12: RX = max(RX, abs(p.x)/math.sqrt(r_))
    print('capacete: RX %.3f RY %.3f RZ %.3f' % (RX, RY, RZ))
    # o capacete cobre todo o alto: sai qualquer mecha (ilha inteira) que suba acima da aba, e a casca acima da aba
    for nome_ in ('cabelo_mechas', 'cabelo'):
        ob_ = bpy.data.objects.get(nome_)
        if not ob_: continue
        bmh = bmesh.new(); bmh.from_mesh(ob_.data); bmh.transform(ob_.matrix_world); bmh.faces.ensure_lookup_table()
        if nome_ == 'cabelo':
            sai_ = [f_ for f_ in bmh.faces if f_.calc_center_median().z > ZB - 0.012]
        else:
            vistos_, sai_ = set(), []
            for f0 in bmh.faces:
                if f0.index in vistos_: continue
                pilha_, ilha_ = [f0], []; vistos_.add(f0.index)
                while pilha_:
                    f_ = pilha_.pop(); ilha_.append(f_)
                    for e_ in f_.edges:
                        for g_ in e_.link_faces:
                            if g_.index not in vistos_: vistos_.add(g_.index); pilha_.append(g_)
                if max(v.co.z for f_ in ilha_ for v in f_.verts) > ZB - 0.004: sai_ += ilha_
        bmesh.ops.delete(bmh, geom=sai_, context='FACES'); bmesh.ops.delete(bmh, geom=[v for v in bmh.verts if not v.link_faces], context='VERTS')
        bmh.transform(ob_.matrix_world.inverted()); bmh.to_mesh(ob_.data); bmh.free(); ob_.data.update()
        print('figurino: %d faces de %s sob o capacete removidas' % (len(sai_), nome_))
    MK = _mat('capacete', cor_hex, 0.35)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    for v in bm.verts: v.co = Vector((v.co.x*RX, CY + v.co.y*RY, ZB + max(0.0, v.co.z)*RZ))
    _peca('capacete_copa', bm, MK, 'cabeca')
    # aba: anel em volta da base, 1,5 cm dos lados e atrás, 4 cm na frente (frente = -y)
    pi_, po_ = [], []
    for k in range(48):
        a_ = 2*math.pi*k/48; dx, dy = math.cos(a_), math.sin(a_)
        ext = 0.016 + 0.026*max(0.0, -dy)**2
        pi_.append(Vector((dx*RX*0.99, CY + dy*RY*0.99, ZB + 0.004)))
        po_.append(Vector((dx*(RX + ext), CY + dy*(RY + ext), ZB - 0.004 - 0.006*max(0.0, -dy))))
    bm = bmesh.new(); vi = [bm.verts.new(p) for p in pi_]; vo = [bm.verts.new(p) for p in po_]
    for k in range(48): bm.faces.new((vi[k], vi[(k + 1) % 48], vo[(k + 1) % 48], vo[k]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _peca('capacete_aba', bm, MK, 'cabeca')
    if crista: _peca('capacete_crista', _caixa(Vector((0, CY, ZB + RZ - 0.004)), (0.022, RY*1.5, 0.014), 0.006), MK, 'cabeca')
    return RX, RY, RZ, CY, ZB
