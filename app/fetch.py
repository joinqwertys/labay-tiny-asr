"""Скачивание моделей для саммари с Hugging Face. Начинается только по кнопке, адреса и суммы записаны в llm.SRC.
Недокачанное лежит рядом с расширением .part: после обрыва, остановки или выключения программы загрузка идёт с того же места."""
import guard
import hashlib, http.client, os, pathlib, re, shutil, ssl, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit
import llm

HOST, SPARE = 'https://huggingface.co', 500_000_000  # столько места на диске оставляем свободным
TRIES = 6  # попыток подряд, за которые не пришло ни байта
BUSY = ('wait', 'load', 'check')
now, pool, lock = {}, ThreadPoolExecutor(1), threading.Lock()  # модель -> ход загрузки; качаем по одной


class Fail(Exception): pass


def _ctx():
    c = ssl.create_default_context()  # на свежей Windows нужных корневых сертификатов может ещё не быть, поэтому они есть и у нас
    c.load_verify_locations(pathlib.Path(__file__).with_name('roots.pem'))
    return c


class _Https(http.client.HTTPSConnection):
    def connect(self): self.sock = self._context.wrap_socket(guard.dial(self.host, self.timeout), server_hostname=self.host)


def _open(url, at):
    """Ответ с файлом начиная с байта at. Переадресация разрешена только внутри Hugging Face: это проверяет guard.dial."""
    for _ in range(5):
        u = urlsplit(url)
        if u.scheme != 'https': raise Fail('dl_http')
        c = _Https(u.hostname, timeout=15, context=_ctx())
        try:
            c.request('GET', u.path + (f'?{u.query}' if u.query else ''), headers={'Range': f'bytes={at}-', 'Accept-Encoding': 'identity'})
            r = c.getresponse()
            if r.status not in (301, 302, 303, 307, 308): return c, r
            url = urljoin(url, r.getheader('Location', ''))
        except BaseException: c.close(); raise
        c.close()
    raise Fail('dl_http')


def _part(name): return llm.DIR / name / (llm.SRC[name][0] + '.part')
def _size(p): return p.stat().st_size if p.is_file() else 0


def _pull(name, s, part):
    """Одно соединение: дописывает файл, пока он не кончится или связь не оборвётся."""
    file, size, _, path = llm.SRC[name]
    at = _size(part)
    if at > size: part.unlink(); at = 0
    if at == size: return
    c, r = _open(HOST + path + file, at)
    try:
        if r.status == 200: at = 0  # сервер не умеет с середины: начинаем сначала
        elif r.status != 206 or not re.match(rf'bytes {at}-\d+/{size}$', r.getheader('Content-Range', '')):
            raise Fail('dl_http') if r.status < 500 and r.status != 429 else OSError(r.status)
        s['got'], t, was = at, time.monotonic(), at
        try: f = open(part, 'ab' if at else 'wb')
        except OSError: raise Fail('dl_disk')
        with f:
            while at < size:
                if s['stop']: raise Fail('stopped')
                b = r.read1(1 << 20)
                if not b: raise OSError('cut')
                if at + len(b) > size: raise Fail('dl_sum')
                try: f.write(b)
                except OSError: traceback.print_exc(); raise Fail('dl_disk')
                at += len(b); s.update(got=at, stage='load', tries=0)
                d = time.monotonic() - t
                if d > 2: s['speed'] = (at - was) / d if not s['speed'] else s['speed'] * .7 + .3 * (at - was) / d; t, was = time.monotonic(), at
    finally: c.close()


def _run(name, s):
    file, size, sha, _ = llm.SRC[name]; part = _part(name)
    try:
        if s['stop']: raise Fail('stopped')
        s.update(stage='load', got=_size(part))
        try: part.parent.mkdir(parents=True, exist_ok=True)
        except OSError: raise Fail('dl_disk')
        if shutil.disk_usage(part.parent).free < size - s['got'] + SPARE: raise Fail('dl_space')
        while _size(part) != size:
            try: _pull(name, s, part)
            except (OSError, http.client.HTTPException) as e:
                if isinstance(e, guard.Blocked): raise Fail('dl_http')
                if isinstance(e, PermissionError): raise Fail('dl_wall')  # соединение запретил брандмауэр
                s['tries'] += 1; s['speed'] = 0
                if s['tries'] >= TRIES: print('fetch', name, repr(e)); raise Fail('dl_net')
                for _ in range(2 ** s['tries'] * 2):  # 2, 4, 8, 16, 32 секунды
                    if s['stop']: raise Fail('stopped')
                    time.sleep(.5)
        s['stage'] = 'check'
        with open(part, 'rb') as f:
            ok = hashlib.file_digest(f, 'sha256').hexdigest() == sha
        if s['stop']: raise Fail('stopped')
        if not ok: part.unlink(); raise Fail('dl_sum')
        try: os.replace(part, part.with_name(file))
        except OSError: raise Fail('dl_disk')
        llm.refresh(); s['stage'] = 'done'
    except Fail as e: s.update(stage='stopped' if str(e) == 'stopped' else 'error', error=str(e))
    except Exception: traceback.print_exc(); s.update(stage='error', error='internal')


def busy(): return any(s['stage'] in BUSY for s in list(now.values()))


def start(name):
    with lock:
        if llm._file(name) or now.get(name, {}).get('stage') in BUSY: return
        s = now[name] = dict(stage='wait', got=_size(_part(name)), speed=0, error='', stop=False, tries=0)
        pool.submit(_run, name, s)


def stop(name):
    if name in now: now[name]['stop'] = True


def state():
    """Что из нужного для саммари есть на компьютере, чего нет и что сейчас качается."""
    r = {}
    for k, (_, size, *_) in llm.SRC.items():
        s = now.get(k, {}); on = s.get('stage') in BUSY; have = bool(llm._file(k))
        r[k] = {'have': have, 'broken': llm.broken(k), 'size': size, 'got': s['got'] if on else 0 if have else _size(_part(k)), 'speed': s.get('speed', 0),
                'retry': bool(s.get('tries')), 'stage': s['stage'] if on or not have and s.get('stage') == 'error' else '', 'error': s.get('error', '')}
    return {'engine': (llm.ENGINE / 'llama.dll').is_file(), 'models': r}
