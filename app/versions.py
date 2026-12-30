"""Версии частей программы для страницы настроек. Берутся только из файлов на этом компьютере, в сеть за ними программа не ходит.
У модели бывают разные номера: v - версия, которую записал автор, rev - ревизия весов у автора, fmt - формат или способ сжатия весов, sha - отпечаток нашего файла."""
import hashlib, pathlib, re, struct, sys
from importlib import metadata
import llm
from version import VERSION

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIG = 1 << 30  # отпечаток файлов больше гигабайта не считаем: чтение заняло бы много секунд
FILES = {'tiny': 'models/en-ru-uk.tzf', 'parakeet': 'models/parakeet-v3/encoder.int8.onnx', 'eres2net': 'diar/eres2net.onnx', 'campplus': 'diar/campplus.onnx',
         'resnet34': 'diar/resnet34.onnx', 'tiger': 'diar/overlap/tiger.onnx', 'mossformer2': 'diar/overlap/mossformer2.onnx', 'voxlock': 'diar/voxlock/chunk_int8.onnx'}
_sha = {}


def _num(f):
    n = s = 0
    while b := f.read(1):
        n |= (b[0] & 127) << s; s += 7
        if b[0] < 128: return n


def _split(b):
    """Пара «ключ, значение» из StringStringEntryProto."""
    out, i = ['', ''], 0
    while i < len(b):
        k = b[i] >> 3; i += 1; n = s = 0
        while True:
            n |= (b[i] & 127) << s; s += 7; i += 1
            if b[i - 1] < 128: break
        if k in (1, 2): out[k - 1] = b[i:i + n].decode('utf8', 'replace')
        i += n
    return out


def onnx_meta(path):
    """metadata_props из файла ONNX: веса пропускаем, читаем только подписи."""
    m, end = {}, path.stat().st_size
    with open(path, 'rb') as f:
        while f.tell() < end:
            k = _num(f)
            if k is None or k & 7 not in (0, 2): break
            n = _num(f)
            if k & 7 == 0: continue
            if k >> 3 == 14 and n < 4000:
                a, b = _split(f.read(n)); m[a] = b
            else: f.seek(n, 1)
    return m


def sha(p):
    s = p.stat(); key = (str(p), s.st_size, s.st_mtime_ns)
    if s.st_size > BIG: return None
    if key not in _sha:
        with open(p, 'rb') as f: _sha[key] = hashlib.file_digest(f, 'sha256').hexdigest()[:8]
    return _sha[key]


def model(name, p, hashes):
    r = {'mb': round(p.stat().st_size / 1e6), 'sha': sha(p) if hashes else None, 'v': None, 'rev': None, 'fmt': None}
    try:
        if p.suffix == '.onnx':
            m = onnx_meta(p)
            r['v'] = m.get('model_version') or next(iter(re.findall(r'-(v\d+)$', m.get('url', ''))), None)
            r['rev'] = m.get('hf_revision', '')[:8] or None
        elif p.suffix == '.tzf':
            with open(p, 'rb') as f: r['fmt'] = f.read(4).decode('ascii')
        elif p.suffix == '.gguf':
            r['fmt'] = next(iter(re.findall(r'-(Q\d\w*)$', p.stem)), None)
    except (OSError, IndexError, UnicodeDecodeError, struct.error): pass
    return r


def lib(name):
    try: return metadata.version(name)
    except metadata.PackageNotFoundError: return None


def _cargo():
    try: return re.search(r'^version = "(.+?)"', (ROOT / 'src/Cargo.toml').read_text('utf8'), re.M)[1]
    except (OSError, TypeError): return None


def all_(hashes=True):
    files = {k: ROOT / v for k, v in FILES.items()} | {k: llm._file(k) for k in llm.CHAT}
    return {'app': VERSION, 'models': {k: model(k, p, hashes) for k, p in files.items() if p and p.is_file()},
            'libs': [[n, v] for n, v in (('TinyASR', _cargo()), ('sherpa-onnx', lib('sherpa-onnx')), ('llama.cpp', llm.WRITERS and llm.BUILD or None), ('PyAV', lib('av')),
                                         ('NumPy', lib('numpy')), ('FastAPI', lib('fastapi')), ('SoundCard', lib('soundcard')), ('Python', sys.version.split()[0])) if v]}
