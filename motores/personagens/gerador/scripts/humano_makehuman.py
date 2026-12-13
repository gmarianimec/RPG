"""Pessoa da maquete a partir da malha base do MakeHuman (CC0, liberada em set/2020 — ver cabeçalho do base.obj).
Uso: /tmp/bl/bin/python humano_makehuman.py base.obj saida.glb [previa.png] [perfil=homem|mulher|menina]
     traje=aventureiro (jaqueta de manga comprida até o pulso, calça cargo, camiseta escura por baixo),
     altura=1.66 (altura final em m, pela escala do motor) e extra=extra.py (script executado antes da animação:
     acessórios presos aos ossos e cores da jaqueta). Cópia da skill maquete-3d, mudada só nesses pontos.
- Perfis: homem (1,75 m), mulher (1,64 m, rabo de cavalo baixo) e menina de ~7 anos (1,22 m, cabeça e rosto de criança, rabo
  de cavalo alto). O GLB fica no quadro de 1,75 m; a escala e os dados do perfil vão nos extras do esqueleto (o motor aplica).
  Depois: scripts/compactar_glb.py (~17% menor).
- Converte (decímetros, Y para cima, frente +Z) para metros, Z para cima, frente -Y, 1,75 m de altura.
- Esqueleto com os MESMOS nomes do humano_blender.py (mais 'dedos', onde o pé dobra), nas juntas marcadas da malha (grupos joint-*), pesos automáticos.
- Fecha braços e pernas (a malha vem em pose "A") e aplica como pose de repouso; roll 0 (mesma convenção da animação).
- Roupa pintada pelo osso dominante de cada região (camiseta, calça; pé = meia); olhos da malha; cabelo por casca (sem mechas:
  o volume vem das camadas de fios do motor); tênis de cano baixo em peças (solado, entressola, cabedal com UV, língua, cadarço), dobrando nos dedos.
- Os materiais saem lisos: o motor (realcarPessoa) troca por pele, tecido, couro e cabelo realistas pelo nome.
- Pé por dentro do tênis removido abaixo da gola; barra da calça acompanha o pé em até 35% nos últimos 5 cm.
- Animação (caminhada por cinemática inversa, parado), diagnóstico, prévia e exportação: a parte final do humano_blender.py.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OPC = dict(a.split('=', 1) for a in arg if '=' in a); arg = [a for a in arg if '=' not in a]
BASE, saida = arg[0], arg[1]; previa = arg[2] if len(arg) > 2 else None
# perfil=homem (padrão) | mulher | menina — mesma malha base e mesmo esqueleto; tudo é modelado no quadro de 1,75 m (as regiões
# de rosto e roupa do motor são posições nesse quadro) e a altura final vem da escala do nó raiz na exportação (mulher 1,64 m;
# menina ~7 anos 1,22 m, com a cabeça 16% maior antes da escala — criança tem cabeça proporcionalmente maior)
PERFIL_P = OPC.get('perfil', 'homem'); HOMEM = PERFIL_P == 'homem'; MULHER = PERFIL_P == 'mulher'; CRIANCA = PERFIL_P in ('menina', 'crianca')
assert HOMEM or MULHER or CRIANCA, 'perfil: homem | mulher | menina'
print('perfil:', PERFIL_P)
bpy.ops.wm.read_factory_settings(use_empty=True); cena = bpy.context.scene

# ---------------- lê o OBJ (só os grupos úteis) ----------------
V, grupos, cur = [], {}, None
import gzip
for ln in (gzip.open(BASE, 'rt') if BASE.endswith('.gz') else open(BASE)):
    if ln.startswith('v '): V.append(tuple(map(float, ln.split()[1:4])))
    elif ln.startswith('g '): cur = ln.split(None, 1)[1].strip(); grupos.setdefault(cur, [])
    elif ln.startswith('f ') and cur is not None: grupos[cur].append([int(t.split('/')[0]) - 1 for t in ln.split()[1:]])
# ---------------- forma de gente: alvos oficiais do MakeHuman (assets/pessoa/alvos, feitos por alvos_makehuman.py) ----------------
# A malha base é neutra (meio homem, meio mulher, sem idade). anat=mh (padrão quando o alvo do perfil existe) soma a forma
# esculpida para esta malha — homem, mulher ou menina — antes de tudo: proporções, ombros, tronco, membros, mãos e rosto.
# Com ela, os ajustes à mão feitos sobre a base neutra (braço mais comprido, corpo masculino, postura, tronco, pernas,
# braços, peitoral, orelha, rosto, rosto e cabeça de criança) são desfeitos mais abaixo. anat=base volta ao método antigo.
_alvo_arq = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'pessoa', 'alvos', ('menina' if CRIANCA else PERFIL_P) + '.target.gz')
MH = OPC.get('anat', 'mh' if os.path.exists(_alvo_arq) else 'base') == 'mh'
if MH:
    _V0 = [tuple(p) for p in V]                                                           # malha neutra (para o rosto jovem abaixo)
    V = [list(p) for p in V]; _n = 0
    for ln in gzip.open(_alvo_arq, 'rt'):
        if ln.startswith('#') or not ln.strip(): continue
        q = ln.split(); i = int(q[0]); V[i][0] += float(q[1]); V[i][1] += float(q[2]); V[i][2] += float(q[3]); _n += 1
    print(f'anatomia: alvo do MakeHuman para {PERFIL_P} ({_n} vértices)')
# jovem=0..1 (só homem): rosto de adolescente. A cabeça da criança (alvo 'menina') é trazida para o tamanho e o
# lugar da cabeça do homem (pescoço → cabeça casados) e misturada só da mandíbula para cima: olhos maiores em relação ao
# rosto, mandíbula e queixo menores, nariz curto, bochecha mais cheia. O corpo continua o do homem.
_JOV = float(OPC.get('jovem', 0)) if (MH and (HOMEM or MULHER)) else 0.0
if _JOV > 0:
    _arq_m = os.path.join(os.path.dirname(_alvo_arq), 'menina.target.gz'); Vm = [list(p) for p in _V0]
    for ln in gzip.open(_arq_m, 'rt'):
        if ln.startswith('#') or not ln.strip(): continue
        q = ln.split(); i = int(q[0]); Vm[i][0] += float(q[1]); Vm[i][1] += float(q[2]); Vm[i][2] += float(q[3])
    def _jc(VV, nome):
        ix = {i for f in grupos[nome] for i in f}; return [sum(VV[i][k] for i in ix)/len(ix) for k in range(3)]
    nh, hh, nm, hm = _jc(V, 'joint-neck'), _jc(V, 'joint-head'), _jc(Vm, 'joint-neck'), _jc(Vm, 'joint-head')
    _s = math.dist(nh, hh)/max(1e-6, math.dist(nm, hm))
    y0, y1 = nh[1] + 0.15*(hh[1] - nh[1]), nh[1] + 0.75*(hh[1] - nh[1])                  # do meio do pescoço até a mandíbula: transição
    for i in range(len(V)):
        y = V[i][1]
        if y <= y0: continue
        t_ = min(1.0, (y - y0)/(y1 - y0)); w_ = _JOV*t_*t_*(3 - 2*t_)
        alvo_ = [(Vm[i][k] - nm[k])*_s + nh[k] for k in range(3)]
        for k in range(3): V[i][k] += (alvo_[k] - V[i][k])*w_
    print(f'rosto jovem: {_JOV:.2f} da cabeça de criança (escala {_s:.3f})')
ymin = min(V[i][1] for f in grupos['body'] for i in f); ymax = max(V[i][1] for f in grupos['body'] for i in f)
K = 1.75/(ymax - ymin)
conv = lambda p: Vector((p[0]*K, -p[2]*K, (p[1] - ymin)*K))            # metros, Z para cima, frente = -Y
def junta(nome):
    ix = {i for f in grupos[nome] for i in f}; return sum((conv(V[i]) for i in ix), Vector()) / len(ix)
def malha(nome, grupos_usados):
    faces = [f for g in grupos_usados for f in grupos[g]]; usados = sorted({i for f in faces for i in f}); mapa = {v: k for k, v in enumerate(usados)}
    me = bpy.data.meshes.new(nome); me.from_pydata([conv(V[i]) for i in usados], [], [[mapa[i] for i in f] for f in faces]); me.update()
    ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    at_ = me.attributes.new('vid', 'INT', 'POINT')                                          # número do vértice no OBJ: identidade que atravessa cortes e remoções
    for k, i in enumerate(usados): at_.data[k].value = i
    return ob
corpo = malha('corpo', ['body'])
olhos = [malha(f'olho.{l}', [f'helper-{l.lower()}-eye']) for l in 'LR']

J = {n[6:]: junta(n) for n in grupos if n.startswith('joint-')}
# ---------------- mãos relaxadas: a malha base vem com a mão espalmada (dedos retos e abertos, mão "tensa"); antes do
# esqueleto, cada dedo dobra nas três juntas como numa mão em repouso (mais do indicador para o mínimo), os dedos se fecham
# um pouco para o médio e o polegar vem para a frente do indicador. Rotações da ponta para a base, com transição suave em
# cada junta (sem vinco). Palma: n = ±(direção dos dedos × mínimo→indicador), + na esquerda.
DOBRA = {2: (12, 20, 10), 3: (15, 25, 12), 4: (19, 29, 14), 5: (23, 32, 15), 1: (8, 10, 14)}    # (base, meio, ponta) em graus
FECHA = {2: 0.35, 3: 0.0, 4: 0.35, 5: 0.45, 1: 0.40}                                             # fração do ângulo até o médio (polegar: até o indicador)
def gira(v, piv, eixo, ang): return piv + Matrix.Rotation(math.radians(ang), 3, eixo) @ (v - piv)
def ss_m(a, b, x): t_ = max(0.0, min(1.0, (x - a)/(b - a))); return t_*t_*(3 - 2*t_)
for l in 'lr':
    sg = 1 if l == 'l' else -1
    P = {f: [J[f'{l}-finger-{f}-{k}'].copy() for k in range(1, 5)] for f in range(1, 6)}
    for f in P: P[f].append(P[f][3] + (P[f][3] - P[f][2]).normalized()*0.03)                  # a ponta do dedo vai além da última junta marcada
    along = (P[3][1] - J[f'{l}-hand']).normalized(); across = (P[2][0] - P[5][0]).normalized()
    npal = (along.cross(across)*sg).normalized()                                                   # sai da palma
    def dist_seg(v, a_, b_):
        ab = b_ - a_; t_ = max(0.0, min(1.0, (v - a_).dot(ab)/ab.length_squared)); return (v - (a_ + ab*t_)).length
    mao_c = J[f'{l}-hand']
    vs_ = [v for v in corpo.data.vertices if (v.co - mao_c).length < 0.24]
    dono_ = {}
    for v in vs_:
        best = None
        for f in range(1, 6):
            dd = min(dist_seg(v.co, P[f][k], P[f][k + 1]) for k in range(4))
            if best is None or dd < best[0]: best = (dd, f)
        f = best[1]; d0 = (P[f][1] - P[f][0]).normalized()
        if best[0] < 0.016 and (v.co - P[f][0]).dot(d0) > -0.012: dono_[v.index] = f
    for f in range(1, 6):
        base, meio, ponta = DOBRA[f]; pts = P[f]
        ids = [i for i, ff in dono_.items() if ff == f]
        if not ids: continue
        dirs = [(pts[k + 1] - pts[k]).normalized() for k in range(3)]
        # aproxima do médio (abdução) na base
        if f in FECHA and FECHA[f] > 0:
            dm = (P[2][1] - P[2][0]).normalized() if f == 1 else (P[3][1] - P[3][0]).normalized(); d0 = dirs[0]
            ang = math.degrees(d0.angle(dm))*FECHA[f]; ax_ = d0.cross(dm)
            if ax_.length > 1e-6:
                ax_.normalize()
                for i in ids:
                    v = corpo.data.vertices[i]; w = ss_m(-0.006, 0.010, (v.co - pts[0]).dot(d0)); v.co = gira(v.co, pts[0], ax_, ang*w)
                pts = [pts[0]] + [gira(p, pts[0], ax_, ang) for p in pts[1:]]; dirs = [(pts[k + 1] - pts[k]).normalized() for k in range(3)]
        for k, ang in ((2, ponta), (1, meio), (0, base)):                                          # da ponta para a base
            eixo = dirs[k].cross(npal).normalized()
            for i in ids:
                v = corpo.data.vertices[i]; w = ss_m(-0.005, 0.006, (v.co - pts[k]).dot(dirs[k]))
                if w > 0: v.co = gira(v.co, pts[k], eixo, ang*w)
corpo.data.update()

# ---------------- esqueleto em pose "A", nas juntas da malha ----------------
arm = bpy.data.armatures.new('esqueleto'); rig = bpy.data.objects.new('esqueleto', arm); cena.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
def osso(nome, a, b, pai=None, conecta=False):
    e = arm.edit_bones.new(nome); e.head = Vector(a); e.tail = Vector(b)
    if pai: e.parent = arm.edit_bones[pai]; e.use_connect = conecta
    return e
pel, sp2, sp4, nk, hd = J['pelvis'], J['spine-2'], J['spine-4'], J['neck'], J['head']
topo = Vector((0, hd.y, 1.75))
osso('quadris', pel, pel + Vector((0, 0, 0.11))); osso('coluna', pel + Vector((0, 0, 0.11)), sp2, 'quadris')
osso('peito', sp2, nk, 'coluna', True); osso('pescoco', nk, hd, 'peito', True); osso('cabeca', hd, topo, 'pescoco', True)
for l in 'LR':
    s = 1 if l == 'L' else -1; lo = l.lower()
    osso(f'clavicula.{l}', J[f'{lo}-clavicle'], J[f'{lo}-shoulder'], 'peito')
    osso(f'braco.{l}', J[f'{lo}-shoulder'], J[f'{lo}-elbow'], f'clavicula.{l}', True)
    osso(f'antebraco.{l}', J[f'{lo}-elbow'], J[f'{lo}-hand'], f'braco.{l}', True)
    osso(f'mao.{l}', J[f'{lo}-hand'], J[f'{lo}-finger-3-4'], f'antebraco.{l}', True)
    osso(f'coxa.{l}', J[f'{lo}-upper-leg'], J[f'{lo}-knee'], 'quadris')
    osso(f'canela.{l}', J[f'{lo}-knee'], J[f'{lo}-ankle'], f'coxa.{l}', True)
    osso(f'pe.{l}', J[f'{lo}-ankle'], J[f'{lo}-toe-3-1'], f'canela.{l}', True)
    osso(f'dedos.{l}', J[f'{lo}-toe-3-1'], J[f'{lo}-toe-3-4'], f'pe.{l}', True)        # dedos: o tênis dobra aqui ao tirar o calcanhar do chão
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT'); corpo.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')

# ---------------- fecha braços e pernas e aplica como repouso ----------------
ALVO = {  # direção desejada de cada osso (metros, frente = -Y): braço solto ao lado do corpo; coxa descendo para dentro
    # (braco_x/antebraco_x: quanto o braço e o antebraço abrem para fora; mais aberto afasta a mão de um quadril largo)
    # (a junta do quadril da malha neutra fica a ±11,6 cm: com a coxa a ~2,7° o joelho e o pé ficam a ±9,5 cm, como num
    # homem em pé — com a coxa a prumo as pernas saíam afastadas, joelho a 12 cm e pé a 12 cm do meio), canela a prumo
    'braco': Vector((float(OPC.get('braco_x', 0.035)), 0.012, -1)), 'antebraco': Vector((float(OPC.get('antebraco_x', 0.05)), -0.05, -1)), 'mao': Vector((0.01, -0.03, -1)),
    'coxa': Vector((-0.047, -0.008, -1)), 'canela': Vector((0.0, 0.03, -1))}
if MH:
    # ombro ao baixar o braço da pose "A": com os pesos automáticos o deltoide gira inteiro em volta da junta e o ombro vira um
    # canto reto ("cabide"). (1) os pesos em volta do ombro são suavizados (a pele do trapézio e do deltoide acompanha o braço
    # aos poucos); (2) a cintura escapular desce junto: a clavícula gira CLAV_DESCE graus (ritmo escapuloumeral) e o
    # acrômio baixa ~2 cm — o contorno pescoço → trapézio → deltoide volta a ser uma rampa que arredonda.
    _Wm = rig.matrix_world; _viz = defaultdict(list) if 'defaultdict' in globals() else None
    from collections import defaultdict
    _viz = defaultdict(list)
    for e in corpo.data.edges: a_, b_ = e.vertices; _viz[a_].append(b_); _viz[b_].append(a_)
    _ng = len(corpo.vertex_groups); _jo = [(_Wm @ rig.pose.bones[f'braco.{l}'].head) for l in 'LR']
    _reg = [v.index for v in corpo.data.vertices if min((v.co - j_).length for j_ in _jo) < float(OPC.get('ombro_raio', 0.15))]
    _wv = {i: {g.group: g.weight for g in corpo.data.vertices[i].groups} for i in set(_reg) | {j for i in _reg for j in _viz[i]}}
    for _ in range(int(OPC.get('ombro_liso', 6))):
        _nv = {}
        for i in _reg:
            k_ = 1 - ss_m(0.10, 0.15, min((corpo.data.vertices[i].co - j_).length for j_ in _jo)) if True else 1
            acc = defaultdict(float)
            for j in _viz[i]:
                for g_, w_ in _wv.get(j, {}).items(): acc[g_] += w_/len(_viz[i])
            _nv[i] = {g_: _wv[i].get(g_, 0.0)*(1 - 0.5*k_) + acc.get(g_, 0.0)*0.5*k_ for g_ in set(_wv[i]) | set(acc)}
        _wv.update(_nv)
    for i in _reg:
        tot = sum(_wv[i].values()) or 1.0
        for g_, w_ in _wv[i].items():
            if w_/tot > 0.002: corpo.vertex_groups[g_].add([i], w_/tot, 'REPLACE')
            else: corpo.vertex_groups[g_].remove([i])
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
CLAV_DESCE = float(OPC.get('clav', 6.0)) if MH else 0.0
for base in (('clavicula',) if MH else ()) + ('braco', 'antebraco', 'mao', 'coxa', 'canela'):
    for l in 'LR':
        s = 1 if l == 'L' else -1; pb = rig.pose.bones[f'{base}.{l}']; bpy.context.view_layer.update()
        atual = (pb.tail - pb.head).normalized()
        if base == 'clavicula': alvo = Matrix.Rotation(math.radians(s*CLAV_DESCE), 3, 'Y') @ atual
        else: alvo = ALVO[base].copy(); alvo.x *= s
        alvo.normalize()
        q = atual.rotation_difference(alvo); pb.rotation_mode = 'QUATERNION'
        m = pb.matrix.copy(); m3 = q.to_matrix().to_4x4(); nova = Matrix.Translation(pb.head) @ m3 @ Matrix.Translation(-pb.head) @ m
        pb.matrix = nova
bpy.context.view_layer.update(); bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.objects.active = corpo
mod = next(md for md in corpo.modifiers if md.type == 'ARMATURE'); bpy.ops.object.modifier_apply(modifier=mod.name)   # grava a deformação
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode='EDIT')
for e in arm.edit_bones: e.roll = 0.0                                            # mesma convenção de eixos do humano_blender.py
bpy.ops.object.mode_set(mode='OBJECT')
md = corpo.modifiers.new('esqueleto', 'ARMATURE'); md.object = rig
if MH:                                                                                  # os ajustes à mão abaixo valem para a base neutra: com o alvo do MakeHuman são desfeitos antes do tênis
    _snap_v = [v.co.copy() for v in corpo.data.vertices]
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    _snap_o = {e.name: (e.head.copy(), e.tail.copy()) for e in arm.edit_bones}
    bpy.ops.object.mode_set(mode='OBJECT')
# ---------------- braço mais comprido: a malha neutra tem úmero de ~24 cm (cotovelo a 1,17 m, ponta dos dedos a 0,745 m);
# num homem de 1,75 m o braço (ombro → cotovelo) tem ~28–32 cm. Estica 4 cm: o cotovelo desce a ~1,13 m, mão e antebraço
# descem inteiros e a manga da camiseta (a 17 cm do ombro) passa a deixar à mostra o bíceps e o tríceps de baixo ----------------
ALONGA = 0.04
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
dir_braco = {}
for l in 'LR':
    eb = arm.edit_bones; b_ = eb[f'braco.{l}']; h0, t0 = b_.head.copy(), b_.tail.copy(); d_ = (t0 - h0).normalized(); dir_braco[l] = (h0, t0, d_)
    filhos = [eb[f'antebraco.{l}'], eb[f'mao.{l}']] + [e for e in eb if e.parent and e.parent.name == f'mao.{l}']
    pos = [(e, e.head.copy(), e.tail.copy()) for e in filhos]
    b_.tail = t0 + d_*ALONGA
    for e, hh, tt in pos: e.head = hh + d_*ALONGA; e.tail = tt + d_*ALONGA
for e in arm.edit_bones: e.roll = 0.0
bpy.ops.object.mode_set(mode='OBJECT')
gid_ = {g.name: g.index for g in corpo.vertex_groups}
for l in 'LR':
    h0, t0, d_ = dir_braco[l]; Lb_ = (t0 - h0).length
    ib, ia, im = gid_.get(f'braco.{l}'), gid_.get(f'antebraco.{l}'), gid_.get(f'mao.{l}')
    for v in corpo.data.vertices:
        w = {g.group: g.weight for g in v.groups}; wb_, wa_, wm_ = w.get(ib, 0.0), w.get(ia, 0.0), w.get(im, 0.0)
        if wb_ + wa_ + wm_ < 0.01: continue
        t_ = max(0.0, min(1.0, (v.co - h0).dot(d_)/Lb_))
        v.co += d_*(ALONGA*(wb_*t_ + wa_ + wm_))
corpo.data.update()
# ---------------- corpo masculino (a malha base é neutra): peito plano, quadril estreito, ombros largos ----------------
vs = corpo.data.vertices
# mama da base neutra: some como membrana — a frente (y) dentro de um disco de 10,5 cm em volta do ponto mais saliente é
# relaxada (média dos vizinhos, borda fixa) até virar superfície lisa, sem monte nem mamilo. Comprimir em direção a um anel
# (o que era feito) deixava a borda redonda do monte com o miolo achatado: peito "amassado", de mama apertada.
viz_m = {}
for e in corpo.data.edges: a_, b_ = e.vertices; viz_m.setdefault(a_, []).append(b_); viz_m.setdefault(b_, []).append(a_)
def ssm(a, b, x): t_ = max(0.0, min(1.0, (x - a)/(b - a))); return t_*t_*(3 - 2*t_)
for sx in ((1, -1) if not MULHER else ()):                                              # mulher: o volume da base fica (seios)
    cand = [v for v in vs if 0.04 < sx*v.co.x < 0.17 and 1.17 < v.co.z < 1.39 and v.co.y < 0.03]
    bico = min(cand, key=lambda v: v.co.y).co.copy(); R0, R1 = 0.075, 0.105
    w_m = {v.index: 1 - ssm(R0, R1, math.hypot(v.co.x - bico.x, v.co.z - bico.z)) for v in vs
           if math.hypot(v.co.x - bico.x, v.co.z - bico.z) < R1 and v.co.y < bico.y + 0.06}
    Ym = {i: vs[i].co.y for i in w_m}
    for _ in range(160):
        Ym = {i: Ym[i] + w_m[i]*(sum(Ym.get(j, vs[j].co.y) for j in viz_m[i])/len(viz_m[i]) - Ym[i])*0.9 for i in w_m}
    y_antes = bico.y
    for i, y_ in Ym.items(): vs[i].co.y = y_
    print(f'peito {"LR"[sx < 0]}: ponto mais saliente y={y_antes:+.3f} → {min(Ym[i] for i in w_m):+.3f} (mama de {abs(min(Ym[i] for i in w_m) - y_antes)*100:.1f} cm virou membrana)')
for v in vs:
    x, y, z = v.co
    if 0.78 < z < 1.05 and abs(x) < 0.22 and not MULHER: v.co.x = x*(1 - 0.08*min(1, (z - 0.78)/0.07, (1.05 - z)/0.07))   # quadril mais estreito (≈ largura do peito); a mulher fica com o quadril da base
# ---------------- postura: barriga recolhida e lombar menos funda (a malha neutra tem curva lombar de ~5 cm) ----------------
Y0 = rig.pose.bones['pe.L'].head.y                                                     # referência: tornozelo
def janela(z, a, b, borda=0.05): return 0.5 - 0.5*math.cos(math.pi*max(0.0, min(1.0, (z - a)/borda, (b - z)/borda)))
for v in vs:
    x, y, z = v.co; r = y - Y0
    if 1.00 < z < 1.27 and abs(x) < 0.17 and r < -0.143:                                 # barriga: não passa da linha do peito
        lado = 1 - min(1.0, abs(x)/0.17)**2
        v.co.y = y + ((-0.143 + Y0) - y)*0.8*janela(z, 1.00, 1.27)*lado
    if 1.02 < z < 1.32 and abs(x) < 0.15 and r > 0.0:                                     # lombar: preenche até ~2,5 cm de curva
        alvo = 0.098 + (0.064 - 0.098)*(z - 0.95)/0.40 - 0.025                           # reta entre glúteo (0,95 m) e dorso (1,35 m), menos 2,5 cm
        if r < alvo:
            lado = 1 - min(1.0, abs(x)/0.15)**2
            v.co.y = y + ((alvo + Y0) - y)*janela(z, 1.02, 1.32, 0.07)*lado
um = [v for v in vs if abs(v.co.x) < 0.02 and 0.98 < v.co.z < 1.14 and v.co.y < Y0 - 0.10]      # umbigo: a depressão mais funda da frente, na linha do meio
if um:
    cu = max(um, key=lambda v: v.co.y).co.copy()
    viz = [v for v in vs if abs(v.co.x - cu.x) < 0.035 and abs(v.co.z - cu.z) < 0.035 and v.co.y < Y0 - 0.08]
    anel = [v.co.y for v in viz if 0.022 < math.hypot(v.co.x - cu.x, v.co.z - cu.z) < 0.032]
    if anel:
        ya = sorted(anel)[len(anel)//2]
        for v in viz:
            r = math.hypot(v.co.x - cu.x, v.co.z - cu.z)
            if r < 0.025 and v.co.y > ya: v.co.y = ya + (v.co.y - ya)*(r/0.025)**2   # preenche sem degrau
for v in vs:                                                                              # glúteos masculinos: menos projeção atrás
    x, y, z = v.co; r = y - Y0
    if 0.78 < z < 1.04 and r > 0.075 and abs(x) < 0.19 and not MULHER:
        v.co.y = y - (r - 0.075)*0.65*janela(z, 0.78, 1.04, 0.07)
# ---------------- proporções do tronco: "V" masculino (peito ~34 cm > cintura ~29 cm), peito mais fundo que a barriga ----------------
pesos_braco = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
for v in vs:
    x, y, z = v.co; wb = sum(g.weight for g in v.groups if g.group in pesos_braco)
    sgn = 1 if x >= 0 else -1
    wbn = min(1.0, wb/0.5); wbn = wbn*wbn*(3 - 2*wbn)                                    # mistura gradual braço × tronco (sem degrau na lateral)
    larg = janela(z, 1.11, 1.42, 0.09)                                                   # caixa torácica e peito mais largos
    v.co.x = (x*(1 + 0.18*larg*HOMEM))*(1 - wbn) + (x + sgn*0.020*HOMEM)*wbn               # braços se afastam o que o peito cresce (+0,8 cm: ombros de ~50 cm); só no homem
    x, y, z = v.co; r = y - Y0
    if abs(x) < 0.17 and wb < 0.3 and HOMEM:
        lado = 1 - min(1.0, abs(x)/0.17)**2
        if r < -0.09: v.co.y = y - 0.013*janela(z, 1.16, 1.40, 0.08)*lado + 0.010*janela(z, 1.00, 1.17, 0.05)*lado   # peitoral à frente; barriga para trás
        elif r > 0.02: v.co.y = y + 0.008*janela(z, 1.18, 1.42, 0.08)*lado                                              # dorsal
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')                   # ossos dos braços acompanham
for l in 'LR':                                                                            # cada ponto uma vez só: ossos ligados dividem a junta
    sgn = 1 if l == 'L' else -1; eb = arm.edit_bones                                          # (somar no pai e no filho levava cotovelo e punho 4 cm
    pts_ = [eb[f'braco.{l}'].head.copy(), eb[f'braco.{l}'].tail.copy(), eb[f'antebraco.{l}'].tail.copy(), eb[f'mao.{l}'].tail.copy()]   # para fora: o eixo passava rente à pele de fora)
    for p_ in pts_: p_.x += sgn*0.020*HOMEM
    pts_[0].x += sgn*0.020                                                                  # ombro: +2 cm a mais (a junta do MakeHuman fica 5,4 cm dentro da face do deltoide; ~3,5 cm é o certo)
    eb[f'braco.{l}'].head = pts_[0]; eb[f'braco.{l}'].tail = pts_[1]; eb[f'antebraco.{l}'].head = pts_[1]; eb[f'antebraco.{l}'].tail = pts_[2]
    eb[f'mao.{l}'].head = pts_[2]; eb[f'mao.{l}'].tail = pts_[3]
    for e in [e for e in eb if e.parent and e.parent.name == f'mao.{l}']: e.head.x += sgn*0.020; e.tail.x += sgn*0.020
    arm.edit_bones[f'clavicula.{l}'].tail.x = pts_[0].x
for e in arm.edit_bones: e.roll = 0.0
bpy.ops.object.mode_set(mode='OBJECT')
# antebraço: massa muscular no terço de cima (22,9 → ~26 cm de circunferência), afinando até o punho
gab = {g.index: g.name for g in corpo.vertex_groups}
for l in 'LR':
    b_ = rig.data.bones[f'antebraco.{l}']; A = b_.head_local.copy(); B = b_.tail_local.copy(); ax = (B - A); Lb = ax.length; ax.normalize()
    gi = next(i for i, n in gab.items() if n == f'antebraco.{l}')
    for v in vs:
        w_ = next((g.weight for g in v.groups if g.group == gi), 0.0)
        if w_ < 0.05: continue
        t = (v.co - A).dot(ax)/Lb
        if not (-0.15 < t < 1.0): continue
        bump = max(0.0, 1 - abs(t - 0.28)/0.62)
        c = A + ax*(t*Lb); v.co = c + (v.co - c)*(1 + (0.14 if HOMEM else 0.05 if MULHER else 0.0)*bump*min(1.0, w_/0.6))
# ---------------- pernas: forma de homem (referência anatômica de frente e de costas, normalizada a 1,75 m) ----------------
# A malha neutra tem coxa fina (15,7 cm de largura no alto, 12,9 no meio; referência 17,1 e 14,4), panturrilha rasa (11,4 × 12,3)
# e quadril largo nos trocânteres. Em volta do eixo de cada osso: adutores no alto por dentro, vasto lateral por fora,
# quadríceps na frente, vasto medial (a "gota" acima do joelho por dentro), joelho sem mudança, panturrilha (gastrocnêmio,
# cabeça medial maior e mais baixa) atrás e dos lados, e o quadril 1,2 cm mais estreito de cada lado por fora.
def sino(z, c, l): return math.exp(-0.5*((z - c)/l)**2)
gpb = {g.index: g.name.split('.')[0] for g in corpo.vertex_groups}
for l in 'LR':
    sg = 1 if l == 'L' else -1
    H_, K_, A_ = [rig.data.bones[n].head_local.copy() for n in (f'coxa.{l}', f'canela.{l}', f'pe.{l}')]
    for v in corpo.data.vertices:
        x, y, z = v.co
        if sg*x <= 0 or z > 0.92 or z < 0.09: continue
        wb = sum(g.weight for g in v.groups if gpb.get(g.group) in ('braco', 'antebraco', 'mao'))
        if wb > 0.05: continue                                                                  # mãos pendem ao lado da coxa
        if z >= K_.z: u = (H_.z - z)/(H_.z - K_.z); c = H_.lerp(K_, max(0.0, min(1.0, u)))
        else: u = (K_.z - z)/(K_.z - A_.z); c = K_.lerp(A_, max(0.0, min(1.0, u)))
        dx, dy = x - c.x, y - c.y; med = sg*dx < 0; fr = dy < 0
        sx = 0.0; sy = 0.0
        if med: sx += 0.10*sino(z, 0.74, 0.05)*janela(z, 0.60, 0.84, 0.05) + 0.08*sino(z, 0.62, 0.05) + 0.09*sino(z, 0.535, 0.03) + 0.10*sino(z, 0.32, 0.05)
        else: sx += 0.08*sino(z, 0.64, 0.08)*janela(z, 0.50, 0.80, 0.06) + 0.05*sino(z, 0.35, 0.05)
        if fr: sy += 0.06*sino(z, 0.64, 0.08)*janela(z, 0.50, 0.80, 0.06)
        else: sy += 0.06*sino(z, 0.34, 0.05)
        kp = 1.0 if HOMEM else 0.45 if MULHER else 0.0                                   # mulher: metade (coxa cheia, panturrilha menor); menina: perna da base
        v.co.x = c.x + dx*(1 + sx*kp); v.co.y = c.y + dy*(1 + sy*kp)
corpo.data.update()
# ---------------- tronco: silhueta de homem pela mesma referência (larguras de frente sem roupa, 1,75 m) ----------------
# A malha neutra tem bacia de pera: mais larga no alto do quadril (0,95–1,05 m, ~34 cm) que nos trocânteres (~31) e que o
# peito (~31), cintura fina (~27). Referência: quadril ~33,5 → cintura ~29 em 1,12 m → peito/dorsais ~33,5 em 1,32 m.
# A largura de cada altura é medida cortando a malha (sem braços) e escalada em x até o perfil; depois: barriga baixa 1,2 cm
# mais recolhida, trapézio subindo do ombro ao pescoço, pescoço mais grosso e deltoide mais cheio, braços 0,8 cm para fora.
gpb = {g.index: g.name.split('.')[0] for g in corpo.vertex_groups}
pb_braco = [sum(g.weight for g in v.groups if gpb.get(g.group) in ('braco', 'antebraco', 'mao')) for v in corpo.data.vertices]
def larguras(zs):
    Vw = [v.co for v in corpo.data.vertices]; out = {}
    for z in zs:
        xs = []
        for p_ in corpo.data.polygons:
            vs_ = list(p_.vertices)
            if sum(pb_braco[k] for k in vs_)/len(vs_) > 0.4: continue
            for a_ in range(len(vs_)):
                P_, Q_ = Vw[vs_[a_]], Vw[vs_[(a_ + 1) % len(vs_)]]
                if (P_.z - z)*(Q_.z - z) < 0: u_ = (z - P_.z)/(Q_.z - P_.z); xs.append(P_.x + (Q_.x - P_.x)*u_)
        out[z] = (max(xs) - min(xs)) if xs else None
    return out
PERFIL = [(0.88, 0.335), (0.92, 0.330), (0.96, 0.320), (1.00, 0.310), (1.04, 0.300), (1.08, 0.293), (1.12, 0.290), (1.16, 0.294),
          (1.20, 0.305), (1.24, 0.320), (1.28, 0.330), (1.32, 0.336)]
def alvo_larg(z):
    for (z0, w0), (z1, w1) in zip(PERFIL, PERFIL[1:]):
        if z0 <= z <= z1: t_ = (z - z0)/(z1 - z0); t_ = t_*t_*(3 - 2*t_); return w0 + (w1 - w0)*t_
    return None
if CRIANCA: PERFIL = [(0.88, 0.312), (0.96, 0.302), (1.04, 0.295), (1.12, 0.290), (1.20, 0.293), (1.28, 0.302), (1.32, 0.306)]   # menina: sem cintura marcada nem quadril de mulher
zs_ = [round(0.84 + 0.01*k, 3) for k in range(53)]; atual = larguras(zs_)
fat = {z: (alvo_larg(z)/atual[z] if alvo_larg(z) and atual[z] else 1.0) for z in zs_}
for _ in range(3): fat = {z: (fat.get(round(z - 0.01, 3), fat[z]) + 2*fat[z] + fat.get(round(z + 0.01, 3), fat[z]))/4 for z in zs_}
def fator(z):
    if z <= 0.84 or z >= 1.36: return 1.0
    k = (z - 0.84)/0.01; i0 = int(k); a_ = k - i0; z0 = round(0.84 + 0.01*i0, 3); z1 = round(min(1.36, z0 + 0.01), 3)
    f = fat.get(z0, 1.0)*(1 - a_) + fat.get(z1, 1.0)*a_
    w = min(1.0, (z - 0.84)/0.04, (1.36 - z)/0.04)                                         # some nas pontas
    return 1 + (max(0.86, min(1.14, f)) - 1)*max(0.0, w)
for i_, v in enumerate(corpo.data.vertices):
    x, y, z = v.co
    if not (0.84 < z < 1.36): continue
    wl = (1 - min(1.0, pb_braco[i_]/0.3))*(0.0 if MULHER else 1.0)                         # a mulher fica com o tronco da base (cintura fina, quadril)
    if wl > 0: v.co.x = x*(1 + (fator(z) - 1)*wl)
    if -0.16 < x < 0.16 and y - Y0 < -0.10:                                                 # barriga baixa recolhida (o peito fica à frente)
        v.co.y = y + 0.012*janela(z, 0.90, 1.08, 0.05)*(1 - (abs(x)/0.16)**2)
corpo.data.update()
print('tronco: larguras', ' '.join(f'{z:.2f}:{(atual[z] or 0)*100:.1f}→{(alvo_larg(z) or 0)*100:.1f}' for z in zs_[::4]))
# pescoço mais grosso (largura ~12 cm, a malha tem ~9,5) e deltoide mais cheio
for i_, v in enumerate(corpo.data.vertices):
    x, y, z = v.co
    if pb_braco[i_] < 0.2 and 1.46 < z < 1.545 and abs(x) < 0.075:
        wc = sum(g.weight for g in v.groups if gpb.get(g.group) == 'cabeca')                  # mandíbula e rosto ficam como estão
        kn_ = 0.18 if HOMEM else 0.04 if MULHER else 0.06
        w = janela(z, 1.46, 1.545, 0.03)*max(0.0, 1 - wc/0.4); v.co.x = x*(1 + kn_*w); v.co.y = Y0 + 0.005 + (y - Y0 - 0.005)*(1 + 0.04*w*kn_/0.18)
for l in 'LR':
    sg = 1 if l == 'L' else -1; J_ = rig.data.bones[f'braco.{l}'].head_local.copy()
    for i_, v in enumerate(corpo.data.vertices):
        if pb_braco[i_] < 0.05 or sg*v.co.x <= 0: continue
        d_ = v.co - J_; r_ = d_.length
        if r_ > 0.12 or v.co.z < J_.z - 0.11: continue
        lat = max(0.0, d_.normalized().x*sg)                                               # lado de fora e de cima do ombro
        w = (1 - r_/0.12)*min(1.0, 0.3 + lat + max(0.0, d_.normalized().z))
        v.co = J_ + d_*(1 + 0.07*w*HOMEM)
corpo.data.update()
# ---------------- braços: deltoide, bíceps, tríceps e antebraço (referência: braço ~9,5 cm de largura no meio; a malha
# neutra tinha ~7,7 de largura e ~8,2 de profundidade — braço fino, ~25 cm de circunferência) ----------------
# Volumes como saliências gaussianas em volta do eixo de cada osso: t ao longo do osso (0 = junta de cima) e θ em volta
# (0 = frente, +90° = fora, 180° = trás, −90° = dentro). Braço pendendo com a palma para a coxa: bíceps na frente.
MUSC = {'braco': [  # (t, θ°, amplitude, σt, σθ°)
            (0.18, 90, 0.15, 0.12, 55), (0.14, 30, 0.08, 0.10, 35), (0.18, 150, 0.08, 0.10, 35),        # deltoide: médio, anterior, posterior
            (0.47, 90, -0.04, 0.05, 25),                                                              # inserção do deltoide (o "V" no meio do braço)
            (0.60, 0, 0.28, 0.16, 36), (0.55, -40, 0.07, 0.15, 30),                                   # bíceps (e cabeça curta)
            (0.36, 180, 0.18, 0.19, 44), (0.36, 125, 0.09, 0.13, 28), (0.86, 180, -0.03, 0.06, 40),   # tríceps: longa, lateral; tendão chato acima do cotovelo
            (0.62, 95, -0.015, 0.12, 14), (0.55, -90, -0.01, 0.15, 20),                              # sulcos entre bíceps e tríceps (fora e dentro), rasos
            (0.74, 80, 0.13, 0.13, 32), (0.72, -85, 0.07, 0.13, 30), (0.60, 0, 0.05, 0.30, 180)],     # braquial (fora e dentro: braço largo de frente); massa geral
        'antebraco': [(0.24, 30, 0.06, 0.15, 35), (0.28, -40, 0.04, 0.16, 35), (0.30, 150, 0.03, 0.15, 35),   # braquiorradial, flexores, extensores
                      (0.25, 90, -0.08, 0.22, 35), (0.25, -90, -0.06, 0.22, 35)]}   # de frente (palma para a coxa) o antebraço é fino: não passa do braço
def gau(d, s): return math.exp(-0.5*(d/s)**2)
for l in 'LR':
    sg = 1 if l == 'L' else -1
    for osso, lista in MUSC.items():
        b_ = rig.data.bones[f'{osso}.{l}']; A_ = b_.head_local.copy(); B_ = b_.tail_local.copy(); ax = (B_ - A_); Lb = ax.length; ax.normalize()
        fr = Vector((0, -1, 0)); fr = (fr - ax*fr.dot(ax)).normalized(); la = ax.cross(fr).normalized()
        if la.x*sg < 0: la = -la                                                                  # "fora" aponta para longe do corpo
        gi = next((g.index for g in corpo.vertex_groups if g.name == f'{osso}.{l}'), None)
        if gi is None: continue
        for v in corpo.data.vertices:
            w_ = next((g.weight for g in v.groups if g.group == gi), 0.0)
            if w_ < 0.05: continue
            d_ = v.co - A_; t = d_.dot(ax)/Lb
            if not (-0.1 < t < 1.05): continue
            c = A_ + ax*(t*Lb); rv = v.co - c; r_ = rv.length
            if r_ < 1e-5: continue
            th = math.degrees(math.atan2(rv.dot(la), rv.dot(fr)))
            amp = 0.0
            for (tc, thc, a_, st, sth) in lista:
                dth = (th - thc + 180) % 360 - 180; amp += a_*gau(t - tc, st)*gau(dth, sth)
            if osso == 'braco' and th < -45: amp *= min(1.0, max(0.0, (t - 0.15)/0.25))           # por dentro, perto do sovaco: não entra no tronco
            v.co = c + rv*(1 + amp*(1.0 if HOMEM else 0.35 if MULHER else 0.12)*min(1.0, w_/0.6))
corpo.data.update()
# ombro: linha do pescoço ao deltoide em rampa (~16°), da base do pescoço (|x| 0,07 m, 1,486 m) ao acrômio (0,19 m, 1,452 m)
# e seguindo pela calota do deltoide. A malha tinha o alto plano em ~1,466 m até 0,19 m e virava num canto (ombro de
# ombreira, sobretudo de costas). A crista (topo de cada |x|, por raios de cima) vai à curva; a casca de cima (até 3,5 cm
# abaixo do topo local) sobe ou desce junto, com o mesmo deslocamento em toda a largura frente–costas, sem degrau.
from mathutils.bvhtree import BVHTree
def ss_(a, b, x): t_ = max(0.0, min(1.0, (x - a)/(b - a))); return t_*t_*(3 - 2*t_)
def z_ombro(ax_):
    if ax_ <= 0.19: return 1.452 + 0.034*max(0.0, 1 - (ax_ - 0.07)/0.12)**1.25
    d_ = ax_ - 0.19; return 1.452 - 0.15*d_ - 3.0*d_*d_
_bvh = BVHTree.FromPolygons([v.co.copy() for v in corpo.data.vertices], [p.vertices[:] for p in corpo.data.polygons])
def topo_em(x, y):
    h_ = _bvh.ray_cast(Vector((x, y, 1.505)), Vector((0, 0, -1)), 0.14); return h_[0].z if h_[0] is not None else None
XS_ = [0.060 + 0.005*k for k in range(41)]; crista = []
for xk in XS_:
    hs = [topo_em(xk, Y0 + 0.005*j) for j in range(-12, 13)]; hs = [h for h in hs if h is not None and h < 1.50]
    crista.append(max(hs) if hs else None)
dz_ = [(z_ombro(xk) - c) if c is not None else 0.0 for xk, c in zip(XS_, crista)]
dz_ = [max(-0.02, min(0.012 if xk < 0.20 else 0.0, d)) for xk, d in zip(XS_, dz_)]                # fora do acrômio só baixa (a lateral do deltoide fica)
for _ in range(2): dz_ = [(dz_[max(0, k - 1)] + 2*dz_[k] + dz_[min(len(dz_) - 1, k + 1)])/4 for k in range(len(dz_))]
def dz_em(ax_):
    t_ = max(0.0, min(len(XS_) - 1.001, (ax_ - XS_[0])/0.005)); k = int(t_); return dz_[k] + (dz_[k + 1] - dz_[k])*(t_ - k)
print('ombro: crista antes→alvo (cm)', ' '.join(f'{xk*100:.0f}:{(c or 0)*100:.1f}→{z_ombro(xk)*100:.1f}' for xk, c in list(zip(XS_, crista))[::4]))
for i_, v in enumerate(corpo.data.vertices):
    x, y, z = v.co; ax_ = abs(x); ry = y - Y0
    if not (0.05 < ax_ < 0.25 and 1.37 < z < 1.505 and -0.10 < ry < 0.095): continue
    zt_ = topo_em(x, y)
    if zt_ is None or zt_ < z - 0.002: continue
    w = ss_(0.05, 0.075, ax_)*(1 - ss_(0.215, 0.24, ax_))*ss_(-0.10, -0.065, ry)*(1 - ss_(0.06, 0.095, ry))*max(0.0, 1 - (zt_ - z)/0.035)
    v.co.z = z + dz_em(ax_)*w
# calota do deltoide mais redonda: no corte de frente, a quina de cima e de fora (≈50° acima da horizontal, a partir da
# junta do ombro) entra ~7 mm — a rampa do trapézio continua pelo ombro em vez de virar num canto
for l in 'LR':
    sg = 1 if l == 'L' else -1; J_ = rig.data.bones[f'braco.{l}'].head_local.copy()
    for v in corpo.data.vertices:
        d_ = v.co - J_; lat_ = sg*d_.x; r_ = math.hypot(lat_, d_.z)
        if lat_ <= 0 or d_.z <= 0 or not (0.02 < r_ < 0.075) or abs(d_.y) > 0.065: continue
        fi = math.degrees(math.atan2(d_.z, lat_))
        g_ = math.exp(-0.5*((fi - 50)/26)**2)*ss_(0.02, 0.03, r_)*(1 - ss_(0.06, 0.075, r_))*(1 - ss_(0.04, 0.065, abs(d_.y)))
        k_ = 1 - 0.20*g_; v.co.x = J_.x + sg*lat_*k_; v.co.z = J_.z + d_.z*k_
corpo.data.update()
# ---------------- peitoral: peito de homem, não de mulher ----------------
# Depois de achatar a mama da base neutra o peito ficava com a frente mais saliente embaixo (1,26 m) e o alto recuado
# (4,7 cm atrás em 1,38 m): de lado e de 3/4 isso é perfil de busto, e uma borda de baixo funda (prateleira) piora.
# Peitoral masculino: o alto do peito cheio logo abaixo da clavícula (até +2 cm em 1,38 m), a frente mais saliente na
# metade (1,28–1,30 m) e a borda de baixo como um degrau raso (~1 cm) quase horizontal até além do mamilo (1,24 m),
# subindo para a axila (~1,31 m em |x| 0,155). No meio, o esterno vem junto (40%) com um sulco raso entre os peitorais e
# o fim dele recua ~8 mm (a base neutra tinha ali o ponto mais saliente do peito).
# Só a casca da frente (normal para a frente) e sem peso de braço (a prega da axila acompanha a junta).
def interp_(t, tab):
    if t <= tab[0][0]: return tab[0][1]
    for (t0, v0), (t1, v1) in zip(tab, tab[1:]):
        if t <= t1: u_ = (t - t0)/(t1 - t0); u_ = u_*u_*(3 - 2*u_); return v0 + (v1 - v0)*u_
    return tab[-1][1]
P_ALTO = [(1.20, 0.006), (1.26, 0.006), (1.30, 0.007), (1.32, 0.009), (1.34, 0.012), (1.36, 0.015), (1.38, 0.016), (1.40, 0.012), (1.42, 0.007), (1.44, 0.002), (1.46, 0.0)]
P_BORDA = [(-0.08, 0.0), (-0.04, -0.001), (0.0, 0.0015), (0.03, 0.004), (0.06, 0.0065), (0.09, 0.05)]   # (altura − borda, máximo): degrau macio, sem vinco
def zb_pe(ax_): return 1.24 + 0.09*ss_(0.105, 0.175, ax_)
nrm_p = [v.normal.copy() for v in corpo.data.vertices]
gbp = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
for v in (corpo.data.vertices if HOMEM else ()):
    x, y, z = v.co; ax_ = abs(x)
    if not (1.10 < z < 1.47 and ax_ < 0.18 and y - Y0 < -0.03): continue
    wf = ss_(0.2, 0.6, -nrm_p[v.index].y)
    if wf <= 0: continue
    wt = 1 - ss_(0.15, 0.5, sum(g.weight for g in v.groups if g.group in gbp))
    if wt <= 0: continue
    P_ = min(interp_(z, P_ALTO), interp_(z - zb_pe(ax_), P_BORDA))*(1 - 0.45*ss_(0.07, 0.15, ax_))   # mais fino para os lados: de cima o peito arredonda
    P_ *= (0.4 + 0.6*ss_(0.0, 0.02, ax_))*(1 - ss_(0.135, 0.18, ax_))                           # esterno junto (40%); some na axila
    G = 0.003*(1 - ss_(0.0, 0.02, ax_))*ss_(1.23, 1.27, z)*(1 - ss_(1.35, 1.40, z))             # sulco entre os peitorais
    G += 0.008*(1 - ss_(0.0, 0.045, ax_))*ss_(1.16, 1.21, z)*(1 - ss_(1.26, 1.31, z))           # fim do esterno recuado: os peitorais se encontram num "V" sobre a boca do estômago
    v.co.y = y + (-P_ + G)*wf*wt
corpo.data.update()
# ---------------- menina: peito de criança, liso ----------------
# A membrana tira o monte, mas o perfil que sobra (frente ~1 cm mais saliente em x ±9 cm, z 1,26 m, com dobra embaixo em
# 1,20 m) ainda lê como busto. Na criança a frente do tronco é um barril só: a casca da frente (|x| < 16 cm, 1,08–1,47 m)
# é ajustada por mínimos quadrados a um polinômio liso — quártico na altura, par em x (x², x⁴, x⁶ com termos cruzados) —
# que não tem como fazer dois montes; os vértices vão até ele, com transição nas bordas (axila, clavícula, barriga).
if CRIANCA:
    import numpy as np
    def base_cr(x, z):
        t = (z - 1.27)/0.2; X = x*x/0.01
        return np.stack([np.ones_like(t), t, t*t, t**3, t**4, X, X*t, X*t*t, X*X, X*X*t, X*X*X], 1)
    _wb = np.array([sum(g.weight for g in v.groups if g.group in gbp) for v in corpo.data.vertices])
    _P = np.array([tuple(v.co) for v in corpo.data.vertices]); _Ny = np.array([nrm_p[v.index].y for v in corpo.data.vertices])
    _x, _y, _z = _P[:, 0], _P[:, 1], _P[:, 2]
    _reg = (np.abs(_x) < 0.16) & (_z > 1.08) & (_z < 1.47) & (_y - Y0 < -0.02) & (-_Ny > 0.3) & (_wb < 0.1)
    _c, *_ = np.linalg.lstsq(base_cr(_x[_reg], _z[_reg]), _y[_reg], rcond=None)
    _yf = base_cr(_x, _z) @ _c; mud_ = 0.0
    for v in corpo.data.vertices:
        i_ = v.index; x, y, z = v.co; ax_ = abs(x)
        if not (1.08 < z < 1.47 and ax_ < 0.16 and y - Y0 < -0.02): continue
        w_ = ss_(0.2, 0.5, -_Ny[i_])*(1 - ss_(0.05, 0.2, _wb[i_]))*(1 - ss_(0.10, 0.145, ax_))*ss_(1.09, 1.14, z)*(1 - ss_(1.36, 1.44, z))
        if w_ > 0: v.co.y = y + w_*(_yf[i_] - y); mud_ = max(mud_, abs(w_*(_yf[i_] - y)))
    print(f'menina: peito liso ({int(_reg.sum())} vértices no ajuste; maior mudança {mud_*100:.1f} cm)')
    corpo.data.update()
# ---------------- orelha: a malha neutra tem orelha baixa e pequena (~5 cm); cânone: topo na sobrancelha, base na base do nariz ----------------
corpo.data.update()
_gn = {g.index: g.name for g in corpo.vertex_groups}
dv = [(_gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '') for v in corpo.data.vertices]   # osso dominante (a roupa recalcula depois)
def verso_orelha(sx):
    vv_ = [v for v in corpo.data.vertices if dv[v.index] == 'cabeca' and sx*v.co.x > 0.06 and sx*v.normal.x < -0.25 and -0.11 < v.co.y < 0.04 and 1.48 < v.co.z < 1.72]
    return vv_
for sx in (1, -1):
    vs_ = verso_orelha(sx)
    if not vs_: continue
    zb = min(v.co.z for v in vs_) - 0.008; zt = max(v.co.z for v in vs_) + 0.004; yc = (min(v.co.y for v in vs_) + max(v.co.y for v in vs_))/2
    for v in corpo.data.vertices:
        if dv[v.index] != 'cabeca' or sx*v.co.x < 0.056: continue
        dy = abs(v.co.y - yc); dz = max(zb - v.co.z, v.co.z - zt, 0.0)
        if dy > 0.04 or dz > 0.018: continue
        w = min(1.0, max(0.0, (0.04 - dy)/0.016))*min(1.0, max(0.0, (0.018 - dz)/0.012))*min(1.0, max(0.0, (sx*v.co.x - 0.056)/0.01))
        w = w*w*(3 - 2*w); nz = zb + (v.co.z - zb)*1.40; ny = yc + (v.co.y - yc)*1.15
        v.co.z += (nz - v.co.z)*w; v.co.y += (ny - v.co.y)*w; v.co.x += sx*0.0015*w
corpo.data.update()
_vo = verso_orelha(1)
ORELHA = (min(v.co.z for v in _vo), max(v.co.z for v in _vo), min(v.co.y for v in _vo), max(v.co.y for v in _vo), max(v.co.x for v in _vo)) if _vo else None
print('orelha (verso) depois do ajuste:', [round(q, 3) for q in ORELHA] if ORELHA else None)
# ---------------- rosto: mandíbula mais larga nos ângulos, queixo à frente e mais quadrado, ponte do nariz marcada ----------------
def jan(z, a, b, borda): return 0.5 - 0.5*math.cos(math.pi*max(0.0, min(1.0, (z - a)/borda, (b - z)/borda)))
for v in (corpo.data.vertices if HOMEM else ()):                                       # mulher e menina: rosto da base (mandíbula fina, queixo redondo)
    if dv[v.index] != 'cabeca': continue
    x, y, z = v.co
    if y < -0.015 and 1.485 < z < 1.60:                                                    # terço inferior do rosto
        atras = max(0.0, min(1.0, (y + 0.14)/0.08))                                         # 0 no queixo → 1 no ângulo da mandíbula
        v.co.x = x*(1 + 0.11*jan(z, 1.485, 1.60, 0.045)*(0.35 + 0.65*atras))
    x, y, z = v.co
    if abs(x) < 0.034 and y < -0.11 and 1.48 < z < 1.545:                                   # queixo: à frente e mais quadrado
        w = jan(z, 1.48, 1.545, 0.025)*(1 - (abs(x)/0.034)**2)
        v.co.y = y - 0.0045*w
        if 0.008 < abs(x): v.co.x = x*(1 + 0.12*w)
    x, y, z = v.co
    if abs(x) < 0.017 and y < -0.12 and 1.588 < z < 1.628:                                  # ponte do nariz um pouco mais marcada
        v.co.y = y - 0.0018*jan(z, 1.588, 1.628, 0.016)*(1 - (abs(x)/0.017)**2)
    x, y, z = v.co
    if abs(x) < 0.021 and y < -0.15 and 1.565 < z < 1.598:                                  # ponta do nariz levemente mais baixa
        v.co.z = z - 0.002*jan(z, 1.565, 1.598, 0.012)*(1 - (abs(x)/0.021)**2)
corpo.data.update()
if MH:
    for v in corpo.data.vertices: v.co = _snap_v[v.index]
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for e in arm.edit_bones: e.head, e.tail = _snap_o[e.name]
    for e in arm.edit_bones: e.roll = 0.0
    bpy.ops.object.mode_set(mode='OBJECT'); corpo.data.update()
    dv = [(_gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '') for v in corpo.data.vertices]
    _vo = verso_orelha(1)
    ORELHA = (min(v.co.z for v in _vo), max(v.co.z for v in _vo), min(v.co.y for v in _vo), max(v.co.y for v in _vo), max(v.co.x for v in _vo))
    _pb = rig.pose.bones; _W = rig.matrix_world
    print('anatomia MH: ajustes da base neutra desfeitos; orelha', [round(q, 3) for q in ORELHA])
_pb = rig.pose.bones; _W = rig.matrix_world
print('MARCOS z: pescoço %.3f cabeça %.3f ombro %.3f cotovelo %.3f pulso %.3f quadril %.3f joelho %.3f tornozelo %.3f | ombro x %.3f' % (
    (_W @ _pb['pescoco'].head).z, (_W @ _pb['cabeca'].head).z, (_W @ _pb['braco.L'].head).z, (_W @ _pb['antebraco.L'].head).z, (_W @ _pb['mao.L'].head).z,
    (_W @ _pb['coxa.L'].head).z, (_W @ _pb['canela.L'].head).z, (_W @ _pb['pe.L'].head).z, (_W @ _pb['braco.L'].head).x))
# ---------------- tênis: dedos arredondados e volume ----------------
bm = bmesh.new(); bm.from_mesh(corpo.data); bm.verts.ensure_lookup_table()

if os.environ.get('DUMP_PELE'):                                                          # conferência: pele antes da roupa (vértices, faces, pesos de braço)
    import json as _jd
    _gb = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
    _jd.dump({'v': [list(v.co) for v in corpo.data.vertices], 'f': [list(p.vertices) for p in corpo.data.polygons],
              'wb': [sum(g.weight for g in v.groups if g.group in _gb) for v in corpo.data.vertices], 'Y0': Y0,
              'dono': [max(((g.weight, corpo.vertex_groups[g.group].name) for g in v.groups), default=(0, ''))[1] for v in corpo.data.vertices],
              'ossos': {b.name: [list(rig.matrix_world @ b.head), list(rig.matrix_world @ b.tail)] for b in rig.pose.bones}}, open(os.environ['DUMP_PELE'], 'w'))
    if os.environ.get('DUMP_SAI'): os._exit(0)
# cortes retos nas bordas da roupa: cinto, barra da manga (horizontal: braços caídos) e gola (inclinada: mais baixa na frente)
ZOM = (rig.matrix_world @ rig.pose.bones['braco.L'].head).z
MANGA_C = float(OPC.get('manga', 0.17))                                                 # comprimento da manga curta a partir do ombro (0,30 = dobrada no cotovelo)
HEM = 0.905                                                                             # barra da camiseta: alto do quadril, por cima do cinto
BARRA_C = 0.52                                                                          # menina: bermuda até acima do joelho (quadro de 1,75 m)
GZ, GY, GX = 1.465, -0.06, 0.078                                                        # gola: altura e recuo do plano inclinado; meia largura dos cortes laterais
if MH:                                                                                  # com o alvo do MakeHuman cada perfil tem as juntas em outra altura: os cortes seguem as juntas (na base neutra: quadril 0,909, joelho 0,467, pescoço 1,477)
    _pbm = rig.pose.bones; _Wb = rig.matrix_world; _nk = _Wb @ _pbm['pescoco'].head
    HEM = (_Wb @ _pbm['coxa.L'].head).z - 0.004; BARRA_C = (_Wb @ _pbm['canela.L'].head).z + 0.053
    GZ = _nk.z - 0.032 + float(OPC.get('gola_dz', 0.0)); GY = _nk.y + float(OPC.get('gola_dy', -0.075))
    _xs = [v.co.x for v in bm.verts if abs(v.co.z - (GZ + 0.02)) < 0.008 and abs(v.co.x) < 0.12 and abs(v.co.y - _nk.y) < 0.03]
    GX = min(0.088, max(0.066, (max(_xs) if _xs else 0.06) + 0.018))                       # (na mulher a medida pegava o trapézio)
    print(f'cortes da roupa pelas juntas: barra {HEM:.3f}, gola z {GZ:.3f} y {GY:+.3f} x ±{GX:.3f}' + (f', bermuda {BARRA_C:.3f}' if CRIANCA else ''))
for co, no in (((0, 0, HEM), (0, 0, 1)),) + (((0, 0, BARRA_C), (0, 0, 1)),)*CRIANCA + ( ((0, 0, ZOM - MANGA_C), (0, 0, 1)), ((0, GY, GZ), (0, -0.35, 1)), ((GX, 0, GZ + 0.005), (1, 0, 0)), ((-GX, 0, GZ + 0.005), (1, 0, 0)), ((0, 0, 0.1), (0, 0, 1)), ((0, 0, 0.025), (0, 0, 1))):
    geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
    if no[0] != 0: geo = [f for f in bm.faces if GZ - 0.065 < f.calc_center_median().z < GZ + 0.065] ; geo = list({e for f in geo for e in f.edges}) + geo + list({v for f in geo for v in f.verts})   # só na gola
    if abs(co[2] - (ZOM - MANGA_C)) < 1e-6:                                                    # barra da manga: só nos braços (no peito o corte deixava lascas)
        dl_ = bm.verts.layers.deform.active; gbr_ = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
        pbv_ = lambda v_: sum(w_ for g_, w_ in v_[dl_].items() if g_ in gbr_)
        geo = [f for f in bm.faces if sum(pbv_(v_) for v_ in f.verts)/len(f.verts) > 0.5]; geo = list({e for f in geo for e in f.edges}) + geo + list({v for f in geo for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geo, plane_co=co, plane_no=Vector(no).normalized())
bm.to_mesh(corpo.data); bm.free(); corpo.data.update()
GOLA = lambda c: (c.z - GZ) - 0.35*(c.y - GY) > 0                            # acima da gola: mais baixa na frente, mais alta atrás

# ---------------- roupa pelo osso dominante de cada face ----------------
def mat(nome, cor, rug=0.8):
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1); b.inputs['Roughness'].default_value = rug; return m
lin = lambda h: tuple(((int(h[i:i + 2], 16)/255 + 0.055)/1.055)**2.4 for i in (0, 2, 4))
CORES_P = {'homem': dict(pele='C68E6A', camisa='3C6E8F', calca='2E3A4F', cabelo='2B1D14', sobrancelha='33241A', elastico='1E1E1E'),
           'mulher': dict(pele='D2A285', camisa='B4553E', calca='3B5675', cabelo='2A1A12', sobrancelha='2E2018', elastico='1E1A18'),     # blusa terracota, jeans médio, cabelo castanho escuro
           'menina': dict(pele='CDA084', camisa='E3B23C', calca='5F86B5', cabelo='6B4426', sobrancelha='5A3C26', elastico='D9576A')}    # camiseta mostarda, bermuda jeans clara, castanho claro
CP = dict(CORES_P['menina' if CRIANCA else PERFIL_P])
MANGA_LONGA = OPC.get('traje') == 'aventureiro'
if MANGA_LONGA: CP.update(camisa='2F4E8C', calca='4F4A38', cabelo='241811', sobrancelha='241811')   # jaqueta azul, calça cargo oliva
if MANGA_LONGA and MULHER: CP.update(calca='34363A')                                       # traje aventureiro feminino: calça cargo grafite
if OPC.get('cabelo'): CP.update(cabelo=OPC['cabelo'], sobrancelha=OPC.get('sobrancelha', OPC['cabelo']))   # cor do cabelo (hex)
if OPC.get('pele'): CP.update(pele=OPC['pele'])                                          # tom de pele próprio (hex), vale também para homens
M = {'pele': mat('pele', lin(CP['pele']), 0.55), 'camisa': mat('camisa', lin(CP['camisa']), 0.9), 'calca': mat('calca', lin(CP['calca']), 0.85),
     'cinto': mat('cinto', lin('3A2A1E'), 0.5), 'tenis': mat('tenis', lin('ECEAE5'), 0.6), 'sola': mat('sola', lin('2A2A2A'), 0.8),
     'olho': mat('olho', lin('F4F2EE'), 0.25), 'iris': mat('iris', lin('3B2A1E'), 0.2), 'cabelo': mat('cabelo', lin(CP['cabelo']), 0.75),
     'meia': mat('meia', lin('3A3D42'), 0.9)}
for m in M.values(): corpo.data.materials.append(m)
BERM_ = float(OPC.get('bermuda', 0)) or None                                              # bermuda de adulto até esta altura (quadro de 1,75 m)
idx = {n: i for i, n in enumerate(M)}; nomes_g = {g.index: g.name for g in corpo.vertex_groups}
def dono(v):
    ws = [(g.weight, nomes_g[g.group]) for g in v.groups]; return max(ws)[1] if ws else ''
dv = [dono(v) for v in corpo.data.vertices]; ZOMBRO = (rig.matrix_world @ rig.pose.bones['braco.L'].head).z
for p in corpo.data.polygons:
    c = p.center; donos = [dv[i] for i in p.vertices]; d = max(set(donos), key=donos.count); base = d.split('.')[0]
    if base in ('cabeca', 'pescoco'): m = 'pele' if (GOLA(c) or base == 'cabeca' or abs(c.x) < GX and GOLA(c)) else 'camisa'
    elif base in ('braco', 'clavicula'): m = 'camisa' if (MANGA_LONGA or c.z > ZOMBRO - MANGA_C) else 'pele'
    elif base == 'antebraco': m = 'camisa' if (MANGA_LONGA or c.z > ZOMBRO - MANGA_C) else 'pele'
    elif base == 'mao': m = 'pele'
    elif base == 'pe' or c.z < 0.105: m = 'meia'
    elif base in ('coxa', 'canela'): m = 'camisa' if (base == 'coxa' and c.z > HEM) else ('pele' if (CRIANCA and c.z < BARRA_C) or (BERM_ and c.z < BERM_) else 'calca')
    else: m = 'camisa' if c.z > HEM else 'calca'
    if m == 'pele' and base in ('peito', 'coluna', 'quadris') : m = 'camisa'
    if m == 'camisa' and GOLA(c) and base in ('peito', 'pescoco', 'clavicula') and abs(c.x) < GX: m = 'pele'   # gola careca: só na largura do pescoço (cortes retos em ±7,8 cm)
    p.material_index = idx[m]
# folga da roupa: calça ~8 mm e camiseta ~5 mm para fora (só vértices inteiramente na peça; barras viram degrau de tecido)
from collections import defaultdict
mat_v = defaultdict(set)
for p in corpo.data.polygons:
    for i in p.vertices: mat_v[i].add(p.material_index)
corpo.data.calc_normals() if hasattr(corpo.data, 'calc_normals') else None
FOLGA = {idx['calca']: 0.008, idx['camisa']: 0.006, idx['cinto']: 0.008}   # cinto = calça (degrau entre folgas serrilha)
# camiseta: o pano passa por cima das concavidades da pele (sulco da coluna, bordas das escápulas, vinco sob o peito) e
# achata os relevos pequenos (mamilos): segue a pele suavizada sem encolher (Taubin) + folga, nunca a menos de 2 mm dela.
# Perto do sovaco (peso de braço) não preenche: o pano não faz membrana entre o braço e o tronco.
so_cam = [v.index for v in corpo.data.vertices if mat_v[v.index] == {idx['camisa']}]; em_cam = set(so_cam)
viz_ = defaultdict(list)
for e in corpo.data.edges: a_, b_ = e.vertices; viz_[a_].append(b_); viz_[b_].append(a_)
Ps_ = [v.co.copy() for v in corpo.data.vertices]
for _ in range(25):
    for fator_ in (0.55, -0.58):
        novo_ = {i: Ps_[i] + (sum((Ps_[j] for j in viz_[i]), Vector())/len(viz_[i]) - Ps_[i])*fator_ for i in so_cam if viz_[i]}
        for i, p_ in novo_.items(): Ps_[i] = p_
gb_ = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao')}
ns_ = [Vector() for _ in Ps_]                                                            # normais da superfície suavizada (Newell)
for p_ in corpo.data.polygons:
    vs_ = p_.vertices; nn_ = Vector()
    for a_ in range(len(vs_)):
        P_, Q_ = Ps_[vs_[a_]], Ps_[vs_[(a_ + 1) % len(vs_)]]; nn_ += Vector(((P_.y - Q_.y)*(P_.z + Q_.z), (P_.z - Q_.z)*(P_.x + Q_.x), (P_.x - Q_.x)*(P_.y + Q_.y)))
    for i in vs_: ns_[i] += nn_
pontes_ = []; nrm_ = [v.normal.copy() for v in corpo.data.vertices]                       # normais da pele antes de mexer
_at0 = corpo.data.attributes.new('pele0', 'FLOAT_VECTOR', 'POINT')                          # pele de verdade sob a roupa (antes da folga): corpo de colisão do pano
for v in corpo.data.vertices: _at0.data[v.index].vector = v.co
for v in corpo.data.vertices:
    ms = mat_v[v.index]
    if len(ms) != 1:
        if ms and all(m_ in FOLGA for m_ in ms): v.co = v.co + nrm_[v.index]*max(FOLGA[m_] for m_ in ms)   # divisa camiseta|calça (barra): sem sulco
        continue
    m0 = next(iter(ms))
    if m0 not in FOLGA: continue
    n_ = nrm_[v.index]; off = FOLGA[m0] + ((max(0.0, 1.0 - v.co.z)*0.06 + 0.003*max(0.0, 1 - abs(v.co.z - 1.07)/0.12)) if m0 == idx['camisa'] else 0.0)   # camiseta cai solta embaixo e reta na cintura
    alvo_ = v.co + n_*off
    if v.index in em_cam and ns_[v.index].length > 1e-12:                                 # o pano segue a pele suavizada (menos perto do sovaco)
        nsv = ns_[v.index].normalized(); nsv = nsv if nsv.dot(n_) > 0 else -nsv
        k_ = 1 - ss_(0.10, 0.45, sum(g.weight for g in v.groups if g.group in gb_))
        alvo_ = alvo_.lerp(Ps_[v.index] + nsv*off, k_)
        d_ = (alvo_ - v.co).dot(n_)
        if d_ < 0.002: alvo_ += n_*(0.002 - d_)                                             # nunca a menos de 2 mm da pele
        elif d_ > off + 0.015: alvo_ -= n_*(d_ - off - 0.015)
        pontes_.append((alvo_ - v.co).dot(n_) - off)
    v.co = alvo_
print('camiseta sobre a pele suavizada: ponte máx %.1f mm, mín %.1f mm' % (max(pontes_)*1000, min(pontes_)*1000))
# barra da calça apoiada no tênis: os últimos 5 cm acompanham em parte o pé (até 35% na barra), como o tecido empurrado pelo cabedal
gid = {g.name: g.index for g in corpo.vertex_groups}
for v in corpo.data.vertices:
    if idx['calca'] not in mat_v[v.index] or v.co.z > 0.15: continue
    w = 0.35*min(1.0, (0.15 - v.co.z)/0.045)
    if w <= 0: continue
    for g in v.groups: g.weight *= (1 - w)
    corpo.vertex_groups[gid['pe.L' if v.co.x > 0 else 'pe.R']].add([v.index], w, 'ADD')
# olhos: globos próprios (branco, íris castanha de ~1,15 cm, pupila), voltados para o alvo do olhar do MakeHuman
Mesc = mat('esclera', lin(OPC.get('cor_esclera', 'EDE8E0')), 0.18); Miri = mat('iris2', lin(OPC.get('cor_iris', '4A2E1C')), 0.22); Mpup = mat('pupila2', lin('0A0A0A'), 0.12)
novos = []; OLHO_C = {}
for ob, l in zip(olhos, 'LR'):
    vw = [ob.matrix_world @ v.co for v in ob.data.vertices]; c = sum(vw, Vector())/len(vw); r = sum((p - c).length for p in vw)/len(vw)
    OLHO_C[l] = (c.copy(), r)
    fr = (J[f'{l.lower()}-eye-target'] - J[f'{l.lower()}-eye']).normalized()
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=int(OPC.get('olho_aneis', 28)), radius=r)
    q = Vector((0, 0, 1)).rotation_difference(fr); bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=q.to_matrix()); bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    me2 = bpy.data.meshes.new(f'olho2.{l}'); bm.to_mesh(me2); bm.free(); o2 = bpy.data.objects.new(f'olho2.{l}', me2); cena.collection.objects.link(o2)
    for m_ in (Mesc, Miri, Mpup): me2.materials.append(m_)
    for p in me2.polygons:
        a = math.degrees((p.center - c).angle(fr)); p.material_index = 2 if a < float(OPC.get('pupila_ang', 8)) else (1 if a < float(OPC.get('iris_ang', 27)) else 0); p.use_smooth = True   # íris e pupila ajustáveis (graus sobre o globo)
    o2.parent = rig; o2.parent_type = 'BONE'; o2.parent_bone = 'cabeca'
    o2.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
    novos.append(o2)
olho_z = sum(((ob.matrix_world @ v.co).z for ob in olhos for v in ob.data.vertices))/sum(len(ob.data.vertices) for ob in olhos)
for ob in olhos: bpy.data.objects.remove(ob, do_unlink=True)
olhos = novos
# cabelo curto: casca em degradê (alto no topo, curto nas laterais) + textura de fios (cor e relevo) + mechas
import numpy as np, random
random.seed(7)
def img_fios(nome, W=512, H=512):                                     # fios correm em V (de cima para baixo / da frente para trás)
    rng = np.random.default_rng(11); u = np.arange(W)[None, :]; v = np.arange(H)[:, None]
    alt = np.zeros((H, W))
    for k in range(260):                                               # fios: senoides finas com fase e largura aleatórias
        f = rng.uniform(0.25, 1.4); fase = rng.uniform(0, 2*np.pi); lar = rng.uniform(0.6, 1.8)
        x0 = rng.uniform(0, W); curv = rng.uniform(-8, 8)
        d = np.abs(((u - x0 - curv*np.sin(v/H*np.pi*f + fase)) + W/2) % W - W/2)
        alt += np.exp(-(d/lar)**2)*rng.uniform(0.4, 1.0)
    alt = (alt - alt.min())/(alt.max() - alt.min() + 1e-9)
    base = np.array([0.20, 0.13, 0.085]); cor = base[None, None, :]*(0.62 + 0.55*alt[..., None])      # fios mais claros sobre fundo escuro
    gy, gx = np.gradient(alt*2.2); nrm = np.dstack([-gx, -gy, np.ones_like(alt)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    for arq, dados, lin in ((nome + '_cor', cor, False), (nome + '_nrm', nrm*0.5 + 0.5, True)):
        im = bpy.data.images.new(arq, W, H, alpha=False); px = np.dstack([dados, np.ones((H, W))]).astype(np.float32)
        im.pixels.foreach_set(px.ravel()); im.pack()
        if lin: im.colorspace_settings.name = 'Non-Color'
    return bpy.data.images[nome + '_cor'], bpy.data.images[nome + '_nrm']
im_cor, im_nrm = img_fios('cabelo')
mc = M['cabelo']; nt = mc.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.55
tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = im_cor; nt.links.new(tc.outputs['Color'], bs.inputs['Base Color'])
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = im_nrm; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.9
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
mc.use_backface_culling = False
# casca: faces do couro cabeludo acima da linha do cabelo, espessura em degradê e zero na borda
# orelha medida na malha: vértices da cabeça mais afastados do centro, na lateral
# espaço de referência do rosto: com o alvo do MakeHuman a cabeça muda de forma; a linha do cabelo (alturas absolutas) e as
# regiões que o motor pinta (lábios, cílios, sobrancelhas, barba) foram ajustadas na cabeça antiga. Cada vértice tem a
# posição que tinha nela (assets/pessoa/ref-rosto-<perfil>.json.gz, por número do OBJ); Rf leva um ponto da cabeça nova
# para a antiga por uma transformação afim ajustada nesses pares.
Rf = lambda co: co; AZZ = 1.0; REF_V = None; ORELHA_R = ORELHA
if MH:
    import json as _jr
    _rf = _jr.load(gzip.open(os.path.join(os.path.dirname(_alvo_arq), '..', 'ref-rosto-' + ('menina' if CRIANCA else PERFIL_P) + '.json.gz'), 'rt'))
    REF_V = {int(k): Vector(c_) for k, c_ in _rf['v'].items()}; ORELHA_R = tuple(_rf['ORELHA'])
    _vid = corpo.data.attributes['vid'].data
    _par = [(v.co, REF_V[_vid[v.index].value]) for v in corpo.data.vertices if _vid[v.index].value in REF_V and REF_V[_vid[v.index].value].z > 1.52 and dv[v.index] == 'cabeca']
    _A = np.array([[*a_, 1.0] for a_, _ in _par]) if False else None
    import numpy as _np
    _X = _np.array([[a_.x, a_.y, a_.z, 1.0] for a_, _ in _par]); _Y = _np.array([[b_.x, b_.y, b_.z] for _, b_ in _par])
    _M, _res, _rk, _sv = _np.linalg.lstsq(_X, _Y, rcond=None); _M = _M.T                    # 3×4
    Rf = lambda co: Vector((_M[0][0]*co.x + _M[0][1]*co.y + _M[0][2]*co.z + _M[0][3], _M[1][0]*co.x + _M[1][1]*co.y + _M[1][2]*co.z + _M[1][3], _M[2][0]*co.x + _M[2][1]*co.y + _M[2][2]*co.z + _M[2][3]))
    AZZ = float(_M[2][2])
    print('rosto: referência afim em %d vértices, erro médio %.1f mm, escala z %.3f' % (len(_par), 1000*float(_np.mean(_np.linalg.norm(_X @ _M.T - _Y, axis=1))), AZZ))
cab_v = [Rf(v.co) for v in corpo.data.vertices if dv[v.index] == 'cabeca' and v.co.x > 0]
EZ0, EZ1, EY0, EY1, xo = ORELHA_R[0] - 0.008, ORELHA_R[1] + 0.012, ORELHA_R[2] - 0.028, ORELHA_R[3] + 0.006, ORELHA_R[4]   # orelha a partir do verso: aba ~1,2 cm acima, trago ~2,8 cm à frente (a caixa lateral pegava o crânio e errava ~5 cm)
print(f'orelha: z {EZ0:.3f}–{EZ1:.3f}, y {EY0:.3f}–{EY1:.3f}')
YC = (min(c.y for c in cab_v) + max(c.y for c in cab_v))/2                            # centro da cabeça (frente-trás)
ang = lambda x, y: math.degrees(math.atan2(abs(x), -(y - YC)))                          # 0° = frente, 180° = nuca
AF, AB = ang(xo, EY0), ang(xo, EY1)                                                   # frente e trás da orelha
CURVA = sorted([(0, 1.690), (22, 1.697), (AF - 24, 1.678), (AF - 12, EZ1 + 0.010), (AF - 7.5, (EZ0 + EZ1)/2 + 0.004), (AF - 1.2, (EZ0 + EZ1)/2),   # testa, entradas, têmpora coberta, costeleta até o meio da orelha
                (AF + 1.2, EZ1 + 0.002), ((AF + AB)/2, EZ1 + 0.004), (AB, EZ1 + 0.001), (AB + 9, EZ1 - 0.030), (AB + 18, 1.600),              # arco colado à orelha (~4 mm)
                (150, 1.576), (180, 1.566)])                                                                           # atrás da orelha → nuca
if not HOMEM:                                                                          # cabelo preso: sem costeleta, a linha passa acima da orelha
    _hl = 0.015 if (MH and OPC.get('cartoes', '1') != '0') else 0.0                       # com os cartões: testa 1 cm mais baixa e têmporas arredondadas (linha de mulher, sem as entradas)
    CURVA = sorted([(0, 1.688 - _hl), (22, 1.693 - _hl*1.1), (AF - 34, 1.682 - _hl*1.3) if _hl else (AF - 24, 1.679), (AF - 22, 1.668 - _hl) if _hl else (AF - 23.9, 1.679), (AF - 12, EZ1 + 0.010), (AF - 5, EZ1 + 0.002), (AF - 1.2, EZ1 - 0.002),
                    (AF + 1.2, EZ1 + 0.002), ((AF + AB)/2, EZ1 + 0.004), (AB, EZ1 + 0.001), (AB + 9, EZ1 - 0.030), (AB + 18, 1.598),
                    (150, 1.572), (180, 1.562)])
print('linha do cabelo (ângulo°, altura):', [(round(a, 0), round(z, 3)) for a, z in CURVA])
def linha_cabelo(x, y):
    a = ang(x, y)
    for (a0, z0), (a1, z1) in zip(CURVA, CURVA[1:]):
        if a <= a1: t = (a - a0)/max(1e-6, a1 - a0); t = t*t*(3 - 2*t); return z0 + (z1 - z0)*t
    return CURVA[-1][1]
acima = lambda co: (lambda r_: r_.z - linha_cabelo(r_.x, r_.y))(Rf(co))                 # no espaço de referência
bm = bmesh.new(); bm.from_mesh(corpo.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
eh_orelha = lambda c: abs(c.x) > xo - 0.018 and EZ0 - 0.005 < c.z < EZ1 + 0.004 and EY0 - 0.004 < c.y < EY1 + 0.004
fc = [f for f in bm.faces if all(dv[v.index].split('.')[0] == 'cabeca' for v in f.verts) and max(acima(v.co) for v in f.verts) > -0.004]   # a linha já contorna a orelha
nb = bmesh.new(); mp = {}
for f in fc: nb.faces.new([mp.setdefault(v.index, nb.verts.new(v.co.copy())) for v in f.verts])
bm.free()
bmesh.ops.subdivide_edges(nb, edges=nb.edges[:], cuts=3 if (MH and OPC.get('cartoes', '1') != '0') else 4, use_grid_fill=True)                 # faces pequenas: a borda curva sai lisa
bmesh.ops.delete(nb, geom=[f for f in nb.faces if acima(f.calc_center_median()) < 0.0], context='FACES')
bmesh.ops.delete(nb, geom=[v for v in nb.verts if not v.link_faces], context='VERTS')
for v in nb.verts:                                                                    # borda exatamente sobre a linha do cabelo (sem escadinha)
    if v.is_boundary:
        dz = -acima(v.co)/AZZ
        if abs(dz) < 0.012: v.co.z += dz
nb.normal_update(); ctop = max(v.co.z for v in nb.verts); cc = Vector((0, 0.0, ctop - 0.10))
for v in nb.verts:
    borda = max(0.0, min(1.0, acima(v.co)/0.02))                                      # 0 na linha do cabelo → 1 a 2 cm dela
    topo = max(0.0, min(1.0, (v.co.z - (ctop - 0.085))/0.06))
    esp = ((0.0030 + 0.0150*topo) if HOMEM else (0.0024 + 0.0055*topo))*borda**0.8 + 0.0008   # preso: rente à cabeça
    v.co += v.normal*esp
uvl = nb.loops.layers.uv.new('UV')
for f in nb.faces:
    for lp in f.loops:
        d = lp.vert.co - cc; lp[uvl].uv = (math.atan2(d.x, -d.y)/(2*math.pi) + 0.5, (lp.vert.co.z - 1.52)/0.24)
    us = [lp[uvl].uv.x for lp in f.loops]
    if max(us) - min(us) > 0.5:                                                         # face na emenda da nuca: sem isso a textura se espreme numa faixa
        for lp in f.loops:
            if lp[uvl].uv.x < 0.5: lp[uvl].uv = (lp[uvl].uv.x + 1.0, lp[uvl].uv.y)
# mechas: tiras afiladas penteadas para trás e para baixo, mais longas no topo
casca_f = [f for f in nb.faces if acima(f.calc_center_median()) > 0.012]
areas = [f.calc_area() for f in casca_f]; tot = sum(areas)
coloc = 0
MECHAS = 0                                                                     # mechas em tiras viravam lascas na tela: o volume vem das camadas de fios do motor
for k in range(3000 if MECHAS else 0):
    if coloc >= MECHAS: break
    r = random.random()*tot; acc = 0
    for f, a in zip(casca_f, areas):
        acc += a
        if acc >= r: break
    p = f.calc_center_median(); n = f.normal.copy()
    topo = max(0.0, min(1.0, (p.z - (ctop - 0.085))/0.06))
    if topo < 0.5 or acima(p) < 0.03: continue                                   # mechas só no alto, longe da borda (na borda arrepiam o contorno)
    coloc += 1
    fluxo = Vector((0.0, 1.0, -0.35 - 0.9*(1 - topo)))                  # para trás no topo; para baixo nas laterais
    fluxo += Vector((random.uniform(-0.35, 0.35), 0, 0)); d = (fluxo - n*fluxo.dot(n)).normalized(); lado = n.cross(d).normalized()
    L = (0.03 + 0.03*topo)*random.uniform(0.8, 1.15); w = random.uniform(0.005, 0.008)
    pts = []
    for i in range(4):
        t = i/3; s_ = L*t; c = p + d*s_ + n*(0.0010 + 0.0010*math.sin(math.pi*t) - s_*s_/(2*0.092))   # acompanha a curvatura do crânio (deitada)
        pts.append((c + lado*w*(1 - t)*0.5, c - lado*w*(1 - t)*0.5, t))
    vv = [(nb.verts.new(a), nb.verts.new(b), t) for a, b, t in pts]
    uu = random.random()
    for (a0, b0, t0), (a1, b1, t1) in zip(vv, vv[1:]):
        fa = nb.faces.new([a0, b0, b1, a1])
        for lp, (u0, v0) in zip(fa.loops, ((uu, t0), (uu + 0.02, t0), (uu + 0.02, t1), (uu, t1))): lp[uvl].uv = (u0, v0)
cm = bpy.data.meshes.new('cabelo'); nb.to_mesh(cm); nb.free(); cab = bpy.data.objects.new('cabelo', cm); cena.collection.objects.link(cab)
cab.data.materials.append(M['cabelo'])
for p in cm.polygons: p.use_smooth = True
if MECHAS:                                                                                         # só dá corpo às tiras (vistas dos dois lados)
    sol = cab.modifiers.new('esp', 'SOLIDIFY'); sol.thickness = 0.002; sol.offset = -1
    bpy.context.view_layer.objects.active = cab; bpy.ops.object.modifier_apply(modifier='esp')
cab.parent = rig; cab.parent_type = 'BONE'; cab.parent_bone = 'cabeca'
cab.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
# rabo de cavalo (mulher: baixo, na nuca; menina: alto, atrás do topo): tubo afilado com a textura de fios ao longo do
# comprimento, aberto nas pontas (a ponta desfia com as camadas de fios do motor), por fora do pescoço e das costas, preso ao
# osso da cabeça; elástico no começo. Cabelo da casca rente (puxado para trás).
RABO = None
if not HOMEM:
    import bmesh as _bm
    zt_, L_ = (1.605, 0.25) if MULHER else (1.690, 0.21)
    _ALTO = MULHER and OPC.get('rabo') == 'alto'                                          # rabo de cavalo alto e longo (rabo=alto)
    if _ALTO: zt_, L_ = 1.700, 0.40
    RAIO = [(0.0, 0.009), (0.06, 0.017), (0.25, 0.021), (0.55, 0.018), (0.80, 0.012), (0.93, 0.007), (1.0, 0.004)] if MULHER else \
           [(0.0, 0.008), (0.06, 0.015), (0.25, 0.018), (0.55, 0.015), (0.80, 0.010), (0.93, 0.006), (1.0, 0.0035)]
    if _ALTO: RAIO = [(t, r*1.9) for t, r in RAIO]                                        # mais volume
    raio_ = lambda t: next(r0 + (r1 - r0)*(t - t0)/(t1 - t0) for (t0, r0), (t1, r1) in zip(RAIO, RAIO[1:]) if t <= t1 + 1e-9)
    cvs = [cab.matrix_world @ v.co for v in cab.data.vertices] if cab.parent is None else [v.co.copy() for v in cm.vertices]
    base_ = max((c for c in cvs if abs(c.x) < 0.012 and abs(c.z - zt_) < 0.012), key=lambda c: c.y)
    costas = [v.co for v in corpo.data.vertices if abs(v.co.x) < 0.03]
    def costas_y(z):                                                                     # parte de trás do corpo nessa altura
        ys = [c.y for c in costas if abs(c.z - z) < 0.012]; return max(ys) if ys else -1.0
    # eixo: sai do couro cabeludo pela normal (menina: para trás e para cima, rabo alto) e a gravidade o vira para baixo em
    # ~2,5 cm; depois desce encostado (casca de cabelo + raio + 1,5 mm) na nuca e nas costas sem entrar nelas
    NV, NU = 34, 14; n0 = Vector((0.0, 1.0, (0.35 if _ALTO else -0.10) if MULHER else 0.25)).normalized(); baixo_ = Vector((0.0, 0.03, -1.0)).normalized()
    eixo_ = [base_ + n0*0.002]; ds_ = L_/NV
    for i in range(1, NV + 1):
        g_ = ssm(0.0, 0.05 if _ALTO else 0.025, i*ds_); d_ = (n0*(1 - g_) + baixo_*g_).normalized(); p_ = eixo_[-1] + d_*ds_
        p_.y = max(p_.y, costas_y(p_.z) + 0.0065 + 0.85*raio_(i/NV) + 0.0015)
        eixo_.append(p_)
    for _ in range(3): eixo_ = [eixo_[0]] + [(eixo_[k - 1] + 2*eixo_[k] + eixo_[k + 1])/4 for k in range(1, NV)] + [eixo_[-1]]
    bmr = _bm.new(); uvr = bmr.loops.layers.uv.new('UV'); aneis = []
    for i, c_ in enumerate(eixo_):
        t = i/NV; tg = (eixo_[min(NV, i + 1)] - eixo_[max(0, i - 1)]).normalized(); lx = Vector((1, 0, 0)); ly = tg.cross(lx).normalized(); r_ = raio_(t)
        aneis.append([bmr.verts.new(c_ + lx*(r_*1.10*math.cos(2*math.pi*j/NU)) + ly*(r_*0.85*math.sin(2*math.pi*j/NU))) for j in range(NU)])
    for i in range(NV):
        for j in range(NU):
            f_ = bmr.faces.new([aneis[i][j], aneis[i][(j + 1) % NU], aneis[i + 1][(j + 1) % NU], aneis[i + 1][j]])
            for lp, (uu, vv_) in zip(f_.loops, ((j/NU, i/NV), ((j + 1)/NU, i/NV), ((j + 1)/NU, (i + 1)/NV), (j/NU, (i + 1)/NV))):
                lp[uvr].uv = (uu*2.0, 0.3 + vv_*1.2)
    _bm.ops.recalc_face_normals(bmr, faces=bmr.faces[:])
    me_r = bpy.data.meshes.new('cabelo_rabo'); bmr.to_mesh(me_r); bmr.free(); RABO = bpy.data.objects.new('cabelo_rabo', me_r); cena.collection.objects.link(RABO)
    me_r.materials.append(M['cabelo'])
    for p_ in me_r.polygons: p_.use_smooth = True
    me_r.update()
    if sum(p_.normal.dot(p_.center - min(eixo_, key=lambda e_: (e_ - p_.center).length)) for p_ in me_r.polygons) < 0: me_r.flip_normals()   # normais para fora
    # elástico no começo
    tg0 = (eixo_[2] - eixo_[0]).normalized(); c0 = eixo_[1]
    me_e = bpy.data.meshes.new('elastico'); bme = _bm.new()
    lx = Vector((1, 0, 0)); ly = tg0.cross(lx).normalized(); R_e = raio_(1/NV)*1.05 + 0.0025; anel_e = []
    for j in range(16):
        a_ = 2*math.pi*j/16; cj = c0 + (lx*math.cos(a_)*1.10 + ly*math.sin(a_)*0.85)*R_e; rj = (lx*math.cos(a_) + ly*math.sin(a_)).normalized()
        anel_e.append([bme.verts.new(cj + rj*0.0032*math.cos(2*math.pi*k/6) + tg0*0.0032*math.sin(2*math.pi*k/6)) for k in range(6)])
    for j in range(16):
        for k in range(6): bme.faces.new([anel_e[j][k], anel_e[(j + 1) % 16][k], anel_e[(j + 1) % 16][(k + 1) % 6], anel_e[j][(k + 1) % 6]])
    _bm.ops.recalc_face_normals(bme, faces=bme.faces[:]); bme.to_mesh(me_e); bme.free()
    ELAST = bpy.data.objects.new('elastico', me_e); cena.collection.objects.link(ELAST); me_e.materials.append(mat('elastico', lin(CP['elastico']), 0.6))
    for p_ in me_e.polygons: p_.use_smooth = True
    for ob_ in (RABO, ELAST):
        ob_.parent = rig; ob_.parent_type = 'BONE'; ob_.parent_bone = 'cabeca'
        ob_.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
    print(f'rabo de cavalo: começo z={base_.z:.3f} y={base_.y:+.3f}, ponta z={eixo_[-1].z:.3f} y={eixo_[-1].y:+.3f}')
# ---------------- cabelo em cartões de fios (cabelo_cartoes.py); cartoes=0 volta só à casca ----------------
CARTOES = None
if OPC.get('cartoes', '1') != '0':
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cabelo_cartoes.py')).read())
# tênis casual de cano baixo: solado de borracha, entressola branca com degrau sobre o solado, cabedal de couro com
# biqueira, língua, cadarço em barras, ilhoses e reforço do calcanhar. Contorno medido no pé; seções do calcanhar (t=0) à ponta (t=1).
Mtn = {'cab': mat('tenis_cabedal', lin('ECEAE5'), 0.5), 'ent': mat('tenis_entressola', lin('EEEADF'), 0.7), 'sol': mat('tenis_solado', lin('2F2C29'), 0.9),
       'cad': mat('tenis_cadarco', lin('E4E1DA'), 0.85), 'lin': mat('tenis_lingua', lin('D9D7D2'), 0.8), 'det': mat('tenis_detalhe', lin('2F4767'), 0.55)}
LARG = [(0.00, 0.62), (0.05, 0.80), (0.14, 0.88), (0.30, 0.86), (0.45, 0.88), (0.58, 0.98), (0.72, 1.00), (0.84, 0.94), (0.93, 0.76), (0.98, 0.50), (1.00, 0.22)]
TOPO = [(0.00, 0.084), (0.06, 0.088), (0.16, 0.094), (0.28, 0.100), (0.40, 0.094), (0.52, 0.078), (0.64, 0.062), (0.76, 0.052), (0.88, 0.043), (0.96, 0.035), (1.00, 0.027)]   # cobre o peito do pé
MEIO = [(0.00, 0.031), (0.30, 0.027), (0.60, 0.022), (0.85, 0.020), (0.96, 0.022), (1.00, 0.024)]   # topo da entressola (sobe na ponta)
def interp(tab, t):
    for (a, va), (b, vb) in zip(tab, tab[1:]):
        if t <= b: u = (t - a)/max(1e-6, b - a); u = u*u*(3 - 2*u); return va + (vb - va)*u
    return tab[-1][1]
def fundo(t): return 0.015*max(0.0, (t - 0.80)/0.20)**1.7 + 0.004*max(0.0, (0.05 - t)/0.05)          # ponta levantada; calcanhar chanfrado
NT = 26; TS = [0.5 - 0.5*math.cos(math.pi*k/(NT - 1)) for k in range(NT)]                                  # mais seções nas pontas
def loft(nome, mats, secao, NR=28, sub=2):
    bm = bmesh.new(); aneis = []
    for t in TS: aneis.append([bm.verts.new(p) for p in secao(t, NR)])
    uvl = bm.loops.layers.uv.new('UVMap')
    for j_, (a0, a1) in enumerate(zip(aneis, aneis[1:])):
        for k in range(NR):
            f_ = bm.faces.new([a0[k], a0[(k + 1) % NR], a1[(k + 1) % NR], a1[k]])
            for lp, (u_, v_) in zip(f_.loops, ((TS[j_], k/NR), (TS[j_], (k + 1)/NR), (TS[j_ + 1], (k + 1)/NR), (TS[j_ + 1], k/NR))): lp[uvl].uv = (u_, v_)
    for f_ in (bm.faces.new(list(reversed(aneis[0]))), bm.faces.new(aneis[-1])):
        for lp in f_.loops: lp[uvl].uv = (0.0 if f_.verts[0] in aneis[0] else 1.0, 0.75)
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(nome, me); cena.collection.objects.link(ob)
    if sub: sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = sub; bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='sub')
    for m_ in mats: me.materials.append(m_)
    for p_ in me.polygons: p_.use_smooth = True
    return ob
def caixa(c, eixo_x, eixo_y, eixo_z, sx, sy, sz):                                                   # caixa orientada (cadarço, reforços)
    bm = bmesh.new(); vs_ = []
    for dz in (-1, 1):
        for dy in (-1, 1):
            for dx in (-1, 1): vs_.append(bm.verts.new(c + eixo_x*dx*sx + eixo_y*dy*sy + eixo_z*dz*sz))
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs_[i] for i in f])
    return bm
for l in 'LR':
    pb = rig.pose.bones[f'pe.{l}']; H = rig.matrix_world @ pb.head; Tt = rig.matrix_world @ pb.tail
    dv_ = Vector((Tt.x - H.x, Tt.y - H.y, 0)).normalized(); lat = Vector((-dv_.y, dv_.x, 0)); up = Vector((0, 0, 1))
    pts = [corpo.matrix_world @ v.co for v in corpo.data.vertices if v.co.z < 0.10 and (v.co.x > 0) == (l == 'L')]
    ss = [(p - H).dot(dv_) for p in pts]; ls_ = [(p - H).dot(lat) for p in pts]
    s0, s1 = min(ss) - 0.014, max(ss) + 0.018; lc = (min(ls_) + max(ls_))/2; hwm = (max(ls_) - min(ls_))/2 + 0.007
    def C(t): c = H + dv_*(s0 + (s1 - s0)*t) + lat*lc; c.z = 0.0; return c
    def sec_rr(z0, z1, extra, raio):                                                                  # seção retangular de cantos redondos (solado/entressola)
        def f(t, NR):
            c = C(t); hw = hwm*interp(LARG, t) + extra; zb = fundo(t) + z0(t); zt = fundo(t)*0.35 + z1(t); out = []
            for k in range(NR):
                a = 2*math.pi*k/NR; ca, sa = math.cos(a), math.sin(a)
                xl = hw*math.copysign(abs(ca)**0.30, ca); zz = (zb + zt)/2 + (zt - zb)/2*math.copysign(abs(sa)**0.30, sa)
                out.append(c + lat*xl + Vector((0, 0, zz)))
            return out
        return f
    def sec_cab(t, NR):                                                                               # cabeçal: meia superelipse por cima da entressola
        c = C(t); hw = hwm*interp(LARG, t)*0.975; zb = fundo(t)*0.35 + interp(MEIO, t) - 0.006; zt = fundo(t)*0.35 + interp(TOPO, t); out = []
        for k in range(NR):
            a = 2*math.pi*k/NR; ca, sa = math.cos(a), math.sin(a)
            xl = hw*math.copysign(abs(ca)**0.55, ca)
            zz = zb + (zt - zb)*(math.copysign(abs(sa)**0.75, sa)*0.5 + 0.5) if sa > -0.2 else zb
            if sa > 0: xl *= 1 - 0.18*sa**3                                                             # ombros arredondados no peito do pé
            out.append(c + lat*xl + Vector((0, 0, zz)))
        return out
    sol = loft(f'tenis_sol.{l}', [Mtn['sol']], sec_rr(lambda t: 0.0, lambda t: 0.009, 0.0035, 0.004), sub=0)   # solado e entressola sem subdivisão (cada um tinha 3 mil vértices: peso na página, sem ganho à vista)
    ent = loft(f'tenis_ent.{l}', [Mtn['ent']], sec_rr(lambda t: 0.006, lambda t: interp(MEIO, t), 0.0025, 0.004), sub=0)
    cab = loft(f'tenis_cab.{l}', [Mtn['cab'], Mtn['det']], sec_cab, NR=32, sub=1)
    for p_ in cab.data.polygons:                                                                       # reforço do calcanhar em cor
        c = p_.center; t = ((c - H).dot(dv_) - s0)/(s1 - s0)
        if t < 0.07 and c.z > fundo(t)*0.35 + interp(MEIO, t) + 0.012: p_.material_index = 1
    # língua, cadarço (6 barras) e ilhoses sobre o peito do pé
    bm = bmesh.new(); me_l = bpy.data.meshes.new(f'tenis_lac.{l}')
    def topo_em(t): return fundo(t)*0.35 + interp(TOPO, t)
    for k in range(6):
        t = 0.40 + 0.048*k; c = C(t); dz = (topo_em(t + 0.01) - topo_em(t - 0.01))/(0.02*(s1 - s0)); fw = (dv_ + up*dz).normalized(); nz = up - fw*up.dot(fw); nz.normalize()
        hw = hwm*interp(LARG, t)*(0.30 - 0.04*k/5)
        b2 = caixa(c + Vector((0, 0, topo_em(t) + 0.0018)), lat, fw, nz, hw, 0.0034, 0.0014); tmp = bpy.data.meshes.new('t'); b2.to_mesh(tmp); b2.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    me_l.materials.append(Mtn['cad']); bm.to_mesh(me_l); bm.free(); lac = bpy.data.objects.new(f'tenis_lac.{l}', me_l); cena.collection.objects.link(lac)
    bm = bmesh.new()
    for i_ in range(13):                                                                               # língua: tira curva por baixo do cadarço
        t = 0.37 + 0.27*i_/12; c = C(t); hw = hwm*interp(LARG, t)*0.24; z = topo_em(t) + 0.0006
        bm.verts.new(c - lat*hw + Vector((0, 0, z - 0.002))); bm.verts.new(c + lat*hw + Vector((0, 0, z - 0.002)))
    bm.verts.ensure_lookup_table()
    for i_ in range(12): bm.faces.new([bm.verts[2*i_], bm.verts[2*i_ + 1], bm.verts[2*i_ + 3], bm.verts[2*i_ + 2]])
    me_g = bpy.data.meshes.new(f'tenis_lin.{l}'); bm.to_mesh(me_g); bm.free(); me_g.materials.append(Mtn['lin'])
    lin_ = bpy.data.objects.new(f'tenis_lin.{l}', me_g); cena.collection.objects.link(lin_)
    so = lin_.modifiers.new('esp', 'SOLIDIFY'); so.thickness = 0.003; bpy.context.view_layer.objects.active = lin_; bpy.ops.object.modifier_apply(modifier='esp')
    partes = [sol, ent, cab, lac, lin_]
    bpy.ops.object.select_all(action='DESELECT')
    for o_ in partes: o_.select_set(True)
    bpy.context.view_layer.objects.active = cab; bpy.ops.object.join(); t_ = cab; t_.name = f'tenis.{l}'; t_.data.name = f'tenis.{l}'
    for p_ in t_.data.polygons: p_.use_smooth = True
    # preso ao pé e aos dedos, dobrando na linha da articulação dos dedos (faixa de 3 cm, como o vinco do tênis)
    gp_ = t_.vertex_groups.new(name=f'pe.{l}'); gd_ = t_.vertex_groups.new(name=f'dedos.{l}')
    for v_ in t_.data.vertices:
        w_ = (t_.matrix_world @ v_.co - Tt).dot(dv_); w_ = max(0.0, min(1.0, (w_ + 0.015)/0.03)); w_ = w_*w_*(3 - 2*w_)
        if w_ < 1: gp_.add([v_.index], 1 - w_, 'REPLACE')
        if w_ > 0: gd_.add([v_.index], w_, 'REPLACE')
    t_.parent = rig; t_.matrix_parent_inverse = rig.matrix_world.inverted()
    am_ = t_.modifiers.new('esqueleto', 'ARMATURE'); am_.object = rig
# pé dentro do tênis: some a malha do pé abaixo da gola (o solado do pé, rente ao do tênis, aparecia por baixo dele e o tornozelo
# furava o cabedal); fica só a meia acima da gola, que a barra da calça cobre
bm = bmesh.new(); bm.from_mesh(corpo.data); bm.verts.ensure_lookup_table(); tira = []
for l in 'LR':
    tv = [bpy.data.objects[f'tenis.{l}'].matrix_world @ v.co for v in bpy.data.objects[f'tenis.{l}'].data.vertices]
    y0_, y1_ = min(v.y for v in tv), max(v.y for v in tv); NB = 24; topo_ = []
    for k in range(NB + 1):
        yk = y0_ + (y1_ - y0_)*k/NB; fat = [v for v in tv if abs(v.y - yk) < (y1_ - y0_)/NB]
        topo_.append((max(v.z for v in fat), min(v.x for v in fat), max(v.x for v in fat)) if fat else (0.0, 0.0, 0.0))
    def dentro(c, topo_=topo_, y0_=y0_, y1_=y1_, NB=NB):
        if not (y0_ < c.y < y1_): return False
        z_, xa, xb = topo_[int(round((c.y - y0_)/(y1_ - y0_)*NB))]
        return c.z < z_ - 0.006 and xa + 0.002 < c.x < xb - 0.002
    tira += [f for f in bm.faces if all(dentro(v.co) for v in f.verts)]
bmesh.ops.delete(bm, geom=list(set(tira)), context='FACES'); bm.to_mesh(corpo.data); bm.free(); corpo.data.update()
print(f'pé dentro do tênis: {len(set(tira))} faces removidas')
# sobrancelhas: forma de sobrancelha masculina sobre o rebordo da órbita (cabeça grossa ~9 mm junto ao nariz, arco baixo no
# terço de fora, cauda fina passando o canto do olho). O motor pinta a sobrancelha na pele (pelos desenhados) e esconde esta
# faixa; ela fica para visualizadores sem o motor. Mesma curva do motor (pelePessoa): s 0→1 de |x| 1,25 a 5,95 cm.
Msob = mat('sobrancelha', lin(CP['sobrancelha']), 0.85)
def sob_forma(s):
    yb = olho_z + 0.0196 + 0.0036*math.sin(math.pi/2*min(s/0.68, 1.0)) - 0.0042*ss_(0.68, 1.0, s)
    return yb, 0.0092 - 0.0016*ss_(0.15, 0.6, s) - 0.0054*ss_(0.55, 1.0, s)
_bvhc = BVHTree.FromPolygons([v.co.copy() for v in corpo.data.vertices], [p.vertices[:] for p in corpo.data.polygons])
def na_pele(x, z):
    h_ = _bvhc.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)), 0.45)
    return (h_[0] + h_[1].normalized()*0.0008) if h_[0] is not None else None
bm = bmesh.new()
for sx in (1, -1):
    fila = []
    for k in range(17):
        s = k/16; u = 0.0125 + 0.047*s; yb, th = sob_forma(s); pb_, pt_ = na_pele(sx*u, yb), na_pele(sx*u, yb + th)
        if pb_ and pt_: fila.append((bm.verts.new(pt_), bm.verts.new(pb_)))
    for (a0, b0), (a1, b1) in zip(fila, fila[1:]): bm.faces.new([a0, b0, b1, a1] if sx < 0 else [a0, a1, b1, b0])
bm.normal_update()
for f in bm.faces:
    if f.normal.y > 0: f.normal_flip()                                                     # de frente para fora (−Y)
sm = bpy.data.meshes.new('sobrancelhas'); bm.to_mesh(sm); bm.free(); sob = bpy.data.objects.new('sobrancelhas', sm); cena.collection.objects.link(sob)
sm.materials.append(Msob); Msob.use_backface_culling = False
for p in sm.polygons: p.use_smooth = True
sob.parent = rig; sob.parent_type = 'BONE'; sob.parent_bone = 'cabeca'
sob.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
# ---------------- rosto de criança e de mulher (antes das formas de piscar, que leem a pálpebra final) ----------------
# Menina: a cabeça maior (abaixo) não basta — o rosto de adulto encolhido parece adulto pequeno. Criança: crânio maior que o
# rosto (testa alta: +7% na altura acima das sobrancelhas, +3% em volta), olhos maiores (+6% com pálpebras e órbita), nariz
# menor e curto (−18% em volta da base), bochechas cheias (+3 mm) e rosto de baixo curto e redondo (queixo sobe até 6 mm,
# mandíbula 5% mais estreita). Boca, olhos e sobrancelhas ficam onde estavam (o motor pinta lábios, cílios e sobrancelhas
# por região). Mulher: nariz 8% menor, mandíbula 4% mais fina nos ângulos e lábios 1 mm mais cheios.
if (CRIANCA or MULHER) and not MH:
    _ponta = min((q_ for q_ in (na_pele(0.0, 1.565 + 0.002*k) for k in range(21)) if q_), key=lambda c: c.y)
    _B = Vector((0.0, _ponta.y + 0.022, _ponta.z + 0.008))                                     # base do nariz, dentro do rosto
    _boch = {sx: na_pele(sx*0.045, 1.575) for sx in (1, -1)}
    _E = {l: OLHO_C[l][0].copy() for l in 'LR'}
    def _frente(p_): return ss_(YC + 0.02, YC - 0.05, p_.y)
    def g_rosto(p_):
        p_ = p_.copy()
        if CRIANCA:
            for l in 'LR':
                d_ = p_ - _E[l]; w_ = 1 - ss_(0.016, 0.028, d_.length)
                if w_ > 0: p_ = _E[l] + d_*(1 + 0.06*w_)
        d_ = p_ - _B; w_ = 1 - ss_(0.016, 0.034, d_.length)
        if w_ > 0: p_ = _B + d_*(1 - (0.18 if CRIANCA else 0.08)*w_)
        if CRIANCA:
            for sx, cb_ in _boch.items():
                w_ = 1 - ss_(0.0, 0.03, (p_ - cb_).length)
                if w_ > 0: p_ += Vector((sx*0.55, -0.83, 0.0)).normalized()*0.003*w_
            f_ = _frente(p_)
            if p_.z < 1.548 and f_ > 0:
                p_.z += 0.10*(1.548 - max(p_.z, 1.49))*ss_(1.44, 1.49, p_.z)*f_
                p_.x *= 1 - 0.05*f_*ss_(1.45, 1.50, p_.z)*(1 - ss_(1.555, 1.585, p_.z))
            if p_.z > 1.64:
                p_.z += 0.07*(p_.z - 1.64)*ss_(1.64, 1.68, p_.z); s_ = 1 + 0.03*ss_(1.64, 1.70, p_.z)
                p_.x *= s_; p_.y = YC + (p_.y - YC)*s_
        else:
            atras_ = ss_(-0.13, -0.07, p_.y)                                                   # ângulo da mandíbula (não o queixo)
            p_.x *= 1 - 0.04*atras_*ss_(1.47, 1.50, p_.z)*(1 - ss_(1.55, 1.58, p_.z))*ss_(0.03, 0.05, abs(p_.x))
            w_ = (1 - ss_(0.4, 1.0, math.hypot(p_.x/0.03, (p_.z - 1.5505)/0.013)))*ss_(-0.13, -0.15, p_.y)
            if w_ > 0: p_.y -= 0.001*w_
        return p_
    for v in corpo.data.vertices:
        if dv[v.index] == 'cabeca' or v.co.z > 1.44: v.co = g_rosto(v.co)
    if corpo.data.shape_keys:
        for kb in corpo.data.shape_keys.key_blocks:
            for d_ in kb.data: d_.co = g_rosto(d_.co) if d_.co.z > 1.44 else d_.co
    for o in [o for o in cena.objects if o.parent == rig and o.parent_type == 'BONE']:
        Mw_ = o.matrix_world.copy(); Mi_ = Mw_.inverted()
        for v in o.data.vertices: v.co = Mi_ @ g_rosto(Mw_ @ v.co)
        o.data.update()
    if CRIANCA: OLHO_C = {l: (c_, r_*1.06) for l, (c_, r_) in OLHO_C.items()}
    corpo.data.update()
    print(f'rosto de {PERFIL_P}: ponta do nariz z={_ponta.z:.3f} y={_ponta.y:+.3f}; base {_B.y:+.3f}')
# ---------------- rosto feminino estilizado (rosto=feminino; cabeça do MakeHuman) ----------------
# A cabeça de mulher misturada com a de criança (jovem=) ficava com rosto de menino: olho pequeno, nariz largo, boca sem
# desenho, queixo e mandíbula largos. Ajustes em mm, com as regiões medidas na cabeça de referência (Rf, a mesma em que o
# motor pinta lábios, cílios e sobrancelhas — a pintura acompanha os vértices): olhos maiores (globo, pálpebras e órbita),
# canto de fora um pouco mais alto, nariz mais fino na asa e na ponte, ponta menor e arrebitada, lábios mais cheios (o de
# cima um pouco mais), queixo mais fino e um pouco mais curto, mandíbula mais estreita nos ângulos, maçãs do rosto mais altas.
if OPC.get('rosto') in ('feminino', 'ajuste') and MH and REF_V:                               # 'ajuste': os mesmos controles (rf_*) para qualquer perfil
    _Li = Matrix(((_M[0][0], _M[0][1], _M[0][2]), (_M[1][0], _M[1][1], _M[1][2]), (_M[2][0], _M[2][1], _M[2][2]))).inverted()
    _kO = float(OPC.get('rf_olho', 0.09)); _kN = float(OPC.get('rf_nariz', 1.0)); _kL = float(OPC.get('rf_labio', 1.0)); _kQ = float(OPC.get('rf_queixo', 1.0))
    _EC = {l: (OLHO_C[l][0].copy(), OLHO_C[l][1]) for l in 'LR'}; _ER = {l: Rf(c_) for l, (c_, r_) in _EC.items()}
    _elip = lambda q, c, h: max(0.0, 1 - ss_(0.35, 1.0, math.sqrt(sum(((q[k] - c[k])/h[k])**2 for k in range(3)))))
    _EZ = (OLHO_C['L'][0].z + OLHO_C['R'][0].z)/2; _DP = abs(OLHO_C['L'][0].x - OLHO_C['R'][0].x)
    _ALG = float(OPC.get('rf_alonga', 0.0)); _ZQ = _EZ - 1.52*_DP                            # rosto de baixo mais comprido (proporção de adulto): estica abaixo da linha dos olhos
    def _alonga(p0):
        if _ALG <= 0 or p0.z >= _EZ: return 0.0
        q0 = Rf(p0); fr_ = ss_(-0.01, -0.08, q0.y)
        if p0.z >= _ZQ: return -_ALG*(_EZ - p0.z)*fr_
        return -_ALG*(_EZ - _ZQ)*ss_(_ZQ - 0.045, _ZQ, p0.z)*fr_                              # abaixo do queixo o esticão some em 4,5 cm (pescoço no lugar)
    # nariz de ponta redonda e macia (nz3_*; desligado por padrão): age DEPOIS dos outros ajustes (lê q + d_, o nariz já afinado
    # por rf_nariz), em campos suaves sem corte: ponta em bola (os pontos da ponta vão para uma esfera em volta de um centro
    # dentro dela), asas mais cheias e redondas com o sulco asa-bochecha mais raso, ponte média-baixa e lisa (o dorso recua e
    # alarga um pouco), narinas menores (a borda da abertura vai para o centro dela). Centros medidos na cabeça da referência.
    _NZ3 = {k[4:]: float(v_) for k, v_ in OPC.items() if k.startswith('nz3_')}
    def _nz3(q):
        d = Vector(); O = _NZ3
        kp = O.get('ponta', 0.0)                                                              # ponta em bola: esfera de ~7,6 mm (+ bola) em volta do centro da ponta
        if kp > 0:
            c = Vector((0.0, -0.1680, 1.5875)); R = 0.0076 + O.get('bola', 0.0); dc = q - c; r = dc.length
            w = (1 - ss_(0.003, 0.0135, (q - Vector((0.0, -0.1756, 1.5875))).length))*ss_(-0.152, -0.164, q.y)
            if w > 0 and r > 1e-6:
                u = dc/r; w *= ss_(-0.85, -0.3, u.z)                                              # só a frente, os lados e o alto: a columela não desce (sem ponta caída)
                dr = R - r
                if dr < 0: dr *= O.get('aperta', 0.3)                                              # o que passa da esfera (acima da ponta) entra pouco: transição macia para o dorso
                d += u*dr*kp*w
        ka = O.get('asa', 0.0)
        if ka > 0:
            for sx in (1, -1):
                g = math.exp(-((q - Vector((sx*0.0165, -0.1560, 1.5790))).length/0.0060)**2)
                d += Vector((sx*0.8, -0.5, 0.1)).normalized()*ka*g                                 # asa mais cheia, para fora e à frente
                g2 = math.exp(-((q - Vector((sx*0.0215, -0.1495, 1.5800))).length/0.0050)**2)
                d += Vector((sx*0.2, -1.0, 0.0))*ka*0.6*g2                                         # sulco asa-bochecha mais raso
        kb = O.get('ponte', 0.0)
        if kb > 0 and q.y < -0.13:
            bz = ss_(1.595, 1.606, q.z)*(1 - ss_(1.622, 1.640, q.z))
            d.y += kb*bz*math.exp(-(q.x/0.011)**2)                                                  # dorso recua (ponte média-baixa)
            d.x += q.x*O.get('ponte_larga', 0.10)*bz*(1 - ss_(0.010, 0.020, abs(q.x)))               # e alarga um pouco (sem ponte beliscada)
        kn = O.get('narina', 0.0)
        if kn > 0:
            for sx in (1, -1):
                dn = q - Vector((sx*0.0095, -0.1600, 1.5760))
                g = (1 - ss_(0.003, 0.0075, math.hypot(dn.x, dn.y)))*(1 - ss_(0.002, 0.006, abs(dn.z)))
                if g > 0: d.x -= dn.x*kn*g; d.y -= dn.y*kn*g*0.6                                    # borda da narina vai para o centro: abertura menor
        kd = O.get('desce', 0.0)
        if kd != 0: d.z -= kd*(1 - ss_(0.005, 0.016, (q - Vector((0.0, -0.1735, 1.5855))).length))   # ponta mais baixa (+) ou mais arrebitada (−)
        return d
    def g_fem(p_):
        p0 = p_.copy(); q = Rf(p_); d_ = Vector()                                             # d_: deslocamento no quadro de referência
        for l in 'LR':                                                                        # olhos: tudo em volta do centro do globo cresce
            c_, r_ = _EC[l]; dd = p_ - c_; t_ = dd.length/r_; w_ = 1 - ss_(1.3, 2.3, t_)
            if w_ > 0:
                p_ = c_ + dd*(1 + _kO*w_)
                qe = _ER[l]; fora = (q.x - qe.x)*(1 if qe.x > 0 else -1)              # canto de fora sobe ~0,8 mm (olhar mais desenhado)
                d_.z += 0.0008*w_*ss_(0.002, 0.016, fora)*(1 - ss_(0.012, 0.02, abs(q.z - qe.z)))
        q = Rf(p_)
        wN = ss_(-0.138, -0.152, q.y)*ss_(1.560, 1.570, q.z)*(1 - ss_(1.600, 1.630, q.z))*(1 - ss_(0.016, 0.030, abs(q.x)))*_kN
        if wN > 0: d_.x += -q.x*0.16*wN
        wF = ss_(0.028, 0.05, abs(q.x))*ss_(1.49, 1.515, q.z)*(1 - ss_(1.565, 1.595, q.z))*ss_(-0.06, -0.11, q.y)*float(OPC.get('rf_face', 0.05))
        if wF > 0: d_.x += -q.x*wF                                                          # bochecha de baixo: rosto mais fino (menos de bebê)                                                    # asa e ponte do nariz mais finas
        wT = (1 - ss_(0.004, 0.016, (q - Vector((0.0, -0.175, 1.582))).length))*_kN
        if wT > 0: d_ += (Vector((0.0, -0.160, 1.580)) - q)*0.10*wT + Vector((0, 0, 0.0012))*wT   # ponta menor e arrebitada
        wL = _elip(q, (0.0, -0.163, 1.5505), (0.027, 0.014, 0.0135))*_kL
        if wL > 0:
            cima = ss_(1.548, 1.556, q.z)
            d_ += Vector((-q.x*float(OPC.get('rf_boca_estreita', 0.03)), -(0.0010 + 0.0006*cima), 0.0004*cima - 0.0003*(1 - cima)))*wL   # lábios mais cheios, boca 3% mais estreita
        fr_ = ss_(-0.10, -0.135, q.y)
        wQ = ss_(-0.02, -0.11, q.y)*ss_(1.548, 1.49, q.z)*_kQ                                   # queixo: afina em V suave (sem corte em x: o corte fazia quinas) e sobe pouco
        if wQ > 0: d_ += Vector((-q.x*0.11, 0.0, 0.0011*ss_(1.53, 1.495, q.z)))*wQ
        wM = ss_(0.035, 0.055, abs(q.x))*ss_(1.465, 1.495, q.z)*(1 - ss_(1.54, 1.575, q.z))*ss_(-0.02, -0.08, q.y)*_kQ
        if wM > 0: d_.x += -q.x*0.06*wM                                                      # mandíbula mais estreita nos ângulos
        for sx in (1, -1):                                                                    # maçãs do rosto: volume alto e à frente
            wB = 1 - ss_(0.006, 0.024, (q - Vector((sx*0.050, -0.135, 1.594))).length)
            if wB > 0: d_ += Vector((sx*0.45, -0.85, 0.3)).normalized()*0.0016*wB
        _kB = float(OPC.get('rf_boca_sobe', 0.0))                                           # rosto de baixo mais curto: boca sobe (filtro menor), queixo sobe mais
        if _kB > 0:
            wb_ = ss_(-0.10, -0.135, q.y)*(1 - ss_(0.035, 0.06, abs(q.x)))*ss_(1.47, 1.50, q.z)*(1 - ss_(1.565, 1.578, q.z))
            if wb_ > 0: d_.z += _kB*wb_*0.0015*(1 - 0.6*ss_(1.535, 1.50, q.z))                      # a boca sobe; o queixo quase não (subia ~1 cm somado às outras regras e achatava)
        _kF = float(OPC.get('rf_fecha_boca', 0.0))                                          # boca fechada sem fresta: a borda de baixo do lábio de cima desce, a de cima do de baixo sobe
        if _kF > 0 and abs(q.x) < 0.026 and q.y < -0.12:
            lat_ = (1 - ss_(0.018, 0.027, abs(q.x)))*(ss_(0.002, 0.010, abs(q.x)) if OPC.get('fecha_lados') else 1.0)   # fecha_lados: só nas laterais (o meio já fecha)
            d_.z += _kF*lat_*(-0.0009*ss_(1.5505, 1.5525, q.z)*(1 - ss_(1.5545, 1.5575, q.z)) + 0.0006*ss_(1.5465, 1.5490, q.z)*(1 - ss_(1.5505, 1.5525, q.z)))
        _kJ = float(OPC.get('rf_mandibula', 0.0))                                           # ângulo da mandíbula (embaixo da orelha): mais estreito e mais alto; queixo firme, um pouco à frente
        if _kJ > 0:
            wj_ = ss_(0.035, 0.055, abs(q.x))*ss_(0.012, -0.03, q.y)*(1 - ss_(-0.085, -0.115, q.y))*ss_(1.455, 1.48, q.z)*(1 - ss_(1.53, 1.565, q.z))
            if wj_ > 0: d_ += Vector((-q.x*0.09, 0.0, 0.0022*(1 - ss_(1.49, 1.53, q.z))))*wj_*_kJ
            ws_ = ss_(1.44, 1.462, q.z)*(1 - ss_(1.478, 1.50, q.z))*ss_(-0.015, -0.05, q.y)*(1 - ss_(-0.115, -0.135, q.y))*(1 - ss_(0.045, 0.065, abs(q.x)))
            if ws_ > 0: d_.z += 0.0012*ws_*min(_kJ, 1.0)                                        # embaixo do queixo e da mandíbula sobe: sem papada no perfil
            wc_ = ss_(-0.11, -0.14, q.y)*(1 - ss_(0.008, 0.028, abs(q.x)))*ss_(1.478, 1.498, q.z)*(1 - ss_(1.515, 1.538, q.z))
            if wc_ > 0: d_.y -= float(OPC.get('rf_queixo_frente', 0.0012))*wc_                     # ponta do queixo à frente (de perfil não fica atrás do lábio)
        _qg = float(OPC.get('rf_queixo_g', 0.0)); _qd = float(OPC.get('rf_queixo_desce', 0.0))   # ponta do queixo em sino (sem quina nem sulco) e queixo mais comprido
        if (_qg > 0 or _qd > 0) and q.y < -0.06:
            fq_ = ss_(-0.06, -0.12, q.y)
            d_.y -= _qg*math.exp(-((q.z - 1.522)/0.011)**2 - (q.x/float(OPC.get('rf_queixo_sx', 0.017)))**2)*fq_
            _qu = float(OPC.get('rf_queixo_u', 0.0))                                           # base do queixo em U: os cantos de baixo sobem e entram (sem base reta = sem queixo quadrado)
            if _qu > 0:
                wu_ = ss_(0.005, 0.024, abs(q.x))*(1 - ss_(0.03, 0.045, abs(q.x)))*ss_(1.528, 1.498, q.z)*fq_
                d_ += Vector((-q.x*0.10*_qu, 0.0012*_qu, 0.004*_qu))*wu_
            d_.z -= _qd*ss_(1.535, 1.505, q.z)*math.exp(-(q.x/0.03)**2)*fq_
        _bt = float(OPC.get('rf_boca_recua', 0.0))                                           # boca menos projetada (a cabeça base tem lábios ~1,5 cm à frente do queixo: perfil de focinho)
        if _bt > 0 and q.y < -0.08: d_.y += _bt*math.exp(-((q.z - 1.552)/0.016)**2 - (q.x/0.03)**2)*ss_(-0.08, -0.12, q.y)
        _kpc = float(OPC.get('rf_palp_cima', 0.0))                                           # pálpebra de cima desce no meio: abertura mais achatada (amendoada), sem mexer nos cantos
        if _kpc > 0:
            for l in 'LR':
                qe = _ER[l]; dz_ = q.z - qe.z; dx_ = abs(q.x - qe.x)
                if 0 < dz_ < 0.018 and dx_ < 0.02 and q.y < qe.y + 0.004:
                    d_.z -= _kpc*ss_(0.002, 0.005, dz_)*(1 - ss_(0.010, 0.018, dz_))*(1 - ss_(0.005, 0.016, dx_))
        _kpi = float(OPC.get('rf_palp_baixo', 0.0))                                           # pálpebra de baixo sobe (olho amendoado, a íris encosta nela): só a margem e a pele logo abaixo
        if _kpi > 0:
            for l in 'LR':
                qe = _ER[l]; rr_ = _EC[l][1]*_kO + _EC[l][1]
                dz_ = qe.z - q.z; dx_ = abs(q.x - qe.x)
                if 0 < dz_ < 0.016 and dx_ < 0.02 and q.y < qe.y + 0.004:
                    d_.z += _kpi*ss_(0.003, 0.007, dz_)*(1 - ss_(0.008, 0.016, dz_))*(1 - ss_(0.008, 0.018, dx_))
        _kb2 = float(OPC.get('rf_ponta_redonda', 0.0))                                        # ponta do nariz maior e mais redonda, um pouco mais baixa (menos arrebitada)
        if _kb2 > 0:
            cT = Vector((0.0, -0.166, 1.583)); dT = q - cT; wT2 = 1 - ss_(0.004, 0.012, dT.length)
            if wT2 > 0 and q.y < -0.15: d_ += (dT*_kb2 + Vector((0, 0, -0.0009*_kb2/0.15)))*wT2
        _kol = float(OPC.get('rf_olho_largo', 0.0))                                          # abertura do olho mais comprida (amendoada): pálpebras e cantos se afastam do centro só na horizontal
        if _kol > 0:
            for l in 'LR':
                qe = _ER[l]; rr_ = _EC[l][1]*(1 + _kO); dx_ = q.x - qe.x; dz_ = abs(q.z - qe.z)
                if abs(dx_) < rr_*2.4 and dz_ < rr_*1.3 and q.y < qe.y + 0.006:
                    d_.x += _kol*dx_*(1 - ss_(rr_*1.4, rr_*2.4, abs(dx_)))*(1 - ss_(rr_*0.8, rr_*1.3, dz_))
        _kla = float(OPC.get('rf_labio_alto', 0.0))                                          # lábio de cima mais alto: a borda de cima sobe, a linha da boca fica
        if _kla > 0 and q.y < -0.13 and abs(q.x) < 0.028:
            d_.z += _kla*ss_(1.5525, 1.5585, q.z)*(1 - ss_(1.5615, 1.570, q.z))*(1 - ss_(0.016, 0.026, abs(q.x)))
        _kbe = float(OPC.get('rf_boca_ergue', 0.0))                                           # linha da boca e lábio de baixo sobem juntos (a borda de cima do lábio de cima fica): o lábio de cima deixa de pender
        if _kbe > 0 and q.y < -0.11 and abs(q.x) < 0.032:
            lat_ = 1 - ss_(0.012, 0.03, abs(q.x))
            d_.z += _kbe*lat_*ss_(float(OPC.get('rf_boca_ergue_z0', 1.534)), float(OPC.get('rf_boca_ergue_z1', 1.542)), q.z)*(1 - ss_(1.552, 1.5585, q.z))
        _klb = float(OPC.get('rf_labio_baixo_sobe', 0.0))                                     # lábio de baixo mais baixo de altura: só a borda de baixo sobe (a linha da boca fica)
        if _klb > 0 and q.y < -0.11 and abs(q.x) < 0.03:
            d_.z += _klb*(1 - ss_(0.012, 0.028, abs(q.x)))*math.exp(-((q.z - 1.5405)/0.0035)**2)
        _kc = float(OPC.get('rf_cantos', 0.0))                                               # cantos da boca: neutros (a boca base fica com os cantos para cima, sorriso preso)
        if _kc != 0 and q.y < -0.10:
            d_.z -= _kc*math.exp(-((abs(q.x) - 0.024)/0.007)**2 - ((q.z - 1.5515)/0.006)**2)*ss_(0.012, 0.02, abs(q.x))
        _kp = float(OPC.get('rf_ponte', 0.0))                                                 # ponte do nariz mais estreita e marcada (entre os olhos e a ponta)
        if _kp > 0 and abs(q.x) < 0.022 and q.y < -0.13:
            d_.x -= q.x*_kp*ss_(1.585, 1.595, q.z)*(1 - ss_(1.615, 1.63, q.z))*(1 - ss_(0.012, 0.022, abs(q.x)))
        _ka = float(OPC.get('rf_orelha_alta', 0.0))                                           # orelha mais alta: o topo sobe até a altura da sobrancelha (o lóbulo fica)
        if _ka > 0 and EZ0 - 0.012 < q.z < EZ1 + 0.03 and EY0 - 0.02 < q.y < EY1 + 0.02:
            wA = ss_(0.072, 0.08, abs(q.x))
            if wA > 0: d_.z += _ka*max(0.0, q.z - (EZ0 + 0.012))*wA
        _kE = float(OPC.get('rf_orelha', 0.0))
        if _kE > 0 and EZ0 - 0.012 < q.z < EZ1 + 0.012 and EY0 - 0.02 < q.y < EY1 + 0.02:     # orelha menor e mais rente à cabeça
            ax_ = abs(q.x); wE = ss_(0.074, 0.082, ax_)*_kE
            if wE > 0:
                sx_ = 1 if q.x > 0 else -1; yc_, zc_ = (EY0 + EY1)/2, (EZ0 + EZ1)/2
                d_ += Vector((sx_*(-(ax_ - 0.074)*0.28), (q.y - yc_)*(-0.10), (q.z - zc_)*(-0.10)))*wE
        if _NZ3: d_ += _nz3(q + d_)
        return p_ + _Li @ d_ + Vector((0.0, 0.0, _alonga(p0)))
    for v in corpo.data.vertices:
        if dv[v.index] == 'cabeca' or v.co.z > 1.44: v.co = g_fem(v.co)
    if corpo.data.shape_keys:
        for kb in corpo.data.shape_keys.key_blocks:
            for d_ in kb.data: d_.co = g_fem(d_.co) if d_.co.z > 1.44 else d_.co
    for o in [o for o in cena.objects if o.parent == rig and o.parent_type == 'BONE' and o.type == 'MESH']:
        Mw_ = o.matrix_world.copy(); Mi_ = Mw_.inverted()
        for v in o.data.vertices: v.co = Mi_ @ g_fem(Mw_ @ v.co)
        o.data.update()
    # orelha_abre=<graus> (desligado por padrão): a orelha da base fica colada ao crânio. Gira a aba em volta de um eixo vertical
    # na emenda da frente (trago), para fora atrás: a borda da hélice se afasta do crânio e abre um vão com sombra atrás dela.
    # Peso suave: 0 no crânio e na frente da emenda, 1 na aba (pela distância lateral acima da superfície do crânio, medida
    # logo à frente da orelha); tamanho, altura e a emenda da frente não mudam. Vale também para as formas (piscar, sorriso).
    _kOA = float(OPC.get('orelha_abre', 0.0))
    if _kOA > 0:
        corpo.data.update(); _OA = {}
        for sx in (1, -1):
            aba_ = [v.co.copy() for v in corpo.data.vertices if sx*v.co.x > 0.083 and 1.55 < v.co.z < 1.70 and -0.08 < v.co.y < 0.0]
            if len(aba_) < 8: continue
            z0_, z1_ = min(p.z for p in aba_), max(p.z for p in aba_); yh_ = min(p.y for p in aba_) - 0.004
            cr_ = sorted(sx*v.co.x for v in corpo.data.vertices if yh_ - 0.02 < v.co.y < yh_ - 0.008 and z0_ < v.co.z < z1_ and sx*v.co.x > 0.05)
            xs_ = cr_[len(cr_)//2] + float(OPC.get('orelha_folga', 0.0025)) if cr_ else 0.0765
            _OA[sx] = (z0_, z1_, yh_, xs_, xs_ + 0.001); print('orelha_abre %+d: aba z %.3f–%.3f, eixo y %.3f, crânio x %.4f (%d pontos)' % (sx, z0_, z1_, yh_, xs_, len(aba_)))
        def _abre(p_):
            sx = 1 if p_.x > 0 else -1; O_ = _OA.get(sx)
            if not O_: return p_
            z0_, z1_, yh_, xs_, xh_ = O_; ax_ = sx*p_.x
            w_ = ss_(xs_, xs_ + 0.0035, ax_)*ss_(yh_, yh_ + 0.012, p_.y)*ss_(z0_ - 0.01, z0_ - 0.002, p_.z)*(1 - ss_(z1_ + 0.002, z1_ + 0.01, p_.z))
            if w_ <= 0: return p_
            a_ = math.radians(_kOA)*w_; dx_, dy_ = ax_ - xh_, p_.y - yh_
            return Vector((sx*(xh_ + dx_*math.cos(a_) + dy_*math.sin(a_)), yh_ - dx_*math.sin(a_) + dy_*math.cos(a_), p_.z))
        for v in corpo.data.vertices:
            if v.co.z > 1.5: v.co = _abre(v.co)
        if corpo.data.shape_keys:
            for kb in corpo.data.shape_keys.key_blocks:
                for d_ in kb.data:
                    if d_.co.z > 1.5: d_.co = _abre(d_.co)
        corpo.data.update()
    if OPC.get('contorno'):
        # contorno de frente ajustado a um molde: alvo = largura total do rosto (em distâncias entre pupilas) por altura abaixo
        # da linha dos olhos (t), lida da foto de referência. Em cada altura mede a meia largura da silhueta atual e escala as
        # laterais (o miolo — nariz, boca — quase não mexe), com a escala suavizada entre alturas: curva contínua, sem quina.
        _alv = sorted((float(a_), float(b_)) for a_, b_ in (par.split(':') for par in OPC['contorno'].split(',')))
        def _alvo(t):
            if t <= _alv[0][0]: return _alv[0][1]
            for (t0, w0), (t1, w1) in zip(_alv, _alv[1:]):
                if t <= t1: return w0 + (w1 - w0)*(t - t0)/(t1 - t0)
            return _alv[-1][1]
        _T0, _T1 = _alv[0][0], _alv[-1][0]; _NB = 60
        _tq = lambda co: (_EZ - co.z)/_DP
        def _ylim(t): return 0.0 + (-0.10 - 0.0)*ss_(1.18, 1.32, t)                      # do maxilar para baixo só conta a frente (o pescoço fica de fora)
        def _dentro(co, t): return ss_(_ylim(t) + 0.012, _ylim(t) - 0.004, Rf(co).y)
        hw = [0.0]*(_NB + 1)
        for v in corpo.data.vertices:
            if not (dv[v.index] == 'cabeca' or v.co.z > 1.44): continue
            t = _tq(v.co)
            if _T0 <= t <= _T1 and _dentro(v.co, t) > 0.5:
                b_ = int(round((t - _T0)/(_T1 - _T0)*_NB)); hw[b_] = max(hw[b_], abs(v.co.x))
        sc = []
        for b_ in range(_NB + 1):
            t = _T0 + (_T1 - _T0)*b_/_NB; alvo = _alvo(t)*_DP/2
            sc.append(max(0.78, min(1.25, alvo/hw[b_])) if hw[b_] > 0.004 and alvo > 0.002 else 1.0)
        for _ in range(4): sc = [sc[0]] + [(sc[i - 1] + 2*sc[i] + sc[i + 1])/4 for i in range(1, _NB)] + [sc[-1]]
        _KC = float(OPC.get('contorno_k', 1.0))
        def g_cont(co):
            t = _tq(co)
            if t < _T0 - 0.08 or t > _T1 + 0.05: return co
            tt = max(_T0, min(_T1, t)); f_ = (tt - _T0)/(_T1 - _T0)*_NB; i0 = min(_NB - 1, int(f_)); s_ = sc[i0] + (sc[i0 + 1] - sc[i0])*(f_ - i0)
            borda = ss_(_T0 - 0.08, _T0, t)*(1 - ss_(_T1, _T1 + 0.05, t))
            hwt = max(0.01, _alvo(tt)*_DP/2/s_ if s_ else 0.03)
            wx = ss_(0.22*hwt, 0.75*hwt, abs(co.x))*_dentro(co, tt)*borda*_KC
            return Vector((co.x*(1 + (s_ - 1)*wx), co.y, co.z))
        for v in corpo.data.vertices:
            if dv[v.index] == 'cabeca' or v.co.z > 1.44: v.co = g_cont(v.co)
        if corpo.data.shape_keys:
            for kb in corpo.data.shape_keys.key_blocks:
                for d_ in kb.data: d_.co = g_cont(d_.co) if d_.co.z > 1.44 else d_.co
        print('contorno do molde: escala por altura', ' '.join(f'{_T0 + (_T1 - _T0)*i/_NB:.2f}:{sc[i]:.2f}' for i in range(0, _NB + 1, 6)))
    OLHO_C = {l: (c_, r_*(1 + _kO)) for l, (c_, r_) in OLHO_C.items()}
    corpo.data.update(); print(f'rosto feminino: olhos +{_kO*100:.0f}%, nariz {_kN}, lábios {_kL}, queixo {_kQ}')
if os.environ.get('DUMP_REF'):                                                           # referência do rosto (malha antiga): posição de cada vértice da cabeça, por número do OBJ
    import json as _jr, gzip as _gz
    _vid = corpo.data.attributes['vid'].data
    _jr.dump({'v': {str(_vid[v.index].value): [round(c_, 5) for c_ in v.co] for v in corpo.data.vertices if v.co.z > 1.38},
              'ORELHA': list(ORELHA), 'YC': YC}, _gz.open(os.environ['DUMP_REF'], 'wt'))
    os._exit(0)
# ---------------- medidas do corpo sem roupa e silhueta feminina (silhueta=feminina) ----------------
# Mede largura × profundidade do tronco em busto, cintura e quadril (só tronco e coxas; braços fora pelo peso dos ossos) e,
# com silhueta=feminina, molda o corpo ANTES da roupa: cintura mais fina, quadril mais largo com volume atrás, busto com um
# pouco mais de projeção — em faixas suaves de altura, sem tocar nos braços. A roupa de pano vestida depois segue o corpo.
_gb_sil = {g.index for g in corpo.vertex_groups if g.name.split('.')[0] in ('braco', 'antebraco', 'mao', 'clavicula')}
_peso_braco = lambda v: sum(g.weight for g in v.groups if g.group in _gb_sil)
def _fatia(z, tol=0.008):
    return [v.co for v in corpo.data.vertices if abs(v.co.z - z) < tol and _peso_braco(v) < 0.3 and abs(v.co.x) < 0.2]
def _medir_corpo(rot):
    out = []
    for nome_, z_ in (('busto', 1.27), ('cintura', 1.08), ('quadril', 0.95)):
        f_ = _fatia(z_)
        if len(f_) > 4: out.append(f"{nome_} {(max(c.x for c in f_) - min(c.x for c in f_))*100:.1f}×{(max(c.y for c in f_) - min(c.y for c in f_))*100:.1f}")
    print('corpo ' + rot + ' (largura×profundidade, cm no quadro de 1,75 m):', ', '.join(out))
_medir_corpo('antes')
if OPC.get('silhueta') == 'feminina':
    _g = lambda z, c, s: math.exp(-((z - c)/s)**2)
    _yc = {}                                                                                # centro (frente-trás) do tronco por altura
    for zz in range(70, 150): f_ = _fatia(zz/100, 0.006); _yc[zz] = (sum(c.y for c in f_)/len(f_)) if f_ else 0.0
    _kq, _kc, _kb = float(OPC.get('quadril', 0.10)), float(OPC.get('cintura', 0.09)), float(OPC.get('busto', 0.012))
    def _molda(p_, k):                                                                     # mesma conta para a superfície atual e para a pele guardada
        z = p_.z; yc = _yc.get(int(round(z*100)), 0.0); x, y = p_.x, p_.y
        gq, gc, gb = _g(z, 0.93, 0.075), _g(z, 1.07, 0.055), _g(z, 1.27, 0.05)
        sx = 1 + k*(_kq*gq - _kc*gc); sy = 1 + k*(-_kc*0.5*gc + (0.10*gq if y > yc else 0.02*gq))
        n_ = Vector((x*sx, yc + (y - yc)*sy, z))
        if y < yc and 0.025 < abs(x) < 0.13: n_.y -= k*_kb*gb*math.sin(math.pi*min(1, (abs(x) - 0.025)/0.105))      # busto: projeção à frente
        return n_
    _p0 = corpo.data.attributes.get('pele0')
    for v in corpo.data.vertices:
        k = max(0.0, 1 - _peso_braco(v)*1.6)
        if k <= 0 or v.co.z < 0.7 or v.co.z > 1.45: continue
        v.co = _molda(v.co.copy(), k)
        if _p0: _p0.data[v.index].vector = _molda(Vector(_p0.data[v.index].vector), k)
    corpo.data.update(); _medir_corpo('depois (silhueta feminina)')

# ---------------- roupa de pano: camiseta e calça como peças próprias, com caimento simulado (roupa_pano.py) ----------------
PANOS = []
if OPC.get('pano', '1') != '0':
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'roupa_pano.py')).read())
# ---------------- sombra de contato (_ao): quanto cada ponto da pele e do pano está "tampado" pelo que tem em volta ----------------
# A luz da maquete é quase toda ambiente: sem isso órbita do olho, narina, boca, orelha, embaixo do queixo, entre os dedos,
# dentro da manga e sob a barra ficam tão claros quanto a testa e o rosto parece chapado. Para cada vértice saem 28 raios
# pelo hemisfério da normal, até 4 cm (pele) ou 6 cm (pano), contra corpo + roupa + casca do cabelo; o resultado (1 = aberto,
# ~0,35 = fundo de dobra), suavizado, vai no atributo _ao (glTF: _AO) e o motor escurece a pele (puxando para o vermelho) e o pano.
if OPC.get('ao', '1') != '0':
    from mathutils.bvhtree import BVHTree as _BVa
    import random as _ra
    _ra.seed(5); _vs, _fs = [], []
    for o_ in [corpo] + list(PANOS) + ([bpy.data.objects['cabelo']] if 'cabelo' in bpy.data.objects else []):
        b0 = len(_vs); Mw_ = o_.matrix_world; _vs += [Mw_ @ v.co for v in o_.data.vertices]; _fs += [[b0 + i for i in p_.vertices] for p_ in o_.data.polygons]
    _bva = _BVa.FromPolygons(_vs, _fs)
    _dirs = []
    while len(_dirs) < 28:                                                               # hemisfério com peso de cosseno
        u1, u2 = _ra.random(), _ra.random(); r_ = math.sqrt(u1); _dirs.append(Vector((r_*math.cos(6.2832*u2), r_*math.sin(6.2832*u2), math.sqrt(1 - u1))))
    def _ao_obj(o_, alcance):
        me_ = o_.data; me_.update(); out = []
        for v in me_.vertices:
            n_ = v.normal; q_ = Vector((0, 0, 1)).rotation_difference(n_); o0 = v.co + n_*0.0012; oc = 0.0
            for d_ in _dirs:
                h_ = _bva.ray_cast(o0, q_ @ d_, alcance)
                if h_[0] is not None: oc += 1 - h_[3]/alcance
            out.append(1 - oc/len(_dirs))
        viz = defaultdict(list)
        for e in me_.edges: a_, b_ = e.vertices; viz[a_].append(b_); viz[b_].append(a_)
        for _ in range(2): out = [0.5*out[i] + 0.5*sum(out[j] for j in viz[i])/len(viz[i]) if viz[i] else out[i] for i in range(len(out))]
        lo = min(out); at = me_.attributes.new('_ao', 'FLOAT', 'POINT')
        for i, a_ in enumerate(out): at.data[i].value = max(0.0, min(1.0, 0.35 + 0.65*(a_ - 0.25)/0.75))
        return lo
    print('sombra de contato: pele mín %.2f' % _ao_obj(corpo, 0.04), ' '.join('%s mín %.2f' % (o_.name, _ao_obj(o_, 0.06)) for o_ in PANOS))
if MH and REF_V:                                                                        # atributo _ref (glTF: _REF): onde cada vértice da cabeça ficava na cabeça antiga — o motor pinta o rosto por ele
    _atr = corpo.data.attributes.new('_ref', 'FLOAT_VECTOR', 'POINT'); _vid = corpo.data.attributes['vid'].data
    for v in corpo.data.vertices:
        r_ = REF_V.get(_vid[v.index].value); q_ = Rf(v.co)
        if r_ is not None: k_ = ss_(1.40, 1.46, r_.z); q_ = q_.lerp(r_, k_) if k_ > 0 else q_
        if dv[v.index] not in ('cabeca', 'pescoco') and r_ is None: q_ = v.co
        _atr.data[v.index].vector = (q_.x, q_.z, -q_.y)                                    # já nos eixos do glTF (y para cima)
# ---------------- piscar: forma 'piscar' (shape key → morph target do glTF) ----------------
# A pálpebra de cima desce GIRANDO em volta do centro do globo (desliza sobre o olho, nunca entra nele) até encontrar a de baixo,
# que sobe um pouco: encontram-se a 30% da abertura, de baixo para cima (como no olho de verdade). A malha não tem buraco no
# olho: a pálpebra dobra para dentro do globo (vértices a 0,8–0,97 do raio, escondidos) — a margem de cima de cada |x| é o menor
# ângulo desses vértices de dentro, a de baixo o maior. A margem gira o ângulo inteiro (+1° de sobra: as duas se cruzam, sem
# fresta) e a pele acima gira menos até a dobra (~28° acima), a de baixo até ~20° abaixo; cantos quase não mexem. O motor
# dispara as piscadas.
if os.environ.get('DIAG_OLHO'):
    for l in 'LR':
        c_, r_ = OLHO_C[l]; ds = sorted((v.co - c_).length/r_ for v in corpo.data.vertices if (v.co - c_).length < r_*1.25 and -(v.co - c_).y > 0.3*(v.co - c_).length)
        fr_ = [v for v in corpo.data.vertices if (v.co - c_).length < r_*1.6 and abs(v.co.x - c_.x) < 0.004 and abs(v.co.z - c_.z) < 0.004]
        print('DIAG olho', l, 'centro', [round(q, 4) for q in c_], 'raio', round(r_, 4), 'n', len(ds), 'dist/r:', [round(ds[int(k*(len(ds) - 1)/8)], 2) for k in range(9)], '| à frente do centro (y−cy)/r:', sorted(round((v.co.y - c_.y)/r_, 2) for v in fr_))
_me = corpo.data
if os.environ.get('DIAG_OLHO'):
    c_, r_ = OLHO_C['L']
    _fx = sorted((round(math.degrees(math.atan2((v.co - c_).z, -(v.co - c_).y))), round((v.co - c_).length/r_, 2)) for v in corpo.data.vertices if (v.co - c_).length < r_*1.5 and abs(v.co.x - c_.x) < 0.0035 and -(v.co - c_).y > 0)
    print('DIAG faixa central (ângulo°, dist/r):', _fx)
def _ang(d): return math.degrees(math.atan2(d.z, -d.y))                                  # 0 = em frente; + = acima (giro em volta de X)
_novo = {}; _meio = {}; _CIL = {}; _PALPV = {}
for l in 'LR':
    c_, r_ = OLHO_C[l]
    dentro = [v for v in _me.vertices if (v.co - c_).length < r_*0.99 and -(v.co - c_).y > 0.4*(v.co - c_).length]
    def margem(pts, cima):                                                                # por faixa de 2 mm em x: o ângulo mais perto do meio
        fx = {}
        for u_, a_ in pts: k_ = round(u_/0.002); fx[k_] = min(fx.get(k_, 99), a_) if cima else max(fx.get(k_, -99), a_)
        return sorted((k_*0.002, a_) for k_, a_ in fx.items())
    sup = margem([(v.co.x - c_.x, _ang(v.co - c_)) for v in dentro if _ang(v.co - c_) > 2], True)
    inf = margem([(v.co.x - c_.x, _ang(v.co - c_)) for v in dentro if _ang(v.co - c_) < -2], False)
    def _mede_mh(sup, inf):
        # com o alvo do MakeHuman a dobra de dentro da pálpebra não serve de régua (ela contorna o globo por cima e por baixo
        # e a abertura não fica centrada nele): em cada faixa de x a abertura é o maior vão de ângulo sem vértice nenhum, à frente do globo
        # abertura VISTA de frente: em cada coluna (1 mm), raios de frente de cima para baixo; onde o globo aparece antes da pele
        # está a abertura — a margem de cima é a última pele antes dela, a de baixo a primeira pele depois (cantos incluídos)
        from mathutils.bvhtree import BVHTree as _BVp
        _oe = bpy.data.objects.get('olho2.' + l)
        _bvE = _BVp.FromPolygons([_oe.matrix_world @ v.co for v in _oe.data.vertices], [p_.vertices[:] for p_ in _oe.data.polygons]) if _oe else None
        _bvS = _BVp.FromPolygons([v.co.copy() for v in _me.vertices], [p_.vertices[:] for p_ in _me.polygons])
        sup, inf = [], []
        for k_ in range(-40, 41):
            u_ = k_*0.001; top_ = bot_ = ult_ = None; z_ = c_.z + r_*1.25
            while z_ > c_.z - r_*1.25 and _bvE:
                org_ = Vector((c_.x + u_, c_.y - 0.3, z_)); hs_ = _bvS.ray_cast(org_, Vector((0, 1, 0)), 0.6); he_ = _bvE.ray_cast(org_, Vector((0, 1, 0)), 0.6)
                vis_ = he_[0] is not None and (hs_[0] is None or he_[3] < hs_[3] - 0.0003)
                if vis_ and top_ is None and ult_ is not None: top_ = ult_
                if not vis_ and top_ is not None and bot_ is None and hs_[0] is not None: bot_ = hs_[0]
                if not vis_ and hs_[0] is not None: ult_ = hs_[0]
                z_ -= 0.00015
            if top_ is not None and bot_ is not None:
                a_t, a_b = _ang(top_ - c_), _ang(bot_ - c_)
                if a_t - a_b > 1.0: sup.append((u_, a_t)); inf.append((u_, a_b))
        for _ in range(3):                                                                  # margens lisas: coluna a coluna oscilavam e a pálpebra fechava em "V"
            if len(sup) > 2:
                sup = [sup[0]] + [(sup[i][0], (sup[i - 1][1] + 2*sup[i][1] + sup[i + 1][1])/4) for i in range(1, len(sup) - 1)] + [sup[-1]]
                inf = [inf[0]] + [(inf[i][0], (inf[i - 1][1] + 2*inf[i][1] + inf[i + 1][1])/4) for i in range(1, len(inf) - 1)] + [inf[-1]]
        return sup, inf
    if MH: sup, inf = _mede_mh(sup, inf)
    _pd = [float(x_) for x_ in OPC.get('palp_desce', '0,0').split(',')] + [0.0, 0.0]
    if MH and (_pd[0] or _pd[1]) and len(sup) >= 3 and len(inf) >= 3:
        # pálpebras em repouso menos abertas (olhar sem espanto): giram em volta do centro do globo, como no piscar
        # (deslizam sobre ele, nunca entram) — a de cima desce _pd[0]° no meio, a de baixo sobe _pd[1]°; nos cantos, onde a
        # abertura é estreita, gira só uma fração dela. Depois as margens são medidas de novo (piscar, cílios e carúncula seguem).
        _u0, _u1 = min(sup[0][0], inf[0][0]), max(sup[-1][0], inf[-1][0])
        def _cv(pts, u):
            if u <= pts[0][0]: return pts[0][1]
            for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
                if u <= a1: return b0 + (b1 - b0)*(u - a0)/max(1e-9, a1 - a0)
            return pts[-1][1]
        _abM = max(_cv(sup, u_) - _cv(inf, u_) for u_, _a in sup); _nd = 0
        for v in _me.vertices:
            d = v.co - c_; dist = d.length
            if dist > r_*2.8 or -d.y < 0.2*dist: continue
            u = d.x; fora = max(_u0 - u, u - _u1, 0.0)
            w_ = (1 - ssm(0.002, 0.008, fora))*(1 - ssm(r_*1.75, r_*2.6, dist))
            if w_ <= 0: continue
            th = _ang(d); tu, tl = _cv(sup, u), _cv(inf, u); tmeio = (tu + tl)/2; ab_ = max(0.0, tu - tl)
            fab = ssm(0.15, 0.6, ab_/max(1e-6, _abM))                                       # cantos: a abertura já é estreita
            if th >= tmeio: phi = -_pd[0]*fab*(1 - ssm(0.0, 30.0, th - tu))
            else: phi = _pd[1]*fab*(1 - ssm(0.0, 18.0, tl - th))
            phi *= w_
            if abs(phi) < 0.02: continue
            rho = math.hypot(d.y, d.z); a2 = math.radians(th + phi); v.co = c_ + Vector((d.x, -rho*math.cos(a2), rho*math.sin(a2))); _nd += 1
            if _me.shape_keys:
                for kb in _me.shape_keys.key_blocks: kb.data[v.index].co = kb.data[v.index].co + (v.co - c_ - d)
        sup, inf = _mede_mh(sup, inf)
        print(f'palp_desce {l}: {_nd} vértices; margens agora a {_cv(sup, 0.0):+.1f}° / {_cv(inf, 0.0):+.1f}° (meio do olho)')
    aro = dentro
    if len(sup) < 3 or len(inf) < 3: print('piscar: margem não achada', l, len(sup), len(inf)); continue
    u0, u1 = min(sup[0][0], inf[0][0]), max(sup[-1][0], inf[-1][0])
    def curva_(pts, u):                                                                   # além das pontas a abertura fecha em 8 mm (canto do olho)
        if u <= pts[0][0]: return pts[0][1]*max(0.0, 1 - (pts[0][0] - u)/0.008)
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if u <= a1: return b0 + (b1 - b0)*(u - a0)/max(1e-9, a1 - a0)
        return pts[-1][1]*max(0.0, 1 - (u - pts[-1][0])/0.008)
    for v in _me.vertices:
        d = v.co - c_; dist = d.length
        if dist > r_*2.8 or -d.y < 0.2*dist: continue
        u = d.x
        fora = max(u0 - u, u - u1, 0.0); wu = 1 - ssm(float(OPC.get('palp_canto0', 0.006)), float(OPC.get('palp_canto1', 0.012)), fora); wr = 1 - ssm(r_*float(OPC.get('palp_alcance0', 1.75)), r_*float(OPC.get('palp_alcance1', 2.6)), dist)   # cantos: a pálpebra ainda fecha alguns mm além da abertura medida   # nos cantos a abertura já fechou: quase nada gira
        if wu*wr <= 0: continue
        th = _ang(d); tu, tl = curva_(sup, u), curva_(inf, u); tm = tl + 0.30*(tu - tl); tmeio = (tu + tl)/2
        sobra = min(1.0, (tu - tl)/6.0)                                                     # 1° de sobra onde há abertura
        if th >= tmeio: phi = -(tu - tm + sobra)*(1 - ssm(0.0, 28.0, th - tu))                    # de cima (inclusive a margem de fora, abaixo da de dentro): desce
        else: phi = (tm - tl + sobra)*(1 - ssm(0.0, 20.0, tl - th))                               # de baixo: sobe
        phi *= wu*wr
        if abs(phi) < 0.05: continue
        rho = math.hypot(d.y, d.z)
        for fr_, dic_ in ((0.5, _meio), (1.0, _novo)):                                    # meia e inteira: o motor vai de uma à outra pelo arco
            a2 = math.radians(th + phi*fr_); dic_[v.index] = c_ + Vector((d.x, -rho*math.cos(a2), rho*math.sin(a2)))
    if OPC.get('olho_vivo'):
        # distância de cada ponto da pele às margens das pálpebras (graus sobre o globo, na coluna dele): x = acima da
        # de cima, y = abaixo da de baixo (40 = longe). O motor pinta por ela o volume das pálpebras (atributo _palp), que acompanha
        # a abertura de verdade (palp_desce, rf_olho) e o piscar.
        for v in _me.vertices:
            d = v.co - c_; dist = d.length
            if dist > r_*3.2 or -d.y < 0.1*dist: continue
            u = d.x; fora = max(u0 - u, u - u1, 0.0)
            if fora > 0.012: continue
            th = _ang(d); tu, tl = curva_(sup, u), curva_(inf, u); tm_ = (tu + tl)/2
            k_ = max(ssm(0.006, 0.012, fora), ssm(r_*2.6, r_*3.2, dist))                          # cantos e longe: volta a "longe"
            a_ = max(th - tu, 0.0) if th >= tm_ else 40.0; b_ = max(tl - th, 0.0) if th < tm_ else 40.0
            a_ = min(40.0, a_ + (40.0 - a_)*k_); b_ = min(40.0, b_ + (40.0 - b_)*k_)
            o_ = _PALPV.get(v.index)
            _PALPV[v.index] = (min(a_, o_[0]), min(b_, o_[1])) if o_ else (a_, b_)
    _CIL[l] = (c_.copy(), r_, list(sup), list(inf))                                             # margens para os cílios de malha (cilios=malha)
    if l == 'L' and MH: PALP_C = [q_ for (u_, a_), (_u2, b_) in zip(sup, inf) for q_ in (round(u_/r_, 3), round(math.sin(math.radians(a_)), 3), round(math.sin(math.radians(b_)), 3))]   # curva das margens ao longo do olho (x/raio, sen de cima, sen de baixo): o motor pendura os cílios nela
    if l == 'L': PALP = [round(curva_(sup, 0.0), 1), round(curva_(inf, 0.0), 1)]              # margens no meio do olho (graus sobre o globo): o motor põe a sombra da pálpebra por elas
    print(f'piscar {l}: {len(aro)} vértices da pálpebra por dentro do globo, margem de cima a {curva_(sup, 0.0):+.0f}°, de baixo a {curva_(inf, 0.0):+.0f}° (meio do olho)')
if _PALPV:
    _atp = corpo.data.attributes.new('_palp', 'FLOAT_VECTOR', 'POINT')
    for v in corpo.data.vertices: a_, b_ = _PALPV.get(v.index, (40.0, 40.0)); _atp.data[v.index].vector = (a_, b_, 0.0)
    print(f'olho vivo: _palp em {len(_PALPV)} vértices em volta dos olhos')
if _novo and OPC.get('piscar', '1') != '0':
    if not corpo.data.shape_keys: corpo.shape_key_add(name='Basis', from_mix=False)
    for nome_, dic_ in (('piscar_meio', _meio), ('piscar', _novo)):                       # duas formas: mistura linear de uma só cortaria o arco
        _sk = corpo.shape_key_add(name=nome_, from_mix=False)                               # (no meio da piscada a pálpebra entraria no globo)
        for i, co_ in dic_.items(): _sk.data[i].co = co_
    print(f'piscar: {len(_novo)} vértices na forma')
# ---------------- menina: cabeça proporcional de criança ----------------
# Criança de ~7 anos tem a cabeça ~1/6 da altura (adulto ~1/7): a cabeça (do queixo para cima) cresce 16% em volta do eixo do
# pescoço, com o pescoço só alargando entre 1,44 e 1,495 m (quadro de 1,75 m). Vale para a malha (e as formas de piscar), olhos,
# sobrancelha, cabelo, rabo de cavalo e ossos da cabeça. O motor desfaz essa conta para achar as regiões do rosto (extras 'cabeca').
S_CAB, Z0C, Z1C = 1.16, 1.44, 1.495
_CAB_J = float(OPC.get('cabeca', 0))                                                     # cabeça proporcionalmente maior (adolescente)
if _CAB_J > 0: S_CAB, Z0C, Z1C = _CAB_J, 1.50, 1.535
def fcab(p):
    s_ = 1 + (S_CAB - 1)*ssm(Z0C, Z1C, p.z)
    return Vector((p.x*s_, YC + (p.y - YC)*s_, p.z if p.z <= Z1C else Z1C + (p.z - Z1C)*S_CAB))
if (CRIANCA and not MH) or _CAB_J > 0:
    presos = [o for o in cena.objects if o.parent == rig and o.parent_type == 'BONE']
    Mw = {o.name: o.matrix_world.copy() for o in presos}
    if corpo.data.shape_keys:
        for kb in corpo.data.shape_keys.key_blocks:
            for d_ in kb.data: d_.co = fcab(d_.co)
    for v in corpo.data.vertices: v.co = fcab(v.co)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    pos_ = {e.name: (e.head.copy(), e.tail.copy()) for e in arm.edit_bones}
    for e in arm.edit_bones: e.head, e.tail = fcab(pos_[e.name][0]), fcab(pos_[e.name][1])
    for e in arm.edit_bones: e.roll = 0.0
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.context.view_layer.update()
    for o in presos:                                                                      # malha em coordenadas do mundo e o vínculo ao osso refeito
        for v in o.data.vertices: v.co = fcab(Mw[o.name] @ v.co)                              # (o exportador conta com o inverso do osso em repouso)
        pb_ = rig.pose.bones[o.parent_bone]; o.matrix_basis = Matrix.Identity(4)
        o.matrix_parent_inverse = (rig.matrix_world @ pb_.matrix @ Matrix.Translation((0, pb_.length, 0))).inverted()
    corpo.data.update(); bpy.context.view_layer.update()
    print(f'menina: cabeça {S_CAB:.2f}× acima de {Z1C} m; topo {max(v.co.z for v in corpo.data.vertices):.3f} m no quadro')
# ---------------- escala final e dados para o motor (extras do glTF no nó do esqueleto) ----------------
def antes_exportar():
    alt_q = max(v.co.z for v in corpo.data.vertices); alvo = float(OPC['altura']) if 'altura' in OPC else 1.64 if MULHER else 1.22 if CRIANCA else alt_q; s_ = alvo/alt_q
    # o esqueleto fica em escala 1: o exportador do glTF erra a posição dos objetos presos a osso quando o esqueleto tem escala
    # (olhos, cabelo e rabo de cavalo saíam do lugar); o motor aplica 'escala' na raiz do modelo
    rig['perfil'] = PERFIL_P; rig['altura'] = round(alvo, 3); rig['escala'] = round(s_, 5)
    rig['passo'] = round(1.30*s_, 3); rig['passoCorrida'] = round(2.6*s_, 3)                   # a passada encolhe com o corpo (mesma cadência)
    rig['pele'] = '#' + CP['pele']; rig['barba'] = 1.0 if HOMEM and not _JOV else 0.0
    if OPC.get('barba'): rig['barba'] = float(OPC['barba'])                                    # sombra da barba (0 = rosto liso; homem 1)
    if OPC.get('pele'): rig['pele_npc'] = '#' + OPC['pele']                                  # o motor usa este tom em vez do padrão do perfil
    if OPC.get('maquiagem'): rig['maquiagem'] = float(OPC['maquiagem'])
    if OPC.get('sardas'): rig['sardas'] = float(OPC['sardas'])
    if OPC.get('rubor'): rig['rubor'] = float(OPC['rubor'])                                    # rubor natural pintado pelo motor (bochechas, ponta do nariz, orelhas, olheira; 0..1)
    if OPC.get('sob_fios'): rig['sob_fios'] = float(OPC['sob_fios'])                           # sobrancelha de fios desenhados um a um (0..1; 0 = mechas antigas)
    if OPC.get('relevo'): rig['relevo'] = float(OPC['relevo'])
    if OPC.get('idade'): rig['idade'] = float(OPC['idade'])                                    # rugas pintadas pelo motor (0..1)
    if OPC.get('cor_esclera'): rig['esclera'] = '#' + OPC['cor_esclera']                          # o motor usa esta cor no branco do olho                                  # relevo pintado (órbita, nariz, maçã) para luz ambiente
    if OPC.get('olho_vivo'): rig['olho_vivo'] = float(OPC['olho_vivo'])                        # olho com sombra de contato pela margem, degradê no branco, limbo e reflexo macio (motor)
    if OPC.get('sorriso_max'): rig['sorriso_max'] = float(OPC['sorriso_max'])                  # sorriso mais contido (fração da forma 'sorriso')                                  # sardas no nariz e nas bochechas (0..1)                        # maquiagem leve pintada pelo motor (0..1)
    rig['sobrancelha'] = [1.0, 0.0, 0.0, 1.0] if HOMEM else ([0.62, 0.0018, 0.0016, 0.85] if MULHER else [0.58, 0.0012, 0.0012, 0.62])   # grossura, arco a mais, sobe (m), densidade
    if globals().get('PALP'): rig['palpebra'] = PALP
    if globals().get('PALP_C'): rig['palpebra_curva'] = PALP_C
    if MH: rig['sobrancelha'] = [1.0, 0.0, -0.0075, 1.0] if HOMEM else ([0.68, 0.0018, -0.0055, 1.0] if MULHER else [0.68, 0.0012, -0.006, 0.85])
    if OPC.get('sob_q'): rig['sobrancelha_forma'] = [float(x_) for x_ in OPC['sob_q'].split(',')]   # pico do arco, queda da cauda, inclinação, comprimento, início (m), afinamento
    if OPC.get('sob_forma'): rig['sobrancelha'] = [float(x_) for x_ in OPC['sob_forma'].split(',')]   # grossura, arco a mais, sobe (m), densidade   # cabeça do MakeHuman: a faixa caía ~2 cm acima do olho (ar de espanto) → desce 6–7 mm; mulher e menina mais cheias (sumiam)
    if CRIANCA and not MH: rig['cabeca'] = [Z0C, Z1C, S_CAB, round(-YC, 5)]                               # glTF: y = altura, z = −y do Blender
    print(f'escala final {s_:.4f}: {PERFIL_P} com {alvo:.2f} m; passo {rig["passo"]} m/s')
print('MH: vértices', len(corpo.data.vertices), 'altura', round(max(v.co.z for v in corpo.data.vertices), 3), 'ombro', round(ZOMBRO, 3))
# ---------------- cílios de malha (cilios=malha) ----------------
# Tufos finos e afinando presos às margens das pálpebras (medidas no piscar): os de cima saem para fora e curvam para cima,
# mais compridos no canto de fora (puxam o olho para fora); os de baixo são poucos e curtos. Cada cílio gira junto com a sua
# margem em volta do centro do globo nas formas 'piscar_meio' e 'piscar' — o motor pisca todas as malhas que as têm.
if OPC.get('cilios') == 'malha' and _CIL:
    _sC = S_CAB if ((CRIANCA and not MH) or _CAB_J > 0) else 1.0
    _KC = float(OPC.get('cilios_comp', 1.0))
    bmc = bmesh.new(); _kb = {'piscar_meio': [], 'piscar': []}
    def _curva(pts, u):
        if u <= pts[0][0]: return pts[0][1]
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if u <= a1: return b0 + (b1 - b0)*(u - a0)/max(1e-9, a1 - a0)
        return pts[-1][1]
    def _gira(p_, c_, phi):
        d_ = p_ - c_; rho = math.hypot(d_.y, d_.z); th = math.atan2(d_.z, -d_.y) + math.radians(phi)
        return c_ + Vector((d_.x, -rho*math.cos(th), rho*math.sin(th)))
    _ncil = 0; _nfora = 0
    _BVO = {}
    for l_ in 'LR':
        o_ = bpy.data.objects.get('olho2.' + l_)
        if o_: _BVO[l_] = BVHTree.FromPolygons([o_.matrix_world @ v.co for v in o_.data.vertices], [p_.vertices[:] for p_ in o_.data.polygons])
    def _margem(l, c_, r_, u):
        # de cima para baixo, raios de frente (−Y → +Y) em x = centro + u: o primeiro que acerta o globo antes da pele marca a
        # abertura; a borda da pálpebra é o ponto de pele do raio logo acima
        bo = _BVO.get(l)
        if bo is None: return None
        ant = None; z = c_.z + r_*1.05
        while z > c_.z - r_*0.3:
            org = Vector((c_.x + u, c_.y - 0.3, z)); hs = _bvp.ray_cast(org, Vector((0, 1, 0)), 0.6); ho = bo.ray_cast(org, Vector((0, 1, 0)), 0.6)
            if ho[0] is not None and (hs[0] is None or ho[3] < hs[3] - 0.0003): return ant
            ant = hs[0]; z -= 0.00012
        return None
    def _margem_b(l, c_, r_, u):
        # a de baixo: raios de frente de baixo para cima; o primeiro que acerta o globo antes da pele marca a abertura e a borda
        # da pálpebra de baixo é o ponto de pele do raio logo abaixo
        bo = _BVO.get(l)
        if bo is None: return None
        ant = None; z = c_.z - r_*1.05
        while z < c_.z + r_*0.3:
            org = Vector((c_.x + u, c_.y - 0.3, z)); hs = _bvp.ray_cast(org, Vector((0, 1, 0)), 0.6); ho = bo.ray_cast(org, Vector((0, 1, 0)), 0.6)
            if ho[0] is not None and (hs[0] is None or ho[3] < hs[3] - 0.0003): return ant
            ant = hs[0]; z += 0.00012
        return None
    _bvp = BVHTree.FromPolygons([v.co.copy() for v in corpo.data.vertices], [p_.vertices[:] for p_ in corpo.data.polygons]); _DMAX = float(OPC.get('cilios_dist', 0.0))
    for l, (c0, r0, sup, inf) in _CIL.items():
        c_ = fcab(c0) if _sC != 1.0 else c0.copy(); r_ = r0*_sC; fora_s = 1 if c_.x > 0 else -1
        sup_ = [(u*_sC, a) for u, a in sup]; inf_ = [(u*_sC, a) for u, a in inf]
        _abre = max(_curva(sup_, u) - _curva(inf_, u) for u, _a in sup_)
        for cima, pts, n_, lmin, lmax in ((True, sup_, int(OPC.get('cilios_n', 64)), 0.0024, 0.0058), (False, inf_, int(OPC.get('cilios_baixo', 0)), 0.0010, 0.0020)):
            _ARCO = OPC.get('cilios_arco') == '1'
            u0, u1 = pts[0][0], pts[-1][0]; _du = u1 - u0; u0, u1 = (u0 + 0.01*_du, u1 - 0.01*_du) if (_ARCO and cima) else (u0 + 0.04*_du, u1 - 0.07*_du)          # nas pontas a margem medida passa do canto
            if cima and _ARCO:                                                                # arco superior pela borda VISÍVEL (raios de frente): delineado e cílios na mesma linha
                MG = []
                for k_ in range(-60, 61):
                    u = k_/60*r_*1.35; q_ = _margem(l, c_, r_, u)
                    if q_ is not None: MG.append((u, q_))
                if len(MG) < 6: continue
                MG.sort(key=lambda t: t[0]); Lc = [0.0]
                for (ua, pa_), (ub, pb_) in zip(MG, MG[1:]): Lc.append(Lc[-1] + (pb_ - pa_).length)
                def _no_arco(t):                                                                # t 0→1 do canto de dentro ao de fora: (u, ponto, tangente)
                    tt = t if fora_s*(MG[-1][0] - MG[0][0]) > 0 else 1 - t; sL = tt*Lc[-1]
                    j_ = max(0, min(len(MG) - 2, next((j for j in range(len(Lc) - 1) if Lc[j + 1] >= sL), len(MG) - 2)))
                    f_ = (sL - Lc[j_])/max(1e-9, Lc[j_ + 1] - Lc[j_]); ua, pa_ = MG[j_]; ub, pb_ = MG[j_ + 1]
                    return ua + (ub - ua)*f_, pa_.lerp(pb_, f_), (pb_ - pa_).normalized()*(1 if tt == t else -1)
                def _phi(u):
                    tu, tl = _curva(sup_, u), _curva(inf_, u); tm = tl + 0.30*(tu - tl); return -(tu - tm + min(1.0, (tu - tl)/6.0))
                FW = Vector((0, -1, 0)); UP = Vector((0, 0, 1))
                if float(OPC.get('delineado', 0)) > 0:                                            # delineado: fita deitada na pálpebra logo acima da borda; asa no canto de fora
                    NL = 40; anel_ = []
                    for j in range(NL + 7):
                        ext = max(0.0, (j - NL)/6); t = min(1.0, j/NL); u, q_, tg_ = _no_arco(t)
                        if ext > 0: q_ = q_ + tg_*0.0042*_sC*ext + UP*0.0016*_sC*ext*ext
                        esp = (0.00035 + 0.0010*t**2*float(OPC.get('delineado', 1)))*_sC*(1 - ext)
                        b0 = q_ + FW*0.00025*_sC + UP*0.00005*_sC; anel_.append(((b0, b0 + UP*esp + FW*0.0001*_sC), _phi(u)*(1 - ext)))
                    vv = [(bmc.verts.new(b_[0]), bmc.verts.new(b_[1])) for b_, ph_ in anel_]
                    for (a1, b1), (a2, b2) in zip(vv, vv[1:]): bmc.faces.new((a1, b1, b2, a2))
                    for nome_, fr_ in (('piscar_meio', 0.5), ('piscar', 1.0)):
                        for b_, ph_ in anel_: _kb[nome_] += [_gira(b_[0], c_, ph_*fr_), _gira(b_[1], c_, ph_*fr_)]
                if OPC.get('cilios_fio') == '1':                                                  # fios naturais (cilios_fio=1): cada cílio afina da raiz à ponta, comprimentos
                    # variados (curtos no canto de dentro, mais longos do meio para fora), curvam para cima, em grupinhos irregulares e em
                    # duas fileiras desencontradas — de perto não lê como pente; de longe, menos denso, não fecha uma faixa preta
                    rg_ = random.Random(4517 if l == 'L' else 9283); _CV = float(OPC.get('cilios_curva', 1.0)); _GR = float(OPC.get('cilios_grupo', 0.5))
                    ts_ = sorted(0.05 + 0.935*min(1.0, max(0.0, (i + 0.5)/n_ + rg_.uniform(-0.42, 0.42)/n_)) for i in range(n_))   # o cantinho de dentro fica sem fio (sairia sobre o branco)
                    grupos = []; j_ = 0
                    while j_ < n_:                                                                # grupinhos de 2 a 5 fios: as pontas se juntam um pouco
                        k_ = rg_.randint(2, 5); grupos += [(rg_.uniform(-0.12, 0.12), rg_.uniform(-0.10, 0.10))]*k_; j_ += k_
                    for i, tf in enumerate(ts_):
                        u, raiz, tg_ = _no_arco(tf)
                        fil = rg_.random()                                                        # 0 = fileira da frente, 1 = de trás (um pouco mais alta e recuada)
                        raiz = raiz + UP*((-0.00028 + 0.00018*fil)*_sC) + FW*((-0.00012 - 0.00028*fil)*_sC) + tg_*(rg_.uniform(-0.12, 0.12)*0.001*_sC)
                        perf = (0.18 + 0.82*ss_(0.0, 0.62, tf))*(1 - 0.30*ss_(0.90, 1.0, tf))      # comprimento ao longo do olho
                        var_ = (0.55 if rg_.random() < 0.18 else 1.0)*(0.78 + 0.40*rg_.random())    # alguns fios curtos no meio dos longos
                        L_ = (lmin + (lmax - lmin)*perf)*_KC*_sC*var_
                        gl_, gu_ = grupos[i]
                        lado = tg_*(-0.04 + 0.58*tf**1.4 + _GR*gl_ + (1 - _GR)*rg_.uniform(-0.12, 0.12))           # leque: os de dentro tombam de leve para o nariz, os de fora abrem
                        _hn = _bvp.find_nearest(raiz); nS = _hn[1].normalized() if _hn[0] is not None else FW
                        if nS.dot(FW) < 0: nS = -nS
                        nh = Vector((nS.x, nS.y, 0.0)); nh = nh.normalized() if nh.length > 1e-4 else FW
                        sai = FW*0.5 + nh*0.25
                        ki_ = 1 - ss_(0.0, 0.35, tf)                                              # junto ao nariz o fio sobe mais (de frente não some)
                        a0_ = (0.18 + 0.30*ki_ + 0.14*rg_.uniform(-1, 1) + _GR*gu_)                 # subida no começo do fio
                        c0_ = (0.62 + 0.25*rg_.random())*_CV                                       # curvatura: a ponta vira para cima
                        w0 = float(OPC.get('cilios_larg', 0.00062))*_sC*(0.8 + 0.4*rg_.random())*(0.85 + 0.15*tf); fila = []
                        for k in range(7):
                            s_ = k/6; p_ = raiz + sai*(1 - 0.45*ki_)*L_*(s_ - 0.22*c0_*s_*s_) + lado*L_*(0.45*s_ + 0.65*s_*s_) + UP*L_*(a0_*s_ + c0_*s_*s_)   # abre mais na ponta: curva, não vareta
                            hf_ = _bvp.ray_cast(Vector((p_.x, p_.y - 0.3, p_.z)), Vector((0, 1, 0)), 0.6)
                            if hf_[0] is not None and hf_[0].y < p_.y + 0.0002*_sC: p_ = Vector((p_.x, hf_[0].y - 0.0002*_sC, p_.z))
                            w_ = w0*(1 - s_**1.4)**1.1 + 0.000012*_sC; fila.append((p_ - tg_*w_, p_ + tg_*w_))   # afina devagar e acaba em ponta
                        vs = [(bmc.verts.new(a2), bmc.verts.new(b2)) for a2, b2 in fila]
                        for (a1, b1), (a2, b2) in zip(vs, vs[1:]): bmc.faces.new((a1, b1, b2, a2))
                        ph = _phi(u)
                        for nome_, fr_ in (('piscar_meio', 0.5), ('piscar', 1.0)):
                            for a2, b2 in fila: _kb[nome_] += [_gira(a2, c_, ph*fr_), _gira(b2, c_, ph*fr_)]
                        _ncil += 1
                for i in range(0 if OPC.get('cilios_fio') == '1' else n_):                        # cílios: de canto a canto, curtos no de dentro, mais longos e abertos para fora
                    tf = (i + 0.5)/n_; u, raiz, tg_ = _no_arco(min(0.985, max(0.03, tf)))   # um pouco mais denso para fora; começa colado no canto de dentro
                    raiz = raiz + UP*(-0.00025*_sC) + FW*(-0.0002*_sC)                             # a raiz entra atrás da borda (não fica um vão de pele)
                    L_ = (lmin + (lmax - lmin)*(0.35 + 0.65*tf**0.8))*_KC*_sC*(0.5 + 0.5*ss_(0.0, 0.4, tf))*(1 - 0.3*ss_(0.93, 1.0, tf))*(0.85 + 0.3*((i*7919) % 13)/13)
                    lado = tg_*(0.45*tf**2.2)
                    _hn = _bvp.find_nearest(raiz); nS = _hn[1].normalized() if _hn[0] is not None else FW      # normal da pele na raiz: o fio nunca entra na pálpebra
                    if nS.dot(FW) < 0: nS = -nS
                    nh = Vector((nS.x, nS.y, 0.0)); nh = nh.normalized() if nh.length > 1e-4 else FW
                    sai = FW*0.45 + nh*0.25                                                        # só a parte horizontal da normal: afasta da pele sem deitar o fio
                    w0 = float(OPC.get('cilios_larg', 0.00062))*_sC*(1.25 - 0.25*tf); fila = []
                    for k in range(6):
                        s_ = k/5; ki_ = 1 - ss_(0.0, 0.35, tf); p_ = raiz + (sai*(1 - 0.45*ki_) + lado)*L_*s_ + UP*L_*((0.42 + 0.45*ki_)*s_ + 0.6*s_*s_)   # junto ao nariz o fio sobe mais (de frente não some)
                        hf_ = _bvp.ray_cast(Vector((p_.x, p_.y - 0.3, p_.z)), Vector((0, 1, 0)), 0.6)      # pele na frente do fio (pálpebra volumosa junto ao nariz)? traz o fio para a frente dela
                        if hf_[0] is not None and hf_[0].y < p_.y + 0.0002*_sC: p_ = Vector((p_.x, hf_[0].y - 0.0002*_sC, p_.z))
                        w_ = w0*(1 - s_)**0.8 + 0.00004; fila.append((p_ - tg_*w_, p_ + tg_*w_))
                    vs = [(bmc.verts.new(a2), bmc.verts.new(b2)) for a2, b2 in fila]
                    for (a1, b1), (a2, b2) in zip(vs, vs[1:]): bmc.faces.new((a1, b1, b2, a2))
                    ph = _phi(u)
                    for nome_, fr_ in (('piscar_meio', 0.5), ('piscar', 1.0)):
                        for a2, b2 in fila: _kb[nome_] += [_gira(a2, c_, ph*fr_), _gira(b2, c_, ph*fr_)]
                    _ncil += 1
                if OPC.get('mucosa') == '1':
                    # borda das pálpebras = mucosa: faces perto do globo, à frente, viradas para ele (não para fora) — rosadas e úmidas
                    if 'mucosa' not in [m_.name for m_ in corpo.data.materials]: corpo.data.materials.append(mat('mucosa', lin(OPC.get('cor_mucosa', 'C9827C')), 0.28))
                    im_ = [m_.name for m_ in corpo.data.materials].index('mucosa'); nm_ = 0
                    for pg in corpo.data.polygons:
                        cc = pg.center; dv_ = cc - c_; dd = dv_.length
                        if dd > r_*1.16 or dd < r_*0.9 or dv_.y > -0.2*dd: continue
                        if pg.normal.dot(dv_.normalized()) < 0.42: pg.material_index = im_; nm_ += 1
                    # carúncula lacrimal: volume rosado no canto de dentro, entre as pálpebras
                    # encaixe do canto de dentro medido com raios de frente: a abertura mais perto do nariz, sua altura e o globo ali
                    bo_ = _BVO.get(l); sx_ = -fora_s                                              # sentido do nariz em x
                    def _abertura(u):
                        vis = []; z = c_.z + r_*1.0
                        while z > c_.z - r_*1.0:
                            org = Vector((c_.x + u, c_.y - 0.3, z)); hs = _bvp.ray_cast(org, Vector((0, 1, 0)), 0.6); ho = bo_.ray_cast(org, Vector((0, 1, 0)), 0.6)
                            if ho[0] is not None and (hs[0] is None or ho[3] < hs[3] - 0.0003): vis.append((z, ho[0]))
                            z -= 0.0001
                        return vis
                    uc = None
                    for k_ in range(0, 140):                                                      # do nariz para o centro: a primeira coluna em que o globo aparece
                        u = sx_*r_*1.4 - sx_*k_*0.0002
                        if len(_abertura(u)) >= 3: uc = u; break
                    if uc is not None:
                        uc -= sx_*0.0006; ab = _abertura(uc) or _abertura(uc - sx_*0.0006)
                        zt, zb = ab[0][0], ab[-1][0]; gy = min(p_[1].y for p_ in ab)
                        _kk = float(OPC.get('caruncula', 1.0))                                     # tamanho da carúncula (1 = como antes; menor fica recolhida no canto)
                        cen = Vector((c_.x + uc + sx_*0.0004*_sC*(2 - _kk), gy - 0.00035*_sC*_kk, (zt + zb)/2))
                        rz_ = max(0.0006, (zt - zb)/2*0.95)*(0.55 + 0.45*_kk)
                        bmk = bmesh.new(); bmesh.ops.create_uvsphere(bmk, u_segments=14, v_segments=10, radius=1.0)
                        for v_ in bmk.verts: v_.co = cen + Vector((v_.co.x*0.0011*_sC*_kk, v_.co.y*0.0007*_sC*_kk, v_.co.z*rz_))
                        mek = bpy.data.meshes.new('caruncula.' + l); bmk.to_mesh(mek); bmk.free(); obk = bpy.data.objects.new('caruncula.' + l, mek); cena.collection.objects.link(obk)
                        mek.materials.append(mat('caruncula', lin(OPC.get('cor_caruncula', 'D98C8A')), 0.22))
                        for pg in mek.polygons: pg.use_smooth = True
                        obk.parent = rig; obk.parent_type = 'BONE'; obk.parent_bone = 'cabeca'
                        obk.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
                        print(f'carúncula {l}: canto em u={uc*1000:+.1f} mm, abertura {(zt - zb)*1000:.1f} mm')
                    print(f'mucosa {l}: {nm_} faces da borda das pálpebras; carúncula no canto de dentro')
                continue
            if cima and float(OPC.get('delineado', 0)) > 0:                                   # delineado: fita escura deitada na pálpebra, engrossa e sobe no canto de fora
                fo = u1 if fora_s*(u1 - u0) > 0 else u0; dentro_ = u0 if fo == u1 else u1; NL = 24; anel_ = []
                for j in range(NL + 5):
                    if j <= NL: u = dentro_ + (fo - dentro_)*j/NL; ext = 0.0
                    else: ext = (j - NL)/4; u = fo + fora_s*0.0035*_sC*ext
                    tf = min(1.0, abs(u - dentro_)/max(1e-6, abs(fo - dentro_)))
                    au = _curva(sup_, max(min(u, max(u0, u1)), min(u0, u1))) + 0.6 - float(OPC.get('cilios_desce', 0))*0.8
                    tu, tl = _curva(sup_, u), _curva(inf_, u); tm = tl + 0.30*(tu - tl); sobra = min(1.0, (tu - tl)/6.0)
                    phi = -(tu - tm + sobra)*(1 - ext)
                    rr = r_*1.012; esp = (0.0004 + 0.0011*tf**2*float(OPC.get('delineado', 1)))*_sC
                    bordas = []
                    for da in (0.0, math.degrees(esp/rr)):
                        ar = math.radians(au + da + 9.0*ext*ext); rho = math.sqrt(max(1e-8, rr*rr - u*u))
                        bordas.append(c_ + Vector((u, -rho*math.cos(ar), rho*math.sin(ar))) + Vector((0, 0, 0.0016*_sC*ext*ext)))
                    if ext >= 1.0: bordas[1] = bordas[0].copy()
                    anel_.append((bordas, phi))
                vv = [(bmc.verts.new(b_[0]), bmc.verts.new(b_[1])) for b_, ph_ in anel_]
                for (a1, b1), (a2, b2) in zip(vv, vv[1:]): bmc.faces.new((a1, b1, b2, a2))
                for nome_, fr_ in (('piscar_meio', 0.5), ('piscar', 1.0)):
                    for b_, ph_ in anel_: _kb[nome_] += [_gira(b_[0], c_, ph_*fr_), _gira(b_[1], c_, ph_*fr_)]
            for i in range(n_):
                t_ = (i + 0.5)/n_; u = u0 + (u1 - u0)*t_; tf = t_ if fora_s*(u1 - u0) > 0 else 1 - t_   # 0 junto ao nariz → 1 no canto de fora
                if not cima and (tf < 0.25): continue
                if not cima and _ARCO:                                                            # com cilios_arco, os de baixo nascem na borda VISTA da pálpebra de baixo
                    if tf > 0.97 or tf < 0.3 or ((i*5413) % 7) == 0: continue                     # (na esfera do globo ficavam soltos, 1–2 mm abaixo dela); alguns faltam: fileira irregular
                    if OPC.get('cilios_fio') == '1' and ((i*3301) % 5) in (1, 3): continue                # fios naturais: menos ainda, espaçados sem ritmo
                    u += (u1 - u0)/n_*0.45*((((i*7907) % 11)/11) - 0.5)                         # espaçamento irregular
                    mg_ = _margem_b(l, c_, r_, u)
                    if mg_ is None: continue
                    tu, tl = _curva(sup_, u), _curva(inf_, u); tm = tl + 0.30*(tu - tl); sobra = min(1.0, (tu - tl)/6.0)
                    FWb = Vector((0, -1, 0)); UPb = Vector((0, 0, 1))
                    raiz = mg_ + UPb*(0.00012*_sC) + FWb*(-0.00015*_sC)
                    L_ = (lmin + (lmax - lmin)*ss_(0.25, 0.8, tf))*_KC*_sC*(1 - 0.35*ss_(0.88, 0.97, tf))*(0.8 + 0.4*((i*7919) % 13)/13)
                    lado = Vector((fora_s, 0, 0))*(0.15 + 0.55*tf**2 + 0.25*((((i*3571) % 9)/9) - 0.5))
                    cai = 0.22 + 0.22*(((i*6007) % 5)/5)                                          # quanto o fio desce: varia de um para outro
                    w0 = float(OPC.get('cilios_larg_baixo', 0.00024))*_sC; fila = []
                    _FIO = OPC.get('cilios_fio') == '1'
                    if _FIO:                                                                      # fios naturais: os de baixo são uma sugestão — finos, mais compridos e caídos para baixo
                        L_ *= 1.1*(0.6 + 0.8*((i*4231) % 7)/7); cai = 0.45 + 0.30*(((i*6007) % 5)/5); w0 *= 0.8 + 0.4*((i*2741) % 5)/5   # e para fora (de frente não viram tracinhos)
                    for k in range(7 if _FIO else 5):
                        s_ = k/(6 if _FIO else 4); p_ = raiz + (FWb*(0.45 if _FIO else 0.8) + lado)*L_*s_ - UPb*L_*(cai*s_ + 0.25*s_*s_)
                        hf_ = _bvp.ray_cast(Vector((p_.x, p_.y - 0.3, p_.z)), Vector((0, 1, 0)), 0.6)  # pele na frente do fio: traz para a frente dela
                        if hf_[0] is not None and hf_[0].y < p_.y + 0.00015*_sC: p_ = Vector((p_.x, hf_[0].y - 0.00015*_sC, p_.z))
                        w_ = (w0*(1 - s_**1.4)**1.1 + 0.000012*_sC) if _FIO else (w0*(1 - s_)**0.8 + 0.00003); fila.append((p_ - Vector((1, 0, 0))*w_, p_ + Vector((1, 0, 0))*w_))
                    vs = [(bmc.verts.new(a2), bmc.verts.new(b2)) for a2, b2 in fila]
                    for (a1, b1), (a2, b2) in zip(vs, vs[1:]): bmc.faces.new((a1, b1, b2, a2))
                    phi = tm - tl + sobra
                    for nome_, fr_ in (('piscar_meio', 0.5), ('piscar', 1.0)):
                        for a2, b2 in fila: _kb[nome_] += [_gira(a2, c_, phi*fr_), _gira(b2, c_, phi*fr_)]
                    _ncil += 1; continue
                if cima and tf < float(OPC.get('cilios_ini', 0.0)): continue                       # canto de dentro: sem cílio (a margem medida ali é incerta e o fio sai solto sobre o branco)
                tu, tl = _curva(sup_, u), _curva(inf_, u); tm = tl + 0.30*(tu - tl); sobra = min(1.0, (tu - tl)/6.0)
                if (tu - tl) < 0.45*_abre and not (_ARCO and cima): continue                      # canto: a margem já desceu, o cílio sairia solto (com cilios_arco a raiz é presa na pele)
                a_ = (_curva(pts, u) + ((0.4 - float(OPC.get('cilios_desce', 0))) if cima else -0.4)) + 2.5*(((i*7907) % 11)/11 - 0.5)*(1 if cima else 0)
                rr = r_*1.02; rho = math.sqrt(max(1e-8, rr*rr - u*u)); ar = math.radians(a_)
                raiz = c_ + Vector((u, -rho*math.cos(ar), rho*math.sin(ar)))
                if _DMAX > 0:                                                                     # raiz longe da pálpebra (por cima do branco do olho): o fio sairia solto
                    _hp = _bvp.find_nearest(raiz)
                    if _hp[0] is None or _hp[3] > _DMAX: _nfora += 1; continue
                if _ARCO and cima:                                                                # arco inteiro: a raiz é a borda VISÍVEL da pálpebra (raio de frente: último ponto de pele antes do globo)
                    mg_ = _margem(l, c_, r_, u)
                    if mg_ is None: continue
                    raiz = mg_ + Vector((0, -0.0002*_sC, 0.0001*_sC))
                nrm = (raiz - c_).normalized(); cima_v = Vector((0, 0, 1 if cima else -1))
                L_ = (lmin + (lmax - lmin)*(math.sin(math.pi*min(1.0, tf*1.15))**0.6*0.55 + 0.45*tf**1.3))*_KC*_sC*(0.85 + 0.3*((i*7919) % 13)/13)
                if _ARCO and cima: L_ *= (0.35 + 0.65*ss_(0.0, 0.2, tf))*(1 - 0.3*ss_(0.92, 1.0, tf))   # curtos no canto de dentro, afinando na ponta de fora
                lado = Vector((fora_s, 0, 0))*(0.55*tf**1.5)
                tg = Vector((1, 0, 0)).cross(nrm).normalized() if False else Vector((1, 0, 0))
                w0 = (float(OPC.get('cilios_larg', 0.00062)) if cima else 0.0004)*_sC
                fila = []
                for k in range(5):
                    s_ = k/4
                    p_ = raiz + (nrm*0.55 + lado)*L_*s_ + cima_v*L_*(0.35*s_ + 0.75*s_*s_)
                    w_ = w0*(1 - s_)**0.8 + 0.00004
                    fila.append((p_ - tg*w_, p_ + tg*w_))
                vs = []
                for a2, b2 in fila: vs.append((bmc.verts.new(a2), bmc.verts.new(b2)))
                for (a1, b1), (a2, b2) in zip(vs, vs[1:]): bmc.faces.new((a1, b1, b2, a2))
                phi = -(tu - tm + sobra) if cima else (tm - tl + sobra)
                for nome_, fr_ in (('piscar_meio', 0.5), ('piscar', 1.0)):
                    for a2, b2 in fila: _kb[nome_] += [_gira(a2, c_, phi*fr_), _gira(b2, c_, phi*fr_)]
                _ncil += 1
    mec = bpy.data.meshes.new('cilios'); bmc.to_mesh(mec); bmc.free()
    obc = bpy.data.objects.new('cilios', mec); cena.collection.objects.link(obc)
    Mcil = mat('cilios', lin(OPC.get('cor_cilios', '1C1410')), 0.55); Mcil.use_backface_culling = False; mec.materials.append(Mcil)
    for pg in mec.polygons: pg.use_smooth = True
    obc.shape_key_add(name='Basis', from_mix=False)
    for nome_ in ('piscar_meio', 'piscar'):
        sk_ = obc.shape_key_add(name=nome_, from_mix=False)
        for i, co_ in enumerate(_kb[nome_]): sk_.data[i].co = co_
    obc.parent = rig; obc.parent_type = 'BONE'; obc.parent_bone = 'cabeca'
    obc.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()
    print(f'cílios: {_nfora} raízes longe da pálpebra descartadas; {_ncil} tufos de malha ({len(mec.vertices)} vértices) com as formas de piscar')
if OPC.get('extra'):                                                                      # acessórios e cores (extra.py)
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), OPC['extra'])).read())

# ---------------- animação, diagnóstico, prévia e exportação: mesma parte do humano_blender.py ----------------
fonte = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'humano_blender.py')).read()
tail = fonte[fonte.index('# ---------------- animações ----------------'):]
# ajustes da passada para esta malha (quadril mais largo, antebraço pendendo à frente): braço mais aberto e balanço menor
for de, para in (("ABRE = -7", "ABRE = -5; ABRE_P = -3.5   # abertura extra do braço: andando / parado (a base já abre ~2°)"),
                 ("'braco.L': (0, 0, ABRE), 'braco.R': (0, 0, -ABRE)", "'braco.L': (0, 0, ABRE_P), 'braco.R': (0, 0, -ABRE_P)"),
                 ("BRACO_AMP = 22; ANTEBRACO_BASE = -14; ANTEBRACO_EXTRA = 16", "BRACO_AMP = 16; ANTEBRACO_BASE = -8; ANTEBRACO_EXTRA = 14")):
    assert de in tail, de; tail = tail.replace(de, para)
assert '# ---------------- exporta ----------------' in tail
tail = tail.replace('# ---------------- exporta ----------------', '# ---------------- exporta ----------------\nantes_exportar()')
exec(tail)

# ---------------- texturas como data: dentro do GLB (a página publicada bloqueia blob: e createImageBitmap) ----------------
import json as _json, struct as _struct, base64 as _b64
def glb_imagens_data(caminho):
    f = open(caminho, 'rb').read(); cl = _struct.unpack('<I', f[12:16])[0]; js = _json.loads(f[20:20 + cl])
    bl = _struct.unpack('<I', f[20 + cl:24 + cl])[0]; binc = f[28 + cl:28 + cl + bl]; n = 0
    for im in js.get('images', []):
        if 'bufferView' in im:
            bv = js['bufferViews'][im.pop('bufferView')]; dados = binc[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
            im['uri'] = f"data:{im.pop('mimeType', 'image/png')};base64," + _b64.b64encode(dados).decode(); n += 1
    jb = _json.dumps(js, separators=(',', ':')).encode(); jb += b' '*((4 - len(jb) % 4) % 4)
    out = _struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(binc)) + _struct.pack('<II', len(jb), 0x4E4F534A) + jb + _struct.pack('<II', len(binc), 0x004E4942) + binc
    open(caminho, 'wb').write(out); print(f'texturas como data: {n}')
glb_imagens_data(saida)
