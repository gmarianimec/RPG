# ---------------- Gerador de personagens: o "extra" (executado pelo humano_makehuman.py com extra=extra.py) ----------------
# Roda em pose de repouso, no quadro de 1,75 m (Z para cima, frente = -Y), depois da roupa de pano e antes da animação.
# Usa do gerador: bpy, rig, corpo, cena, PANOS, M, OPC, Vector, Matrix, math, bmesh, _borda_dist, _pb, ZOMBRO.
#   1–3. figurino por papel: executa figurino_<papel>.py (papel=..., padrão 'exemplo'): roupa pintada por região, cores, camadas de
#        pano e acessórios presos a ossos (peças rígidas que acompanham a animação);
#   4. sorriso: forma 'sorriso' no corpo, dentes e gengiva;
#   5. cabelo em mechas a partir de um arquivo de penteado (penteado=<nome> → penteados/<nome>.json), se houver.
import numpy as _np
print('extra: início (papel %s)' % OPC.get('papel', 'exemplo'))
_lin = lambda h: tuple(((int(h[i:i + 2], 16)/255 + 0.055)/1.055)**2.4 for i in (0, 2, 4))
def _mat(nome, hexa, rug=0.7, metal=0.0, emis=None, forca=1.0, img=None, img_emis=False):
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*_lin(hexa), 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    if img is not None:
        tx = m.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = img; m.node_tree.links.new(tx.outputs['Color'], b.inputs['Base Color'])
        if img_emis: m.node_tree.links.new(tx.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = forca
    elif emis: b.inputs['Emission Color'].default_value = (*_lin(emis), 1); b.inputs['Emission Strength'].default_value = forca
    return m
def _cor(m, hexa):
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*_lin(hexa), 1)

# ---------- imagens pintadas em código (viram data: no GLB) ----------
def _imagem(nome, n, pinta):
    a = _np.zeros((n, n, 4), dtype=_np.float32); a[..., 3] = 1; pinta(a, n)
    im = bpy.data.images.new(nome, n, n, alpha=True); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = 'PNG'; im.pack(); return im
# ---------- utilidades de malha ----------
def _prender(ob, osso):
    pb_ = rig.pose.bones[osso]; ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = osso; ob.matrix_basis = Matrix.Identity(4)
    ob.matrix_parent_inverse = (rig.matrix_world @ pb_.matrix @ Matrix.Translation((0, pb_.length, 0))).inverted()
def _peca(nome, bm, mats, osso, liso=True, mi=None):
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = liso
        if mi: p.material_index = mi(p.center)
    ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob); _prender(ob, osso); return ob
def _xf(bm, M_): bmesh.ops.transform(bm, matrix=M_, verts=bm.verts[:])
def _caixa(c, t, chanfro=0.0, R=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); _xf(bm, Matrix.Diagonal((*t, 1)))
    if chanfro > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=chanfro, segments=3, profile=0.5, affect='EDGES')
    if R is not None: _xf(bm, R.to_4x4())
    _xf(bm, Matrix.Translation(c)); return bm
def _cil(c, r1, r2, h, n=16, R=None, tampa=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=tampa, cap_tris=False, segments=n, radius1=r1, radius2=r2, depth=h)
    if R is not None: _xf(bm, R.to_4x4())
    _xf(bm, Matrix.Translation(c)); return bm
def _esf(c, r, esc=(1, 1, 1), n=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(6, n//2), radius=r); _xf(bm, Matrix.Diagonal((*esc, 1))); _xf(bm, Matrix.Translation(c)); return bm
def _junta(*bms):
    out = bmesh.new(); me = bpy.data.meshes.new('_t')
    for b in bms: b.to_mesh(me); out.from_mesh(me); b.free()
    bpy.data.meshes.remove(me); return out
def _alinha(d):                                                                           # rotação que leva +Z até a direção d
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix()
def _fita(pts, larg, esp, lado=Vector((1, 0, 0))):
    """fita (alça) ao longo de uma polilinha: largura na direção 'lado', espessura para fora"""
    bm = bmesh.new(); vs = []
    for p in pts: vs.append((bm.verts.new(p - lado*larg/2), bm.verts.new(p + lado*larg/2)))
    for (a1, b1), (a2, b2) in zip(vs, vs[1:]): bm.faces.new((a1, b1, b2, a2))
    bm.normal_update(); geo = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    nv = [g for g in geo['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv: v.co += v.normal*esp
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

cam = next(o for o in PANOS if o.name == 'pano_camisa'); cal = next(o for o in PANOS if o.name == 'pano_calca')
CV = [v.co.copy() for v in cam.data.vertices]; PV = [v.co.copy() for v in cal.data.vertices]
def _sup(pontos, filtro, chave):                                                          # ponto extremo de um conjunto de vértices
    sel = [p for p in pontos if filtro(p)]; return chave(sel) if sel else None

# ======== 1–3. figurino por papel (figurino_<papel>.py): roupa pintada por região, cores, acessórios presos a ossos ========
PAPEL = OPC.get('papel', 'exemplo')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figurino_' + PAPEL + '.py')).read())

# ======== 4. sorriso: forma 'sorriso' no corpo + dentes e gengiva ========
# A malha do MakeHuman é fechada: o lábio de cima entra numa cavidade (o "saco" da boca) que dá a volta e sai pelo lábio de
# baixo. Cada vértice perto da boca é do lábio de cima ou de baixo pela distância NA MALHA até um ponto de cada lábio
# (geodésica): o interior do lábio de cima fica do lado de cima, e os cantos e o fundo da boca, a meio caminho, quase não
# abrem. O sorriso: lábio de cima sobe, o de baixo desce, cantos para fora, para cima e para trás, bochechas sobem.
import heapq as _hq2
_vid = corpo.data.attributes.get('vid')
if _vid is not None and corpo.data.shape_keys:
    _por_id = {d_.value: i for i, d_ in enumerate(_vid.data)}
    _base = corpo.data.shape_keys.key_blocks[0]; BP = [kb_.co.copy() for kb_ in _base.data]
    _u, _l = [_por_id.get(k) for k in (297, 474)], [_por_id.get(k) for k in (496, 493)]
    if None not in _u + _l:
        Mc = (BP[_u[1]] + BP[_l[1]])/2                                                       # meio da boca, na frente dos lábios
        _adj = defaultdict(list)
        for e_ in corpo.data.edges:
            a_, b_ = e_.vertices; L_ = (BP[a_] - BP[b_]).length; _adj[a_].append((b_, L_)); _adj[b_].append((a_, L_))
        _reg = {i for i, p_ in enumerate(BP) if (p_ - Mc).length < 0.07}
        def _geo(seeds):
            d_ = {i: 0.0 for i in seeds}; h_ = [(0.0, i) for i in seeds]
            while h_:
                dd, i = _hq2.heappop(h_)
                if dd > d_.get(i, 1e9): continue
                for j, L_ in _adj[i]:
                    if j in _reg and dd + L_ < d_.get(j, 1e9): d_[j] = dd + L_; _hq2.heappush(h_, (dd + L_, j))
            return d_
        dU, dL = _geo(_u), _geo(_l)
        canto = [BP[i] for i in _reg if i in dU and i in dL and abs(dU[i] - dL[i]) < 0.15*(dU[i] + dL[i]) and dU[i] < 0.04 and BP[i].y < Mc.y + 0.012]
        WM = max([abs(p_.x) for p_ in canto] or [0.024]); WM = min(max(WM, 0.018), 0.03)
        print(f'sorriso: boca no meio z={Mc.z:.3f}, meia largura {WM*100:.1f} cm')
        ss_ = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(max(0.0, min(1.0, (x - a)/(b - a))))
        kb = corpo.shape_key_add(name='sorriso', from_mix=False)
        for i in _reg:
            p_ = BP[i]; rx, rz, sx = abs(p_.x), p_.z - Mc.z, (1 if p_.x >= 0 else -1)
            du, dl = dU.get(i, 1e9), dL.get(i, 1e9); dmin = min(du, dl)
            wu = dl/(du + dl) if du + dl < 1e8 else 0.5; lado = (wu - 0.5)*2                  # +1 lábio de cima, -1 de baixo
            labio = 1 - ss_(0.006, 0.022, dmin)
            reg = 1 - ss_(0.028, 0.06, math.hypot(rx*0.85, rz))
            forma = 1 - ss_(0.55*WM, 1.05*WM, rx)
            d = Vector((0, 0, 0))
            if lado > 0: d.z += 0.0028*forma*labio*lado
            else: d.z += 0.0060*forma*labio*lado; d.y += 0.0012*forma*labio*(-lado)
            ci = math.exp(-((rx - WM)**2 + rz**2)/0.011**2)*reg
            d += Vector((sx*0.0042, 0.0032, 0.0045))*ci
            d.x += sx*0.0022*reg*ss_(0.0, WM, rx)
            ch = math.exp(-((rx - 0.034)**2/0.013**2 + (rz - 0.032)**2/0.015**2))
            d += Vector((sx*0.0008, -0.0016, 0.0028))*ch
            kb.data[i].co = p_ + d
        # interior da boca: vermelho escuro (o fundo e as paredes atrás dos lábios)
        mb = bpy.data.materials.new('boca'); mb.use_nodes = True; _bb = mb.node_tree.nodes['Principled BSDF']
        _bb.inputs['Base Color'].default_value = (*_lin('5A2125'), 1); _bb.inputs['Roughness'].default_value = 0.45
        corpo.data.materials.append(mb); ib_ = len(corpo.data.materials) - 1; nb_ = 0
        # interior = mais perto (pela malha) do fundo da cavidade que da pele de fora em volta da boca
        _cand = sorted((i for i in _reg if abs(BP[i].x) < 0.012 and abs(BP[i].z - Mc.z) < 0.02), key=lambda i: -BP[i].y); _fundo = _cand[:6]   # os mais fundos atrás da boca
        _fora_b = [i for i in _reg if (abs(BP[i].x) > WM*1.45 or abs(BP[i].z - Mc.z) > 0.024) and BP[i].y < Mc.y + 0.02]
        dI, dO = _geo(_fundo), _geo(_fora_b)
        from mathutils.bvhtree import BVHTree as _BVb
        _bvb = _BVb.FromPolygons([v.co.copy() for v in corpo.data.vertices], [p_.vertices[:] for p_ in corpo.data.polygons])
        def _escondida(pg):                                                                 # vista de frente (e um pouco de cima/baixo/lado), a face fica atrás dos lábios?
            c_ = pg.center
            for d_ in (Vector((0, -1, 0)), Vector((0, -1, 0.25)).normalized(), Vector((0, -1, -0.25)).normalized(), Vector((0.3, -1, 0)).normalized(), Vector((-0.3, -1, 0)).normalized()):
                h_ = _bvb.ray_cast(c_ + d_*0.0004, d_, 0.05)
                if h_[0] is None or h_[2] == pg.index: return False
            return True
        ml_ = bpy.data.materials.new('labio_dentro'); ml_.use_nodes = True; _bl = ml_.node_tree.nodes['Principled BSDF']
        _bl.inputs['Base Color'].default_value = (*_lin(OPC.get('cor_fresta', '7A3A3C')), 1); _bl.inputs['Roughness'].default_value = 0.5
        corpo.data.materials.append(ml_); il_ = len(corpo.data.materials) - 1; _antes = {}
        for pg in corpo.data.polygons:
            vs = pg.vertices
            if all(i in _reg and dI.get(i, 1e9) < dO.get(i, 1e9) - 0.005 and abs(BP[i].x) < WM*0.92 for i in vs):
                if _escondida(pg): _antes[pg.index] = pg.material_index; pg.material_index = ib_; nb_ += 1
                else: pg.material_index = (il_ if OPC.get('fresta_mat') == 'propria' else pg.material_index)   # fresta da boca fechada: fica pele (o motor pinta o lábio por cima)                                                   # fresta da boca fechada: a parte de dentro do lábio que aparece fica escura (nem pele clara, nem buraco preto)
        # o lado de dentro dos lábios que só o sorriso mostra (o de cima sobe e descobre o alto dos dentes) é lábio, não fundo
        # da boca: no vermelho escuro, virava duas manchas pardas em cima dos dentes. Só as faces na frente dos dentes; ficam
        # como a fresta da boca fechada (pele, que o motor pinta de lábio; ou o material próprio com fresta_mat=propria).
        SB = [d_.co.copy() for d_ in kb.data]; nl_ = 0
        _bvs = _BVb.FromPolygons(SB, [p_.vertices[:] for p_ in corpo.data.polygons])
        for pg in corpo.data.polygons:
            if pg.material_index != ib_: continue
            c_ = sum((SB[i] for i in pg.vertices), Vector())/len(pg.vertices)
            if c_.y > Mc.y + 0.0045: continue
            for d_ in (Vector((0, -1, 0)), Vector((0, -1, 0.25)).normalized(), Vector((0, -1, -0.25)).normalized()):
                h_ = _bvs.ray_cast(c_ + d_*0.0004, d_, 0.05)
                if h_[0] is None or h_[2] == pg.index: pg.material_index = il_ if OPC.get('fresta_mat') == 'propria' else _antes[pg.index]; nl_ += 1; break
        print(f'sorriso: {len(_reg)} vértices na região, {nb_} faces no interior da boca ({nl_} à mostra no sorriso ficam como a fresta)')
        # dentes: arcada em parábola atrás dos lábios, um a um (incisivos, canino, pré-molares, molar), e a gengiva contínua.
        # Cada dente é uma caixa de cantos redondos (borda livre reta e mais fina, colo mais estreito, frente levemente convexa,
        # canino de ponta suave), encostada no vizinho: pelo vão do sorriso aparece uma fileira contínua de incisivos (antes,
        # elipsoides: só as pontas redondas, separadas pelo escuro, viravam "presas"). A borda dos de cima fica 1,6 mm abaixo
        # do meio da boca e sobe um pouco para os lados (arco do sorriso; os centrais um pouco mais longos que os laterais);
        # os de baixo, numa arcada um pouco mais estreita e 1,6 mm atrás (a de cima por fora), ficam 3,5 mm abaixo, quase
        # escondidos pelo lábio. A cor vai nos vértices (um material só, sem emendas de material no meio de um dente):
        # esmalte branco limpo e lustroso, colo um pouco mais quente, borda dos incisivos levemente translúcida, uma sombra
        # de contato leve entre os dentes e do lado de dentro, só os últimos molares um tom abaixo; perto dos cantos da boca,
        # oclusão na parte alta (a que o canto do sorriso descobre, fundo da bochecha): no canto, um dente claro parecia uma
        # lasca solta.
        # A gengiva é uma faixa só ao longo da arcada, rosa claro e lustrosa, com um arco sobre cada dente e a papila em ponta
        # entre eles; um pouco mais escura para o fundo da boca (sombra).
        _cl = lambda h: Vector(_lin(h))
        MD = _mat('dente', 'FFFFFF', 0.25); MG = _mat('gengiva', 'FFFFFF', 0.32)
        for m_ in (MD, MG):                                                                   # cor = cor dos vértices ('cor')
            nt_ = m_.node_tree; vc_ = nt_.nodes.new('ShaderNodeVertexColor'); vc_.layer_name = 'cor'
            nt_.links.new(vc_.outputs['Color'], nt_.nodes['Principled BSDF'].inputs['Base Color'])
        ESMALTE, COLO, PONTA, GENG = _cl('F2F0EA'), _cl('ECE5D6'), _cl('E2E6EA'), _cl('EC9C9A')
        ESM = Vector((0, Mc.y + 0.0075, Mc.z)); A_, D_ = 0.026, 0.034
        BORDA_C, BORDA_B = Mc.z - 0.0016, Mc.z - 0.0035                                  # borda livre dos de cima / dos de baixo
        _s3 = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(max(0.0, min(1.0, (x - a)/(b - a))))
        _pw = lambda c, e: math.copysign(abs(c)**e, c)
        # oclusão do canto da boca (o fundo da bochecha tampa a luz): o que fica atrás do canto, e a parte alta perto dele
        _canto = lambda p_, sg: 1 - max(0.45*_s3(0.6*WM, 0.95*WM, abs(p_.x))*_s3(0.001, 0.004, sg*(p_.z - Mc.z)), 0.5*_s3(0.72*WM, 0.92*WM, abs(p_.x)))
        def _dentes(cima, larg, alt, sobe, nome):
            sg = 1 if cima else -1; A2 = A_ if cima else A_*0.94; borda = BORDA_C if cima else BORDA_B
            arco = lambda s: Vector((s*A2*(1 - 0.07*s*s), ESM.y + (0.0 if cima else 0.0016) + D_*s*s, 0.0))   # a de baixo 1,6 mm atrás (sobremordida); o fundo um pouco mais estreito, longe dos cantos da boca
            def quadro(s):                                                                    # ponto, normal para fora e base (destra) do dente
                c = arco(s); t_ = (arco(s + 0.001) - arco(s - 0.001)).normalized(); n_ = Vector((t_.y, -t_.x, 0)).normalized()
                if n_.y > 0: n_ = -n_
                return c, n_, Matrix(((-n_).cross(Vector((0, 0, 1))), -n_, Vector((0, 0, 1)))).transposed()
            lim_ = [0.0]                                                                      # onde cada dente começa e acaba na arcada (s >= 0)
            for w_ in larg:
                s0 = s = lim_[-1]
                while (arco(s) - arco(s0)).length < w_ and s < 1.2: s += 0.002
                lim_.append(s)
            esps = [0.0055 if k < 2 else 0.0075 if k < 3 else 0.008 for k in range(len(larg))]
            bm = bmesh.new(); cL = bm.verts.layers.float_color.new('cor')
            for lado in (1, -1):
                for k, (w_, h_, su) in enumerate(zip(larg, alt, sobe)):
                    c, n_, R3 = quadro((lim_[k] + lim_[k + 1])/2*lado); esp = esps[k]
                    vs = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)['verts']; cs_ = []
                    for v in vs:
                        x, y, z = v.co; e = -sg*z                                             # e = +1 na borda livre, -1 na raiz
                        X, Y, Z = _pw(x, 0.5), _pw(y, 0.85 if y < 0 else 0.7), _pw(z, (0.62 if k == 2 else 0.45) if e > 0 else 0.8)
                        if y < 0: Y *= 1 - 0.22*X*X                                           # frente (y < 0) levemente convexa
                        X *= 1 - 0.18*max(0.0, -e)                                            # mais estreito no colo
                        if k == 2: X *= 1 - 0.3*max(0.0, e)**2                                # canino: ponta suave, não presa
                        Y *= 1 - (0.45 if k < 3 else 0.2)*max(0.0, e)                         # borda mais fina que a raiz
                        v.co = Vector((X*w_/2, Y*esp/2, Z*h_/2))
                        col = ESMALTE.lerp(COLO, 0.6*_s3(0.0, -0.7, e))
                        if k < 3: col = col.lerp(PONTA, 0.3*_s3(0.75, 1.0, e))              # borda translúcida
                        cs_.append(col*(1 - 0.06*_s3(0.6, 1.0, abs(x)))*(1 - 0.15*_s3(0.0, 1.0, y))*(0.93 if k == 5 else 1.0))
                    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector((c.x, c.y, borda + sg*(su + h_/2))))@R3.to_4x4(), verts=vs)
                    for v, col in zip(vs, cs_):
                        f = _canto(v.co, sg)                                                       # oclusão atrás do canto da boca
                        v[cL] = (*(col*f), 1.0)
            _peca(nome, bm, MD, 'cabeca')
            # gengiva: anéis de 8 pontos ao longo da arcada, de um fundo ao outro; o contorno desce entre os dentes (papila)
            cen = [(lim_[k] + lim_[k + 1])/2 for k in range(len(larg))]
            def interp(s, vals):
                if s <= cen[0]: return vals[0]
                for k in range(len(cen) - 1):
                    if s <= cen[k + 1]: u = (s - cen[k])/(cen[k + 1] - cen[k]); return vals[k]*(1 - u) + vals[k + 1]*u
                return vals[-1]
            colo_ = [borda + sg*(su + 0.82*h_) for h_, su in zip(alt, sobe)]; topo_ = [borda + sg*(su + h_ + 0.0012) for h_, su in zip(alt, sobe)]
            pap_ = [0.0035 if k < 3 else 0.0024 for k in range(len(larg))]
            bg = bmesh.new(); gL = bg.verts.layers.float_color.new('cor'); aneis = []; S1 = lim_[-1]; N = max(30, int(S1/0.02))
            for i in range(-N, N + 1):
                s = S1*i/N; sa = abs(s); k = min(len(larg) - 1, max(j for j in range(len(larg)) if lim_[j] <= sa + 1e-9))
                fr = min(1.0, max(0.0, (sa - lim_[k])/(lim_[k + 1] - lim_[k]))); dip = interp(sa, pap_)*(1 - max(0.0, math.sin(math.pi*fr))**0.7)   # arco sobre o dente, papila em ponta
                c, n_, _R = quadro(s); r_ = interp(sa, esps)/2 + 0.0003; zn, zT = interp(sa, colo_), interp(sa, topo_)
                zm, zl = zn - sg*dip, zn - sg*0.4*dip; zG = zT + sg*0.002; H = zG - zm          # zG: crista da gengiva, além da raiz
                prof = [(r_ - 0.0003, zm), (r_ + 0.0005, zm + 0.2*H), (r_ + 0.0008, zm + 0.55*H), (r_ + 0.0004, zm + 0.9*H), (0.4*r_, zG),
                        (-0.6*r_, zG), (-(r_ + 0.0006), zl + 0.6*(zG - zl)), (-(r_ - 0.0003), zl)]
                fg = 1 - 0.35*_s3(0.45, 1.0, sa/S1); anel = []
                for j, (o_, zz) in enumerate(prof):
                    p_ = c + n_*o_; v = bg.verts.new((p_.x, p_.y, zz)); fc = fg*(0.82 if j >= 5 else 1.0)
                    fc *= _canto(Vector((p_.x, p_.y, zz)), sg); v[gL] = (*(GENG*fc), 1.0); anel.append(v)
                aneis.append(anel)
            for a0, a1 in zip(aneis, aneis[1:]):
                for j in range(7): bg.faces.new((a0[j], a0[j + 1], a1[j + 1], a1[j]))
            for anel in (aneis[0], aneis[-1]):                                                # tampa as pontas
                cc = sum((v.co for v in anel), Vector())/len(anel); vc = bg.verts.new(cc); vc[gL] = anel[3][gL]
                for j in range(7): bg.faces.new((anel[j], anel[j + 1], vc))
            bmesh.ops.recalc_face_normals(bg, faces=bg.faces[:]); bg.normal_update()
            ft = max(bg.faces, key=lambda f_: sg*f_.calc_center_median().z)
            if ft.normal.z*sg < 0: bmesh.ops.reverse_faces(bg, faces=bg.faces[:])
            _peca(nome + '_gengiva', bg, MG, 'cabeca')
        _dentes(True, [0.0085, 0.0066, 0.0076, 0.0070, 0.0066, 0.0100], [0.0105, 0.0090, 0.0100, 0.0080, 0.0075, 0.0070],
                [0.0, 0.0008, 0.0003, 0.0007, 0.0009, 0.0011], 'dentes_cima')
        _dentes(False, [0.0052, 0.0058, 0.0066, 0.0070, 0.0070, 0.0110], [0.0090, 0.0090, 0.0100, 0.0080, 0.0078, 0.0070],
                [0.0]*6, 'dentes_baixo')
    else: print('sorriso: vértices de referência dos lábios não encontrados')

# ======== 5. cabelo em mechas a partir do arquivo de penteado (cabelo.py + penteados/<nome>.json) ========
if OPC.get('penteado') and bpy.data.objects.get('cabelo'):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cabelo.py')).read())
    construir_cabelo(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'penteados', OPC['penteado'] + '.json'))
if 'POS_CABELO' in globals(): POS_CABELO()                                              # figurino que depende do cabelo pronto (boné por cima das mechas)
if 'ao_camadas' in globals(): ao_camadas()                                              # figurino com camadas (camadas/tronco.py): sombra de contato com tudo no lugar

bpy.context.view_layer.update()
print('extra: acessórios prontos —', sorted(o.name for o in cena.objects if o.parent_type == 'BONE'))
