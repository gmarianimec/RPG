# ---------------- camadas de tronco (executado por um figurino: exec(open(.../camadas/tronco.py).read())) ----------------
# Peças de tronco como CAMADAS de pano por cima da camiseta-base (pano_camisa), em vez de pintura. Roda no namespace do
# extra.py, depois do figurino_comum.py (bpy, bmesh, rig, cena, corpo, cam, cal, CV, PV, M, OPC, Vector, Matrix, math,
# _pb, _caixa, ZOMBRO; _simula do roupa_pano.py), em pose de repouso, no quadro de 1,75 m (Z para cima, frente = -Y).
#   camada_pano  as faces da camiseta numa região, assentadas por fora dela (envelope: o amassado da camiseta fica por
#                baixo) e com espessura (casca de dentro no forro), com os mesmos pesos do esqueleto: acompanha a camiseta
#                na animação; a camiseta que fica coberta sai do modelo (não tem como furar a camada);
#   jaqueta      camada aberta na frente (reta até a quebra, em V até a gola), lapelas e gola com volume;
#   casaco       jaqueta + saia de pano costurada na barra até abaixo do joelho: aberta na frente, fenda atrás, corte em A
#                com godês (ou simulação curta), pesos da barra passando aos da calça da mesma perna (→ canela atrás);
#   acolchoada   gomos com volume (o pano infla entre as costuras), gola alta com forro, zíper;
#   peito        peito/costas de jardineira ou avental (camada recortada) + bolso por cima + alças de pano (alca_pano).
# Cada peça vira um objeto 'pano_<nome>' (o motor trata pano_* como roupa pronta: não passa pela camiseta/calça "retas"),
# entra em CAMADAS, e os vértices de fora entram em CV: acessórios postos depois (alças, botões, mochila) ficam por cima.
from mathutils.bvhtree import BVHTree as _BVt
from mathutils.interpolate import poly_3d_calc as _p3d
import heapq as _hqt
_GNt = [g.name for g in cam.vertex_groups]                                                # grupos do pano (índice = posição)
_GBRt = {i for i, n in enumerate(_GNt) if n.split('.')[0] in ('braco', 'antebraco', 'mao')}
_GIt = {n: i for i, n in enumerate(_GNt)}
CAMADAS = globals().get('CAMADAS', [])
_SUPt = []                                                                                 # casca de fora de cada camada (pontos, faces)
if 'tronco_id' not in cam.data.attributes:                                                # índice + 1 de cada vértice da camiseta (0 = vértice novo)
    _at = cam.data.attributes.new('tronco_id', 'INT', 'POINT'); _at.data.foreach_set('value', list(range(1, len(cam.data.vertices) + 1)))
_CAM0 = cam.data.copy(); _CAM0.name = '_camiseta_base'                                    # a camiseta inteira, antes de esconder partes
def _sst(a, b, x):
    t_ = max(0.0, min(1.0, (x - a)/(b - a))) if a != b else float(x >= b); return t_*t_*(3 - 2*t_)

def _dist_bm(bm, semente):
    """distância pela malha de cada vértice até os vértices em que semente(v) é verdadeira"""
    bm.verts.index_update(); d = [1e9]*len(bm.verts); h = []
    for v in bm.verts:
        if semente(v): d[v.index] = 0.0; h.append((0.0, v.index))
    _hqt.heapify(h); bm.verts.ensure_lookup_table()
    while h:
        dd, i = _hqt.heappop(h)
        if dd > d[i]: continue
        v = bm.verts[i]
        for e in v.link_edges:
            w = e.other_vert(v); nd = dd + e.calc_length()
            if nd < d[w.index]: d[w.index] = nd; _hqt.heappush(h, (nd, w.index))
    return d

def _bm_base(cortes_z=(), cortes_x=(), planos=()):
    """a camiseta-base (sem a faixa de 2,5 mm dobrada para dentro nas bordas), cortada pelos planos pedidos; planos =
       [(ponto, normal)] ou [(ponto, normal, filtro(c))] (o filtro escolhe as faces cortadas, p. ex. só as da frente)"""
    bm = bmesh.new(); bm.from_mesh(_CAM0); bm.verts.ensure_lookup_table()
    rim = {f for v in bm.verts if v.is_boundary for f in v.link_faces}
    bmesh.ops.delete(bm, geom=list(rim), context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    pl = [((0, 0, z_), (0, 0, 1), None) for z_ in cortes_z] + [((s_*x_, 0, 0), (1, 0, 0), None) for x_ in cortes_x for s_ in (1, -1)] + \
         [tuple(p_) + (None,)*(3 - len(p_)) for p_ in planos]
    for co_, no_, fi_ in pl:
        fs = bm.faces[:] if fi_ is None else [f for f in bm.faces if fi_(f.calc_center_median())]
        es = {e for f in fs for e in f.edges}; vs = {v for f in fs for v in f.verts}
        bmesh.ops.bisect_plane(bm, geom=list(vs) + list(es) + fs, plane_co=co_, plane_no=no_)
    if pl:                                                                                 # sem lasca de face junto ao corte (a normal dela torcia o afastamento)
        perto = [v for v in bm.verts if any(abs((v.co - Vector(co_)).dot(Vector(no_).normalized())) < 0.0015 for co_, no_, fi_ in pl)]
        bmesh.ops.dissolve_degenerate(bm, dist=0.0012, edges=list({e for v in perto for e in v.link_edges}))
    lp = bm.verts.layers.float_vector.new('_p0')                                           # posição na camiseta (para saber o que a camada cobre)
    for v in bm.verts: v[lp] = v.co
    li = bm.verts.layers.int.get('tronco_id')
    if li is not None:                                                                     # vértice criado no corte: sem origem
        for v in bm.verts:
            i_ = v[li] - 1
            if i_ < 0 or i_ >= len(_CAM0.vertices) or (_CAM0.vertices[i_].co - v.co).length > 1e-6: v[li] = 0
    bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); return bm

class _Pesos:
    """pesos do esqueleto em qualquer ponto: interpolados na face mais perto da camiseta-base (ou de outra malha com os mesmos
       grupos, só nas faces em que filtro(centro) é verdadeiro)"""
    def __init__(s, ob=None, filtro=None):
        if ob is None:
            bm = _bm_base(); dl = bm.verts.layers.deform.active
            s.P = [v.co.copy() for v in bm.verts]; s.F = [[v.index for v in f.verts] for f in bm.faces]
            s.W = [dict(v[dl].items()) for v in bm.verts]; bm.free()
        else:
            me = ob.data; ix = {g.index: _GIt.get(g.name) for g in ob.vertex_groups}           # grupos pelo nome
            s.P = [ob.matrix_world @ v.co for v in me.vertices]
            s.W = [{ix[g.group]: g.weight for g in v.groups if ix.get(g.group) is not None} for v in me.vertices]
            s.F = [list(p.vertices) for p in me.polygons if filtro is None or filtro(p.center)]
        s.bvh = _BVt.FromPolygons(s.P, s.F)
    def em(s, p):
        loc, nor, fi, d_ = s.bvh.find_nearest(p)
        vs = s.F[fi]; ws = _p3d([s.P[i] for i in vs], loc); out = {}
        for i, w in zip(vs, ws):
            for g, x in s.W[i].items(): out[g] = out.get(g, 0.0) + w*x
        return out, loc, nor
_PESt = _Pesos(); _BVH_CAMt = _PESt.bvh
_bmz = _bm_base(); _dlz = _bmz.verts.layers.deform.active
ZHt = min(v.co.z for v in _bmz.verts if sum(w for g, w in v[_dlz].items() if g in _GBRt) < 0.3)             # barra da camiseta (sem as mangas)
ZHt_max = max(v.co.z for v in _bmz.verts if v.is_boundary and v.co.z < 1.1 and sum(w for g, w in v[_dlz].items() if g in _GBRt) < 0.3)
_bmz.free()
_PESC = rig.matrix_world @ rig.data.bones['pescoco'].head_local                           # base do pescoço

def _poe_pesos(v, dl, pesos):
    dv = v[dl]
    for g in list(dv.keys()): del dv[g]
    pw = sorted(((w, g) for g, w in pesos.items() if w > 1e-4), reverse=True)[:4]      # o glTF leva 4 ossos por vértice
    s_ = sum(w for w, g in pw) or 1.0
    for w, g in pw: dv[g] = w/s_
def _mistura(*pares):
    """soma ponderada de dicionários de pesos: _mistura((0.3, pa), (0.7, pb))"""
    out = {}
    for k, p in pares:
        for g, w in p.items(): out[g] = out.get(g, 0.0) + k*w
    return out

def _recorta(regiao, chaves, cortes_z=(), cortes_x=(), planos=()):
    """faces da camiseta-base em que regiao(c, wa, dg, dm) dá uma chave (None = fora); wa = peso de braço, dg/dm = distância
       pela malha até a gola / barra da manga (mesma assinatura das regras do pinta_camisa)"""
    bm = _bm_base(cortes_z, cortes_x, planos); dl = bm.verts.layers.deform.active
    lwa, ldg, ldm = (bm.verts.layers.float.new(n_) for n_ in ('_wa', '_dg', '_dm'))
    wa = [sum(w for g, w in v[dl].items() if g in _GBRt) for v in bm.verts]
    dg = _dist_bm(bm, lambda v: v.is_boundary and v.co.z > 1.40 and abs(v.co.x) < 0.12)
    dm = _dist_bm(bm, lambda v: v.is_boundary and wa[v.index] > 0.5)
    for v in bm.verts: v[lwa] = wa[v.index]; v[ldg] = dg[v.index]; v[ldm] = dm[v.index]
    im = {k: i for i, k in enumerate(chaves)}; sai = []
    for f in bm.faces:
        vs = f.verts; k = regiao(f.calc_center_median(), sum(v[lwa] for v in vs)/len(vs), min(v[ldg] for v in vs), min(v[ldm] for v in vs))
        if k is None: sai.append(f)
        else: f.material_index = im[k]
    bmesh.ops.delete(bm, geom=sai, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); return bm

def _normal_area(v):
    n = sum((f.normal*f.calc_area() for f in v.link_faces), Vector()); return n.normalized() if n.length > 1e-14 else v.normal

def _alisa_bm(bm, vezes, fator=0.5, fixo=None, verts=None):
    """Taubin (tira o miúdo das dobras sem encolher); borda alisada só ao longo dela mesma"""
    vs = verts if verts is not None else bm.verts; viz = {}
    for v in vs:
        if fixo and fixo(v): continue
        viz[v] = [e.other_vert(v) for e in v.link_edges if e.is_boundary] if v.is_boundary else [e.other_vert(v) for e in v.link_edges]
        if len(viz[v]) < 2: del viz[v]
    for _ in range(vezes):
        for f_ in (fator, -fator*1.03):
            nv = {v: v.co + (sum((n.co for n in ns), Vector())/len(ns) - v.co)*f_ for v, ns in viz.items()}
            for v, p in nv.items(): v.co = p

def _empurra(bm, minimo, bvh=None, verts=None, alcance=0.08):
    """nenhum vértice fica a menos de 'minimo' por fora da superfície de baixo (padrão: a camiseta-base)"""
    bvh = bvh or _BVH_CAMt; n_ = 0
    for v in (verts if verts is not None else bm.verts):
        loc, nor, i_, d_ = bvh.find_nearest(v.co, alcance)
        if loc is None: continue
        s_ = (v.co - loc).dot(nor)
        if s_ < minimo: v.co += nor*(minimo - s_); n_ += 1
    return n_

def _envolve(bm, folga, infla=None, alcance=0.015):
    """envelope: de fora para dentro (raio contra a normal da cópia alisada) acha a superfície de FORA da camiseta e põe o
       vértice a 'folga' dela — o amassado e as dobras que entram (sovaco, peito) ficam por baixo, sem passar para a camada"""
    bm.normal_update(); lwa, ldg, ldm = (bm.verts.layers.float[n_] for n_ in ('_wa', '_dg', '_dm')); novo = []
    for v in bm.verts:
        n = _normal_area(v); a = folga(v.co, v[lwa], v[ldg], v[ldm]) if callable(folga) else folga
        if infla: a += infla(v.co, v[lwa], v[ldg], v[ldm], n)
        h = _BVH_CAMt.ray_cast(v.co + n*alcance, -n, alcance*2.5)
        novo.append(h[0] + n*a if h[0] is not None and h[1].dot(n) > 0.3 else v.co + n*a)
    for v, p in zip(bm.verts, novo): v.co = p

def _desamassa(bm, limite=0.55, aneis=2, vezes=12):
    """onde a superfície dobra sobre si (face vizinha com normal virada), alisa a região em volta até assentar"""
    bm.normal_update(); ruins = set()
    for f in bm.faces:
        for e in f.edges:
            for g in e.link_faces:
                if g is not f and f.normal.dot(g.normal) < limite: ruins.update(f.verts); ruins.update(g.verts)
    bvh = _BVt.FromBMesh(bm); bm.faces.ensure_lookup_table()                               # dentro de uma prega: o raio para fora bate
    for v in bm.verts:                                                                     # no próprio pano logo adiante
        n = _normal_area(v); h = bvh.ray_cast(v.co + n*0.0008, n, 0.015)
        if h[0] is not None and v not in bm.faces[h[2]].verts: ruins.add(v)
    for _ in range(aneis): ruins |= {e.other_vert(v) for v in list(ruins) for e in v.link_edges}
    if ruins:                                                                              # membrana: média dos vizinhos com a volta presa (a dobra
        rv = [v for v in ruins if not v.is_boundary]                                        # que volta sobre si não sai com Taubin)
        viz = {v: [e.other_vert(v) for e in v.link_edges] for v in rv}
        for _ in range(vezes*3):
            nv = {v: sum((n.co for n in ns), Vector())/len(ns) for v, ns in viz.items()}
            for v, p in nv.items(): v.co = p
    return len(ruins)

def _pende(bm, z0=1.28, afina=0.04, NA=48, ate=None):
    """das omoplatas para baixo o pano de cima pende nas costas e nos lados: em cada direção em volta do tronco o raio não
       diminui mais que 'afina' m a cada 10 cm de queda (enche o vão debaixo do bufo da camiseta na lombar); a frente fica como
       está (abertura, lapela e peito)"""
    lwa = bm.verts.layers.float['_wa']; tr = [v for v in bm.verts if v[lwa] < 0.3 and v.co.z < z0 + 0.04 and (ate is None or v.co.z > ate)]
    if not tr: return 0
    yc = sum(v.co.y for v in tr)/len(tr); k_ = afina/0.10; por = [[] for _ in range(NA)]
    tr = [v for v in tr if v.co.y > yc - 0.02]
    for v in tr: por[int(((math.atan2(v.co.y - yc, v.co.x)/(2*math.pi)) % 1.0)*NA) % NA].append(v)
    n_ = 0
    for lst in por:
        lst.sort(key=lambda v: -v.co.z); M_ = None                                         # M_ = maior (r + k z) visto acima
        for v in lst:
            r_ = math.hypot(v.co.x, v.co.y - yc)
            if M_ is not None and v.co.z < z0 and r_ > 1e-6:
                alvo = M_ - k_*v.co.z
                if r_ < alvo: f_ = alvo/r_; v.co.x *= f_; v.co.y = yc + (v.co.y - yc)*f_; r_ = alvo; n_ += 1
            M_ = r_ + k_*v.co.z if M_ is None else max(M_, r_ + k_*v.co.z)
    return n_

def _bvh_pele():
    """a pele que sobrou sob a roupa (faixas do pescoço, do punho e da cintura), sem as mãos (encostam no quadril)"""
    me_ = corpo.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); gm = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('mao', 'dedos')}
    P = [corpo.matrix_world @ v.co for v in me_.vertices]; mao = [sum(g.weight for g in v.groups if g.group in gm) > 0.5 for v in corpo.data.vertices]
    F = [list(p.vertices) for p in me_.polygons if not any(mao[i] for i in p.vertices)]
    corpo.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear(); return _BVt.FromPolygons(P, F)

def _assenta(bm, folga, esp, infla=None, alisa=4, antes=8, minimo=None, pende=None, liso=0, margem=0.03):
    """alisa a cópia (o pano de cima é mais grosso: sem o miúdo das dobras nem o amassado do sovaco), assenta por fora da
       camiseta (envelope) e garante a folga mínima (casca de dentro a 1,5 mm da camiseta) perto da borda da camada — por
       dentro dela a camiseta some (_esconde): lá o pano só precisa ficar liso ('liso' passadas) e por fora da pele que sobrou"""
    lwa = bm.verts.layers.float['_wa']
    _alisa_bm(bm, antes); _alisa_bm(bm, 8, fixo=lambda v: not (0.1 < v[lwa] < 0.85 and v.co.z > 1.15))
    _envolve(bm, folga); _desamassa(bm, aneis=3 if infla else 2, vezes=20 if infla else 12)
    if pende: _pende(bm, *pende); _alisa_bm(bm, 3)
    mn = minimo if minimo is not None else esp + 0.0015
    perto = None
    if liso:
        db = _dist_bm(bm, lambda v: v.is_boundary); bm.verts.ensure_lookup_table()
        perto = [v for v in bm.verts if db[v.index] < margem + 0.02]; dentro = [v for v in bm.verts if db[v.index] >= margem + 0.01]
    for _ in range(2): _alisa_bm(bm, alisa); _empurra_raio(bm, mn, verts=perto)
    if liso:
        _alisa_bm(bm, liso, 0.5, verts=dentro); _desamassa(bm, aneis=2, vezes=8)
        _empurra_raio(bm, mn, verts=perto); _empurra(bm, esp + 0.003, _bvh_pele(), alcance=0.05)
    if infla:                                                                              # gomos: incha depois de assentar (o desamassa
        lwa, ldg, ldm = (bm.verts.layers.float[n_] for n_ in ('_wa', '_dg', '_dm'))         # achataria o vinco das costuras)
        bm.normal_update(); bm.verts.index_update(); N_ = [_normal_area(v) for v in bm.verts]
        viz = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
        for _ in range(8): N_ = [(N_[i] + sum((N_[j] for j in viz[i]), Vector())).normalized() for i in range(len(N_))]   # normal alisada: inchar
        d_ = [N_[v.index]*infla(v.co, v[lwa], v[ldg], v[ldm], N_[v.index]) for v in bm.verts]                 # pela normal crua cruzava o pano
        for v, x in zip(bm.verts, d_): v.co += x
    elif not liso: _desamassa(bm, aneis=1, vezes=4)
    _empurra(bm, mn*0.5, verts=perto)                                                      # só o que ficou muito para dentro

def _empurra_raio(bm, minimo, alcance=0.015, verts=None):
    """folga mínima medida ao longo da normal da própria camada (raio de fora para dentro até a camiseta): no amassado a
       normal da camiseta aponta para todo lado e empurrar por ela refazia o amassado na camada"""
    bm.normal_update(); n_ = 0
    for v in (verts if verts is not None else bm.verts):
        n = _normal_area(v); h = _BVH_CAMt.ray_cast(v.co + n*alcance, -n, alcance*3)
        if h[0] is None or h[1].dot(n) <= 0.2: continue
        d_ = (v.co - h[0]).dot(n)
        if d_ < minimo: v.co = v.co + n*(minimo - d_); n_ += 1
    return n_

def _bvh_sup(com_camiseta=True):
    """superfície de cima de tudo: camiseta-base + casca de fora das camadas já feitas"""
    P, F = [], []
    if com_camiseta: P += _PESt.P; F += [list(f) for f in _PESt.F]
    for P_, F_ in _SUPt: b = len(P); P += P_; F += [[b + i for i in f] for f in F_]
    return _BVt.FromPolygons(P, F)

def _esconde(cobertos):
    """apaga da camiseta as faces em que todos os vértices estão cobertos (ids de origem da camiseta)"""
    bmc = bmesh.new(); bmc.from_mesh(cam.data); li = bmc.verts.layers.int['tronco_id']
    sai = [f for f in bmc.faces if all(v[li] in cobertos for v in f.verts)]
    bmesh.ops.delete(bmc, geom=sai, context='FACES'); bmesh.ops.delete(bmc, geom=[v for v in bmc.verts if not v.link_faces], context='VERTS')
    bmc.to_mesh(cam.data); bmc.free(); cam.data.update(); return len(sai)

def _limpa_camadas(bm):
    for n_ in ('_wa', '_dg', '_dm', '_hem'):
        if n_ in bm.verts.layers.float: bm.verts.layers.float.remove(bm.verts.layers.float[n_])
    if 'tronco_id' in bm.verts.layers.int: bm.verts.layers.int.remove(bm.verts.layers.int['tronco_id'])
    if '_p0' in bm.verts.layers.float_vector: bm.verts.layers.float_vector.remove(bm.verts.layers.float_vector['_p0'])

def _junta_bm(bm, *outros):
    """acrescenta ao bm a geometria (com pesos e materiais) de outros bmesh"""
    for o_ in outros:
        me_ = bpy.data.meshes.new('_t'); o_.to_mesh(me_); o_.free(); bm.from_mesh(me_); bpy.data.meshes.remove(me_)

def _casca(bm, esp, i_forro=None, faces=None):
    """espessura para dentro (contra a normal média das faces de cada vértice, sem o fator de canto do solidify, que dava
       espetos em face estreita), com a borda fechada; a casca de dentro vai para o material i_forro"""
    bm.normal_update(); fs = list(faces if faces is not None else bm.faces); fset = set(fs); novo = {}
    for v in {v for f in fs for v in f.verts}:
        n = sum((f.normal*max(f.calc_area(), 1e-10) for f in v.link_faces if f in fset), Vector())
        n = n.normalized() if n.length > 1e-12 else v.normal
        novo[v] = bm.verts.new(v.co - n*esp, v)
    for f in fs:
        g = bm.faces.new([novo[v] for v in reversed(f.verts)], f)
        if i_forro is not None: g.material_index = i_forro
    for e in {e for f in fs for e in f.edges}:
        lf = [f for f in e.link_faces if f in fset]
        if len(lf) != 1: continue
        l = next(l for l in lf[0].loops if l.edge == e); a_, b_ = l.vert, l.link_loop_next.vert
        bm.faces.new((b_, a_, novo[a_], novo[b_]), lf[0])
    bm.normal_update()

def _finaliza(nome, bm, mats, esp, forro=None, esconde=True, margem=0.03, extras=(), cobre=()):
    """casca + espessura, objeto 'pano_<nome>' com os grupos da camiseta e o esqueleto; esconde a camiseta coberta"""
    bm.normal_update(); bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    sup = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); nsup = len(sup[0])
    cobertos = set()
    li = bm.verts.layers.int.get('tronco_id')
    if esconde and li is not None:
        db = _dist_bm(bm, lambda v: v.is_boundary); cobertos = {v[li] for v in bm.verts if v[li] > 0 and db[v.index] > margem} | set(cobre)
        lp = bm.verts.layers.float_vector.get('_p0')
        if lp is not None:                                                                 # vértice da camiseta que sumiu na cópia (junto a um corte):
            from mathutils.kdtree import KDTree as _KDt                                    # coberto se a camada passa a menos de 6 mm de onde ele estava
            dentro = [v for v in bm.verts if db[v.index] > margem]; kd = _KDt(len(dentro))
            for k, v in enumerate(dentro): kd.insert(v[lp], k)
            kd.balance()
            for i, v in enumerate(_CAM0.vertices):
                if i + 1 not in cobertos:
                    co_, j_, d_ = kd.find(v.co)
                    if j_ is not None and d_ < 0.006: cobertos.add(i + 1)
    mats = list(mats); i_forro = None
    if forro is not None: mats.append(forro); i_forro = len(mats) - 1
    _limpa_camadas(bm)
    if esp > 0: _casca(bm, esp, i_forro)
    for e_ in extras: _limpa_camadas(e_); sup[0].extend(v.co.copy() for v in e_.verts)   # lapela, gola: acessórios vão por cima
    _junta_bm(bm, *extras)
    me = bpy.data.meshes.new('pano_' + nome); bm.to_mesh(me); bm.free()
    for m_ in mats: me.materials.append(m_)
    for a_ in [a_.name for a_ in me.attributes if a_.name.startswith('_')]: me.attributes.remove(me.attributes[a_])   # o _ao da camiseta não vale aqui
    ob = bpy.data.objects.new('pano_' + nome, me); cena.collection.objects.link(ob)
    for n_ in _GNt: ob.vertex_groups.new(name=n_)
    for p in me.polygons: p.use_smooth = True
    am_ = ob.modifiers.new('esqueleto', 'ARMATURE'); am_.object = rig; ob.parent = rig
    CAMADAS.append(ob); _SUPt.append((sup[0][:nsup], sup[1])); CV.extend(sup[0])
    n_esc = _esconde(cobertos) if cobertos else 0
    print('camada %s: %d vértices, %d faces da camiseta escondidas' % (ob.name, len(me.vertices), n_esc))
    return ob

def camiseta_cor(mat_):
    """a camiseta-base inteira num material (o que era 'camisa' passa a vestir a camada de cima)"""
    if mat_.name not in [m_.name for m_ in cam.data.materials]: cam.data.materials.append(mat_)
    i_ = [m_.name for m_ in cam.data.materials].index(mat_.name)
    for p in cam.data.polygons: p.material_index = i_

def camada_pano(nome, regiao, mats, folga=0.006, esp=0.004, forro=None, infla=None, alisa=4, cortes_z=(), cortes_x=(), planos=(),
                esconde=True, margem=0.03, minimo=None):
    """camada genérica: regiao(c, wa, dg, dm) -> chave de mats (None = fora da camada); folga (m) da camiseta até a casca de
       fora, esp = espessura (para dentro), forro = material da casca de dentro, infla(c, wa, dg, dm, n) = afastamento a mais"""
    chaves = list(mats); bm = _recorta(regiao, chaves, cortes_z, cortes_x, planos)
    _assenta(bm, folga, esp, infla, alisa, minimo=minimo)
    return _finaliza(nome, bm, [mats[k] for k in chaves], esp, forro, esconde, margem)

# ======== gola: tira em volta do decote da camada (deitada = pé + folha virada; alta = só o pé) ========
def _decote(bm, fechada):
    """vértices da borda da gola (dg ≈ 0), em ordem em volta do pescoço a partir da frente esquerda (+x)"""
    ldg = bm.verts.layers.float['_dg']; yc = _PESC.y
    vs = [v for v in bm.verts if v.is_boundary and v[ldg] < 0.004 and v.co.z > 1.36]
    ang = lambda v: math.atan2(v.co.x, -(v.co.y - yc)) % (2*math.pi)
    vs.sort(key=ang); pts = [v.co.copy() for v in vs]
    if not pts: return []
    # reamostra a cada 1 cm (comprimento de arco) e alisa
    L = [0.0]
    for a_, b_ in zip(pts, pts[1:]): L.append(L[-1] + (b_ - a_).length)
    n_ = max(8, int(L[-1]/0.01)); out = []
    for k in range(n_ + 1):
        s_ = L[-1]*k/n_; i_ = max(0, min(len(L) - 2, next((i for i in range(len(L) - 1) if L[i + 1] >= s_), len(L) - 2)))
        t_ = (s_ - L[i_])/max(1e-9, L[i_ + 1] - L[i_]); out.append(pts[i_].lerp(pts[i_ + 1], t_))
    for _ in range(3):
        out = [out[0]] + [(out[i - 1] + out[i]*2 + out[i + 1])/4 for i in range(1, len(out) - 1)] + [out[-1]] if not fechada else \
              [(out[i - 1] + out[i]*2 + out[(i + 1) % len(out)])/4 for i in range(len(out))]
    return out

def _gola(decote, tipo, mi, alt=0.035, cai=0.035, esp=0.004, mi_forro=None, fechada=False, bvh_sup=None, pontas=0.2, abre=0.0):
    """gola com volume a partir do decote: perfil varrido em volta do pescoço; pesos do ponto do decote; abre (alta): quanto a
       boca da gola se afasta do pescoço (m), mais na frente aberta (o forro aparece por dentro)"""
    bm = bmesh.new(); dl = bm.verts.layers.deform.verify(); yc = _PESC.y; n_ = len(decote)
    bvc = _BVt.FromObject(corpo, bpy.context.evaluated_depsgraph_get())
    linhas = []
    for i, p in enumerate(decote):
        r = Vector((p.x, p.y - yc, 0.0)).normalized(); u = Vector((0, 0, 1))
        k_ = 1.0 if fechada else _sst(0.0, 1.0, min(i, n_ - 1 - i)/max(1.0, (n_ - 1)*pontas))   # nas pontas da frente o pé baixa
        a_ = alt*(0.15 + 0.85*k_); c_ = cai*(1.0 + 0.6*(1 - k_)); ab = 0.35 + 0.25*k_      # e a folha deita sobre a lapela
        if tipo == 'deitada':
            perfil = [p - r*0.003 - u*0.008, p + u*a_*0.5 + r*0.0015, p + u*a_ + r*0.003, p + u*(a_ + 0.003) + r*0.009,
                      p + u*(a_ - c_*0.45) + r*(0.011 + c_*ab*0.6), p + u*(a_ - c_) + r*(0.012 + c_*ab)]
        elif abre:
            ab_ = abre*(1.0 + 0.8*(1 - k_))                                                 # alta aberta: a boca se afasta, mais nas pontas
            perfil = [p - r*0.002 - u*0.008, p + u*a_*0.5 + r*(0.001 + ab_*0.35), p + u*a_*0.85 + r*(ab_*0.8), p + u*a_ + r*ab_]
        else:
            perfil = [p - r*0.002 - u*0.008, p + u*a_*0.5 + r*0.001, p + u*a_ - r*0.002]
        pes, _l, _n = _PESt.em(p); linha = []
        for q in perfil:
            loc, nor, _i, d_ = bvc.find_nearest(q, 0.03)                                  # longe da pele do pescoço
            if loc is not None and (q - loc).dot(nor) < esp + 0.004: q = q + nor*(esp + 0.004 - (q - loc).dot(nor))
            v = bm.verts.new(q); _poe_pesos(v, dl, pes); linha.append(v)
        linhas.append(linha)
    pares = list(zip(linhas, linhas[1:])) + ([(linhas[-1], linhas[0])] if fechada else [])
    pe_ = []
    for a_, b_ in pares:
        for j in range(len(a_) - 1):
            f = bm.faces.new((a_[j], a_[j + 1], b_[j + 1], b_[j])); f.material_index = mi
            if j == 0: pe_.append(f)
    bm.normal_update()
    if sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y - yc, 0.0))) for f in pe_) < 0:   # o pé com a normal para fora
        for f in bm.faces: f.normal_flip()
    if tipo == 'deitada' and bvh_sup is not None:                                          # a folha assenta por cima do ombro da camada
        for v in bm.verts:
            loc, nor, _i, d_ = bvh_sup.find_nearest(v.co, 0.03)
            if loc is not None and (v.co - loc).dot(nor) < esp + 0.002 and v.co.z < max(q.z for q in decote) + 0.005: v.co += nor*(esp + 0.002 - (v.co - loc).dot(nor))
    bm.normal_update(); _casca(bm, esp, mi_forro); return bm

# ======== lapelas: aba dobrada sobre a frente da jaqueta, da quebra até o entalhe da gola ========
def _lapelas(bvh_j, roll, quebra, entalhe, z_topo, larg, mi, esp=0.0035, lift=0.0015, nz=16, nu=6):
    bm = bmesh.new(); dl = bm.verts.layers.deform.verify()
    def larg_em(z):
        if z <= entalhe: return larg*((z - quebra)/max(1e-6, entalhe - quebra))**0.85
        return larg*(1 - 0.72*(z - entalhe)/max(1e-6, z_topo - entalhe))
    for s in (1, -1):
        grade = []
        for k in range(nz + 1):
            z = quebra + (z_topo - quebra)*k/nz; w = max(0.0015, larg_em(z)); linha = []
            for j in range(-1, nu + 1):
                x = roll(z) + 0.002 + max(0, j)/nu*w; h = (None,)
                for _ in range(8):
                    h = bvh_j.ray_cast(Vector((s*x, -0.6, z)), Vector((0, 1, 0)), 1.0)
                    if h[0] is not None and h[0].y < 0 and h[1].y < -0.2: break
                    h = (None,); x += 0.003
                if h[0] is None: linha.append(None); continue
                q = h[0] + h[1]*(lift + esp)
                if j < 0: q = Vector((s*(roll(z) - 0.0015), h[0].y + 0.0025, z))          # dobra: abraça a borda da frente
                pes, _l, _n = _PESt.em(h[0]); v = bm.verts.new(q); _poe_pesos(v, dl, pes); linha.append(v)
            grade.append(linha)
        fs = []
        for k in range(nz):
            for j in range(nu + 1):
                q4 = (grade[k][j], grade[k][j + 1], grade[k + 1][j + 1], grade[k + 1][j])
                if None in q4: continue
                f = bm.faces.new(q4); f.material_index = mi; fs.append(f)
        bm.normal_update()
        if sum(f.normal.y for f in fs) > 0:                                                # normal para a frente
            for f in fs: f.normal_flip()
    bm.normal_update(); _casca(bm, esp); return bm

def _abertura(abre, quebra, abre_topo, z_topo=1.46):
    """meia largura da abertura da frente: reta até a quebra, abrindo em V até a gola; planos de corte"""
    k = (abre_topo - abre)/max(1e-6, z_topo - quebra)
    roll = lambda z: abre + k*max(0.0, z - quebra)
    frente = lambda c: c.y < 0.0
    planos = [((s*abre, 0, quebra), (z_topo - quebra, 0, -s*(abre_topo - abre)), frente) for s in (1, -1)] + \
             [((s*abre, 0, 0), (1, 0, 0), frente) for s in (1, -1)]
    return roll, planos

_EIXO = {l_: [(rig.matrix_world @ rig.data.bones[o_ + '.' + l_].head_local, rig.matrix_world @ rig.data.bones[o_ + '.' + l_].tail_local)
             for o_ in ('braco', 'antebraco')] for l_ in 'LR'}
def _junto_ao_braco(c, wa):
    """0..1: quanto o ponto está onde manga e tronco se encostam (sovaco, lado do tronco sob o braço, lado de dentro da manga)"""
    l_ = 'L' if c.x > 0 else 'R'; sx = 1 if c.x > 0 else -1
    if c.z > ZOMBRO - 0.03: return 0.0
    melhor = None
    for a_, b_ in _EIXO[l_]:
        ab = b_ - a_; t_ = max(0.0, min(1.0, (c - a_).dot(ab)/max(1e-9, ab.dot(ab)))); q = a_ + ab*t_
        if melhor is None or (c - q).length < (c - melhor).length: melhor = q
    if wa > 0.5: return _sst(0.0, 0.025, (melhor.x - c.x)*sx)                               # manga: lado de dentro
    if wa < 0.15: return _sst(0.10, 0.14, abs(c.x))*_sst(ZOMBRO - 0.03, ZOMBRO - 0.08, c.z)   # tronco: lado sob o braço
    return 1.0                                                                             # sovaco

def _jaqueta_bm(mats, regiao, folga, esp, abre, quebra, abre_topo, barra, fechada, alisa, infla=None, cortes_z=(), cortes_x=(), pende=None, antes=8,
                liso=0, margem=0.03, folga_braco=1.0):
    roll, planos = _abertura(abre, quebra, abre_topo)
    chaves = list(mats)
    def reg(c, wa, dg, dm):
        if wa < 0.35:
            if barra is not None and c.z < barra: return None
            if not fechada and c.y < -0.02 and abs(c.x) < roll(c.z): return None
        return regiao(c, wa, dg, dm) if regiao else chaves[0]
    cz = tuple(cortes_z) + ((barra,) if barra is not None else ())
    bm = _recorta(reg, chaves, cz, tuple(cortes_x), () if fechada else planos)
    if barra is not None:
        lh = bm.verts.layers.float.new('_hem'); lwa = bm.verts.layers.float['_wa']
        for v in bm.verts: v[lh] = 1.0 if v.is_boundary and abs(v.co.z - barra) < 3e-4 and v[lwa] < 0.35 else 0.0
    f_ = folga if folga_braco >= 1.0 else (lambda c, wa, dg, dm: folga*(1 - (1 - folga_braco)*_junto_ao_braco(c, wa)))
    _assenta(bm, f_, esp, infla, alisa, antes, pende=pende, liso=liso, margem=margem)
    return bm, roll

def _borda_mat(bm, mi, larg, filtro):
    """faces a menos de 'larg' (pela malha) das bordas em que filtro(v) é verdadeiro vão para o material mi (filete)"""
    d = _dist_bm(bm, lambda v: v.is_boundary and filtro(v))
    for f in bm.faces:
        if max(d[v.index] for v in f.verts) < larg: f.material_index = mi

def jaqueta(nome='jaqueta', mats=None, regiao=None, folga=0.007, esp=0.004, forro=None, abre=0.055, quebra=1.15, abre_topo=0.085,
            lapela=0.05, entalhe=1.34, mat_lapela=None, gola='deitada', gola_alt=0.035, gola_cai=0.035, gola_esp=None, mat_gola=None,
            barra=None, fechada=False, alisa=4, mat_borda=None, borda=0.01, margem=0.03, infla=None, cortes_z=(), saia=None, pende=(1.28, 0.02),
            liso=10, folga_braco=0.25, cortes_x=()):
    """jaqueta como camada: mats = {chave: material} (a 1ª é o pano da jaqueta), regiao(c, wa, dg, dm) -> chave (punho, remendo…);
       abertura da frente com meia largura 'abre' até a 'quebra' (z) e 'abre_topo' na gola; lapela = largura da lapela no entalhe
       (0 = sem); gola = 'deitada' | 'alta' | None; barra = z do corte da barra (None = a barra da camiseta); fechada = sem abertura;
       mat_borda: filete de 'borda' m nas bordas da frente; saia = dicionário de parâmetros de _saia_casaco (casaco longo);
       pende = (z, afina): do peito para baixo o pano cai (afina m a cada 10 cm, no máximo), None = segue a camiseta;
       folga_braco: fração da folga onde manga e tronco se encostam (menos pano entre o braço e o corpo: o braço balança sem
       a manga entrar no tronco); liso = passadas de alisamento por dentro da borda (onde a camiseta some); cortes_x = divisas
       retas em x (±) para as regiões de cor (vista, zíper)"""
    mats = mats or {'jaqueta': M['camisa']}; chaves = list(mats); mats_l = [mats[k] for k in chaves]
    extra_m = [m_ for m_ in (mat_lapela, mat_gola, mat_borda) if m_ is not None and m_ not in mats_l]
    mats_l += extra_m; ix = lambda m_, d_: mats_l.index(m_) if m_ is not None else d_
    if saia is not None and barra is None: barra = ZHt_max + 0.01                         # casaco: barra reta, onde a saia é costurada
    bm, roll = _jaqueta_bm(mats, regiao, folga, esp, abre, quebra, abre_topo, barra, fechada, alisa, infla, cortes_z, cortes_x, pende, 8, liso, margem, folga_braco)
    if mat_borda is not None and not fechada:
        ldg = bm.verts.layers.float['_dg']; lwa = bm.verts.layers.float['_wa']
        _borda_mat(bm, ix(mat_borda, 0), borda, lambda v: v[lwa] < 0.35 and v.co.y < -0.02 and v[ldg] > 0.004 and v.co.z > (barra or 0) + 0.004)
    decote = _decote(bm, fechada) if gola else []
    cobre = ()
    if saia is not None:
        _saia_casaco(bm, barra, abre, mats_l, **saia)
        cobre = [v.index + 1 for v in _CAM0.vertices if v.co.z < barra + 0.005 and sum(g.weight for g in v.groups if g.group in _GBRt) < 0.35
                 and not (v.co.y < -0.02 and abs(v.co.x) < abre + 0.035)]                     # a barra da camiseta fica sob a saia
    bvh_j = _BVt.FromBMesh(bm); extras = []
    if lapela and not fechada: extras.append(_lapelas(bvh_j, roll, quebra, entalhe, max(entalhe + 0.03, min(q.z for q in decote) - 0.004) if decote else entalhe + 0.03,
                                                       lapela, ix(mat_lapela, 0)))
    if gola and decote: extras.append(_gola(decote, gola, ix(mat_gola or mat_lapela, 0), gola_alt, gola_cai, gola_esp or esp, len(mats_l) if forro is not None else None, fechada, bvh_j))
    return _finaliza(nome, bm, mats_l, esp, forro, True, margem, extras, cobre)

# ======== mãos posadas: onde o pano tem de ceder ========
def _punho_eu(nome, flexao, atraso):
    """giro local da mão (graus, euler XYZ) como o punho() do humano_blender.py"""
    B3 = rig.data.bones[nome].matrix_local.to_3x3(); R = Matrix.Rotation(math.radians(atraso), 3, 'X') @ Matrix.Rotation(math.radians(flexao), 3, 'Y')
    return tuple(math.degrees(a) for a in (B3.inverted() @ R @ B3).to_euler('XYZ'))

def poses_bracos(balanco=0.0):
    """poses dos braços do 'parado' como o humano_blender.py anima (ABRE trocado pelo humano_makehuman.py), com o punho nos dois
       extremos — para _maos_posadas. balanco (graus): cada pose também com o braço esse tanto mais para dentro, à frente e
       atrás (a pelve balança e o pano dela e das pernas mexe uns 2 cm em relação à mão)"""
    out = []
    for f_ in (10.0, 14.0):
        for dz_, dx_ in ((0, 0),) + (((balanco, 0), (0, balanco), (0, -balanco)) if balanco else ()):
            out.append({'braco.L': (dx_, 0, -3.5 + dz_), 'braco.R': (dx_, 0, 3.5 - dz_), 'antebraco.L': (-8, 0, 0), 'antebraco.R': (-8, 0, 0),
                        'mao.L': _punho_eu('mao.L', f_, 2.0), 'mao.R': _punho_eu('mao.R', -f_, -2.0)})
    return out

def _maos_posadas(poses=(), ossos=('mao',), minimo=0.5):
    """pontos da pele dos 'ossos' de cada lado (peso > minimo) na pose de repouso e em cada pose pedida — {osso: (rx, ry, rz)}
       em graus, euler XYZ local, como o humano_blender.py anima; cada ponto segue o osso de maior peso dele. A pose do
       esqueleto volta ao repouso no fim. Devolve [(ponto, lado)] no mundo"""
    gi = {g.index: g.name for g in corpo.vertex_groups}; out = []; Mw = rig.matrix_world; Mi = Mw.inverted()
    por = {}
    for v in corpo.data.vertices:
        ws = [(g.weight, gi.get(g.group, '')) for g in v.groups if gi.get(g.group, '').split('.')[0] in ossos]
        if sum(w for w, n in ws) > minimo: por.setdefault(max(ws)[1], []).append(corpo.matrix_world @ v.co)
    pbs = rig.pose.bones; guarda = {pb.name: (pb.rotation_mode, pb.rotation_euler.copy(), pb.rotation_quaternion.copy()) for pb in pbs}; dmax = 0.0
    for pose in [{}] + list(poses):
        for n_, r_ in pose.items():
            pb = pbs[n_]; pb.rotation_mode = 'XYZ'; pb.rotation_euler = [math.radians(x) for x in r_]
        bpy.context.view_layer.update()
        for n_, ps_ in por.items():
            D = Mw @ pbs[n_].matrix @ rig.data.bones[n_].matrix_local.inverted() @ Mi; out += [(D @ p, n_.split('.')[-1]) for p in ps_]
            dmax = max([dmax] + [(D @ p - p).length for p in ps_])
        for n_ in pose:
            pb = pbs[n_]; m_, e_, q_ = guarda[n_]; pb.rotation_euler = e_; pb.rotation_quaternion = q_; pb.rotation_mode = m_
        bpy.context.view_layer.update()
    print('mãos posadas: %d pontos em %d poses + repouso, até %.1f cm do repouso' % (sum(map(len, por.values())), len(poses), 100*dmax))
    return out

def _cede(verts, pontos, folga, centro, passos=5, espalha=3):
    """os vértices a menos de 'folga' m dos pontos (mãos posadas) vão para dentro, na direção do eixo vertical por centro = (x, y),
       com a cova espalhada pelas arestas em volta (pano que cede, não amassado). Devolve o maior afundamento (m)"""
    from mathutils.kdtree import KDTree as _KDt
    kd = _KDt(len(pontos))
    for i, p in enumerate(pontos): kd.insert(p, i)
    kd.balance(); vs = list(verts); vset = set(vs); viz = {v: [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in vset] for v in vs}
    total = {}
    for _ in range(passos):
        dl = {}
        for v in vs:
            co, i, d = kd.find(v.co)
            if d < folga: dl[v] = folga - d
        if not dl: break
        for _ in range(espalha):                                                             # a cova se espalha pelas arestas e fica lisa
            dl = {v: max(dl.get(v, 0.0), 0.7*sum(dl.get(w, 0.0) for w in viz[v])/max(1, len(viz[v]))) for v in vs if v in dl or any(w in dl for w in viz[v])}
        for v, x in dl.items():
            r_ = Vector((v.co.x - centro[0], v.co.y - centro[1], 0))
            if r_.length > 1e-6: v.co -= r_.normalized()*x; total[v] = total.get(v, 0.0) + x
    return max(total.values()) if total else 0.0

# ======== casaco longo: saia de pano costurada na barra da jaqueta ========
def _envelope(z, cy, NB=72, extra=()):
    """raio por direção (em volta de (0, cy)) do que está por baixo na altura z: calça e botas, sem reentrância entre as pernas"""
    ra = [0.0]*NB
    for p in list(PV) + list(extra):
        if abs(p.z - z) < 0.016 and abs(p.x) < 0.26:
            i_ = int(((math.atan2(p.y - cy, p.x)/(2*math.pi)) % 1.0)*NB) % NB; ra[i_] = max(ra[i_], math.hypot(p.x, p.y - cy))
    med = max(ra) if any(ra) else 0.17
    ra = [r if r > 0 else med*0.6 for r in ra]
    for _ in range(6): ra = [max(ra[i], (ra[i - 1] + ra[(i + 1) % NB])/2) for i in range(NB)]
    return lambda ang: ra[int(((ang/(2*math.pi)) % 1.0)*NB) % NB]

def _saia_casaco(bm, barra, abre, mats_l, ate=None, fenda=0.30, folga=0.016, roda=0.04, abre_baixo=0.03, linha=0.016, simula=False,
                 quadros=15, massa=0.8, tensao=60.0, dobra=5.0, canela=0.5, cola=0.05, mat_borda=None, borda=1, pregas=0.022, onda=0.11,
                 fecha_costura=False, maos=None):
    """saia pendurada nos vértices da barra (cortada em z = barra): colunas descem até 'ate' (padrão: 12 cm abaixo do joelho),
       fenda atrás com 'fenda' m de altura; roda = quanto a barra abre além do corpo; caimento: corte em A com _godes (pregas =
       fundo das ondas na barra, onda = largura de cada uma, crescendo de cima para baixo), afastado da calça e das botas;
       simula=True ainda passa por uma simulação curta de pano com a calça de colisão (instável com fenda e frente abertas); pesos: em cima os da barra, descendo ('cola' m) passam aos da calça mais perto na mesma perna (a saia anda
       com a perna como a calça; atrás da panturrilha, 'canela' a mais de canela); nas costas acima da fenda, as duas pernas;
       fecha_costura: onde a barra da jaqueta e a fileira de cima da saia não casam (a barra volta em ziguezague), as arestas
       que sobram soltas na costura viram face (sem fresta); maos = dict(folga, poses): a saia cede para dentro até ficar a
       'folga' m da pele das mãos em repouso e nas poses (_maos_posadas), sem chegar a menos de 1,2 cm da calça"""
    PCAL = {l_: _Pesos(cal, (lambda c: c.x > 0.0) if l_ == 'L' else (lambda c: c.x < 0.0)) for l_ in 'LR'}
    dl = bm.verts.layers.deform.active; lh = bm.verts.layers.float['_hem']
    KN = {l_: rig.matrix_world @ rig.data.bones['canela.' + l_].head_local for l_ in 'LR'}
    QD = {l_: rig.matrix_world @ rig.data.bones['coxa.' + l_].head_local for l_ in 'LR'}
    ate = ate if ate is not None else KN['L'].z - 0.12
    hem = [v for v in bm.verts if v[lh] > 0.5]
    bmesh.ops.remove_doubles(bm, verts=hem, dist=0.004)
    hem = [v for v in bm.verts if v.is_valid and v[lh] > 0.5]
    faixa = [v for v in bm.verts if v.co.z < barra + 0.035]                                # a barra cortada sai em zigue-zague: alisa a faixa
    _alisa_bm(bm, 12, 0.5, verts=faixa)
    for v in hem: v.co.z = barra
    sec = [p for p in PV if abs(p.z - barra) < 0.02 and abs(p.x) < 0.22]; cy0 = (min(p.y for p in sec) + max(p.y for p in sec))/2 if sec else 0.0
    ang = lambda v: math.atan2(v.co.x, -(v.co.y - cy0)) % (2*math.pi)                    # 0 = frente, cresce pela esquerda (+x) até as costas (π)
    hem.sort(key=ang); NC = len(hem)
    jf = min(range(NC), key=lambda j: abs(ang(hem[j]) - math.pi))                         # coluna do meio das costas (fenda)
    botas = [o_.matrix_world @ v.co for o_ in cena.objects if o_.type == 'MESH' and o_.name.startswith('bota') for v in o_.data.vertices]
    NZ = max(8, int((barra - ate)/linha)); zs = [barra - (barra - ate)*k/NZ for k in range(NZ + 1)]
    envs = []
    for z_ in zs:
        s_ = [p for p in PV if abs(p.z - z_) < 0.02 and abs(p.x) < 0.22]; cy = (min(p.y for p in s_) + max(p.y for p in s_))/2 if s_ else cy0
        envs.append((cy, _envelope(z_, cy, extra=botas)))
    zf = ate + fenda
    S_ = [0.0]                                                                             # comprimento de arco ao longo da barra
    for a_, b_ in zip(hem, hem[1:]): S_.append(S_[-1] + (b_.co - a_.co).length)
    def _gode(j, t_):                                                                       # onda para fora, simétrica nas costas, lisa na frente
        s_ = abs(S_[j] - S_[jf]); fr_ = min(S_[j], S_[-1] - S_[j])
        fase = 0.5 - 0.5*math.cos(2*math.pi*s_/onda + 0.6*math.sin(1.7*s_/onda))
        return pregas*t_**1.5*fase*_sst(0.02, 0.07, fr_)
    # grade de pontos (k, j); abaixo da fenda a coluna jf tem uma cópia para o lado direito
    sb = bmesh.new(); dls = sb.verts.layers.deform.verify(); lhs = sb.verts.layers.float.new('_hem'); G = []; Gd = {}
    topo = [h.co.copy() for h in hem]; pes_topo = [dict(h[dl].items()) for h in hem]
    for k, z_ in enumerate(zs):
        t_ = k/NZ; cy, env = envs[k]; linha_ = []
        for j in range(NC):
            p0 = topo[j]; d0 = Vector((p0.x, p0.y - cy0, 0)); r0 = d0.length; u_ = d0/max(1e-6, r0)
            a_ = math.atan2(u_.y, u_.x); r_ = max(r0 + roda*t_**1.4, env(a_) + folga + 0.02*t_) + _gode(j, t_)
            if k == 0: q = p0.copy()
            else:
                q = Vector((u_.x*r_, cy + u_.y*r_, z_)); fr = abs(ang(hem[j]) - math.pi)/math.pi   # 1 na frente, 0 atrás
                if fr > 0.75 and abs(q.x) < abre + abre_baixo*t_: q.x = math.copysign(abre + abre_baixo*t_, p0.x)
            linha_.append(q)
        G.append(linha_)
    V = [[sb.verts.new(q) for q in linha_] for linha_ in G]
    for v in V[0]: v[lhs] = 1.0
    for k in range(NZ + 1):
        if zs[k] < zf: Gd[k] = sb.verts.new(G[k][jf] + Vector((-0.002, 0, 0))); V[k][jf].co.x += 0.002
    iborda = mats_l.index(mat_borda) if mat_borda is not None else None
    for k in range(NZ):
        for j in range(NC - 1):
            a_, b_ = V[k][j], V[k][j + 1]; c_, d_ = V[k + 1][j + 1], V[k + 1][j]
            if j == jf:                                                                     # lado direito da fenda: a cópia
                if k in Gd: a_ = Gd[k]
                if k + 1 in Gd: d_ = Gd[k + 1]
            f = sb.faces.new((a_, b_, c_, d_)); f.material_index = 0
            if iborda is not None and (j < borda or j >= NC - 1 - borda or k >= NZ - borda): f.material_index = iborda
    sb.normal_update()
    for f in sb.faces:
        c = f.calc_center_median()
        if f.normal.dot(Vector((c.x, c.y - cy0, 0))) < 0: f.normal_flip()
    # caimento: simulação de pano com a calça (e botas) de colisão; as duas fileiras de cima presas
    sup0 = set(V[0])
    if simula and '_simula' in globals():
        me_ = bpy.data.meshes.new('_saia'); sb.to_mesh(me_); ob_ = bpy.data.objects.new('_saia', me_); cena.collection.objects.link(ob_)
        cols = [cal] + ([o_ for o_ in cena.objects if o_.type == 'MESH' and o_.name.startswith('bota')] if OPC.get('casaco_botas', '0') == '1' else [])
        for o_ in cols:
            o_.modifiers.new('col', 'COLLISION'); o_.collision.thickness_outer = 0.004; o_.collision.cloth_friction = 3
        sb.verts.index_update(); pin = [0.0]*len(sb.verts)
        for j in range(NC): pin[V[0][j].index] = 1.0; pin[V[1][j].index] = 0.7; pin[V[2][j].index] = 0.3
        _simula(ob_, pin, int(OPC.get('casaco_q', quadros)), massa=massa, tensao=tensao, dobra=float(OPC.get('casaco_dobra', dobra)), cresce=0.0, proprio=True)
        sb.verts.ensure_lookup_table(); desl = []
        for v in sb.verts: desl.append((ob_.data.vertices[v.index].co - v.co).length); v.co = ob_.data.vertices[v.index].co.copy()
        print('casaco: caimento simulado — deslocamento médio %.1f mm, máx %.1f mm' % (1000*sum(desl)/len(desl), 1000*max(desl)))
        if OPC.get('casaco_diag'):
            for k in range(0, NZ + 1, 5):
                dr = [math.hypot(V[k][j].co.x, V[k][j].co.y - cy0) - math.hypot(G[k][j].x, G[k][j].y - cy0) for j in range(NC)]
                dz = [V[k][j].co.z - G[k][j].z for j in range(NC)]
                print('   fileira %d: raio %+.1f mm (min %+.1f máx %+.1f), altura %+.1f mm' % (k, 1000*sum(dr)/NC, 1000*min(dr), 1000*max(dr), 1000*sum(dz)/NC))
        for o_ in cols:
            for m_ in [m_ for m_ in o_.modifiers if m_.type == 'COLLISION']: o_.modifiers.remove(m_)
        bpy.data.objects.remove(ob_, do_unlink=True); bpy.data.meshes.remove(me_)
    for j in range(NC): V[0][j].co = topo[j]
    _alisa_bm(sb, 2, 0.4, fixo=lambda v: v in sup0)
    bmc = bmesh.new()                                                                      # nada a menos de 1,2 cm por fora da calça/botas
    for o_ in [cal] + [o_ for o_ in cena.objects if o_.type == 'MESH' and o_.name.startswith('bota')]:
        me_ = o_.to_mesh(); me_.transform(o_.matrix_world); bmc.from_mesh(me_); o_.to_mesh_clear()
    bvc = _BVt.FromBMesh(bmc); bmc.free()
    rest = [v for v in sb.verts if v not in sup0]
    for _ in range(2): _empurra(sb, 0.012, bvc, rest, 0.06); _alisa_bm(sb, 1, 0.3, fixo=lambda v: v in sup0)
    _empurra(sb, 0.012, bvc, rest, 0.06)
    if maos:                                                                               # a saia cede onde a mão pende (cova lisa)
        fm = _cede(rest, [p for p, l_ in _maos_posadas(maos.get('poses', ()))], maos.get('folga', 0.012), (0.0, cy0))
        _empurra(sb, 0.012, bvc, rest, 0.06)
        print('casaco: saia cede até %.1f mm junto às mãos' % (1000*fm))
    # pesos
    sb.verts.index_update(); rev = {}
    for k in range(NZ + 1):
        for j in range(NC): rev[V[k][j]] = (k, j, 'L' if j <= jf else 'R')               # colunas em ordem a partir da frente esquerda (+x)
        if k in Gd: rev[Gd[k]] = (k, jf, 'R')
    for v, (k, j, lado) in rev.items():
        t_ = k/NZ; z_ = v.co.z
        wleg = _sst(0.0, cola, barra - z_)                                                  # da barra para baixo passa à perna em 'cola' m
        cy = envs[k][0]; centro = 0.5 + 0.5*max(-1.0, min(1.0, v.co.x/0.08))
        sep = _sst(zf + 0.03, zf - 0.05, z_); prop = 1.0 if lado == 'L' else 0.0
        wl = (centro + (prop - centro)*sep) if v.co.y > cy else prop                        # nas costas, acima da fenda, as duas pernas
        pern = {}
        for l_, kl in (('L', wl), ('R', 1 - wl)):
            if kl <= 0: continue
            pc, loc, _n = PCAL[l_].em(v.co)                                                  # a calça mais perto, na mesma perna
            kn = KN[l_]; kc = _sst(kn.z + 0.04, kn.z - 0.09, z_)*canela*_sst(0.0, 0.07, v.co.y - loc.y)   # atrás da panturrilha: canela
            pern = _mistura((1.0, pern), (kl*(1 - kc), pc), (kl*kc, {_GIt['canela.' + l_]: 1.0}))
        _poe_pesos(v, dls, _mistura((1 - wleg, pes_topo[j]), (wleg, pern)))
    # costura na barra: a fileira de cima é a própria barra da jaqueta
    _junta_bm(bm, sb); bm.verts.ensure_lookup_table(); lh = bm.verts.layers.float['_hem']
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v[lh] > 0.5], dist=0.0005)
    lh = bm.verts.layers.float['_hem']
    if fecha_costura:                                                                      # frestas da costura: laços de arestas soltas na barra
        lwa_ = bm.verts.layers.float.get('_wa')                                            # (contam também os vértices da barra da jaqueta que o
        sol = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - barra) < 0.008 and (lwa_ is None or v[lwa_] < 0.35) for v in e.verts)]   # corte deixou fora de _hem)
        nf_ = bmesh.ops.holes_fill(bm, edges=sol, sides=0)['faces'] if sol else []
        for f in nf_:                                                                      # mesma volta das faces vizinhas
            for e in f.edges:
                g_ = [x for x in e.link_faces if x is not f and x not in nf_]
                if not g_: continue
                la = next(l for l in f.loops if l.edge == e); lb = next(l for l in g_[0].loops if l.edge == e)
                if la.vert == lb.vert: bmesh.ops.reverse_faces(bm, faces=[f])
                break
        print('casaco: costura da saia — %d arestas soltas fechadas com %d faces' % (len(sol), len(nf_)))
    nb_ = sum(1 for e in bm.edges if e.is_boundary and all(v[lh] > 0.5 for v in e.verts))
    perto = [v for v in bm.verts if abs(v.co.z - barra) < 0.05 and not (v[lh] > 0.5 and v.is_boundary)]   # costura sem vinco
    _alisa_bm(bm, 8, 0.5, verts=perto)
    print('casaco: costura da saia na barra — %d arestas ainda soltas' % nb_)
    bm.verts.index_update(); bm.faces.index_update(); bm.normal_update()
    print('casaco: saia com %d colunas x %d fileiras, fenda até z %.2f, barra em z %.2f' % (NC, NZ, zf, ate))

def casaco(nome='casaco', saia=None, **kw):
    """casaco longo = jaqueta com saia de pano (parâmetros de _saia_casaco em saia={...})"""
    return jaqueta(nome, saia=saia or {}, **kw)

# ======== jaqueta acolchoada: gomos com volume ========
def acolchoada(nome='acolchoada', mats=None, regiao=None, gomo=0.064, infla=0.012, infla_manga=0.009, folga=0.006, esp=0.004, forro=None,
               gola_alt=0.06, gola_esp=0.008, mat_gola=None, ziper=None, ziper_larg=0.012, z0=None, margem=0.03, cortes_x=(),
               antes=20, pende=None, liso=25, folga_braco=0.4, abre_topo=0.0, quebra=1.36, mat_borda=None, borda=0.012, gola_abre=0.0,
               gola_pontas=0.2):
    """jaqueta fechada em gomos horizontais (costuras a cada 'gomo' m a partir de z0 = barra): o pano infla até 'infla' entre as
       costuras (menos de frente para o braço e no lado de dentro da manga, para o braço passar); gola alta com forro; zíper.
       abre_topo > 0: o zíper aberto do alto: a frente abre em V da 'quebra' (z) até a gola (meia largura abre_topo), com filete
       mat_borda de 'borda' m nas bordas do V (o forro virado), e a gola fica aberta na frente (gola_abre: a boca se afasta do
       pescoço; gola_pontas: o trecho das pontas em que o pé baixa)"""
    z0 = ZHt if z0 is None else z0; nk = int((1.55 - z0)/gomo) + 1; infla = float(OPC.get('acolchoada_infla', infla))
    cortes = [z0 + gomo*k for k in range(1, nk)]                                          # só as costuras (corte a mais em prega amassada estilhaçava)
    def inf(c, wa, dg, dm, n):
        u = ((c.z - z0) % gomo)/gomo; f = math.sin(math.pi*u)**0.8
        sx = 1 if c.x >= 0 else -1; lat = n.x*sx
        if wa > 0.5: a = infla_manga*(1 - 0.6*_sst(0.3, 0.85, -lat))                         # manga: lado de dentro baixo
        else: a = infla*(1 - 0.55*_sst(0.45, 0.9, lat)*_sst(ZOMBRO - 0.02, ZOMBRO - 0.08, c.z))  # lado do tronco que dá para o braço
        a *= _sst(0.004, 0.03, dg)*_sst(0.0, 0.02, dm)                                      # gola e punho sem gomo
        a *= 1 - 0.85*_sst(0.08, 0.3, wa)*_sst(0.95, 0.7, wa)                                # sovaco: a manga encontra o tronco
        if c.y < 0 and wa < 0.35: a *= _sst(0.006, 0.022, abs(c.x))                          # canal do zíper
        return a*f
    mats = mats or {'jaqueta': M['camisa']}
    aberta = abre_topo > 0
    bm, roll = _jaqueta_bm(mats, regiao, folga, esp, 0.0 if aberta else 0, quebra if aberta else 0, abre_topo, None, not aberta, 2, inf, cortes, cortes_x, pende, antes, liso, margem, folga_braco)
    chaves = list(mats); mats_l = [mats[k] for k in chaves]
    for m_ in (mat_gola, ziper, mat_borda):
        if m_ is not None and m_ not in mats_l: mats_l.append(m_)
    if aberta and mat_borda is not None:                                                   # filete nas bordas do V
        ldg = bm.verts.layers.float['_dg']; lwa = bm.verts.layers.float['_wa']
        _borda_mat(bm, mats_l.index(mat_borda), borda, lambda v: v[lwa] < 0.35 and v.co.y < -0.02 and v[ldg] > 0.004 and v.co.z > quebra - 0.01)
    decote = _decote(bm, not aberta); extras = []
    i_forro = len(mats_l) if forro is not None else None
    if decote: extras.append(_gola(decote, 'alta', mats_l.index(mat_gola) if mat_gola is not None else 0, gola_alt, 0, gola_esp, i_forro, not aberta,
                                   pontas=gola_pontas, abre=gola_abre))
    if ziper is not None:                                                                  # zíper: fita na frente, da barra ao alto da gola (aberto: até a quebra)
        bvh_j = _BVt.FromBMesh(bm); pts = []
        zt = quebra if aberta else ((min(q.z for q in decote) + gola_alt) if decote else 1.42)
        for k in range(60):
            z_ = z0 + 0.004 + (zt - z0 - 0.004)*k/59; h = bvh_j.ray_cast(Vector((0, -0.6, z_)), Vector((0, 1, 0)), 1.0)
            if h[0] is not None: pts.append(h[0] + h[1]*0.0015)
            elif decote: pts.append(Vector((0, min(q.y for q in decote) - 0.004, z_)))
        if len(pts) > 3: extras.append(_fita_pele(pts, ziper_larg, 0.003, mats_l.index(ziper)))
    return _finaliza(nome, bm, mats_l, esp, forro, True, margem, extras)

def _fita_pele(pts, larg, esp, mi, normal=None):
    """fita com espessura ao longo de pontos que já estão na superfície; pesos da camiseta embaixo de cada ponto"""
    bm = bmesh.new(); dl = bm.verts.layers.deform.verify(); prs = []
    for i, p in enumerate(pts):
        t_ = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        pes, loc, nor = _PESt.em(p)
        n_ = normal if normal is not None else ((p - loc).normalized() if (p - loc).length > 1e-4 else nor)
        lado = t_.cross(n_).normalized()
        a_ = bm.verts.new(p - lado*larg/2); b_ = bm.verts.new(p + lado*larg/2); _poe_pesos(a_, dl, pes); _poe_pesos(b_, dl, pes); prs.append((a_, b_, n_))
    for (a1, b1, n1), (a2, b2, n2) in zip(prs, prs[1:]):
        f = bm.faces.new((a1, b1, b2, a2)); f.material_index = mi
        if f.normal.dot(n1) < 0: f.normal_flip()
    for a_, b_, n_ in prs: a_.co += n_*esp; b_.co += n_*esp                                # a fita fica por cima; a espessura vai para dentro
    bm.normal_update(); _casca(bm, esp); return bm

# ======== alças de pano: por cima de tudo que já está no tronco ========
def alca_pano(guia, larg=0.035, esp=0.003, folga=0.0015, mi=0, fivela=None):
    """alça ao longo da superfície: guia = [(x, z, 'f')] na frente (raio de frente), [(x, z, 't')] nas costas; entre o último
       ponto da frente e o primeiro das costas passa por cima do ombro (raio de cima). fivela = índice de material de uma
       fivela na ponta da frente. Devolve um bmesh com pesos (vai em extras de _finaliza)."""
    bvh = _bvh_sup(); pts = []
    def raio(o, d):
        h = bvh.ray_cast(o, d, 2.0); return h[0]
    fr = [g for g in guia if g[2] == 'f']; tr = [g for g in guia if g[2] == 't']
    for x, z, _ in fr:
        q = raio(Vector((x, -0.6, z)), Vector((0, 1, 0)))
        if q is not None: pts.append(q)
    if fr and tr:
        qf = pts[-1] if pts else None; qt = raio(Vector((tr[0][0], 0.6, tr[0][1])), Vector((0, -1, 0)))
        if qf is not None and qt is not None:
            for k in range(1, 9):
                y_ = qf.y + (qt.y - qf.y)*k/9; x_ = fr[-1][0] + (tr[0][0] - fr[-1][0])*k/9
                q = raio(Vector((x_, y_, 2.0)), Vector((0, 0, -1)))
                if q is not None and q.z > min(qf.z, qt.z) - 0.01: pts.append(q)
    for x, z, _ in tr:
        q = raio(Vector((x, 0.6, z)), Vector((0, -1, 0)))
        if q is not None: pts.append(q)
    if len(pts) < 3: return None
    L = [0.0]                                                                              # reamostra a cada 1 cm e alisa
    for a_, b_ in zip(pts, pts[1:]): L.append(L[-1] + (b_ - a_).length)
    n_ = max(4, int(L[-1]/0.01)); res = []
    for k in range(n_ + 1):
        s_ = L[-1]*k/n_; i_ = next((i for i in range(len(L) - 1) if L[i + 1] >= s_), len(L) - 2)
        res.append(pts[i_].lerp(pts[i_ + 1], (s_ - L[i_])/max(1e-9, L[i_ + 1] - L[i_])))
    for _ in range(4): res = [res[0]] + [(res[i - 1] + 2*res[i] + res[i + 1])/4 for i in range(1, len(res) - 1)] + [res[-1]]
    fim = []
    for p in res:                                                                          # assenta por fora de tudo (folga mínima)
        loc, nor, _i, d_ = bvh.find_nearest(p, 0.05)
        fim.append(loc + nor*folga if loc is not None else p)
    bm = _fita_pele(fim, larg, esp, mi)
    if fivela is not None:                                                                 # fivela de metal na ponta da frente
        dl = bm.verts.layers.deform.active; p0 = fim[0]; t_ = (fim[1] - fim[0]).normalized(); pes, loc, nor = _PESt.em(p0)
        n_ = (p0 - loc).normalized(); R = Matrix((t_.cross(n_).normalized(), t_, n_)).transposed()
        bx = _caixa(p0 + t_*0.012 + n_*(esp + 0.002), (larg + 0.008, 0.022, 0.005), 0.0015, R)
        dlb = bx.verts.layers.deform.verify()
        for v in bx.verts: _poe_pesos(v, dlb, pes)
        for f in bx.faces: f.material_index = fivela
        _junta_bm(bm, bx)
    return bm

def peito(nome, mats, regiao, cortes_z=(), cortes_x=(), folga=0.005, esp=0.003, forro=None, alcas=(), larg_alca=0.035,
          mat_alca=None, mat_fivela=None, bolso=None, mat_bolso=None, margem=0.025):
    """peito/costas de jardineira ou avental como camada recortada (regiao como em camada_pano); alcas = lista de guias de
       alca_pano; bolso = regiao do bolso (camada por cima do peito, mais 2,5 mm)"""
    chaves = list(mats); mats_l = [mats[k] for k in chaves]
    for m_ in (mat_alca, mat_fivela, mat_bolso):
        if m_ is not None and m_ not in mats_l: mats_l.append(m_)
    bm = _recorta(regiao, chaves, cortes_z, cortes_x)
    _assenta(bm, folga, esp, alisa=3)
    ob = _finaliza(nome, bm, mats_l, esp, forro, True, margem)
    extras = []
    if bolso is not None:
        bb = _recorta(bolso, ['bolso'], cortes_z, cortes_x); _assenta(bb, folga + 0.0045, 0.0025, alisa=2, minimo=folga + 0.004)
        for f in bb.faces: f.material_index = mats_l.index(mat_bolso) if mat_bolso is not None else 0
        _limpa_camadas(bb)
        bb.normal_update(); _casca(bb, 0.0025); extras.append(bb)
    for g in alcas:
        a_ = alca_pano(g, larg_alca, 0.003, 0.0015, mats_l.index(mat_alca) if mat_alca is not None else 0,
                       mats_l.index(mat_fivela) if mat_fivela is not None else None)
        if a_ is not None: extras.append(a_)
    if extras:                                                                             # alças e bolso entram no mesmo objeto
        bm2 = bmesh.new(); bm2.from_mesh(ob.data); _junta_bm(bm2, *extras); bm2.to_mesh(ob.data); bm2.free(); ob.data.update()
        for p in ob.data.polygons: p.use_smooth = True
    return ob

# ======== fim: sombra de contato das camadas (a conta do gerador, com as camadas no lugar) e limpeza ========
def ao_camadas():
    """chamar no fim do figurino, depois de todas as camadas"""
    if 'tronco_id' in cam.data.attributes: cam.data.attributes.remove(cam.data.attributes['tronco_id'])
    if '_ao_obj' not in globals() or not CAMADAS: return
    global _bva
    vs, fs = [], []
    for o_ in [corpo] + list(PANOS) + CAMADAS + ([bpy.data.objects['cabelo']] if 'cabelo' in bpy.data.objects else []):
        b0 = len(vs); Mw_ = o_.matrix_world; vs += [Mw_ @ v.co for v in o_.data.vertices]; fs += [[b0 + i for i in p_.vertices] for p_ in o_.data.polygons]
    _bva = _BVt.FromPolygons(vs, fs)
    for o_ in [cam] + CAMADAS:
        if '_ao' in o_.data.attributes: o_.data.attributes.remove(o_.data.attributes['_ao'])
        print('sombra de contato: %s mín %.2f' % (o_.name, _ao_obj(o_, 0.06)))
