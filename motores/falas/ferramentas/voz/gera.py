"""Pipeline de voz: grava as falas de um JSON com o Kokoro (offline), alinha as sílabas do motor de falas (silabas.js) aos fonemas
que o próprio modelo diz e escreve as gravações e o índice que voz.js lê.

Uso:  VOZ_MODELOS=<pasta> python3 motores/falas/ferramentas/voz/gera.py <falas.json> <elenco.json> <saída>
  A pasta tem kokoro-v1.0.int8.onnx (o do release model-files-v1.1 do kokoro-onnx: esse informa a duração de cada fonema) e
  voices-v1.0.bin. Os modelos ficam fora do repositório. Precisa de: pip install kokoro-onnx soundfile num2words; ffmpeg; node.
  As gravações ficam guardadas em <pasta>/cache (pela frase): rodar de novo só grava o que mudou.

falas.json: [{ "quem": "Nome", "texto": "…", "frases": [{ "e": "sorriso", "i": 0.6, "tom": null }, …] }]
  texto pode ter marcas [expressão]; textos longos viram páginas como na caixa de diálogo (paginasDe). frases (opcional): a emoção
  de cada frase da página, na ordem (a última vale para as que sobrarem); com ela, cada frase sai na velocidade da emoção e com a
  pausa da emoção depois (emocaoDe do motor). Sem ela, a página sai de uma vez.
elenco.json: { "personagens": { "Nome": { "mix": { "pm_alex": 1 }, "vel": 1.0, "tom": 0 } } }
  mix: média ponderada dos vetores de estilo das vozes do Kokoro (de qualquer língua; a leitura é sempre em pt-br); vel: a
  velocidade de base; tom: semitons (ffmpeg rubberband, formantes preservados, sem mudar a duração nem os tempos das sílabas).
Saída: <saída>/<pessoa>/<8 do sha1 da chave>.webm (Opus) e .mp3, e <saída>/vozes.json: { chave: { a, d, s, e } } (voz.js).

Alinhamento: o modelo devolve quando cada fonema é dito (quadros de 25 ms). Os núcleos de sílaba (vogal, com a semivogal e o til
juntos; a marca de tônica abre um núcleo) são casados com as sílabas do motor por programação dinâmica (custo pela vogal e pelo
começo de palavra; aceita 2↔1 e pular). Cada sílaba vira [início, início da vogal, fim] em centésimos de segundo; o ataque (as
consoantes antes da vogal, quantas a sílaba escrita tem) vai do início ao início da vogal. O envelope (RMS a 100 Hz, 0..35 em base
36) vai junto.
"""
import os, sys, re, json, hashlib, subprocess, tempfile
import numpy as np, soundfile as sf

AQUI = os.path.dirname(os.path.abspath(__file__))
MOD = os.environ.get('VOZ_MODELOS') or sys.exit('VOZ_MODELOS=<pasta com kokoro-v1.0.int8.onnx e voices-v1.0.bin>')
SR = 24000
LUFS, PICO = -18.0, -1.5
CACHE = os.path.join(MOD, 'cache'); os.makedirs(CACHE, exist_ok=True)

def falar(s):
    """o texto que o Kokoro lê: números por extenso; aspas e travessões fora"""
    from num2words import num2words
    s = re.sub(r'\d+', lambda m: num2words(int(m.group(0)), lang='pt_BR'), s)
    s = re.sub(r'[«»“”"]', '', s).replace('—', ', ').replace('…', '.')
    return re.sub(r'\s+', ' ', s).strip()

def kokoro():
    from kokoro_onnx import Kokoro
    k = kokoro.k = getattr(kokoro, 'k', None) or Kokoro(f'{MOD}/kokoro-v1.0.int8.onnx', f'{MOD}/voices-v1.0.bin')
    if not k.has_timings: sys.exit('este kokoro-v1.0.int8.onnx não informa durações: use o do release model-files-v1.1')
    return k

def estilo(mix):
    """o vetor de estilo da voz: a média ponderada dos vetores das vozes do Kokoro (mix: {voz: peso}; a língua é sempre pt-br)"""
    k = kokoro(); v = sum(k.get_voice_style(n).astype(np.float64)*w for n, w in mix.items())/sum(mix.values())
    return v.astype(np.float32)

def grava(txt, vel, voz):
    """áudio e tempos dos fonemas da frase (com cache). voz: a receita do elenco ({mix:{voz: peso}})"""
    rid = json.dumps(voz['mix'], sort_keys=True)
    h = hashlib.sha1(f'{rid}|{vel}|{txt}'.encode()).hexdigest()[:16]; w, j = f'{CACHE}/{h}.wav', f'{CACHE}/{h}.json'
    if os.path.exists(w) and os.path.exists(j): return sf.read(w, dtype='float32')[0], json.load(open(j))
    k = kokoro()
    a, sr, tm = k.create_timed(falar(txt), voice=estilo(voz['mix']), lang='pt-br', speed=vel); assert sr == SR
    fon = [[t.phoneme, t.start, t.end] for t in tm]; sf.write(w, a, SR); json.dump(fon, open(j, 'w'), ensure_ascii=False)
    return a, fon

def grava_pagina(p, voz):
    """a página frase a frase, cada uma na velocidade da emoção (vezes a da voz), sem o silêncio das pontas, com a pausa da emoção
    entre uma e outra (um ' ' nos fonemas marca a pausa); sem emoção anotada ou com uma frase só, a página de uma vez"""
    F = p.get('frases') or []
    if len(F) < 2: return grava(p['txt'], round(voz['vel']*(F[0]['vel'] if F else 1.0), 3), voz)
    A, fon, t = [], [], 0.0
    for k, f in enumerate(F):
        a, fo = grava(f['txt'], round(voz['vel']*f['vel'], 3), voz)
        r = rms(a); on = np.where(r > r.max()*10**(-42/20))[0]
        i0 = max(0, on[0]*SR//100 - int(0.03*SR)); i1 = min(len(a), (on[-1] + 1)*SR//100 + int(0.06*SR)); d0 = i0/SR
        a = a[i0:i1].copy(); fade = int(0.006*SR); a[:fade] *= np.linspace(0, 1, fade); a[-fade:] *= np.linspace(1, 0, fade)
        fon += [[q, t + max(0.0, t0 - d0), t + min(len(a)/SR, max(0.0, t1 - d0))] for q, t0, t1 in fo]
        A.append(a); t += len(a)/SR
        if k < len(F) - 1:
            pz = int(round(f['pausa']*SR)); A.append(np.zeros(pz, np.float32)); fon.append([' ', t, t + pz/SR]); t += pz/SR
    return np.concatenate(A), fon

# ---------- núcleos de sílaba nos fonemas ----------
VOG = set('aeiouɐɛɔæɪʊɨyøœɘɵʌɑɒ'); JUNTA = set('\u0303ːˑ\u0329\u032f'); TONICA = set('ˈˌ'); SEMI = set('ɪʊiujw')
SEP = set(' ,.!?;:…—-')   # (o ə que o espeak põe entre consoantes, mˈaɾəʒeɪŋs, não é sílaba: fica fora de VOG)
CLS = {**{c:'a' for c in 'aɐæɑʌ'}, **{c:'e' for c in 'eɛəɘ'}, **{c:'i' for c in 'iɪɨyj'}, **{c:'o' for c in 'oɔøœɵɒ'}, **{c:'u' for c in 'uʊw'}}
def nucleos(fon):
    """[{ a:índice do 1º token, b:índice depois do último, cls, ini:começo de palavra }]"""
    N, cur, ini = [], None, True
    for i, (p, t0, t1) in enumerate(fon):
        if p in SEP: cur = None; ini = True; continue
        if p in TONICA: cur = None; continue
        if p in JUNTA and cur: cur['b'] = i + 1; continue
        v = p in VOG
        if v and cur and cur['b'] == i and p in SEMI: cur['b'] = i + 1; continue          # semivogal (ditongo decrescente)
        if p in 'jw' and cur and cur['b'] == i: cur['b'] = i + 1; continue
        nx = fon[i + 1][0] if i + 1 < len(fon) else ' '
        if p in 'jw' and nx not in VOG and nx not in TONICA: v = True                     # j, w sem vogal ao lado: a vogal reduzida (dʒj, ɡw)
        if v:
            a = i - 1 if i and fon[i - 1][0] in TONICA else i                                 # a marca de tônica abre o núcleo
            cur = {'a':a, 'v':i, 'b':i + 1, 'cls':CLS.get(p, 'a'), 'ini':ini}; N.append(cur); ini = False
        else: cur = None
    return N

VCLS = {**{c:'a' for c in 'aáàâã'}, **{c:'e' for c in 'eéê'}, **{c:'i' for c in 'ií'}, **{c:'o' for c in 'oóôõ'}, **{c:'u' for c in 'uú'}}
LETRA = re.compile(r'[a-zà-öø-ÿ]', re.I)
def dist(a, b):
    if a == b: return 0.0
    return 0.3 if {a, b} in ({'o', 'u'}, {'e', 'i'}, {'e', 'a'}) else 1.0
def alinha(S, txt, N):
    """S: sílabas do motor (i: índice da vogal no texto). Devolve, por sílaba, a lista de núcleos dela (ou [] se pulada) e a fração"""
    ini = []
    for s in S:
        j = s['iv'] - 1
        while j >= 0 and LETRA.match(txt[j]) and VCLS.get(txt[j].lower()) is None: j -= 1
        ini.append(j < 0 or not LETRA.match(txt[j]))
    n, m, INF = len(S), len(N), 1e9
    C = np.full((n + 1, m + 1), INF); P = {}; C[0, 0] = 0
    def ok(i, j, c, de):
        if c < C[i, j]: C[i, j] = c; P[(i, j)] = de
    for i in range(n + 1):
        for j in range(m + 1):
            c = C[i, j]
            if c >= INF: continue
            if i < n and j < m:
                vs = VCLS.get(S[i]['c'].lower(), 'a')
                ok(i + 1, j + 1, c + dist(vs, N[j]['cls']) + 0.6*(ini[i] != N[j]['ini']), (i, j, '11'))
            if i + 1 < n and j < m: ok(i + 2, j + 1, c + 1.2 + 0.6*ini[i + 1], (i, j, '21'))
            if i < n and j + 1 < m: ok(i + 1, j + 2, c + 1.2 + 0.6*N[j + 1]['ini'], (i, j, '12'))
            if i < n: ok(i + 1, j, c + 2.0, (i, j, '10'))
            if j < m: ok(i, j + 1, c + 2.0, (i, j, '01'))
    i, j, par = n, m, [None]*n; mov = {}
    while (i, j) != (0, 0):
        pi, pj, t = P[(i, j)]; mov[t] = mov.get(t, 0) + 1
        if t == '11': par[pi] = ([pj], 0, 1)
        elif t == '21': par[pi] = ([pj], 0, 0.5); par[pi + 1] = ([pj], 0.5, 1)
        elif t == '12': par[pi] = ([pj, pj + 1], 0, 1)
        elif t == '10': par[pi] = ([], 0, 1)
        i, j = pi, pj
    return par, ini, mov, C[n, m]

def onset_letras(txt, i):
    """quantas consoantes a sílaba escrita tem antes da vogal (0, 1 ou 2; ch, lh, nh, qu, gu contam 1)"""
    j = i - 1; on = ''
    while j >= 0 and LETRA.match(txt[j]) and VCLS.get(txt[j].lower()) is None: on = txt[j].lower() + on; j -= 1
    if not on: return 0
    if len(on) > 1 and re.fullmatch(r'[pbtdcgfv][rl]', on[-2:]): return 2
    return 1

def tempos(S, txt, fon, N, par):
    """[t0, tv, t1] (s) por sílaba"""
    T = []
    for k, s in enumerate(S):
        ns, fa, fb = par[k]
        if not ns: T.append(None); continue
        a, b = N[ns[0]]['a'], N[ns[-1]]['b']
        va, vb = fon[a][1], fon[b - 1][2]
        tv, te = va + (vb - va)*fa, va + (vb - va)*fb
        t0 = tv
        if fa == 0:
            # o ataque: as consoantes logo antes do núcleo (dʒ e tʃ são uma), quantas a sílaba escrita tem
            q, j = onset_letras(txt, s['iv']), a - 1
            while q > 0 and j >= 0 and fon[j][0] not in SEP and fon[j][0] not in VOG and fon[j][0] not in TONICA and fon[j][0] not in JUNTA:
                if j > 0 and fon[j][0] in 'ʒʃ' and fon[j - 1][0] in 'dt': j -= 1
                t0 = fon[j][1]; j -= 1; q -= 1
        T.append([t0, tv, te, b])
    # o fim: até o começo da sílaba seguinte na mesma palavra, ou até o fim das consoantes antes do espaço
    for k, x in enumerate(T):
        if x is None: continue
        t0, tv, te, b = x; nx = next((T[q] for q in range(k + 1, len(T)) if T[q]), None)
        j = b
        while j < len(fon) and fon[j][0] not in SEP and fon[j][0] not in VOG and fon[j][0] not in TONICA: j += 1
        fim = fon[j - 1][2] if j > b else te
        if nx and nx[0] <= fim + 1e-6: fim = max(te, nx[0])
        T[k] = [t0, tv, max(fim, tv + 0.02)]
    # pulada: divide o vão entre as vizinhas
    for k in range(len(T)):
        if T[k] is None:
            a = next((T[q][2] for q in range(k - 1, -1, -1) if T[q]), 0.0); b = next((T[q][0] for q in range(k + 1, len(T)) if T[q]), a + 0.15)
            T[k] = [a, a + (b - a)*0.3, b]
    return T

def calibra(a, fon):
    """o modelo marca os fonemas ~50 ms depois de onde eles soam: mede o deslocamento que melhor casa vogais (alto) e consoantes
    surdas (baixo) com o log da energia do áudio, em passos de 5 ms, e o devolve em segundos (negativo: o som vem antes)"""
    h = SR//200; n = len(a)//h; le = np.log(np.sqrt((a[:n*h].reshape(n, h)**2).mean(1)) + 1e-4); le -= le.mean(); s = np.zeros(n)
    for p, t0, t1 in fon: s[int(t0*200):int(t1*200)] = 1 if p in VOG else -1 if p in 'ptkfsʃ' else 0
    s -= s.mean(); return 0.005*max(range(-30, 31), key=lambda l: float(np.dot(s[max(0, -l):n - max(0, l)], le[max(0, l):n - max(0, -l)])))

# ---------- volume, pontas, codificação ----------
def ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)
def lufs(a):
    with tempfile.NamedTemporaryFile(suffix='.wav') as f:
        sf.write(f.name, a, SR); r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f.name, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
def rms(a, hop=SR//100):
    n = len(a)//hop; return np.sqrt((a[:n*hop].reshape(n, hop)**2).mean(1) + 1e-12)
def pontas(a):
    """corta o silêncio do começo e do fim (40 ms antes da fala, 150 ms depois)"""
    r = rms(a); lim = r.max()*10**(-42/20); on = np.where(r > lim)[0]
    i0 = max(0, on[0]*SR//100 - int(0.04*SR)); i1 = min(len(a), (on[-1] + 1)*SR//100 + int(0.15*SR)); return i0, i1
def decodifica(f):
    with tempfile.NamedTemporaryFile(suffix='.wav') as w:
        ff('-i', f, '-ac', '1', '-ar', str(SR), w.name); return sf.read(w.name, dtype='float32')[0]
def atraso(a, b):
    """quanto b está atrasado em relação a a (ms), pelo envelope de 1 ms"""
    h = SR//1000; ea, eb = rms(a, h), rms(b, h); n = min(len(ea), len(eb)); ea, eb = ea[:n] - ea[:n].mean(), eb[:n] - eb[:n].mean()
    L = range(-60, 61); return max(L, key=lambda l: float(np.dot(ea[max(0, -l):n - max(0, l)], eb[max(0, l):n - max(0, -l)])))

# ---------- tom, preparo da página, utilidades ----------
def slug(s):
    import unicodedata
    s = unicodedata.normalize('NFD', s); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

def poe_tom(a, st):
    """sobe/desce o tom em st semitons sem mudar a duração nem os formantes (rubberband); devolve alinhado ao original"""
    if not st: return a
    with tempfile.TemporaryDirectory() as d:
        sf.write(f'{d}/a.wav', a, SR)
        ff('-i', f'{d}/a.wav', '-af', f'rubberband=pitch={2**(st/12):.5f}:formant=preserved:pitchq=quality', f'{d}/b.wav')
        b = sf.read(f'{d}/b.wav', dtype='float32')[0]
    l = atraso(a, b)*SR//1000                                            # (o rubberband atrasa uns ms: volta para o lugar)
    b = np.concatenate([b[l:], np.zeros(max(0, l), np.float32)]) if l >= 0 else np.concatenate([np.zeros(-l, np.float32), b[:l]])
    n = len(a); return (b[:n] if len(b) >= n else np.concatenate([b, np.zeros(n - len(b), np.float32)])).astype(np.float32)

def prepara(p, voz):
    """grava, alinha e trata a página (tom, volume, pontas): (a, T, N, mov, custo, fon, d0, lag)"""
    a, fon = grava_pagina(p, voz); lag = calibra(a, fon); fon = [[q, max(0.0, t0 + lag), max(0.0, t1 + lag)] for q, t0, t1 in fon]
    N = nucleos(fon); S = p['silabas']
    par, ini, mov, custo = alinha(S, p['txt'], N); T = tempos(S, p['txt'], fon, N, par)
    a = poe_tom(a, voz.get('tom', 0))
    g = 10**((LUFS - lufs(a))/20); a = a*g; pk = np.abs(a).max()
    if pk > 10**(PICO/20): a = a*(10**(PICO/20)/pk)
    i0, i1 = pontas(a); a = a[i0:i1].copy(); d0 = i0/SR
    fade = int(0.008*SR); a[:fade] *= np.linspace(0, 1, fade); a[-fade:] *= np.linspace(1, 0, fade)
    T = [[max(0.0, x - d0) for x in t] for t in T]
    return a, T, N, mov, custo, fon, d0, lag

def mp3(a, f, kbps=64):
    with tempfile.NamedTemporaryFile(suffix='.wav') as w:
        sf.write(w.name, a, SR); ff('-i', w.name, '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-ac', '1', f)

def receita(E, quem):
    p = E['personagens'].get(quem)
    if not p: return None
    r = dict(E.get('grupos', {}).get(p['grupo'], {})) if p.get('grupo') else {}
    r.update({k: v for k, v in p.items() if k in ('mix', 'vel', 'tom')}); r.setdefault('vel', 1.0); r.setdefault('tom', 0.0); return r

def main():
    if len(sys.argv) < 4: sys.exit(__doc__)
    falas, elenco, SAI = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
    E = json.load(open(elenco, encoding='utf-8'))
    pags = json.loads(subprocess.run(['node', os.path.join(AQUI, 'paginas.mjs'), falas], capture_output=True, text=True, check=True).stdout)
    idx_arq = os.path.join(SAI, 'vozes.json')
    idx = json.load(open(idx_arq, encoding='utf-8')) if os.path.exists(idx_arq) else {}
    brutos = []
    for p in pags:
        voz = receita(E, p['quem'])
        if not voz: print('sem voz no elenco:', p['quem'], flush=True); continue
        brutos.append((p, *prepara(p, voz)))
    if not brutos: return
    ref = np.percentile(np.concatenate([rms(b[1]) for b in brutos]), 98); kb, dur = 0.0, 0.0   # o envelope na mesma escala em todas
    for p, a, T, N, mov, custo, fon, d0, lag in brutos:
        nome = slug(p['quem']) + '/' + hashlib.sha1(p['chave'].encode()).hexdigest()[:8]; os.makedirs(os.path.dirname(f'{SAI}/{nome}'), exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix='.wav') as w:
            sf.write(w.name, a, SR)
            ff('-i', w.name, '-c:a', 'libopus', '-b:a', '24k', '-application', 'voip', f'{SAI}/{nome}.webm')
            ff('-i', w.name, '-c:a', 'libmp3lame', '-b:a', '40k', '-ac', '1', f'{SAI}/{nome}.mp3')
        e = np.clip(rms(a)/ref, 0, 1); env = ''.join(np.base_repr(int(round(v*35)), 36).lower() for v in e)
        idx[p['chave']] = {'a':nome, 'd':round(len(a)/SR, 2), 's':[int(round(x*100)) for t in T for x in t], 'e':env}
        kb += (os.path.getsize(f'{SAI}/{nome}.webm') + os.path.getsize(f'{SAI}/{nome}.mp3'))/1024; dur += len(a)/SR
        print(json.dumps(dict(arq=nome, dur=round(len(a)/SR, 2), silabas=len(p['silabas']), nucleos=len(N), movimentos=mov,
                              custo=round(float(custo), 2), calibra_ms=round(lag*1000)), ensure_ascii=False), flush=True)
    json.dump(idx, open(idx_arq, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(brutos), 'páginas,', round(dur, 1), 's,', round(kb), 'kB', flush=True)

if __name__ == '__main__':
    main()
