# ---------------- roupa de pano (executado pelo humano_makehuman.py, antes das formas de piscar) ----------------
# Até aqui a roupa era a própria pele pintada e afastada alguns milímetros: lisa, colada, sem dobra. Aqui a camiseta e a
# calça viram peças próprias (objetos 'pano_camisa' e 'pano_calca', mesmos materiais 'camisa' e 'calca'):
#   1. as faces de cada peça saem do corpo (com os pesos do esqueleto) e ganham uma subdivisão (malha de ~1 cm);
#   2. a peça é folgada (mais pano do que corpo: afastada da pele e com a barra mais comprida) e cai por simulação de tecido
#      sobre a pele de verdade (atributo 'pele0', de antes da folga) — o pano pende do ombro e do peito, encosta onde o corpo
#      empurra e sobra em dobras onde há folga; a calça desce reta do quadril e quebra em cima do tênis;
#   3. a pele escondida pela roupa é apagada (só fica uma faixa para dentro de cada abertura: braço dentro da manga,
#      pescoço dentro da gola, canela dentro da barra) — não há o que furar o pano quando o corpo se mexe.
# O motor reconhece as peças pelo nome (pano_*) e não aplica a calça/camiseta "retas" de antes.
import os as _os, time as _time
from mathutils.bvhtree import BVHTree as _BVH
_t0 = _time.time()
def _ativa(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
def _ss(a, b, x):
    t_ = max(0.0, min(1.0, (x - a)/(b - a))) if a != b else float(x >= b); return t_*t_*(3 - 2*t_)

_pele0 = corpo.data.attributes['pele0']
_nomes_g = {g.index: g.name for g in corpo.vertex_groups}
_gbraco = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
_gperna = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('coxa', 'canela', 'pe', 'dedos')}

# ---- corpo de colisão: a malha inteira com a pele de verdade sob a roupa ----
_cm = corpo.data.copy(); _col = bpy.data.objects.new('colisao_pano', _cm); cena.collection.objects.link(_col)
_cm.update(); _ncm = [v.normal.copy() for v in _cm.vertices]
_mv = defaultdict(set)
for p in _cm.polygons:
    for i in p.vertices: _mv[i].add(p.material_index)
for v in _cm.vertices:                                                                    # sob a calça: a pele; sob a camiseta: a superfície já suavizada da roupa antiga (sem umbigo nem mamilo para prender o pano), 6 mm para dentro
    v.co = (v.co - _ncm[v.index]*0.006) if _mv[v.index] == {idx['camisa']} else _cm.attributes['pele0'].data[v.index].vector
_bmc = bmesh.new(); _bmc.from_mesh(_cm); _dlc = _bmc.verts.layers.deform.active                # mãos e antebraços fora: pendem junto à barra e ao bolso e beliscam o pano
_MANGA_L = globals().get('MANGA_LONGA', False); _fora_col = ('mao',) if _MANGA_L else ('antebraco', 'mao')     # manga longa: o antebraço segura a manga
bmesh.ops.delete(_bmc, geom=[f for f in _bmc.faces if sum(sum(w_ for g_, w_ in v_[_dlc].items() if _nomes_g[g_].split('.')[0] in _fora_col) for v_ in f.verts)/len(f.verts) > 0.5], context='FACES')
_bmc.to_mesh(_cm); _bmc.free(); _cm.update()
_dg = bpy.context.evaluated_depsgraph_get()
def _fora(ob, folga_min):
    """nenhum vértice da peça começa dentro do corpo: empurra para fora da pele mais próxima"""
    bmq = bmesh.new(); bmq.from_mesh(_cm); bmq.normal_update(); bvh = _BVH.FromBMesh(bmq); n_ = 0
    for v in ob.data.vertices:
        loc, nor, _i, _dist = bvh.find_nearest(v.co)
        if loc is None: continue
        d_ = (v.co - loc).dot(nor)
        if d_ < folga_min: v.co = v.co + nor*(folga_min - d_); n_ += 1
    bmq.free(); ob.data.update(); return n_
_mc = _col.modifiers.new('col', 'COLLISION'); _col.collision.thickness_outer = 0.003; _col.collision.thickness_inner = 0.01; _col.collision.cloth_friction = 4
_colisores = [_col]
for o_ in cena.objects:                                                                  # o tênis segura a barra da calça
    if o_.name.startswith('tenis') and OPC.get('pano_tenis', '0') == '1':
        o_.modifiers.new('col', 'COLLISION'); o_.collision.thickness_outer = 0.003; o_.collision.cloth_friction = 6; _colisores.append(o_)

def _peca(nome, mat_nome):
    mi = idx[mat_nome]
    bm = bmesh.new(); bm.from_mesh(corpo.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != mi], context='FACES')
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    me.materials.append(M[mat_nome])
    for p in me.polygons: p.material_index = 0; p.use_smooth = True
    ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob)
    for g in corpo.vertex_groups: ob.vertex_groups.new(name=g.name)
    if 'pele0' in me.attributes: me.attributes.remove(me.attributes['pele0'])
    sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = int(OPC.get('pano_sub', 1)); sd.subdivision_type = 'CATMULL_CLARK'; sd.boundary_smooth = 'PRESERVE_CORNERS'
    _ativa(ob); bpy.ops.object.modifier_apply(modifier='sub')
    return ob

def _borda_dist(ob, filtro=None):
    """distância (pela malha) de cada vértice às bordas abertas escolhidas por filtro(co)"""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    import heapq
    d = [1e9]*len(bm.verts); h = []
    _dois = filtro is not None and filtro.__code__.co_argcount == 2                       # filtro(co) ou filtro(co, índice)
    for v in bm.verts:
        if v.is_boundary and (filtro is None or (filtro(v.co, v.index) if _dois else filtro(v.co))): d[v.index] = 0.0; h.append((0.0, v.index))
    heapq.heapify(h)
    while h:
        dd, i = heapq.heappop(h)
        if dd > d[i]: continue
        v = bm.verts[i]
        for e in v.link_edges:
            w = e.other_vert(v); nd = dd + e.calc_length()
            if nd < d[w.index]: d[w.index] = nd; heapq.heappush(h, (nd, w.index))
    bm.free(); return d

def _simula(ob, pin, quadros, massa=0.3, tensao=15.0, dobra=0.5, cresce=0.0, proprio=True, grav=1.0):
    vg = ob.vertex_groups.new(name='prende')
    for i, w in enumerate(pin):
        if w > 0: vg.add([i], min(1.0, w), 'REPLACE')
    md = ob.modifiers.new('pano', 'CLOTH'); s = md.settings
    s.quality = 7; s.mass = massa; s.tension_stiffness = tensao; s.compression_stiffness = tensao; s.shear_stiffness = tensao*0.35; s.bending_stiffness = dobra
    s.tension_damping = 5; s.compression_damping = 5; s.shear_damping = 5; s.bending_damping = 0.5; s.air_damping = 2.0
    s.vertex_group_mass = 'prende'; s.pin_stiffness = 1.0; s.shrink_min = -cresce; s.shrink_max = -cresce
    s.effector_weights.gravity = grav
    c = md.collision_settings; c.use_collision = True; c.distance_min = 0.003; c.collision_quality = 4; c.friction = 4
    c.use_self_collision = proprio; c.self_distance_min = 0.003; c.self_friction = 5
    md.point_cache.frame_start = 1; md.point_cache.frame_end = quadros
    cena.frame_start = 1; cena.frame_end = quadros
    for f in range(1, quadros + 1): cena.frame_set(f)
    _ativa(ob); bpy.ops.object.modifier_apply(modifier='pano')
    ob.vertex_groups.remove(ob.vertex_groups['prende']); cena.frame_set(1)

def _alisa(ob, vezes=2, fator=0.35, fixo=None, volta=1.03):
    me = ob.data; viz = defaultdict(list)
    for e in me.edges: a_, b_ = e.vertices; viz[a_].append(b_); viz[b_].append(a_)
    P = [v.co.copy() for v in me.vertices]
    for _ in range(vezes):
        for f_ in ((fator, -fator*volta) if volta else (fator,)):                                                   # Taubin: tira o tremido sem encolher as dobras
            N = [P[i] + (sum((P[j] for j in viz[i]), Vector())/len(viz[i]) - P[i])*f_ if viz[i] and not (fixo and fixo[i]) else P[i] for i in range(len(P))]
            P = N
    for v in me.vertices: v.co = P[v.index]
    me.update()

def _alisa_borda(ob, vezes=8, fator=0.5):
    """barras, golas e cós: cada volta de borda é alisada ao longo dela mesma (a simulação deixa a borda picotada)"""
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    viz = {v.index: [e.other_vert(v).index for e in v.link_edges if e.is_boundary] for v in bm.verts if v.is_boundary}
    P = {i: bm.verts[i].co.copy() for i in viz}
    for _ in range(vezes):
        for f_ in (fator, -fator*1.02):
            P = {i: P[i] + (sum((P[j] for j in viz[i]), Vector())/len(viz[i]) - P[i])*f_ if len(viz[i]) == 2 else P[i] for i in viz}
    for i, p_ in P.items(): bm.verts[i].co = p_
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
def _pb(v, grupos):
    return sum(g.weight for g in v.groups if g.group in grupos)

# ======== calça / bermuda ========
cal = _peca('pano_calca', 'calca')
cal.data.update(); _nq = [v.normal.copy() for v in cal.data.vertices]
_ZT = max(v.co.z for v in cal.data.vertices); _ZB = min(v.co.z for v in cal.data.vertices)
_dcos = _borda_dist(cal, lambda c: c.z > _ZT - 0.03)                                       # cós
_dbar = _borda_dist(cal, lambda c: c.z < _ZB + 0.04)                                       # barras
# eixo de cada perna (ossos coxa → canela) para abrir a perna da calça em tubo reto
_eixo = {}
for l in 'LR':
    pbs = rig.pose.bones; a_ = rig.matrix_world @ pbs[f'coxa.{l}'].head; j_ = rig.matrix_world @ pbs[f'canela.{l}'].head; b_ = rig.matrix_world @ pbs[f'canela.{l}'].tail
    _eixo[l] = (a_, j_, b_)
def _no_eixo(co, l):
    a_, j_, b_ = _eixo[l]
    if co.z >= j_.z: t_ = (co.z - j_.z)/max(1e-6, a_.z - j_.z); p_ = j_.lerp(a_, min(1.0, t_))
    else: t_ = (j_.z - co.z)/max(1e-6, j_.z - b_.z); p_ = j_.lerp(b_, min(1.2, t_))
    return Vector((p_.x, p_.y, co.z))
_ZV = (rig.matrix_world @ rig.pose.bones['coxa.L'].head).z - 0.11                         # altura do gancho (aprox.)
_RJ = float(OPC.get('pano_rj', 0.073 if not CRIANCA else 0.085))                         # raio do tubo da perna do joelho para baixo (calça reta: boca ~22 cm; pano_rj: perna mais larga ou mais justa)
_FXC = float(OPC.get('pano_calca_folga', 0))                                             # pano grosso (calça térmica, brim pesado): folga a mais abaixo do cós, antes de cair
_TUBO_B = OPC.get('pano_tubo', '0') == '1'                                              # calça curta de adulto (bermuda=) que desce reta em tubo, como a comprida
_COMPQ = 0.0 if CRIANCA else float(OPC.get('pano_barra', 0.03))                          # sobra de comprimento que quebra no tênis
for v in cal.data.vertices:
    z = v.co.z; l = 'L' if v.co.x > 0 else 'R'
    folga = 0.004 + (0.010 if CRIANCA else 0.006)*_ss(0.0, 0.05, _dcos[v.index])
    if _FXC: folga += _FXC*_ss(0.03, 0.12, _dcos[v.index])
    v.co = v.co + _nq[v.index]*folga
    if z < _ZV:                                                                           # perna: tubo que não afina no joelho nem na canela
        c_ = _no_eixo(v.co, l); d_ = Vector((v.co.x - c_.x, v.co.y - c_.y, 0)); r_ = d_.length
        alvo = _RJ + (0.008 if not CRIANCA else 0.0)*_ss(0.45, 0.12, z)
        k_ = _ss(_ZV, _ZV - 0.22, z)
        if r_ < alvo and r_ > 1e-6 and not CRIANCA and (not OPC.get('bermuda') or _TUBO_B): v.co += d_*((alvo - r_)/r_*k_)             # bermuda da menina: só a folga (em tubo ficava bufante)
        if not CRIANCA: v.co.z -= _COMPQ*_ss(0.55, _ZB, z)*0.0                          # (comprimento entra pelo crescimento do pano)
cal.data.update(); print('pano: calça, vértices tirados de dentro do corpo:', _fora(cal, 0.004))
_pin = [(1 - _ss(0.005, 0.03, _dcos[v.index])) for v in cal.data.vertices]
_simula(cal, _pin, int(OPC.get('pano_q', 45)), massa=0.45, tensao=30.0, dobra=float(OPC.get('pano_dobra_c', 4.0)), cresce=float(OPC.get('pano_cresce_c', 0.0 if CRIANCA else 0.004)))
_alisa_borda(cal); _alisa(cal, 2, 0.3)
if OPC.get('pano_justa', '1' if MULHER and OPC.get('silhueta') == 'feminina' else '0') == '1':
    # cós rente ao corpo: depois da simulação o alto da calça abria em funil (preso na posição folgada do começo) e
    # deixava um vão até a barra da blusa; a faixa de cima é puxada para a pele com 8 mm de folga
    from mathutils.bvhtree import BVHTree as _BVTc
    _bmb = bmesh.new(); _bmb.from_mesh(corpo.data); _bmb.transform(corpo.matrix_world); _bvb = _BVTc.FromBMesh(_bmb); _bmb.free()
    _ZTc = max(v.co.z for v in cal.data.vertices); _nc_ = 0
    for v in cal.data.vertices:
        k_ = _ss(_ZTc - 0.10, _ZTc - 0.03, v.co.z)
        if k_ <= 0: continue
        loc, nor, _i, _d = _bvb.find_nearest(v.co)
        if loc is None: continue
        v.co = v.co.lerp(loc + nor*0.008, k_); _nc_ += 1
    cal.data.update(); _alisa(cal, 3, 0.35, fixo=[v.co.z < _ZTc - 0.12 for v in cal.data.vertices]); _alisa_borda(cal)
    print('pano: cós da calça rente ao corpo (%d vértices)' % _nc_)
print('pano: calça %d vértices, %.1f s' % (len(cal.data.vertices), _time.time() - _t0))
if OPC.get('pano_pele_sob', '0') == '1':
    # para as camadas da calça (camadas/calcas.py): a pele de verdade mais perto de cada vértice da calça, no atributo 'pele_sob'
    # (sem '_' na frente: não vai para o GLB). Depois que a pele escondida é apagada, a camada ainda sabe onde está a perna.
    _bmp = bmesh.new(); _bmp.from_mesh(_cm); _bvp = _BVH.FromBMesh(_bmp); _bmp.free()
    _aps = cal.data.attributes.new('pele_sob', 'FLOAT_VECTOR', 'POINT')
    for v in cal.data.vertices:
        loc, _n, _i, _d = _bvp.find_nearest(v.co); _aps.data[v.index].vector = loc if loc is not None else v.co
    print('pano: pele sob a calça guardada em %d vértices' % len(cal.data.vertices))

# ======== camiseta (depois da calça: a barra cai por fora do cós) ========
_mq = cal.modifiers.new('col', 'COLLISION'); cal.collision.thickness_outer = 0.003; cal.collision.cloth_friction = 4
cam = _peca('pano_camisa', 'camisa')
_gi = {g.name: g.index for g in cam.vertex_groups}; _gbr = {i for n_, i in _gi.items() if n_.split('.')[0] in ('braco', 'antebraco', 'mao')}
cam.data.update(); _nc = [v.normal.copy() for v in cam.data.vertices]
_HEMZ = min(v.co.z for v in cam.data.vertices)
_dgola = _borda_dist(cam, lambda c: c.z > 1.40 and abs(c.x) < 0.12)                         # gola
if _MANGA_L:                                                                              # manga longa: a barra está no pulso (reconhecida pelo peso do braço)
    _vbr = {v.index for v in cam.data.vertices if _pb(v, _gbr) > 0.5}
    _dmanga = _borda_dist(cam, lambda c, i: i in _vbr)
else: _dmanga = _borda_dist(cam, lambda c: abs(c.x) > 0.13 and c.z > 1.05)                  # barras das mangas
_COMP = float(OPC.get('pano_comp', 0.045 if not CRIANCA else 0.03))                      # a barra desce: camiseta cobre o cós
for v in cam.data.vertices:
    wb = _pb(v, _gbr); z = v.co.z
    tronco = 1 - _ss(0.25, 0.6, wb)
    folga = 0.004 + tronco*(0.006 + 0.016*_ss(1.30, 0.98, z))*(0.55 if MULHER else 1.0) + (1 - tronco)*(0.003 + 0.005*_ss(0.05, 0.0, _dmanga[v.index]))
    if _MANGA_L: folga += 0.004 + (1 - tronco)*0.003                                        # jaqueta: tecido mais grosso que camiseta
    folga *= _ss(0.0, 0.04, _dgola[v.index])*0.92 + 0.08                                   # a gola fica no pescoço
    v.co = v.co + _nc[v.index]*folga
cam.data.update()
# do peito para baixo o pano pende: em cada direção em volta do tronco o raio não diminui abaixo do peito/dorsais (só
# afina 1 cm a cada 10 cm de queda) — a camiseta deixa de desenhar a barriga, o umbigo e a lombar
_ZP = float(OPC.get('pano_peito', 1.30)); _NA = 48; _tr = [v for v in cam.data.vertices if _pb(v, _gbr) < 0.3]
_yc = sum(v.co.y for v in _tr if abs(v.co.z - _ZP) < 0.04)/max(1, sum(1 for v in _tr if abs(v.co.z - _ZP) < 0.04))
_ang = lambda co: int(((math.atan2(co.y - _yc, co.x)/(2*math.pi)) % 1.0)*_NA) % _NA
_rp = [0.0]*_NA
for v in _tr:
    if _ZP - 0.05 < v.co.z < _ZP + 0.03: a_ = _ang(v.co); _rp[a_] = max(_rp[a_], math.hypot(v.co.x, v.co.y - _yc))
for _ in range(3):
    _rp = [max(_rp[a_], (_rp[a_ - 1] + _rp[(a_ + 1) % _NA])/2) if _rp[a_] > 0 else (_rp[a_ - 1] + _rp[(a_ + 1) % _NA])/2 for a_ in range(_NA)]
for v in _tr:
    z = v.co.z
    if z >= _ZP: continue
    r_ = math.hypot(v.co.x, v.co.y - _yc); alvo = _rp[_ang(v.co)] - 0.10*(_ZP - z)*float(OPC.get('pano_afina', 0.11 if MULHER else 0.03)) / 0.10
    k_ = _ss(_ZP, _ZP - 0.08, z)*(1 - _ss(0.15, 0.3, _pb(v, _gbr)))
    if r_ < alvo and r_ > 1e-6:
        f_ = 1 + (alvo/r_ - 1)*k_; v.co.x *= f_; v.co.y = _yc + (v.co.y - _yc)*f_
for v in cam.data.vertices:
    if _pb(v, _gbr) < 0.5 and v.co.z < 1.10: v.co.z -= _COMP*_ss(1.10, _HEMZ, v.co.z)       # barra mais comprida
cam.data.update(); _alisa(cam, int(OPC.get('pano_liso', 14)), 0.5, fixo=[_dgola[v.index] < 0.03 or _pb(v, _gbr) > 0.45 for v in cam.data.vertices], volta=0)   # tronco liso antes de cair: o pano não nasce com o desenho do peito e do umbigo; print('pano: camiseta, vértices tirados de dentro do corpo:', _fora(cam, 0.005))
_pin = [max(1 - _ss(0.004, 0.02, _dgola[v.index]), (1 - _ss(0.004, 0.03, _dmanga[v.index])) if _MANGA_L else 0.0) for v in cam.data.vertices]   # manga longa: o punho fica no pulso
_simula(cam, _pin, int(OPC.get('pano_q', 45)), massa=0.25, tensao=10.0, dobra=float(OPC.get('pano_dobra', 0.12)), cresce=float(OPC.get('pano_cresce', 0.014 if MULHER else 0.022)), proprio=False)
_alisa_borda(cam); _alisa(cam, 3, 0.35)
if OPC.get('pano_justa', '1' if MULHER and OPC.get('silhueta') == 'feminina' else '0') == '1':
    # silhueta feminina: do busto para baixo a peça é ajustada (blusa justa por baixo da jaqueta curta) — o pano encosta na
    # pele com uma folga pequena e desenha a cintura e o começo do quadril em vez de cair reto do busto como um saco
    from mathutils.bvhtree import BVHTree as _BVT
    _bmc = bmesh.new(); _bmc.from_mesh(corpo.data); _bmc.transform(corpo.matrix_world); _bmc.verts.ensure_lookup_table()
    _gbc = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
    bmesh.ops.delete(_bmc, geom=[_bmc.verts[v.index] for v in corpo.data.vertices if _pb(v, _gbc) > 0.25], context='VERTS')   # só o tronco: ao lado da cintura a pele mais perto seria o braço
    _bmc.from_mesh(cal.data)                                                                # e a calça: perto do cós a blusa assenta POR FORA dela (antes ia para a pele da dobra e abria um vão)
    _bvc = _BVT.FromBMesh(_bmc); _bmc.free()
    _FJ = float(OPC.get('pano_justa_folga', 0.008)); _KJ = float(OPC.get('pano_justa_k', 0.9)); _nj = 0
    for v in cam.data.vertices:
        z = v.co.z; wb = _pb(v, _gbr); k_ = _ss(_ZP - 0.07, _ZP - 0.17, z)*(1 - (_ss(0.08, 0.3, wb) if z > 1.06 else _ss(0.45, 0.6, wb)))*_KJ   # no quadril a mão encosta e passa peso de braço ao pano
        if k_ <= 0: continue
        loc, nor, _i, _dd = _bvc.find_nearest(v.co)
        if loc is None: continue
        alvo = loc + nor*(_FJ*(1 - 0.4*_ss(0.97, 0.90, z)))                                # perto do cós o alvo já é a calça: folga menor por cima dela
        v.co = v.co.lerp(alvo, k_); _nj += 1
    # barra por igual em volta: a simulação deixava a blusa subir atrás e nos lados (2–5 cm acima do cós, com vão e degrau);
    # em cada direção a faixa de baixo é esticada até a barra ficar em _ZH (3–4 cm abaixo do topo da calça) e reassenta por fora da calça
    _ZTc2 = max(v.co.z for v in cal.data.vertices); _ZH = _ZTc2 - float(OPC.get('pano_cobre', 0.035)); _Z1 = 1.02; _NB = 36
    _ang2 = lambda co: int(((math.atan2(co.y - _yc, co.x)/(2*math.pi)) % 1.0)*_NB) % _NB
    _tr2 = [v for v in cam.data.vertices if _pb(v, _gbr) < 0.45 and v.co.z < _Z1]
    _hb = [9.0]*_NB
    for v in _tr2: a_ = _ang2(v.co); _hb[a_] = min(_hb[a_], v.co.z)
    _hb = [h if h < 9 else _ZH for h in _hb]
    for _ in range(2): _hb = [(_hb[i - 1] + 2*_hb[i] + _hb[(i + 1) % _NB])/4 for i in range(_NB)]
    for v in _tr2:
        f_ = (_ang2(v.co) + 0.5); i0 = int(f_ - 0.5) % _NB; h_ = _hb[i0]
        if h_ < _Z1 - 0.01: v.co.z = _Z1 - (_Z1 - v.co.z)*(_Z1 - _ZH)/(_Z1 - h_)
    for v in _tr2:                                                                             # por fora da calça e do corpo
        if v.co.z > 0.97: continue
        loc, nor, _i, _d = _bvc.find_nearest(v.co)
        if loc is not None and (v.co - loc).dot(nor) < _FJ*0.8: v.co = loc + nor*_FJ*0.8
    cam.data.update(); _alisa(cam, 6, 0.4, fixo=[_pb(v, _gbr) > (0.3 if v.co.z > 1.06 else 0.55) or v.co.z > _ZP - 0.05 for v in cam.data.vertices]); _alisa_borda(cam)
    print('pano: barra da blusa por igual em z %.3f (antes %.3f–%.3f)' % (_ZH, min(_hb), max(_hb)))
    # o alto da calça fica todo por baixo da blusa: corta 1,5 cm acima da barra (a borda de cima abria e furava a blusa nos glúteos)
    _bmk = bmesh.new(); _bmk.from_mesh(cal.data); _ZK = _ZH + float(OPC.get('pano_corte_calca', 0.015))
    _fk = [f_ for f_ in _bmk.faces if f_.calc_center_median().z > _ZK]
    bmesh.ops.delete(_bmk, geom=_fk, context='FACES'); bmesh.ops.delete(_bmk, geom=[v for v in _bmk.verts if not v.link_faces], context='VERTS')
    _bmk.to_mesh(cal.data); _bmk.free(); cal.data.update()
    print('pano: calça cortada em z %.3f por baixo da blusa (%d faces)' % (_ZK, len(_fk)))
    print('pano: blusa justa (silhueta feminina), %d vértices ajustados' % _nj)
_alisa(cam, 10, 0.5, fixo=[not (0.12 < _pb(v, _gbr) < 0.8 and v.co.z > 1.18) for v in cam.data.vertices])   # sovaco: o pano espremido entre o braço e o tronco sai amassado em zigue-zague
print('pano: camiseta %d vértices, %.1f s' % (len(cam.data.vertices), _time.time() - _t0))

cal.modifiers.remove(_mq)
if OPC.get('pano_justa', '1' if MULHER and OPC.get('silhueta') == 'feminina' else '0') == '1':
    # por último (depois de toda suavização da blusa): em cada direção a partir do eixo do tronco, o alto da calça fica 5 mm
    # POR DENTRO da blusa — onde a calça passava por fora apareciam placas recortadas (furos) nos glúteos
    from mathutils.bvhtree import BVHTree as _BVTf
    cam.data.update(); _bvf = _BVTf.FromPolygons([v.co.copy() for v in cam.data.vertices], [p_.vertices[:] for p_ in cam.data.polygons])
    _hemz = min(v.co.z for v in cam.data.vertices if _pb(v, _gbr) < 0.45); _nf = 0
    for v in cal.data.vertices:
        if v.co.z < _hemz + 0.004: continue
        o_ = Vector((0, _yc, v.co.z)); d_ = Vector((v.co.x, v.co.y - _yc, 0)); r_ = d_.length
        if r_ < 1e-4: continue
        h_ = _bvf.ray_cast(o_, d_/r_, 0.5)
        if h_[0] is None: continue
        rb_ = (h_[0] - o_).length
        if r_ > rb_ - 0.005:
            k_ = max(0.05, rb_ - 0.005)/r_; v.co.x *= k_; v.co.y = _yc + (v.co.y - _yc)*k_; _nf += 1
    cal.data.update(); print('pano: %d vértices da calça trazidos para dentro da blusa' % _nf)
# ======== tira do corpo a pele escondida ========
_KEEP = float(OPC.get('pano_faixa', 0.07))
bm = bmesh.new(); bm.from_mesh(corpo.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
_ly = bm.verts.layers.float_vector['pele0']
_roupa = {idx['camisa'], idx['calca'], idx['cinto']}
import heapq as _hq
_d = {}; _h = []
for v in bm.verts:
    ms = {f.material_index for f in v.link_faces}
    if ms & _roupa and ms - _roupa: _d[v.index] = 0.0; _h.append((0.0, v.index))
_hq.heapify(_h)
while _h:
    dd, i = _hq.heappop(_h)
    if dd > _d.get(i, 1e9) or dd > _KEEP: continue
    v = bm.verts[i]
    for e in v.link_edges:
        w = e.other_vert(v)
        if not all(f.material_index in _roupa for f in w.link_faces) and w.index not in _d: continue
        nd = dd + e.calc_length()
        if nd < _d.get(w.index, 1e9): _d[w.index] = nd; _hq.heappush(_h, (nd, w.index))
_apaga = []
for f in bm.faces:
    if f.material_index not in _roupa: continue
    if all(_d.get(v.index, 1e9) <= _KEEP for v in f.verts):
        f.material_index = idx['meia'] if f.calc_center_median().z < 0.2 else idx['pele']   # faixa que fica: pele (ou meia, na canela)
    else: _apaga.append(f)
for v in bm.verts:                                                                        # a faixa volta para a pele de verdade
    if any(f.material_index in _roupa for f in v.link_faces) or v.index in _d: v.co = v[_ly]
bmesh.ops.delete(bm, geom=_apaga, context='FACES')
bm.to_mesh(corpo.data); bm.free(); corpo.data.update()
corpo.data.attributes.remove(corpo.data.attributes['pele0'])

# ======== acabamento: esqueleto, espessura na borda ========
for ob in (cam, cal):
    so = ob.modifiers.new('esp', 'SOLIDIFY'); so.thickness = 0.0025; so.offset = -1; so.use_rim_only = True
    _ativa(ob); bpy.ops.object.modifier_apply(modifier='esp')
    for p in ob.data.polygons: p.use_smooth = True
    am_ = ob.modifiers.new('esqueleto', 'ARMATURE'); am_.object = rig; ob.parent = rig
    PANOS.append(ob)
for o_ in _colisores:
    for m_ in [m_ for m_ in o_.modifiers if m_.type == 'COLLISION']: o_.modifiers.remove(m_)
bpy.data.objects.remove(_col, do_unlink=True)
print('pano: corpo ficou com %d vértices; total %.1f s' % (len(corpo.data.vertices), _time.time() - _t0))

if _os.environ.get('PANO_PREVIA'):                                                        # conferência rápida no Blender (sem exportar)
    _pv = _os.environ['PANO_PREVIA']
    w = bpy.data.worlds.new('mundo'); cena.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.82, 0.85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
    bpy.ops.object.light_add(type='SUN', location=(2, -2, 4)); bpy.context.active_object.data.energy = 3.0; bpy.context.active_object.data.angle = 0.1
    bpy.context.active_object.rotation_euler = (math.radians(50), 0, math.radians(40))
    cena.render.engine = 'CYCLES'; cena.cycles.samples = 12; cena.cycles.device = 'CPU'; cena.render.resolution_x = 520; cena.render.resolution_y = 900
    for nome_, loc_, rz_ in (('frente', (0.0, -4.2, 0.9), 0), ('tq', (2.84, -3.09, 0.9), 42.6), ('costas', (0.0, 4.2, 0.9), 180), ('lado', (4.2, 0.0, 0.9), 90)):
        bpy.ops.object.camera_add(location=loc_, rotation=(math.radians(90), 0, math.radians(rz_))); cam_ = bpy.context.active_object; cam_.data.lens = 70; cena.camera = cam_
        cena.render.filepath = _pv + '-' + nome_ + '.png'; bpy.ops.render.render(write_still=True)
    _os._exit(0)
