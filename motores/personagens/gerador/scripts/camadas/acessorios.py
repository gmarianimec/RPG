# ---------------- camada de acessórios (cintos, alças, pendurados, mochila, avental, colares) ----------------
# Executado por um figurino depois do figurino_comum.py (exec no mesmo namespace: bpy, rig, corpo, PANOS, cena, M, Vector, ...).
# Quadro de 1,75 m, Z para cima, frente = -Y, esquerda do personagem = +X; roda na pose de repouso, antes da animação.
# Cada peça ASSENTA na camada mais externa que estiver por baixo — camiseta, calça, outra camada da lista CAMADAS ou uma peça
# feita antes (a segunda alça do X passa por cima da primeira; a bolsa encosta no cinto) — e sai como malha com esqueleto:
# cada vértice leva os pesos de osso do ponto da superfície onde encosta, então anda junto com o pano por baixo e a folga
# fica constante na animação. Peças rígidas (fivela, cápsula, martelo, mochila) levam um peso só: a média da região de apoio.
#   Sup               superfície de apoio: BVH dos triângulos das camadas (sem braços) com os pesos de osso por vértice
#   cinto             cinta no contorno real (casco convexo em cada altura): fivela, ponta, presilha e passadores
#   trilha / fita     alça assentada ao longo de um caminho: largura plana, folga e espessura constantes, esticada nas dobras
#   pendura           peça pendurada encostada na superfície, presa por presilha + argola que passa por cima do cinto
#   bolsa_encostada   caixa macia (mochila, bolsa, tampa, bolso) com o fundo copiando a superfície
#   saia_avental      painel que cai como pano por cima da calça (nunca recua ao descer), com dobras
#   colar             cordão em volta do pescoço que desce pelo peito até o pingente
#   mede_folga        folga peça↔superfície em mm (mínima, mediana e p95 da face de dentro), na pose de repouso ou na atual
# Uso num figurino (depois de figurino_comum.py e das outras camadas, que entram em CAMADAS):
#   exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'camadas', 'acessorios.py')).read())
#   sup = Sup()                                                     # camiseta + calça + CAMADAS + pele à mostra
#   ci = cinto(0.965, couro, fivela=ferro, sup=sup); sup.poe(ci['ob']); sup.poe(ci['ob_fivela'])
#   fita([no_tronco(sup, .1, 1.3, 'frente'), no_tronco(sup, .1, 1.4, 'cima', 0), no_tronco(sup, .1, 1.3, 'costas')], 0.04, 0.006, couro, sup=sup, nome='alca')
#   pendura([(bm_local, cobre, False)], ci, -0.7, sup, mat_presilha=couro, mat_argola=ferro, nome='capsula')
#   colar(1.3, cordao, Sup(), pingente=lambda c, n, t, u: [(_cil(c - u*0.02, 0.02, 0.02, 0.005, 16, _alinha(n)), prata, False)])
from mathutils.bvhtree import BVHTree as _BVa
from mathutils import geometry as _gea
_BRACO_A = ('braco', 'antebraco', 'mao', 'dedo')
_OSSOS_A = {b.name for b in rig.data.bones}
_EIXO_A = [('quadris', 'coluna'), ('coluna', 'peito'), ('peito', 'pescoco'), ('pescoco', 'cabeca')] + [(a_ + l_, b_ + l_) for l_ in ('.L', '.R') for a_, b_ in (('clavicula', 'braco'), ('coxa', 'canela'), ('canela', 'pe'))]
if 'CAMADAS' not in globals(): CAMADAS = []                                              # malhas de outras camadas por cima da roupa-base

def _ac_mistura(itens):
    """média ponderada de pesos de osso: [(dict, fator), ...] → dict normalizado"""
    out = {}
    for d, f in itens:
        if f <= 0: continue
        for n, w in d.items(): out[n] = out.get(n, 0.0) + w*f
    s = sum(out.values())
    return {n: w/s for n, w in out.items()} if s > 0 else {}
def _ac_pesos_obj(ob):
    """pesos de osso por vértice: grupos (malha com esqueleto) ou o osso pai (peça presa a osso)"""
    if ob.parent_type == 'BONE' and ob.parent_bone: return [{ob.parent_bone: 1.0}]*len(ob.data.vertices)
    gn = {g.index: g.name for g in ob.vertex_groups}; out = []
    for v in ob.data.vertices:
        d = {}
        for g in v.groups:
            n = gn.get(g.group)
            if n in _OSSOS_A and g.weight > 1e-4: d[n] = d.get(n, 0.0) + g.weight
        out.append(_ac_mistura([(d, 1.0)]))
    return out
def _ac_segs(pose=False):
    """eixo do corpo em segmentos entre juntas (cabeças dos ossos: tronco, pescoço, cabeça, clavículas, pernas), no mundo"""
    W = rig.matrix_world; B = rig.pose.bones if pose else rig.data.bones
    h = lambda n: W @ (B[n].head if pose else B[n].head_local)
    out = [(h(a_), h(b_)) for a_, b_ in _EIXO_A]
    out.append((h('cabeca'), h('cabeca') + Vector((0, 0, 0.18)))); return out
def _ac_fora(p, segs):
    """direção para fora do corpo em p: do ponto mais perto do eixo dos ossos até p"""
    best, bd = None, 1e9
    for a, b in segs:
        ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab)/max(1e-12, ab.length_squared))); q = a + ab*t; d = (p - q).length
        if d < bd: best, bd = q, d
    v = p - best
    return v.normalized() if v.length > 1e-9 else Vector((0, 0, 1))
def camadas_base(pele=True, extra=()):
    """a roupa-base (pano_*), as camadas registradas em CAMADAS, peças a mais e a pele à mostra (pescoço, rosto, canelas)"""
    obs = list(PANOS) + [o for o in CAMADAS if o and o.name in bpy.data.objects] + [o for o in extra if o]
    return obs + ([corpo] if pele else [])

class Sup:
    """superfície de apoio: triângulos das camadas no mundo (sem os de braço, mão e dedo), com os pesos de osso por vértice;
       pose=True usa a malha deformada pela pose atual (para medir na animação)"""
    def __init__(self, obs=None, sem_bracos=True, pose=False):
        self.P, self.W, self.T, self.obs = [], [], [], []; self.sem_bracos = sem_bracos; self.pose = pose; self._b = None
        self.segs = _ac_segs(pose)
        for o in (camadas_base() if obs is None else obs): self.poe(o)
    def poe(self, ob):
        me = ob.data; Mw = ob.matrix_world.copy(); P = None
        if self.pose:
            dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); mt = oe.to_mesh()
            if len(mt.vertices) == len(me.vertices): P = [Mw @ v.co for v in mt.vertices]
            oe.to_mesh_clear()
        if P is None: P = [Mw @ v.co for v in me.vertices]
        W = _ac_pesos_obj(ob); me.calc_loop_triangles(); b0 = len(self.P); self.P += P; self.W += W
        br = [sum(w for n, w in d.items() if n.split('.')[0] in _BRACO_A) for d in W]
        for lt in me.loop_triangles:
            a, b, c = lt.vertices
            if self.sem_bracos and max(br[a], br[b], br[c]) > 0.35: continue
            self.T.append((b0 + a, b0 + b, b0 + c))
        self.obs.append(ob); self._b = None; return self
    def copia(self, sem=()):
        s = Sup.__new__(Sup); s.P, s.W, s.T, s.obs = [], [], [], []; s.sem_bracos, s.pose, s._b, s.segs = self.sem_bracos, self.pose, None, self.segs
        for o in self.obs:
            if o not in sem: s.poe(o)
        return s
    @property
    def bvh(self):
        if self._b is None: self._b = _BVa.FromPolygons(self.P, self.T, all_triangles=True)
        return self._b
    def raio(self, o, d, dist=1.0):
        """primeiro toque do raio (a camada mais externa vista de o): (ponto, normal virada para o raio, triângulo)"""
        loc, nor, i, _d = self.bvh.ray_cast(o, d, dist)
        if loc is None: return None
        return loc, (-nor if nor.dot(d) > 0 else nor), i
    def perto(self, p, dist=1.0):
        loc, nor, i, d = self.bvh.find_nearest(p, dist)
        if loc is None: return None
        return loc, (nor if nor.dot(_ac_fora(loc, self.segs)) >= 0 else -nor), i, d
    def pesos(self, i, p):
        ia, ib, ic = self.T[i]
        u = _gea.barycentric_transform(p, self.P[ia], self.P[ib], self.P[ic], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        return _ac_mistura([(self.W[ia], max(0.0, u.x)), (self.W[ib], max(0.0, u.y)), (self.W[ic], max(0.0, u.z))])
    def peso_perto(self, p):
        r = self.perto(p); return self.pesos(r[2], r[0]) if r else {}
    def normal(self, p, r=0.03):
        """normal média para fora num raio r (alisa as dobras do pano)"""
        ref = _ac_fora(p, self.segs); s = Vector()
        for loc, nor, i, d in self.bvh.find_nearest_range(p, r): s += (nor if nor.dot(ref) >= 0 else -nor)*(1.0 - d/r)
        return s.normalized() if s.length > 1e-9 else ref
    def secao(self, z, tol=0.015, xmax=0.3):
        """vértices usados pela superfície numa faixa de altura"""
        us = {k for t in self.T for k in t}
        return [self.P[k] for k in us if abs(self.P[k].z - z) < tol and abs(self.P[k].x) < xmax]

def no_tronco(sup, x, z, lado='frente', y=0.0):
    """ponto da camada mais externa visto de fora: frente (-y), costas (+y), cima (de cima, em (x, y)), esq (+x), dir (-x)"""
    if lado == 'frente': h = sup.raio(Vector((x, -0.6, z)), Vector((0, 1, 0)), 1.2)
    elif lado == 'costas': h = sup.raio(Vector((x, 0.6, z)), Vector((0, -1, 0)), 1.2)
    elif lado == 'cima': h = sup.raio(Vector((x, y, z + 0.4)), Vector((0, 0, -1)), 0.8)
    elif lado == 'esq': h = sup.raio(Vector((0.6, y, z)), Vector((-1, 0, 0)), 1.2)
    else: h = sup.raio(Vector((-0.6, y, z)), Vector((1, 0, 0)), 1.2)
    return h[0] if h else None

# ---------- montagem: várias partes (bmesh no mundo) num objeto só, com material e pesos por parte ----------
class Pecas:
    def __init__(self, sup): self.bm = bmesh.new(); self.W = []; self.mats = []; self.sup = sup
    def poe(self, bm_, mat_, pesos=None, liso=True, alisa=2):
        """pesos: dict (peça rígida), lista por vértice, ou None (do ponto mais perto da superfície, alisados pelas arestas)"""
        if mat_ not in self.mats: self.mats.append(mat_)
        mi = self.mats.index(mat_); bm_.verts.ensure_lookup_table(); bm_.verts.index_update()
        mp = [self.bm.verts.new(v.co) for v in bm_.verts]
        for f in bm_.faces:
            try: nf = self.bm.faces.new([mp[v.index] for v in f.verts]); nf.material_index = mi; nf.smooth = liso
            except ValueError: pass
        if isinstance(pesos, dict): ws = [pesos]*len(mp)
        elif pesos is not None: ws = list(pesos)
        else:
            ws = [self.sup.peso_perto(v.co) for v in bm_.verts]
            viz = [[e.other_vert(v).index for e in v.link_edges] for v in bm_.verts]
            for _ in range(alisa): ws = [_ac_mistura([(ws[i], 1.0)] + [(ws[j], 1.0/max(1, len(viz[i]))) for j in viz[i]]) for i in range(len(ws))]
        self.W += ws; bm_.free(); return self
    def fecha(self, nome, angulo=50):
        me = bpy.data.meshes.new(nome); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        try: me.set_sharp_from_angle(angle=math.radians(angulo))                         # quinas vivas, faces curvas lisas
        except Exception: pass
        ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob); _ac_veste(ob, self.W); return ob
def _ac_veste(ob, W, maxi=4):
    """grupos de osso (no máximo 4 por vértice, normalizados) + modificador de esqueleto, como o pano"""
    gr = {}
    for i, d in enumerate(W):
        it = sorted(((w, n) for n, w in d.items() if n in _OSSOS_A and w > 0.004), reverse=True)[:maxi]
        s = sum(w for w, n in it)
        if s <= 0: it, s = [(1.0, 'quadris')], 1.0
        for w, n in it:
            if n not in gr: gr[n] = ob.vertex_groups.new(name=n)
            gr[n].add([i], w/s, 'REPLACE')
    md = ob.modifiers.new('esqueleto', 'ARMATURE'); md.object = rig
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
def peso_medio(sup, pts):
    """peso rígido: média dos pesos da superfície mais perto de cada ponto"""
    return _ac_mistura([(sup.peso_perto(p), 1.0) for p in pts])

# ---------- formas ----------
def _ac_quadro(c, t, u, n, W, H, barra, prof):
    """moldura retangular (fivela): centro c, eixos t (largura), u (altura), n (para fora)"""
    bm = bmesh.new(); an = []
    for dn in (0.0, prof):
        for w, h in ((W/2, H/2), (W/2 - barra, H/2 - barra)):
            an.append([bm.verts.new(c + n*dn + t*(sx*w) + u*(sy*h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    def anel(a, b):
        for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    anel(an[0], an[2]); anel(an[3], an[1]); anel(an[2], an[3]); anel(an[1], an[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def _ac_argola(c, eixo, R, r, n=16, m=8):
    """toro: centro c, eixo do furo, raio R, espessura r"""
    bm = bmesh.new(); Rm = _alinha(eixo); an = []
    for i in range(n):
        a = 2*math.pi*i/n
        an.append([bm.verts.new(c + Rm @ Vector(((R + r*math.cos(b))*math.cos(a), (R + r*math.cos(b))*math.sin(a), r*math.sin(b)))) for b in (2*math.pi*j/m for j in range(m))])
    for i in range(n):
        for j in range(m): bm.faces.new((an[i][j], an[(i + 1) % n][j], an[(i + 1) % n][(j + 1) % m], an[i][(j + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def _ac_base(t, n):
    """matriz 3×3 com x = t, y = n, z = t × n (peça local → mundo)"""
    t = t.normalized(); n = (n - t*n.dot(t)).normalized(); return Matrix((t, n, t.cross(n))).transposed()
def _ac_tubo(C, F, raio, m=8, fechado=False):
    """tubo redondo ao longo de C; F[i] = (n, b) do quadro em cada ponto"""
    bm = bmesh.new(); an = [[bm.verts.new(c + (n*math.cos(2*math.pi*j/m) + b*math.sin(2*math.pi*j/m))*raio) for j in range(m)] for c, (n, b) in zip(C, F)]
    pares = list(zip(an, an[1:])) + ([(an[-1], an[0])] if fechado else [])
    for a_, b_ in pares:
        for j in range(m): bm.faces.new((a_[j], a_[(j + 1) % m], b_[(j + 1) % m], b_[j]))
    if not fechado: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def _ac_tira(pts, t, larg, esp, fora):
    """tira por uma polilinha: largura ao longo de t, espessura para o lado de 'fora' (perpendicular a cada trecho)"""
    bm = bmesh.new(); rows = []
    for i, p in enumerate(pts):
        d = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized(); n = t.cross(d).normalized()
        if n.dot(fora) < 0: n = -n
        rows.append([bm.verts.new(p - t*larg/2), bm.verts.new(p + t*larg/2), bm.verts.new(p + t*larg/2 + n*esp), bm.verts.new(p - t*larg/2 + n*esp)])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4): bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def encosta(bm, fora, sup, folga=0.003, alcance=0.15, filtro=None):
    """leva a peça ao longo de 'fora' até o ponto mais perto da superfície (medido ao longo de 'fora') ficar a 'folga' dela:
       sem flutuar e sem entrar. Devolve o deslocamento e os pontos de apoio (para o peso rígido)."""
    fora = Vector(fora).normalized(); tot = 0.0; apoio = []
    for _ in range(4):
        gap, apoio = 1e9, []
        for v in bm.verts:
            if filtro and not filtro(v.co): continue
            h = sup.raio(v.co + fora*alcance, -fora, alcance + 0.12)
            if h:
                g = (v.co - h[0]).dot(fora); gap = min(gap, g); apoio.append((g, h[0]))
        if gap > 1e8: break
        dt = folga - gap; tot += dt; _xf(bm, Matrix.Translation(fora*dt))
        if abs(dt) < 2e-4: break
    return tot, [p for g, p in apoio if g < gap + 0.012]

# ---------- caminho assentado e fita ----------
def _ac_reamostra(pts, modos, passo, fechada=False):
    P = list(pts) + ([pts[0]] if fechada else []); Mo = list(modos) + ([modos[0]] if fechada else [])
    L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    n = max(2, int(round(L[-1]/passo)) + 1); out, om, j = [], [], 0
    for k in range(n - 1 if fechada else n):
        s = L[-1]*k/(n - 1)
        while j < len(P) - 2 and L[j + 1] < s: j += 1
        t = (s - L[j])/max(1e-9, L[j + 1] - L[j]); out.append(P[j].lerp(P[j + 1], min(1.0, max(0.0, t)))); om.append(Mo[j])
    return out, om
def trilha(guia, larg, folga=0.003, sup=None, passo=0.01, fechada=False, alcance=0.06, tenso=10, ponte=0.003):
    """caminho sobre a camada mais externa. guia: pontos aproximados (ou (ponto, 's') para um trecho solto, que só é empurrado
       para fora se entrar). Plano na largura 'larg', a 'folga' acima do ponto mais alto embaixo dele, esticado (passa reto
       sobre os vales das dobras até 'ponte' de fundo; mais fundo, acompanha). Devolve (C, N, B, T): centro da face de dentro, normal, lateral e tangente."""
    sup = sup or Sup()
    pts = [g[0] if isinstance(g, tuple) else g for g in guia]; mo = [g[1] if isinstance(g, tuple) else 'a' for g in guia]
    def proj(p):
        q = sup.perto(p, 0.3)
        if q is None: return p, _ac_fora(p, sup.segs)
        n = sup.normal(q[0]); h = sup.raio(p + n*alcance, -n, alcance*2)
        if h is None: return q[0], n
        return h[0], sup.normal(h[0])
    S, Mo = _ac_reamostra(pts, mo, passo, fechada)
    for it in range(2):
        B, Nn = [], []
        for p, m in zip(S, Mo):
            if m == 'a': b, n = proj(p)
            else:
                q = sup.perto(p, 0.3); b, n = p, (sup.normal(q[0]) if q else _ac_fora(p, sup.segs))
            B.append(b); Nn.append(n)
        if it == 0: S, Mo = _ac_reamostra(B, Mo, passo, fechada)
    n_ = len(B); nx = lambda i: (i + 1) % n_ if fechada else min(n_ - 1, i + 1); pv = lambda i: (i - 1) % n_ if fechada else max(0, i - 1)
    for _ in range(3): Nn = [(Nn[pv(i)] + 2*Nn[i] + Nn[nx(i)]).normalized() for i in range(n_)]
    def quadro(C):
        T = [(C[nx(i)] - C[pv(i)]).normalized() for i in range(n_)]
        Bl = [T[i].cross(Nn[i]).normalized() for i in range(n_)]
        return T, Bl, [Bl[i].cross(T[i]).normalized() for i in range(n_)]
    def falta(c, n, b):                                                                   # quanto c precisa subir para ficar a 'folga' em toda a largura
        need = -1e9
        for s in (-0.5, -0.25, 0.0, 0.25, 0.5):
            p = c + b*(s*larg); h = sup.raio(p + n*alcance, -n, alcance + 0.05)
            if h: need = max(need, folga - (p - h[0]).dot(n))
        return need
    T, Bl, Nn = quadro(B)
    C, H0 = [], []
    for i in range(n_):
        f_ = falta(B[i], Nn[i], Bl[i])
        if Mo[i] == 'a': f_ = f_ if f_ > -1e8 else folga; C.append(B[i] + Nn[i]*f_)
        else: f_ = max(0.0, f_); C.append(B[i] + Nn[i]*f_)
        H0.append(f_)
    fixo = lambda i: not fechada and (i == 0 or i == n_ - 1)
    for rodada in range(2):
        for _ in range(tenso):                                                            # esticada: sobe nos vales até 'ponte' e alisa de lado
            for i in range(n_):
                if fixo(i): continue
                dv = (C[pv(i)] + C[nx(i)])/2 - C[i]; up = dv.dot(Nn[i])
                c_ = C[i] + Nn[i]*(max(0.0, up) if Mo[i] == 'a' else up) + (dv - Nn[i]*up)*0.5
                if Mo[i] == 'a':
                    ex = (c_ - B[i]).dot(Nn[i]) - H0[i] - ponte
                    if ex > 0: c_ = c_ - Nn[i]*ex
                C[i] = c_
        T, Bl, Nn2 = quadro(C)
        for i in range(n_):
            f_ = falta(C[i], Nn[i], Bl[i])
            if f_ > 0: C[i] = C[i] + Nn[i]*f_
    T, Bl, Nn = quadro(C)
    return C, Nn, Bl, T
def fita(guia, larg, esp, mat_, folga=0.003, sup=None, passo=0.01, fechada=False, nome=None, pecas=None, tenso=10, alcance=0.06, pesos=None, ponte=0.003, curva=0.002):
    """alça/tira assentada: seção larg × esp sobre a trilha (as bordas dobram até 'curva' para encostar numa superfície
       redonda); pesos de osso do ponto de apoio de cada seção
       (alisados ao longo da fita) ou 'pesos' (dict) para uma tira rígida. Com 'nome' vira objeto; com 'pecas' entra na montagem."""
    sup = sup or Sup()
    C, N_, B_, T_ = trilha(guia, larg, folga, sup, passo, fechada, alcance, tenso, ponte)
    bm = bmesh.new(); rows = []
    for c, n, b in zip(C, N_, B_):                                                        # as bordas dobram até 'curva' na largura para encostar
        ed = []
        for s_ in (-0.5, 0.5):
            p = c + b*(s_*larg); h = sup.raio(p + n*alcance, -n, alcance + 0.05)
            ed.append(p + n*(max(folga - (p - h[0]).dot(n), -curva) if h else 0.0))
        rows.append([bm.verts.new(ed[0]), bm.verts.new(c), bm.verts.new(ed[1]), bm.verts.new(ed[1] + n*esp), bm.verts.new(c + n*esp), bm.verts.new(ed[0] + n*esp)])
    for r0, r1 in list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if fechada else []):
        for k in range(6): bm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k]))
    if not fechada: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if pesos is None:
        ws = [sup.peso_perto(c) for c in C]; n_ = len(ws)
        for _ in range(4): ws = [_ac_mistura([(ws[max(0, i - 1) if not fechada else (i - 1) % n_], 1.0), (ws[i], 2.0), (ws[min(n_ - 1, i + 1) if not fechada else (i + 1) % n_], 1.0)]) for i in range(n_)]
        pv_ = [w for w in ws for _k in range(6)]
    else: pv_ = pesos
    pc = pecas or Pecas(sup); pc.poe(bm, mat_, pv_)
    ob = pc.fecha(nome) if (nome and not pecas) else None
    return {'C': C, 'N': N_, 'B': B_, 'T': T_, 'ob': ob}

# ---------- cinto ----------
def _ac_casco2(pts):
    """casco convexo 2D (cadeia monótona), pontos (x, y)"""
    P = sorted(set(pts))
    if len(P) < 3: return P
    cr = lambda o, a, b: (a[0] - o[0])*(b[1] - o[1]) - (a[1] - o[1])*(b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]
def _ac_raio_casco(cas, cx, cy, ang):
    """distância do centro até o casco na direção ang"""
    dx, dy = math.cos(ang), math.sin(ang); best = 0.0
    for (x1, y1), (x2, y2) in zip(cas, cas[1:] + cas[:1]):
        ex, ey = x2 - x1, y2 - y1; den = dx*ey - dy*ex
        if abs(den) < 1e-12: continue
        t = ((x1 - cx)*ey - (y1 - cy)*ex)/den; s = ((x1 - cx)*dy - (y1 - cy)*dx)/den
        if t > 0 and -1e-6 <= s <= 1 + 1e-6: best = max(best, t)
    return best
_AC_FZ5 = [0.0, 0.25, 0.5, 0.75, 1.0]
PERFIL_RETO = lambda esp: [(f, 0.0) for f in _AC_FZ5] + [(f, esp) for f in _AC_FZ5[::-1]]
def PERFIL_ROLO(esp, n=9): return [(f, 0.0) for f in _AC_FZ5] + [(0.5 + 0.5*math.sin(a), esp*math.cos(a)) for a in (math.pi/2 - math.pi*k/(n - 1) for k in range(n))][1:-1]
def cinto(z, mat_, alt=0.035, esp=0.005, folga=0.003, sup=None, N=96, frente_baixa=0.0, perfil=None, nome='cinto', curva=0.003,
          fivela=None, ang_fivela=-math.pi/2, ponta=True, passadores=None, ang_passadores=(-2.35, -0.79, 0.35, 1.57, 2.79), pecas=None):
    """cinta em volta do tronco na altura z (centro da faixa), alt de altura, esp de espessura, 'folga' acima da camada mais
       externa em cada ângulo. Em cada altura da faixa a seção é o casco convexo do que está por baixo (a cinta esticada passa
       reto sobre as concavidades); a faixa é quase regrada entre a borda de baixo e a de cima (assenta na inclinação do
       quadril), dobrando até 'curva' na largura para encostar. frente_baixa: quanto a frente desce (cinto inclinado). perfil: [(fração da altura, espessura)] da seção
       (PERFIL_RETO, PERFIL_ROLO). fivela: material da fivela (moldura, pino, ponta do cinto passando e presilha);
       passadores: material dos passadores da calça. Devolve um dicionário com o objeto, o centro e funções de posição."""
    sup = sup or Sup(); perfil = perfil or PERFIL_RETO(esp)
    sec = sup.secao(z, 0.02, 0.25)
    cx = (min(p.x for p in sec) + max(p.x for p in sec))/2; cy = (min(p.y for p in sec) + max(p.y for p in sec))/2
    zb, zt = z - alt/2, z + alt/2
    ANG = [-math.pi + 2*math.pi*(i + 0.5)/N for i in range(N)]
    dz = lambda a: -frente_baixa*(1 - math.sin(a))/2
    hs = [zb - 0.012, zb, zb + alt*0.25, z, zt - alt*0.25, zt, zt + 0.012]
    RR, WR = [], []                                                                       # raio pedido e pesos da superfície, por altura e ângulo
    for h in hs:
        pts = []; WR.append([None]*N)
        for i, a in enumerate(ANG):
            d = Vector((math.cos(a), math.sin(a), 0)); o = Vector((cx, cy, h + dz(a))) + d*0.45
            r_ = sup.raio(o, -d, 0.45)
            if r_ is None: continue
            q = r_[0]; ci = max(0.35, r_[1].dot(d)); r0 = math.hypot(q.x - cx, q.y - cy) + folga/ci
            pts.append((cx + math.cos(a)*r0, cy + math.sin(a)*r0)); WR[-1][i] = sup.pesos(r_[2], q)
        cas = _ac_casco2(pts) if len(pts) > 2 else [(cx + 0.15*math.cos(a), cy + 0.12*math.sin(a)) for a in ANG]
        RR.append([_ac_raio_casco(cas, cx, cy, a) for a in ANG])
    FZ = [0.0, 0.25, 0.5, 0.75, 1.0]; RK = [[0.0]*N for _ in FZ]
    for i in range(N):                                                                    # regrada: a reta entre as bordas fica acima de tudo;
        b_, t_ = RR[1][i], RR[5][i]; v = 0.0                                                # cada fileira pode voltar até 'curva' para encostar
        for k in range(1, 6): v = max(v, RR[k][i] - (b_ + (t_ - b_)*FZ[k - 1]))
        for k, fz in enumerate(FZ): RK[k][i] = max(RR[k + 1][i], b_ + v + (t_ - b_)*fz - curva)
    for arr in RK:
        sm = [(arr[i - 1] + 2*arr[i] + arr[(i + 1) % N])/4 for i in range(N)]
        for i in range(N): arr[i] = max(arr[i], sm[i])
    def r_em(arr, a):
        f = ((a + math.pi)/(2*math.pi)*N - 0.5) % N; i0 = int(f) % N; i1 = (i0 + 1) % N; t = f - int(f)
        return arr[i0]*(1 - t) + arr[i1]*t
    def r_fz(a, fz, i=None):
        f = max(0.0, min(3.999, fz*4)); k = int(f); t = f - k
        g = (lambda arr: arr[i]) if i is not None else (lambda arr: r_em(arr, a))
        return g(RK[k])*(1 - t) + g(RK[k + 1])*t
    def ponto(a, fz=0.5, dr=0.0):
        """ponto na face de fora do cinto: ângulo a, fração da altura fz (0 = borda de baixo), dr além da espessura"""
        r_ = r_fz(a, fz) + esp + dr
        return Vector((cx + math.cos(a)*r_, cy + math.sin(a)*r_, zb + alt*fz + dz(a)))
    def eixos(a):
        """t (tangente, sentido de ângulo crescente), u (subindo pela faixa), n (para fora)"""
        t = Vector((-math.sin(a), math.cos(a), 0)); u = (ponto(a, 1.0) - ponto(a, 0.0)).normalized(); n = u.cross(t).normalized()
        if n.dot(Vector((math.cos(a), math.sin(a), 0))) < 0: n = -n
        return t, u, n
    bm = bmesh.new(); an = []
    for fz, dr in perfil:
        an.append([bm.verts.new(Vector((cx + math.cos(a)*(r_fz(a, fz, i) + dr), cy + math.sin(a)*(r_fz(a, fz, i) + dr), zb + alt*fz + dz(a)))) for i, a in enumerate(ANG)])
    K = len(an)
    for k in range(K):
        for i in range(N): bm.faces.new((an[k][i], an[k][(i + 1) % N], an[(k + 1) % K][(i + 1) % N], an[(k + 1) % K][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    WK = []                                                                               # pesos por fileira: cada borda anda como o pano embaixo dela
    for k in range(1, 6):
        wk = [WR[k][i] if WR[k][i] is not None else sup.peso_perto(Vector((cx + math.cos(a)*RK[k - 1][i], cy + math.sin(a)*RK[k - 1][i], hs[k] + dz(a)))) for i, a in enumerate(ANG)]
        for _ in range(2): wk = [_ac_mistura([(wk[i - 1], 1.0), (wk[i], 2.0), (wk[(i + 1) % N], 1.0)]) for i in range(N)]
        WK.append(wk)
    def w_fz(i, fz):
        f = max(0.0, min(3.999, fz*4)); k = int(f); t = f - k; return _ac_mistura([(WK[k][i], 1 - t), (WK[k + 1][i], t)])
    ws = WK[2]
    pc = pecas or Pecas(sup); pc.poe(bm, mat_, [w_fz(i, fz) for fz, dr in perfil for i in range(N)])
    peso_em = lambda a: ws[int(((a + math.pi)/(2*math.pi)*N)) % N]
    pc_cinta = pc
    if (fivela is not None or passadores is not None) and not pecas: pc = Pecas(sup)       # fivela e passadores: objeto à parte (por cima da cinta)
    if fivela is not None:
        t, u, n = eixos(ang_fivela); c = ponto(ang_fivela, 0.5); rf = r_em(RK[2], ang_fivela)
        if ponta:                                                                         # a ponta do cinto passa pela fivela e corre ~8 cm por cima
            a0, a1 = ang_fivela - 0.012/rf, ang_fivela + 0.065/rf; nn = 12; pb_ = bmesh.new(); rr = []
            for k in range(nn + 1):
                a = a0 + (a1 - a0)*k/nn; ti, ui, ni = eixos(a)
                base = [ponto(a, 0.07, 0.0006), ponto(a, 0.93, 0.0006)]
                rr.append([base[0], base[1], base[1] + ni*esp*0.9, base[0] + ni*esp*0.9])
            vs = [[pb_.verts.new(p) for p in r4] for r4 in rr]
            for r0, r1 in zip(vs, vs[1:]):
                for k in range(4): pb_.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
            pb_.faces.new(vs[0][::-1]); pb_.faces.new(vs[-1]); bmesh.ops.recalc_face_normals(pb_, faces=pb_.faces[:])
            pc.poe(pb_, mat_, peso_em(ang_fivela))
            ak = ang_fivela + 0.045/rf; tk, uk, nk = eixos(ak); ck = ponto(ak, 0.5, esp*0.9)  # presilha: anel de couro em volta das duas camadas
            pc.poe(_ac_quadro(ponto(ak, 0.5, -esp - 0.0012) + uk*0.0, tk, uk, nk, 0.012, alt + 0.006, 0.0025, esp*2 + 0.0045), mat_, peso_em(ak))
        sobe = esp*0.9 + 0.0012 if ponta else 0.0008
        Wf, Hf = 0.05, alt + 0.012
        pc.poe(_ac_quadro(c + n*sobe, t, u, n, Wf, Hf, 0.0065, 0.0045), fivela, peso_em(ang_fivela), liso=False)
        pc.poe(_caixa(c + n*(sobe + 0.0035) + t*(-0.005), (0.026, 0.004, 0.003), 0.0008, R=_ac_base(t, n)), fivela, peso_em(ang_fivela))   # pino
    if passadores is not None:
        for a in ang_passadores:
            t, u, n = eixos(a); dd = Vector((math.cos(a), math.sin(a), 0)); pts = []
            for h, fz in ((hs[0], None), (zb, 0.0), (zt, 1.0), (hs[6], None)):
                if fz is None:                                                            # costurado na camada embaixo (sem passar da face do cinto)
                    r_ = sup.raio(Vector((cx, cy, h + dz(a))) + dd*0.45, -dd, 0.45); lim = ponto(a, 0.0 if h < z else 1.0, 0.0012)
                    q_ = r_[0] + r_[1]*0.0012 if r_ else lim
                    if (q_ - lim).dot(dd) > 0: q_ = q_ - dd*(q_ - lim).dot(dd)
                    fundo = (lim - dd*(esp + 0.004) - q_).dot(dd)                              # nem afunda no vão (entre os glúteos, na coluna)
                    if fundo > 0: q_ = q_ + dd*fundo
                    pts.append(q_)
                else: pts.append(ponto(a, fz, 0.0025) + u*(0.004 if fz > 0.5 else -0.004))
            pb_ = bmesh.new(); vs = []
            for p in pts: vs.append([pb_.verts.new(p - t*0.0065), pb_.verts.new(p + t*0.0065), pb_.verts.new(p + t*0.0065 + n*0.002), pb_.verts.new(p - t*0.0065 + n*0.002)])
            for r0, r1 in zip(vs, vs[1:]):
                for k in range(4): pb_.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
            pb_.faces.new(vs[0][::-1]); pb_.faces.new(vs[-1]); bmesh.ops.recalc_face_normals(pb_, faces=pb_.faces[:])
            pc.poe(pb_, passadores, peso_em(a))
    ob = pc_cinta.fecha(nome) if not pecas else None
    ob2 = pc.fecha(nome + '_fivela') if (pc is not pc_cinta) else None
    return {'ob': ob, 'ob_fivela': ob2, 'cx': cx, 'cy': cy, 'z': z, 'zb': zb, 'zt': zt, 'alt': alt, 'esp': esp, 'ponto': ponto, 'eixos': eixos, 'peso': peso_em,
            'raio': lambda a: r_em(RK[2], a) + esp, 'dz': dz}

# ---------- peças penduradas ----------
def _ac_folga_ao_longo(P, fora, sup, alcance=0.15):
    """menor distância (ao longo de 'fora') entre os pontos P e a superfície embaixo deles"""
    gap = 1e9
    for p in P:
        h = sup.raio(p + fora*alcance, -fora, alcance + 0.12)
        if h: gap = min(gap, (p - h[0]).dot(fora))
    return gap
def pendura(partes, ci, ang, sup, queda=0.004, folga=0.003, mat_presilha=None, mat_argola=None, nome='pendurado', argola_eixo='t',
            raio_argola=0.009, larg_presilha=0.016, pecas=None, giro=(-0.8, 0.35), mistura_cinto=0.2):
    """peça pendurada no cinto 'ci' no ângulo 'ang'. partes: [(bm, material, liso)] em coordenadas locais (x ao longo do cinto,
       y para fora, z para cima), com o pino de pendurar (centro da argola) na origem. A argola fica logo abaixo da borda do cinto,
       presa por uma presilha de couro rebitada no cinto; argola e peça giram em volta da dobra da presilha na borda do cinto
       (no plano vertical que sai do corpo) até encostar a 'folga' da superfície embaixo dela: afasta se a coxa empurra,
       chega perto se a superfície recua (até o limite 'giro', em rad). argola_eixo='z': argola deitada (coldre de martelo).
       Pesos: argola e presilha com os do cinto; a peça, rígida, com a média da região de apoio misturada com a do cinto
       ('mistura_cinto')."""
    t, u, n = ci['eixos'](ang); d = Vector((math.cos(ang), math.sin(ang), 0)); td = Vector((-math.sin(ang), math.cos(ang), 0))
    R = Matrix((td, d, Vector((0, 0, 1)))).transposed().to_4x4(); ra = 0.0022
    if argola_eixo == 't': o = ci['ponto'](ang, 0.0, 0.003 + ra) + Vector((0, 0, -queda - raio_argola))
    else: o = ci['ponto'](ang, 0.0, 0.003 + raio_argola + ra) + Vector((0, 0, -queda - ra))     # argola deitada (coldre): presa pela borda de dentro
    arg = _ac_argola(o, td if argola_eixo == 't' else Vector((0, 0, 1)), raio_argola, ra)
    ga = _ac_folga_ao_longo([v.co for v in arg.verts], d, sup)
    if ga < folga: _xf(arg, Matrix.Translation(d*(folga - ga))); o = o + d*(folga - ga)  # a argola só sai (se a camada embaixo está à frente)
    o0 = o.copy()
    for bm_, mat_, liso in partes: _xf(bm_, R); _xf(bm_, Matrix.Translation(o))
    piv = ci['ponto'](ang, 0.0, 0.0015)                                                    # a presilha dobra na borda de baixo do cinto
    P0 = [v.co.copy() for bm_, mat_, liso in partes for v in bm_.verts] + [v.co.copy() for v in arg.verts]
    rot = lambda f: Matrix.Translation(piv) @ Matrix.Rotation(f, 4, td) @ Matrix.Translation(-piv)
    g = lambda f: _ac_folga_ao_longo([rot(f) @ p for p in P0], d, sup)
    lo, hi = giro                                                                          # g cresce quando a ponta de baixo sai (f < 0)
    if g(0.0) >= folga: lo = 0.0 if g(hi) > folga else lo
    else: hi = 0.0
    if g(lo) < folga: f = lo
    elif g(hi) > folga: f = hi
    else:
        for _ in range(14):
            m = (lo + hi)/2
            if g(m) > folga: lo = m
            else: hi = m
        f = lo
    for bm_, mat_, liso in partes: _xf(bm_, rot(f))
    _xf(arg, rot(f)); o = rot(f) @ o
    apoio = []
    for bm_, mat_, liso in partes:
        for v in bm_.verts:
            h = sup.raio(v.co + d*0.15, -d, 0.27)
            if h and (v.co - h[0]).dot(d) < folga + 0.01: apoio.append(h[0])
    pr = _ac_mistura([(_ac_mistura([(sup.peso_perto(p), 1.0) for p in apoio]) if apoio else ci['peso'](ang), 1 - mistura_cinto), (ci['peso'](ang), mistura_cinto)])
    pc = pecas or Pecas(sup)
    for bm_, mat_, liso in partes: pc.poe(bm_, mat_, pr, liso)
    pc.poe(arg, mat_argola or partes[0][1], ci['peso'](ang))
    if mat_presilha is not None:                                                          # presilha: rebitada no meio do cinto, desce e dobra na argola
        ex = 0.0012
        if argola_eixo == 't':
            topo = rot(f) @ (o0 + Vector((0, 0, raio_argola + ra))); pts = [ci['ponto'](ang, 0.45, ex), ci['ponto'](ang, 0.0, ex), topo, o + (topo - o)*0.15]   # passa pelo furo da argola
        else:
            br = rot(f) @ (o0 - d*raio_argola); pts = [ci['ponto'](ang, 0.45, ex), ci['ponto'](ang, 0.0, ex), br + Vector((0, 0, ra + 0.0015)), br - Vector((0, 0, ra + 0.004))]   # abraça a borda de dentro
        pc.poe(_ac_tira(pts, td, larg_presilha, 0.003, d), mat_presilha, ci['peso'](ang))
        pc.poe(_cil(ci['ponto'](ang, 0.45, ex + 0.0045), 0.0035, 0.0035, 0.003, 10, _alinha(n)), mat_argola or partes[0][1], ci['peso'](ang))   # rebite
    print('pendura: ângulo %.2f, giro %.0f°, argola a %.1f mm do cinto, %.1f mm abaixo da borda; pesos %s' % (ang, math.degrees(f), (o - ci['ponto'](ang, 0.0)).dot(d)*1000, (ci['ponto'](ang, 0.0).z - o.z)*1000, ' '.join('%s %.2f' % kv for kv in sorted(pr.items(), key=lambda kv: -kv[1])[:3])))
    ob = pc.fecha(nome) if not pecas else None
    return {'ob': ob, 'o': o, 'peso': pr, 'giro': f}

# ---------- bolsa / mochila encostada ----------
def bolsa_encostada(centro, fora, larg, alt, prof, mat_, sup, folga=0.003, borda=0.025, cola=0.35, nome=None, pecas=None, NR=48, pesos=None, rigida=False,
                    envolve=0.0):
    """caixa macia de cantos redondos (larg × alt × prof): o fundo (lado de dentro) copia a superfície vista ao longo de 'fora'
       a 'folga' dela (passando reto sobre as dobras); a face de fora guarda 'cola' da curvatura. centro: (x, z) do meio no
       plano da superfície (a coordenada ao longo de 'fora' é ignorada). Pesos: cada vértice com os do ponto da superfície atrás
       dele (alisados: a peça macia dobra junto com as costas/quadril e não entra nelas), ou rigida=True / pesos=dict.
       envolve > 0 (1/m): lona dura, o fundo é a envoltória de parábolas S - envolve·d² (passa por cima dos vãos, como entre as
       nádegas ou na dobra do glúteo, em vez de afundar neles). Devolve também 'peso' (a média da região de contato) para peças
       rígidas presas nela."""
    f = Vector(fora).normalized(); up = Vector((0, 0, 1)) if abs(f.z) < 0.9 else Vector((0, 1, 0))
    u = (up - f*up.dot(f)).normalized(); l = u.cross(f).normalized(); o = centro - f*centro.dot(f)
    NL, NU = 17, 17; mg = 0.02
    gl = [-larg/2 - mg + (larg + 2*mg)*i/(NL - 1) for i in range(NL)]; gu = [-alt/2 - mg + (alt + 2*mg)*j/(NU - 1) for j in range(NU)]
    S = [[None]*NL for _ in range(NU)]; Wc = []; WG = [[None]*NL for _ in range(NU)]
    for j, b in enumerate(gu):
        for i, a in enumerate(gl):
            p = o + l*a + u*b; h = sup.raio(p + f*2.0, -f, 2.6)
            if h:
                S[j][i] = h[0].dot(f); WG[j][i] = sup.pesos(h[2], h[0])
                if abs(a) < larg/2 and abs(b) < alt/2: Wc.append(WG[j][i])
    for j in range(NU):                                                                   # buracos: o vizinho válido mais perto
        for i in range(NL):
            if S[j][i] is None:
                cand = [(abs(i - i2) + abs(j - j2), j2, i2) for j2 in range(NU) for i2 in range(NL) if S[j2][i2] is not None]
                if cand: _d, j2, i2 = min(cand); S[j][i] = S[j2][i2]; WG[j][i] = WG[j2][i2]
                else: S[j][i] = 0.0; WG[j][i] = {}
    for _ in range(3):                                                                    # pesos alisados na grade (a peça dobra devagar com as costas)
        WG = [[_ac_mistura([(WG[j2][i2], 2.0 if (j2, i2) == (j, i) else 1.0) for j2 in range(max(0, j - 1), min(NU, j + 2)) for i2 in range(max(0, i - 1), min(NL, i + 2))]) for i in range(NL)] for j in range(NU)]
    if envolve > 0:                                                                       # lona dura: não afunda nos vãos
        S = [[max(S[j2][i2] - envolve*((gl[i] - gl[i2])**2 + (gu[j] - gu[j2])**2) for j2 in range(NU) for i2 in range(NL)) for i in range(NL)] for j in range(NU)]
    S0 = [r[:] for r in S]
    for _ in range(2):                                                                    # passa reto nas dobras: média da vizinhança, nunca abaixo
        S = [[max(S0[j][i], sum(S[j2][i2] for j2 in range(max(0, j - 1), min(NU, j + 2)) for i2 in range(max(0, i - 1), min(NL, i + 2)))/len(range(max(0, j - 1), min(NU, j + 2)))/len(range(max(0, i - 1), min(NL, i + 2)))) for i in range(NL)] for j in range(NU)]
    def Sh(a, b):
        fi = (a - gl[0])/(gl[-1] - gl[0])*(NL - 1); fj = (b - gu[0])/(gu[-1] - gu[0])*(NU - 1)
        fi = max(0.0, min(NL - 1.001, fi)); fj = max(0.0, min(NU - 1.001, fj)); i0, j0 = int(fi), int(fj); ti, tj = fi - i0, fj - j0
        return (S[j0][i0]*(1 - ti)*(1 - tj) + S[j0][i0 + 1]*ti*(1 - tj) + S[j0 + 1][i0]*(1 - ti)*tj + S[j0 + 1][i0 + 1]*ti*tj) + folga
    hl, hu, rho = larg/2, alt/2, min(borda, larg/2 - 0.005, alt/2 - 0.005, prof/2 - 0.002)
    S_ref = Sh(0.0, 0.0)                                                                  # o fundo copia a superfície; a frente fica a 'prof' dele
    def anel(sl, su):                                                                     # retângulo de cantos redondos (superelipse)
        out = []
        for k in range(NR):
            a = 2*math.pi*k/NR; c, s = math.cos(a), math.sin(a)
            out.append((sl*math.copysign(abs(c)**0.3, c), su*math.copysign(abs(s)**0.3, s)))
        return out
    perf = [(0.0, 0.0, 0.0)]                                                              # (fração do tamanho de dentro, recuo da borda, profundidade)
    perf += [(k/3, 0.0, 0.0) for k in (1, 2)]
    perf += [(1.0, rho*(1 - math.sin(ph)), rho*(1 - math.cos(ph))) for ph in (math.radians(x_) for x_ in (0, 30, 60, 90))]
    perf += [(1.0, 0.0, prof*0.5)]
    perf += [(1.0, rho*(1 - math.sin(ph)), prof - rho*(1 - math.cos(ph))) for ph in (math.radians(x_) for x_ in (90, 60, 30, 0))]
    perf += [(k/3, 0.0, prof) for k in (2, 1)] + [(0.0, 0.0, prof)]
    bm = bmesh.new(); an = []
    for fr, rec, y in perf:
        sl = (hl - rho)*fr + (rho - rec if fr >= 1.0 else 0.0); su = (hu - rho)*fr + (rho - rec if fr >= 1.0 else 0.0)
        w = 1.0 - (1.0 - cola)*min(1.0, y/prof)
        anel_ = []
        for a, b in anel(max(sl, 1e-4), max(su, 1e-4)):
            p = o + l*a + u*b + f*(S_ref + y + w*(Sh(a, b) - S_ref))
            if y < prof*0.5:                                                              # metade de dentro: confere ponto a ponto (a grade não pega tudo)
                h = sup.raio(p + f*0.15, -f, 0.3)
                if h and (p - h[0]).dot(f) < folga: p = p + f*(folga - (p - h[0]).dot(f))
            anel_.append(bm.verts.new(p))
        an.append(anel_)
    for r0, r1 in zip(an, an[1:]):
        for k in range(NR): bm.faces.new((r0[k], r0[(k + 1) % NR], r1[(k + 1) % NR], r1[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    desl, apoio = encosta(bm, f, sup, folga)                                              # (já encostada: só acerta o resto)
    pr = _ac_mistura([(w_, 1.0) for w_ in Wc]) if Wc else peso_medio(sup, apoio)
    if pesos is None and not rigida:                                                      # cada vértice com os pesos do ponto das costas atrás dele
        def wg(p):
            a, b = (p - o).dot(l), (p - o).dot(u)
            i = int(round(max(0, min(NL - 1, (a - gl[0])/(gl[-1] - gl[0])*(NL - 1))))); j = int(round(max(0, min(NU - 1, (b - gu[0])/(gu[-1] - gu[0])*(NU - 1)))))
            return WG[j][i]
        bm.verts.ensure_lookup_table(); pv_ = [wg(v.co) for v in bm.verts]
    else: pv_ = pesos or pr
    pc = pecas or Pecas(sup); pc.poe(bm, mat_, pv_)
    ob = pc.fecha(nome) if (nome and not pecas) else None
    ext = lambda a, b, dy=0.0: o + l*a + u*b + f*(S_ref + prof + cola*(Sh(a, b) - S_ref) + desl + dy)
    cont = lambda a, b: o + l*a + u*b + f*(Sh(a, b) + desl)
    return {'ob': ob, 'o': o, 'l': l, 'u': u, 'f': f, 'peso': pr, 'ext': ext, 'cont': cont, 'larg': larg, 'alt': alt, 'prof': prof, 'desl': desl}

# ---------- saia de avental ----------
def saia_avental(z_top, z_bar, mat_, sup, abre=1.2, folga=0.003, esp=0.003, flare=0.025, dobras=5, amp=0.006, NX=33, NZ=18, nome='avental_saia', pecas=None):
    """painel de pano na frente das pernas, de z_top (cintura) até z_bar (joelho), ocupando ±abre rad em volta da frente.
       Em cada coluna o pano desce reto (nunca recua: passa por cima do vão entre as pernas e da barriga) e só vai para fora
       quando a camada embaixo pede (coxa, joelho); alarga 'flare' na barra e ganha 'dobras' verticais suaves. Pesos de osso:
       os da camada atrás de cada ponto (cintura → quadris, coxa → coxa do lado), alisados de lado para o pano não rasgar."""
    sec = sup.secao(z_top, 0.02, 0.25)
    cx = (min(p.x for p in sec) + max(p.x for p in sec))/2; cy = (min(p.y for p in sec) + max(p.y for p in sec))/2
    A = [-math.pi/2 - abre + 2*abre*i/(NX - 1) for i in range(NX)]; Z = [z_top - (z_top - z_bar)*k/(NZ - 1) for k in range(NZ)]
    R = [[0.0]*NX for _ in range(NZ)]; H = [[None]*NX for _ in range(NZ)]
    for k, z in enumerate(Z):
        pts = []
        for i, a in enumerate(A):
            d = Vector((math.cos(a), math.sin(a), 0)); h = sup.raio(Vector((cx, cy, z)) + d*0.5, -d, 0.5)
            if h:
                ci = max(0.35, h[1].dot(d)); r0 = math.hypot(h[0].x - cx, h[0].y - cy) + folga/ci; H[k][i] = h
                pts.append((i, r0))
        rr = [0.0]*NX
        for i, r0 in pts: rr[i] = r0
        cas = _ac_casco2([(cx + math.cos(A[i])*r_, cy + math.sin(A[i])*r_) for i, r_ in pts] + [(cx, cy)]) if len(pts) > 2 else None
        for i in range(NX): R[k][i] = max(rr[i], _ac_raio_casco(cas, cx, cy, A[i]) if cas else 0.0)
    for k in range(1, NZ):                                                                # cai reto: nunca recua ao descer, e abre na barra
        t = k/(NZ - 1)
        for i in range(NX): R[k][i] = max(R[k][i], R[k - 1][i] + flare/(NZ - 1)*(0.4 + 1.2*t))
    for k in range(NZ):                                                                   # dobras: só para fora, crescendo para baixo
        t = (k/(NZ - 1))**1.3
        for i in range(NX): R[k][i] += amp*t*(0.5 - 0.5*math.cos(2*math.pi*dobras*i/(NX - 1)))
    bm = bmesh.new(); V = []
    for lado in (0.0, esp):
        V.append([[bm.verts.new(Vector((cx + math.cos(A[i])*(R[k][i] + lado), cy + math.sin(A[i])*(R[k][i] + lado), Z[k]))) for i in range(NX)] for k in range(NZ)])
    for s_ in (0, 1):
        for k in range(NZ - 1):
            for i in range(NX - 1): bm.faces.new((V[s_][k][i], V[s_][k][i + 1], V[s_][k + 1][i + 1], V[s_][k + 1][i]))
    borda = [(0, i) for i in range(NX)] + [(k, NX - 1) for k in range(1, NZ)] + [(NZ - 1, i) for i in range(NX - 2, -1, -1)] + [(k, 0) for k in range(NZ - 2, 0, -1)]
    for (k0, i0), (k1, i1) in zip(borda, borda[1:] + borda[:1]): bm.faces.new((V[0][k0][i0], V[0][k1][i1], V[1][k1][i1], V[1][k0][i0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    Wg = [[None]*NX for _ in range(NZ)]
    for k in range(NZ):
        for i in range(NX):
            h = H[k][i]; p = Vector((cx + math.cos(A[i])*R[k][i], cy + math.sin(A[i])*R[k][i], Z[k]))
            Wg[k][i] = sup.pesos(h[2], h[0]) if (h and (p - h[0]).length < 0.04) else sup.peso_perto(p)
    for _ in range(12):                                                                   # alisa: de lado forte, para baixo fraco
        Wg = [[_ac_mistura([(Wg[k][i], 2.0), (Wg[k][max(0, i - 1)], 1.0), (Wg[k][min(NX - 1, i + 1)], 1.0), (Wg[max(0, k - 1)][i], 0.5), (Wg[min(NZ - 1, k + 1)][i], 0.5)]) for i in range(NX)] for k in range(NZ)]
    pc = pecas or Pecas(sup); pc.poe(bm, mat_, [Wg[k][i] for s_ in (0, 1) for k in range(NZ) for i in range(NX)])
    ob = pc.fecha(nome) if not pecas else None
    return {'ob': ob, 'cx': cx, 'cy': cy, 'A': A, 'Z': Z, 'R': R}

# ---------- colar ----------
def colar(z_pingente, mat_cordao, sup, raio=0.0018, folga=0.002, z_nuca=None, pingente=None, nome='colar', passo=0.006):
    """cordão: dá a volta na base do pescoço (onde o raio que desce de fora para o eixo do pescoço toca: nuca, trapézio,
       gola; z_nuca = altura do anel no eixo) e desce pelo peito até o alto do pingente, em z_pingente, assentado na camada
       mais externa (pele do pescoço, gola, peito). pingente(c, n, t, u) → [(bm, material, liso)] no mundo: c = ponto de
       pendurar (alto do pingente), n = normal do peito, t = lado, u = para cima no peito; o pingente encosta no peito.
       Pesos: os do ponto de apoio ao longo do cordão; o pingente rígido com os do peito onde encosta."""
    pb_ = rig.data.bones['pescoco']; A = rig.matrix_world @ pb_.head_local; A = Vector((0.0, A.y, (z_nuca or A.z - 0.03)))
    def anel(fi):                                                                         # onde o cordão assenta na base do pescoço, no ângulo fi
        d = Vector((math.cos(fi), math.sin(fi), 0)); o = A + d*0.13 + Vector((0, 0, 0.07)); h = sup.raio(o, (A - o).normalized(), 0.3)
        return h[0] if h else A + d*0.06
    pf = no_tronco(sup, 0.0, z_pingente, 'frente')
    def desce(p0):                                                                        # do lado do pescoço até o pingente, pelo peito
        out = []
        for k in range(1, 6):
            t = k/6; x_ = p0.x*(1 - t**1.4); z_ = p0.z + (pf.z + 0.004 - p0.z)*t**0.9; q = no_tronco(sup, x_, z_, 'frente')
            if q: out.append(q)
        return out
    pe, pd = anel(math.radians(-42)), anel(math.radians(-138))
    guia = [pf + Vector((0, 0, 0.004))] + desce(pd)[::-1] + [pd] + [anel(math.radians(a_)) for a_ in (-165, 160, 125, 90, 55, 20)] + [pe] + desce(pe)
    C, N_, B_, T_ = trilha(guia, raio*2, folga, sup, passo, fechada=True, alcance=0.03, tenso=6)
    i0 = min(range(len(C)), key=lambda i: C[i].z)                                         # o ponto mais baixo: onde o pingente pendura
    cent = [c + n*raio for c, n in zip(C, N_)]
    ws = [sup.peso_perto(c) for c in C]; n_ = len(ws)
    for _ in range(4): ws = [_ac_mistura([(ws[(i - 1) % n_], 1.0), (ws[i], 2.0), (ws[(i + 1) % n_], 1.0)]) for i in range(n_)]
    pc = Pecas(sup); pc.poe(_ac_tubo(cent, list(zip(N_, B_)), raio, 6, fechado=True), mat_cordao, [w for w in ws for _k in range(6)])
    if pingente:
        c = cent[i0] - Vector((0, 0, raio)); n = N_[i0]; t = Vector((1, 0, 0)); u = n.cross(t).normalized()
        if u.z < 0: u = -u
        partes = pingente(c, n, t, u); juntos = bmesh.new(); me_ = bpy.data.meshes.new('_t')
        for bm_, m_, liso in partes: bm_.to_mesh(me_); juntos.from_mesh(me_)
        bpy.data.meshes.remove(me_)
        desl, apoio = encosta(juntos, n, sup, folga, alcance=0.05); juntos.free()
        pr = peso_medio(sup, apoio) if apoio else ws[i0]
        for bm_, m_, liso in partes: _xf(bm_, Matrix.Translation(n*desl)); pc.poe(bm_, m_, pr, liso)
        if desl > 0.0015:                                                                 # o pingente afastou: a argolinha leva até ele
            pc.poe(_cil(c + n*(desl/2), 0.0016, 0.0016, desl + 0.002, 8, _alinha(n)), partes[0][1], pr)
    return pc.fecha(nome)

# ---------- medida ----------
def mede_folga(obs, sup=None, pose=False, rot=''):
    """folga de cada peça até o que está por baixo dela: a camada de apoio + as peças feitas ANTES na lista (a ordem de
       montagem é a ordem de empilhar). Em mm: a mínima de todos os vértices (< 0 = entrou) e, da face de dentro (normal
       virada para a superfície, até 50 mm dela), a mediana, o p95 e a fração acima de 6 mm. Devolve {nome: (...)}"""
    base = sup or Sup(pose=pose); dg = bpy.context.evaluated_depsgraph_get(); out = {}; sp = base.copia()
    for ob in obs:
        oe = ob.evaluated_get(dg); mt = oe.to_mesh(); Mw = ob.matrix_world; N3 = Mw.to_3x3().inverted().transposed()
        tudo, dentro, altas = [], [], []
        for v in mt.vertices:
            p = Mw @ v.co; q = sp.perto(p, 0.08)
            if q is None: continue
            dv = p - q[0]; nf = _ac_fora(p, sp.segs); h = sp.raio(p + nf*0.12, -nf, 0.2)       # dentro/fora: o raio de fora toca a camada antes de p?
            dentro_n = dv.dot(q[1]) < 0; dentro_r = (p - h[0]).dot(nf) < -1e-5 if h else False       # dentro só se a normal e o raio concordam
            sd = dv.length*(-1 if (dentro_n and dentro_r) else 1); tudo.append(sd)
            if sd <= min(tudo): pmin = (p, q[0], q[2], sp.obs[0].name)
            if (N3 @ v.normal).normalized().dot(q[1]) < -0.3 and abs(sd) < 0.05:
                dentro.append(sd)
                if globals().get('DEPURA') and sd > 0.008: altas.append((sd, tuple(round(x, 3) for x in p)))
        oe.to_mesh_clear(); sp.poe(ob)
        dentro.sort(); mn = min(tudo) if tudo else float('nan')
        md = dentro[len(dentro)//2] if dentro else float('nan'); p95 = dentro[int(len(dentro)*0.95)] if dentro else float('nan')
        acima = sum(1 for x in dentro if x > 0.006)/max(1, len(dentro))
        ne = sum(1 for x in tudo if x < -0.0005); out[ob.name] = (mn*1000, md*1000, p95*1000, acima, len(dentro), ne, len(tudo))
        if globals().get('DEPURA') and altas: print('   folgas altas:', ' '.join('%.0f@%s' % (a_*1000, b_) for a_, b_ in sorted(altas)[::max(1, len(altas)//14)]))
        if globals().get('DEPURA') and tudo: print('   pior em', tuple(round(x, 3) for x in pmin[0]), 'apoio', tuple(round(x, 3) for x in pmin[1]))
        print('folga %s %-22s mín %6.1f mm, %4d de %5d vért. dentro | face de dentro: mediana %5.1f, p95 %5.1f mm, %3.0f%% acima de 6 mm (%d vért.)' % (rot, ob.name, mn*1000, ne, len(tudo), md*1000, p95*1000, acima*100, len(dentro)))
    return out
print('camadas: acessórios carregados')
