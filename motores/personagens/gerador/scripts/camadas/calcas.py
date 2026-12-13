# ---------------- camadas da calça (exec(open(... 'camadas/calcas.py').read()) num figurino) ----------------
# Roda no namespace do figurino, depois do extra.py montar cal/PV. Cada peça é uma malha própria POR CIMA do
# 'pano_calca' (a roupa-base de roupa_pano.py) e acompanha o pano na animação: os pesos do esqueleto vêm do pano mais
# perto (interpolados no triângulo), não de um osso só. Peças com o material 'calca' ganham nome 'pano_calca_*' (o motor
# não passa a "calça reta" nelas).
#   barras:  barra_dobrada (calça curta com a barra virada para fora), calca_comprida (a barra assenta no tênis sem entrar
#            nele), calca_na_bota (aperta a perna dentro de um cano dado por altura e raio, corta o pedaço escondido e
#            prende o resto de dentro ao osso da canela, como o cano);
#   modelos: bolso_cargo (bolso com fole, aba e botão), remendo / remendos_joelhos (retalho com pesponto à mão),
#            jeans_gasto (pespontos, bolsos de trás, rebites, joelho puído), calca_termica (pano grosso, joelheiras
#            acolchoadas), jardineira_pernas (costura dupla, bolso de régua, alça de martelo, bolsos de trás).
# Carta da perna: um ponto da peça é (ângulo em volta do eixo da perna, altura) e cai na superfície de FORA do pano por um
# raio que vem de fora em direção ao eixo — retalho, bolso e pesponto ficam colados nas dobras. Ângulos: 0 = +x (lado de
# fora da perna esquerda), -π/2 = frente (-y), +π/2 = costas; ang_perna(lado, a) espelha para a perna direita.
# Opção do gerador que ajuda: pano_pele_sob=1 (roupa_pano.py guarda a pele sob cada vértice da calça no atributo 'pele_sob';
# sem ela a camada não sabe onde está a perna, porque o corpo sob a roupa é apagado).
from mathutils.bvhtree import BVHTree as _CcBVH
CAMADAS_CALCA = []                                                                        # peças criadas (para conferir e medir)
CALCA_BOTA = {}                                                                           # lado → altura da boca do cano (calca_na_bota)

def _cc_ss(a, b, x):
    t = max(0.0, min(1.0, (x - a)/(b - a))) if a != b else float(x >= b); return t*t*(3 - 2*t)
def _cc_osso(n):
    b = rig.data.bones[n]; return rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
def eixo_perna(lado, z):
    """centro da perna na altura z: reta quadril → joelho acima do joelho, joelho → tornozelo abaixo (o mesmo eixo do tubo
       da calça em roupa_pano.py e do cano em figurino_comum_botas.py; abaixo do tornozelo continua a reta da canela)"""
    a, j = _cc_osso('coxa.' + lado); j, b = _cc_osso('canela.' + lado)
    if z >= j.z: p = j.lerp(a, min(1.0, (z - j.z)/max(1e-6, a.z - j.z)))
    else: p = j.lerp(b, (j.z - z)/max(1e-6, j.z - b.z))
    return Vector((p.x, p.y, z))
def ang_perna(lado, a): return a if lado == 'L' else math.pi - a
def _cc_dir(a): return Vector((math.cos(a), math.sin(a), 0.0))
def _cc_mat(nome, hexa, rug=0.85, metal=0.0):
    m_ = bpy.data.materials.get(nome); return m_ if m_ else _mat(nome, hexa, rug, metal)
def _cc_clareia(mat, nome, k=0.3, tom=(0.62, 0.68, 0.80)):
    """material com a cor de 'mat' desbotada (puxada k para um tom claro), para o pano gasto"""
    m_ = bpy.data.materials.get(nome)
    if m_: return m_
    c = mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value if mat and mat.use_nodes else (0.1, 0.1, 0.12, 1)
    q = [c[i]*(1 - k) + tom[i]*k for i in range(3)]; hx = ''.join('%02X' % int(max(0.0, min(1.0, (1.055*x**(1/2.4) - 0.055) if x > 0.0031308 else 12.92*x))*255 + 0.5) for x in q)
    return _mat(nome, hx, 0.92)
def _cc_lados(ob):
    """perna de cada vértice pelos pesos (coxa/canela/pé .L × .R): perto do meio o x não diz de que perna é o pano"""
    gn = {g.index: g.name for g in ob.vertex_groups}; out = []
    for v in ob.data.vertices:
        s_ = {'L': 0.0, 'R': 0.0}
        for g in v.groups:
            n_ = gn[g.group]; b_ = n_.split('.')[0]
            if b_ in ('coxa', 'canela', 'pe', 'dedos') and n_[-2:] in ('.L', '.R'): s_[n_[-1]] += g.weight
        out.append(('L' if s_['L'] > s_['R'] else 'R') if s_['L'] + s_['R'] > 0.05 else ('L' if v.co.x > 0 else 'R'))
    return out
def _cc_bvh(obs):
    vs, fs = [], []
    for o in obs:
        b0 = len(vs); Mw = o.matrix_world; vs += [Mw @ v.co for v in o.data.vertices]; fs += [[b0 + i for i in p.vertices] for p in o.data.polygons]
    return _CcBVH.FromPolygons(vs, fs)
def _cc_sup(bv, lado, ang, z, longe=0.17):
    """ponto da superfície de fora na carta da perna: (posição, normal para fora, raio). O raio sai de fora, mas nunca de
       além do plano do meio entre as pernas (por dentro da coxa ele acharia a outra perna)"""
    c = eixo_perna(lado, z); d = _cc_dir(ang); u = eixo_perna('R' if lado == 'L' else 'L', z) - c; du = u.length; cs = d.dot(u)/max(1e-6, du)
    if cs > 0.05: longe = min(longe, 0.5*du/cs - 0.002)
    h = bv.ray_cast(c + d*longe, -d, longe)
    if h[0] is None: return None
    return h[0], (h[1] if h[1].dot(d) > 0 else -h[1]), (h[0] - c).length
def _cc_atualiza():
    cal.data.update(); PV[:] = [v.co.copy() for v in cal.data.vertices]
def _cc_pele():
    """pele sob cada vértice da calça (atributo 'pele_sob' do roupa_pano.py com pano_pele_sob=1), ou None"""
    a_ = cal.data.attributes.get('pele_sob')
    return [Vector(d_.vector) for d_ in a_.data] if a_ else None
_CC_PG = {}
def _cc_grade_pele(lado, na=36, dz=0.01):
    """raio da pele em volta do eixo da perna por altura (1 cm) e direção (10°), feito com a pele sob a calça ('pele_sob');
       só entra pele mais perto do eixo desta perna que do da outra (por dentro da coxa a pele mais perto pode ser a da outra perna)"""
    if lado in _CC_PG: return _CC_PG[lado]
    PS = _cc_pele()
    if not PS: _CC_PG[lado] = None; return None
    o_ = 'R' if lado == 'L' else 'L'; G = {}
    for p in PS:
        c = eixo_perna(lado, p.z); q = Vector((p.x - c.x, p.y - c.y, 0)); r = q.length
        co = eixo_perna(o_, p.z)
        if r < 0.01 or r > 0.12 or math.hypot(p.x - co.x, p.y - co.y) < r: continue
        k = (int(math.floor(p.z/dz)), int(((math.atan2(q.y, q.x)/(2*math.pi)) % 1.0)*na) % na); G[k] = max(G.get(k, 0.0), r)
    if not G: _CC_PG[lado] = None; return None
    zs = sorted({k[0] for k in G}); out = {}
    for iz in zs:                                                                         # cada altura: volta inteira, buracos pelos vizinhos
        an = [G.get((iz, ia)) for ia in range(na)]
        if sum(1 for x in an if x) < na//3: continue
        for _ in range(na):
            if all(an): break
            an = [an[i] or (an[i - 1] and an[(i + 1) % na] and (an[i - 1] + an[(i + 1) % na])/2) or an[i - 1] or an[(i + 1) % na] for i in range(na)]
        an = [max(an[i], (an[i - 1] + an[i] + an[(i + 1) % na])/3) for i in range(na)]
        out[iz] = an
    _CC_PG[lado] = dict(g=out, na=na, dz=dz, z=sorted(out)); return _CC_PG[lado]
def raio_pele(lado, z, ang):
    """raio da perna de verdade na altura z e direção ang (m, do eixo da perna), ou None sem 'pele_sob'"""
    g = _cc_grade_pele(lado)
    if not g or not g['z']: return None
    iz = int(math.floor(z/g['dz'])); iz = min(g['z'], key=lambda k: abs(k - iz)) if iz not in g['g'] else iz
    if abs(iz - z/g['dz']) > 4: return None
    f_ = ((ang/(2*math.pi)) % 1.0)*g['na'] - 0.5; i0 = int(math.floor(f_)) % g['na']; t_ = f_ - math.floor(f_); an = g['g'][iz]
    return an[i0]*(1 - t_) + an[(i0 + 1) % g['na']]*t_
def _cc_alisa(ob, idx, vezes=2, fator=0.4):
    """Taubin só nos vértices de idx (os vizinhos fora ficam parados)"""
    me = ob.data; viz = defaultdict(list); sel = set(idx)
    for e in me.edges: a_, b_ = e.vertices; viz[a_].append(b_); viz[b_].append(a_)
    P = {i: me.vertices[i].co.copy() for i in range(len(me.vertices))}
    for _ in range(vezes):
        for f_ in (fator, -fator*1.03):
            N = {i: P[i] + (sum((P[j] for j in viz[i]), Vector())/len(viz[i]) - P[i])*f_ for i in sel if viz[i]}
            P.update(N)
    for i in sel: me.vertices[i].co = P[i]

# ---------------- pesos: a peça segue o pano ----------------
def _cc_bari(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a; d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    den = d00*d11 - d01*d01
    if abs(den) < 1e-14: return (1/3, 1/3, 1/3)
    v_ = (d11*d20 - d01*d21)/den; w_ = (d00*d21 - d01*d20)/den; ws = [max(0.0, 1 - v_ - w_), max(0.0, v_), max(0.0, w_)]; s_ = sum(ws) or 1.0
    return [x/s_ for x in ws]
def _cc_pesos(ob, fonte=None):
    """pesos do esqueleto copiados do pano mais perto (interpolados no triângulo) e modificador de esqueleto"""
    fonte = fonte or cal; me = fonte.data; me.calc_loop_triangles()
    P = [v.co.copy() for v in me.vertices]; T = [t.vertices[:] for t in me.loop_triangles]; bv = _CcBVH.FromPolygons(P, T)
    gn = {g.index: g.name for g in fonte.vertex_groups}
    W = [[(gn[g.group], g.weight) for g in v.groups if g.weight > 1e-4] for v in me.vertices]; gs = {}
    for v in ob.data.vertices:
        loc, _n, ti, _d = bv.find_nearest(v.co)
        if loc is None: continue
        a_, b_, c_ = T[ti]; acc = defaultdict(float)
        for k, w in zip((a_, b_, c_), _cc_bari(loc, P[a_], P[b_], P[c_])):
            for n_, x in W[k]: acc[n_] += w*x
        top = sorted(acc.items(), key=lambda t: -t[1])[:4]; s_ = sum(x for _, x in top) or 1.0
        for n_, x in top:
            if n_ not in gs: gs[n_] = ob.vertex_groups.get(n_) or ob.vertex_groups.new(name=n_)
            gs[n_].add([v.index], x/s_, 'REPLACE')
    am_ = ob.modifiers.new('esqueleto', 'ARMATURE'); am_.object = rig
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
def _cc_obj(nome, bm, mats, liso=True):
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for m_ in mats: me.materials.append(m_)
    for p in me.polygons: p.use_smooth = liso
    ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob); _cc_pesos(ob); CAMADAS_CALCA.append(ob); return ob
def _cc_junta(bms):
    out = bmesh.new(); me = bpy.data.meshes.new('_cc')
    for b in bms: b.to_mesh(me); out.from_mesh(me); b.free()
    bpy.data.meshes.remove(me); return out

# ---------------- o que a camisa cobre (peça escondida sob a barra não precisa existir, e furaria a camisa) ----------------
_CC_CAM = {}
def _cc_barra_camisa(n=48):
    if 'h' in _CC_CAM: return _CC_CAM
    cam_ = bpy.data.objects.get('pano_camisa'); topo = [p for p in PV if p.z > max(q.z for q in PV) - 0.08]
    yc = sum(p.y for p in topo)/max(1, len(topo)); h = [9.0]*n
    if cam_:
        gb = {g.index for g in cam_.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
        for v in cam_.data.vertices:
            if sum(g.weight for g in v.groups if g.group in gb) > 0.3: continue
            k = int(((math.atan2(v.co.y - yc, v.co.x)/(2*math.pi)) % 1.0)*n) % n; h[k] = min(h[k], v.co.z)
    if all(x > 8 for x in h): h = [-9.0]*n
    else:
        for _ in range(n):
            if all(x < 8 for x in h): break
            h = [h[i] if h[i] < 8 else min(h[i - 1], h[(i + 1) % n]) for i in range(n)]
    _CC_CAM.update(h=h, yc=yc, n=n); return _CC_CAM
def _cc_visivel(p, folga=0.006):
    """o ponto fica abaixo da barra da camisa (com folga) e acima da boca do cano da bota?"""
    c = _cc_barra_camisa(); k = int(((math.atan2(p.y - c['yc'], p.x)/(2*math.pi)) % 1.0)*c['n']) % c['n']
    if p.z > c['h'][k] - folga: return False
    l_ = 'L' if p.x > 0 else 'R'
    return not (l_ in CALCA_BOTA and p.z < CALCA_BOTA[l_] + 0.004)

# ---------------- retalho que segue o pano (base de bolso, remendo, aba, joelheira) ----------------
def _cc_forma(forma, s, t, irreg=0.0, sem=0):
    """(s, t) no quadrado [-1, 1]² → contorno da peça (x, y): 'ret', 'arred' (cantos redondos), 'pentagono' (bolso de trás,
       ponta embaixo), 'irreg' (retalho cortado à mão), 'disco'"""
    if forma == 'pentagono':
        y0 = -1 + 0.3*(1 - abs(s)); return s, y0 + (t + 1)/2*(1 - y0)
    if forma in ('arred', 'irreg', 'disco'):
        p_ = {'arred': 6.0, 'irreg': 3.5, 'disco': 2.0}[forma]; rho = max(abs(s), abs(t))
        if rho < 1e-9: return 0.0, 0.0
        k = rho/(abs(s)**p_ + abs(t)**p_)**(1/p_); x, y = s*k, t*k
        if forma == 'irreg' and irreg:
            a_ = math.atan2(y, x); f_ = 1 + irreg*rho*(0.5*math.sin(3*a_ + sem) + 0.3*math.sin(5*a_ + 2.1*sem) + 0.2*math.sin(8*a_ + 0.7*sem))
            x, y = x*f_, y*f_
        return x, y
    return s, t
def _cc_retalho(nome, lado, ang0, z0, larg, alt, mats, forma='ret', rot=0.0, afasta=0.001, esp=0.0015, bojo=0.0, perfil=None,
                irreg=0.0, sem=0, sobre=(), passo=0.006, afunda=True, mi=None, so_visivel=False, oco=False):
    """retalho de larg × alt (m) centrado em (ang0, z0) na carta da perna, colado na superfície de fora do pano (e das peças
       em 'sobre'): passa por cima das dobras finas sem entrar nos vales. afasta: vão até o pano; esp: espessura; bojo: quanto
       estufa no meio (perfil(x, y) → 0..1, padrão: platô com borda arredondada); mi(x, y) → índice do material da face de
       fora; afunda: o pano sob o retalho é empurrado para baixo dele (nenhuma dobra fura a peça); oco: a face de baixo também
       sobe com o perfil (alça solta no meio). Devolve (objeto, info)."""
    bv = _cc_bvh([cal] + list(sobre)); h0 = _cc_sup(bv, lado, ang0, z0); r0 = h0[2] if h0 else 0.08
    nu = max(4, int(larg/passo) + 1); nv = max(4, int(alt/passo) + 1); cr, sr = math.cos(rot), math.sin(rot)
    G, R = {}, {}
    for i in range(nu):
        for j in range(nv):
            x, y = _cc_forma(forma, -1 + 2*i/(nu - 1), -1 + 2*j/(nv - 1), irreg, sem)
            du, dz = x*larg/2, y*alt/2; du, dz = du*cr - dz*sr, du*sr + dz*cr
            a_, z_ = ang0 + du/r0, z0 + dz; h = _cc_sup(bv, lado, a_, z_)
            if h is None: continue
            if so_visivel and not _cc_visivel(h[0]): continue
            G[i, j] = (a_, z_, x, y); R[i, j] = h[2]
    for _ in range(3):                                                                    # raio suavizado: cobre as dobras finas, nunca entra no pano
        R = {k: max(r, 0.5*r + 0.5*sum(R[q] for q in viz)/len(viz)) if (viz := [q for q in ((k[0] - 1, k[1]), (k[0] + 1, k[1]), (k[0], k[1] - 1), (k[0], k[1] + 1)) if q in R]) else r
             for k, r in R.items()}
    P = {k: eixo_perna(lado, g[1]) + _cc_dir(g[0])*R[k] for k, g in G.items()}
    if perfil is None: perfil = lambda x, y: _cc_ss(0.0, 0.3, 1 - abs(x))*_cc_ss(0.0, 0.3, 1 - abs(y))
    bm = bmesh.new(); VO, VI = {}, {}
    for (i, j), p in P.items():
        def _q(a_, b_): return P.get(a_) if a_ in P else P.get(b_)
        du_ = (_q((i + 1, j), (i, j)) - _q((i - 1, j), (i, j))); dv_ = (_q((i, j + 1), (i, j)) - _q((i, j - 1), (i, j)))
        n_ = du_.cross(dv_); d_ = _cc_dir(G[i, j][0])
        n_ = n_.normalized() if n_.length > 1e-12 else d_
        if n_.dot(d_) < 0: n_ = -n_
        n_ = (n_ + d_*0.3).normalized()
        x, y = G[i, j][2], G[i, j][3]
        VO[i, j] = bm.verts.new(p + n_*(afasta + esp + bojo*perfil(x, y))); VI[i, j] = bm.verts.new(p + n_*(afasta + (bojo*perfil(x, y) if oco else 0.0)))
    chave = {v: k for k, v in VO.items()}
    for i in range(nu - 1):
        for j in range(nv - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if not all(k in VO for k in q): continue
            f_ = bm.faces.new([VO[k] for k in q])
            if mi: xm = sum(G[k][2] for k in q)/4; ym = sum(G[k][3] for k in q)/4; f_.material_index = mi(xm, ym)
            bm.faces.new([VI[k] for k in reversed(q)])
    for e in list(bm.edges):                                                              # parede na beirada
        if len(e.link_faces) == 1 and e.verts[0] in chave and e.verts[1] in chave:
            a_, b_ = e.verts; f_ = e.link_faces[0]
            ia = list(f_.verts).index(a_); ib = list(f_.verts).index(b_)
            if (ia + 1) % len(f_.verts) != ib: a_, b_ = b_, a_                             # mesma volta da face de fora
            bm.faces.new((b_, a_, VI[chave[a_]], VI[chave[b_]]))
    bm.normal_update()
    ob = _cc_obj(nome, bm, mats)
    info = dict(ob=ob, lado=lado, ang0=ang0, z0=z0, r0=r0, larg=larg, alt=alt, rot=rot, forma=forma, irreg=irreg, sem=sem)
    if afunda: _cc_afunda(ob, lado, afasta*0.6)
    return ob, info
def _cc_afunda(ob, lado, vao=0.0006, pele=0.002):
    """o pano sob a peça fica por baixo dela: cada vértice da calça que passa da face de baixo da peça (pelo raio da carta)
       desce até vao abaixo dela (sem chegar a menos de 'pele' da pele, quando pele_sob existe)"""
    bv = _cc_bvh([ob]); lad = _cc_lados(cal); n_ = 0
    zs = [ob.matrix_world @ v.co for v in ob.data.vertices]; z0, z1 = min(p.z for p in zs) - 0.004, max(p.z for p in zs) + 0.004
    for v in cal.data.vertices:
        if lad[v.index] != lado or not (z0 < v.co.z < z1): continue
        c = eixo_perna(lado, v.co.z); d = Vector((v.co.x - c.x, v.co.y - c.y, 0)); r = d.length
        if r < 1e-5: continue
        d /= r; h = bv.ray_cast(c + d*0.2, -d, 0.2)
        if h[0] is None: continue
        hs = [h]                                                                          # a face de baixo da peça é o último toque vindo de fora
        while True:
            h2 = bv.ray_cast(hs[-1][0] - d*1e-5, -d, 0.2)
            if h2[0] is None or (h2[0] - c).dot(d) < 0: break
            hs.append(h2)
        r_in = (hs[-1][0] - c).dot(d) if len(hs) > 1 else (h[0] - c).dot(d) - 0.0015
        alvo = r_in - vao
        rs = raio_pele(lado, v.co.z, math.atan2(d.y, d.x))
        if rs is not None: alvo = max(alvo, rs + pele)
        if r > alvo and r - alvo < 0.02: v.co = c + d*alvo + Vector((0, 0, v.co.z - c.z)); n_ += 1
    _cc_atualiza(); return n_
def _cc_param_az(info, x, y):
    du, dz = x*info['larg']/2, y*info['alt']/2; cr, sr = math.cos(info['rot']), math.sin(info['rot'])
    du, dz = du*cr - dz*sr, du*sr + dz*cr; return info['ang0'] + du/info['r0'], info['z0'] + dz
def _cc_contorno(info, recuo=0.004, n=120):
    """volta fechada no contorno da peça, recuada 'recuo' metros para dentro: lista (ângulo, z)"""
    kx = max(0.05, 1 - recuo/(info['larg']/2)); ky = max(0.05, 1 - recuo/(info['alt']/2)); out = []
    for k in range(n + 1):
        u = 4.0*k/n; s, t = ((-1 + 2*u, -1) if u < 1 else (1, -1 + 2*(u - 1)) if u < 2 else (1 - 2*(u - 2), 1) if u < 3 else (-1, 1 - 2*(u - 3)))
        x, y = _cc_forma(info['forma'], s, t, info['irreg'], info['sem']); out.append(_cc_param_az(info, x*kx, y*ky))
    return out

# ---------------- pesponto: traços curtos ao longo de uma linha sobre o pano ----------------
def _cc_linha(bv, lado, pts_az, passo=0.003, so_visivel=False):
    """polilinha na carta [(ângulo, z), ...] → pontos na superfície [(posição, normal)], um a cada ~3 mm"""
    out = []
    for (a0, z0), (a1, z1) in zip(pts_az, pts_az[1:]):
        h0 = _cc_sup(bv, lado, a0, z0); r = h0[2] if h0 else 0.08; n = max(1, int(math.hypot((a1 - a0)*r, z1 - z0)/passo))
        for k in range(n):
            h = _cc_sup(bv, lado, a0 + (a1 - a0)*k/n, z0 + (z1 - z0)*k/n)
            out.append((h[0], h[1]) if h and (not so_visivel or _cc_visivel(h[0])) else None)
    h = _cc_sup(bv, lado, *pts_az[-1]); out.append((h[0], h[1]) if h and (not so_visivel or _cc_visivel(h[0])) else None)
    return out
def _cc_tracos(pontos, larg=0.0011, traco=0.0045, vao=0.0025, alto=0.0007, fase=0.0, bm=None):
    """traços de pesponto (quadradinhos virados para fora) ao longo dos pontos; None corta a linha"""
    bm = bm or bmesh.new(); trechos, cur = [], []
    for q in pontos + [None]:
        if q is None:
            if len(cur) > 1: trechos.append(cur)
            cur = []
        else: cur.append(q)
    for tr in trechos:
        if vao <= 0:                                                                      # fio contínuo: fita por todos os pontos
            ant = None
            for k in range(len(tr)):
                p, n_ = tr[k]; t_ = (tr[min(k + 1, len(tr) - 1)][0] - tr[max(k - 1, 0)][0])
                if t_.length < 1e-7: continue
                ld = n_.cross(t_.normalized()).normalized()*larg/2; par = (bm.verts.new(p - ld + n_*alto), bm.verts.new(p + ld + n_*alto))
                if ant: bm.faces.new((ant[0], par[0], par[1], ant[1]))
                ant = par
            continue
        L = [0.0]
        for k in range(1, len(tr)): L.append(L[-1] + (tr[k][0] - tr[k - 1][0]).length)
        def em(s, tr=tr, L=L):
            k = max(1, min(len(L) - 1, next((i for i in range(1, len(L)) if L[i] >= s), len(L) - 1))); a_, b_ = tr[k - 1], tr[k]
            t_ = (s - L[k - 1])/max(1e-9, L[k] - L[k - 1]); return a_[0].lerp(b_[0], t_), (a_[1].lerp(b_[1], t_)).normalized()
        s = fase
        while s + traco <= L[-1] + 1e-6:
            a_, na = em(s); b_, nb = em(s + traco); n_ = (na + nb).normalized(); t_ = b_ - a_
            if t_.length > 1e-6:
                t_.normalize(); ld = n_.cross(t_).normalized()*larg/2
                bm.faces.new([bm.verts.new(p + n_*alto) for p in (a_ - ld, b_ - ld, b_ + ld, a_ + ld)])
            s += traco + vao
    return bm
def pesponto(nome, linhas, mat, larg=0.0011, traco=0.0045, vao=0.0025, alto=0.0007):
    """objeto de pesponto: linhas = listas de pontos [(posição, normal)] sobre o pano (de _cc_linha)"""
    bm = bmesh.new()
    for ln in linhas: _cc_tracos(ln, larg, traco, vao, alto, bm=bm)
    if not bm.faces: bm.free(); return None
    return _cc_obj(nome, bm, [mat])
def _cc_pesponto_peca(info, mat, recuo=0.004, sobre=(), duplo=0.0, **k):
    bv = _cc_bvh([cal, info['ob']] + list(sobre)); linhas = [_cc_linha(bv, info['lado'], _cc_contorno(info, recuo), so_visivel=True)]
    if duplo: linhas.append(_cc_linha(bv, info['lado'], _cc_contorno(info, recuo + duplo), so_visivel=True))
    return pesponto(info['ob'].name + '_pesponto', linhas, mat, **k)
def costura_lateral(lado, mat, z0=None, z1=None, ang=None, duplo=0.006, nome=None, **k):
    """pesponto ao longo da costura de fora da perna (duplo: duas linhas a 'duplo' m uma da outra), só onde aparece"""
    ang = ang_perna(lado, 0.0) if ang is None else ang; bv = _cc_bvh([cal])
    z0 = z0 if z0 is not None else min(p.z for p in PV) + 0.01; z1 = z1 if z1 is not None else max(p.z for p in PV) - 0.01
    h = _cc_sup(bv, lado, ang, (z0 + z1)/2); r = h[2] if h else 0.08
    linhas = [_cc_linha(bv, lado, [(ang + o_/r, z0), (ang + o_/r, z1)], so_visivel=True) for o_ in ((-duplo/2, duplo/2) if duplo else (0.0,))]
    return pesponto(nome or 'calca_costura_' + lado, linhas, mat, **k)

# ======================== barras e comprimentos ========================
def barra_dobrada(alt=0.045, folga=0.003, esp=0.0025, mat=None, mat_dentro=None, lados='LR', nome='pano_calca_barra', n=64, corte=0.008):
    """barra virada para fora (calça cropped / capri): faixa de pano dobrado em volta da boca da perna, da barra até 'alt'
       acima, com a dobra arredondada embaixo e a beirada de cima um pouco aberta; acompanha o contorno do pano (o maior
       raio da faixa em cada direção); a dobra fica reta e o pano abaixo dela (a beirada picotada da simulação) sai.
       O comprimento da calça vem do gerador
       (bermuda=<altura> + pano_tubo=1 para descer reta)."""
    mat = mat or cal.data.materials[0]; mats = [mat] + ([mat_dentro] if mat_dentro else []); lad = _cc_lados(cal); bv = _cc_bvh([cal]); obs = []
    for lado in lados:
        bm0 = bmesh.new(); bm0.from_mesh(cal.data); bm0.verts.ensure_lookup_table(); lad = _cc_lados(cal)
        zmin = min(v.co.z for v in bm0.verts if lad[v.index] == lado)
        borda = [v.co.copy() for v in bm0.verts if v.is_boundary and lad[v.index] == lado and v.co.z < zmin + 0.10]
        bm0.free()
        hz = [None]*n
        for p in borda:
            c = eixo_perna(lado, p.z); k = int(((math.atan2(p.y - c.y, p.x - c.x)/(2*math.pi)) % 1.0)*n) % n
            hz[k] = p.z if hz[k] is None else min(hz[k], p.z)                              # o ponto mais baixo da barra em cada direção
        hb = sorted(h for h in hz if h is not None); H = hb[int(0.3*len(hb))] if hb else zmin  # dobra reta: a beirada picotada da simulação some
        hz = [H]*n
        bm1 = bmesh.new(); bm1.from_mesh(cal.data); bm1.verts.ensure_lookup_table()      # o pano abaixo da dobra sai (fica dentro da faixa)
        fora = [f_ for f_ in bm1.faces if all(lad[v.index] == lado and v.co.z < H + corte for v in f_.verts)]
        bmesh.ops.delete(bm1, geom=fora, context='FACES'); bmesh.ops.delete(bm1, geom=[v for v in bm1.verts if not v.link_faces], context='VERTS')
        bm1.to_mesh(cal.data); bm1.free(); cal.data.update(); lad = _cc_lados(cal)
        for v in cal.data.vertices:                                                       # ponta que ainda desce abaixo da dobra sobe para dentro dela
            if lad[v.index] == lado and v.co.z < H + 0.004: v.co.z = H + 0.004
        _cc_atualiza(); bv = _cc_bvh([cal])
        rp = [0.0]*n                                                                      # raio do pano: o maior na altura da faixa, em cada direção
        for i in range(n):
            a_ = 2*math.pi*(i + 0.5)/n
            for kz in range(8):
                h = _cc_sup(bv, lado, a_, H + 0.004 + (alt + 0.002)*kz/7)
                if h: rp[i] = max(rp[i], h[2])
        med = sum(r for r in rp if r > 0)/max(1, sum(1 for r in rp if r > 0)); rp = [r or med for r in rp]
        for _ in range(4): rp = [max(rp[i], (rp[i - 1] + 2*rp[i] + rp[(i + 1) % n])/4) for i in range(n)]
        for _ in range(3): rp = [(rp[i - 1] + 2*rp[i] + rp[(i + 1) % n])/4 for i in range(n)]
        rb = [r - 0.001 for r in rp]
        # perfil (dr, dz) a partir de (rp + folga, barra): ponta de dentro → beirada de cima → face de fora → dobra → some no pano
        E = esp; perf = [(0.0, alt*0.55, 1), (0.0, alt - 0.002, 1), (E*0.5, alt + 0.0006, 1), (E + 0.0012, alt, 0), (E + 0.0006, alt*0.72, 0),
                         (E, alt*0.4, 0), (E, alt*0.12, 0)]
        aneis = []
        for i in range(n):
            a_ = 2*math.pi*(i + 0.5)/n; R0 = rp[i] + folga; Rp = rb[i]; rho = (R0 + E - Rp)/2 + 0.0005; cx = (R0 + E + Rp)/2; anel = []
            for dr, dz, _m in perf: anel.append((R0 + dr, hz[i] + dz))
            for kk in range(1, 8):                                                        # dobra: meia-volta da face de fora até o pano
                th = math.pi*kk/8; anel.append((cx + rho*math.cos(th), hz[i] + rho - rho*math.sin(th)))
            anel.append((Rp - 0.0012, hz[i] + rho + 0.004)); anel.append((Rp - 0.0015, hz[i] + rho + 0.012))
            aneis.append([eixo_perna(lado, z_) + _cc_dir(a_)*r_ for r_, z_ in anel])
        bm = bmesh.new(); V = [[bm.verts.new(p) for p in an] for an in aneis]; m_ = len(V[0]); fo = None
        for i in range(n):
            for k in range(m_ - 1):
                f_ = bm.faces.new((V[i][k], V[(i + 1) % n][k], V[(i + 1) % n][k + 1], V[i][k + 1]))
                f_.material_index = 1 if (mat_dentro and k < 2) else 0
                if i == 0 and k == 4: fo = f_
        bm.normal_update()
        if fo.normal.dot(_cc_dir(math.pi/n)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        # o pano dentro da faixa fica por baixo dela
        Rin = lambda a_, i_=None: rp[int(((a_/(2*math.pi)) % 1.0)*n) % n] + folga
        nb = 0
        for v in cal.data.vertices:
            if lad[v.index] != lado: continue
            c = eixo_perna(lado, v.co.z); d = Vector((v.co.x - c.x, v.co.y - c.y, 0)); r = d.length; a_ = math.atan2(d.y, d.x)
            i = int(((a_/(2*math.pi)) % 1.0)*n) % n
            if not (hz[i] - 0.002 < v.co.z < hz[i] + alt + 0.003) or r < 1e-5: continue
            alvo = Rin(a_) - 0.0008
            rs = raio_pele(lado, v.co.z, a_)
            if rs is not None: alvo = max(alvo, rs + 0.0015)
            if r > alvo: v.co = c + d/r*alvo + Vector((0, 0, v.co.z - c.z)); nb += 1
        _cc_atualiza()
        obs.append(_cc_obj('%s_%s' % (nome, lado), bm, mats))
        print('calças: barra dobrada %s, %.1f cm, dobra em z %.3f (barra da simulação %.3f–%.3f), %d faces cortadas, %d vértices do pano sob a faixa'
              % (lado, alt*100, H, hb[0], hb[-1], len(fora), nb))
    return obs

def calca_comprida(folga=0.002, lados='LR', tenis=('tenis.L', 'tenis.R'), segue_pe=0.0, perto=0.012):
    """calça comprida: a barra que cai em cima do tênis não entra nele — vértice da calça dentro da casca (cabedal,
       entressola, solado) sobe para a superfície mais perto, com 'folga'. segue_pe: a barra que encosta no tênis (até 'perto'
       dele) passa a seguir o pé com esse peso (o gerador dá 35% na barra), para o tênis não furar a barra quando o pé dobra."""
    lad = _cc_lados(cal); tot = 0
    for nome_t in tenis:
        t_ = bpy.data.objects.get(nome_t)
        if not t_: continue
        lado = nome_t[-1]; Mw = t_.matrix_world; P = [Mw @ v.co for v in t_.data.vertices]; nomes = [m_.name if m_ else '' for m_ in t_.data.materials]
        F = [p.vertices[:] for p in t_.data.polygons if any(s_ in nomes[p.material_index] for s_ in ('cabedal', 'entressola', 'solado', 'detalhe'))]
        if not F: continue
        bv = _CcBVH.FromPolygons(P, F); zt = max(p.z for p in P); mov = []
        for v in cal.data.vertices:
            if lad[v.index] != lado or v.co.z > zt + 0.005: continue
            o_, k = v.co.copy(), 0
            for _ in range(8):
                h = bv.ray_cast(o_ + Vector((0, 0, 1e-5)), Vector((0, 0, 1)), 0.5)
                if h[0] is None: break
                k += 1; o_ = h[0] + Vector((0, 0, 1e-4))
            if k % 2:
                loc, nor, _i, _d = bv.find_nearest(v.co)
                if loc is not None:
                    sai = loc - v.co; v.co = loc + (sai.normalized() if sai.length > 1e-7 else nor)*folga; mov.append(v.index)
        if mov: _cc_alisa(cal, mov, 1, 0.3)
        tot += len(mov)
        if segue_pe > 0:                                                                  # a barra encostada no tênis acompanha o pé
            gp = cal.vertex_groups.get('pe.' + lado) or cal.vertex_groups.new(name='pe.' + lado); n_p = 0
            for v in cal.data.vertices:
                if lad[v.index] != lado or v.co.z > zt + perto: continue
                loc, _n, _i, d_ = bv.find_nearest(v.co)
                if loc is None or d_ > perto: continue
                w_ = segue_pe*(1 - _cc_ss(0.0, perto, d_)); ws = {g.group: g.weight for g in v.groups}; atual = ws.get(gp.index, 0.0)
                if w_ <= atual: continue
                resto = sum(x for gi, x in ws.items() if gi != gp.index) or 1.0
                for gi, x in ws.items():
                    if gi != gp.index: cal.vertex_groups[gi].add([v.index], x/resto*(1 - w_), 'REPLACE')
                gp.add([v.index], w_, 'REPLACE'); n_p += 1
            print('calças: barra comprida %s, %d vértices seguem o pé (até %.0f%%)' % (lado, n_p, segue_pe*100))
    _cc_atualiza(); print('calças: barra comprida, %d vértices tirados de dentro do tênis' % tot); return tot

def raio_do_cano(cano):
    """raio de DENTRO de um cano já feito, medido do eixo da perna: cano = objeto, nome, ou prefixo ('bota_cano' → bota_cano_L /
       bota_cano_R). Devolve f(lado, z, ang) → raio (m) ou None (acima/abaixo do cano)"""
    bvs = {}
    for l_ in 'LR':
        o_ = cano if not isinstance(cano, str) else (bpy.data.objects.get(cano + '_' + l_) or bpy.data.objects.get(cano + '.' + l_) or bpy.data.objects.get(cano))
        if o_ is not None: bvs[l_] = _cc_bvh([o_])
    def f(lado, z, ang):
        if lado not in bvs: return None
        h = bvs[lado].ray_cast(eixo_perna(lado, z), _cc_dir(ang), 0.3); return h[3] if h[0] is not None else None
    return f
def raio_da_pele(margem=0.012):
    """raio da perna de verdade (pele sob a calça, atributo 'pele_sob') + margem: um cano justo para quem não tem cano feito.
       Devolve f(lado, z, ang) → raio (m) ou None"""
    if not _cc_pele(): return None
    def f(lado, z, ang):
        r = raio_pele(lado, z, ang); return r + margem if r is not None else None
    return f
def _cc_raio_fn(raio):
    if raio is None or raio == 'justo': return raio_da_pele()
    if isinstance(raio, (int, float)): return lambda l_, z_, a_: float(raio)
    if isinstance(raio, (list, tuple)):
        zr = sorted(raio)
        def f(l_, z_, a_):
            if z_ <= zr[0][0]: return zr[0][1]
            for (za, ra), (zb, rb) in zip(zr, zr[1:]):
                if z_ <= zb: return ra + (rb - ra)*(z_ - za)/max(1e-9, zb - za)
            return zr[-1][1]
        return f
    if callable(raio):
        if raio.__code__.co_argcount == 2: return lambda l_, z_, a_: raio(l_, z_)
        return raio
    return raio_do_cano(raio)

def calca_na_bota(topo_rel=None, topo_abs=None, raio=None, lados='LR', folga=0.003, boca=0.012, entra=0.06, sobe=0.07, fofo=0.006,
                  prende=True, corta=True, pele=0.002, so_dentro=False):
    """aperta a perna da calça dentro de um cano de bota (calça enfiada na bota).
       topo_rel / topo_abs: boca do cano — metros acima do tornozelo (cauda do osso canela, como bota_cano) ou z no quadro de 1,75 m.
       raio: raio de DENTRO do cano, medido do eixo da perna (eixo_perna: reta joelho → tornozelo): número, lista [(z, r), ...],
             função f(lado, z, ang) ou f(lado, z), objeto/nome/prefixo de um cano já feito (raio_do_cano), ou 'justo'/None =
             raio_da_pele() (perna de verdade + 1,2 cm; precisa de pano_pele_sob=1 no gerador).
       folga: vão entre a calça e o cano; boca: altura acima do topo que ainda fica dentro (faixa/viés na boca do cano);
       entra: quanto da calça fica dentro do cano abaixo da boca (o resto, escondido, é cortado se corta=True);
       sobe/fofo: acima da boca o pano volta à largura dele em 'sobe' metros e estufa 'fofo' (a sobra da calça enfiada);
       prende: dentro do cano a calça segue só o osso da canela (o cano é preso nele) — sem o peso do pé da barra, que furava
             o cano no passo — e acima da boca volta aos pesos dela em 'sobe'; pele: a calça nunca chega a menos disso da pele.
       so_dentro: só garante a calça dentro do cano (sem estufar, sem pesos, sem cortar) — a segunda passada, com o cano já feito.
       Chame antes de fazer o cano em volta do PV (bota_cano lê PV) ou depois, passando o cano feito em 'raio'."""
    if so_dentro: sobe, prende, corta = 1e-4, False, False
    f = _cc_raio_fn(raio); lad = _cc_lados(cal); res = {}
    for lado in lados:
        kh, kt = _cc_osso('canela.' + lado); zt = topo_abs if topo_abs is not None else kt.z + (topo_rel if topo_rel is not None else 0.25)
        CALCA_BOTA[lado] = zt; zb = zt + boca; n_a, n_c, mx = 0, 0, 0.0; mexe = []
        for v in cal.data.vertices:
            if lad[v.index] != lado or v.co.z > zb + sobe: continue
            c = eixo_perna(lado, v.co.z); d = Vector((v.co.x - c.x, v.co.y - c.y, 0)); r = d.length
            if r < 1e-5: continue
            d /= r; a_ = math.atan2(d.y, d.x); R = f(lado, min(v.co.z, zt - 0.002), a_) if f else None
            R = (R - folga) if R else r
            if v.co.z <= zb: alvo = min(r, R)
            elif so_dentro: continue
            else:
                h_ = (v.co.z - zb)/sobe; w_ = _cc_ss(0.0, 1.0, h_); base = min(r, R)
                alvo = base + (r - base)*w_ + fofo*math.sin(math.pi*min(1.0, h_))*(1.0 if r > R else 0.3)
            rs = raio_pele(lado, v.co.z, a_)
            if rs is not None:
                rs += pele
                if rs > alvo: n_c += 1; alvo = rs if v.co.z > zb else min(rs, R)            # dentro do cano manda o cano (a pele ali some)
            if abs(alvo - r) > 1e-5: v.co = c + d*alvo + Vector((0, 0, v.co.z - c.z)); n_a += 1; mx = max(mx, r - alvo); mexe.append(v.index)
        _cc_alisa(cal, [i for i in mexe if cal.data.vertices[i].co.z > zb - 0.02], 2, 0.35)
        for i in mexe:                                                                    # o alisado não tira a calça de dentro do cano
            v = cal.data.vertices[i]
            if v.co.z > zb or not f: continue
            c = eixo_perna(lado, v.co.z); d = Vector((v.co.x - c.x, v.co.y - c.y, 0)); r = d.length
            R = f(lado, min(v.co.z, zt - 0.002), math.atan2(d.y, d.x)) if r > 1e-5 else None
            if R and r > R - folga: v.co = c + d/r*(R - folga) + Vector((0, 0, v.co.z - c.z))
        if prende:                                                                        # pesos: dentro do cano só a canela
            gc = cal.vertex_groups.get('canela.' + lado) or cal.vertex_groups.new(name='canela.' + lado)
            for v in cal.data.vertices:
                if lad[v.index] != lado or v.co.z > zb + sobe: continue
                wc = 1.0 - _cc_ss(zb, zb + sobe, v.co.z)
                if wc <= 0: continue
                ws = {g.group: g.weight*(1 - wc) for g in v.groups}; ws[gc.index] = ws.get(gc.index, 0.0) + wc; s_ = sum(ws.values()) or 1.0
                for gi, w in ws.items(): cal.vertex_groups[gi].add([v.index], w/s_, 'REPLACE')
        nf = 0
        if corta:                                                                         # o pedaço escondido no fundo do cano sai
            bm = bmesh.new(); bm.from_mesh(cal.data); bm.verts.ensure_lookup_table()
            fora = [f_ for f_ in bm.faces if all(lad[v.index] == lado and v.co.z < zb - entra for v in f_.verts)]
            nf = len(fora); bmesh.ops.delete(bm, geom=fora, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            bm.to_mesh(cal.data); bm.free(); lad = _cc_lados(cal)
        _cc_atualiza(); res[lado] = dict(topo=zt, apertados=n_a, mais=mx, pele_no_limite=n_c, faces_cortadas=nf)
        print('calças: calça na bota %s, boca z %.3f, %d vértices apertados (até %.1f cm), %d no limite da pele, %d faces cortadas' % (lado, zt, n_a, mx*100, n_c, nf))
    return res

# ======================== modelos ========================
def bolso_cargo(lado='R', z=None, ang=None, larg=0.13, alt=0.15, fole=0.011, aba=True, botao=True, prega=True, mat=None, mat_linha=None,
                mat_botao=None, nome=None):
    """bolso cargo costurado na coxa: corpo com fole (estufa 'fole' no meio, borda presa no pano), aba por cima com botão,
       prega no meio e pesponto em volta — tudo colado na superfície do pano e com os pesos dele (anda junto com a coxa).
       z: centro (padrão: meio da coxa); ang: direção na carta (padrão: lado de fora puxando para a frente)."""
    mat = mat or cal.data.materials[0]; mat_linha = mat_linha or _cc_mat('calca_linha', 'B8AE96', 0.8); nome = nome or 'pano_calca_bolso_' + lado
    q_, j_ = _cc_osso('coxa.' + lado); z = z if z is not None else j_.z + (q_.z - j_.z)*0.42; ang = ang if ang is not None else ang_perna(lado, -0.3)
    ob, info = _cc_retalho(nome, lado, ang, z, larg, alt, [mat], forma='arred', afasta=0.0012, esp=0.002, bojo=fole,
                           perfil=lambda x, y: _cc_ss(0.0, 0.35, 1 - abs(x))*_cc_ss(0.0, 0.25, 1 - abs(y)))
    pecas = [ob, _cc_pesponto_peca(info, mat_linha, recuo=0.005)]
    if prega:                                                                             # prega do fole: duas costuras verticais no meio
        bv = _cc_bvh([cal, ob]); ls = [_cc_linha(bv, lado, [_cc_param_az(info, s_*0.07, -0.85), _cc_param_az(info, s_*0.07, 0.45)]) for s_ in (-1, 1)]
        pecas.append(pesponto(nome + '_prega', ls, mat_linha))
    if aba:
        alt_a = min(0.055, alt*0.36); za = z + alt/2 - alt_a/2 + 0.008
        oa, ia = _cc_retalho(nome + '_aba', lado, ang, za, larg + 0.012, alt_a, [mat], forma='arred', afasta=0.0012, esp=0.0028, bojo=0.0,
                             sobre=[ob], afunda=False)
        pecas += [oa, _cc_pesponto_peca(ia, mat_linha, recuo=0.004, sobre=[ob])]
        if botao:
            ob_, ib_ = _cc_retalho(nome + '_botao', lado, ang, za - alt_a*0.18, 0.016, 0.016, [mat_botao or _cc_mat('botao_escuro', '2A2622', 0.5)],
                                   forma='disco', afasta=0.0005, esp=0.0022, bojo=0.0012, perfil=lambda x, y: 1 - (x*x + y*y), sobre=[ob, oa], passo=0.003, afunda=False)
            pecas.append(ob_)
    print('calças: bolso cargo %s em z %.3f (%.0f×%.0f cm, fole %.1f cm)' % (lado, z, larg*100, alt*100, fole*100)); return pecas

def remendo(lado, z, ang, larg=0.10, alt=0.09, rot=0.0, mat=None, mat_linha=None, irreg=0.12, sem=1, traco=0.006, vao=0.004, nome=None):
    """retalho costurado à mão: cortado irregular, colado no pano (segue as dobras do joelho), pesponto largo em volta"""
    mat = mat or _cc_mat('remendo', '7A3A20', 0.95); mat_linha = mat_linha or _cc_mat('linha_crua', 'D8CBB0', 0.8); nome = nome or 'calca_remendo_%s_%d' % (lado, sem)
    ob, info = _cc_retalho(nome, lado, ang, z, larg, alt, [mat], forma='irreg', rot=rot, irreg=irreg, sem=sem, afasta=0.0008, esp=0.0012, bojo=0.0004)
    ps = _cc_pesponto_peca(info, mat_linha, recuo=0.0045, larg=0.0016, traco=traco, vao=vao, alto=0.0008)
    return [ob, ps]
def remendos_joelhos(mat=None, mat_linha=None, larg=0.105, alt=0.095, desce=0.0, lados='LR', irreg=0.12):
    """um remendo na frente de cada joelho, cada um com corte e inclinação próprios"""
    out = []
    for k, lado in enumerate(lados):
        kz = _cc_osso('canela.' + lado)[0].z - desce
        out += remendo(lado, kz, ang_perna(lado, -math.pi/2 + 0.12*(1 if k else -1)), larg*(1.0 if k else 0.94), alt*(1.0 if k else 1.08),
                       rot=(0.09 if k else -0.13)*(1 if lado == 'L' else -1), mat=mat, mat_linha=mat_linha, irreg=irreg, sem=3 + 5*k)
    return out

def bolsos_tras(mat=None, mat_linha=None, larg=0.125, alt=0.14, z=None, lados='LR', desenho=True, nome='pano_calca_bolso_tras'):
    """bolsos de trás (pentágono do jeans) com pesponto duplo e o desenho na frente; a parte que a camisa cobre não é feita"""
    mat = mat or cal.data.materials[0]; mat_linha = mat_linha or _cc_mat('calca_linha', 'C8913A', 0.8); out = []
    for lado in lados:
        q_ = _cc_osso('coxa.' + lado)[0]; z_ = z if z is not None else q_.z - 0.035
        ob, info = _cc_retalho('%s_%s' % (nome, lado), lado, ang_perna(lado, math.pi/2 - 0.42), z_, larg, alt, [mat], forma='pentagono',
                               rot=0.07*(1 if lado == 'L' else -1), afasta=0.0008, esp=0.0014, bojo=0.0006, so_visivel=True)
        if not ob.data.polygons: continue
        out += [ob, _cc_pesponto_peca(info, mat_linha, recuo=0.004, duplo=0.004)]
        if desenho:                                                                       # o arco pespontado no meio do bolso
            bv = _cc_bvh([cal, ob]); arco = [_cc_param_az(info, -0.7 + 1.4*k/16, 0.05 + 0.22*math.sin(math.pi*k/16)) for k in range(17)]
            arco2 = [(a_, z2 - 0.004) for a_, z2 in arco]
            ps = pesponto(ob.name + '_desenho', [[q for q in _cc_linha(bv, lado, arco) if q is None or _cc_visivel(q[0])], [q for q in _cc_linha(bv, lado, arco2) if q is None or _cc_visivel(q[0])]], mat_linha)
            if ps: out.append(ps)
    return out

def jeans_gasto(mat_linha=None, mat_fio=None, mat_gasto=None, mat_fundo=None, rasgo='L', bolsos=True, rebites=True, costuras=True):
    """jeans gasto: pesponto mostarda nas costuras de fora, bolsos de trás, rebites de cobre na boca dos bolsos da frente
       (só o que fica abaixo da camisa) e um joelho puído — faixa desbotada em volta, fios brancos da trama atravessando o
       rasgo e a pele aparecendo entre eles. (O desbotado das coxas e os vincos já vêm do material 'calca' no motor.)"""
    mat_linha = mat_linha or _cc_mat('jeans_linha', 'C8913A', 0.75); out = []
    if costuras:
        for lado in 'LR': out.append(costura_lateral(lado, mat_linha, nome='calca_costura_' + lado))
    if bolsos: out += bolsos_tras(mat_linha=mat_linha)
    if rebites:
        mr = _cc_mat('rebite_cobre', 'B87333', 0.35, 0.85); bv = _cc_bvh([cal])
        for lado in 'LR':
            q_ = _cc_osso('coxa.' + lado)[0]
            for a_, dz in ((ang_perna(lado, -0.55), 0.0), (ang_perna(lado, -1.05), 0.055)):
                h = _cc_sup(bv, lado, a_, q_.z + dz)
                if h and _cc_visivel(h[0], 0.01):
                    o_, _i = _cc_retalho('calca_rebite_%s_%d' % (lado, int(dz*1000)), lado, a_, q_.z + dz, 0.009, 0.009, [mr], forma='disco', afasta=0.0004,
                                          esp=0.0012, bojo=0.0012, perfil=lambda x, y: 1 - (x*x + y*y), passo=0.0025, afunda=False)
                    out.append(o_)
    if rasgo:
        lado = rasgo; kz = _cc_osso('canela.' + lado)[0].z + 0.012; a0 = ang_perna(lado, -math.pi/2 + 0.08)
        mg = mat_gasto or _cc_clareia(cal.data.materials[0], 'jeans_desbotado', 0.22); mf = mat_fio or _cc_mat('jeans_fio', 'EEEAE0', 0.9)
        mp = mat_fundo or _cc_mat('jeans_fundo', OPC.get('pele', 'B07858'), 0.6)
        og, ig = _cc_retalho('calca_puido_%s' % lado, lado, a0, kz, 0.088, 0.062, [mg], forma='irreg', irreg=0.3, sem=4, afasta=0.0004, esp=0.0005, bojo=0.0)
        oh, ih = _cc_retalho('calca_rasgo_%s' % lado, lado, a0, kz + 0.002, 0.068, 0.036, [mp], forma='irreg', irreg=0.28, sem=9, afasta=0.0003, esp=0.0004,
                             sobre=[og], afunda=False)
        bv = _cc_bvh([cal, og, oh]); fios = []; import random as _rr; rr = _rr.Random(5)
        for k in range(11):                                                               # fios da trama, de lado a lado do rasgo, alguns partidos
            y = -0.85 + 1.7*k/10; w = math.sqrt(max(0.0, 1 - y*y))*1.08
            if w < 0.2: continue
            pts = [_cc_param_az(ih, x, y) for x in (-w + 2*w*t/12 for t in range(13))]; ln = _cc_linha(bv, lado, pts, passo=0.0025)
            if rr.random() < 0.3: cut = rr.randint(2, len(ln) - 3); ln[cut] = None
            fios.append(ln)
        out += [og, oh, pesponto('calca_fios_%s' % lado, fios, mf, larg=0.0016, traco=0.2, vao=0.0, alto=0.0009)]
    print('calças: jeans gasto, %d peças' % len([o for o in out if o])); return [o for o in out if o]

def calca_termica(volume=0.005, liso=4, joelheira=True, mat_reforco=None, mat_linha=None, gomos=2, costuras=True):
    """calça térmica: pano grosso — a perna engorda 'volume' para fora (até a barra da jaqueta, onde volta ao pano de
       baixo) e as dobras finas somem; joelheiras acolchoadas (retalho com bojo, pesponto em volta e 'gomos' costuras
       atravessadas) e pesponto na costura de fora. Para o caimento de pano grosso desde a simulação: pano_calca_folga e
       pano_dobra_c no gerador."""
    me = cal.data; me.update(); lad = _cc_lados(cal); mexe = []
    for v in me.vertices:
        p = v.co; c = _cc_barra_camisa(); k = int(((math.atan2(p.y - c['yc'], p.x)/(2*math.pi)) % 1.0)*c['n']) % c['n']
        w = _cc_ss(c['h'][k] - 0.02, c['h'][k] - 0.12, p.z) if c['h'][k] > -8 else _cc_ss(max(q.z for q in PV) - 0.1, max(q.z for q in PV) - 0.2, p.z)
        if lad[v.index] in CALCA_BOTA: w *= _cc_ss(CALCA_BOTA[lad[v.index]] + 0.02, CALCA_BOTA[lad[v.index]] + 0.08, p.z)
        if w > 0: v.co = p + v.normal*volume*w; mexe.append(v.index)
    if liso: _cc_alisa(cal, mexe, liso, 0.45)
    _cc_atualiza(); out = []
    mr = mat_reforco or _cc_mat('termica_reforco', '3E4E63', 0.9); ml = mat_linha or _cc_mat('termica_linha', '2C3646', 0.85)
    if joelheira:
        for lado in 'LR':
            kz = _cc_osso('canela.' + lado)[0].z + 0.01
            ob, info = _cc_retalho('calca_joelheira_' + lado, lado, ang_perna(lado, -math.pi/2 + 0.1), kz, 0.12, 0.15, [mr], forma='arred', afasta=0.001,
                                   esp=0.002, bojo=0.0035)
            out += [ob, _cc_pesponto_peca(info, ml, recuo=0.005)]
            if gomos:
                bv = _cc_bvh([cal, ob]); ls = [_cc_linha(bv, lado, [_cc_param_az(info, -0.92, -1 + 2*(g + 1)/(gomos + 1)), _cc_param_az(info, 0.92, -1 + 2*(g + 1)/(gomos + 1))])
                                               for g in range(gomos)]
                out.append(pesponto('calca_joelheira_gomos_' + lado, ls, ml, traco=0.004, vao=0.002))
    if costuras:
        for lado in 'LR': out.append(costura_lateral(lado, ml, nome='calca_costura_' + lado))
    print('calças: térmica, +%.1f mm de volume em %d vértices, %d peças' % (volume*1000, len(mexe), len([o for o in out if o]))); return [o for o in out if o]

def jardineira_pernas(mat=None, mat_linha=None, regua='R', martelo='L', bolsos=True, costuras=True):
    """pernas da jardineira de brim (o peito e as alças são de outra camada): costura dupla de fora com linha clara, bolso de
       régua na coxa, alça de martelo (tira presa em cima e embaixo, solta no meio) e bolsos de trás onde a camisa não cobre"""
    mat = mat or cal.data.materials[0]; mat_linha = mat_linha or _cc_mat('brim_linha', 'E0C48A', 0.8); out = []
    if costuras:
        for lado in 'LR': out.append(costura_lateral(lado, mat_linha, nome='calca_costura_' + lado, larg=0.0013))
    if regua:
        q_, j_ = _cc_osso('coxa.' + regua)
        ob, info = _cc_retalho('pano_calca_regua_' + regua, regua, ang_perna(regua, 0.38), j_.z + (q_.z - j_.z)*0.5, 0.06, 0.19, [mat], afasta=0.001, esp=0.0016,
                               bojo=0.0008)
        out += [ob, _cc_pesponto_peca(info, mat_linha, recuo=0.004)]
    if martelo:
        q_, j_ = _cc_osso('coxa.' + martelo)
        ob, info = _cc_retalho('pano_calca_alca_martelo_' + martelo, martelo, ang_perna(martelo, -0.5), j_.z + (q_.z - j_.z)*0.5, 0.032, 0.095, [mat],
                               afasta=0.001, esp=0.0025, bojo=0.011, perfil=lambda x, y: math.sin(math.pi*(y + 1)/2)**0.7, oco=True)
        out += [ob, _cc_pesponto_peca(info, mat_linha, recuo=0.004)]
    if bolsos: out += bolsos_tras(mat=mat, mat_linha=mat_linha, desenho=False, nome='pano_calca_bolso_tras')
    print('calças: pernas da jardineira, %d peças' % len([o for o in out if o])); return [o for o in out if o]
