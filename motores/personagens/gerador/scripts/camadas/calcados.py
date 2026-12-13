# ---------------- camada de calçados — botas e sandálias por cima da calça e do pé ----------------
# Carregado por um figurino com exec(open(... 'camadas/calcados.py').read()), no namespace do extra.py (rig, corpo, cena,
# cal, PV, M, OPC, _mat, _cor, _caixa, _cil, _esf, _junta, _fita, _alinha, _xf). Quadro de 1,75 m, Z para cima, frente = -Y.
#   bota(...)     cano por cima da calça. A calça é enfiada com calca_na_bota (camadas/calcas.py, a camada da calça): a perna
#                 de pano_calca é apertada para dentro da forma da bota (perna + pano − folga), o pedaço escondido no fundo sai
#                 e o resto segue os mesmos ossos do cano (canela; o pé perto do tornozelo) — não atravessa o cano parada nem
#                 andando. O cano é medido por raios de fora para dentro sobre a calça apertada, a pele do tornozelo e a gola
#                 do tênis (+ folga) e depois a calça é conferida contra a parede de dentro de verdade. Cano, boca, tiras,
#                 fivelas e cadarço numa malha por perna, deformada pelo esqueleto como o tênis; o pé da bota é o tênis-base
#                 com materiais (e textura) de bota, sem cadarço e língua se a bota não for de amarrar.
#   sandalia(...) o tênis vira solado e palmilha, o pé aparece (malha com o material 'pele' do corpo, dedos e unhas) e tiras de
#                 couro passam no peito do pé, no calcanhar e no tornozelo, com fivela.
#   mede_bota()   conta os vértices da calça fora do cano e mede a folga cano–calça (também impresso por bota()).
from mathutils.bvhtree import BVHTree as _BVc
from mathutils.kdtree import KDTree as _KDc

def _ssc(a, b, x):
    t = max(0.0, min(1.0, (x - a)/(b - a))); return t*t*(3 - 2*t)
def _tom(h, f):                                                                          # cor hex mais clara (f > 1) ou mais escura (f < 1)
    return ''.join('%02X' % max(0, min(255, int(int(h[i:i + 2], 16)*f))) for i in (0, 2, 4))
def _mist(h1, h2, k):
    return ''.join('%02X' % int(int(h1[i:i + 2], 16)*(1 - k) + int(h2[i:i + 2], 16)*k) for i in (0, 2, 4))
def _ruido_c(p, esc=38.0):                                                               # ruído liso em ~[-1, 1] (manchas do couro gasto)
    return (math.sin(p.x*esc*1.31 + 1.7)*math.sin(p.y*esc*0.93 + 0.4)*math.sin(p.z*esc*1.17 + 2.3)
            + 0.5*math.sin(p.x*esc*2.7 + p.z*esc*1.9 + 0.8) + 0.35*math.sin(p.y*esc*3.1 - p.z*esc*2.3))/1.2
def _bvh_obs(obs, filtro=None):
    vs, fs = [], []
    for o_ in obs:
        Mw = o_.matrix_world; b0 = len(vs); vs += [Mw @ v.co for v in o_.data.vertices]
        fs += [[b0 + i for i in p_.vertices] for p_ in o_.data.polygons if filtro is None or filtro(Mw @ p_.center)]
    return _BVc.FromPolygons(vs, fs)
def _peca_ossos(nome, bm, mats, pesos, liso=True):
    """peça deformada pelo esqueleto (como o tênis), não presa a um osso só; pesos(co) -> {osso: peso}"""
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m_)
    for p_ in me.polygons: p_.use_smooth = liso
    ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob); gr = {}
    for v in me.vertices:
        for o_, w in pesos(v.co).items():
            if w < 1e-4: continue
            if o_ not in gr: gr[o_] = ob.vertex_groups.new(name=o_)
            gr[o_].add([v.index], w, 'REPLACE')
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
    am = ob.modifiers.new('esqueleto', 'ARMATURE'); am.object = rig
    return ob
def _varre(perfis, mats_seg, uvf=None):
    """malha fechada de perfis em volta da perna: perfis[j] = pontos (Vector) do perfil no ângulo j, todos do mesmo tamanho;
       mats_seg[m] = material do trecho m -> m+1 do perfil (o último fecha no primeiro); uvf(j, m) -> (u, v)"""
    bm = bmesh.new(); NJ, NM = len(perfis), len(perfis[0])
    V = [[bm.verts.new(p_) for p_ in pf] for pf in perfis]
    uvl = bm.loops.layers.uv.new('UVMap') if uvf else None
    for j in range(NJ):
        j2 = (j + 1) % NJ
        for m in range(NM):
            m2 = (m + 1) % NM
            try: f_ = bm.faces.new((V[j][m], V[j][m2], V[j2][m2], V[j2][m])); f_.material_index = mats_seg[m]
            except ValueError: continue
            if uvl:
                for lp, (jj, mm) in zip(f_.loops, ((j, m), (j, m2), (j2, m2), (j2, m))):
                    uu, vv = uvf(jj, mm); lp[uvl].uv = (1.0 if (jj == 0 and j == NJ - 1) else uu, vv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def _ssv(a, b, x):
    t = _np.clip((x - a)/(b - a), 0.0, 1.0); return t*t*(3 - 2*t)
def _tex_couro(nome, cor, gasto=0.0, pe=False, vinco=None, n=256):
    """textura do couro (sRGB): manchas suaves e grão; com gasto, esfolados claros onde o couro gasta e vincos escuros.
       Cano: u = volta (frente em 0,75), v = altura (0 = pé do cano, 1 = topo); vinco = (zb, altura, z do 1º vinco, período).
       Pé (UV do tênis): u = calcanhar → bico, v = volta da seção (topo em 0,25)."""
    rng = _np.random.RandomState(11 if pe else 7)
    y, x = _np.mgrid[0:n, 0:n]; u = (x + 0.5)/n; v = 1 - (y + 0.5)/n
    def fbm(oct_, fu0, fv0):
        o_ = _np.zeros((n, n))
        for k in range(oct_):
            for _ in range(3):
                fu = int(rng.randint(1, 3)*fu0*2**k); fv = (rng.rand()*0.8 + 0.6)*fv0*2**k; f1, f2 = rng.rand()*6.283, rng.rand()*6.283
                o_ += 0.5**k*_np.sin(2*_np.pi*fu*u + f1 + 1.3*_np.sin(_np.pi*fv*v + f2))*_np.sin(2*_np.pi*fv*v + f2)
        return o_/3.0
    base = _np.array([int(cor[i:i + 2], 16)/255 for i in (0, 2, 4)])
    col = base[None, None, :]*((1 + 0.07*fbm(3, 2, 3))*(1 + 0.025*fbm(2, 24, 30)))[..., None]   # manchas e grão (liso: PNG pequeno)
    fr = _np.exp(-((((u - 0.75 + 0.5) % 1.0) - 0.5)/0.14)**2)                             # frente do cano
    if gasto > 0:
        if pe: zona = 0.8*_ssv(0.8, 0.96, u) + 0.5*(1 - _ssv(0.03, 0.13, u)) + 0.15
        else: zona = 0.5*fr*_ssv(0.0, 0.05, v)*(1 - _ssv(0.22, 0.34, v)) + 0.5*_ssv(0.85, 0.99, v) + 0.22
        esf = _ssv(0.45, 0.9, zona*gasto*1.2 + 0.45*fbm(3, 4, 7))
        claro = base*0.5 + _np.array([0.74, 0.68, 0.58])*0.5
        col = col*(1 - 0.55*esf[..., None]) + claro[None, None, :]*(0.55*esf[..., None])
        if pe: linha = _np.exp(-((((u*26.0) % 1.0) - 0.5)/0.12)**2)*_ssv(0.6, 0.64, u)*(1 - _ssv(0.72, 0.76, u))*_np.exp(-((v - 0.25)/0.1)**2)
        elif vinco:
            zb_, H_, zc_, P_ = vinco; z_ = zb_ + v*H_; th = 2*_np.pi*u
            fa = (z_ - zc_)/P_ + (1.3*_np.sin(2*th + 0.7) + 0.6*_np.sin(5*th))/(2*_np.pi)
            kv = _ssv(zc_, zc_ + 0.015, z_)*(1 - _ssv(zc_ + 0.06, zc_ + 0.09, z_))
            linha = _np.exp(-((((fa - 0.75 + 0.5) % 1.0) - 0.5)/0.1)**2)*kv*(0.45 + 0.55*fr)
        else: linha = 0*u
        col = col*(1 - 0.4*gasto*linha)[..., None]
    if not pe: col = col*(1 - 0.2*(1 - _ssv(0.0, 0.07, v)))[..., None]                       # poeira no pé do cano
    def pinta(a, n_): a[..., :3] = _np.clip(col, 0, 1)
    return _imagem(nome, n, pinta)
def _caixa1(c, t, chanfro, R):
    """caixa com chanfro de um segmento (fivela, passador): leve, e lisa o bastante com sombreado suave"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); _xf(bm, Matrix.Diagonal((*t, 1)))
    if chanfro > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=chanfro, segments=1, profile=0.5, affect='EDGES')
    _xf(bm, R.to_4x4()); _xf(bm, Matrix.Translation(c)); return bm
def _mi(bm, i):
    for f_ in bm.faces: f_.material_index = i
    return bm

# ---------------- forma da bota: perna + calça enfiada, por altura relativa na canela (u: 0 = tornozelo, 1 = joelho) ----------------
# (u, meia largura x, meia profundidade y, recuo do centro para trás) — homem no quadro de 1,75 m; mulher × 0,93
_FORMA = ((-0.15, 0.041, 0.048, 0.004), (0.05, 0.040, 0.047, 0.004), (0.18, 0.040, 0.046, 0.005), (0.36, 0.046, 0.052, 0.009),
          (0.58, 0.053, 0.058, 0.012), (0.78, 0.053, 0.057, 0.010), (0.92, 0.052, 0.055, 0.007), (1.1, 0.053, 0.054, 0.004))
def _forma_u(u):
    if u <= _FORMA[0][0]: return _FORMA[0][1:]
    for a_, b_ in zip(_FORMA, _FORMA[1:]):
        if u <= b_[0]:
            k = _ssc(a_[0], b_[0], u); return tuple(x + (y - x)*k for x, y in zip(a_[1:], b_[1:]))
    return _FORMA[-1][1:]

class _Perna:
    """medidas de uma perna para o calçado: eixo da canela, centro da forma em cada altura e raio da forma em cada direção"""
    def __init__(s, lado, escala=1.0):
        s.lado = lado; s.sx = 1 if lado == 'L' else -1
        b_ = rig.data.bones['canela.' + lado]; s.kh = rig.matrix_world @ b_.head_local; s.kt = rig.matrix_world @ b_.tail_local
        s.L = s.kh.z - s.kt.z; s.esc = escala
        te = bpy.data.objects.get('tenis.' + lado); s.tenis = te
        s.TV = [te.matrix_world @ v.co for v in te.data.vertices] if te else []
        s.ztenis = max((p.z for p in s.TV), default=s.kt.z + 0.03)
        # o centro da pele que sobrou no tornozelo (o eixo do osso passa perto do lado de dentro)
        pk = [corpo.matrix_world @ v.co for v in corpo.data.vertices]
        pk = [p for p in pk if s.kt.z < p.z < s.kt.z + 0.1 and (p.x - s.kt.x)**2 + (p.y - s.kt.y)**2 < 0.07**2]
        s.ox = max(-0.012, min(0.012, (min(p.x for p in pk) + max(p.x for p in pk))/2 - s.kt.x)) if len(pk) > 8 else 0.0
    def u(s, z): return (z - s.kt.z)/max(1e-6, s.L)
    def eixo(s, z):
        t = max(-0.2, min(1.0, (s.kh.z - z)/max(1e-6, s.L))); p = s.kh.lerp(s.kt, t); return Vector((p.x, p.y, z))
    def centro(s, z):
        e = s.eixo(z); a, b, rec = _forma_u(s.u(z)); k = 1 - _ssc(s.kt.z + 0.1, s.kt.z + 0.2, z)
        return Vector((e.x + s.ox*k, e.y + rec*s.esc, z))
    def raio(s, z, ang):
        a, b, rec = _forma_u(s.u(z)); a *= s.esc; b *= s.esc
        return 1.0/math.sqrt((math.cos(ang)/a)**2 + (math.sin(ang)/b)**2)
    def raio_eixo(s, z, ang, folga=0.003):
        """raio de dentro da forma da bota medido do eixo da perna (joelho → tornozelo) na direção ang; com a pele sob a calça
           (atributo 'pele_sob'), nunca menos que a perna + 6 mm de pano + folga"""
        e = s.eixo(z); c = s.centro(z); a, b, rec = _forma_u(s.u(z)); a *= s.esc; b *= s.esc
        dx, dy = math.cos(ang), math.sin(ang); qx, qy = e.x - c.x, e.y - c.y
        al = dx*dx/a**2 + dy*dy/b**2; be = 2*(qx*dx/a**2 + qy*dy/b**2); ga = qx*qx/a**2 + qy*qy/b**2 - 1
        t = (-be + math.sqrt(max(0.0, be*be - 4*al*ga)))/(2*al)
        t += s.larg(z, math.atan2(e.y + dy*t - c.y, e.x + dx*t - c.x)) if hasattr(s, 'larg') else 0.0
        if 'raio_pele' in globals():
            rp = raio_pele(s.lado, z, ang)
            if rp is not None: t = max(t, rp + 0.006 + folga)
        return t
    def polar(s, p):
        c = s.centro(p.z); d = Vector((p.x - c.x, p.y - c.y)); return c, d, d.length, math.atan2(d.y, d.x)

def _lados(ob):
    """perna de cada vértice da calça pelos pesos (.L / .R): pano de uma perna que cruza o meio continua dela"""
    gl = {g.index: g.name[-2:] for g in ob.vertex_groups}; out = []
    for v in ob.data.vertices:
        wl = sum(g.weight for g in v.groups if gl.get(g.group) == '.L'); wr = sum(g.weight for g in v.groups if gl.get(g.group) == '.R')
        out.append('L' if wl > wr + 1e-4 else 'R' if wr > wl + 1e-4 else ('L' if v.co.x > 0 else 'R'))
    return out
LADO_CALCA = []
def _w_pe(pn, z):                                                                        # peso do pé no cano e na calça enfiada
    return 1 - _ssc(pn.kt.z + 0.008, pn.kt.z + 0.08, z)
def _repesa(ob, i, novo, k):
    """pesos do vértice i de ob: mistura (1-k)·os de agora + k·novo"""
    v = ob.data.vertices[i]; gn = {g.index: g.name for g in ob.vertex_groups}
    orig = {gn[g.group]: g.weight for g in v.groups}
    for n_ in set(orig) | set(novo):
        w = orig.get(n_, 0.0)*(1 - k) + novo.get(n_, 0.0)*k; g = ob.vertex_groups.get(n_) or ob.vertex_groups.new(name=n_)
        if w > 1e-4: g.add([i], w, 'REPLACE')
        elif n_ in orig: g.remove([i])

def _tenis_vira(lado, mats, tira=('tenis_cadarco', 'tenis_lingua'), mi_face=None):
    """o tênis-base vira o pé do calçado: troca os materiais (nome do material do tênis -> material novo), apaga as faces dos
       materiais em 'tira' e repinta faces por mi_face(centro, nome do material) -> material novo ou None"""
    te = bpy.data.objects.get('tenis.' + lado)
    if not te: return None
    me = te.data; nomes = [m_.name if m_ else '' for m_ in me.materials]
    bm = bmesh.new(); bm.from_mesh(me)
    sai = [f_ for f_ in bm.faces if nomes[f_.material_index] in tira]
    if sai:
        bmesh.ops.delete(bm, geom=sai, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    extra = {}
    if mi_face:
        for f_ in bm.faces:
            m_ = mi_face(te.matrix_world @ f_.calc_center_median(), nomes[f_.material_index])
            if m_ is not None:
                if m_.name not in extra: extra[m_.name] = len(nomes) + len(extra); me.materials.append(m_)
                f_.material_index = extra[m_.name]
    bm.to_mesh(me); bm.free(); me.update()
    for i, n_ in enumerate(nomes):
        if n_ in mats: me.materials[i] = mats[n_]
    return te

# ======================================== bota ========================================
_ALT_CANO = {'alto': None, 'medio': 0.5, 'médio': 0.5, 'baixo': 0.09}
BOTAS = {}
def bota(cor='4E3626', cano='alto', calca='dentro', folga=0.003, esp=0.0045, largura=1.0, frente=0.0, costas=0.0,
         boca='reta', boca_alt=0.045, cor_boca=None, pelo=False, abre=0.012,
         tiras=(), cor_tira=None, larg_tira=0.022, fivela='A9ABAE',
         cadarco=False, cor_cadarco='C8B898', cor_lingua=None,
         gasto=0.0, acolchoada=0.0, funil=None, textura=True, entra=0.06, fofo=0.006, corta=True, cor_sola='1E1712', cor_vira=None, cor_forro=None, pe_borracha=0.0, cor_borracha=None, nome='bota',
         boca_confere=0.0):
    """bota por cima da calça.
       cano: 'alto' (abaixo do joelho), 'medio' (meia canela), 'baixo' (tornozelo) ou altura do topo acima do tornozelo (m);
       calca: 'dentro' (enfiada, por calca_na_bota: entra/fofo/corta vão para lá) ou 'fora' (a barra cai por cima do cano);
       frente / costas: quanto o topo sobe na frente / desce atrás (m); boca: 'reta', 'aberta' (alarga abre m) ou 'dobrada'
       (dobra de boca_alt m na cor cor_boca; pelo=True: dobra de pelúcia grossa); tiras: alturas (0 = pé do cano, 1 = topo)
       ou (altura, inclinação em m: a frente desce) de tiras em volta do cano, com fivela (cor hex, None = sem fivela);
       cadarco: bota de amarrar (ilhoses, cadarço cruzado e laço na frente, língua); gasto 0..1: couro gasto (manchas claras,
       vincos no tornozelo); acolchoada: altura dos gomos (m) de bota de neve; pe_borracha: altura da borracha do pé (m);
       boca_confere: na conferência final (calça dentro da parede de dentro), quanto acima do topo do cano ainda conta (m)."""
    perfil_f = OPC.get('perfil', 'homem') == 'mulher'
    global LADO_CALCA
    if len(LADO_CALCA) != len(cal.data.vertices): LADO_CALCA = _lados(cal)
    LC = LADO_CALCA
    esc = largura*(0.93 if perfil_f else 1.0)
    cor_boca = cor_boca or _tom(cor, 0.72); cor_tira = cor_tira or _tom(cor, 0.78); cor_forro = cor_forro or _tom(cor, 0.55)
    cor_vira = cor_vira or _tom(cor, 0.6); cor_lingua = cor_lingua or _tom(cor, 0.85)
    pernas = {l: _Perna(l, esc) for l in ('L', 'R')}; pL = pernas['L']
    zb0 = pL.ztenis - 0.016; h0 = _ALT_CANO.get(cano, cano) if isinstance(cano, str) else float(cano)
    zt0 = (pL.kh.z - 0.055) if h0 is None else (pL.kt.z + (h0*pL.L if cano in ('medio', 'médio') else h0))
    VIN = (zb0, zt0 - zb0, pL.kt.z + 0.015, 0.017)
    MT = {'couro': _mat(nome + '_couro', cor, 0.62, img=_tex_couro(nome + '_couro', cor, gasto, vinco=VIN)) if textura else _mat(nome + '_couro', cor, 0.62), 'forro': _mat(nome + '_forro', cor_forro, 0.85),
          'boca': _mat(nome + '_boca', cor_boca, 0.95 if pelo else 0.65), 'gasto': _mat(nome + '_gasto', _mist(cor, 'C2B49C', 0.2), 0.82),
          'tira': _mat(nome + '_tira', cor_tira, 0.6), 'metal': _mat(nome + '_fivela', fivela or '6A6A6E', 0.32, 0.85),
          'cadarco': _mat(nome + '_cadarco', cor_cadarco, 0.9), 'lingua': _mat(nome + '_lingua', cor_lingua, 0.7)}
    ORD = list(MT); IM = {k: i for i, k in enumerate(ORD)}; MATS = [MT[k] for k in ORD]
    NA = 36; ANG = [2*math.pi*j/NA for j in range(NA)]
    TF = -math.pi/2                                                                     # frente (-Y)
    res = {}
    if not cal or not cal.data.vertices: return res
    # ---- alturas: pé do cano (um pouco abaixo da gola do tênis) e topo em cada direção ----
    for lado, pn in pernas.items():
        pn.zb = pn.ztenis - 0.016
        h_ = _ALT_CANO.get(cano, cano) if isinstance(cano, str) else float(cano)
        pn.zt = (pn.kh.z - 0.055) if h_ is None else (pn.kt.z + (h_*pn.L if h_ <= 0.6 and cano in ('medio', 'médio') else h_))
        dl = 0.013/max(0.03, pn.raio(pn.zt, TF))                                        # meia abertura da língua (rad)
        def zt_ang(a_, pn=pn, dl=dl):
            fr, bk = max(0.0, -math.sin(a_)), max(0.0, math.sin(a_))
            z_ = pn.zt + frente*fr**1.5 + costas*bk**1.5
            if cadarco: z_ += 0.012*(1 - _ssc(dl*0.8, dl*1.8, abs((a_ - TF + math.pi) % (2*math.pi) - math.pi)))   # língua acima da boca
            return z_
        pn.zt_a = zt_ang; pn.dl = dl
        pn.ZT = [zt_ang(a_) for a_ in ANG]
    # ---- funil da calça acima da boca: mais comprido quanto mais larga a calça (calça larga afunila desde a panturrilha);
    #      o alto do cano alarga um pouco onde o funil passaria de ~19° (calça larga no joelho) ----
    for lado, pn in pernas.items():
        ex = [0.0]*NA
        for i_, p in enumerate(PV):
            if LC[i_] != lado: continue
            c, d, r, a_ = pn.polar(p); j = int(round(a_/(2*math.pi)*NA)) % NA
            if pn.ZT[j] + 0.04 < p.z < pn.ZT[j] + 0.12 and r < 0.2: ex[j] = max(ex[j], r - pn.raio(pn.ZT[j], ANG[j]))
        pn.HF = funil or max(0.07, min(0.16, sorted(ex)[NA//2]/0.3))
        HF = pn.HF; W = [0.0]*NA
        for i_, p in enumerate(PV):
            if LC[i_] != lado: continue
            c, d, r, a_ = pn.polar(p); j = int(round(a_/(2*math.pi)*NA)) % NA
            if pn.ZT[j] + 0.5*HF < p.z < pn.ZT[j] + HF and r < 0.2: W[j] = max(W[j], r - HF*0.35 - pn.raio(pn.ZT[j], ANG[j]))
        wmax = 0.02 if pn.zt > pn.kt.z + 0.5*pn.L else 0.008
        W = [max(0.0, min(wmax, w)) for w in W]
        for _ in range(3): W = [max(W[j], (W[j - 1] + W[(j + 1) % NA])/2) for j in range(NA)]
        if boca == 'aberta': W = [w + abre for w in W]
        pn.W = W
        def larg(z_, a_, pn=pn):                                                        # alargamento na altura z_ (só no terço de cima)
            j = int(round(a_/(2*math.pi)*NA)) % NA; zt_ = pn.ZT[j]
            return pn.W[j]*_ssc(zt_ - 0.35*(zt_ - pn.zb), zt_, z_)
        pn.larg = larg
    # ---- calça enfiada: calca_na_bota (camadas/calcas.py, a camada da calça) aperta a perna dentro da forma da bota menos a folga,
    #      corta o pedaço escondido no fundo, prende o resto à canela e faz o funil (comprido quando a calça é larga) acima da boca;
    #      perto do tornozelo os pesos da calça viram os mesmos do cano (canela + pé), para os dois dobrarem juntos ----
    if calca == 'dentro':
        if 'calca_na_bota' not in globals():
            exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'camadas', 'calcas.py')).read(), globals())
        for lado, pn in pernas.items():
            calca_na_bota(topo_abs=max(pn.ZT), raio=lambda l_, z_, a_, pn=pn: pn.raio_eixo(z_, a_, folga), lados=lado, folga=folga, boca=0.004,
                          entra=entra, sobe=pn.HF, fofo=fofo, prende=True, corta=corta)
        LADO_CALCA = _lados(cal); LC = LADO_CALCA
        for v in cal.data.vertices:
            for lado, pn in pernas.items():
                if LC[v.index] == lado and v.co.z < min(max(pn.ZT), pn.kt.z + 0.08):
                    wp = _w_pe(pn, v.co.z); _repesa(cal, v.index, {'canela.' + lado: 1 - wp, 'pe.' + lado: wp}, 1.0)
        cal.data.update(); PV[:] = [v.co.copy() for v in cal.data.vertices]
    # ---- cano: raios de fora para dentro sobre calça (apertada), pele e tênis; + folga ----
    bvh_cal = _bvh_obs([cal]); bvh_cor = _bvh_obs([corpo])
    for lado, pn in pernas.items():
        bvh_te = _bvh_obs([pn.tenis]) if pn.tenis else None
        K = max(7, int(math.ceil((pn.zt - pn.zb)/0.02))) + 1
        FK = [k/(K - 1) for k in range(K)]
        RIN = [[0.0]*NA for _ in range(K)]; ZK = [[0.0]*NA for _ in range(K)]
        for j, a_ in enumerate(ANG):
            dv = Vector((math.cos(a_), math.sin(a_), 0.0))
            for k, f in enumerate(FK):
                z_ = pn.zb + (pn.ZT[j] - pn.zb)*f; ZK[k][j] = z_; c = pn.centro(z_)
                rf = pn.raio(z_, a_) + pn.larg(z_, a_)
                rl = rf*1.25 + 0.012
                if z_ < pn.zb + 0.03 and math.sin(a_) > -0.35: rl = max(rl, 0.1)          # embaixo, atrás e dos lados: abraça o calcanhar do tênis
                rh = 0.0; hz = 0.5*(pn.zt - pn.zb)/(K - 1)
                for bv in ((bvh_cal, bvh_cor, bvh_te) if calca == 'dentro' else (bvh_cor, bvh_te)):
                    if bv is None: continue
                    for dz in (-hz, 0.0, hz):                                            # a faixa entre anéis inteira, e ±3°
                        zz = min(max(z_ + dz, pn.zb), pn.ZT[j]); cz = pn.centro(zz)
                        for da in (-0.05, 0.0, 0.05):
                            d2 = Vector((math.cos(a_ + da), math.sin(a_ + da), 0.0))
                            h_ = bv.ray_cast(cz + d2*rl, -d2, rl)
                            if h_[0] is not None: rh = max(rh, (rl - h_[3])*math.cos(da))
                fk = folga if z_ > pn.zb + 0.02 else 0.0012 + (folga - 0.0012)*(z_ - pn.zb)/0.02
                RIN[k][j] = (rh + fk) if rh > 0 else rf
                if calca != 'dentro': RIN[k][j] = max(rh + fk, rf - 0.008)                    # por baixo da calça: cano justo
        for k in range(K):                                                                # sem reentrâncias (convexo em volta), sem degrau na vertical
            for _ in range(3): RIN[k] = [max(RIN[k][j], (RIN[k][j - 1] + RIN[k][(j + 1) % NA])/2) for j in range(NA)]
        for _ in range(2):
            for k in range(1, K - 1):
                for j in range(NA): RIN[k][j] = max(RIN[k][j], (RIN[k - 1][j] + RIN[k + 1][j])/2)
        pn.RIN, pn.ZK, pn.K = RIN, ZK, K
        def rin(z_, j, pn=pn):                                                           # raio interno no ângulo j, altura z_ (interpolado)
            ZKj = [pn.ZK[k][j] for k in range(pn.K)]
            if z_ <= ZKj[0]: return pn.RIN[0][j]
            for k in range(pn.K - 1):
                if z_ <= ZKj[k + 1]: t_ = (z_ - ZKj[k])/max(1e-6, ZKj[k + 1] - ZKj[k]); return pn.RIN[k][j]*(1 - t_) + pn.RIN[k + 1][j]*t_
            return pn.RIN[-1][j]
        pn.rin = rin
        # ---- perfil em cada ângulo: parede de dentro (forro) para cima, borda, dobra, parede de fora (couro) para baixo ----
        perfis = []; segs = None
        zt_f0 = min(pn.ZT) - (boca_alt + 0.004 if boca == 'dobrada' else 0.0)
        zv0, zv1 = pn.kt.z + 0.01, pn.kt.z + 0.11; FR = [0.0]; z_ = zt_f0               # parede de fora: densa só onde há vinco ou gomo
        while z_ > pn.zb + 1e-4:
            z_ -= 0.0055 if acolchoada > 0 else 0.0035 if (gasto > 0 and zv0 < z_ < zv1) else 0.012
            FR.append(min(1.0, (zt_f0 - max(z_, pn.zb))/max(1e-6, zt_f0 - pn.zb)))
        if FR[-1] < 1.0: FR.append(1.0)
        for j, a_ in enumerate(ANG):
            dv = Vector((math.cos(a_), math.sin(a_), 0.0))
            P = lambda z_, r_: pn.centro(z_) + dv*r_
            pf, sg = [], []
            for k in range(K): pf.append(P(ZK[k][j], RIN[k][j])); sg.append(IM['forro'])
            zt_ = ZK[-1][j]; rt = RIN[-1][j]
            def r_fora(z_):
                r_ = rin(z_, j) + esp
                if acolchoada > 0:                                                      # gomos da bota de neve
                    fr_ = ((z_ - pn.zb)/acolchoada) % 1.0; r_ += 0.004*math.sin(math.pi*fr_)**0.6
                if gasto > 0:                                                           # vincos do couro no tornozelo (mais na frente)
                    zc = pn.kt.z + 0.015; kv = _ssc(zc, zc + 0.015, z_)*(1 - _ssc(zc + 0.06, zc + 0.09, z_))
                    r_ += 0.0016*gasto*kv*(0.45 + 0.55*max(0.0, -math.sin(a_)))*math.sin(2*math.pi*(z_ - zc)/0.017 + 1.3*math.sin(2*a_ + 0.7) + 0.6*math.sin(5*a_))
                return r_
            if boca == 'dobrada':
                gp = 0.011 if pelo else 0.002; zc = zt_ - boca_alt
                pf.append(P(zt_ + 0.004 + (0.006 if pelo else 0), rt + esp*0.5)); sg.append(IM['boca'])
                NB = 6 if pelo else 3
                for i in range(NB + 1):                                                 # a dobra (pelúcia: ondulada)
                    z_ = zt_ - boca_alt*i/NB; r_ = r_fora(z_) + gp + 0.004*(i/NB)**2
                    if pelo: r_ += 0.0035*math.sin(a_*7 + i*1.9)*math.sin(a_*3 + i)
                    pf.append(P(z_, r_)); sg.append(IM['boca'])
                pf.append(P(zc - 0.001, r_fora(zc) + 0.0006)); sg.append(IM['couro'])
                ztop_f = zc - 0.004
            else:
                pf.append(P(zt_ + esp*0.45, rt + esp*0.5)); sg.append(IM['couro'])
                ztop_f = zt_
            for f_ in FR:
                z_ = ztop_f - (ztop_f - pn.zb)*f_; pf.append(P(z_, r_fora(z_))); sg.append(IM['couro'])
            sg[-1] = IM['couro']                                                        # (o último fecha a borda de baixo)
            perfis.append(pf)
            if segs is None: segs = sg
        zbv, ZTv = pn.zb, pn.ZT
        bm = _varre(perfis, segs, lambda j, m: (j/NA, max(0.0, min(1.0, (perfis[j][m].z - zbv)/max(1e-6, ZTv[j] - zbv)))))
        # língua (bota de amarrar): faixa da frente da parede de fora
        if cadarco:
            for f_ in bm.faces:
                if f_.material_index == IM['couro']:
                    c_ = f_.calc_center_median(); cc = pn.centro(c_.z); a_ = math.atan2(c_.y - cc.y, c_.x - cc.x)
                    if abs((a_ - TF + math.pi) % (2*math.pi) - math.pi) < pn.dl*0.95 and c_.z > pn.zb + 0.008: f_.material_index = IM['lingua']
        pecas = [bm]
        bvh_cano = _BVc.FromBMesh(bm)
        if calca == 'dentro':                                                            # acabamento: a calça dentro da parede de dentro de verdade
            def r_cano(l_, z_, a_, bv=bvh_cano, pn=pn):
                c = pn.eixo(z_); h_ = bv.ray_cast(c, Vector((math.cos(a_), math.sin(a_), 0.0)), 0.3); return h_[3] if h_[0] is not None else None
            calca_na_bota(topo_abs=max(pn.ZT), raio=r_cano, lados=lado, folga=0.0015, boca=boca_confere, so_dentro=True)
        def r_sup(z_, a_, bvs=(bvh_cano,) + ((bvh_te,) if bvh_te else ())):              # raio da superfície de fora (cano ou tênis)
            dv = Vector((math.cos(a_), math.sin(a_), 0.0)); c = pn.centro(z_); rl = 0.16; rr = 0.0
            for bv in bvs:
                h_ = bv.ray_cast(c + dv*rl, -dv, rl)
                if h_[0] is not None: rr = max(rr, rl - h_[3])
            return rr
        # ---- tiras em volta do cano, com fivela do lado de fora ----
        zt_min = min(pn.ZT)
        for it, t_ in enumerate(tiras):
            h_, inc = (t_ if isinstance(t_, (tuple, list)) else (t_, 0.0))
            zh = pn.zb + (zt_min - pn.zb)*h_ if h_ <= 1.0 else h_
            pfs = []
            for j, a_ in enumerate(ANG):
                z_ = zh - inc*max(0.0, -math.sin(a_))**1.2 + inc*0.3*max(0.0, math.sin(a_))
                r_ = max(r_sup(z_ - larg_tira/2, a_), r_sup(z_, a_), r_sup(z_ + larg_tira/2, a_)) + 0.0008
                dv = Vector((math.cos(a_), math.sin(a_), 0.0)); c = pn.centro(z_)
                pfs.append([c + dv*r_ + Vector((0, 0, -larg_tira/2)), c + dv*r_ + Vector((0, 0, larg_tira/2)),
                            c + dv*(r_ + 0.003) + Vector((0, 0, larg_tira/2 - 0.001)), c + dv*(r_ + 0.003) + Vector((0, 0, -larg_tira/2 + 0.001))])
            pecas.append(_varre(pfs, [IM['tira']]*4))
            if fivela:
                af = (0.0 if lado == 'L' else math.pi) - pn.sx*math.radians(22)
                z_ = zh - inc*max(0.0, -math.sin(af))**1.2 + inc*0.3*max(0.0, math.sin(af))
                r_ = max(r_sup(z_ - larg_tira/2, af), r_sup(z_, af), r_sup(z_ + larg_tira/2, af)) + 0.0038
                n_ = Vector((math.cos(af), math.sin(af), 0.0)); up = Vector((0, 0, 1)); tg = n_.cross(up).normalized()
                if tg.dot(Vector((0, -1, 0))) < 0: tg = -tg                              # tg aponta para a frente
                R3 = Matrix((tg, n_, up)).transposed(); c0 = pn.centro(z_) + n_*r_
                wf, hf, bb = 0.024, larg_tira + 0.01, 0.0032
                for dx, dz, sx_, sz_ in ((-wf/2, 0, bb, hf), (wf/2, 0, bb, hf), (0, hf/2, wf + bb, bb), (0, -hf/2, wf + bb, bb)):
                    pecas.append(_mi(_caixa1(c0 + tg*dx + up*dz, (sx_, 0.003, sz_), 0.0008, R3), IM['metal']))
                pecas.append(_mi(_caixa1(c0 + tg*(-wf*0.1) + n_*0.0012, (wf*0.75, 0.0022, 0.0022), 0.0006, R3), IM['metal']))   # pino
                pecas.append(_mi(_caixa1(c0 + tg*(wf/2 + 0.02) - n_*0.0012, (0.04, 0.0028, larg_tira*0.92), 0.001, R3), IM['tira']))   # ponta da tira
                pecas.append(_mi(_caixa1(c0 + tg*(wf/2 + 0.045) - n_*0.0008, (0.007, 0.0045, larg_tira + 0.004), 0.001, R3), IM['tira']))   # passador
        # ---- cadarço: ilhoses dos dois lados da língua, cadarço cruzado e laço no alto ----
        if cadarco:
            zt_f = pn.zt_a(TF) - 0.012; NI = max(3, int((pn.zt - 0.012 - (pn.zb + 0.012))/0.02)) + 1
            ilh = []
            for i in range(NI):
                z_ = pn.zb + 0.012 + (pn.zt - 0.01 - (pn.zb + 0.012))*i/(NI - 1); par = []
                for sl in (-1, 1):
                    a_ = TF + sl*pn.dl; r_ = r_sup(z_, a_, (bvh_cano,)) + 0.0004; n_ = Vector((math.cos(a_), math.sin(a_), 0.0))
                    q = pn.centro(z_) + n_*r_; par.append((q, n_))
                    pecas.append(_mi(_cil(q, 0.0034, 0.0034, 0.0022, 10, _alinha(n_)), IM['metal']))
                ilh.append(par)
            for i in range(NI - 1):
                for sl in (0, 1):
                    (q0, n0), (q1, n1) = ilh[i][sl], ilh[i + 1][1 - sl]
                    zm = (q0.z + q1.z)/2; nm = Vector((math.cos(TF), math.sin(TF), 0)); qm = pn.centro(zm) + nm*(r_sup(zm, TF, (bvh_cano,)) + 0.0035 + 0.001*sl)
                    pts = [q0 + n0*0.0018, qm, q1 + n1*0.0018]; dseg = (pts[2] - pts[0]).normalized()
                    pecas.append(_mi(_fita(pts, 0.0035, 0.0014, nm.cross(dseg).normalized()), IM['cadarco']))
            (qa, na_), (qb, nb_) = ilh[-1]; qm = (qa + qb)/2 + Vector((0, -0.004, 0.003))
            for sl in (-1, 1):                                                           # laço: duas alças e duas pontas
                pecas.append(_mi(_esf(qm + Vector((sl*0.012, -0.002, 0.004)), 0.009, (1.0, 0.35, 0.55), 10), IM['cadarco']))
                pts = [qm + Vector((sl*0.002, -0.002, 0)), qm + Vector((sl*0.008, -0.005, -0.02)), qm + Vector((sl*0.011, -0.006, -0.04))]
                pecas.append(_mi(_fita(pts, 0.0035, 0.0014, Vector((1, 0, 0))), IM['cadarco']))
            pecas.append(_mi(_esf(qm, 0.0045, (1, 0.7, 0.8), 8), IM['cadarco']))
        bm = _junta(*pecas) if len(pecas) > 1 else pecas[0]
        if gasto > 0 and not textura:                                                    # couro gasto sem textura: manchas por face, no tornozelo e na boca
            for f_ in bm.faces:
                if f_.material_index != IM['couro']: continue
                c_ = f_.calc_center_median(); cc = pn.centro(c_.z); fr = max(0.0, -(c_.y - cc.y)/max(1e-6, (c_ - cc).length))
                kz = (0.45*fr + 0.15)*_ssc(pn.kt.z + 0.1, pn.kt.z + 0.03, c_.z) + 0.35*_ssc(zt_min - 0.035, zt_min - 0.005, c_.z)   # dobra do tornozelo, boca
                if kz + 0.45*_ruido_c(c_, 20.0) > 0.8 - 0.3*gasto: f_.material_index = IM['gasto']
        pesos = lambda co, pn=pn, lado=lado: (lambda wp: {'canela.' + lado: 1 - wp, 'pe.' + lado: wp})(_w_pe(pn, co.z))
        ob = _peca_ossos('%s.%s' % (nome, lado), bm, MATS, pesos)
        res[lado] = dict(obj=ob, zb=pn.zb, zt=pn.zt, zt_min=zt_min, perna=pn, calca=calca)
        if calca != 'dentro':                                                            # calça por fora: a barra passa por cima do cano
            nf = 0
            for v in cal.data.vertices:
                p = v.co.copy()
                if LC[v.index] != lado: continue
                c, d, r, a_ = pn.polar(p)
                if r < 1e-6 or r > 0.2 or not (pn.zb - 0.01 < p.z < pn.zt_a(a_) + 0.012): continue
                ro = r_sup(min(max(p.z, pn.zb + 0.002), pn.zt_a(a_) - 0.001), a_, (bvh_cano,)) + 0.003
                if r < ro: v.co = Vector((c.x + d.x*ro/r, c.y + d.y*ro/r, p.z)); PV[v.index] = v.co.copy(); nf += 1
            cal.data.update(); print('%s.%s: calça por fora, %d vértices da barra empurrados para fora do cano' % (nome, lado, nf))
    # ---- o pé da bota: o tênis com materiais de bota (sem cadarço e língua, se não for de amarrar) ----
    MP = {'tenis_cabedal': _mat(nome + '_pe', cor, 0.6, img=_tex_couro(nome + '_pe', cor, gasto, pe=True, n=128)) if textura else MT['couro'], 'tenis_detalhe': _mat(nome + '_contraforte', _tom(cor, 0.8), 0.6),
          'tenis_solado': _mat(nome + '_sola', cor_sola, 0.85), 'tenis_entressola': _mat(nome + '_vira', cor_vira, 0.7),
          'tenis_cadarco': MT['cadarco'], 'tenis_lingua': MT['lingua']}
    MBo = _mat(nome + '_borracha', cor_borracha or _tom(cor, 0.6), 0.8) if pe_borracha > 0 else None
    def mi_pe(c_, n_, pn):
        if n_ in ('tenis_cabedal', 'tenis_detalhe'):
            if MBo and c_.z < pe_borracha: return MBo
            if gasto > 0 and pn.TV and not textura:                                       # bico e calcanhar esfolados (sem textura)
                y0, y1 = min(p.y for p in pn.TV), max(p.y for p in pn.TV)
                kz = 0.6*_ssc(y0 + 0.045, y0 + 0.01, c_.y) + 0.4*_ssc(y1 - 0.03, y1 - 0.005, c_.y)
                if kz + 0.45*_ruido_c(c_, 24.0) > 0.8 - 0.3*gasto: return MT['gasto']
        return None
    for lado in ('L', 'R'): _tenis_vira(lado, MP, () if cadarco else ('tenis_cadarco', 'tenis_lingua'), lambda c_, n_, pn=pernas[lado]: mi_pe(c_, n_, pn))
    BOTAS[nome] = res
    mede_bota(nome)
    return res

def mede_bota(nome='bota', calca_ob=None, quieto=False):
    """vértices de pano_calca fora do cano (na altura do cano) e folga cano–calça; na pose de repouso"""
    res = BOTAS.get(nome, {}); calca_ob = calca_ob or cal; out = {}
    LC = LADO_CALCA if len(LADO_CALCA) == len(calca_ob.data.vertices) else _lados(calca_ob)
    bvh_cal = _bvh_obs([calca_ob])
    for lado, r_ in res.items():
        pn = r_['perna']; ob = r_['obj']
        bvh_b = _bvh_obs([ob]); n_ = fora = 0; piores = []
        for v in calca_ob.data.vertices:
            p = calca_ob.matrix_world @ v.co
            if LC[v.index] != lado: continue
            c, d, r, a_ = pn.polar(p)
            if r < 1e-6 or r > 0.2 or not (pn.zb + 0.004 < p.z < pn.zt_a(a_) - 0.004): continue
            n_ += 1; dv = Vector((d.x/r, d.y/r, 0.0))
            if r_.get('calca', 'dentro') == 'dentro':
                h_ = bvh_b.ray_cast(c, dv, r + 0.05)
                if h_[0] is not None and h_[3] < r - 1e-5: fora += 1; piores.append((r - h_[3], p.z - pn.zb, pn.zt_a(a_) - p.z, math.degrees(a_)))
            else:                                                                        # calça por fora: nenhum vértice dentro da parede de fora
                h_ = bvh_b.ray_cast(c + dv*0.25, -dv, 0.25)
                if h_[0] is not None and 0.25 - h_[3] > r + 1e-5: fora += 1; piores.append((0.25 - h_[3] - r, p.z - pn.zb, pn.zt_a(a_) - p.z, math.degrees(a_)))
        folgas = []
        for k in (range(1, pn.K - 1) if r_.get('calca', 'dentro') == 'dentro' else ()):
            for j in range(len(pn.RIN[k])):
                a_ = 2*math.pi*j/len(pn.RIN[k]); z_ = pn.ZK[k][j]
                if z_ < pn.zb + 0.04: continue                                           # (embaixo o cano abraça o calcanhar do tênis, não a calça)
                dv = Vector((math.cos(a_), math.sin(a_), 0.0)); q = pn.centro(z_) + dv*pn.RIN[k][j]
                h_ = bvh_cal.ray_cast(q, -dv, 0.04)
                if h_[0] is not None: folgas.append(h_[3])
        folgas.sort()
        q_ = lambda f: folgas[min(len(folgas) - 1, int(f*len(folgas)))]*1000 if folgas else float('nan')
        piores.sort(reverse=True)
        out[lado] = dict(n=n_, fora=fora, folga_min=q_(0), folga_med=q_(0.5), folga_p90=q_(0.9), folga_max=q_(1.0), pior=(piores[0][0] if piores else 0)*1000)
        if piores and OPC.get('calcado_diag'): print('   piores (mm, acima do pé do cano, abaixo do topo, ângulo):', [tuple(round(x*1000 if i < 3 else x, 1) for i, x in enumerate(q)) for q in piores[:6]])
        if not quieto:
            print(('%s.%s: calça na altura do cano %d vértices, ' + ('fora do cano' if r_.get('calca', 'dentro') == 'dentro' else 'dentro da parede do cano (calça por fora)') + ' %d (pior %.1f mm); folga cano–calça mín %.1f / mediana %.1f / p90 %.1f / máx %.1f mm')
                  % (nome, lado, n_, fora, out[lado]['pior'], out[lado]['folga_min'], out[lado]['folga_med'], out[lado]['folga_p90'], out[lado]['folga_max']))
    return out

# ======================================== sandália ========================================
# contorno do tênis-base (mesmas tabelas do gerador): t = 0 calcanhar → 1 ponta
_LARG_T = [(0.00, 0.62), (0.05, 0.80), (0.14, 0.88), (0.30, 0.86), (0.45, 0.88), (0.58, 0.98), (0.72, 1.00), (0.84, 0.94), (0.93, 0.76), (0.98, 0.50), (1.00, 0.22)]
_MEIO_T = [(0.00, 0.031), (0.30, 0.027), (0.60, 0.022), (0.85, 0.020), (0.96, 0.022), (1.00, 0.024)]
# pé descalço, por tt = 0 calcanhar → 1 ponta do dedão: (tt, meia largura relativa, altura do peito do pé em m)
_PE_T = [(0.00, 0.48, 0.036), (0.06, 0.60, 0.052), (0.16, 0.62, 0.074), (0.26, 0.66, 0.090), (0.38, 0.77, 0.084), (0.52, 0.88, 0.068),
         (0.66, 0.97, 0.050), (0.76, 1.00, 0.041), (0.80, 0.99, 0.039)]
def _tab(tb, t, i=1):
    if t <= tb[0][0]: return tb[0][i]
    for a_, b_ in zip(tb, tb[1:]):
        if t <= b_[0]: k = _ssc(a_[0], b_[0], t); return a_[i] + (b_[i] - a_[i])*k
    return tb[-1][i]
def _fundo_t(t): return 0.015*max(0.0, (t - 0.80)/0.20)**1.7 + 0.004*max(0.0, (0.05 - t)/0.05)
def _tira_pts(pts, nrms, lado, larg, esp, mi=0):
    """tira de couro ao longo de pontos (com a normal de fora em cada um): largura na direção 'lado', espessura para fora"""
    bm = bmesh.new(); Q = []
    for p_, n_ in zip(pts, nrms):
        w = lado*(larg/2); Q.append([bm.verts.new(p_ - w), bm.verts.new(p_ + w), bm.verts.new(p_ + w + n_*esp), bm.verts.new(p_ - w + n_*esp)])
    for a_, b_ in zip(Q, Q[1:]):
        for k in range(4): bm.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
    bm.faces.new(list(reversed(Q[0]))); bm.faces.new(Q[-1])
    for f_ in bm.faces: f_.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def _pesos_vizinho(fontes):
    """pesos copiados do vértice mais perto entre as fontes [(pontos, pesos)] — a camada segue a de baixo"""
    pts = [p_ for f_ in fontes for p_ in f_[0]]; ws = [w for f_ in fontes for w in f_[1]]
    kd = _KDc(len(pts))
    for i, p_ in enumerate(pts): kd.insert(p_, i)
    kd.balance()
    return lambda co: ws[kd.find(co)[1]]
def _pesos_de(ob, filtro=None):
    gn = {g.index: g.name for g in ob.vertex_groups}; P, W = [], []
    for v in ob.data.vertices:
        co = ob.matrix_world @ v.co
        if filtro and not filtro(co): continue
        w = {gn[g.group]: g.weight for g in v.groups if g.weight > 1e-4}; tot = sum(w.values()) or 1.0
        P.append(co); W.append({k: x/tot for k, x in w.items()})
    return P, W

SANDALIAS = {}
def sandalia(cor='6A4630', cor_sola='3A2618', cor_palmilha=None, fivela='C9A23A', pele=None, tiras_pe=(0.46, 0.66), larg=0.016,
             tornozelo=True, calcanhar=True, laterais=True, unha=None, nome='sandalia'):
    """sandália de tiras: o tênis-base vira solado (borracha) e palmilha (couro, 8 mm mais fina); a perna é cortada reta logo
       acima da borda serrilhada que o gerador deixou no tornozelo e o pé aparece: uma casca só (material 'pele' do corpo, com
       _ref e _ao como a pele) que desce do corte contornando calcanhar e peito do pé até a palmilha, mais dedos com unha
       (cor unha). Tiras de couro no peito do pé (tiras_pe: 0 = calcanhar → 1 = dedos), em volta do tornozelo cobrindo o corte
       (com fivela), atrás do calcanhar e dos lados. Pesos: o pé segue pé e dedos como o tênis; perto do corte, os da pele do
       tornozelo; as tiras copiam os do vértice mais perto da camada de baixo."""
    cor_palmilha = cor_palmilha or _tom(cor, 1.25)
    MP_ = M.get('pele') or bpy.data.materials.get('pele')
    MS = {'pele': MP_, 'couro': _mat(nome + '_couro', cor, 0.6), 'metal': _mat(nome + '_fivela', fivela or '7A6A4A', 0.3, 0.85),
          'unha': _mat(nome + '_unha', unha or _mist(pele or OPC.get('pele', 'C8A088'), 'F2DCD0', 0.45), 0.35)}
    ORD = list(MS); IM = {k: i for i, k in enumerate(ORD)}; MATS = [MS[k] for k in ORD]
    # a faixa de meia que sobrou no tornozelo vira pele (a perna continua até o pé)
    im_ = {m_.name: i for i, m_ in enumerate(corpo.data.materials) if m_}
    if 'meia' in im_ and 'pele' in im_:
        for pg in corpo.data.polygons:
            if pg.material_index == im_['meia']: pg.material_index = im_['pele']
    res = {}
    # corte limpo da perna no tornozelo: a borda que o gerador deixou (faces dentro do tênis apagadas) é serrilhada; corta a
    # pele num plano logo acima do ponto mais alto dela e o pé continua dali (a costura fica sob a tira do tornozelo)
    bmc = bmesh.new(); bmc.from_mesh(corpo.data)
    zbd = [v_.co.z for e in bmc.edges if e.is_boundary for v_ in e.verts if v_.co.z < 0.2]
    ZC = (max(zbd) + 0.004) if zbd else None
    if ZC:
        lv = bmc.verts.layers.int.get('vid'); antes = set(v_.index for v_ in bmc.verts)
        geo = [x for x in list(bmc.verts) + list(bmc.edges) + list(bmc.faces) if (x.co.z if isinstance(x, bmesh.types.BMVert) else min(v_.co.z for v_ in x.verts)) < 0.2]
        bmesh.ops.bisect_plane(bmc, geom=geo, plane_co=(0, 0, ZC), plane_no=(0, 0, 1), clear_inner=True)
        bmesh.ops.delete(bmc, geom=[v_ for v_ in bmc.verts if not v_.link_faces], context='VERTS')
        if lv:
            for v_ in bmc.verts:
                if abs(v_.co.z - ZC) < 1e-6: v_[lv] = -1                                 # vértices novos do corte: sem número do OBJ
        bmc.to_mesh(corpo.data); corpo.data.update()
    bmc.free()
    for lado in ('L', 'R'):
        te = bpy.data.objects.get('tenis.' + lado)
        if not te: continue
        sx = 1 if lado == 'L' else -1; ms = -sx                                        # ms: lado de dentro (dedão) na direção 'lat'
        pb = rig.data.bones['pe.' + lado]; H = rig.matrix_world @ pb.head_local; Tt = rig.matrix_world @ pb.tail_local
        dv = Vector((Tt.x - H.x, Tt.y - H.y, 0)).normalized(); lat = Vector((-dv.y, dv.x, 0)); up = Vector((0, 0, 1))
        nomes = [m_.name if m_ else '' for m_ in te.data.materials]
        sol = [te.matrix_world @ v.co for v in te.data.vertices if (te.matrix_world @ v.co).z < 0.0085]
        ss_ = [(p_ - H).dot(dv) for p_ in sol]; ls_ = [(p_ - H).dot(lat) for p_ in sol]
        s0, s1 = min(ss_), max(ss_); lc = (min(ls_) + max(ls_))/2; hwm = (max(ls_) - min(ls_))/2 - 0.0035
        def C(t): c = H + dv*(s0 + (s1 - s0)*t) + lat*lc; c.z = 0.0; return c
        # ---- o tênis vira solado + palmilha: tira o cabedal, o cadarço e a língua; a palmilha fica 8 mm mais fina ----
        _tenis_vira(lado, {'tenis_solado': _mat(nome + '_sola', cor_sola, 0.85), 'tenis_entressola': _mat(nome + '_palmilha', cor_palmilha, 0.7)},
                    ('tenis_cabedal', 'tenis_detalhe', 'tenis_cadarco', 'tenis_lingua'))
        FIN = 0.008
        def zpalm(t): return _fundo_t(t)*0.35 + _tab(_MEIO_T, t) - FIN               # topo da palmilha
        for v in te.data.vertices:
            p_ = te.matrix_world @ v.co
            if p_.z < 0.0095: continue
            t = max(0.0, min(1.0, ((p_ - H).dot(dv) - s0)/(s1 - s0))); zt_ = _fundo_t(t)*0.35 + _tab(_MEIO_T, t)
            v.co.z -= FIN*_ssc(0.006, zt_, p_.z)
        te.data.update()
        # ---- pé: corpo em seções do calcanhar à base dos dedos ----
        ta, tb = 0.014/(s1 - s0), 1 - 0.018/(s1 - s0); hwf = hwm - 0.006
        def T(tt): return ta + (tb - ta)*tt
        def secao(tt, NR=24, fora=0.0):
            t = T(tt); c = C(t); hw = hwf*_tab(_PE_T, tt) + fora; zb = zpalm(t) - 0.002; zt = _tab(_PE_T, tt, 2) + fora; zm = zb + (zt - zb)*0.32; out = []
            for k in range(NR):
                a = 2*math.pi*k/NR; ca, sa = math.cos(a), math.sin(a)
                xl = hw*math.copysign(abs(ca)**0.6, ca)*(1 - 0.12*max(0.0, sa)**2)
                zz = zm + (zt - zm)*sa**0.85 if sa > 0 else zm - (zm - zb)*abs(sa)**0.35
                out.append(c + lat*xl + up*zz)
            return out
        TT = [0.0, 0.015, 0.04, 0.08] + [0.12 + 0.68*k/13 for k in range(14)]
        bm = bmesh.new(); an = []
        for i, tt in enumerate(TT):
            sec = secao(tt)
            if i < 3:                                                                     # calcanhar redondo
                k = [0.35, 0.72, 0.92][i]; cc = sum(sec, Vector())/len(sec); sec = [cc + (q - cc)*k for q in sec]
            an.append([bm.verts.new(q) for q in sec])
        NR = len(an[0])
        for a0, a1 in zip(an, an[1:]):
            for k in range(NR): bm.faces.new((a0[k], a0[(k + 1) % NR], a1[(k + 1) % NR], a1[k]))
        bm.faces.new(list(reversed(an[0]))); bm.faces.new(an[-1])
        pecas_pe = [bm]
        # dedos: do dedão (lado de dentro) ao mínimo, com unha
        tdb = 0.76; t0 = T(tdb); cb = C(t0); hwb = hwf*_tab(_PE_T, tdb)
        LD = [0.026, 0.0175, 0.0165, 0.0155, 0.0145]; AD = [0.022, 0.0165, 0.0155, 0.0145, 0.0135]; PT = [1.0, 0.975, 0.935, 0.89, 0.835]
        esc_ = 2*hwb*1.02/sum(LD); LD = [w*esc_ for w in LD]; acum = 0.0; unhas = []
        for i in range(5):
            l_ = ms*(hwb - acum - LD[i]/2); acum += LD[i]
            tp = T(PT[i]); comp = (tp - t0)*(s1 - s0) + 0.012
            dr = (dv*math.cos(math.radians(4*(i - 1)*-ms)) + lat*math.sin(math.radians(4*(i - 1)*-ms))).normalized()   # leque
            zb = zpalm(T(tdb + (PT[i] - tdb)*0.6)) - 0.001
            cc = cb + lat*l_ + dr*(comp/2 - 0.012) + up*(zb + AD[i]/2)
            R3 = Matrix((dr, dr.cross(up).normalized()*-1, up)).transposed()
            b_ = _esf(Vector(), 0.5, (comp, LD[i]*0.98, AD[i]), 12); _xf(b_, R3.to_4x4()); _xf(b_, Matrix.Translation(cc)); pecas_pe.append(b_)
            un = cc + dr*(comp*0.33) + up*(AD[i]*0.42)
            b_ = _esf(Vector(), 0.5, (comp*0.28, LD[i]*0.66, AD[i]*0.16), 8); _xf(b_, R3.to_4x4()); _xf(b_, Matrix.Translation(un)); unhas.append(b_)
        bml = pecas_pe[0]; dedos = pecas_pe[1:]
        # ---- pé numa casca só: anéis horizontais em volta do tornozelo, do corte da perna até a palmilha; em cada direção o
        #      raio é o maior entre a perna (que desce e afina para dentro do pé) e o contorno do pé (seções acima), alisado ----
        bd = []
        bmc = bmesh.new(); bmc.from_mesh(corpo.data)
        for e in bmc.edges:
            if e.is_boundary:
                for v_ in e.verts:
                    q = corpo.matrix_world @ v_.co
                    if q.z < 0.2 and q.x*sx > 0 and (q - H).length < 0.12: bd.append(q)
        bmc.free()
        NA_ = 64
        if len(bd) > 8:
            cA = sum(bd, Vector())/len(bd); rr = [0.0]*NA_; ZCUT = max(q.z for q in bd)
            for q in bd:
                a_ = math.atan2(q.y - cA.y, q.x - cA.x); j = int(((a_/(2*math.pi)) % 1.0)*NA_) % NA_
                rr[j] = max(rr[j], math.hypot(q.x - cA.x, q.y - cA.y))
            for _ in range(NA_):                                                         # setores sem ponto: o vizinho
                rr = [rr[j] if rr[j] > 0 else rr[j - 1] for j in range(NA_)]
            rr = [(rr[j - 1] + 2*rr[j] + rr[(j + 1) % NA_])/4 for j in range(NA_)]
        else:
            cA = H.copy(); ZCUT = ZC or 0.1; rr = [0.035]*NA_
        bvh_l = _BVc.FromBMesh(bml)
        zlo = min(zpalm(t) for t in (0.0, 0.3, 0.6, 0.9)) + 0.001
        ZR = [ZCUT + 0.008, ZCUT + 0.003, ZCUT] + [ZCUT - (ZCUT - zlo)*((k + 1)/18)**1.15 for k in range(18)]
        RR = []
        for z_ in ZR:
            lin = []
            for j in range(NA_):
                a_ = 2*math.pi*(j + 0.5)/NA_; d_ = Vector((math.cos(a_), math.sin(a_), 0)); o_ = Vector((cA.x, cA.y, z_))
                dz = ZCUT - z_
                rp = rr[j] - (0.0035 if dz < -0.006 else 0.001 if dz < 0 else 0.0)
                if dz > 0: rp = rr[j]*(1 - 0.05*min(1.0, dz/0.03) - 0.5*_ssc(0.03, 0.07, dz))   # a perna desce e afina para dentro do pé
                h_ = bvh_l.ray_cast(o_ + d_*0.25, -d_, 0.25); rl_ = (0.25 - h_[3]) if h_[0] is not None else 0.0
                lin.append(max(rp, rl_) if dz > -0.001 else rp)
            RR.append(lin)
        for _ in range(3):                                                               # alisa o vinco perna–pé (sem mexer no anel do corte)
            N2 = [r_[:] for r_ in RR]
            for k in range(3, len(ZR) - 1):
                for j in range(NA_): N2[k][j] = (RR[k - 1][j] + 2*RR[k][j] + RR[k + 1][j])/4*0.6 + (RR[k][j - 1] + RR[k][(j + 1) % NA_])/2*0.4
            RR = N2
        pfs = [[Vector((cA.x, cA.y, z_)) + Vector((math.cos(2*math.pi*(j + 0.5)/NA_), math.sin(2*math.pi*(j + 0.5)/NA_), 0))*RR[k][j] for k, z_ in enumerate(ZR)]
               + [Vector((cA.x, cA.y, zlo))] for j in range(NA_)]
        bml.free()
        bmp = _junta(_varre(pfs, [IM['pele']]*len(pfs[0])), *dedos); _mi(bmp, IM['pele'])
        # pesos: pé e dedos como o tênis; o tubo, do vértice mais perto da pele do tornozelo
        def w_pe(co):
            w = max(0.0, min(1.0, ((co - Tt).dot(dv) + 0.015)/0.03)); w = w*w*(3 - 2*w)
            return {'pe.' + lado: 1 - w, 'dedos.' + lado: w} if w > 0 else {'pe.' + lado: 1.0}
        Pc, Wc = _pesos_de(corpo, lambda q: q.z < 0.3 and q.x*sx > 0 and (q - H).length < 0.2)
        viz_pele = _pesos_vizinho([(Pc, Wc)])
        def w_tubo(co):
            k = _ssc(ZCUT - 0.04, ZCUT - 0.005, co.z); wa = viz_pele(co); wb = {'pe.' + lado: 1.0}
            return {n_: wa.get(n_, 0)*k + wb.get(n_, 0)*(1 - k) for n_ in set(wa) | set(wb)}
        partes = [bmp, _mi(_junta(*unhas), IM['unha'])]
        # ---- tiras ----
        bvh_pe = _BVc.FromBMesh(bmp)
        bvh_co = _bvh_obs([corpo], lambda q: q.z < 0.3 and q.x*sx > 0)
        def sup(o, d, rl=0.12, bvs=(bvh_pe, bvh_co)):                                   # ponto da superfície de fora, vindo de o + d·rl
            best = None
            for bv in bvs:
                h_ = bv.ray_cast(o + d*rl, -d, rl)
                if h_[0] is not None and (best is None or h_[3] < best[1]): best = (h_[0], h_[3])
            return best[0] if best else None
        tiras = []
        for tt in tiras_pe:                                                              # por cima do peito do pé, de um lado da palmilha ao outro
            t = T(tt); c = C(t); hw = hwf*_tab(_PE_T, tt); pts, nrs = [], []
            for k in range(15):
                a = math.radians(-12 + 204*k/14); d_ = (lat*math.cos(a) + up*math.sin(a)).normalized()
                q = sup(c + up*(zpalm(t) + 0.02), d_, 0.1, (bvh_pe,))
                if q is None: continue
                pts.append(q + d_*0.0012); nrs.append(d_)
            if len(pts) > 4: tiras.append(_tira_pts(pts, nrs, dv, larg, 0.0028, IM['couro']))
        if tornozelo:                                                                    # em volta do tornozelo, com fivela do lado de fora
            zt_ = ZCUT + 0.0035; cA2 = Vector((cA.x, cA.y, zt_)) if len(bd) > 8 else H + up*0.03; pfs = []
            for j in range(36):
                a_ = 2*math.pi*j/36; d_ = Vector((math.cos(a_), math.sin(a_), 0)); rs = []
                for dz in (-larg*0.4, 0.0, larg*0.4):
                    q = sup(cA2 + up*dz, d_, 0.1)
                    if q is not None: rs.append(math.hypot(q.x - cA2.x, q.y - cA2.y))
                r_ = (max(rs) if rs else 0.04) + 0.0012
                pfs.append([cA2 + d_*r_ - up*larg*0.4, cA2 + d_*r_ + up*larg*0.4, cA2 + d_*(r_ + 0.0028) + up*(larg*0.4 - 0.0008), cA2 + d_*(r_ + 0.0028) - up*(larg*0.4 - 0.0008)])
            tiras.append(_varre(pfs, [IM['couro']]*4))
            if fivela:
                n_ = lat*sx; q = sup(cA2, n_, 0.1); r0 = (q - cA2).length if q else 0.04
                tg = dv; R3 = Matrix((tg, n_, up)).transposed(); c0 = cA2 + n_*(r0 + 0.0042)
                wf, hf, bb = 0.014, larg*0.8 + 0.006, 0.0025
                for dx, dz, sx_, sz_ in ((-wf/2, 0, bb, hf), (wf/2, 0, bb, hf), (0, hf/2, wf + bb, bb), (0, -hf/2, wf + bb, bb)):
                    tiras.append(_mi(_caixa1(c0 + tg*dx + up*dz, (sx_, 0.0025, sz_), 0.0006, R3), IM['metal']))
                tiras.append(_mi(_caixa1(c0 + tg*(wf/2 + 0.012) - n_*0.001, (0.024, 0.0026, larg*0.72), 0.0008, R3), IM['couro']))
            if calcanhar or laterais:                                                    # tiras do calcanhar e dos lados até a do tornozelo
                ini = []
                if calcanhar: ini.append((T(0.0), 0.0, -dv))
                if laterais: ini += [(T(0.3), sl, lat*sl) for sl in (1, -1)]
                for t, sl, dd in ini:
                    c = C(t); hw = hwf*_tab(_PE_T, (t - ta)/(tb - ta))
                    p0 = c + lat*(sl*hw) + up*zpalm(t) + dd*0.004
                    alvo = cA2 + (dd if sl == 0 else (dd*0.6 - dv*0.8).normalized())*0.05
                    pts, nrs = [], []
                    for k in range(10):
                        f = k/9; q0 = p0.lerp(alvo, f); q0.z = p0.z + (zt_ - p0.z)*f
                        dh = Vector((q0.x - cA2.x, q0.y - cA2.y, 0)).normalized() if f > 0.5 else (dd if sl == 0 else (dd*0.85 - dv*0.15)).normalized()
                        q = sup(Vector((cA2.x, cA2.y, q0.z)) if f > 0.5 else q0 - dh*0.03, dh, 0.12)
                        if q is None: continue
                        pts.append(q + dh*0.0012); nrs.append(dh)
                    if len(pts) > 3:
                        dseg = (pts[-1] - pts[0]).normalized(); lado_ = nrs[len(nrs)//2].cross(dseg).normalized()
                        tiras.append(_tira_pts(pts, nrs, lado_, larg*0.85, 0.0026, IM['couro']))
        bmz = _junta(*tiras) if tiras else None
        # ---- malhas: pé (pele, dedos, unhas, tubo) e tiras, deformadas pelo esqueleto ----
        def w_pe_tubo(co): return w_tubo(co) if (len(bd) > 8 and co.z > ZCUT - 0.06 and (Vector((co.x, co.y, 0)) - Vector((cA.x, cA.y, 0))).length < 0.06 and co.z > zpalm(0.2) + 0.03) else w_pe(co)
        bmf = _junta(*partes)
        obp = _peca_ossos('%s_pe.%s' % (nome, lado), bmf, MATS, w_pe_tubo)
        me_ = obp.data; me_.attributes.new('_ref', 'FLOAT_VECTOR', 'POINT'); me_.attributes.new('_ao', 'FLOAT', 'POINT')
        at, ao = me_.attributes['_ref'], me_.attributes['_ao']                           # (buscar de novo: criar um atributo invalida a referência ao anterior)
        for v in me_.vertices:                                                           # como a pele do corpo: posição de referência e sombra de contato
            at.data[v.index].vector = (v.co.x, v.co.z, -v.co.y)
            t = max(0.0, min(1.0, ((v.co - H).dot(dv) - s0)/(s1 - s0))); ao.data[v.index].value = 0.62 + 0.38*_ssc(zpalm(t), zpalm(t) + 0.018, v.co.z)
        obt = None
        if bmz:
            Pp, Wp = _pesos_de(obp); viz = _pesos_vizinho([(Pp, Wp), (Pc, Wc)])
            obt = _peca_ossos('%s_tiras.%s' % (nome, lado), bmz, MATS, viz)
        res[lado] = dict(pe=obp, tiras=obt, zcorte=ZCUT)
        print('%s.%s: pé %d vértices, tiras %d vértices, borda do tornozelo em z %.3f' % (nome, lado, len(obp.data.vertices), len(obt.data.vertices) if obt else 0, ZCUT))
    SANDALIAS[nome] = res
    return res
