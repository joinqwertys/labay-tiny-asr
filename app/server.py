"""Локальный сервер: http://127.0.0.1:7878 (доступен только с этого компьютера)."""
import guard  # первым: закрывает сеть
import base64, hashlib, json, os, pathlib, re, sys, tempfile, threading, time, traceback, types, uuid
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
CONSOLE = sys.stdout is not None and sys.stdout.isatty()
if CONSOLE or sys.stdout is None:  # подробности ошибок идут в файл, окно терминала остаётся для состояния
    sys.stdout = sys.stderr = open(HERE / 'server.log', 'w', encoding='utf8', buffering=1)

import uvicorn
from fastapi import Body, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
import archive as A, engine as E
from syscap import SystemAudio
import console

PORT = int(os.environ.get('TINYASR_PORT', 7878))
IDLE_MIN = float(os.environ.get('TINYASR_IDLE_MIN', 30))  # минут без дела до автовыключения
LOST_SEC = 60  # столько секунд нет звука от вкладки - считаем, что её закрыли, и расшифровываем записанное
HOSTS = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
REC = HERE.parent / 'recordings'
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
recs, rec_lock = {}, threading.Lock()  # номер идущей записи -> её данные
jobs, queue, pool = {}, ThreadPoolExecutor(1), ThreadPoolExecutor(3)
last, inflight = time.monotonic(), 0
A.init()
TMP = A.DIR / 'tmp'  # загруженные файлы на время работы; не в общей папке Windows
TMP.mkdir(exist_ok=True)
for x in TMP.iterdir():  # остатки после сбоя
    if time.time() - x.stat().st_mtime > 86400: x.unlink(missing_ok=True)


@app.middleware('http')
async def local_only(req: Request, nxt):
    # чужие сайты, открытые в браузере, не должны достучаться до сервера
    o = req.headers.get('origin')
    if req.headers.get('host') not in HOSTS or (o and o.removeprefix('http://') not in HOSTS):
        return JSONResponse({'detail': 'forbidden'}, 403)
    if req.headers.get('sec-fetch-site') in ('cross-site', 'same-site') and req.headers.get('sec-fetch-mode') != 'navigate':
        return JSONResponse({'detail': 'forbidden'}, 403)
    global last, inflight
    inflight += 1
    try:
        r = await nxt(req)
        r.headers.update({'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer',
                          'Cross-Origin-Resource-Policy': 'same-origin', 'Cross-Origin-Opener-Policy': 'same-origin'})
        if req.url.path.startswith('/api/'): r.headers['Cache-Control'] = 'no-store'  # браузер не хранит копии записей
        return r
    finally:
        inflight -= 1; last = time.monotonic()


def watch():
    global last
    while True:
        time.sleep(min(15, IDLE_MIN * 15))
        for i, r in list(recs.items()):
            if time.monotonic() - r['seen'] > LOST_SEC:
                try: finish(i, 'auto', 0, '')
                except Exception: traceback.print_exc()
        if inflight or recs or any(j['stage'] != 'error' for j in list(jobs.values())): last = time.monotonic()
        elif time.monotonic() - last > IDLE_MIN * 60: os._exit(0)


def run(j, path, lang, speakers, terms, rec, vox):
    try:
        t0 = time.time()
        j['stage'], two = 'decode', None
        sysf = rec and rec['sys'] and rec['sys'].t0 and rec['sys'].path
        if sysf:
            try: mic = E.decode(path)
            except E.UserError: mic = E.np.zeros(0, E.np.float32)  # микрофон молчал или не писался
            two = E.align(mic, sysf, rec['sys'].t0 - (rec['mic_t0'] or rec['sys'].t0))
            pcm = E.mix(*two)
            if speakers == 1: two = None
        else:
            if rec: E.finalize(path)
            pcm = E.decode(path)
        if not len(pcm): raise E.UserError('no_sound')
        # звук для архива: запись с микрофона уже лежит в recordings, остальное сжимаем
        dst = path if rec else A.AUDIO / (j['id'] + '.webm')
        tmp = dst.with_name(dst.stem + '.tmp.webm')
        enc = pool.submit(E.encode, pcm, tmp) if sysf or not rec else None
        j['duration'] = len(pcm) / E.SR
        warn, lang_p = [], None
        if lang == 'auto':
            j['stage'] = 'lang'
            lang, lang_p = E.detect_lang(pcm)
        j['stage'] = 'work'
        if speakers == 1 or (two and speakers == 2): j['p_diar'] = None
        prog = lambda x: j.update(p_diar=x)
        if two:  # созвон: каждую сторону распознаём отдельно, поэтому одновременная речь не смешивается
            words = [E.transcribe(p, lang, lambda x, k=k: j.update(p_asr=(k + x) / 2), terms) for k, p in enumerate(two)]
            words[0] = E.drop_echo(*words)
        else:
            d = pool.submit(E.diarize, pcm, speakers, prog) if speakers != 1 else None
            words = [E.transcribe(pcm, lang, lambda x: j.update(p_asr=x), terms)]
        segs = [[] for _ in words]
        try:
            if two: segs = E.call_voices(words, two, speakers, prog)
            elif d: segs = [d.result()]
        except Exception:  # текст важнее: без голосов тоже отдаём
            traceback.print_exc(); warn.append('w_diar')
        audio = dst
        if enc:
            try:
                enc.result(); tmp.replace(dst)
                if sysf: pathlib.Path(sysf).unlink(missing_ok=True)
            except Exception:
                traceback.print_exc(); tmp.unlink(missing_ok=True); audio = path if rec else None
                warn.append('w_audio')
        if not any(words): raise E.UserError('no_speech')
        tracks, plain = [[x] for x in zip(words, segs)], [(k, w, s) for k, (w, s) in enumerate(zip(words, segs))]
        if vox and E.HAS_VOX:
            for k, (w, s) in enumerate(zip(words, segs)):
                try: tracks[k] = E.untangle(two[k] if two else pcm, w, s, lang, terms, lambda x: j.update(p_diar=.99))
                except Exception: traceback.print_exc()  # остаётся обычный текст
        turns, n = E.turns(*((k, *x) for k, t in enumerate(tracks) for x in t))
        E.mark_overlaps(turns, plain)
        A.add(id=j['id'], title=pathlib.PurePath(j['name']).stem or 'Audio', source=j['name'], lang=lang, lang_p=lang_p,
              duration=j['duration'], took=time.time() - t0, speakers=n, turns=turns, warn=' '.join(warn) or None,
              audio=audio and audio.relative_to(A.ROOT).as_posix())
        del jobs[j['id']]  # дальше запись отдаёт архив
    except Exception as e:
        if not isinstance(e, E.UserError): traceback.print_exc()
        if not rec:
            try: enc.result()
            except Exception: pass
            for x in (A.AUDIO / (j['id'] + '.webm'), A.AUDIO / (j['id'] + '.tmp.webm')): x.unlink(missing_ok=True)
        j.update(stage='error', error=str(e) if isinstance(e, E.UserError) else 'internal',
                 kept=str(path) if rec else None)
    finally:
        if rec: mark(path).unlink(missing_ok=True)
        else: path.unlink(missing_ok=True)


def mark(path): return path.with_suffix('.json')  # лежит рядом с записью, пока она не расшифрована


def recover():
    # программу закрыли посреди записи или расшифровки: доделываем при следующем запуске
    for m in REC.glob('*.json'):
        try:
            d = json.loads(m.read_text('utf8')); m.unlink()  # сразу: сбойная запись не должна ронять каждый запуск
            p, w = m.with_suffix('.webm'), m.with_name(m.stem + ' (system audio).wav')
            s = types.SimpleNamespace(path=w, t0=d['sys_t0']) if d['sys_t0'] and w.is_file() else None
            if p.is_file() and (s or p.stat().st_size):
                i = start(p.name, p, 'auto', 0, '', dict(path=p, sys=s, mic_t0=d['mic_t0']))['id']
                if i in jobs: jobs[i]['back'] = True
        except Exception: traceback.print_exc()


def bye():
    for r in list(recs.values()):
        if r['sys']: r['sys'].stop()
    os._exit(0)


def check(lang, speakers, terms):
    two = lang.split(',')  # один язык или два через запятую
    if lang != 'auto' and (len(two) > 2 or len(set(two)) < len(two) or not set(two) <= set(E.LANGS)): raise HTTPException(400, 'bad_lang')
    if not 0 <= speakers <= 20: raise HTTPException(400, 'bad_speakers')
    terms = ', '.join(x.strip() for x in terms.replace('\0', '').replace('\n', ',').split(',') if x.strip())
    if len(terms) > 5000: raise HTTPException(400, 'long_terms')
    return terms


def start(name, path, lang, speakers, terms, rec=None, vox=False):
    i = uuid.uuid4().hex
    jobs[i] = dict(id=i, name=name, stage='queued', p_asr=0, p_diar=0)
    queue.submit(run, jobs[i], path, lang, speakers, terms, rec, vox)
    return {'id': i}


@app.get('/')
def index():
    # браузеру запрещено всё, кроме этого сервера: ни отправить, ни загрузить что-то на стороне страница не может
    html = (HERE / 'index.html').read_text('utf8')
    js = ' '.join("'sha256-" + base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() + "'"
                  for x in re.findall(r'<script>(.*?)</script>', html, re.S))
    return HTMLResponse(html, headers={'Cache-Control': 'no-cache', 'Permissions-Policy': 'microphone=(self), camera=(), geolocation=()',
        'Content-Security-Policy': f"default-src 'none'; script-src 'self' {js}; style-src 'unsafe-inline'; connect-src 'self'; "
                                   "media-src 'self' blob:; img-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"})


@app.get('/text.js')
def text_js(): return FileResponse(HERE / 'text.js', media_type='text/javascript; charset=utf-8', headers={'Cache-Control': 'no-cache'})


@app.get('/minutes.js')
def minutes_js(): return FileResponse(HERE / 'minutes.js', media_type='text/javascript; charset=utf-8', headers={'Cache-Control': 'no-cache'})


@app.get('/i18n.js')
def i18n_js(): return FileResponse(HERE / 'i18n.js', media_type='text/javascript; charset=utf-8', headers={'Cache-Control': 'no-cache'})


@app.get('/api/help')
def help_(ui: str = 'en'):
    return FileResponse(HERE / f'help.{ui if ui in console.LANGS else "en"}.md', media_type='text/plain; charset=utf-8')


@app.post('/api/ping')
def ping(): return {}


@app.get('/api/privacy')
def privacy(ui: str = 'en'):
    console.set_ui(ui)
    return {'risk': guard.folder_risk(A.ROOT)}


@app.get('/api/vox')
def vox_(): return E.HAS_VOX  # без файлов модели страница прячет галочку


@app.get('/api/langs')
def langs(): return list(E.LANGS)


# запись с микрофона: браузер присылает её кусками, файл растёт прямо в папке recordings;
# звук компьютера сервер пишет сам в соседний wav, в конце дорожки сводятся
@app.post('/api/rec')
def rec_new(system: bool = False, ui: str = 'en'):
    REC.mkdir(exist_ok=True)
    base, n = {'uk': 'Запис', 'ru': 'Запись'}.get(ui, 'Recording') + time.strftime(' %Y-%m-%d %H-%M-%S'), 1
    while True:
        p = REC / (base + (f' ({n})' if n > 1 else '') + '.webm')
        try: p.touch(exist_ok=False); break
        except FileExistsError: n += 1
    s = SystemAudio(p.with_name(p.stem + ' (system audio).wav')) if system else None
    i = uuid.uuid4().hex
    recs[i] = dict(path=p, sys=s, mic_t0=None, seen=time.monotonic(), began=time.monotonic(), saved=None)
    return {'id': i, 'name': p.name, 'sys_error': s and s.error}


@app.put('/api/rec/{i}')
async def rec_add(i: str, req: Request, t0: float = 0, reset: bool = False):
    b = await req.body()
    r = recs.get(i)
    if not r: raise HTTPException(404, 'no_rec')
    r['seen'] = time.monotonic()
    if t0: r['mic_t0'] = t0
    with open(r['path'], 'wb' if reset else 'ab') as f: f.write(b)
    s = r['sys']
    now = {'mic_t0': r['mic_t0'], 'sys_t0': s and s.t0}
    if now != r['saved']: mark(r['path']).write_text(json.dumps(now), 'utf8'); r['saved'] = now
    return {'sys': s and s.level, 'sys_error': s and s.error}


def finish(i, lang, speakers, terms, vox=False):
    with rec_lock: r = recs.pop(i, None)
    if not r: raise HTTPException(404, 'no_rec')
    if r['sys']: r['sys'].stop()
    return start(r['path'].name, r['path'], lang, speakers, terms, r, vox)


@app.post('/api/rec/{i}/done')
def rec_done(i: str, lang: str = Form('auto'), speakers: int = Form(0), terms: str = Form(''), vox: bool = Form(False)):
    return finish(i, lang, speakers, check(lang, speakers, terms), vox)


@app.post('/api/jobs')
def create(file: UploadFile = File(...), lang: str = Form('auto'), speakers: int = Form(0),
           terms: str = Form(''), vox: bool = Form(False)):
    terms = check(lang, speakers, terms)
    fd, path = tempfile.mkstemp(dir=TMP)
    with os.fdopen(fd, 'wb') as f:
        while b := file.file.read(1 << 20): f.write(b)
    return start(file.filename, pathlib.Path(path), lang, speakers, terms, vox=vox)


@app.get('/api/jobs/{i}')
def job(i: str):
    r = jobs.get(i) or A.get(i)
    if not r: raise HTTPException(404, 'no_item')
    return r


@app.get('/api/archive')
def arch(q: str = ''): return A.find(q)


@app.patch('/api/archive/{i}')
def arch_edit(i: str, title: str | None = Body(None), comment: str | None = Body(None), names: list[str] | None = Body(None),
              protocol: str | None = Body(None), cuts: list[list[int]] | None = Body(None)):
    if not A.update(i, title, comment, names, protocol, cuts): raise HTTPException(404, 'no_item')
    return {}


@app.delete('/api/archive/{i}')
def arch_del(i: str):
    try: ok = A.delete(i)
    except PermissionError: ok = True  # файл ещё читает плеер: из архива запись убрана, звук останется в папке
    if not ok: raise HTTPException(404, 'no_item')
    return {}


@app.get('/api/archive/{i}/audio')
def arch_audio(i: str):
    m = A.get(i)
    if not m or not m['audio'] or not (A.ROOT / m['audio']).is_file(): raise HTTPException(404, 'no_sound')
    return FileResponse(A.ROOT / m['audio'], media_type='audio/webm')


@app.post('/api/quit')
def quit_():
    threading.Timer(0.3, bye).start()
    return {}


if __name__ == '__main__':
    threading.Thread(target=watch, daemon=True).start()
    if CONSOLE: console.start(f'http://127.0.0.1:{PORT}', A.DIR, recs, jobs, A.get, lambda: IDLE_MIN * 60 - (time.monotonic() - last), bye)
    recover()
    uvicorn.run(app, host='127.0.0.1', port=PORT, log_level='warning')
