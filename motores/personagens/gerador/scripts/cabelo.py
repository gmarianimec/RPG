# ---------------- cabelo em mechas a partir de um arquivo de penteado (penteados/<nome>.json) ----------------
# Executado pelo extra.py (mesmo espaço de nomes: bpy, bmesh, Vector, Matrix, math, cena, rig, corpo, _prender, _mat).
# O penteado é DADO, não código: grupos de mechas (franja, rosto, laterais, nuca, topo, rabo, soltos) em camadas (volume →
# forma → fios), cada grupo com guias desenhadas em coordenadas da cabeça [azimute, elevação, distância em raios de cabeça].
# Cada mecha é interpolada entre duas guias vizinhas (com variação controlada), nasce no couro cabeludo (casca 'cabelo'),
# não entra na cabeça, no corpo nem na mochila, tem corte em lente que afina até a ponta (as maiores abrem em 2 pontas) e
# leva sombra de contato no atributo '_ao' (raiz, miolo e camada de baixo mais escuros). O rabo de cavalo vai em 3 pedaços
# presos a uma corrente de 3 pivôs (pivo_rabo_1..3) para o jogo dobrá-lo ao balançar.
import json as _json, random as _rnd
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree as _BV

def OPC_F(k, d):
    try: return float(OPC.get(k, d))
    except Exception: return d

def construir_cabelo(arq):
    P = _json.load(open(arq)); _rnd.seed(11)
    for nome_ in P.get('tira', []):
        o_ = bpy.data.objects.get(nome_)
        if o_: bpy.data.objects.remove(o_, do_unlink=True)
    cas = bpy.data.objects['cabelo']; bpy.context.view_layer.update()
    def bvh(obs):
        b_ = bmesh.new(); me_ = bpy.data.meshes.new('_c')
        for ob in obs:
            m2 = ob.data.copy(); m2.transform(ob.matrix_world); b_.from_mesh(m2); bpy.data.meshes.remove(m2)
        t_ = _BV.FromBMesh(b_); b_.free(); bpy.data.meshes.remove(me_); return t_
    _bvp = bvh([corpo]); _ds = sorted(((cas.matrix_world @ v.co) - _bvp.find_nearest(cas.matrix_world @ v.co)[0]).length for v in cas.data.vertices if _bvp.find_nearest(cas.matrix_world @ v.co)[0] is not None)
    print('casca: distância à pele mediana %.1f mm, p90 %.1f mm' % (1000*_ds[len(_ds)//2], 1000*_ds[int(len(_ds)*0.9)]))
    if P.get('casca_rente'):                                                              # assenta a casca na pele: guarda só essa fração da distância
        k_ = float(P['casca_rente']); mi_ = cas.matrix_world.inverted()
        for v in cas.data.vertices:
            w_ = cas.matrix_world @ v.co; q_ = _bvp.find_nearest(w_)[0]
            if q_ is not None and (w_ - q_).length < 0.05: v.co = mi_ @ (q_ + (w_ - q_)*k_)
        cas.data.update(); bpy.context.view_layer.update()
    BV_CAS = bvh([cas]); BV_COR = bvh([corpo] + [o for o in cena.objects if o.type == 'MESH' and (o.name.startswith('mochila') or o.name.startswith('pano_'))])
    HV = [cas.matrix_world @ v.co for v in cas.data.vertices]
    HC = Vector(((min(p.x for p in HV) + max(p.x for p in HV))/2, (min(p.y for p in HV) + max(p.y for p in HV))/2, (min(p.z for p in HV) + max(p.z for p in HV))/2))
    R = (max(p.z for p in HV) - HC.z)
    def ponto(az, el, r):                                                                 # [azimute, elevação, raios] → mundo (frente = -Y, esquerda = +X)
        a_, e_ = math.radians(az), math.radians(el); return HC + Vector((math.sin(a_)*math.cos(e_), -math.cos(a_)*math.cos(e_), math.sin(e_)))*r*R
    def ponto_rente(az, el, r):                                                           # r relativo à superfície de verdade (casca ou corpo) nessa direção, não à esfera
        a_, e_ = math.radians(az), math.radians(el); d_ = Vector((math.sin(a_)*math.cos(e_), -math.cos(a_)*math.cos(e_), math.sin(e_)))
        for bv_ in (BV_CAS, BV_COR):
            hit = bv_.ray_cast(HC + d_*R*3, -d_)
            if hit[0] is not None: return HC + d_*((hit[0] - HC).length*r)
        return HC + d_*r*R
    def na_pele(p_):                                                                      # raiz: o ponto da casca na direção do centro
        d_ = (p_ - HC).normalized(); hit = BV_CAS.ray_cast(HC + d_*R*3, -d_)
        return (hit[0], hit[1].normalized()) if hit[0] is not None else (p_, d_)
    def fora(p_, folga):
        for bv_, f_ in ((BV_CAS, folga), (BV_COR, 0.008)):
            loc, nor, _i, _d = bv_.find_nearest(p_)
            if loc is None: continue
            d_ = p_ - loc
            if bv_ is BV_CAS and d_.length > 0.004 and abs(d_.normalized().dot(nor)) < 0.6: continue   # ponto ao lado da borda aberta da casca (abaixo da linha do cabelo): não puxa para a borda
            if d_.dot(nor) < f_: p_ = loc + nor*f_
        return p_
    def reamostra(pts, n):                                                                # n+1 pontos igualmente espaçados ao longo da guia
        L_ = [0.0]
        for a_, b_ in zip(pts, pts[1:]): L_.append(L_[-1] + (b_ - a_).length)
        out = []
        for i in range(n + 1):
            s_ = L_[-1]*i/n; k = max(0, min(len(pts) - 2, next((j for j in range(len(L_) - 1) if L_[j + 1] >= s_), len(pts) - 2)))
            t_ = (s_ - L_[k])/max(1e-9, L_[k + 1] - L_[k]); out.append(pts[k].lerp(pts[k + 1], t_))
        return out
    NS = 22
    pivo = P.get('pivo_rabo'); PB = ponto(*pivo) if pivo else None
    mechas = {'cab':[], 'rabo1':[], 'rabo2':[], 'rabo3':[], 'cartao':[], 'nucleo1':[], 'nucleo2':[], 'nucleo3':[]}
    CAMADA_AO = {'volume':0.82, 'forma':1.0, 'fios':1.05}
    def gera(g, guias):
        pt_ = ponto_rente if g.get('rente') else ponto; G_ = [reamostra([pt_(*q) for q in gd], NS) for gd in guias]; n = g['n']; folga = g.get('folga', 0.007)
        for i in range(n):
            s_ = (i + 0.5)/n*(len(G_) - 1) if len(G_) > 1 else 0; k = min(len(G_) - 2, int(s_)) if len(G_) > 1 else 0; u = s_ - k
            base = [a_.lerp(b_, u) for a_, b_ in zip(G_[k], G_[k + 1])] if len(G_) > 1 else [p.copy() for p in G_[0]]
            j_ = g.get('jitter', 0.008); dl = Vector((_rnd.uniform(-1, 1), _rnd.uniform(-1, 1), _rnd.uniform(-1, 1)))*j_
            comp = _rnd.uniform(*g.get('comprimento', [1, 1]))
            pts = [p + dl*(t/NS)**0.7 for t, p in enumerate(base)]
            if comp < 1: pts = reamostra(pts[:max(3, int(NS*comp) + 1)], NS)
            elif comp > 1:                                                                # prolonga seguindo a curva dos últimos trechos (não em linha reta)
                d1, d0 = pts[-1] - pts[-2], pts[-2] - pts[-3]; q_ = d0.rotation_difference(d1) if d0.length > 1e-7 and d1.length > 1e-7 else None; ext = [pts[-1]]; d_ = d1.copy()
                if q_ is not None: q_ = Quaternion().slerp(q_, 0.35)                     # curva amortecida: segue a direção sem enrolar
                for _e in range(max(1, int((comp - 1)*NS))):
                    if q_ is not None: d_ = q_ @ d_
                    ext.append(ext[-1] + d_)
                pts = reamostra(pts + ext[1:], NS)
            r0, n0 = na_pele(pts[0]); pts[0] = r0 + n0*folga*0.3
            for _r in range(1 if g.get('rente') else g.get('alisa', 3)):                                # empurra para fora da pele e alisa, alternando: sem quinas onde a mecha encosta (as rentes ao crânio: uma vez só)
                pts = [pts[0]] + [fora(p, folga*(1 - 0.5*t/NS)) for t, p in enumerate(pts[1:], 1)]
                for _ in range(3 if _r < 2 and not g.get('rente') else 2): pts = [pts[0]] + [(pts[j - 1] + pts[j]*2 + pts[j + 1])/4 for j in range(1, NS)] + [pts[-1]]
            if DOBRAS_ is not None:
                for j_ in range(int(NS*0.2), NS - 1):
                    u1, u2 = pts[j_] - pts[j_ - 1], pts[j_ + 1] - pts[j_]
                    if u1.length > 1e-6 and u2.length > 1e-6 and math.degrees(u1.angle(u2)) > 35: DOBRAS_[g['nome']] = DOBRAS_.get(g['nome'], 0) + 1; DOBRAS_.setdefault('_onde_' + g['nome'], []).append(round(j_/NS, 2))
            if DBG_ is not None and not g.get('pivo'):
                ds_ = [(q - _bvp.find_nearest(q)[0]).length for q in pts[2:-2] if _bvp.find_nearest(q)[0] is not None]
                if ds_: DBG_.setdefault(g['nome'] + '/' + g.get('camada', ''), []).append((sum(ds_)/len(ds_), max(ds_)))
            ex_ = {'perfil':g.get('perfil'), 'aneis':g.get('aneis', 8), 'nucleo':g.get('nucleo', False), 'sem_fio':g.get('sem_fio', False)}   # perfil: largura ao longo da mecha (lista em t, no lugar do afinamento padrão); aneis: lados do corte; nucleo: miolo liso do rabo
            ent = (pts, g['largura']*(1 if g.get('nucleo') else _rnd.uniform(0.85, 1.15)), n0, _rnd.uniform(*g.get('torcao', [0, 0])), g.get('pontas', 0), CAMADA_AO.get(g.get('camada'), 1.0), g.get('espessura', 0.42), ex_)
            if g.get('pivo') == 'rabo':                                                   # 3 pedaços com sobreposição, um por pivô
                for nome_, (t0, t1) in (('rabo1', (0, 9)), ('rabo2', (8, 16)), ('rabo3', (15, NS))): mechas[('nucleo' + nome_[-1]) if g.get('nucleo') else nome_].append(ent + ((t0, t1),))
            elif g.get('cartao'): mechas['cartao'].append(ent + ((0, NS),))           # cartão: faixa larga e curva com a textura de mechas (franja)
            else: mechas['cab'].append(ent + ((0, NS),))
    DBG_ = {}; DOBRAS_ = {}
    for g in P['grupos']:
        gera(g, g['guias'])
        if g.get('espelho'): gera(g, [[[-a, e, r] for a, e, r in gd] for gd in g['guias']])
    print('dobras > 35° depois de 20%% do comprimento: %s' % (DOBRAS_ or 'nenhuma'))
    for k_, l_ in DBG_.items(): print('distância à pele %-18s média %4.1f mm  máx %4.1f mm  (%d mechas)' % (k_, 1000*sum(a for a, b in l_)/len(l_), 1000*max(b for a, b in l_), len(l_)))
    GC_ = reamostra([ponto(*q) for q in P['guia_rabo']], NS) if P.get('guia_rabo') else None   # linha central do rabo
    MCAB = _mat('cabelo_mecha', OPC.get('cabelo') or P.get('cor', 'C4511C'), 0.45)   # a cor do NPC (cabelo=) vale sobre a do penteado
    def malha(lista, nome):
        RABO_ = nome.startswith('cabelo_rabo') or nome.startswith('cabelo_nucleo')
        APERTO = P.get('aperto_rabo') if RABO_ else None
        RAIZ_FINA = P.get('raiz_fina', False) and not RABO_
        SEGUE_PELE = P.get('segue_pele', False) and not RABO_
        CARTAO = nome == 'cabelo_cartoes'
        RADIAL = GC_ if (P.get('rabo_radial') and RABO_) else None                    # rabo: cada mecha deita de lado em volta da linha central (casca do feixe), não paralela às outras
        bmm = bmesh.new(); uvl = bmm.loops.layers.uv.new('UV'); aol = bmm.verts.layers.float.new('_ao')
        def fita(pts, w0, n0, torce, cam, t_ini, t_fim, desl = 0.0, wk = 1.0, tmax = NS, NR = 8, esp = 0.42, perfil = None):
            aneis = []
            for i in range(t_ini, t_fim + 1):
                c_ = pts[i]; t = i/tmax; tg = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
                nl = n0
                if SEGUE_PELE:                                                            # a mecha deita na pele embaixo de cada trecho (não só na da raiz)
                    loc_, nor_, _i, d_ = BV_CAS.find_nearest(c_)
                    if loc_ is not None and d_ < 0.035: nl = (nor_.normalized()*(1 - d_/0.035) + n0*(d_/0.035)).normalized()
                if RADIAL is not None:
                    j_ = min(range(len(RADIAL)), key=lambda q: (RADIAL[q] - c_).length_squared); tgc_ = (RADIAL[min(len(RADIAL) - 1, j_ + 1)] - RADIAL[max(0, j_ - 1)]).normalized()
                    r_ = (c_ - RADIAL[j_]); r_ -= tgc_*r_.dot(tgc_)
                    if r_.length > 0.004: nl = r_.normalized()
                lado = tg.cross(nl); lado = lado.normalized() if lado.length > 1e-4 else tg.orthogonal().normalized()
                cima = lado.cross(tg).normalized(); a_ = torce*t; lado, cima = lado*math.cos(a_) + cima*math.sin(a_), cima*math.cos(a_) - lado*math.sin(a_)
                w = w0*wk*(1.0 + 0.3*math.sin(math.pi*min(1, t*2.2)))*(1 - t**1.7) if not CARTAO else w0*(1.0 + 0.25*math.sin(math.pi*min(1, t*2.2)))*(1 - 0.45*t*t)
                if perfil and not CARTAO:                                                 # largura desenhada ao longo da mecha (rabo cheio até perto da ponta)
                    x_ = t*(len(perfil) - 1); k_ = min(len(perfil) - 2, int(x_)); w = w0*wk*(perfil[k_] + (perfil[k_ + 1] - perfil[k_])*(x_ - k_))
                w = max(w, w0*0.03)
                if APERTO is not None:                                                    # rabo: preso no elástico (estreito) e solto depois
                    u_ = min(1.0, max(0.0, (t - APERTO)/0.18)); w *= 0.3 + 0.7*u_*u_*(3 - 2*u_)
                th = w*(esp if (w0*wk > 0.009 or esp >= 0.7) else 0.7)   # fios finos: corte quase redondo (fita fina de lado vira lâmina)
                if RAIZ_FINA:                                                             # cabeça: a mecha sai fina da pele e engorda (sem degrau na linha do cabelo)
                    u_ = min(1.0, t/0.16); th *= 0.25 + 0.75*u_*u_*(3 - 2*u_)
                c_ = c_ + lado*desl*w0*(t**1.5)
                dist = (c_ - BV_CAS.find_nearest(c_)[0]).length if BV_CAS.find_nearest(c_)[0] is not None else 0.03
                ao = max(0.35, min(1.0, 0.45 + dist/0.03))*cam*(0.65 + 0.35*min(1, t/0.15))
                anel = []
                if CARTAO:                                                                # cartão: 5 vértices atravessados, arqueado, cada um fora da pele/casca (largo, afundava nas bordas)
                    for j in range(5):
                        x_ = j/2 - 1; v = bmm.verts.new(fora(c_ + lado*(w*x_) + cima*(w*0.18*(1 - x_*x_)), 0.0045)); v[aol] = min(1.0, ao); anel.append(v)
                    aneis.append((anel, t)); continue
                for j in range(NR):
                    v = bmm.verts.new(c_ + lado*(w*math.cos(2*math.pi*j/NR)) + cima*(th*math.sin(2*math.pi*j/NR))); v[aol] = min(1.0, ao*(0.85 + 0.15*math.sin(2*math.pi*j/NR))); anel.append(v)
                aneis.append((anel, t))
            if CARTAO:
                for (a1, t1), (a2, t2) in zip(aneis, aneis[1:]):
                    for j in range(4):
                        f_ = bmm.faces.new([a1[j], a1[j + 1], a2[j + 1], a2[j]])
                        for lp, (uu, vv) in zip(f_.loops, ((j/4, t1), ((j + 1)/4, t1), ((j + 1)/4, t2), (j/4, t2))): lp[uvl].uv = (uu, vv)
                return
            for (a1, t1), (a2, t2) in zip(aneis, aneis[1:]):
                for j in range(NR):
                    f_ = bmm.faces.new([a1[j], a1[(j + 1) % NR], a2[(j + 1) % NR], a2[j]])
                    for lp, (uu, vv) in zip(f_.loops, ((j/NR, t1), ((j + 1)/NR, t1), ((j + 1)/NR, t2), (j/NR, t2))): lp[uvl].uv = (uu, vv)
        for pts, w0, n0, torce, pontas, cam, esp_, ex_, (t0, t1) in lista:
            if CARTAO: fita(pts, w0, n0, torce*0.3, cam, t0, t1); continue
            pf_, nr_ = ex_.get('perfil'), ex_.get('aneis', 8)
            if ex_.get('nucleo'): fita(pts, w0, n0, torce, cam, t0, t1, NR=nr_, esp=esp_, perfil=pf_); continue   # miolo do rabo: tubo liso, sem pontas nem fio solto
            if pontas >= 2 and t1 == NS:                                                   # ponta aberta em duas: tronco até 70% e dois ramos
                tc = int(NS*0.68); fita(pts, w0, n0, torce, cam, t0, min(t1, tc + 1), esp=esp_, NR=nr_, perfil=pf_)
                if t1 > tc:
                    for sg in (-1, 1): fita(pts, w0, n0, torce + sg*0.25, cam, max(t0, tc - 1), t1, desl=sg*0.55, wk=0.62, esp=esp_, NR=nr_, perfil=pf_)
            else: fita(pts, w0, n0, torce, cam, t0, t1, esp=esp_, NR=nr_, perfil=pf_)
            if w0 >= OPC_F('cab_fio_min', 0.012) and not ex_.get('sem_fio'):                                          # fio solto por cima da mecha: sai junto da raiz e se separa na ponta
                sg = _rnd.choice((-1, 1)); fita(pts, w0, n0, torce + sg*0.35, cam*0.95, t0, t1, desl=sg*_rnd.uniform(0.5, 0.9), wk=0.26, NR=5)
        bmesh.ops.recalc_face_normals(bmm, faces=bmm.faces[:])
        me_ = bpy.data.meshes.new(nome); bmm.to_mesh(me_); bmm.free(); ob_ = bpy.data.objects.new(nome, me_); cena.collection.objects.link(ob_)
        me_.materials.append(MCAB)
        for pg in me_.polygons: pg.use_smooth = True
        return ob_
    ob_c = malha(mechas['cab'], 'cabelo_mechas'); _prender(ob_c, 'cabeca')
    if mechas['cartao']: ob_k = malha(mechas['cartao'], 'cabelo_cartoes'); _prender(ob_k, 'cabeca')
    # tranças assentadas na cabeça (penteado 'trancas': coroa, diadema): três mechas que se cruzam por cima e por baixo ao longo
    # de uma linha central [azimute, elevação] projetada na casca. Cada mecha i fica em C + N*(h + B*sen 2φ) + X*(A*sen φ), com
    # φ = 2π s/passo + 2πi/3 (a trança clássica: na passagem de uma pela outra, uma está B*1,7 acima). Cada mecha vai em gomos,
    # um por passagem por cima (de um fundo ao seguinte, com sobra escondida embaixo): o fio fino do motor segue cada gomo e as
    # juntas ficam por baixo. Nas pontas ('afina', m) a trança estreita e baixa até sumir sob o cabelo. uv v de 0,12 a 0,62 por
    # gomo (o motor esconde a mecha de fundo onde v passa de ~0,7: a ponta, que aqui não existe); gomos vizinhos com 1,2% de
    # diferença na seção, para não terem vértices na mesma posição (avatar.js, fiosDeMecha, junta vértices iguais).
    def tranca(T):
        ds_ = 0.002; W_ = float(T.get('largura', 0.03)); ps_ = float(T.get('passo', 0.07)); es_ = float(T.get('espessura', 0.008))
        wr_ = W_*float(T.get('fio', 0.27)); A_ = W_/2 - wr_; B_ = 0.6*es_; h0_ = es_*0.5 + B_ + float(T.get('folga', 0.0015)); NR_ = 8
        G0 = [ponto(*q) for q in T['guia']]; L0 = sum((b_ - a_).length for a_, b_ in zip(G0, G0[1:]))
        C_ = reamostra(G0, max(40, int(L0/ds_)))
        for _ in range(int(T.get('alisa', 60))): C_ = [C_[0]] + [(C_[j - 1] + C_[j]*2 + C_[j + 1])/4 for j in range(1, len(C_) - 1)] + [C_[-1]]
        S_, N_ = [], []
        for p_ in C_:                                                                     # na casca, pela direção do centro da cabeça
            d_ = (p_ - HC).normalized(); hit = BV_CAS.ray_cast(HC + d_*R*3, -d_)
            if hit[0] is None: S_.append(p_); N_.append(d_)
            else: S_.append(hit[0]); N_.append((hit[1].normalized()*0.5 + d_*0.5).normalized())
        for _ in range(12):
            N_ = [N_[0]] + [(N_[j - 1] + N_[j]*2 + N_[j + 1]).normalized() for j in range(1, len(N_) - 1)] + [N_[-1]]
            S_ = [S_[0]] + [(S_[j - 1] + S_[j]*2 + S_[j + 1])/4 for j in range(1, len(S_) - 1)] + [S_[-1]]
        for j, p_ in enumerate(S_):                                                       # o alisado não entra na casca
            loc, nor, _i, _d = BV_CAS.find_nearest(p_)
            if loc is not None and (p_ - loc).dot(nor) < 0: S_[j] = loc.copy()
        L_ = [0.0]
        for a_, b_ in zip(S_, S_[1:]): L_.append(L_[-1] + (b_ - a_).length)
        Lt = L_[-1]; n_ = max(40, int(Lt/ds_)); S2, N2 = [], []
        for k in range(n_ + 1):                                                           # passo constante ao longo da linha
            s_ = Lt*k/n_; j = max(0, min(len(L_) - 2, next((q for q in range(len(L_) - 1) if L_[q + 1] >= s_), len(L_) - 2)))
            u_ = (s_ - L_[j])/max(1e-9, L_[j + 1] - L_[j]); S2.append(S_[j].lerp(S_[j + 1], u_)); N2.append(N_[j].lerp(N_[j + 1], u_).normalized())
        af0, af1 = [float(x) for x in T.get('afina', [0.04, 0.04])]; e_min = float(T.get('ponta', 0.35)); fase0 = float(T.get('fase', 0.0))
        def env(s_):
            a_ = min(1.0, s_/max(1e-6, af0), (Lt - s_)/max(1e-6, af1)); a_ = max(0.0, a_); return e_min + (1 - e_min)*a_*a_*(3 - 2*a_)
        quadro = []
        for k in range(n_ + 1):
            Tg = S2[min(n_, k + 1)] - S2[max(0, k - 1)]; Nk = N2[k]; Tg = (Tg - Nk*Tg.dot(Nk)).normalized(); quadro.append((S2[k], Nk, Tg, Nk.cross(Tg).normalized(), Lt*k/n_))
        bmt = bmesh.new(); uvt = bmt.loops.layers.uv.new('UV'); aot = bmt.verts.layers.float.new('_ao'); ngom = 0
        for i_ in range(3):
            P_ = []
            for (S0, Nk, Tg, Xk, s_) in quadro:
                e_ = env(s_); f_ = 2*math.pi*s_/ps_ + 2*math.pi*i_/3 + fase0
                P_.append((S0 + Nk*(h0_*e_ + B_*e_*math.sin(2*f_)) + Xk*(A_*e_*math.sin(f_)), Nk, e_, f_))
            # gomos: de um fundo (sen 2φ = −1, φ = 3π/4 + mπ) ao seguinte, com 20° de sobra de cada lado
            fs_ = [q[3] for q in P_]; m0 = math.floor((fs_[0] - 0.75*math.pi)/math.pi); m1 = math.ceil((fs_[-1] - 0.75*math.pi)/math.pi)
            for m_ in range(m0, m1 + 1):
                fa, fb = 0.75*math.pi + m_*math.pi - math.radians(20), 0.75*math.pi + (m_ + 1)*math.pi + math.radians(20)
                ids = [j for j, f_ in enumerate(fs_) if fa <= f_ <= fb]
                if len(ids) < 4: continue
                aneis = []; kg_ = 1.0 - 0.012*(m_ % 2)                                    # gomos vizinhos um pouco mais finos: na sobra comum os vértices não coincidem (o motor junta vértices iguais num tubo só)
                for q, j in enumerate(ids):
                    c_, Nk, e_, f_ = P_[j]; tg = (P_[min(len(P_) - 1, j + 1)][0] - P_[max(0, j - 1)][0]).normalized()
                    lado = tg.cross(Nk); lado = lado.normalized() if lado.length > 1e-5 else quadro[j][3]; cima = lado.cross(tg).normalized()
                    if cima.dot(Nk) < 0: cima = -cima
                    w_ = wr_*(0.55 + 0.45*e_)*kg_; th_ = es_*0.5*(0.55 + 0.45*e_)*kg_; t_ = 0.12 + 0.5*q/(len(ids) - 1)
                    ao_ = 0.55 + 0.45*(0.5 + 0.5*math.sin(2*f_))
                    anel = []
                    for jj in range(NR_):
                        a_ = 2*math.pi*jj/NR_; v = bmt.verts.new(c_ + lado*(w_*math.cos(a_)) + cima*(th_*math.sin(a_))); v[aot] = ao_*(0.85 + 0.15*math.sin(a_)); anel.append(v)
                    aneis.append((anel, t_))
                for (a1, t1), (a2, t2) in zip(aneis, aneis[1:]):
                    for jj in range(NR_):
                        f_ = bmt.faces.new([a1[jj], a1[(jj + 1) % NR_], a2[(jj + 1) % NR_], a2[jj]])
                        for lp, (uu, vv) in zip(f_.loops, ((jj/NR_, t1), ((jj + 1)/NR_, t1), ((jj + 1)/NR_, t2), (jj/NR_, t2))): lp[uvt].uv = (uu, vv)
                ngom += 1
        bmesh.ops.recalc_face_normals(bmt, faces=bmt.faces[:])
        me_ = bpy.data.meshes.new('cabelo_tranca'); bmt.to_mesh(me_); bmt.free(); ob_ = bpy.data.objects.new('cabelo_tranca_' + T.get('nome', 'coroa'), me_); cena.collection.objects.link(ob_)
        me_.materials.append(MCAB)
        for pg in me_.polygons: pg.use_smooth = True
        _prender(ob_, 'cabeca')
        print('trança %s: %.1f cm, %d gomos, largura %.1f cm, altura %.1f cm; linha central z %.3f–%.3f' % (T.get('nome', 'coroa'), 100*Lt, ngom, 100*W_, 100*(h0_ + B_ + es_*0.5), min(q[0].z for q in quadro), max(q[0].z for q in quadro)))
        return ob_
    for T_ in P.get('trancas', []): tranca(T_)
    if PB is not None and mechas['rabo1']:
        guia = reamostra([ponto(*q) for q in P['guia_rabo']], NS) if P.get('guia_rabo') else (reamostra([ponto(*q) for q in P['grupos'][[g.get('pivo') for g in P['grupos']].index('rabo')]['guias'][2]], NS) if any(g.get('pivo') == 'rabo' for g in P['grupos']) else None)   # linha central do rabo (pivôs e elástico)
        pais, ant = [], None
        for k_, ti in enumerate((0, 8, 15)):
            e_ = bpy.data.objects.new(f'pivo_rabo_{k_ + 1}', None); cena.collection.objects.link(e_)
            if ant is None: e_.parent = rig; e_.parent_type = 'BONE'; e_.parent_bone = 'cabeca'
            else: e_.parent = ant
            bpy.context.view_layer.update(); e_.matrix_world = Matrix.Translation(guia[ti] if guia else PB); bpy.context.view_layer.update(); pais.append(e_); ant = e_
        for k_, nome_ in enumerate(('rabo1', 'rabo2', 'rabo3')):
            for nm_ in (nome_, 'nucleo' + nome_[-1]):
                if not mechas[nm_]: continue
                ob_ = malha(mechas[nm_], 'cabelo_' + nm_); ob_.parent = pais[k_]; ob_.matrix_parent_inverse = pais[k_].matrix_world.inverted(); ob_.matrix_basis = Matrix.Identity(4)
        EL = P.get('elastico', {}); el_ = bpy.data.meshes.new('elastico_rabo'); bme = bmesh.new(); bmesh.ops.create_cone(bme, cap_ends=False, segments=28, radius1=EL.get('raio', 0.024), radius2=EL.get('raio', 0.024)*0.88, depth=EL.get('altura', 0.018))
        if guia and 'no_feixe' in EL:                                                    # abraçando o feixe: no ponto k da linha central, alinhado com ela
            k_ = int(EL['no_feixe']); dn = (guia[k_ + 1] - guia[k_ - 1]).normalized(); _xf(bme, _alinha(dn).to_4x4()); _xf(bme, Matrix.Translation(guia[k_]))
        else:
            dn = Vector(EL['eixo']).normalized() if 'eixo' in EL else ((guia[2] - guia[0]).normalized() if guia else Vector((0, 1, 0))); _xf(bme, _alinha(dn).to_4x4()); _xf(bme, Matrix.Translation(PB + dn*EL.get('sobe', 0.01)))
        if EL.get('toro') and guia and 'no_feixe' in EL:                                # elástico de tecido: anel redondo (toro) abraçando o feixe, com leve franzido
            bme.free(); bme = bmesh.new(); Rm_, rm_, NU_, NV_ = EL.get('raio', 0.02), EL.get('grossura', 0.005), int(EL.get('lados', 24)), 8; an_ = []
            for i_ in range(NU_):
                a_ = 2*math.pi*i_/NU_; fr_ = 1 + EL.get('franzido', 0.0)*math.sin(a_*NU_/2); c_ = Vector((math.cos(a_), math.sin(a_), 0))
                an_.append([bme.verts.new(c_*Rm_ + (c_*math.cos(2*math.pi*j_/NV_)*1.0 + Vector((0, 0, 1))*math.sin(2*math.pi*j_/NV_)*EL.get('altura_k', 1.3))*rm_*fr_) for j_ in range(NV_)])
            for i_ in range(NU_):
                for j_ in range(NV_): bme.faces.new([an_[i_][j_], an_[(i_ + 1) % NU_][j_], an_[(i_ + 1) % NU_][(j_ + 1) % NV_], an_[i_][(j_ + 1) % NV_]])
            bmesh.ops.recalc_face_normals(bme, faces=bme.faces[:]); _xf(bme, _alinha(dn).to_4x4()); _xf(bme, Matrix.Translation(guia[k_]))
            EL = dict(EL, espessura=0)
        bme.to_mesh(el_); bme.free()
        # espessura do elástico (casca dupla): sem ela a faixa some de lado
        bme = bmesh.new(); bme.from_mesh(el_); bmesh.ops.solidify(bme, geom=bme.faces[:], thickness=EL.get('espessura', 0.0)) if EL.get('espessura') else None; bme.to_mesh(el_); bme.free()
        ob_el = bpy.data.objects.new('elastico', el_); cena.collection.objects.link(ob_el); el_.materials.append(_mat('elastico_rabo', '1E1F24', 0.5)); _prender(ob_el, 'cabeca')
        if EL.get('toro'):
            for pg in el_.polygons: pg.use_smooth = True
    # calota (penteado 'calota'): camada lisa sob as mechas rentes da nuca, dos lados e do alto de trás, copiada da casca e
    # assentada entre a pele e as mechas; uv com v correndo da linha do cabelo até o elástico (o brilho de fio do motor segue
    # o penteado). Fecha o couro cabeludo que aparecia entre as mechas penteadas para trás (sem casca), sem fios por cima.
    CAL = P.get('calota')
    if CAL and PB is not None:
        bmc = bmesh.new(); bmc.from_mesh(cas.data); _xf(bmc, cas.matrix_world); frente_ = Vector((0, -1, 0)); lim_ = float(CAL.get('frente', 0.2))
        bmesh.ops.delete(bmc, geom=[f_ for f_ in bmc.faces if (f_.calc_center_median() - HC).normalized().dot(frente_) > lim_], context='FACES')
        bmesh.ops.delete(bmc, geom=[v for v in bmc.verts if not v.link_faces], context='VERTS')
        kr_ = float(CAL.get('rente', 0.6)); borda_ = set(v for v in bmc.verts if v.is_boundary)
        for v in bmc.verts:                                                               # entre a pele e a casca (as mechas rentes ficam por cima); a borda encosta na pele
            q_ = _bvp.find_nearest(v.co)[0]
            if q_ is not None: v.co = q_ + (v.co - q_)*(kr_*0.4 if v in borda_ else kr_)
        A_ = (PB - HC).normalized(); e1_ = (Vector((0, 1, 0)) - A_*A_.y).normalized(); e2_ = A_.cross(e1_); amax_ = math.radians(float(CAL.get('angulo', 128))); vmax_ = float(CAL.get('v_max', 0.62))
        uvc = bmc.loops.layers.uv.get('UV') or bmc.loops.layers.uv.new('UV'); aoc = bmc.verts.layers.float.new('_ao')
        for f_ in bmc.faces:
            uv_ = []
            for lp in f_.loops:
                d_ = (lp.vert.co - HC).normalized(); ang_ = math.acos(max(-1, min(1, d_.dot(A_))))
                uv_.append([math.atan2(d_.dot(e2_), d_.dot(e1_))/(2*math.pi) + 0.5, max(0.0, vmax_*(1 - ang_/amax_))])
            if max(u[0] for u in uv_) - min(u[0] for u in uv_) > 0.5:
                for u in uv_:
                    if u[0] < 0.5: u[0] += 1
            for lp, u in zip(f_.loops, uv_): lp[uvc].uv = u
        for v in bmc.verts: v[aoc] = 0.6 if v in borda_ else 1.0
        bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces[:])
        me_ = bpy.data.meshes.new('cabelo_calota'); bmc.to_mesh(me_); bmc.free(); ob_cal = bpy.data.objects.new('cabelo_calota', me_); cena.collection.objects.link(ob_cal)
        me_.materials.append(MCAB)
        for pg in me_.polygons: pg.use_smooth = True
        if CAL.get('reduz'):                                                              # quase toda escondida sob as mechas: malha mais leve (celular)
            md_ = ob_cal.modifiers.new('reduz', 'DECIMATE'); md_.ratio = float(CAL['reduz']); bpy.context.view_layer.objects.active = ob_cal
            for o_ in bpy.context.selected_objects: o_.select_set(False)
            ob_cal.select_set(True); bpy.ops.object.modifier_apply(modifier='reduz')
        _prender(ob_cal, 'cabeca'); print('calota: %d vértices, %d faces' % (len(me_.vertices), len(me_.polygons)))
    # oclusão de verdade (_ao): de cada vértice das mechas, raios num hemisfério em volta da normal contra todas as mechas, a casca e o corpo;
    # a fração bloqueada até 6 cm escurece (vãos entre mechas, sob a franja, atrás da orelha, sob o rabo). Substitui a estimativa pela distância à pele.
    if P.get('oclusao', True):
        import time as _tm; t0_ = _tm.time(); bpy.context.view_layer.update()
        obs_ = [o for o in cena.objects if o.type == 'MESH' and (o.name.startswith('cabelo_') or o.name == 'cabelo')]
        BV_TUDO = bvh(obs_ + [corpo]); _rnd2 = _rnd.Random(5); DIRS = []
        for i_ in range(int(P.get('oclusao_raios', 10))):
            z_ = 1 - 2*(i_ + 0.5)/(2*int(P.get('oclusao_raios', 10))); q_ = math.sqrt(max(0, 1 - z_*z_)); a_ = i_*2.399; DIRS.append(Vector((math.cos(a_)*q_, math.sin(a_)*q_, abs(z_))))
        tot_ = 0
        for ob_ in obs_:
            me_ = ob_.data; at_ = me_.attributes.get('_ao')
            if at_ is None: continue
            M_ = ob_.matrix_world; R_ = M_.to_3x3().normalized()
            for v in me_.vertices:
                p_ = M_ @ v.co; n_ = (R_ @ v.normal).normalized()
                if n_.length < 0.5: continue
                bs_ = n_.orthogonal().normalized(); bt_ = n_.cross(bs_); bl_ = 0
                for d_ in DIRS:
                    dw_ = (bs_*d_.x + bt_*d_.y + n_*(0.25 + 0.75*d_.z)).normalized()
                    if BV_TUDO.ray_cast(p_ + n_*0.0012 + dw_*0.0008, dw_, 0.06)[0] is not None: bl_ += 1
                ao_ = 1 - 0.85*bl_/len(DIRS); at_.data[v.index].value = max(0.12, ao_*(0.8 + 0.2*at_.data[v.index].value)); tot_ += 1
        # desfoque no espaço (raio ~1,2 cm): a oclusão varia na escala das mechas grandes, não de fio em fio
        from mathutils.kdtree import KDTree as _KD
        todos_ = [(ob_, v.index, ob_.matrix_world @ v.co) for ob_ in obs_ if ob_.data.attributes.get('_ao') for v in ob_.data.vertices]
        kd_ = _KD(len(todos_)); [kd_.insert(p_, i_) for i_, (o_, j_, p_) in enumerate(todos_)]; kd_.balance()
        vals_ = [o_.data.attributes['_ao'].data[j_].value for o_, j_, p_ in todos_]; rb_ = float(P.get('oclusao_desfoque', 0.012))
        for i_, (o_, j_, p_) in enumerate(todos_):
            viz_ = kd_.find_range(p_, rb_); w_ = sum(1 - d_/rb_ for _c, k_, d_ in viz_) or 1; o_.data.attributes['_ao'].data[j_].value = sum(vals_[k_]*(1 - d_/rb_) for _c, k_, d_ in viz_)/w_
        print('oclusão das mechas: %d vértices em %.0f s (desfoque %.1f cm)' % (tot_, _tm.time() - t0_, rb_*100))
    cas.data.materials.clear(); cas.data.materials.append(MCAB)                            # casca embaixo na mesma cor (sem buraco aparecendo)
    if P.get('sem_casca'): bpy.data.objects.remove(cas, do_unlink=True); print('casca retirada (sem_casca): só as mechas cobrem a cabeça')   # serviu de molde para as mechas e para a oclusão; não vai para o GLB
    print(f"cabelo ({arq.split('/')[-1]}): {len(mechas['cab'])} mechas na cabeça, {len(mechas['rabo1'])} no rabo de cavalo; cabeça R={R:.3f} centro z={HC.z:.3f}")
