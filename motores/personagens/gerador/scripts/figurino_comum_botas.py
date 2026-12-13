# ---------------- cano de bota que segue o contorno da calça (usado pelos figurinos de botas altas) ----------------
def bota_cano(mat_, topo_rel=None, topo_abs=None, faixas=(), mat_faixa=None, fivela=None, nome='bota'):
    """cano de bota em volta da canela, do tornozelo até topo_abs (ou kt.z + topo_rel); faixas: alturas (m acima do tornozelo)
       de tiras em mat_faixa; fivela: material de uma fivelinha no lado de fora de cada tira"""
    for lado in ('L', 'R'):
        b_ = rig.data.bones['canela.' + lado]; kh = rig.matrix_world @ b_.head_local; kt = rig.matrix_world @ b_.tail_local
        zt = topo_abs if topo_abs is not None else kt.z + topo_rel
        zs = [kt.z - 0.01 + (zt - (kt.z - 0.01))*k/7 for k in range(8)]
        N_ = 24; aneis = []
        def anel(z_, folga):
            t_ = (kh.z - z_)/max(1e-6, kh.z - kt.z); cc = kh.lerp(kt, t_)
            pts = [p for p in PV if abs(p.z - z_) < 0.014 and math.hypot(p.x - cc.x, p.y - cc.y) < 0.14]
            ra = [0.0]*N_
            for p in pts:
                i_ = int(((math.atan2(p.y - cc.y, p.x - cc.x)/(2*math.pi)) % 1.0)*N_) % N_; ra[i_] = max(ra[i_], math.hypot(p.x - cc.x, p.y - cc.y))
            med = sum(r for r in ra if r > 0)/max(1, sum(1 for r in ra if r > 0)) if any(ra) else 0.055
            ra = [r if r > 0 else med for r in ra]
            for _ in range(3): ra = [max(ra[i], (ra[i - 1] + ra[(i + 1) % N_])/2) for i in range(N_)]
            return cc, [r + folga for r in ra]
        for z_ in zs:
            cc, ra = anel(z_, 0.014 if z_ < kt.z + 0.08 else 0.01); aneis.append((cc, z_, ra))
        cc, z_, ra = aneis[-1]; aneis.append((cc, z_ + 0.012, [r + 0.01 for r in ra]))
        bm = bmesh.new(); vs = []
        for cc, z_, ra in aneis: vs.append([bm.verts.new((cc.x + math.cos((i + 0.5)/N_*2*math.pi)*ra[i], cc.y + math.sin((i + 0.5)/N_*2*math.pi)*ra[i], z_)) for i in range(N_)])
        for a_, b2 in zip(vs, vs[1:]):
            for i in range(N_): bm.faces.new((a_[i], a_[(i + 1) % N_], b2[(i + 1) % N_], b2[i]))
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        _peca(nome + '_cano_' + lado, bm, [mat_], 'canela.' + lado)
        for k, h_ in enumerate(faixas):
            cc, ra = anel(kt.z + h_, 0.016)
            bm = bmesh.new(); an = []
            for dz in (-0.011, 0.011): an.append([bm.verts.new((cc.x + math.cos((i + 0.5)/N_*2*math.pi)*ra[i], cc.y + math.sin((i + 0.5)/N_*2*math.pi)*ra[i], kt.z + h_ + dz)) for i in range(N_)])
            for i in range(N_): bm.faces.new((an[0][i], an[0][(i + 1) % N_], an[1][(i + 1) % N_], an[1][i]))
            bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.004); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            _peca('%s_tira_%s_%d' % (nome, lado, k), bm, [mat_faixa or mat_], 'canela.' + lado)
            if fivela:
                s_ = 1 if lado == 'L' else -1; i_ = 0 if s_ > 0 else N_//2; r_ = ra[i_] + 0.006
                _peca('%s_fivela_%s_%d' % (nome, lado, k), _caixa(Vector((cc.x + s_*r_, cc.y, kt.z + h_)), (0.008, 0.03, 0.026), 0.002), fivela, 'canela.' + lado)
