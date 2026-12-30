"""Parakeet v3 от NVIDIA через sherpa-onnx: чуть точнее TinyASR, но тяжелее. Необязательная модель, папка models/parakeet-v3."""
import pathlib, threading
import numpy as np, sherpa_onnx

DIR = pathlib.Path(__file__).resolve().parent.parent / 'models/parakeet-v3'
FILES = ('encoder.int8.onnx', 'decoder.int8.onnx', 'joiner.int8.onnx', 'tokens.txt', 'bpe.vocab')
HAS = all((DIR / x).is_file() for x in FILES)
LANGS = set('bg hr cs da nl en et fi fr de el hu it lv lt mt pl pt ro sk sl es sv ru uk'.split())  # язык внутри определяется сам, задать его нельзя
SR = 16000
PIECE = 22 * SR  # модель рассчитана на куски до 30 секунд
DELAY = 0  # поправка времени слов, с; с нулём начало слов совпадает с TinyASR в пределах 0,05 с
_rec, _lock = {}, threading.Lock()


def knows(lang): return HAS and all(l.split('-')[0].split('_')[0] in LANGS for l in lang.split(','))


def _load(threads, terms):
    """Важные слова работают только с beam search, он примерно в полтора раза медленнее. В памяти держим один вариант: каждый около 1 ГБ."""
    with _lock:
        if terms not in _rec:
            _rec.clear()
            enc, dec, joi, tok, bpe = (str(DIR / x) for x in FILES)
            more = dict(decoding_method='modified_beam_search', modeling_unit='bpe', bpe_vocab=bpe, hotwords_score=2.0) if terms else {}
            _rec[terms] = sherpa_onnx.OfflineRecognizer.from_transducer(
                encoder=enc, decoder=dec, joiner=joi, tokens=tok, model_type='nemo_transducer', num_threads=threads, **more)
        return _rec[terms]


def drop():
    with _lock: _rec.clear()


def _pieces(pcm):
    """Режет запись на куски [начало, конец] по самым тихим местам."""
    n, a = SR // 10, 0
    while len(pcm) - a > PIECE:
        x = pcm[a + PIECE // 2:a + PIECE]; x = (x[:len(x) // n * n].reshape(-1, n) ** 2).mean(axis=1)
        m = a + PIECE // 2 + (int(np.convolve(x, np.ones(3), 'valid').argmin()) * 2 + 3) * n // 2  # середина самых тихих 0,3 с
        yield a, m
        a = m
    if a < len(pcm): yield a, len(pcm)


def _words(tokens, times, offset, end):
    """Кусочки слов модели -> слова со временем. Новое слово начинается с пробела."""
    out, space = [], True
    for t, s in zip(tokens, times):
        space |= t.startswith(' '); t = t.strip()
        if not t: continue
        s = max(offset, s + offset - DELAY)
        if space or not out: out.append(dict(text=t, start=s, end=s, join=False))
        else: out[-1]['text'] += t
        # знак препинания модель ставит уже в паузе, он слово не удлиняет
        if any(c.isalnum() for c in t): out[-1]['end'] = s
        space = False
    for i, w in enumerate(out):
        nxt = out[i + 1]['start'] if i + 1 < len(out) else end
        w['end'] = round(max(w['start'] + 0.04, min(w['end'] + 0.3, nxt)), 3); w['start'] = round(w['start'], 3)
    return out


def transcribe(pcm, threads, has_speech, progress=lambda x: None, terms=''):
    """Слова в том же виде, что у TinyASR; пустое слово означает новый абзац. has_speech(кусок) - слышна ли в нём речь."""
    hot = '/'.join(x.strip() for x in terms.replace('/', ' ').split(',') if x.strip())
    r, words, size = _load(threads, bool(hot)), [], 0
    for a, b in _pieces(pcm):
        x = pcm[a:b]
        if has_speech(x):
            if len(x) < SR: x = np.pad(x, (0, SR - len(x)))
            s = r.create_stream(hotwords=hot) if hot else r.create_stream()
            s.accept_waveform(SR, x); r.decode_stream(s)
            for w in _words(s.result.tokens, s.result.timestamps, a / SR, b / SR):
                if words and words[-1]['text'].endswith(('.', '?', '!', '…')):
                    gap = w['start'] - words[-1]['end']
                    if gap > 2 or size > 300 and gap > 0.4 or size > 700:
                        words.append(dict(text='\n\n', start=w['start'], end=w['start'], join=True)); size = 0
                words.append(w); size += len(w['text']) + 1
        progress(b / len(pcm))
    return words
