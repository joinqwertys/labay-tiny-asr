"""Делит звук, где говорят двое сразу, на два голоса. Модели TIGER и MossFormer2 работают на onnxruntime.dll из sherpa-onnx."""
import ctypes as C, pathlib
import numpy as np, sherpa_onnx

DIR = pathlib.Path(__file__).resolve().parent.parent / 'diar/overlap'
ALL = [x for x in ('tiger', 'mossformer2') if (DIR / (x + '.onnx')).is_file()]  # необязательные модели
IO = {'tiger': (b'spec_ri', b'est_spec_ri', (2, 2, 321, 401)), 'mossformer2': (b'mix', b'sources', (2, 64000))}
W, HOP = 64000, 48000  # обе модели берут ровно 4 секунды; соседние окна перекрываются на секунду
WIN = np.hanning(641)[:640].astype(np.float32)

# места функций в OrtApi из onnxruntime_c_api.h; список только дополняется, поэтому при обновлении не съедут
IX = {'GetErrorMessage': 2,
      'CreateEnv': 3,
      'CreateSession': 7,
      'Run': 9,
      'CreateSessionOptions': 10,
      'SetSessionGraphOptimizationLevel': 23,
      'SetIntraOpNumThreads': 24,
      'CreateTensorWithDataAsOrtValue': 49,
      'GetTensorMutableData': 51,
      'CreateCpuMemoryInfo': 69,
      'ReleaseStatus': 93,
      'ReleaseValue': 96,
      'ReleaseSession': 95,
      'ReleaseSessionOptions': 100}
P, _api, _env, _mem = C.c_void_p, None, None, None


def _fn(n, *types, res=P): return C.CFUNCTYPE(res, *types)(_api[IX[n]])


def _call(n, *a):
    s = _fn(n, *[type(x) if isinstance(x, (C.c_size_t, C.c_int)) else P for x in a])(*a)
    if s:
        e = _fn('GetErrorMessage', P, res=C.c_char_p)(s).decode('utf8', 'replace'); _fn('ReleaseStatus', P, res=None)(s)
        raise RuntimeError('onnxruntime: ' + e)


def _new(n, *a): r = P(); _call(n, *a, C.byref(r)); return r


def _start():
    global _api, _env, _mem
    if _api: return
    class Base(C.Structure): _fields_ = [('GetApi', C.CFUNCTYPE(P, C.c_uint32)), ('Version', C.CFUNCTYPE(C.c_char_p))]
    d = C.CDLL(str(pathlib.Path(sherpa_onnx.__file__).parent / 'lib/onnxruntime.dll'))
    d.OrtGetApiBase.restype = C.POINTER(Base)
    _api = C.cast(d.OrtGetApiBase().contents.GetApi(17), C.POINTER(P))
    _env = _new('CreateEnv', C.c_int(3), C.c_char_p(b'separate')); _mem = _new('CreateCpuMemoryInfo', C.c_int(0), C.c_int(0))


class Separator:
    def __init__(self, name, threads):
        _start(); self.name = name
        o = _new('CreateSessionOptions'); _call('SetIntraOpNumThreads', o, C.c_int(threads)); _call('SetSessionGraphOptimizationLevel', o, C.c_int(99))
        try: self.h = _new('CreateSession', _env, C.c_wchar_p(str(DIR / (name + '.onnx'))), o)
        finally: _fn('ReleaseSessionOptions', P, res=None)(o)

    def close(self):
        if self.h: _fn('ReleaseSession', P, res=None)(self.h); self.h = None

    def _run(self, x):
        i, o, shape = IO[self.name]
        x = np.ascontiguousarray(x, dtype=np.float32)  # иначе модель прочтёт числа не в том порядке
        v = _new('CreateTensorWithDataAsOrtValue', _mem, x.ctypes.data_as(P), C.c_size_t(x.nbytes), (C.c_int64 * x.ndim)(*x.shape), C.c_size_t(x.ndim), C.c_int(1))
        out = P()
        try:
            _call('Run', self.h, None, C.byref(C.c_char_p(i)), C.byref(v), C.c_size_t(1), C.byref(C.c_char_p(o)), C.c_size_t(1), C.byref(out))
            return np.ctypeslib.as_array(C.cast(_new('GetTensorMutableData', out), C.POINTER(C.c_float)), shape).copy()
        finally:
            for y in (v, out):
                if y: _fn('ReleaseValue', P, res=None)(y)

    def _window(self, x):
        if self.name == 'mossformer2':
            y = self._run(x[None]); return y * np.sqrt((x ** 2).mean() / ((y.sum(0) ** 2).mean() + 1e-9))
        p = np.pad(x, 320, mode='reflect')
        f = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(p, 640)[::160] * WIN, axis=1).T
        y = self._run(np.stack([f.real, f.imag])[None])
        g = np.fft.irfft((y[:, 0] + 1j * y[:, 1]).transpose(0, 2, 1), 640, axis=2).astype(np.float32) * WIN
        o, n = np.zeros((2, W + 640), np.float32), np.zeros(W + 640, np.float32)
        for t in range(401): o[:, t * 160:t * 160 + 640] += g[:, t]; n[t * 160:t * 160 + 640] += WIN ** 2
        return (o / np.maximum(n, 1e-3))[:, 320:-320]

    def __call__(self, x):
        """Моно 16 кГц -> две дорожки той же длины. Какая чья, модель не знает."""
        n = len(x); k = max(1, -(-(n - W) // HOP) + 1)
        x = np.pad(x, (0, (k - 1) * HOP + W - n)).astype(np.float32); out = np.zeros((2, len(x)), np.float32)
        lap = W - HOP; r = np.linspace(0, 1, lap, dtype=np.float32)
        for i in range(k):  # по одному: несколько окон сразу не быстрее, скорость упирается в память
            a = i * HOP; y = self._window(x[a:a + W])
            if i:  # порядок голосов в каждом окне свой: сверяем по общей секунде
                q = out[:, a:a + lap]
                if (q * y[::-1, :lap]).sum() > (q * y[:, :lap]).sum(): y = y[::-1]
                out[:, a:a + lap] = q * (1 - r) + y[:, :lap] * r; out[:, a + lap:a + W] = y[:, lap:]
            else: out[:, :W] = y
        return out[:, :n]
