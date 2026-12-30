"""Вычитает из микрофона то, что он услышал из колонок. Образец - запись звука компьютера.
Считаем после записи, поэтому каждому отрезку подбираем свой фильтр: как комната и колонки изменили звук."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np

SR, N, H = 16000, 1024, 256  # окно 64 мс, шаг 16 мс
TAPS = 22  # сколько прошлых окон слышно в отзвуке: около 0,35 с
BLOCK, STEP = 6 * SR, 3 * SR
EARLY, LATE = SR, 2 * SR  # эхо ищем от -1 до +2 секунд: дорожки начинаются не точно вместе, Bluetooth опаздывает
WIN = np.sqrt(np.hanning(N + 1)[:N]).astype(np.float32)


def _stft(x):
    n = (len(x) - N) // H + 1
    return np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, N)[::H][:n] * WIN, axis=1).astype(np.complex64)


def _istft(X, n):
    y, f = np.zeros(n, np.float32), np.fft.irfft(X, N, axis=1).astype(np.float32) * WIN
    for i, a in enumerate(f): y[i * H:i * H + N] += a
    return y / 2  # сумма квадратов окон при шаге в четверть окна


def _delay(m, ref, a, n):
    """(задержка эха, уверенность) для отрезка микрофона m, который начинается с a."""
    r = ref[a:a + n + EARLY + LATE]  # ref дополнен: его нулевой отсчёт раньше микрофона на LATE
    if np.sqrt((r ** 2).mean()) < 1e-4: return 0, 0.
    k = 1 << (len(r) + n).bit_length()
    X = np.fft.rfft(m, k) * np.conj(np.fft.rfft(r, k)); f = np.fft.rfftfreq(k, 1 / SR)
    X = np.where((f > 200) & (f < 6000), X / (np.abs(X) + 1e-9), 0)
    c = np.abs(np.fft.irfft(X, k)); c = np.concatenate([c[-(EARLY + LATE):], c[:1]])[::-1]  # c[i]: микрофон совпал с r, сдвинутым на i
    i = int(c.argmax())
    return LATE - i, float(c[i] / (np.sqrt((c ** 2).mean()) + 1e-12))


def cancel(mic, ref, threads=4):
    """(очищенный микрофон, сведения). Если эха нет, микрофон возвращается как есть.
    found - доля отрезков со звуком компьютера, где эхо нашлось; db - насколько тише стало там, где говорили только колонки."""
    n = len(mic); info = dict(found=0., db=None)
    m = np.concatenate([np.zeros(STEP, np.float32), mic, np.zeros(BLOCK, np.float32)])
    r = np.concatenate([np.zeros(LATE + STEP, np.float32), ref[:n], np.zeros(max(0, n - len(ref)) + BLOCK + EARLY + LATE, np.float32)])
    starts = range(0, n + STEP, STEP)
    d = [_delay(m[a:a + BLOCK], r, a, BLOCK) for a in starts]
    loud = [i for i, a in enumerate(starts) if np.sqrt((r[a + LATE:a + LATE + BLOCK] ** 2).mean()) > 1e-3]
    sure = [i for i in loud if d[i][1] > 12]
    if not sure: return mic, info
    info['found'] = len(sure) / len(loud)
    out, w = np.zeros(len(m), np.float32), np.hanning(BLOCK + 1)[:BLOCK].astype(np.float32)
    near = {i + k for i in loud for k in (-1, 0, 1)}
    def one(i):
        a = starts[i]; x = m[a:a + BLOCK]
        if i not in near: return x, None
        j = min(sure, key=lambda j: abs(j - i)); k = a + LATE - d[j][0] + 2 * H  # запас: первое эхо не раньше фильтра
        y = r[max(0, k - TAPS * H):max(0, k + BLOCK)]
        return _block(x, np.pad(y, (BLOCK + TAPS * H - len(y), 0)))
    drops = []
    with ThreadPoolExecutor(threads) as ex:
        for a, (x, db) in zip(starts, ex.map(one, range(len(starts)))):
            out[a:a + BLOCK] += x * w
            if db is not None: drops.append(db)
    if drops: info['db'] = float(np.median(drops))
    return np.ascontiguousarray(out[STEP:STEP + n], dtype=np.float32), info


def _block(x, y):
    p = np.concatenate([np.zeros(N, np.float32), x, np.zeros(N, np.float32)])
    X = _stft(p); T = len(X)
    q = np.concatenate([np.zeros(N, np.float32), y, np.zeros(N, np.float32)])
    Y = _stft(q)
    # A[частота, время, отвод]: текущее окно образца и TAPS-1 прошлых
    A = np.lib.stride_tricks.sliding_window_view(Y, TAPS, axis=0)[1:T + 1].transpose(1, 0, 2)
    Z = X.T[:, :, None]
    AH = A.conj().transpose(0, 2, 1)
    load = (np.abs(Y) ** 2).mean(axis=0)[:, None, None]
    I = np.eye(TAPS, dtype=np.complex64)[None]
    wt = np.ones((X.shape[1], T), np.float32)
    for _ in range(2):  # где громко говорит сам человек, отрезок почти не влияет на фильтр
        B = AH * wt[:, None, :]
        g = np.linalg.solve(B @ A + I * (load * wt.mean(1)[:, None, None] * T * 1e-3 + 1e-9), B @ Z)
        E = (Z - A @ g)[:, :, 0]
        pw = np.abs(E) ** 2; pw = (pw + np.roll(pw, 1, 0) + np.roll(pw, -1, 0)) / 3
        wt = (1 / (pw + pw.mean(1, keepdims=True) * 1e-2 + 1e-10)).astype(np.float32)
    F = X.T - E  # эхо, каким его слышит микрофон
    # остаток: искажения колонок фильтр не описывает. Его долю берём по окнам, где человек молчит
    pe, pf = _smooth(np.abs(E) ** 2), _smooth(np.abs(F) ** 2)
    on = pf.sum(0) > pf.sum(0).max() * 1e-3
    if on.sum() < 20: return _istft(E.T, len(p))[N:-N], None
    leak = np.quantile(pe[:, on] / (pf[:, on] + 1e-12), .2, axis=1)[:, None]
    leak = np.minimum(leak, 1)
    G = np.clip(1 - 3 * leak * pf / (pe + 1e-12), .05, 1) ** .5
    G = np.where(pe.sum(0) < 4 * (leak * pf).sum(0), np.minimum(G, .1), G)
    E = E * G
    tot = pe.sum(0) / (pf.sum(0) + 1e-12)
    return _istft(E.T, len(p))[N:-N], float(-10 * np.log10(np.quantile(tot[on], .1) + 1e-9))


def _smooth(p):
    k = np.array([1, 2, 3, 2, 1], np.float32) / 9
    q = np.pad(p, ((0, 0), (2, 2)), mode='edge')
    return sum(k[i] * q[:, i:i + p.shape[1]] for i in range(5))
