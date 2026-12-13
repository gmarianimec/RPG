# ---------------- cabelo em cartões de fios (executado pelo humano_makehuman.py, depois da casca e do rabo de cavalo) ----------------
# A casca sozinha é um capacete: contorno liso, linha do cabelo geométrica, nenhum fio saindo do volume. Aqui o cabelo
# ganha centenas de cartões (tiras estreitas com textura de fios e transparência, que o motor desenha): cada um nasce num
# ponto do couro cabeludo e cresce seguindo o penteado, colado à cabeça (reprojetado na casca a cada passo) e levantando
# conforme o corte. A casca fica por baixo, como fundo escuro.
#   homem  — corte curto: topo penteado para a frente e para o lado (5–7 cm, com volume), laterais e nuca curtas para baixo,
#            franja curta que passa da linha do cabelo e desfaz o contorno reto;
#   mulher — puxado para trás até o elástico (rabo baixo): os fios saem da linha do cabelo e correm pela cabeça até ele;
#   menina — o mesmo com o rabo alto;
#   rabo   — feixe de cartões em volta do eixo do rabo, com comprimentos diferentes (a ponta desfia).
# UV: u = coluna da textura (4 desenhos de mecha), v = k + t, com t = 0 na raiz → 0,985 na ponta e k = 0…7 um número
# por cartão (o motor varia o tom de cada mecha por ele). Normais = normal da cabeça no ponto (a luz corre pela cabeça,
# não pelo cartão). Objeto 'cabelo_cartoes', material 'cabelo_cartao', preso ao osso da cabeça.
import random as _rc, time as _tc
from mathutils.bvhtree import BVHTree as _BVHc
_t0c = _tc.time(); _rc.seed(int(OPC.get('cabelo_semente', 11)))
_bmc = bmesh.new(); _bmc.from_mesh(cm); _bmc.normal_update(); _bmc.faces.ensure_lookup_table()
_bvh = _BVHc.FromBMesh(_bmc)
_tris = []
for f in _bmc.faces:
    vs_ = [v.co.copy() for v in f.verts]
    for k in range(1, len(vs_) - 1):
        a_, b_, c_ = vs_[0], vs_[k], vs_[k + 1]; _tris.append((0.5*((b_ - a_).cross(c_ - a_)).length, a_, b_, c_, f.normal.copy()))
_acc = []; _s = 0.0
for t_ in _tris: _s += t_[0]; _acc.append(_s)
import bisect as _bis
def _amostra():
    t_ = _tris[min(len(_tris) - 1, _bis.bisect_left(_acc, _rc.random()*_s))]; u, v = _rc.random(), _rc.random()
    if u + v > 1: u, v = 1 - u, 1 - v
    return t_[1] + (t_[2] - t_[1])*u + (t_[3] - t_[1])*v, t_[4]
_zs = [v.co.z for v in _bmc.verts]; _Cc = Vector((0.0, sum(v.co.y for v in _bmc.verts)/len(_bmc.verts), min(_zs) + 0.45*(max(_zs) - min(_zs)))); _nrad = [0, 0]
def _sup(p):
    # Normal da face mais próxima da casca: na borda (linha do cabelo) há faces viradas para baixo ou para dentro — a
    # mecha nascia com a luz ao contrário e ficava preta (faixa na testa). Confere com a direção para fora da cabeça.
    loc, nor, _i, _d = _bvh.find_nearest(p); nr = (loc - _Cc).normalized(); _nrad[0] += 1
    if nor.dot(nr) < 0.35: _nrad[1] += 1; return loc, nr
    return loc, (nor*0.7 + nr*0.3).normalized()
def _tang(d, n):
    t_ = d - n*d.dot(n); return t_.normalized() if t_.length > 1e-6 else None
_ctop = max(v.co.z for v in _bmc.verts); _ycab = sum(v.co.y for v in _bmc.verts)/len(_bmc.verts)
_V, _F, _UV, _N = [], [], [], []
def _cartao(pts, larg, col, afina=0.55, rola=0.0, raiz=False):
    """pts = [(centro, normal, direção)], raiz → ponta"""
    k = _rc.randrange(8) + (8 if raiz else 0); n = len(pts) - 1;                                # k ≥ 8: cartão da linha do cabelo — o motor faz a raiz nascer transparente
    i0 = len(_V); u0 = col/4 + 0.03; u1 = (col + 1)/4 - 0.03; ts = [i/n for i in range(n + 1)]
    if raiz and n >= 2:
        # A raiz transparente vale em t < 0,30. Num cartão comprido isso eram 4–5 cm sem fio: a casca escura aparecia como
        # uma faixa ("diadema") na testa. Um ponto a mais a 9 mm da raiz e o t remapeado: o fio nasce em 9 mm, não em 30 %.
        l01 = (pts[1][0] - pts[0][0]).length; comp = sum((pts[i + 1][0] - pts[i][0]).length for i in range(n))
        if comp > 0.045 and l01 > 0.012:
            f = 0.009/l01; a_, b_ = pts[0], pts[1]
            pts = [a_, (a_[0].lerp(b_[0], f), a_[1].lerp(b_[1], f).normalized(), a_[2].lerp(b_[2], f).normalized())] + list(pts[1:]); n += 1
            ts = [0.0, 0.30] + [0.30 + 0.70*(i - f)/(n - 1 - f) for i in range(1, n)]
    for i, (c, nor, d) in enumerate(pts):
        t = ts[i]; w = nor.cross(d)
        if w.length < 1e-6: w = Vector((1, 0, 0))
        w.normalize(); w = (w*math.cos(rola) + nor*math.sin(rola)).normalized()
        h = larg*0.5*(1 - (1 - afina)*t*t)
        _V.append(c - w*h); _V.append(c + w*h); _N.append(nor); _N.append(nor)
        _UV.append((u0, k + t*0.985)); _UV.append((u1, k + t*0.985))
    for i in range(n): a_ = i0 + 2*i; _F.append((a_, a_ + 1, a_ + 3, a_ + 2))
def _cresce(p, n, fluxo, L, h0, h1, larg, col, nseg, guinada=0.0, sobe=0.0, rola=0.0, para=None, raiz=False, cedo=1.0):
    pts = []; q = p; ds = L/nseg; cs, sn = math.cos(guinada), math.sin(guinada); d_ant = None
    for i in range(nseg + 1):
        t = i/nseg; loc, nor = _sup(q)
        d = _tang(fluxo(loc, nor), nor) or d_ant
        if d is None: return False
        d = (d*cs + nor.cross(d)*sn).normalized(); d_ant = d
        if para is not None and i > 1 and para(loc):
            if len(pts) < 3: return False
            break
        pts.append((loc + nor*(h0 + (h1 - h0)*min(1.0, t*cedo) + sobe*math.sin(math.pi*min(1.0, t*1.15))), nor, d))
        q = loc + d*ds
    if len(pts) < 3: return False
    _cartao(pts, larg, col, rola=rola, raiz=raiz); return True
_frente = lambda p: math.degrees(math.atan2(abs(p.x), -(p.y - _ycab)))                 # 0° = testa, 180° = nuca
n_c = 0
if HOMEM:
    LADO = Vector((0.50, -0.86, 0.0))                                                   # topo: para a frente e para o lado esquerdo dele
    def _fx(p, n):
        topo = max(0.0, min(1.0, (p.z - (_ctop - 0.075))/0.05)); a_ = _frente(p)
        baixo = Vector((0.0, 0.30 if a_ > 110 else -0.10, -1.0))
        return LADO*topo + baixo*(1 - topo)
    # Laterais e nuca do corte curto são a própria casca (fio rente, com a borda rareando): cartões curtos ali viravam
    # "escamas" e rabiscos em volta da orelha. Os cartões ficam do meio da cabeça para cima — largos, compridos e bem
    # sobrepostos, para fundir numa massa só — e na franja, que nasce transparente na linha do cabelo.
    N_H = int(OPC.get('cabelo_n', 640)); tent = 0
    while n_c < N_H and tent < N_H*10:
        tent += 1; p, n = _amostra(); ac = acima(p); topo = max(0.0, min(1.0, (p.z - (_ctop - 0.075))/0.05)); a_ = _frente(p)
        alto = max(0.0, min(1.0, (p.z - (_ctop - 0.105))/0.04))                              # 0 abaixo da curva da cabeça → 1 no alto
        if ac < 0.02 and a_ < 62:                                                         # franja curta: passa da linha do cabelo sobre a testa
            if _rc.random() < 0.35: continue
            L = _rc.uniform(0.018, 0.030); larg = _rc.uniform(0.010, 0.015)
            ok = _cresce(p, n, lambda q, nn: Vector((0.45, -0.75, -0.50)), L, 0.0025, 0.004, larg, _rc.randrange(4), 3, _rc.uniform(-0.4, 0.4), 0.004, _rc.uniform(-0.25, 0.25), raiz=True)
        else:
            if ac < 0.022 or _rc.random() > 0.5 + 0.5*alto: continue                          # desce até perto da linha do cabelo (parando no meio da cabeça ficava um degrau de "tigela")
            L = (0.030 + 0.044*topo)*_rc.uniform(0.85, 1.15)
            h0 = 0.002 + 0.004*topo; h1 = h0 + (0.002 + 0.008*topo)*_rc.uniform(0.3, 1.0); sobe = 0.004*topo*_rc.random()
            larg = _rc.uniform(0.016, 0.024)
            ok = _cresce(p, n, _fx, L, h0, h1, larg, _rc.randrange(4), 4 if L < 0.05 else 5, _rc.uniform(-0.22, 0.22), sobe, _rc.uniform(-0.25, 0.25),
                         para=(lambda q: acima(q) < 0.005) if topo < 0.6 else None)
        n_c += bool(ok)
else:
    E = eixo_[1].copy()                                                                 # elástico
    # Penteado para trás: primeiro o fio corre para trás pela cabeça e só perto do elástico converge para ele. Indo
    # direto ao elástico (E − p), no rabo baixo os fios da testa contornavam pelas têmporas — o caminho mais curto — e o
    # alto da testa ficava sem mecha nenhuma: aparecia a casca, como uma faixa escura atrás da linha do cabelo.
    def _fx(p, n):
        dE = E - p; w = max(0.0, min(1.0, 1.0 - (dE.length - 0.05)/0.09)); return dE.normalized()*w + Vector((0.0, 1.0, 0.15))*(1.0 - w)
    N_M = int(OPC.get('cabelo_n', 520)); tent = 0
    while n_c < N_M and tent < N_M*10:
        tent += 1; p, n = _amostra(); ac = acima(p); dE = (p - E).length
        if dE < 0.03: continue
        if ac > 0.025 and _rc.random() < 0.45: continue                                    # mais raízes junto à linha do cabelo (é dela que os fios saem)
        L = max(0.03, dE*1.5)*_rc.uniform(0.92, 1.0); nseg = max(4, min(26, int(L/0.012)))   # trechos de 1,2 cm: com 2,8 cm a corda entre dois pontos afundava na curva da cabeça e a mecha sumia sob a casca logo depois da testa
        h0 = 0.0022 + 0.001*_rc.random(); h1 = 0.0042 + 0.002*_rc.random()             # sobe a 4–6 mm em 3 cm e fica: a 2 mm, com o cartão de 2 cm inclinado, metade dele afundava na casca (faixa escura depois da testa)             # rente: com 4–7 mm de subida a cabeça virava capacete
        larg = _rc.uniform(0.014, 0.021)
        ok = _cresce(p, n, _fx, L, h0, h1, larg, _rc.randrange(4), nseg, _rc.uniform(-0.10, 0.10), 0.001*_rc.random(), _rc.uniform(-0.07, 0.07), para=lambda q: (q - E).length < 0.016, raiz=ac < 0.014, cedo=7.0)
        n_c += bool(ok)
    # linha do cabelo: fiada própria, densa e larga, nascendo na borda — a amostragem por área deixava a testa rala
    N_L = int(OPC.get('cabelo_linha_n', 190)); nl = 0; tent = 0
    while nl < N_L and tent < N_L*60:
        tent += 1; p, n = _amostra(); ac = acima(p); dE = (p - E).length
        if ac > 0.011 or ac < 0.001 or dE < 0.03: continue
        L = max(0.03, dE*1.5)*_rc.uniform(0.55, 1.0); nseg = max(4, min(26, int(L/0.012)))   # trechos de 1,2 cm: com 2,8 cm a corda entre dois pontos afundava na curva da cabeça e a mecha sumia sob a casca logo depois da testa
        h0 = 0.0018 + 0.0008*_rc.random(); h1 = 0.0046 + 0.002*_rc.random()
        ok = _cresce(p, n, _fx, L, h0, h1, _rc.uniform(0.017, 0.024), _rc.randrange(4), nseg, _rc.uniform(-0.08, 0.08), 0.001*_rc.random(), _rc.uniform(-0.06, 0.06), para=lambda q: (q - E).length < 0.016, raiz=True, cedo=7.0)
        nl += bool(ok); n_c += bool(ok)
    # fios soltos na linha do cabelo (têmpora e nuca): curtos e finos, quebram o contorno
    solt = 0; tent = 0
    while solt < int(OPC.get('cabelo_soltos', 0)) and tent < 4000:                          # fios soltos na borda: desligados (liam como rabiscos na pele)
        tent += 1; p, n = _amostra(); ac = acima(p)
        if ac > 0.008: continue
        a_ = _frente(p); dr = Vector((0.0, 0.2, -1.0)) if a_ > 120 else Vector((0.0, -0.5, -0.9)) if a_ > 55 else (E - p)
        ok = _cresce(p, n, lambda q, nn: dr, _rc.uniform(0.012, 0.024), 0.002, 0.004, _rc.uniform(0.005, 0.008), _rc.randrange(4), 3, _rc.uniform(-0.5, 0.5), 0.002, _rc.uniform(-0.3, 0.3))
        solt += bool(ok)
    # rabo de cavalo: feixe de cartões em volta do eixo
    N_R = int(OPC.get('cabelo_rabo_n', 46)); _lx = Vector((1, 0, 0))
    for j in range(N_R):
        th = 2*math.pi*(j + _rc.random()*0.6)/N_R; rho = _rc.uniform(0.72, 1.06); comp = _rc.uniform(0.80, 1.0) if j % 5 else _rc.uniform(1.0, 1.07)
        fase = _rc.uniform(0, 6.28); onda = _rc.uniform(0.15, 0.5); pts = []; nv = int(NV*min(1.0, comp)); extra = max(0.0, comp - 1.0)
        for i in range(1, nv + 1, 2):
            t = i/NV; c_ = eixo_[i]; tg = (eixo_[min(NV, i + 1)] - eixo_[max(0, i - 1)]).normalized(); ly = tg.cross(_lx).normalized()
            a2 = th + onda*math.sin(t*5.0 + fase); r_ = raio_(t)*rho*(1.0 + 0.25*t)
            rad = (_lx*math.cos(a2)*1.10 + ly*math.sin(a2)*0.85); pts.append((c_ + rad*r_, rad.normalized(), tg))
        if len(pts) >= 3: _cartao(pts, _rc.uniform(0.012, 0.018), _rc.randrange(4), afina=0.35, rola=_rc.uniform(-0.4, 0.4)); n_c += 1
_bmc.free()
_mec = bpy.data.meshes.new('cabelo_cartoes'); _mec.from_pydata([tuple(v) for v in _V], [], _F); _mec.update()
_uvl = _mec.uv_layers.new(name='UV')
for lp in _mec.loops: _uvl.data[lp.index].uv = _UV[lp.vertex_index]
for p_ in _mec.polygons: p_.use_smooth = True
_mec.normals_split_custom_set_from_vertices([tuple(n_) for n_ in _N])
Mcart = mat('cabelo_cartao', lin(CP['cabelo']), 0.5); Mcart.use_backface_culling = False; _mec.materials.append(Mcart)
CARTOES = bpy.data.objects.new('cabelo_cartoes', _mec); cena.collection.objects.link(CARTOES)
CARTOES.parent = rig; CARTOES.parent_type = 'BONE'; CARTOES.parent_bone = 'cabeca'
CARTOES.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
print('cabelo: %d cartões, %d vértices, %.1f s; normais corrigidas pela direção da cabeça: %d de %d' % (n_c, len(_V), _tc.time() - _t0c, _nrad[1], _nrad[0]))
