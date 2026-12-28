"""TinyASR через ctypes + декодирование любых форматов (PyAV) + разделение по голосам (sherpa-onnx)."""
import ctypes as C, json, pathlib, threading
import av, numpy as np, sherpa_onnx

R = pathlib.Path(__file__).resolve().parent.parent
MODELS, DIAR = R / 'models', R / 'diar'
LANGS = {k: v for k, v in json.loads((R / 'app/langs.json').read_text()).items() if (MODELS / v).is_file()}
SR = 16000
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
            L.tinyasr_set_threads(m, 4)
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


def mix(mic, sys_wav, offset):
    """Микрофон + звук компьютера; offset - на сколько секунд звук компьютера начался позже микрофона."""
    b = np.frombuffer(pathlib.Path(sys_wav).read_bytes()[44:], dtype='<i2').astype(np.float32) / 32768
    k = int(offset * SR)
    b = np.concatenate([np.zeros(k, np.float32), b]) if k > 0 else b[-k:]
    out = np.zeros(max(len(mic), len(b)), np.float32)
    out[:len(mic)] += _level(mic); out[:len(b)] += _level(b)
    return np.ascontiguousarray(out.clip(-1, 1), dtype=np.float32)


def detect_lang(pcm):
    global _lid
    with _lock:
        if _lid is None:
            b = (MODELS / 'tinylid.bin').read_bytes(); v = (MODELS / 'silero_vad.onnx').read_bytes()
            _lid = L.tinylid_load(b, len(b))
            L.tinylid_set_vad(_lid, v, len(v)); L.tinylid_set_threads(_lid, 4)
    lang, p = C.create_string_buffer(64), C.c_float()
    # начало записи бывает тишиной: идём по двухминутным кускам, пока не найдётся речь
    for i in range(0, len(pcm), 120 * SR):
        part = pcm[i:i + 120 * SR]
        if L.tinylid_detect(_lid, part.ctypes.data_as(FP), len(part), ','.join(LANGS).encode(), lang, 64, C.byref(p)) == 1:
            return lang.value.decode(), p.value
    raise UserError('no_speech')


def transcribe(pcm, lang, progress=lambda x: None, terms=''):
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


def diarize(pcm, speakers=0, progress=lambda x: None, emb='eres2net.onnx', threshold=0.6):
    """[(начало, конец, номер голоса)]; speakers=0 - определить число голосов самому."""
    s = sherpa_onnx
    cfg = s.OfflineSpeakerDiarizationConfig(
        segmentation=s.OfflineSpeakerSegmentationModelConfig(
            pyannote=s.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(DIAR / 'seg/sherpa-onnx-pyannote-segmentation-3-0/model.onnx')), num_threads=4),
        embedding=s.SpeakerEmbeddingExtractorConfig(model=str(DIAR / emb), num_threads=4),
        clustering=s.FastClusteringConfig(num_clusters=speakers or -1, threshold=threshold),
        min_duration_on=0.3, min_duration_off=0.5)
    def cb(done, total): progress(done / max(total, 1)); return 0
    r = s.OfflineSpeakerDiarization(cfg).process(pcm, callback=cb).sort_by_start_time()
    return [(x.start, x.end, x.speaker) for x in r]


def turns(words, segs):
    """Слова + отрезки голосов -> реплики [{speaker, start, end, text, words}]."""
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
    order, out, it, brk = {}, [], iter(sp), False
    for w in words:
        if not w['text'].strip(): brk = True; continue
        k = next(it); k = order.setdefault(k, len(order))
        if not out or out[-1]['speaker'] != k or brk:
            out.append(dict(speaker=k, start=w['start'], end=w['end'], text='', words=[]))
        t = out[-1]
        t['text'] += ('' if not t['text'] or w.get('join') else ' ') + w['text']
        t['end'] = w['end']; t['words'].append([w['start'], w['end'], w['text'], bool(w.get('join'))]); brk = False
    return out, len(order)
