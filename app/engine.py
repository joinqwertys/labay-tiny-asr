"""TinyASR через ctypes + декодирование любых форматов (PyAV) + разделение по голосам (sherpa-onnx)."""
import ctypes as C, difflib, json, os, pathlib, tempfile, threading, wave
import av, numpy as np, sherpa_onnx
import aec, parakeet, separate

R = pathlib.Path(__file__).resolve().parent.parent
MODELS, DIAR = R / 'models', R / 'diar'
LANGS = {k: v for k, v in json.loads((R / 'app/langs.json').read_text()).items() if (MODELS / v).is_file()}
SR = 16000
VOX = DIAR / 'voxlock'
HAS_VOX = all((VOX / x).is_file() for x in ('enroll.onnx', 'chunk_int8.onnx'))  # необязательная модель
# модели голосов на выбор; пороги ниже подходят всем трём, проверено
EMBS = [x for x in ('eres2net', 'campplus', 'resnet34') if (DIAR / (x + '.onnx')).is_file()]
_n = os.cpu_count() or 4
CPUS = max(min(_n, 4), _n // 2)  # по потоку на ядро: на всех логических потоках голоса, текст и сжатие звука мешают друг другу
FILE_ONLY = {'protocol_whitelist': 'file'}  # файл-плейлист не заставит декодер пойти в сеть

L = C.CDLL(str(R / 'app/tinyasr.dll'))
P, S, Z = C.c_void_p, C.c_char_p, C.c_size_t
FP = C.POINTER(C.c_float)
for name, res, args in [
    ('tinyasr_load_file', P, [S, S, S, Z]),
    ('tinyasr_set_para_file', C.c_int, [P, S, S, Z]),
    ('tinyasr_set_threads', None, [P, C.c_uint32]),
    ('tinyasr_file_new', P, [P, S, C.c_uint32, S, Z]),
    ('tinyasr_file_set_context', None, [P, S, S, S, C.c_float]),
    ('tinyasr_file_push', None, [P, FP, Z]),
    ('tinyasr_file_finish', None, [P]),
    ('tinyasr_file_next', S, [P]),
    ('tinyasr_file_free', None, [P]),
    ('tinylid_load', P, [S, Z]),
    ('tinylid_set_vad', C.c_int32, [P, S, Z]),
    ('tinylid_set_threads', None, [P, C.c_uint32]),
    ('tinylid_speech', C.c_int64, [P, FP, Z, FP]),
    ('tinylid_detect', C.c_int32, [P, FP, Z, S, S, Z, FP]),
]:
    f = getattr(L, name); f.restype = res; f.argtypes = args

_models, _lid, _lock = {}, None, threading.Lock()


class UserError(Exception):
    """Ожидаемая ошибка; текст - ключ перевода из i18n.js."""


def _asr(pack):
    with _lock:
        if pack not in _models:
            err = C.create_string_buffer(512)
            m = L.tinyasr_load_file(str(MODELS / pack).encode(), str(MODELS / 'silero_vad.onnx').encode(), err, 512)
            if not m: raise RuntimeError(err.value.decode())
            if not L.tinyasr_set_para_file(m, str(MODELS / 'tinypar.tpar').encode(), err, 512):
                raise RuntimeError(err.value.decode())
            L.tinyasr_set_threads(m, CPUS)
            _models[pack] = m
        return _models[pack]


def decode(path):
    """Любой аудио/видеофайл -> моно float32 16 кГц."""
    try:
        with av.open(str(path), options=FILE_ONLY) as c:
            if not c.streams.audio: raise UserError('no_audio_track')
            rs, out = av.AudioResampler('flt', 'mono', SR), []
            for fr in c.decode(c.streams.audio[0]):
                fr.pts = None
                out += [f.to_ndarray().reshape(-1) for f in rs.resample(fr)]
            out += [f.to_ndarray().reshape(-1) for f in rs.resample(None)]
    except av.FFmpegError:
        raise UserError('bad_file')
    if not out: raise UserError('no_sound')
    return np.ascontiguousarray(np.concatenate(out), dtype=np.float32)


def probe(path):
    """Есть ли в файле звук и сколько он длится, без расшифровки. Длина может быть неизвестна."""
    try:
        with av.open(str(path), options=FILE_ONLY) as c:
            if not c.streams.audio: raise UserError('no_audio_track')
            a = c.streams.audio[0]
            return float(a.duration * a.time_base) if a.duration else c.duration / 1e6 if c.duration else None
    except av.FFmpegError: raise UserError('bad_file')


def peaks(path, n=160):
    """Громкость записи в n точках, 0..1, для волны в плеере. Читает поток по кадрам, поэтому память не зависит от длины."""
    try:
        with av.open(str(path), options=FILE_ONLY) as c:
            if not c.streams.audio: return []
            v = []
            for fr in c.decode(c.streams.audio[0]):
                x = fr.to_ndarray(); k = 1 if x.dtype.kind == 'f' else np.iinfo(x.dtype).max
                v.append(float(np.sqrt(np.mean((x[..., ::4].astype(np.float32) / k) ** 2))))
    except av.FFmpegError: return []
    if not v: return []
    v = np.array([a.max() for a in np.array_split(np.array(v), min(n, len(v)))])
    return [round(float(x), 2) for x in (v / max(float(v.max()), 1e-4)) ** .7]


def finalize(path):
    """Браузер пишет webm без длительности, и плееры не могут перематывать. Перекладываем без перекодирования."""
    tmp = path.with_name(path.stem + '.tmp.webm')
    try:
        with av.open(str(path), options=FILE_ONLY) as i, av.open(str(tmp), 'w') as o:
            a = i.streams.audio[0]; b = o.add_stream_from_template(a)
            for p in i.demux(a):
                if p.dts is not None: p.stream = b; o.mux(p)
        tmp.replace(path)
    except Exception:  # исходная запись цела, её и оставляем
        tmp.unlink(missing_ok=True)


def encode(pcm, path):
    """Моно 16 кГц -> webm/opus, около 14 МБ на час."""
    with av.open(str(path), 'w', format='webm') as c:
        s = c.add_stream('libopus', rate=48000, layout='mono'); s.bit_rate = 32000
        rs, fifo, n = av.AudioResampler('flt', 'mono', 48000), av.AudioFifo(), 0
        def out(final=False):
            nonlocal n
            while (g := fifo.read(960, partial=final)) is not None:
                g.pts, n = n, n + g.samples
                c.mux(s.encode(g))
        for i in range(0, len(pcm), SR * 10):
            f = av.AudioFrame.from_ndarray(pcm[None, i:i + SR * 10], format='flt', layout='mono'); f.sample_rate = SR
            for g in rs.resample(f): g.pts = None; fifo.write(g)
            out()
        for g in rs.resample(None): g.pts = None; fifo.write(g)
        out(True); c.mux(s.encode(None))


def _level(x):
    """Выравнивает громкость дорожки по громким местам; почти тишину не усиливает."""
    if len(x) < 1600: return x
    r = np.sqrt((x[:len(x) // 1600 * 1600].reshape(-1, 1600) ** 2).mean(axis=1))
    p = float(np.percentile(r, 95))
    return x * min(10, 0.1 / p) if p > 0.0005 else x


def align(mic, sys_wav, offset):
    """Микрофон и звук компьютера на общей шкале времени: две дорожки одной длины и громкости.
    offset - на сколько секунд звук компьютера начался позже микрофона.
    Если собеседники звучали из колонок, их голос из микрофона вычитается."""
    b = np.frombuffer(pathlib.Path(sys_wav).read_bytes()[44:], dtype='<i2').astype(np.float32) / 32768
    k = int(offset * SR)
    b = np.concatenate([np.zeros(k, np.float32), b]) if k > 0 else b[-k:]
    n = max(len(mic), len(b))
    if len(mic): mic = aec.cancel(mic, b, max(1, CPUS // 2))[0]
    return [np.ascontiguousarray(np.pad(_level(x), (0, n - len(x))).clip(-1, 1), dtype=np.float32) for x in (mic, b)]


def mix(a, b): return np.ascontiguousarray((a + b).clip(-1, 1), dtype=np.float32)


def _load_lid():
    global _lid
    with _lock:
        if _lid is None:
            b = (MODELS / 'tinylid.bin').read_bytes(); v = (MODELS / 'silero_vad.onnx').read_bytes()
            _lid = L.tinylid_load(b, len(b))
            L.tinylid_set_vad(_lid, v, len(v)); L.tinylid_set_threads(_lid, 4)


def _which(part, langs):
    """(язык, уверенность) для куска звука или None, если речи не слышно."""
    lang, p = C.create_string_buffer(64), C.c_float()
    part = np.ascontiguousarray(part, dtype=np.float32)
    if L.tinylid_detect(_lid, part.ctypes.data_as(FP), len(part), langs.encode(), lang, 64, C.byref(p)) == 1:
        return lang.value.decode(), p.value


def detect_lang(pcm):
    _load_lid()
    # начало записи бывает тишиной: идём по двухминутным кускам, пока не найдётся речь
    for i in range(0, len(pcm), 120 * SR):
        if r := _which(pcm[i:i + 120 * SR], ','.join(LANGS)): return r
    raise UserError('no_speech')


def _has_speech(x):
    _load_lid()
    x = np.ascontiguousarray(x, dtype=np.float32); out = np.empty_like(x)
    return L.tinylid_speech(_lid, x.ctypes.data_as(FP), len(x), out.ctypes.data_as(FP)) > 0


def _two_langs(pcm, langs, progress, terms, asr):
    """Распознаёт запись на обоих языках и для каждой фразы берёт текст того языка, который в ней слышен."""
    tr = [transcribe(pcm, l, lambda x, k=k: progress((k + x) / 2), terms, asr) for k, l in enumerate(langs)]
    # фразы [начало, конец]: режем по паузам и концам предложений, длинные ещё и по коротким паузам
    ph, stop = [], 0
    for w in sorted((w for t in tr for w in t if w['text'].strip()), key=lambda w: w['start']):
        end = min(w['end'], w['start'] + 0.8)  # конец слова бывает растянут до следующего
        gap = w['start'] - ph[-1][1] if ph else 9
        if gap > 0.3 or (stop and w['start'] > stop + 0.15) or (gap > 0.08 and w['start'] - ph[-1][0] > 8): ph.append([w['start'], end]); stop = 0
        else: ph[-1][1] = max(ph[-1][1], end)
        if w['text'].rstrip().endswith(('.', '?', '!', '…')): stop = w['start']
    if not ph: return []
    _load_lid()
    heard = [_which(pcm[int(a * SR):int(b * SR)], ','.join(langs)) for a, b in ph]
    # короткой фразе верим, только если язык слышен уверенно, иначе берём язык ближайшей надёжной
    sure = [i for i, (h, (a, b)) in enumerate(zip(heard, ph)) if h and (b - a >= 2 or h[1] > 0.7)]
    out, cuts = [], [a for a, _ in ph[1:]] + [float('inf')]
    lo = float('-inf')
    for i, hi in enumerate(cuts):
        j = min(sure, key=lambda j: max(ph[j][0] - ph[i][1], ph[i][0] - ph[j][1], 0), default=None)
        k = langs.index(heard[j][0]) if j is not None and heard[j][0] in langs else 0
        got = [[w for w in t if lo <= w['start'] < hi] for t in tr]
        n = [sum(bool(w['text'].strip()) for w in g) for g in got]
        out += got[k] if n[1 - k] < 4 or n[k] * 2 >= n[1 - k] else got[1 - k]  # если на выбранном языке текст почти пропал, он выбран неверно
        lo = hi
    return out


def asr_used(lang, asr):
    """Какие модели на самом деле распознают эти языки: Parakeet знает не все."""
    if asr != 'parakeet': return ['tiny']
    if parakeet.knows(lang): return ['parakeet']
    return sorted({'parakeet' if parakeet.knows(l) else 'tiny' for l in lang.split(',')})


def transcribe(pcm, lang, progress=lambda x: None, terms='', asr='tiny'):
    """asr='parakeet' - Parakeet; язык, которого она не знает, всё равно распознаёт TinyASR."""
    if asr == 'parakeet' and parakeet.knows(lang): return parakeet.transcribe(pcm, CPUS, _has_speech, progress, terms)
    if ',' in lang: return _two_langs(pcm, lang.split(','), progress, terms, asr)
    err = C.create_string_buffer(512)
    f = L.tinyasr_file_new(_asr(LANGS[lang]), lang.encode(), 0, err, 512)
    if not f: raise RuntimeError(err.value.decode())
    # 3 - сила подсказки: на 5 модель уже начинает портить лишнее
    if terms: L.tinyasr_file_set_context(f, terms.encode(), None, None, 3)
    words = []
    def drain():
        while (r := L.tinyasr_file_next(f)) is not None: words.extend(json.loads(r))
    try:
        step = 10 * SR
        for i in range(0, len(pcm), step):
            part = pcm[i:i + step]
            L.tinyasr_file_push(f, part.ctypes.data_as(FP), len(part)); drain()
            progress(min(1, (i + step) / len(pcm)))
        L.tinyasr_file_finish(f); drain()
    finally:
        L.tinyasr_file_free(f)
    return words


class _Pyannote(C.Structure): _fields_ = [('model', S), ('window_shift_ratio', C.c_float)]
class _Seg(C.Structure): _fields_ = [('pyannote', _Pyannote), ('num_threads', C.c_int32), ('debug', C.c_int32), ('provider', S)]
class _Emb(C.Structure): _fields_ = [('model', S), ('num_threads', C.c_int32), ('debug', C.c_int32), ('provider', S)]
class _Clust(C.Structure): _fields_ = [('num_clusters', C.c_int32), ('threshold', C.c_float), ('compute_confidence', C.c_int32)]
class _Diar(C.Structure):
    _fields_ = [('segmentation', _Seg), ('embedding', _Emb), ('clustering', _Clust), ('min_duration_on', C.c_float), ('min_duration_off', C.c_float)]
class _Part(C.Structure): _fields_ = [('start', C.c_float), ('end', C.c_float), ('speaker', C.c_int32), ('confidence', C.c_float)]


# Напрямую, а не через модуль sherpa_onnx: тот на всё время счёта блокирует остальной Python, и сжатие звука ждёт голоса.
# Поля структур - из sherpa_onnx/include/sherpa-onnx/c-api/c-api.h; при обновлении библиотеки сверить.
D = C.CDLL(str(pathlib.Path(sherpa_onnx.__file__).parent / 'lib/sherpa-onnx-c-api.dll'))
_CB = C.CFUNCTYPE(C.c_int32, C.c_int32, C.c_int32, P)
for name, res, args in [
    ('SherpaOnnxCreateOfflineSpeakerDiarization', P, [C.POINTER(_Diar)]),
    ('SherpaOnnxDestroyOfflineSpeakerDiarization', None, [P]),
    ('SherpaOnnxOfflineSpeakerDiarizationProcessWithCallback', P, [P, FP, C.c_int32, _CB, P]),
    ('SherpaOnnxOfflineSpeakerDiarizationResultGetNumSegments', C.c_int32, [P]),
    ('SherpaOnnxOfflineSpeakerDiarizationResultSortByStartTime', C.POINTER(_Part), [P]),
    ('SherpaOnnxOfflineSpeakerDiarizationDestroySegment', None, [C.POINTER(_Part)]),
    ('SherpaOnnxOfflineSpeakerDiarizationDestroyResult', None, [P]),
]:
    f = getattr(D, name); f.restype = res; f.argtypes = args


def diarize(pcm, speakers=0, progress=lambda x: None, emb='eres2net', threshold=0.6):
    """[(начало, конец, номер голоса)]; speakers=0 - определить число голосов самому."""
    cfg = _Diar(
        _Seg(_Pyannote(str(DIAR / 'seg/sherpa-onnx-pyannote-segmentation-3-0/model.onnx').encode(), 0), CPUS, 0, b'cpu'),
        _Emb(str(DIAR / (emb + '.onnx')).encode(), CPUS, 0, b'cpu'), _Clust(speakers or -1, threshold, 0), 0.3, 0.5)
    def cb(done, total, _): progress(done / max(total, 1)); return 0
    cb = _CB(cb)
    x = np.ascontiguousarray(pcm, np.float32)
    d = D.SherpaOnnxCreateOfflineSpeakerDiarization(C.byref(cfg))
    if not d: raise RuntimeError('diarization: модель не загрузилась')
    try:
        r = D.SherpaOnnxOfflineSpeakerDiarizationProcessWithCallback(d, x.ctypes.data_as(FP), len(x), cb, None)
        if not r: return []
        try:
            n = D.SherpaOnnxOfflineSpeakerDiarizationResultGetNumSegments(r)
            q = D.SherpaOnnxOfflineSpeakerDiarizationResultSortByStartTime(r) if n else None
            segs = [(q[i].start, q[i].end, q[i].speaker) for i in range(n)]
            if q: D.SherpaOnnxOfflineSpeakerDiarizationDestroySegment(q)
        finally: D.SherpaOnnxOfflineSpeakerDiarizationDestroyResult(r)
    finally: D.SherpaOnnxDestroyOfflineSpeakerDiarization(d)
    return _tidy(pcm, segs, bool(speakers), emb)


def _tidy(pcm, segs, fixed, emb):
    """Присоединяет обрывки к самому похожему голосу. Меньше 3 секунд за всю запись - всегда обрывок;
    до минуты - только если голос явно похож на другой и число людей не задано."""
    total = {}
    for a, b, k in segs: total[k] = total.get(k, 0) + b - a
    small = sorted((k for k in total if total[k] < (3 if fixed else 60)), key=total.get)
    big = max(total, key=total.get, default=None)
    if not small or len(total) < 2: return segs
    ex = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(DIAR / (emb + '.onnx')), num_threads=CPUS))
    def voice(k):
        own = sorted((s for s in segs if s[2] == k), key=lambda s: s[0] - s[1])
        x = np.concatenate([pcm[int(a * SR):int(b * SR)] for a, b, _ in own])[:30 * SR]
        s = ex.create_stream(); s.accept_waveform(SR, x); s.input_finished()
        v = np.array(ex.compute(s)) if ex.is_ready(s) else np.zeros(ex.dim)
        return v / (np.linalg.norm(v) or 1)
    v, to = {k: voice(k) for k in total}, {}
    for k in small:
        if k == big: continue
        # к другому обрывку не присоединяем: он сам может исчезнуть
        near = max((m for m in total if m != k and m not in to and (total[m] >= 3 or m == big)), key=lambda m: float(v[k] @ v[m]))
        if total[k] < 3 or float(v[k] @ v[near]) > 0.55: to[k] = near
    def end(k):
        while k in to: k = to[k]
        return k
    return [(a, b, end(k)) for a, b, k in segs]


def _norm(w): return ''.join(c for c in w['text'].lower().replace('ё', 'е') if c.isalnum())


def drop_echo(mic, other):
    """Убирает из слов микрофона то, что он услышал из колонок: те же слова, что в звуке компьютера, в то же время."""
    a = [(i, _norm(w), w['start']) for i, w in enumerate(mic) if _norm(w)]
    b = [(_norm(w), w['start']) for w in other if _norm(w)]
    at = {}
    for j, (x, _) in enumerate(b): at.setdefault(x, []).append(j)
    near = lambda t, j: -0.4 < t - b[j][1] < 0.8
    run, best = {}, [0] * len(a)  # длина совпавшей подряд цепочки, в которую входит слово
    for i, (_, x, t) in enumerate(a):
        for j in at.get(x, ()):
            if near(t, j): run[i, j] = run.get((i - 1, j - 1), 0) + 1
    for (i, j), n in run.items():
        for k in range(n): best[i - k] = max(best[i - k], n)
    # четыре слова подряд одновременно случайно не совпадают; без такого доказательства эха ничего не трогаем
    if max(best, default=0) < 4: return mic
    bad = {a[i][0] for i, n in enumerate(best) if n}
    return [w for i, w in enumerate(mic) if i not in bad]


def _phrases(words, sp):
    """Режет дорожку на короткие фразы, чтобы реплики двух дорожек можно было расставить по времени."""
    out, it, new, brk = [], iter(sp), True, False
    for w in words:
        if not w['text'].strip(): new = brk = True; continue
        k = next(it)
        if new or out[-1][0] != k or w['start'] - out[-1][1][-1]['end'] > 0.8: out.append((k, [], brk))
        out[-1][1].append(w); brk = False
        new = w['text'].rstrip().endswith(('.', '?', '!', '…'))
    return out


def turns(*tracks):
    """Дорожки (сторона, слова, отрезки голосов) -> реплики [{speaker, start, end, text, words}] и число голосов.
    Номера голосов общие только внутри одной стороны."""
    ph = []
    for n, words, segs in tracks:
        ph += [((n, k), ws, brk) for k, ws, brk in _phrases(words, _voices(words, segs))]
    if len(tracks) > 1: ph.sort(key=lambda p: p[1][0]['start'])
    order, out = {}, []
    for k, ws, brk in ph:
        k = order.setdefault(k, len(order))
        if not out or out[-1]['speaker'] != k or brk:
            out.append(dict(speaker=k, start=ws[0]['start'], end=0, text='', words=[]))
        t = out[-1]
        for w in ws:
            t['text'] += ('' if not t['text'] or w.get('join') else ' ') + w['text']
            t['end'] = w['end']; t['words'].append([w['start'], w['end'], w['text'], bool(w.get('join'))])
    return out, len(order)


def _voices(words, segs):
    """Номер голоса для каждого непустого слова."""
    def who(w):
        a, b = w['start'], w['end']
        # перекрытие; если его нет - ближайший отрезок
        return max(segs, key=lambda s: min(b, s[1]) - max(a, s[0]))[2]
    real = [w for w in words if w['text'].strip()]
    sp = [who(w) for w in real] if segs else [0] * len(real)
    # одиночное слово, «перескочившее» к другому голосу посреди фразы, возвращаем соседям
    for i in range(1, len(sp) - 1):
        if sp[i - 1] == sp[i + 1] != sp[i] and real[i]['end'] - real[i]['start'] < 0.6 \
                and not real[i - 1]['text'].rstrip().endswith(('.', '?', '!', '…')): sp[i] = sp[i - 1]
    return sp


def call_voices(words, pcm, speakers=0, progress=lambda x: None, emb='eres2net'):
    """Отрезки голосов для [микрофон, компьютер]. Дорожки уже разделяют стороны, голоса ищем внутри каждой."""
    has = [any(w['text'].strip() for w in x) for x in words]
    if not all(has): return [diarize(p, speakers, progress, emb) if h else [] for h, p in zip(has, pcm)]
    if speakers == 2: return [[], []]  # по одному с каждой стороны
    mic = diarize(pcm[0], 0, lambda x: progress(x / 2), emb)
    # обрывки эха и шума не считаем отдельным человеком: голос, у которого на микрофоне меньше 3 секунд слов, убираем
    real, said = [w for w in words[0] if w['text'].strip()], {}
    for w, k in zip(real, _voices(words[0], mic)): said[k] = said.get(k, 0) + min(0.6, w['end'] - w['start'])  # конец слова бывает растянут до следующего
    top = max(said, key=said.get)
    mic = [s for s in mic if s[2] == top or said.get(s[2], 0) >= 3]
    n = len({s[2] for s in mic} & set(said))
    if speakers and n >= speakers:
        mic = diarize(pcm[0], speakers - 1, lambda x: progress(x / 2), emb) if speakers > 2 else []; n = speakers - 1
    left = speakers and speakers - n
    return [mic, [] if left == 1 else diarize(pcm[1], left, lambda x: progress(.5 + x / 2), emb)]


def _overlaps(segs):
    """Места длиннее 0,7 с, где отрезки двух разных голосов накладываются: [начало, конец, {голоса}]."""
    out = []
    for i, (a, b, k) in enumerate(segs):
        for c, d, m in segs[i + 1:]:
            if c >= b: break
            if m == k or min(b, d) - c < 0.7: continue
            if out and c < out[-1][1] + 1: out[-1][1] = max(out[-1][1], min(b, d)); out[-1][2] |= {k, m}
            else: out.append([c, min(b, d), {k, m}])
    return out


def mark_overlaps(out, tracks):
    """Отмечает в репликах места, где говорили одновременно: t['over'] = [секунды]. tracks - как у turns."""
    spots = [s[0] for _, _, segs in tracks for s in _overlaps(segs)]
    side = [[(ws[0]['start'], ws[-1]['end'], n) for _, ws, _ in _phrases(words, [0] * len(words))] for n, words, _ in tracks]
    if len({n for n, *_ in tracks}) > 1: spots += [s[0] for s in _overlaps(sorted(sum(side, [])))]
    last = -9
    for a in sorted(spots):
        if a - last < 1: continue
        t = min(out, key=lambda t: min(max(w[0] - a, a - w[1], 0) for w in t['words']), default=None)
        if t: t.setdefault('over', []).append(round(a, 2)); last = a


def _isolator(pcm, segs, voice):
    """VoxLock, настроенный на один голос; образец - самый длинный кусок, где человек говорит один."""
    alone = []
    for a, b, k in segs:
        if k != voice: continue
        cuts = sorted((max(a, c), min(b, d)) for c, d, m in segs if m != k and c < b and d > a)
        for c, d in cuts + [(b, b)]:
            if c > a: alone.append((c - a, a))
            a = max(a, d)
    n, a = max(alone, default=(0, 0))
    if n < 3: return None  # модели нужно не меньше трёх секунд
    x = pcm[int(a * SR):int((a + min(n, 10)) * SR)]
    fd, tmp = tempfile.mkstemp('.wav', dir=R / 'archive/tmp')
    try:
        with os.fdopen(fd, 'wb') as f, wave.open(f, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.clip(-1, 1) * 32767).astype('<i2').tobytes())
        s = sherpa_onnx
        v = s.OfflineSpeechDenoiserVoxLockModelConfig(str(VOX / 'enroll.onnx'), str(VOX / 'chunk_int8.onnx'), tmp)
        d = s.OfflineSpeechDenoiser(s.OfflineSpeechDenoiserConfig(
            model=s.OfflineSpeechDenoiserModelConfig(voxlock=v, num_threads=CPUS)))
    finally: os.unlink(tmp)
    return lambda x: np.array(d.run(x, SR).samples, dtype=np.float32)


def _spots(segs, gap=2):
    """Наложения, близкие по времени, разбираем одним куском: целые фразы распознаются лучше обрывков."""
    out = []
    for a, b, who in sorted(_overlaps(segs), key=lambda s: s[0]):
        if out and a - out[-1][1] < gap and len(out[-1][2] | who) < 3: out[-1][1] = max(b, out[-1][1]); out[-1][2] |= who
        else: out.append([a, b, set(who)])
    return out


def _owner(pcm, segs, emb):
    """Функция: две дорожки -> какая какому из двух голосов принадлежит, по сходству с местами, где человек говорит один."""
    ex = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(DIAR / (emb + '.onnx')), num_threads=CPUS))
    def vec(x):
        s = ex.create_stream(); s.accept_waveform(SR, np.ascontiguousarray(x, dtype=np.float32)); s.input_finished()
        v = np.array(ex.compute(s)) if ex.is_ready(s) else np.zeros(ex.dim)
        return v / (np.linalg.norm(v) or 1)
    known = {}
    def voice(k):
        if k not in known:
            own = [(a, b) for a, b, m in segs if m == k]
            mask = np.zeros(len(pcm), bool)
            for a, b in own: mask[int(a * SR):int(b * SR)] = True
            for a, b, m in segs:
                if m != k: mask[int(a * SR):int(b * SR)] = False
            x = pcm[mask] if mask.sum() > SR else np.concatenate([pcm[int(a * SR):int(b * SR)] for a, b in own])
            known[k] = vec(x[:30 * SR])
        return known[k]
    def match(y, who):
        p, q = who; u, v = vec(y[0]), vec(y[1])
        same, swap = u @ voice(p) + v @ voice(q), v @ voice(p) + u @ voice(q)
        return {p: y[0], q: y[1]} if same >= swap else {p: y[1], q: y[0]}
    return match


SEPS = separate.ALL + (['voxlock'] if HAS_VOX else [])  # чем разделять голоса, которые накладываются


def untangle(pcm, words, segs, lang, terms='', progress=lambda x: None, asr='tiny', sep='tiger', emb='eres2net'):
    """Места, где говорят одновременно, распознаёт заново: отдельно для каждого голоса.
    Возвращает [(слова, отрезки)]. Где лучше не стало, остаётся обычный текст."""
    vox = sep == 'voxlock'
    spots, iso, extra = _overlaps(segs) if vox else _spots(segs), {}, []
    if not spots: return [(words, segs)]
    model = None if vox else separate.Separator(sep, CPUS)
    try:
        match = None if vox else _owner(pcm, segs, emb)
        for n, (a, b, who) in enumerate(spots):
            progress(n / len(spots))
            o, e = max(0, a - 3), b + 1
            if not vox:  # запас по краям такой, чтобы кусок занял целое число окон: они все одинаково долгие
                n4 = max(0, int(np.ceil((b - a + 2 - 4) / 3))) * 3 + 4
                o = max(0, a - (n4 - b + a) * .7); e = o + n4
            x = pcm[int(o * SR):int(e * SR)]
            if vox:
                for k in who:
                    if k not in iso: iso[k] = _isolator(pcm, segs, k)
                if not all(iso[k] for k in who): continue
                parts = {k: iso[k](x) for k in who}
            else:
                if len(who) != 2: continue  # модель делит только на два голоса
                parts = match(model(x), sorted(who))
            inside = lambda w, o=0: a <= o + (w['start'] + w['end']) / 2 < b
            new = {}
            for k, y in parts.items():
                if not vox: y = np.ascontiguousarray(_level(y).clip(-1, 1), dtype=np.float32)
                ws = [w for w in transcribe(y, lang, terms=terms, asr=asr) if w['text'].strip() and inside(w, o)]
                new[k] = [{**w, 'start': w['start'] + o, 'end': w['end'] + o} for w in ws]
            old = [w for w in words if w['text'].strip() and inside(w)]
            t = [[_norm(w) for w in ws] for ws in new.values()]
            # модель иногда отдаёт обоим один и тот же голос или теряет слова: тогда не трогаем
            if not all(t) or sum(map(len, t)) < len(old) + vox: continue
            if any(difflib.SequenceMatcher(None, p, q, False).ratio() > 0.4 for i, p in enumerate(t) for q in t[i + 1:]): continue
            words = [w for w in words if not w['text'].strip() or not inside(w)]
            extra += [(ws, [(a, b, k)]) for k, ws in new.items()]
    finally:
        if model: model.close()
    return [(words, segs)] + extra
