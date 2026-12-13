#!/usr/bin/env python3
"""Compacta um GLB de pessoa (scripts/humano_makehuman.py) sem perder forma nem animação.

    python3 compactar_glb.py entrada.glb saida.glb [--malhas corpo,tenis.L,tenis.R] [--antigo] [--sem n8,ao,imagens] [--com pos]

Modo antigo (--antigo: o resultado de antes, byte a byte; ~1/3 menor). Só nas malhas indicadas — padrão: corpo, tênis, roupa de
pano e toda malha com esqueleto (JOINTS_0), como as camadas de roupa; cabelo e olhos, sem esqueleto, ficam como estão, porque o
motor copia os atributos deles:
  - pesos do esqueleto (WEIGHTS_0): float → byte sem sinal normalizado (glTF 2.0 puro), somando 255;
  - UV (TEXCOORD_n) dentro de [0, 1]: float → short sem sinal normalizado (glTF 2.0 puro);
  - normais (NORMAL): float → short normalizado (KHR_mesh_quantization; o GLTFLoader do three.js aceita);
  - índices: uint32 → uint16 quando o maior índice cabe.
Posições ficam em float. Tudo o mais (morphs, animações, imagens, extras) é copiado byte a byte.

Modo novo (padrão): o antigo e mais (cada passo sai com --sem <nome>):
  - n8: normais das roupas em byte normalizado (a direção mais próxima, erro médio 0,04°, máx. 0,3°);
  - ao: _AO e _REF só ficam onde o motor lê (pele, camisa/calça do tecido, cabelo); onde fica, o _AO vai no byte livre da normal;
  - imagens: textura embutida como data: volta ao bloco binário (o base64 dentro do base64 custava 1/3 a mais).
  Sempre: só sai o que é usado (o exportador deixava as imagens também em vistas órfãs) e os acessores vão juntos em poucas
  bufferViews. Malhas que o motor mexe na hora (pele; calça/camisa fora de pano_*, que viram "retas"; cabelo, olhos; tecido
  camisa/calça/meia/tênis) não mudam de formato.
Fora do padrão (--com <nome>), porque mudam pixels:
  - pos: posições das roupas em short normalizado (KHR_mesh_quantization, passo < 0,03 mm): cada malha ganha um esqueleto
    próprio com a escala e o centro dentro das matrizes inversas (malha com esqueleto ignora a transformação do nó). 1–3% a
    menos; o passo troca quem ganha onde duas superfícies quase se tocam (luva/pele, gola): pontinhos isolados.
Medido e deixado de fora: tirar faces das roupas que "nunca aparecem" (z-buffer de muitas direções em quadros das animações
e posturas do jogo). Amostrar não prova: com 12 direções/pose e 2 anéis de folga, ~1 em 80 das faces tiradas num personagem de teste ainda
aparece numa medida de 40 direções (forro da barra da jaqueta visto de baixo, borda da sola), e o ganho seguro é ~2%.
"""
import json, struct, sys
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def ler(caminho):
    b = open(caminho, 'rb').read()
    assert b[:4] == b'glTF', 'não é GLB'
    L = struct.unpack('<I', b[12:16])[0]
    J = json.loads(b[20:20 + L])
    o = 20 + L
    Lb = struct.unpack('<I', b[o:o + 4])[0]
    return J, b[o + 8:o + 8 + Lb]


def dados(J, B, i):
    """array (count, n) de um acessor sem esparso, respeitando byteStride"""
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or dt.itemsize*n
    raw = np.frombuffer(B, dtype=np.uint8, count=st*(a['count'] - 1) + dt.itemsize*n, offset=off)
    linhas = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], dt.itemsize*n), strides=(st, 1))
    return np.ascontiguousarray(linhas).view(dt).reshape(a['count'], n)


def _antigo(ent, sai, malhas=None):
    J, B = ler(ent)
    alvo = malhas or {'corpo', 'tenis.L', 'tenis.R', 'pano_camisa', 'pano_calca', 'cabelo_cartoes'}
    if not malhas:                                                               # e as camadas de roupa (camadas/*.py): malhas com esqueleto
        alvo |= {m.get('name') for m in J['meshes'] if any('JOINTS_0' in p['attributes'] for p in m['primitives'])}
    novos = {}                                                                   # acessor → (array novo, componentType, normalized)
    quant = False
    for m in J['meshes']:
        if m.get('name') not in alvo: continue
        for p in m['primitives']:
            for nome, i in p['attributes'].items():
                a = J['accessors'][i]
                if a['componentType'] != 5126 or 'sparse' in a or i in novos: continue
                x = dados(J, B, i)
                if nome.startswith('WEIGHTS_'):
                    s = x.sum(1, keepdims=True); s[s == 0] = 1
                    q = np.floor(x/s*255 + 0.5).astype(np.int32)
                    falta = 255 - q.sum(1); mx = q.argmax(1); q[np.arange(len(q)), mx] += falta   # soma exata
                    novos[i] = (q.astype(np.uint8), 5121, True)
                elif nome.startswith('TEXCOORD_') and x.min() >= 0 and x.max() <= 1:
                    novos[i] = (np.floor(x*65535 + 0.5).astype(np.uint16), 5123, True)
                elif nome == 'NORMAL':
                    n = x/np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
                    novos[i] = (np.round(n*32767).astype(np.int16), 5122, True); quant = True
            ii = p.get('indices')
            if ii is not None and ii not in novos and J['accessors'][ii]['componentType'] == 5125:
                x = dados(J, B, ii)
                if x.max() < 65535: novos[ii] = (x.astype(np.uint16), 5123, False)
    # formas (piscar): só as pálpebras mexem — POSITION do alvo vira acessor esparso (índices + valores dos vértices que mudam)
    esparsos = {}
    for m in J['meshes']:
        for p in m['primitives']:
            for t in p.get('targets', []):
                i = t.get('POSITION')
                if i is None or i in esparsos or 'sparse' in J['accessors'][i] or J['accessors'][i]['componentType'] != 5126: continue
                x = dados(J, B, i); nz = np.nonzero(np.abs(x).max(1) > 1e-7)[0]
                if len(nz) < 0.4*len(x): esparsos[i] = (nz, x[nz].astype(np.float32))
    pular = set()
    # novo buffer: cada bufferView usado é copiado (ou trocado pelo array novo do seu acessor), alinhado a 4 bytes
    usa = {}
    for i, a in enumerate(J['accessors']):
        if 'bufferView' in a: usa.setdefault(a['bufferView'], []).append(i)
    saida = bytearray(); vistas = []; mapa = {}
    def junta(bts, alvo_=None, stride=None):
        while len(saida) % 4: saida.append(0)
        v = {'buffer': 0, 'byteOffset': len(saida), 'byteLength': len(bts)}
        if alvo_: v['target'] = alvo_
        if stride: v['byteStride'] = stride
        saida.extend(bts); vistas.append(v); return len(vistas) - 1
    for iv, v in enumerate(J['bufferViews']):
        ac = usa.get(iv, [])
        if ac and all(i in esparsos for i in ac): pular.add(iv); continue
        if len(ac) == 1 and ac[0] in novos:
            arr, ct, nz = novos[ac[0]]; a = J['accessors'][ac[0]]
            n = arr.shape[1]; isz = arr.dtype.itemsize; stride = None
            if v.get('target') == 34962 and (n*isz) % 4:                          # atributo de vértice: passo múltiplo de 4
                pad = 4 - (n*isz) % 4; arr = np.hstack([arr, np.zeros((arr.shape[0], pad//isz), arr.dtype)]); stride = arr.shape[1]*isz
            mapa[iv] = junta(arr.tobytes(), v.get('target'), stride)
            a['componentType'] = ct; a.pop('byteOffset', None)
            if nz: a['normalized'] = True
            a.pop('min', None); a.pop('max', None)                                   # opcionais fora de POSITION
        else:
            mapa[iv] = junta(B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']], v.get('target'), v.get('byteStride'))
    for i, (nz, vals) in esparsos.items():
        a = J['accessors'][i]; a.pop('bufferView', None); a.pop('byteOffset', None)
        if len(nz) == 0: nz = np.array([0]); vals = np.zeros((1, 3), np.float32)
        ct = 5123 if nz.max() < 65535 else 5125
        a['sparse'] = {'count': int(len(nz)), 'indices': {'bufferView': junta(nz.astype(np.uint16 if ct == 5123 else np.uint32).tobytes()), 'componentType': ct},
                       'values': {'bufferView': junta(vals.tobytes())}, '_novo': True}
    for a in J['accessors']:
        if 'bufferView' in a: a['bufferView'] = mapa[a['bufferView']]
        sp = a.get('sparse')
        if sp and sp.pop('_novo', False): continue
        if sp:
            sp['indices']['bufferView'] = mapa[sp['indices']['bufferView']]; sp['values']['bufferView'] = mapa[sp['values']['bufferView']]
    for im in J.get('images', []):
        if 'bufferView' in im: im['bufferView'] = mapa[im['bufferView']]
    J['bufferViews'] = vistas; J['buffers'] = [{'byteLength': len(saida)}]
    # texturas embutidas como data: PNG → JPEG (fios do cabelo: ruído fino, o PNG quase não comprime)
    try:
        import base64, io
        from PIL import Image
        for im in J.get('images', []):
            u = im.get('uri', '')
            if u.startswith('data:image/png;base64,'):
                pic = Image.open(io.BytesIO(base64.b64decode(u.split(',', 1)[1]))).convert('RGB'); bf = io.BytesIO(); pic.save(bf, 'JPEG', quality=86)
                if bf.tell() < len(u)*0.6: im['uri'] = 'data:image/jpeg;base64,' + base64.b64encode(bf.getvalue()).decode()
    except ImportError: pass
    # posições continuam com min/max (obrigatório); o resto pode ficar sem
    for m in J['meshes']:
        for p in m['primitives']:
            pa = J['accessors'][p['attributes']['POSITION']]
            assert 'min' in pa and 'max' in pa
    if quant:
        for k in ('extensionsUsed', 'extensionsRequired'):
            J[k] = sorted(set(J.get(k, [])) | {'KHR_mesh_quantization'})
    js = json.dumps(J, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    while len(saida) % 4: saida.append(0)
    tot = 12 + 8 + len(js) + 8 + len(saida)
    out = struct.pack('<III', 0x46546C67, 2, tot) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(saida), 0x004E4942) + bytes(saida)
    open(sai, 'wb').write(out)
    import os
    print(f'{os.path.basename(ent)}: {os.path.getsize(ent)/1e6:.2f} MB → {len(out)/1e6:.2f} MB ({len(novos)} acessores compactados)')


# ======================================= modo novo =======================================
def _intocavel(J, no):
    """malhas que o motor lê ou mexe na hora (pessoa.js/avatar.js): ficam como no modo antigo"""
    if 'skin' not in no or 'mesh' not in no: return True
    m = J['meshes'][no['mesh']]
    if any(x.startswith('cabelo') or 'tufos' in x for x in (no.get('name', ''), m.get('name', ''))): return True   # avatar.js: cabelo pelo nome
    mats = {J['materials'][p['material']].get('name', '') if 'material' in p else '' for p in m['primitives']}
    if any('targets' in p for p in m['primitives']) or 'pele' in mats: return True
    if not no.get('name', '').startswith('pano_') and mats & {'camisa', 'calca'}: return True       # camiseta/calça "retas" do motor
    return any(x.startswith(('cabelo', 'esclera', 'iris', 'pupila', 'cilios', 'sobrancelha', 'dente', 'gengiva', 'caruncula')) for x in mats)


def _n8(nn):
    """normal unitária → byte: das direções k·n arredondadas (k = 64…127), a de menor ângulo (o shader normaliza a normal);
    erro médio 0,04° em vez de 0,17° com k = 127 só"""
    melhor = np.round(nn*127); cm = (melhor*nn).sum(1)/np.maximum(np.linalg.norm(melhor, axis=1), 1e-9)
    for k in range(64, 127):
        c = np.round(nn*k); cc = (c*nn).sum(1)/np.maximum(np.linalg.norm(c, axis=1), 1e-9); m = cc > cm; melhor[m] = c[m]; cm[m] = cc[m]
    return melhor.astype(np.int8)


def _novo(ent, sai, malhas=None, sem=frozenset(), com=frozenset(), log=print):
    J, B = ler(ent); A = J['accessors']; N = J['nodes']
    alvo = malhas or {'corpo', 'tenis.L', 'tenis.R', 'pano_camisa', 'pano_calca', 'cabelo_cartoes'}
    if not malhas:                                                               # e as camadas de roupa (camadas/*.py): malhas com esqueleto
        alvo |= {m.get('name') for m in J['meshes'] if any('JOINTS_0' in p['attributes'] for p in m['primitives'])}
    def le(i):
        a = A[i]; return a['_arr'] if '_arr' in a else dados(J, B, i)
    def novo(arr, ct, tipo, norm=False, mm=False):
        arr = np.ascontiguousarray(arr); a = {'componentType': ct, 'count': int(arr.shape[0]), 'type': tipo, '_arr': arr}
        if norm: a['normalized'] = True
        if mm:
            f = float if ct == 5126 else int; a['min'] = [f(x) for x in arr.min(0)]; a['max'] = [f(x) for x in arr.max(0)]
        A.append(a); return len(A) - 1
    usos = {}
    for n in N:
        if 'mesh' in n: usos[n['mesh']] = usos.get(n['mesh'], 0) + 1
    livres = {n['mesh']: n for n in N if 'mesh' in n and not _intocavel(J, n) and usos[n['mesh']] == 1}   # malha → nó (roupas e acessórios)
    matn = lambda p: J['materials'][p['material']].get('name', '') if 'material' in p else ''
    # ---- _AO e _REF onde o motor não lê (só pele, tecido camisa/calça e cabelo) ----
    if 'ao' not in sem:
        for mi in livres:
            for p in J['meshes'][mi]['primitives']:
                at = p['attributes']; mt = matn(p)
                if '_REF' in at and mt != 'pele': del at['_REF']
                if '_AO' in at and not mt.startswith(('pele', 'camisa', 'calca', 'cabelo')): del at['_AO']
    # ---- quantização (a do modo antigo; normais das roupas em byte) ----
    quant = False; troca = {}
    for mi, m in enumerate(J['meshes']):
        if m.get('name') not in alvo: continue
        n8 = 'n8' not in sem and mi in livres
        for p in m['primitives']:
            for nome, i in list(p['attributes'].items()):
                if i in troca: p['attributes'][nome] = troca[i]; continue
                a = A[i]
                if a['componentType'] != 5126 or 'sparse' in a: continue
                x = le(i)
                if nome.startswith('WEIGHTS_'):
                    s = x.sum(1, keepdims=True); s[s == 0] = 1
                    q = np.floor(x/s*255 + 0.5).astype(np.int32)
                    falta = 255 - q.sum(1); mx = q.argmax(1); q[np.arange(len(q)), mx] += falta   # soma exata
                    troca[i] = novo(q.astype(np.uint8), 5121, a['type'], True)
                elif nome.startswith('TEXCOORD_') and x.min() >= 0 and x.max() <= 1:
                    troca[i] = novo(np.floor(x*65535 + 0.5).astype(np.uint16), 5123, a['type'], True)
                elif nome == 'NORMAL':
                    nn = x/np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
                    troca[i] = novo(_n8(nn), 5120, 'VEC3', True) if n8 else novo(np.round(nn*32767).astype(np.int16), 5122, 'VEC3', True)
                    quant = True
                else: continue
                p['attributes'][nome] = troca[i]
            ii = p.get('indices')
            if ii is not None:
                if ii in troca: p['indices'] = troca[ii]
                elif A[ii]['componentType'] == 5125:
                    x = le(ii)
                    if x.max() < 65535: troca[ii] = p['indices'] = novo(x.astype(np.uint16), 5123, 'SCALAR')
            # _AO no byte livre da normal em byte (mesma linha de 4 bytes)
            at = p['attributes']
            if n8 and '_AO' in at and 'NORMAL' in at and A[at['NORMAL']]['componentType'] == 5120 and '_junto' not in A[at['NORMAL']] \
                    and A[at['_AO']]['count'] == A[at['NORMAL']]['count'] and A[at['_AO']]['type'] == 'SCALAR':
                x = le(at['_AO']).astype(np.float64)
                if A[at['_AO']].get('normalized'): x = x/{5121: 255.0, 5123: 65535.0}[A[at['_AO']]['componentType']]
                k = novo(np.floor(np.clip(x, 0, 1)*255 + 0.5).astype(np.uint8), 5121, 'SCALAR', True)
                A[at['NORMAL']]['_junto'] = k; A[k]['_dentro'] = at['NORMAL']; at['_AO'] = k
    # ---- posições das roupas em short: escala e centro nas matrizes inversas de um esqueleto só da malha ----
    if 'pos' in com:
        for mi, no in livres.items():
            prs = J['meshes'][mi]['primitives']
            if any(matn(p) in ('camisa', 'calca', 'meia') or matn(p).startswith('tenis_') for p in prs): continue   # tecido do motor (roupa=true)
            if any(A[p['attributes']['POSITION']]['componentType'] != 5126 or 'sparse' in A[p['attributes']['POSITION']] for p in prs): continue
            Ps = [le(p['attributes']['POSITION']).astype(np.float64) for p in prs]; tot = sum(len(x) for x in Ps)
            if tot < 300: continue                                                # o esqueleto novo custa ~1,4 kB
            lo = np.min([x.min(0) for x in Ps], 0); hi = np.max([x.max(0) for x in Ps], 0); c = (lo + hi)/2; s = max(float((hi - lo).max())/2, 1e-6)
            for p, x in zip(prs, Ps):
                p['attributes']['POSITION'] = novo(np.clip(np.round((x - c)/s*32767), -32767, 32767).astype(np.int16), 5122, 'VEC3', True, mm=True)
            sk = dict(J['skins'][no['skin']]); D = np.eye(4); D[:3, :3] *= s; D[:3, 3] = c
            M = le(sk['inverseBindMatrices']).astype(np.float64).reshape(-1, 4, 4).transpose(0, 2, 1) if 'inverseBindMatrices' in sk else np.tile(np.eye(4), (len(sk['joints']), 1, 1))
            sk['inverseBindMatrices'] = novo((M @ D).transpose(0, 2, 1).reshape(-1, 16).astype(np.float32), 5126, 'MAT4')
            sk.pop('name', None); J['skins'].append(sk); no['skin'] = len(J['skins']) - 1; quant = True
    # ---- formas (piscar): só as pálpebras mexem — POSITION do alvo vira acessor esparso (como no modo antigo) ----
    for m in J['meshes']:
        for p in m['primitives']:
            for t in p.get('targets', []):
                i = t.get('POSITION')
                if i is None or '_esparso' in A[i] or 'sparse' in A[i] or A[i]['componentType'] != 5126: continue
                x = le(i); nz = np.nonzero(np.abs(x).max(1) > 1e-7)[0]
                if len(nz) < 0.4*len(x):
                    if len(nz) == 0: nz = np.array([0]); vals = np.zeros((1, 3), np.float32)
                    else: vals = x[nz].astype(np.float32)
                    A[i]['_esparso'] = (nz, vals)
    # ---- texturas embutidas como data: → bloco binário (PNG → JPEG como no modo antigo, se houver PIL) ----
    import base64
    for im in J.get('images', []):
        u = im.get('uri', '')
        if not u.startswith('data:'): continue
        mime, b64 = u[5:].split(',', 1); mime = mime.split(';')[0]; raw = base64.b64decode(b64)
        if mime == 'image/png':
            try:
                import io
                from PIL import Image
                pic = Image.open(io.BytesIO(raw)).convert('RGB'); bf = io.BytesIO(); pic.save(bf, 'JPEG', quality=86)
                if bf.tell() < len(u)*0.6: raw = bf.getvalue(); mime = 'image/jpeg'
            except ImportError: pass
        if 'imagens' in sem: im['uri'] = 'data:' + mime + ';base64,' + base64.b64encode(raw).decode(); continue
        del im['uri']; im['_img'] = raw; im['mimeType'] = mime
    if quant:
        for k in ('extensionsUsed', 'extensionsRequired'):
            J[k] = sorted(set(J.get(k, [])) | {'KHR_mesh_quantization'})
    tri = sum(A[p['indices']]['count']//3 for m in J['meshes'] for p in m['primitives'] if 'indices' in p); out = _escreve(J, B)
    open(sai, 'wb').write(out)
    import os
    log(f'{os.path.basename(ent)}: {os.path.getsize(ent)/1e6:.2f} MB → {len(out)/1e6:.2f} MB (base64 {4*((len(out) + 2)//3)/1e6:.2f} MB), {tri} triângulos')


def _escreve(J, B):
    """GLB só com o que é usado: acessores juntos em poucas bufferViews (índices; vértices por passo; o resto) e as imagens"""
    A = J['accessors']; uso = {}; ordem = []; posicao = set()
    def ref(i, tipo):
        if i not in uso: uso[i] = tipo; ordem.append(i)
    for m in J['meshes']:
        for p in m['primitives']:
            for k, i in p['attributes'].items():
                ref(i, 'vert')
                if k == 'POSITION': posicao.add(i)
            if 'indices' in p: ref(p['indices'], 'idx')
            for t in p.get('targets', []):
                for k, i in t.items(): ref(i, 'vert'); posicao.add(i)
    for sk in J.get('skins', []):
        if 'inverseBindMatrices' in sk: ref(sk['inverseBindMatrices'], 'outro')
    for an in J.get('animations', []):
        for sp in an['samplers']: ref(sp['input'], 'outro'); ref(sp['output'], 'outro')
    def linhas(i):
        a = A[i]
        if '_esparso' in a: return None
        if '_arr' in a: x = a['_arr']
        elif 'bufferView' in a: x = dados(J, B, i)
        else: return None
        return np.ascontiguousarray(x).view(np.uint8).reshape(a['count'], -1)
    G = {}; onde = {}                                                            # grupo → bytes; acessor → (grupo, deslocamento)
    def poe(g, b, al):
        buf = G.setdefault(g, bytearray())
        while len(buf) % al: buf.append(0)
        o = len(buf); buf.extend(b); return o
    for i in ordem:
        a = A[i]
        if '_dentro' in a: continue                                              # vai na linha da normal
        R = linhas(i)
        if R is not None:
            if uso[i] == 'vert':
                w = R.shape[1]
                if '_junto' in a: R = np.hstack([R, linhas(a['_junto'])])
                S = (R.shape[1] + 3)//4*4
                if R.shape[1] < S: R = np.hstack([R, np.zeros((len(R), S - R.shape[1]), np.uint8)])
                onde[i] = (('v', S), poe(('v', S), R.tobytes(), S))
                if '_junto' in a: onde[a['_junto']] = (('v', S), onde[i][1] + w)
            else: onde[i] = ((uso[i],), poe((uso[i],), R.tobytes(), 4))
        if '_esparso' in a or 'sparse' in a:
            if '_esparso' in a:
                nz, vals = a['_esparso']; ict = 5123 if nz.max() < 65535 else 5125; ib = nz.astype(CT[ict]).tobytes(); vb = vals.tobytes()
            else:
                sp = a['sparse']; ict = sp['indices']['componentType']
                def bruto(r, tam):
                    v = J['bufferViews'][r['bufferView']]; o = v.get('byteOffset', 0) + r.get('byteOffset', 0); return B[o:o + tam]
                ib = bruto(sp['indices'], sp['count']*np.dtype(CT[ict]).itemsize)
                vb = bruto(sp['values'], sp['count']*NC[a['type']]*np.dtype(CT[a['componentType']]).itemsize)
            a['_sp'] = (int(len(ib)//np.dtype(CT[ict]).itemsize), ict, poe(('outro',), ib, 4), poe(('outro',), vb, 4))
    saida = bytearray(); vistas = []; vg = {}
    for g in sorted(G, key=lambda g: (g[0] != 'idx', g[0] == 'outro', g[1] if len(g) > 1 else 0)):
        while len(saida) % 4: saida.append(0)
        v = {'buffer': 0, 'byteOffset': len(saida), 'byteLength': len(G[g])}
        if g[0] == 'idx': v['target'] = 34963
        elif g[0] == 'v': v['target'] = 34962; v['byteStride'] = g[1]
        vg[g] = len(vistas); vistas.append(v); saida.extend(G[g])
    for im in J.get('images', []):
        if '_img' in im: b = im.pop('_img')
        elif 'bufferView' in im:
            v = J['bufferViews'][im['bufferView']]; b = B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        else: continue
        while len(saida) % 4: saida.append(0)
        im['bufferView'] = len(vistas); vistas.append({'buffer': 0, 'byteOffset': len(saida), 'byteLength': len(b)}); saida.extend(b)
    novo = {i: k for k, i in enumerate(ordem)}; ac = []
    for i in ordem:
        a = A[i]; b = {k: v for k, v in a.items() if not k.startswith('_') and k not in ('bufferView', 'byteOffset', 'sparse')}
        if i in onde:
            g, o = onde[i]; b['bufferView'] = vg[g]
            if o: b['byteOffset'] = o
        if '_sp' in a:
            n, ict, oi, ov = a['_sp']; si = {'bufferView': vg[('outro',)], 'componentType': ict}; sv = {'bufferView': vg[('outro',)]}
            if oi: si['byteOffset'] = oi
            if ov: sv['byteOffset'] = ov
            b['sparse'] = {'count': n, 'indices': si, 'values': sv}
        if uso[i] == 'vert' and i not in posicao: b.pop('min', None); b.pop('max', None)   # opcionais fora de POSITION
        ac.append(b)
    for m in J['meshes']:
        for p in m['primitives']:
            p['attributes'] = {k: novo[i] for k, i in p['attributes'].items()}
            if 'indices' in p: p['indices'] = novo[p['indices']]
            if 'targets' in p: p['targets'] = [{k: novo[i] for k, i in t.items()} for t in p['targets']]
    for sk in J.get('skins', []):
        if 'inverseBindMatrices' in sk: sk['inverseBindMatrices'] = novo[sk['inverseBindMatrices']]
    for an in J.get('animations', []):
        for sp in an['samplers']: sp['input'] = novo[sp['input']]; sp['output'] = novo[sp['output']]
    J['accessors'] = ac; J['bufferViews'] = vistas; J['buffers'] = [{'byteLength': len(saida)}]
    for m in J['meshes']:
        for p in m['primitives']:
            pa = J['accessors'][p['attributes']['POSITION']]
            assert 'min' in pa and 'max' in pa
    js = json.dumps(J, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    while len(saida) % 4: saida.append(0)
    tot = 12 + 8 + len(js) + 8 + len(saida)
    return struct.pack('<III', 0x46546C67, 2, tot) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(saida), 0x004E4942) + bytes(saida)


def main():
    arg = sys.argv[1:]
    malhas = None; sem = set(); com = set()
    if '--malhas' in arg:
        k = arg.index('--malhas'); malhas = set(arg[k + 1].split(',')); del arg[k:k + 2]
    if '--sem' in arg:
        k = arg.index('--sem'); sem = set(arg[k + 1].split(',')); del arg[k:k + 2]
    if '--com' in arg:
        k = arg.index('--com'); com = set(arg[k + 1].split(',')); del arg[k:k + 2]
    for x in (sem - {'n8', 'ao', 'imagens'}) | (com - {'pos'}): sys.exit(f'passo desconhecido: {x}')
    antigo = '--antigo' in arg
    if antigo: arg.remove('--antigo')
    ent, sai = arg[0], arg[1]
    if antigo: _antigo(ent, sai, malhas)
    else: _novo(ent, sai, malhas, sem, com)


if __name__ == '__main__':
    main()
