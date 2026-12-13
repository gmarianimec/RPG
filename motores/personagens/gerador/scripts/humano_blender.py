"""Humano próprio para a maquete: corpo contínuo (Skin + Subdivision), roupa por região, cabeça com rosto e cabelo,
esqueleto com nomes, pesos automáticos, animações 'andar' (cinemática inversa, pé preso ao chão, 1,3 m/s), 'correr' (trote
de 2,6 m/s com fase de voo) e 'parado'
(troca de peso), 'sentar' e 'embarcar'. Exporta GLB (Y para cima,
frente em +Z do glTF, pés em y = 0, 1,75 m).
Uso: /tmp/bl/bin/python humano_blender.py saida.glb [previa.png]"""
import bpy, bmesh, math, sys
from mathutils import Vector

saida = sys.argv[1] if len(sys.argv) > 1 else '/tmp/humano.glb'
previa = sys.argv[2] if len(sys.argv) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
cena = bpy.context.scene

# ---------------- corpo: grafo de pontos com espessura (Blender: Z para cima, frente = -Y) ----------------
P = {  # nome: (x, y, z, raio_x, raio_y)
    'pelve': (0, 0.005, 0.96, 0.150, 0.105), 'cintura': (0, 0.0, 1.10, 0.135, 0.095), 'peito': (0, -0.01, 1.29, 0.165, 0.110),
    'ombros': (0, 0.0, 1.42, 0.132, 0.088), 'pesc': (0, 0.014, 1.475, 0.066, 0.061), 'pesc2': (0, 0.004, 1.535, 0.058, 0.055),
    'pesc3': (0, -0.004, 1.585, 0.052, 0.050),   # dentro da cabeça: o pescoço entra na base do crânio (sem emenda visível)
}
for s, lado in ((1, 'L'), (-1, 'R')):
    P.update({
        f'clav.{lado}': (s*0.105, 0.008, 1.442, 0.074, 0.062),   # clavícula/trapézio: rampa suave do pescoço ao ombro
        f'ombro.{lado}': (s*0.208, 0.002, 1.405, 0.060, 0.056),
        f'delt.{lado}': (s*0.221, 0.006, 1.335, 0.055, 0.054),                 # deltoide: afina do ombro para o braço
        f'cotov.{lado}': (s*0.225, 0.015, 1.13, 0.043, 0.041), f'pulso.{lado}': (s*0.235, -0.005, 0.885, 0.030, 0.024),
        f'mao.{lado}': (s*0.238, -0.008, 0.835, 0.022, 0.036), f'palma.{lado}': (s*0.241, -0.01, 0.80, 0.017, 0.034),
        f'calc.{lado}': (s*0.095, 0.05, 0.045, 0.036, 0.034),
        f'quadril.{lado}': (s*0.090, 0.0, 0.905, 0.090, 0.090), f'joelho.{lado}': (s*0.095, -0.005, 0.50, 0.056, 0.058),
        f'tornoz.{lado}': (s*0.095, 0.02, 0.085, 0.040, 0.042), f'pe.{lado}': (s*0.098, -0.11, 0.035, 0.045, 0.040),
    })
arestas = [('pelve', 'cintura'), ('cintura', 'peito'), ('peito', 'ombros'), ('ombros', 'pesc'), ('pesc', 'pesc2'), ('pesc2', 'pesc3')]
for l in 'LR':
    arestas += [('ombros', f'clav.{l}'), (f'clav.{l}', f'ombro.{l}'), (f'ombro.{l}', f'delt.{l}'), (f'delt.{l}', f'cotov.{l}'),  (f'cotov.{l}', f'pulso.{l}'), (f'pulso.{l}', f'mao.{l}'),
                ('pelve', f'quadril.{l}'), (f'quadril.{l}', f'joelho.{l}'), (f'joelho.{l}', f'tornoz.{l}'), (f'tornoz.{l}', f'pe.{l}')]
DEDOS = [(-0.030, 0.076), (-0.010, 0.084), (0.010, 0.079), (0.028, 0.066)]   # (y na palma, comprimento): indicador → mínimo; ~2 cm entre eixos
for s, l in ((1, 'L'), (-1, 'R')):
    for k, (yd, cp) in enumerate(DEDOS):
        P[f'd{k}a.{l}'] = (s*0.242, -0.01 + yd, 0.775, 0.0080, 0.0088)                 # nó do dedo
        P[f'd{k}b.{l}'] = (s*0.233, -0.01 + yd - 0.003, 0.775 - cp*0.48, 0.0074, 0.0080)  # meio: curva para a palma
        P[f'd{k}c.{l}'] = (s*0.215, -0.01 + yd - 0.006, 0.775 - cp*0.9, 0.0062, 0.0066)  # ponta: relaxada, ~25° no total
        arestas += [(f'palma.{l}', f'd{k}a.{l}'), (f'd{k}a.{l}', f'd{k}b.{l}'), (f'd{k}b.{l}', f'd{k}c.{l}')]
    P[f'pol1.{l}'] = (s*0.231, -0.040, 0.812, 0.0105, 0.0105); P[f'pol2.{l}'] = (s*0.226, -0.049, 0.775, 0.0088, 0.0088)   # polegar: base abaixo do pulso,
    P[f'pol3.{l}'] = (s*0.222, -0.052, 0.748, 0.0072, 0.0072)                                                                 # desce junto ao indicador
    arestas += [(f'mao.{l}', f'palma.{l}'), (f'palma.{l}', f'pol1.{l}'), (f'pol1.{l}', f'pol2.{l}'), (f'pol2.{l}', f'pol3.{l}'), (f'tornoz.{l}', f'calc.{l}')]
nomes = list(P)
me = bpy.data.meshes.new('corpo'); me.from_pydata([P[n][:3] for n in nomes], [(nomes.index(a), nomes.index(b)) for a, b in arestas], [])
corpo = bpy.data.objects.new('corpo', me); cena.collection.objects.link(corpo)
bpy.context.view_layer.objects.active = corpo; corpo.select_set(True)
sk = corpo.modifiers.new('pele', 'SKIN'); sk.use_smooth_shade = True; sk.branch_smoothing = 0.6
for i, n in enumerate(nomes):
    rx, ry = P[n][3], P[n][4]; me.skin_vertices[0].data[i].radius = (rx, ry)
me.skin_vertices[0].data[nomes.index('pelve')].use_root = True
sub = corpo.modifiers.new('liso', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
bpy.ops.object.modifier_apply(modifier='pele'); bpy.ops.object.modifier_apply(modifier='liso')
bpy.ops.object.shade_smooth()

# ---------------- materiais ----------------
def mat(nome, cor, rug=0.7, met=0.0):
    m = bpy.data.materials.new(nome); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*cor, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = met; return m
def lin(h):  # hex sRGB → linear
    c = [int(h[i:i + 2], 16)/255 for i in (0, 2, 4)]; return tuple((v/12.92) if v <= 0.04045 else ((v + 0.055)/1.055)**2.4 for v in c)
M = {'pele': mat('pele', lin('C68E6A'), 0.55), 'camisa': mat('camisa', lin('3C6E8F'), 0.85), 'calca': mat('calca', lin('2E3A4F'), 0.8),
     'tenis': mat('tenis', lin('ECEAE5'), 0.5), 'sola': mat('sola', lin('2A2A2A'), 0.8), 'cabelo': mat('cabelo', lin('2B1D14'), 0.6),
     'olho': mat('olho', lin('F4F2EE'), 0.3), 'iris': mat('iris', lin('3E2B1F'), 0.2), 'cinto': mat('cinto', lin('3A2A1E'), 0.45), 'boca': mat('boca', lin('9A5A50'), 0.5), 'pupila': mat('pupila', lin('101010'), 0.2)}
for k in ('pele', 'camisa', 'calca', 'tenis', 'sola', 'cinto'): corpo.data.materials.append(M[k])
idx = {k: i for i, k in enumerate(('pele', 'camisa', 'calca', 'tenis', 'sola', 'cinto'))}
bm = bmesh.new(); bm.from_mesh(corpo.data)             # cortes exatos nas divisas da roupa: bordas retas, sem escadinha
for zc0 in (0.03, 0.13, 1.035, 1.06, 1.29, 1.49):
    g2 = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g2, plane_co=(0, 0, zc0), plane_no=(0, 0, 1))
bm.to_mesh(corpo.data); bm.free()
for pol in corpo.data.polygons:                       # roupa por região (centro da face)
    x, y, z = pol.center; ax = abs(x)
    braco = ax > 0.165 and z > 0.66                   # braços (e dedos, que descem até ~0,69 m) ficam fora do tronco e das pernas
    if braco: m = 'camisa' if z > 1.29 else 'pele'   # manga curta até ~1,29 m; antebraço e mão de pele
    elif z < 0.03: m = 'sola'
    elif z < 0.13: m = 'tenis'
    elif z < 1.035: m = 'calca'
    elif z < 1.06: m = 'cinto'
    elif z < 1.49: m = 'camisa'
    else: m = 'pele'
    pol.material_index = idx[m]

# ---------------- cabeça (rígida, presa ao osso da cabeça) ----------------
def esfera(nome, r, loc, esc=(1, 1, 1), m='pele', seg=32, anel=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=anel, radius=r, location=loc); o = bpy.context.active_object; o.name = nome
    o.scale = esc; bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); o.data.materials.append(M[m]); return o
zc = 1.645
cab = esfera('cabeca', 0.098, (0, 0, zc), (0.92, 1.0, 1.12))
bm = bmesh.new(); bm.from_mesh(cab.data)                  # mandíbula mais estreita e queixo para frente
for v in bm.verts:
    dz = v.co.z - zc
    if dz < -0.02: f = 1 - min(1, (-dz - 0.02)/0.09)*0.28; v.co.x *= f; v.co.y = v.co.y*f + (-0.012 if v.co.y < 0 else 0)*min(1, (-dz)/0.1)
bm.to_mesh(cab.data); bm.free()
nariz = esfera('nariz', 0.016, (0, -0.095, zc - 0.012), (0.75, 1.1, 1.35))
orelhas = [esfera(f'orelha.{l}', 0.022, (s*0.088, 0.004, zc - 0.005), (0.4, 0.8, 1.2)) for s, l in ((1, 'L'), (-1, 'R'))]
olhos = [esfera(f'olho.{l}', 0.0135, (s*0.034, -0.083, zc + 0.012), (1.15, 0.7, 0.75), 'olho', 16, 8) for s, l in ((1, 'L'), (-1, 'R'))]
iris = [esfera(f'iris.{l}', 0.0068, (s*0.034, -0.0925, zc + 0.012), (1, 0.5, 1), 'iris', 12, 6) for s, l in ((1, 'L'), (-1, 'R'))]
palp = [esfera(f'palpebra.{l}', 0.0142, (s*0.034, -0.0815, zc + 0.0155), (1.18, 0.72, 0.5)) for s, l in ((1, 'L'), (-1, 'R'))]   # pálpebra superior
pup = [esfera(f'pupila.{l}', 0.0032, (s*0.034, -0.0962, zc + 0.012), (1, 0.4, 1), 'pupila', 10, 5) for s, l in ((1, 'L'), (-1, 'R'))]
boca = esfera('boca', 0.017, (0, -0.088, zc - 0.045), (1.15, 0.25, 0.22), 'boca', 12, 6)
sobr = [esfera(f'sobrancelha.{l}', 0.017, (s*0.036, -0.089, zc + 0.036), (1.1, 0.22, 0.18), 'cabelo', 12, 6) for s, l in ((1, 'L'), (-1, 'R'))]
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=0.106, location=(0, 0.006, zc + 0.012))   # cabelo: calota
cabelo = bpy.context.active_object; cabelo.name = 'cabelo'; cabelo.scale = (0.95, 1.05, 1.1); bpy.ops.object.transform_apply(scale=True)
bm = bmesh.new(); bm.from_mesh(cabelo.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -0.09, zc + 0.075), plane_no=Vector((0, 0.16, 0.19)).normalized(), clear_inner=True)   # linha do cabelo: testa → nuca
bm.to_mesh(cabelo.data); bm.free(); bpy.ops.object.shade_smooth()
sol = cabelo.modifiers.new('esp', 'SOLIDIFY'); sol.thickness = 0.012; bpy.ops.object.modifier_apply(modifier='esp'); cabelo.data.materials.append(M['cabelo'])
pecas_cabeca = [cab, nariz, *orelhas, *olhos, *iris, *palp, *pup, boca, *sobr, cabelo]
bpy.ops.object.select_all(action='DESELECT')
for o in pecas_cabeca: o.select_set(True)
bpy.context.view_layer.objects.active = cab; bpy.ops.object.join(); cab.name = 'cabeca'
cab.location.y -= 0.015   # cabeça projetada à frente do pescoço (o pescoço entra na base do crânio, mais para trás)

# ---------------- esqueleto com nomes ----------------
arm = bpy.data.armatures.new('esqueleto'); rig = bpy.data.objects.new('esqueleto', arm); cena.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
def osso(nome, a, b, pai=None, conecta=False):
    e = arm.edit_bones.new(nome); e.head = Vector(a); e.tail = Vector(b)
    if pai: e.parent = arm.edit_bones[pai]; e.use_connect = conecta
    return e
osso('quadris', (0, 0, 0.93), (0, 0, 1.04)); osso('coluna', (0, 0, 1.04), (0, 0, 1.24), 'quadris'); osso('peito', (0, 0, 1.24), (0, 0, 1.45), 'coluna', True)
osso('pescoco', (0, 0, 1.45), (0, 0, 1.55), 'peito', True); osso('cabeca', (0, 0, 1.55), (0, 0, 1.76), 'pescoco', True)
for s, l in ((1, 'L'), (-1, 'R')):
    osso(f'clavicula.{l}', (s*0.03, 0, 1.43), (s*0.19, 0, 1.415), 'peito')
    osso(f'braco.{l}', (s*0.195, 0, 1.415), (s*0.225, 0.015, 1.13), f'clavicula.{l}', True)
    osso(f'antebraco.{l}', (s*0.225, 0.015, 1.13), (s*0.235, -0.005, 0.885), f'braco.{l}', True)
    osso(f'mao.{l}', (s*0.235, -0.005, 0.885), (s*0.238, -0.012, 0.73), f'antebraco.{l}', True)
    osso(f'coxa.{l}', (s*0.09, 0, 0.905), (s*0.095, -0.005, 0.50), 'quadris')
    osso(f'canela.{l}', (s*0.095, -0.005, 0.50), (s*0.095, 0.02, 0.085), f'coxa.{l}', True)
    osso(f'pe.{l}', (s*0.095, 0.02, 0.085), (s*0.098, -0.14, 0.03), f'canela.{l}', True)
bpy.ops.object.mode_set(mode='OBJECT')
# corpo com pesos automáticos; cabeça rígida no osso da cabeça
bpy.ops.object.select_all(action='DESELECT'); corpo.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
cab.parent = rig; cab.parent_type = 'BONE'; cab.parent_bone = 'cabeca'
cab.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones['cabeca'].matrix @ __import__('mathutils').Matrix.Translation((0, rig.pose.bones['cabeca'].length, 0))).inverted()

# ---------------- animações ----------------
cena.render.fps = 30
def chave(acao_nome, quadros, poses, ciclo=True):
    rig.animation_data_create(); ac = bpy.data.actions.new(acao_nome); rig.animation_data.action = ac
    for f, pose in poses:
        for pb in rig.pose.bones:                     # todos os ossos em todo quadro-chave: parado não herda a pose da passada
            pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
            pb.keyframe_insert('rotation_euler', frame=f); pb.keyframe_insert('location', frame=f)
        for nome, (rx, ry, rz) in pose.get('rot', {}).items():
            pb = rig.pose.bones[nome]; pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz)); pb.keyframe_insert('rotation_euler', frame=f)
        for nome, loc in pose.get('loc', {}).items():
            pb = rig.pose.bones[nome]; pb.location = loc; pb.keyframe_insert('location', frame=f)
    tr = rig.animation_data.nla_tracks.new(); tr.name = acao_nome; tr.strips.new(acao_nome, 1, ac); rig.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    return ac
# ---------------- caminhada por cinemática inversa (ciclo de 30 quadros a 30 q/s = 1,0 s; passada de 1,30 m → 1,3 m/s) ----------------
# Apoio: o pé fica PRESO ao chão (no referencial da pessoa o chão corre para trás a 1,3 m/s) e rola em três tempos —
# calcanhar (toca com a ponta 16° para cima), pé chato e antepé: o calcanhar sobe girando na articulação dos dedos, que
# ficam chatos no chão (osso 'dedos', onde o tênis dobra). A pelve fica na maior altura em que as duas pernas de apoio
# alcançam o pé e a da frente dobra o joelho como na marcha normal (Winter); balança para o lado do apoio, gira com a
# perna que avança e cai do lado em balanço. Balanço: trajetória do tornozelo e inclinação do pé tiradas dos ângulos
# normais (coxa, joelho, tornozelo), emendadas sem salto na saída dos dedos e no toque, com folga mínima de 1,2 cm entre
# o solado e o chão; o joelho sai da cinemática inversa, apontando para a frente.
ABRE = -7   # braço afastado do tronco (sinal conferido no DIAG: |x da mão| não diminui)
BRACO_AMP = 22; ANTEBRACO_BASE = -14; ANTEBRACO_EXTRA = 16
NQ = 30; PASSADA = 1.30; LARG_PASSO = 0.12; ABRE_PE = 7.0   # 30 q/s: 1,0 s por passada dupla (120 passos/min) → 1,3 m/s, a velocidade do modo andar
AVANCO_TOQUE = 0.28    # tornozelo à frente do quadril no toque do calcanhar (m)
PE_TOQUE = 16.0; PE_SAIDA = -60.0   # inclinação do pé no toque e na saída dos dedos (graus, + = ponta para cima)
PE_CHATO = 0.10; CALC_SOBE = 0.40; SAIDA = 0.60; FOLGA_PE = 0.012; DORSI_MAX = 7.0   # fases do apoio (fração do ciclo) e folga no balanço (m)
def curva(pts, u):                                                                     # Catmull-Rom periódica (u em 0–1)
    u %= 1.0; n = len(pts)
    for k in range(n - 1):
        if pts[k][0] <= u <= pts[k + 1][0]: break
    (u0, p1), (u1, p2) = pts[k], pts[k + 1]; p0 = pts[k - 1][1] if k > 0 else pts[-2][1]; p3 = pts[k + 2][1] if k + 2 < n else pts[1][1]
    t = (u - u0)/max(1e-9, u1 - u0)
    return 0.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (-p0 + 3*p1 - 3*p2 + p3)*t**3)
# marcha normal: coxa em relação à vertical (o ângulo do quadril menos a anteversão da pelve, ~10°), joelho e tornozelo (+ = dorsiflexão)
COXA_N = [(0, 22), (0.10, 20), (0.20, 12), (0.30, 3), (0.40, -6), (0.50, -13), (0.56, -14), (0.60, -11), (0.65, -4), (0.70, 6), (0.75, 15), (0.80, 21), (0.85, 24), (0.90, 24.5), (0.95, 23.5), (1.0, 22)]
JOELHO_N = [(0, 4), (0.06, 11), (0.13, 16), (0.22, 11), (0.32, 4), (0.40, 3), (0.46, 7), (0.53, 18), (0.60, 37), (0.66, 54), (0.72, 61), (0.78, 57), (0.84, 44), (0.90, 21), (0.95, 8), (1.0, 4)]
TORNOZ_N = [(0, 0), (0.06, -6), (0.12, -3), (0.25, 4), (0.40, 9), (0.46, 10), (0.52, 4), (0.57, -6), (0.62, -16), (0.66, -17), (0.72, -8), (0.78, -1), (0.86, 2), (0.94, 1.5), (1.0, 0)]
def suave(x): x = max(0.0, min(1.0, x)); return x*x*(3 - 2*x)
def borra(vals, sig):                                                                  # média gaussiana periódica (sig em amostras)
    n = len(vals); r = int(3*sig) + 1; ws = [math.exp(-0.5*(k/sig)**2) for k in range(-r, r + 1)]; s = sum(ws)
    return [sum(vals[(i + k) % n]*w for k, w in zip(range(-r, r + 1), ws))/s for i in range(n)]
PUNHO_FLEXAO = 12.0; PUNHO_ATRASO = 7.0   # graus: a mão pende solta, palma para a coxa; andando, vem atrás do braço
def punho(nome, flexao, atraso):
    """rotação local da mão a partir de giros no mundo: flexão em torno de +Y (palma para a coxa: + na esquerda) e atraso em
    torno de +X (+ = mão para trás), no referencial de repouso do osso"""
    B3 = rig.data.bones[nome].matrix_local.to_3x3()
    R = Matrix.Rotation(math.radians(atraso), 3, 'X') @ Matrix.Rotation(math.radians(flexao), 3, 'Y')
    return (B3.inverted() @ R @ B3).to_euler('XYZ')
def gerar_andar():
    B = rig.data.bones; DOWN = Vector((0, 0, -1)); FWD = Vector((0, -1, 0)); DEDOS = 'dedos.L' in B
    pel0 = B['quadris'].head_local.copy(); RX = lambda a: Matrix.Rotation(math.radians(a), 3, 'X'); RZ = lambda a: Matrix.Rotation(math.radians(a), 3, 'Z')
    med = {}
    for l in 'LR':
        sg = 1 if l == 'L' else -1
        hip = B[f'coxa.{l}'].head_local.copy(); kn = B[f'canela.{l}'].head_local.copy(); an = B[f'pe.{l}'].head_local.copy(); mt = B[f'pe.{l}'].tail_local.copy()
        sap = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('tenis') and o.name.endswith(l)]
        vs = [o.matrix_world @ v.co for o in sap for v in o.data.vertices]
        if vs:
            zb = min(v.z for v in vs); sola = [v.copy() for v in vs if v.z < zb + 0.02]
            calc = Vector((an.x, max(v.y for v in vs if v.z < zb + 0.004), zb))
        else:                                                                            # boneco sem tênis: solado aproximado
            zb = 0.0; calc = Vector((an.x, an.y + 0.06, 0.0)); sola = [Vector((an.x + dx, an.y + 0.06 - k*0.0125, 0.0)) for k in range(22) for dx in (-0.03, 0.0, 0.03)]
        d = mt - an; yaw0 = math.degrees(math.atan2(d.x, -d.y))                            # o pé já vem um pouco aberto no repouso
        med[l] = dict(hip=hip, an=an, mt=mt, L1=(kn - hip).length, L2=(an - kn).length, hoff=hip - pel0, calc=calc, yaw0=yaw0, yaw=sg*ABRE_PE,
                      r_calc=calc - an, r_mt=mt - an, tras=[p - an for p in sola if p.y >= mt.y or not DEDOS], dedos=[p - mt for p in sola if p.y < mt.y and DEDOS],
                      X=sg*LARG_PASSO/2, zb=zb)
    L1 = med['L']['L1']; L2 = med['L']['L2']
    def O(l, phi): m = med[l]; return RZ(m['yaw']) @ RX(-phi) @ RZ(-m['yaw0'])            # orientação do pé (+ = ponta para cima), com a abertura da passada
    def rola(l, F, phi):                                                                 # calcanhar rolando: o ponto mais baixo do solado (média suave) toca o chão
        m = med[l]; Of = O(l, phi); O0 = O(l, 0); zs = [(Of @ v).z for v in m['tras']]; z0 = min(zs)
        ws = [math.exp(-(z - z0)/0.0006) for z in zs]; sw = sum(ws)
        v = sum((v_*w for v_, w in zip(m['tras'], ws)), Vector())/sw                        # ponto de contato (no pé)
        g = F + O0 @ v; g.z = 0.0                                                          # onde esse ponto está no chão com o pé chato
        return g - Of @ v + Vector((0, 0, (sum(z*w for z, w in zip(zs, ws))/sw) - z0))*0  # tornozelo
    for l in 'LR':
        m = med[l]; F = Vector((m['X'], 0.0, m['an'].z - m['zb']))                          # tornozelo com o pé chato (solado no chão)
        m['F0'] = F + Vector((0, pel0.y - AVANCO_TOQUE - rola(l, F, PE_TOQUE).y, 0))       # no toque, tornozelo AVANCO_TOQUE à frente da pelve
    print(f'MARCHA: coxa {L1:.3f} m, canela {L2:.3f} m, tornozelo {med["L"]["an"].z:.3f} m acima do chão, calcanhar→dedos {abs(med["L"]["r_calc"].y - med["L"]["r_mt"].y):.3f} m, '
          f'pés no repouso x={med["L"]["an"].x:+.3f}/{med["R"]["an"].x:+.3f} abertos {med["L"]["yaw0"]:+.1f}°/{med["R"]["yaw0"]:+.1f}°, dedos {"sim" if DEDOS else "não"}')
    def apoio(l, u):                                                                     # tornozelo, inclinação do pé e dos dedos no apoio
        m = med[l]; av = Vector((0, PASSADA*u, 0))                                        # o chão anda para trás (frente = −Y)
        F = m['F0'] + av
        if u < PE_CHATO: phi = PE_TOQUE*(1 - suave(u/PE_CHATO)); return rola(l, F, phi), phi, phi
        if u < CALC_SOBE: return F, 0.0, 0.0
        x = (u - CALC_SOBE)/(SAIDA - CALC_SOBE); phi = PE_SAIDA*x**1.7                     # calcanhar sobe girando nos dedos, que ficam chatos
        M = F + O(l, 0) @ m['r_mt']
        return M - O(l, phi) @ m['r_mt'], phi, (0.0 if DEDOS else phi)
    FASE = {'L': 0.0, 'R': 0.5}
    def L_joelho(k): return math.sqrt(L1*L1 + L2*L2 + 2*L1*L2*math.cos(math.radians(k)))
    def pelve(t):                                                                        # deslocamento lateral, rotação e queda da pelve
        lat = 0.020*math.sin(2*math.pi*(t - 0.08))                                         # pende para o pé de apoio (esquerdo em 0–0,6)
        gira = -4.0*math.cos(2*math.pi*t)                                                  # quadril esquerdo à frente no toque esquerdo (+Z leva +X para trás)
        queda = 3.5*math.sin(2*math.pi*(t + 0.05))                                         # lado em balanço desce, mais logo depois da saída dos dedos
        return lat, gira, queda
    def quadris_mundo(t, dz):
        lat, gira, queda = pelve(t); R = (Matrix.Rotation(math.radians(gira), 4, 'Z') @ Matrix.Rotation(math.radians(-queda), 4, 'Y'))
        c = pel0 + Vector((lat, 0, dz)); return {l: c + (R @ med[l]['hoff'].to_4d()).to_3d() for l in 'LR'}, R, c
    # altura da pelve numa grade fina: limite rígido (toda perna de apoio alcança o pé com o joelho ≥ 2°) e alvo (a perna da
    # frente dobra como na marcha normal); suaviza sem passar do limite
    NF = 240; alvo, teto = [], []
    for i in range(NF):
        t = i/NF; H, _, _ = quadris_mundo(t, 0.0); so, ha = [], []
        for l in 'LR':
            u = (t - FASE[l]) % 1.0
            if u <= SAIDA:
                A = apoio(l, u)[0]; h = H[l]; d2 = (A.x - h.x)**2 + (A.y - h.y)**2
                ha.append(A.z + math.sqrt(max(0.0, L_joelho(2.0)**2 - d2)) - h.z)
                if u <= 0.5: so.append(A.z + math.sqrt(max(0.0, L_joelho(curva(JOELHO_N, u))**2 - d2)) - h.z)
        teto.append(min(ha) - 0.0005); alvo.append(min(so + ha))
    dzs = alvo[:]
    for sig in (6, 6, 4, 3): dzs = [min(a, b) for a, b in zip(borra(dzs, sig), teto)]
    print('MARCHA pelve (alvo → final, cm) por 1/10:', [(round(alvo[i]*100, 1), round(dzs[i]*100, 1)) for i in range(0, NF, NF//10)])
    print(f'MARCHA: pelve sobe e desce {(max(dzs) - min(dzs))*100:.1f} cm (de {min(dzs)*100:+.1f} a {max(dzs)*100:+.1f} cm do repouso)')
    def em(vals, t): x = (t % 1.0)*NF; f = int(math.floor(x)) % NF; a = x - math.floor(x); return vals[f]*(1 - a) + vals[(f + 1) % NF]*a
    def ik(h, A, polo):                                                                  # joelho no plano de hip→tornozelo e do polo (para a frente)
        d = A - h; L = min(d.length, L1 + L2 - 1e-4); dn = d.normalized()
        a = (L1*L1 + L*L - L2*L2)/(2*L1*L); a = max(-1.0, min(1.0, a)); lado = dn.cross(polo).normalized(); frente = lado.cross(dn).normalized()
        k = h + dn*(L1*a) + frente*(L1*math.sqrt(max(0.0, 1 - a*a))); return k, h + dn*L, lado
    def fk(h, u):                                                                        # tornozelo e inclinação do pé pelos ângulos normais
        th = curva(COXA_N, u); kn = curva(JOELHO_N, u); be = curva(TORNOZ_N, u)
        return h + rot_lat(DOWN, th)*L1 + rot_lat(DOWN, th - kn)*L2, (th - kn) + be
    def rot_lat(v, ang):                                                                 # gira no plano sagital (+ = ponta para cima)
        a = math.radians(ang); return Vector((v.x, v.y*math.cos(a) + v.z*math.sin(a), -v.y*math.sin(a) + v.z*math.cos(a)))
    def zbaixo(l, A, p, tq):                                                             # ponto mais baixo do solado
        m = med[l]; Of = O(l, p); Ot = O(l, tq); M = A + Of @ m['r_mt']
        z1 = min((A + Of @ v).z for v in m['tras']); z2 = min((M + Ot @ v).z for v in m['dedos']) if m['dedos'] else z1
        return min(z1, z2)
    # balanço numa grade fina: normal + emenda (posição e inclinação) + folga; o joelho sai da cinemática inversa
    BAL = {}
    for l in 'LR':
        uTO = SAIDA; tTO = (FASE[l] + uTO) % 1.0; tHS = FASE[l]
        A0, p0, q0 = apoio(l, uTO); h0 = quadris_mundo(tTO, em(dzs, tTO))[0][l]; An0, pn0 = fk(h0, uTO)
        A1, p1, q1 = apoio(l, 0.0); h1 = quadris_mundo(tHS, em(dzs, tHS))[0][l]; An1, pn1 = fk(h1, 1.0)
        dA0 = A0 - An0; dA1 = A1 - An1; tau0 = q0 - p0                                     # dedos dobrados na saída voltam ao normal no começo do balanço
        amostras = []; n = 96; z0_ = []
        for i in range(n + 1):
            s = i/n; u = uTO + (1 - uTO)*s; t = (FASE[l] + u) % 1.0; w = suave(s)
            h = quadris_mundo(t, em(dzs, t))[0][l]; An, pn = fk(h, u)
            A = An + dA0*(1 - w) + dA1*w; A.x = A0.x*(1 - w) + A1.x*w
            p = pn + (p0 - pn0)*(1 - w) + (p1 - pn1)*w; tq = p + tau0*(1 - suave(s/0.25)) + (q1 - p1)*w
            c = max(FOLGA_PE*suave(s/0.12)*suave((0.90 - s)/0.20), 0.006*min(1.0, (1 - s)/0.08)); falta = c - zbaixo(l, A, p, tq); dp = 0.0   # o calcanhar desce ao chão só no toque
            if falta > 0:                                                                  # primeiro levanta a ponta do pé (até DORSI_MAX), depois a perna
                dzdp = (zbaixo(l, A, p + 1.0, tq + 1.0) - zbaixo(l, A, p, tq))
                if dzdp > 1e-5: dp = min(DORSI_MAX, falta/dzdp)
            amostras.append([u, A, p, tq, dp, c]); z0_.append(c - falta)
        dps = [a[4] for a in amostras]
        dps = [max(dps[max(0, i - 3):i + 4]) for i in range(len(dps))]
        for _ in range(3): dps = [0.0] + [(dps[i - 1] + 2*dps[i] + dps[i + 1])/4 for i in range(1, len(dps) - 1)] + [0.0]
        for a, d_ in zip(amostras, dps): a[2] += d_; a[3] += d_; a[4] = max(0.0, a[5] - zbaixo(l, a[1], a[2], a[3]))
        sobe = [a[4] for a in amostras]
        sobe = [max(sobe[max(0, i - 3):i + 4]) for i in range(len(sobe))]                 # alarga e suaviza a correção (sem degrau)
        for _ in range(3): sobe = [0.0] + [(sobe[i - 1] + 2*sobe[i] + sobe[i + 1])/4 for i in range(1, len(sobe) - 1)] + [0.0]
        for a, s_ in zip(amostras, sobe): a[1] = a[1] + Vector((0, 0, s_))
        BAL[l] = amostras
        if l == 'L': print('MARCHA balanço (u, solado normal cm, +ponta°, +perna cm):', [(round(a[0], 2), round(z0_[i]*100, 1), round(dps[i], 1), round(sobe[i]*100, 1)) for i, a in enumerate(amostras) if i % 8 == 0])
        zz = [zbaixo(l, a[1], a[2], a[3]) for a in amostras[n//5:4*n//5]]
        print(f'MARCHA balanço {l}: folga com a ponta {max(dps):.1f}° mais erguida e a perna até {max(sobe)*100:.1f} cm mais alta; solado no meio do balanço a {min(zz)*100:.1f} cm do chão')
    def estado(l, t):                                                                    # quadril, joelho, tornozelo, orientação do pé e dos dedos
        H, R, c = quadris_mundo(t, em(dzs, t)); h = H[l]; u = (t - FASE[l]) % 1.0; polo = FWD
        if u <= SAIDA: A, p, tq = apoio(l, u)
        else:
            am = BAL[l]; x = (u - SAIDA)/(1 - SAIDA)*(len(am) - 1); i = min(len(am) - 2, int(x)); a = x - i
            A = am[i][1].lerp(am[i + 1][1], a); p = am[i][2]*(1 - a) + am[i + 1][2]*a; tq = am[i][3]*(1 - a) + am[i + 1][3]*a
        k, A2, lado = ik(h, A, polo)
        return h, k, A2, O(l, p), O(l, tq), lado
    # ---------------- grava: todos os ossos, todo quadro (ciclo fechado: último quadro = primeiro) ----------------
    rig.animation_data_create(); ac = bpy.data.actions.new('andar'); rig.animation_data.action = ac
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
    def orienta(nome, cabeca, eixoY, eixoX=None, Orot=None):                               # pose do osso no espaço da armadura
        pb = rig.pose.bones[nome]; R0 = pb.bone.matrix_local.to_3x3()
        if Orot is not None: R = Orot @ R0
        else:
            Y = eixoY.normalized(); X = (eixoX - Y*eixoX.dot(Y)).normalized()
            if X.dot(R0.col[0]) < 0: X = -X
            Z = X.cross(Y); R = Matrix((X, Y, Z)).transposed()
        M = R.to_4x4(); M.translation = cabeca; pb.matrix = M; bpy.context.view_layer.update()
    diag = []
    for f in range(NQ + 1):
        t = (f % NQ)/NQ; dz = em(dzs, t)
        for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
        bpy.context.view_layer.update()
        H, R, c = quadris_mundo(t, dz); bq = rig.data.bones['quadris']
        M = R @ bq.matrix_local.to_3x3().to_4x4(); M.translation = c; rig.pose.bones['quadris'].matrix = M; bpy.context.view_layer.update()
        lat, gira, queda = pelve(t)
        s = math.cos(2*math.pi*t)                                                          # +1: perna esquerda à frente
        tronco = {'coluna': (2, -gira*0.4, -queda*0.5), 'peito': (1, -gira*1.1, -queda*0.4), 'cabeca': (-2, gira*0.3, 0)}   # tronco gira contra a pelve e compensa a queda (ombros quase nivelados)
        braco = {'braco.L': (BRACO_AMP*s, 0, ABRE), 'braco.R': (-BRACO_AMP*s, 0, -ABRE),
                 'antebraco.L': (ANTEBRACO_BASE - ANTEBRACO_EXTRA*max(0, -s), 0, 0), 'antebraco.R': (ANTEBRACO_BASE - ANTEBRACO_EXTRA*max(0, s), 0, 0)}
        for nome, (rx, ry, rz) in list(tronco.items()) + list(braco.items()):
            pb = rig.pose.bones[nome]; pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        for l in 'LR':                                                                     # punho solto: dobra um pouco para a coxa e a mão vem atrás do braço
            sgl = 1 if l == 'L' else -1; atraso = PUNHO_ATRASO*math.sin(2*math.pi*t)*sgl
            rig.pose.bones[f'mao.{l}'].rotation_euler = punho(f'mao.{l}', PUNHO_FLEXAO*sgl, atraso)
        bpy.context.view_layer.update()
        reg = {'t': t}
        for l in 'LR':
            h, k, A, Of, Ot, lado = estado(l, t)
            orienta(f'coxa.{l}', h, k - h, lado); orienta(f'canela.{l}', k, A - k, lado); orienta(f'pe.{l}', A, None, Orot=Of)
            if DEDOS: orienta(f'dedos.{l}', A + Of @ med[l]['r_mt'], None, Orot=Ot)
            reg[l] = (round(math.degrees(math.atan2(-(k - h).y, -(k - h).z)), 1), round(math.degrees((k - h).angle(A - k)), 1))
        diag.append(reg)
        for pb in rig.pose.bones:
            pb.keyframe_insert('rotation_euler', frame=f + 1); pb.keyframe_insert('location', frame=f + 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    tr = rig.animation_data.nla_tracks.new(); tr.name = 'andar'; tr.strips.new('andar', 1, ac); rig.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    print('MARCHA (coxa°, joelho°) esquerda por 1/10 de ciclo:', [diag[i]['L'] for i in range(0, NQ + 1, NQ//10)])
    # ---------------- parado (4 s, 30 q/s): pés plantados um pouco abertos, joelhos destravados e o peso passando devagar
    # de uma perna para a outra — a pelve vai para o lado da perna que carrega e cai do outro, que dobra o joelho ----------------
    ac2 = bpy.data.actions.new('parado'); rig.animation_data.action = ac2; bpy.ops.object.mode_set(mode='POSE')
    NP = 120; ABRE_PARADO = 8.0; MEIA_BASE = 0.095
    def Op(l): return RZ((1 if l == 'L' else -1)*ABRE_PARADO) @ RZ(-med[l]['yaw0'])
    AP = {l: Vector(((1 if l == 'L' else -1)*MEIA_BASE, med[l]['an'].y, med[l]['an'].z - med[l]['zb'])) for l in 'LR'}
    def pelve_p(t): return 0.010*math.sin(2*math.pi*t), 0.8*math.sin(2*math.pi*t + 1.0), 1.2*math.sin(2*math.pi*t)   # lateral, giro, queda
    def quadris_p(t, dz):
        lat, gira, queda = pelve_p(t); R = (Matrix.Rotation(math.radians(gira), 4, 'Z') @ Matrix.Rotation(math.radians(-queda), 4, 'Y'))
        c = pel0 + Vector((lat, 0, dz)); return {l: c + (R @ med[l]['hoff'].to_4d()).to_3d() for l in 'LR'}, R, c
    joelhos = []
    for f in range(NP + 1):
        t = (f % NP)/NP; H0, _, _ = quadris_p(t, 0.0)
        lim = [AP[l].z + math.sqrt(max(0.0, L_joelho(3.0)**2 - (AP[l].x - H0[l].x)**2 - (AP[l].y - H0[l].y)**2)) - H0[l].z for l in 'LR']
        dz = min(lim) - 0.003*math.log(sum(math.exp(-(v - min(lim))/0.003) for v in lim))   # mínimo suave: a perna mais esticada manda
        for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
        bpy.context.view_layer.update()
        H, R, c = quadris_p(t, dz); bq = rig.data.bones['quadris']
        M = R @ bq.matrix_local.to_3x3().to_4x4(); M.translation = c; rig.pose.bones['quadris'].matrix = M; bpy.context.view_layer.update()
        lat, gira, queda = pelve_p(t); resp = math.sin(2*math.pi*t*2)                     # respira duas vezes por ciclo
        rot = {'coluna': (0, -gira*0.5, -queda*0.6), 'peito': (1.2*resp, -gira*0.4, -queda*0.35), 'cabeca': (0, 2*math.sin(2*math.pi*t), 0)}
        rot.update({'braco.L': (0, 0, ABRE), 'braco.R': (0, 0, -ABRE), 'antebraco.L': (-8, 0, 0), 'antebraco.R': (-8, 0, 0)})
        for nome, (rx, ry, rz) in rot.items():
            pb = rig.pose.bones[nome]; pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        for l in 'LR':
            sgl = 1 if l == 'L' else -1; rig.pose.bones[f'mao.{l}'].rotation_euler = punho(f'mao.{l}', (PUNHO_FLEXAO + 2*math.sin(2*math.pi*t + 0.7*sgl))*sgl, 2.0*sgl)
        bpy.context.view_layer.update(); jj = []
        for l in 'LR':
            h = H[l]; k, A, lado = ik(h, AP[l], FWD)
            orienta(f'coxa.{l}', h, k - h, lado); orienta(f'canela.{l}', k, A - k, lado); orienta(f'pe.{l}', A, None, Orot=Op(l))
            if DEDOS: orienta(f'dedos.{l}', A + Op(l) @ med[l]['r_mt'], None, Orot=Op(l))
            jj.append(math.degrees((k - h).angle(A - k)))
        joelhos.append(jj)
        for pb in rig.pose.bones:
            pb.keyframe_insert('rotation_euler', frame=f + 1); pb.keyframe_insert('location', frame=f + 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    tr = rig.animation_data.nla_tracks.new(); tr.name = 'parado'; tr.strips.new('parado', 1, ac2); rig.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    print(f'PARADO: pés a ±{MEIA_BASE:.3f} m abertos {ABRE_PARADO:.0f}°; joelhos de {min(min(j) for j in joelhos):.1f}° a {max(max(j) for j in joelhos):.1f}°')
    return ac
from mathutils import Matrix, Euler
gerar_andar()

# ---------------- corrida (trote de 2,6 m/s, a velocidade do Shift no modo andar): ciclo de 21 quadros a 30 q/s = 0,70 s
# (171 passos/min), passada de 1,82 m. Não é a caminhada acelerada: há fase de voo (cada pé no chão só 36% do ciclo), a pelve
# fica MAIS BAIXA no meio do apoio (o joelho absorve ~44°) e sobe no voo; o pé toca quase debaixo do corpo (20 cm à frente),
# com o calcanhar só um pouco antes (8°); no balanço o calcanhar sobe até perto do glúteo (joelho ~100°) e a coxa vai a ~45°;
# tronco ~8° à frente, cotovelos a ~90° com o ombro de 20° à frente a 30° atrás (balançar 35° à frente leva a mão
# além do rosto, gesto de quem empurra), base estreita (pés quase na linha do meio).
NQ_C = 21; PASSADA_C = 1.82; LARG_C = 0.05; ABRE_PE_C = 5.0; AVANCO_C = 0.20
PE_TOQUE_C = 8.0; PE_SAIDA_C = -42.0; PE_CHATO_C = 0.06; CALC_SOBE_C = 0.20; SAIDA_C = 0.36
BRACO_C = 25.0; BRACO_MEIO_C = 5.0; ABRE_C = -14.0; COTOVELO_C = 88.0; COTOVELO_AMP_C = 8.0   # ombro: 20° à frente, 30° atrás (a mão não passa da frente do peito)
COXA_C = [(0, 24), (0.10, 15), (0.20, 2), (0.30, -10), (0.36, -15), (0.44, -12), (0.55, 6), (0.65, 26), (0.74, 40), (0.82, 44), (0.90, 37), (0.96, 29), (1.0, 24)]
JOELHO_C = [(0, 20), (0.08, 33), (0.16, 40), (0.26, 33), (0.33, 28), (0.36, 27), (0.45, 44), (0.55, 76), (0.65, 100), (0.72, 96), (0.80, 72), (0.88, 40), (0.95, 24), (1.0, 20)]
TORNOZ_C = [(0, 4), (0.12, 20), (0.24, 12), (0.36, -24), (0.45, -18), (0.55, -4), (0.65, 6), (0.80, 9), (0.92, 6), (1.0, 4)]
def gerar_correr():
    B = rig.data.bones; DOWN = Vector((0, 0, -1)); FWD = Vector((0, -1, 0)); DEDOS = 'dedos.L' in B
    pel0 = B['quadris'].head_local.copy(); RX = lambda a: Matrix.Rotation(math.radians(a), 3, 'X'); RZ = lambda a: Matrix.Rotation(math.radians(a), 3, 'Z')
    med = {}
    for l in 'LR':
        sg = 1 if l == 'L' else -1
        hip = B[f'coxa.{l}'].head_local.copy(); kn = B[f'canela.{l}'].head_local.copy(); an = B[f'pe.{l}'].head_local.copy(); mt = B[f'pe.{l}'].tail_local.copy()
        sap = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('tenis') and o.name.endswith(l)]
        vs = [o.matrix_world @ v.co for o in sap for v in o.data.vertices]
        if vs: zb = min(v.z for v in vs); sola = [v.copy() for v in vs if v.z < zb + 0.02]
        else: zb = 0.0; sola = [Vector((an.x + dx, an.y + 0.06 - k*0.0125, 0.0)) for k in range(22) for dx in (-0.03, 0.0, 0.03)]
        d = mt - an; yaw0 = math.degrees(math.atan2(d.x, -d.y))
        med[l] = dict(hip=hip, an=an, mt=mt, L1=(kn - hip).length, L2=(an - kn).length, hoff=hip - pel0, yaw0=yaw0, yaw=sg*ABRE_PE_C,
                      r_mt=mt - an, tras=[p - an for p in sola if p.y >= mt.y or not DEDOS], dedos=[p - mt for p in sola if p.y < mt.y and DEDOS],
                      X=sg*LARG_C/2, zb=zb)
    L1 = med['L']['L1']; L2 = med['L']['L2']
    def O(l, phi): m = med[l]; return RZ(m['yaw']) @ RX(-phi) @ RZ(-m['yaw0'])
    def rola(l, F, phi):
        m = med[l]; Of = O(l, phi); O0 = O(l, 0); zs = [(Of @ v).z for v in m['tras']]; z0 = min(zs)
        ws = [math.exp(-(z - z0)/0.0006) for z in zs]; sw = sum(ws); v = sum((v_*w for v_, w in zip(m['tras'], ws)), Vector())/sw
        g = F + O0 @ v; g.z = 0.0; return g - Of @ v
    for l in 'LR':
        m = med[l]; F = Vector((m['X'], 0.0, m['an'].z - m['zb']))
        m['F0'] = F + Vector((0, pel0.y - AVANCO_C - rola(l, F, PE_TOQUE_C).y, 0))
    def apoio(l, u):
        m = med[l]; F = m['F0'] + Vector((0, PASSADA_C*u, 0))
        if u < PE_CHATO_C: phi = PE_TOQUE_C*(1 - suave(u/PE_CHATO_C)); return rola(l, F, phi), phi, phi
        if u < CALC_SOBE_C: return F, 0.0, 0.0
        x = (u - CALC_SOBE_C)/(SAIDA_C - CALC_SOBE_C); phi = PE_SAIDA_C*x**1.5; M = F + O(l, 0) @ m['r_mt']
        return M - O(l, phi) @ m['r_mt'], phi, (0.0 if DEDOS else phi)
    FASE = {'L': 0.0, 'R': 0.5}
    def L_joelho(k): return math.sqrt(L1*L1 + L2*L2 + 2*L1*L2*math.cos(math.radians(k)))
    def pelve(t):                                                                        # lateral, giro, queda (lado em balanço desce no apoio)
        return 0.010*math.sin(2*math.pi*(t + 0.07)), -6.0*math.cos(2*math.pi*(t - 0.02)), 5.0*math.sin(2*math.pi*(t + 0.07))
    def quadris_mundo(t, dz):
        lat, gira, queda = pelve(t); R = (Matrix.Rotation(math.radians(gira), 4, 'Z') @ Matrix.Rotation(math.radians(-queda), 4, 'Y'))
        c = pel0 + Vector((lat, 0, dz)); return {l: c + (R @ med[l]['hoff'].to_4d()).to_3d() for l in 'LR'}, R, c
    # pelve: no apoio, a altura em que a perna de apoio alcança o pé com o joelho da corrida (mais dobrado no meio); no voo,
    # arco balístico entre a saída e o toque seguinte; suaviza sem passar do limite (joelho ≥ 6° na perna de apoio)
    NF = 210; alvo, teto = [None]*NF, [1.0]*NF
    for i in range(NF):
        t = i/NF; H, _, _ = quadris_mundo(t, 0.0)
        for l in 'LR':
            u = (t - FASE[l]) % 1.0
            if u <= SAIDA_C:
                A = apoio(l, u)[0]; h = H[l]; d2 = (A.x - h.x)**2 + (A.y - h.y)**2
                z_ = A.z + math.sqrt(max(0.0, L_joelho(curva(JOELHO_C, u))**2 - d2)) - h.z
                alvo[i] = z_ if alvo[i] is None else min(alvo[i], z_)
                teto[i] = min(teto[i], A.z + math.sqrt(max(0.0, L_joelho(6.0)**2 - d2)) - h.z - 0.0005)
    print('CORRIDA alvo da pelve (cm) por 1/14 de ciclo:', [round(alvo[i]*100, 1) if alvo[i] is not None else None for i in range(0, NF, NF//14)])
    voo = int(round((0.5 - SAIDA_C)*NF)); Tvoo = (0.5 - SAIDA_C)*NQ_C/30.0; arco = 9.81*Tvoo*Tvoo/8
    cheio = alvo[:]
    for i in range(NF):
        if alvo[i] is None:
            a = i
            while alvo[a % NF] is None: a -= 1
            b = i
            while alvo[b % NF] is None: b += 1
            s_ = (i - a)/(b - a); cheio[i] = alvo[a % NF]*(1 - s_) + alvo[b % NF]*s_ + 4*arco*s_*(1 - s_)
    alvo = cheio
    dzs = alvo[:]
    for sig in (1.5, 1.0): dzs = [min(a, b) for a, b in zip(borra(dzs, sig), teto)]
    print(f'CORRIDA: pelve sobe e desce {(max(dzs) - min(dzs))*100:.1f} cm (de {min(dzs)*100:+.1f} a {max(dzs)*100:+.1f} cm do repouso); voo {Tvoo*1000:.0f} ms, arco {arco*100:.1f} cm')
    def em(vals, t): x = (t % 1.0)*NF; f = int(math.floor(x)) % NF; a = x - math.floor(x); return vals[f]*(1 - a) + vals[(f + 1) % NF]*a
    def ik(h, A, polo):
        d = A - h; L = min(d.length, L1 + L2 - 1e-4); dn = d.normalized()
        a = (L1*L1 + L*L - L2*L2)/(2*L1*L); a = max(-1.0, min(1.0, a)); lado = dn.cross(polo).normalized(); frente = lado.cross(dn).normalized()
        k = h + dn*(L1*a) + frente*(L1*math.sqrt(max(0.0, 1 - a*a))); return k, h + dn*L, lado
    def rot_lat(v, ang): a = math.radians(ang); return Vector((v.x, v.y*math.cos(a) + v.z*math.sin(a), -v.y*math.sin(a) + v.z*math.cos(a)))
    def fk(h, u):
        th = curva(COXA_C, u); kn = curva(JOELHO_C, u); be = curva(TORNOZ_C, u)
        return h + rot_lat(DOWN, th)*L1 + rot_lat(DOWN, th - kn)*L2, (th - kn) + be
    def zbaixo(l, A, p, tq):
        m = med[l]; Of = O(l, p); Ot = O(l, tq); M = A + Of @ m['r_mt']
        z1 = min((A + Of @ v).z for v in m['tras']); z2 = min((M + Ot @ v).z for v in m['dedos']) if m['dedos'] else z1
        return min(z1, z2)
    BAL = {}
    for l in 'LR':                                                                       # balanço: ângulos da corrida emendados na saída e no toque
        uTO = SAIDA_C; tTO = (FASE[l] + uTO) % 1.0; tHS = FASE[l]
        A0, p0, q0 = apoio(l, uTO); h0 = quadris_mundo(tTO, em(dzs, tTO))[0][l]; An0, pn0 = fk(h0, uTO)
        A1, p1, q1 = apoio(l, 0.0); h1 = quadris_mundo(tHS, em(dzs, tHS))[0][l]; An1, pn1 = fk(h1, 1.0)
        dA0 = A0 - An0; dA1 = A1 - An1; tau0 = q0 - p0; am = []; n = 84
        for i in range(n + 1):
            s_ = i/n; u = uTO + (1 - uTO)*s_; t = (FASE[l] + u) % 1.0; w = suave(s_)
            h = quadris_mundo(t, em(dzs, t))[0][l]; An, pn = fk(h, u)
            A = An + dA0*(1 - w) + dA1*w; A.x = A0.x*(1 - w) + A1.x*w
            p = pn + (p0 - pn0)*(1 - w) + (p1 - pn1)*w; tq = p + tau0*(1 - suave(s_/0.25)) + (q1 - p1)*w
            c = max(0.015*suave(s_/0.10)*suave((0.92 - s_)/0.15), 0.004*min(1.0, (1 - s_)/0.06)); falta = c - zbaixo(l, A, p, tq)
            am.append([u, A + Vector((0, 0, max(0.0, falta))), p, tq, max(0.0, falta)])
        sobe = [a[4] for a in am]; sobe = [max(sobe[max(0, i - 3):i + 4]) for i in range(len(sobe))]
        for _ in range(3): sobe = [0.0] + [(sobe[i - 1] + 2*sobe[i] + sobe[i + 1])/4 for i in range(1, len(sobe) - 1)] + [0.0]
        for a, s2 in zip(am, sobe): a[1] = a[1] - Vector((0, 0, a[4])) + Vector((0, 0, s2))
        BAL[l] = am
        zz = [zbaixo(l, a[1], a[2], a[3]) for a in am[n//6:5*n//6]]
        print(f'CORRIDA balanço {l}: correção até {max(sobe)*100:.1f} cm; solado no balanço a ≥ {min(zz)*100:.1f} cm do chão; calcanhar sobe a {max((a[1] + O(l, a[2]) @ med[l]["tras"][0]).z for a in am)*100:.0f} cm')
    def estado(l, t):
        H, R, c = quadris_mundo(t, em(dzs, t)); h = H[l]; u = (t - FASE[l]) % 1.0
        if u <= SAIDA_C: A, p, tq = apoio(l, u)
        else:
            am = BAL[l]; x = (u - SAIDA_C)/(1 - SAIDA_C)*(len(am) - 1); i = min(len(am) - 2, int(x)); a = x - i
            A = am[i][1].lerp(am[i + 1][1], a); p = am[i][2]*(1 - a) + am[i + 1][2]*a; tq = am[i][3]*(1 - a) + am[i + 1][3]*a
        k, A2, lado = ik(h, A, FWD); return h, k, A2, O(l, p), O(l, tq), lado
    rig.animation_data_create(); ac = bpy.data.actions.new('correr'); rig.animation_data.action = ac
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
    def orienta(nome, cabeca, eixoY, eixoX=None, Orot=None):
        pb = rig.pose.bones[nome]; R0 = pb.bone.matrix_local.to_3x3()
        if Orot is not None: R = Orot @ R0
        else:
            Y = eixoY.normalized(); X = (eixoX - Y*eixoX.dot(Y)).normalized()
            if X.dot(R0.col[0]) < 0: X = -X
            Z = X.cross(Y); R = Matrix((X, Y, Z)).transposed()
        M = R.to_4x4(); M.translation = cabeca; pb.matrix = M; bpy.context.view_layer.update()
    diag = []
    for f in range(NQ_C + 1):
        t = (f % NQ_C)/NQ_C; dz = em(dzs, t)
        for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
        bpy.context.view_layer.update()
        H, R, c = quadris_mundo(t, dz); bq = rig.data.bones['quadris']
        M = R @ bq.matrix_local.to_3x3().to_4x4(); M.translation = c; rig.pose.bones['quadris'].matrix = M; bpy.context.view_layer.update()
        lat, gira, queda = pelve(t); s = math.cos(2*math.pi*(t - 0.04))                    # +1: perna esquerda à frente (braço esquerdo atrás)
        tronco = {'coluna': (5, -gira*0.5, -queda*0.5), 'peito': (4, -gira*1.4, -queda*0.4), 'cabeca': (-8, gira*0.5, 0)}   # inclinado à frente; ombros giram contra a pelve; olhar nivelado
        braco = {'braco.L': (BRACO_MEIO_C + BRACO_C*s, 0, ABRE_C), 'braco.R': (BRACO_MEIO_C - BRACO_C*s, 0, -ABRE_C),
                 'antebraco.L': (-COTOVELO_C + COTOVELO_AMP_C*s, 0, 0), 'antebraco.R': (-COTOVELO_C - COTOVELO_AMP_C*s, 0, 0)}   # cotovelo mais fechado com o braço à frente
        for nome, (rx, ry, rz) in list(tronco.items()) + list(braco.items()):
            pb = rig.pose.bones[nome]; pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        for l in 'LR':
            sgl = 1 if l == 'L' else -1; rig.pose.bones[f'mao.{l}'].rotation_euler = punho(f'mao.{l}', 8.0*sgl, 0.0)
        bpy.context.view_layer.update()
        reg = {'t': t, 'dz': dz}
        for l in 'LR':
            h, k, A, Of, Ot, lado = estado(l, t)
            orienta(f'coxa.{l}', h, k - h, lado); orienta(f'canela.{l}', k, A - k, lado); orienta(f'pe.{l}', A, None, Orot=Of)
            if DEDOS: orienta(f'dedos.{l}', A + Of @ med[l]['r_mt'], None, Orot=Ot)
            reg[l] = (round(math.degrees(math.atan2(-(k - h).y, -(k - h).z)), 1), round(math.degrees((k - h).angle(A - k)), 1))
        diag.append(reg)
        for pb in rig.pose.bones:
            pb.keyframe_insert('rotation_euler', frame=f + 1); pb.keyframe_insert('location', frame=f + 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    tr = rig.animation_data.nla_tracks.new(); tr.name = 'correr'; tr.strips.new('correr', 1, ac); rig.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    print('CORRIDA (coxa°, joelho°) esquerda, pelve cm:', [(diag[i]['L'], round(diag[i]['dz']*100, 1)) for i in range(0, NQ_C + 1, 3)])
    return ac
gerar_correr()

# embarcar no carro (entrada convencional de lado, 1,5 s a 30 q/s): de costas para o banco → senta na beira → recolhe as
# pernas girando → posição de dirigir (mãos no volante). Desembarcar = mesma animação ao contrário. Sinais: coxa − = quadril dobra
# (coxa à frente); canela + = joelho dobra; coluna/peito + = tronco à frente; braço − = à frente; antebraço − = cotovelo dobra.
def pose_emb(cx, cn, pe_, col, pei, cab, bL, bR, aL, aR, zL=0, zR=0):
    return {'rot': {'coxa.L': (cx, 0, 0), 'coxa.R': (cx, 0, 0), 'canela.L': (cn, 0, 0), 'canela.R': (cn, 0, 0), 'pe.L': (pe_, 0, 0), 'pe.R': (pe_, 0, 0),
                    'coluna': (col, 0, 0), 'peito': (pei, 0, 0), 'cabeca': (cab, 0, 0), 'braco.L': (bL, 0, ABRE + zL), 'braco.R': (bR, 0, -ABRE - zR),
                    'antebraco.L': (aL, 0, 0), 'antebraco.R': (aR, 0, 0)}}
# sentar (sofá, cama, banqueta; 1,2 s a 30 q/s): de costas para o assento → joelhos e quadril dobram, tronco à frente → encosta,
# mãos nas coxas. A cena abaixa o corpo até a altura do assento (a animação não desce a raiz).
chave('sentar', 37, [(1, pose_emb(0, 0, 0, 0, 0, 0, 0, 0, -8, -8)),
                     (12, pose_emb(-30, 42, -6, 12, 8, -4, -20, -20, -24, -24)),               # dobra, tronco à frente, braços equilibram
                     (24, pose_emb(-74, 86, -4, 16, 10, -6, -26, -26, -34, -34)),              # quase sentado
                     (37, pose_emb(-88, 88, 2, -9, -5, 3, -24, -24, -40, -40, 4, 4))], ciclo=False)   # sentado, encostado, mãos nas coxas
# embarcar (entrada convencional pelo lado do motorista, 1,6 s a 30 q/s): de frente para a frente do carro, com o carro à
# direita → perna direita entra (quadril dobra e abre para a direita), tronco inclina para a esquerda e a cabeça abaixa →
# senta deslizando de lado, perna esquerda ainda fora → recolhe a perna esquerda → dirigir. Desembarque = ao contrário.
# Z do osso: coxa.R + = abre para a direita (lado do carro); coxa.L − = abre para a esquerda; coluna/peito/cabeça − = inclina à esquerda.
def emb(p):
    b = {'braco.L': (0, 0, ABRE), 'braco.R': (0, 0, -ABRE), 'antebraco.L': (-8, 0, 0), 'antebraco.R': (-8, 0, 0)}; b.update(p); return {'rot': b}
chave('embarcar', 49, [(1, emb({})),
    (12, emb({'coxa.R': (-58, 0, 24), 'canela.R': (66, 0, 0), 'pe.R': (10, 0, 0), 'coxa.L': (-8, 0, 0), 'canela.L': (14, 0, 0),
              'coluna': (9, 0, -9), 'peito': (6, 0, -11), 'cabeca': (15, 0, -8),                              # perna direita entra; tronco à esquerda; cabeça abaixa
              'braco.L': (-44, 0, ABRE + 4), 'antebraco.L': (-42, 0, 0), 'braco.R': (-34, 0, -ABRE - 12), 'antebraco.R': (-40, 0, 0)})),
    (25, emb({'coxa.R': (-84, 0, 8), 'canela.R': (88, 0, 0), 'coxa.L': (-50, 0, -22), 'canela.L': (72, 0, 0), 'pe.L': (8, 0, 0),
              'coluna': (12, 0, -12), 'peito': (8, 0, -9), 'cabeca': (16, 0, -5),                             # senta deslizando de lado; perna esquerda fora
              'braco.L': (-40, 0, ABRE + 4), 'antebraco.L': (-46, 0, 0), 'braco.R': (-44, 0, -ABRE - 6), 'antebraco.R': (-46, 0, 0)})),
    (37, emb({'coxa.R': (-86, 0, 0), 'canela.R': (86, 0, 0), 'coxa.L': (-90, 0, 10), 'canela.L': (96, 0, 0),
              'coluna': (2, 0, -3), 'peito': (0, 0, -2), 'cabeca': (4, 0, 0),                                  # recolhe a perna esquerda
              'braco.L': (-38, 0, 8), 'antebraco.L': (-48, 0, 0), 'braco.R': (-38, 0, -8), 'antebraco.R': (-48, 0, 0)})),
    (49, emb({'coxa.R': (-86, 0, 0), 'canela.R': (84, 0, 0), 'coxa.L': (-86, 0, 0), 'canela.L': (84, 0, 0), 'pe.L': (-8, 0, 0), 'pe.R': (-8, 0, 0),
              'coluna': (-8, 0, 0), 'peito': (-4, 0, 0), 'cabeca': (4, 0, 0),                                  # dirigir: mãos no volante
              'braco.L': (-36, 0, ABRE + 7), 'antebraco.L': (-48, 0, 0), 'braco.R': (-36, 0, -ABRE - 7), 'antebraco.R': (-48, 0, 0)}))], ciclo=False)
# ---------------- diagnóstico: posição (Y = frente negativa) de pés e mãos no meio da passada ----------------
for tr in rig.animation_data.nla_tracks: tr.mute = tr.name != 'andar'
for fq in (1, 9, 17, 25):
    cena.frame_set(fq); pb = rig.pose.bones; t = lambda n: (rig.matrix_world @ pb[n].tail)
    print(f'DIAG q{fq}: pe.L y={t("pe.L").y:+.2f} pe.R y={t("pe.R").y:+.2f} | mao.L x={t("mao.L").x:+.2f} y={t("mao.L").y:+.2f} mao.R x={t("mao.R").x:+.2f} y={t("mao.R").y:+.2f} | tornoz.L z={t("canela.L").z:.2f}')
for tr in rig.animation_data.nla_tracks: tr.mute = tr.name != 'parado'
cena.frame_set(1); pb = rig.pose.bones; print('DIAG parado:', ' '.join(f'{n} y={(rig.matrix_world @ pb[n].tail).y:+.2f}' for n in ('pe.L', 'pe.R', 'mao.L', 'mao.R')))
for tr in rig.animation_data.nla_tracks: tr.mute = False
# ---------------- prévia (Cycles, CPU) ----------------
if previa:
    bpy.ops.object.camera_add(location=(1.25, -2.5, 1.2), rotation=(math.radians(84), 0, math.radians(26))); cena.camera = bpy.context.active_object
    if os.environ.get('PREVIA_CAM'):                                                   # conferência: 'x,y,z,rx°,rz°,lente' (ex.: rosto de frente '0,-0.9,1.62,90,0,85')
        _c = [float(q) for q in os.environ['PREVIA_CAM'].split(',')]; cena.camera.location = _c[:3]; cena.camera.rotation_euler = (math.radians(_c[3]), 0, math.radians(_c[4])); cena.camera.data.lens = _c[5]
    bpy.ops.object.light_add(type='SUN', location=(2, -2, 4)); bpy.context.active_object.data.energy = 3.5
    bpy.context.active_object.rotation_euler = (math.radians(45), 0, math.radians(35))
    w = bpy.data.worlds.new('mundo'); cena.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.78, 0.8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    cena.render.engine = 'CYCLES'; cena.cycles.samples = 24; cena.cycles.device = 'CPU'; cena.render.resolution_x = 640; cena.render.resolution_y = 800
    for trilha, quadro, arq in (('parado', 1, previa.replace('.png', '-parado.png')), ('andar', 9, previa.replace('.png', '-andando.png'))):
        for tr in rig.animation_data.nla_tracks: tr.mute = tr.name != trilha
        cena.frame_set(quadro); cena.render.filepath = arq; bpy.ops.render.render(write_still=True)
    for tr in rig.animation_data.nla_tracks: tr.mute = False

# ---------------- exporta ----------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=saida, export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_extras=True,
                          export_skins=True, export_apply=False, export_attributes=True, export_morph_normal=False, use_selection=False, export_cameras=False, export_lights=False)
print('GLB:', saida)
