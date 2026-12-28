"""Запись звука, который играет в Windows (WASAPI loopback), в wav 16 кГц моно."""
import ctypes, threading, time, wave
import numpy as np
import soundcard as sc  # только здесь: в потоке после CoInitializeEx импорт падает

SR = 16000


class SystemAudio:
    def __init__(self, path):
        self.path, self.level, self.error, self.t0 = path, 0.0, None, None
        self._stop, self._ready = threading.Event(), threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)
        self._th.start()
        self._ready.wait(5)
        if self.t0 is None and not self.error: self.error = 'sys_wait'

    def stop(self):
        self._stop.set(); self._th.join(5)

    def _run(self):
        ctypes.windll.ole32.CoInitializeEx(None, 0)
        n = 0
        with open(self.path, 'wb') as f, wave.open(f, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            while not self._stop.is_set():
                try:
                    sp = sc.default_speaker()
                    with sc.get_microphone(sp.id, include_loopback=True).recorder(SR, blocksize=SR // 5) as r:
                        if self.t0 is None: self.t0 = time.time()
                        self.error = None; self._ready.set(); check = time.time()
                        while not self._stop.is_set():
                            x = r.record(SR // 5).mean(axis=1)
                            # смена наушников или пауза в потоке: дополняем тишиной, чтобы не уехать от микрофона
                            gap = int((time.time() - self.t0) * SR) - n - len(x)
                            if gap > SR // 2: x = np.concatenate([np.zeros(gap, x.dtype), x])
                            w.writeframes((x.clip(-1, 1) * 32767).astype('<i2').tobytes()); f.flush()
                            n += len(x); self.level = float(np.sqrt((x[-SR // 5:] ** 2).mean()))
                            if time.time() - check > 2:
                                check = time.time()
                                if sc.default_speaker().id != sp.id: break
                except Exception as e:
                    self.error, self.level = str(e) or type(e).__name__, 0.0
                    if self.t0 is None: self._ready.set(); return
                    self._stop.wait(1)
