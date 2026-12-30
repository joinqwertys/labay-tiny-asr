"""Локальный сервер: http://127.0.0.1:7878 (доступен только с этого компьютера)."""
import guard  # первым: закрывает сеть
import base64, hashlib, json, mimetypes, os, pathlib, re, shutil, sys, threading, time, traceback, uuid
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
CONSOLE = sys.stdout is not None and sys.stdout.isatty()
if CONSOLE or sys.stdout is None:  # подробности ошибок идут в файл, окно терминала остаётся для состояния
    sys.stdout = sys.stderr = open(HERE / 'server.log', 'w', encoding='utf8', buffering=1)

import uvicorn
from fastapi import Body, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
import archive as A, engine as E, fetch, llm, summary, versions
from syscap import SystemAudio
import console

PORT = int(os.environ.get('TINYASR_PORT', 7878))
IDLE_MIN = float(os.environ.get('TINYASR_IDLE_MIN', 30))  # минут без дела до автовыключения
LOST_SEC = 60  # столько секунд нет звука от вкладки - считаем, что её закрыли, и сохраняем записанное
HOSTS = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
REC = HERE.parent / 'recordings'
KEEP = REC / 'tracks'  # если такая папка есть, исходные дорожки созвонов остаются в ней
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
sums = {}  # номер записи в архиве -> ход саммари
recs, rec_lock = {}, threading.Lock()  # номер идущей записи -> её данные
jobs, queue, pool = {}, ThreadPoolExecutor(1), ThreadPoolExecutor(3)
last, inflight = time.monotonic(), 0
A.init()
TMP = A.DIR / 'tmp'  # здесь загружаемые файлы лежали до версии 1.2
for x in TMP.iterdir() if TMP.is_dir() else ():  # остатки после сбоя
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
                try: finish(i)
                except Exception: traceback.print_exc()
        if inflight or working() or fetch.busy(): last = time.monotonic()
        elif time.monotonic() - last > IDLE_MIN * 60: os._exit(0)


def run(j, m, lang, speakers, terms, vox, asr, emb):
    """m - строка из A.box. Звук с микрофона и звук для «Распознать заново» уже лежит на своём месте, файл сначала сжимаем."""
    path, enc, tmp = A.ROOT / m['path'], None, None
    try:
        t0 = time.time()
        j['stage'], two = 'decode', None
        file, sysf = path.parent == A.NEW, m['sys'] and m['sys_t0'] and (A.ROOT / m['sys'])
        if sysf and sysf.is_file():
            try: mic = E.decode(path)
            except E.UserError: mic = E.np.zeros(0, E.np.float32)  # микрофон молчал или не писался
            shift = m['sys_t0'] - (m['mic_t0'] or m['sys_t0'])
            if KEEP.exists():  # отладка: обе дорожки до обработки
                for x in (path, sysf): shutil.copy2(x, KEEP)
                (KEEP / (path.stem + '.offset.txt')).write_text(str(shift))
            two = E.align(mic, sysf, shift)
            pcm = E.mix(*two)
            if speakers == 1: two = None
        else: sysf, pcm = None, E.decode(path)
        if not len(pcm): raise E.UserError('no_sound')
        dst = A.AUDIO / (j['id'] + '.webm') if file else path
        tmp = dst.with_name(dst.stem + '.tmp.webm')
        enc = pool.submit(E.encode, pcm, tmp) if sysf or file else None
        j['duration'] = len(pcm) / E.SR
        warn, lang_p = [], None
        if lang == 'auto':
            j['stage'] = 'lang'
            lang, lang_p = E.detect_lang(pcm)
        j['stage'] = 'work'
        if speakers == 1 or (two and speakers == 2): j['p_diar'] = None
        prog = lambda x: j.update(p_diar=x)
        if two:  # созвон: каждую сторону распознаём отдельно, поэтому одновременная речь не смешивается
            words = [E.transcribe(p, lang, lambda x, k=k: j.update(p_asr=(k + x) / 2), terms, asr) for k, p in enumerate(two)]
            words[0] = E.drop_echo(*words)
        else:
            d = pool.submit(E.diarize, pcm, speakers, prog, emb) if speakers != 1 else None
            words = [E.transcribe(pcm, lang, lambda x: j.update(p_asr=x), terms, asr)]
        segs = [[] for _ in words]
        try:
            if two: segs = E.call_voices(words, two, speakers, prog, emb)
            elif d: segs = [d.result()]
        except Exception:  # текст важнее: без голосов тоже отдаём
            traceback.print_exc(); warn.append('w_diar')
        if not any(words): raise E.UserError('no_speech')  # до замены дорожек: после ошибки запись можно распознать ещё раз
        audio = dst
        if enc:
            try:
                enc.result(); tmp.replace(dst)
                if sysf: pathlib.Path(sysf).unlink(missing_ok=True)
            except Exception:
                traceback.print_exc(); tmp.unlink(missing_ok=True); audio = None if file else path
                warn.append('w_audio')
        tracks, plain = [[x] for x in zip(words, segs)], [(k, w, s) for k, (w, s) in enumerate(zip(words, segs))]
        if vox in E.SEPS:
            for k, (w, s) in enumerate(zip(words, segs)):
                try: tracks[k] = E.untangle(two[k] if two else pcm, w, s, lang, terms, lambda x, k=k: j.update(p_sep=(k + x) / len(segs)), asr, vox, emb)
                except Exception: traceback.print_exc()  # остаётся обычный текст
        used = E.asr_used(lang, asr) + ([emb] if any(segs) else []) + ([vox] if any(len(t) > 1 for t in tracks) else [])
        turns, n = E.turns(*((k, *x) for k, t in enumerate(tracks) for x in t))
        E.mark_overlaps(turns, plain)
        m = A.box(j['id']) or m  # название и комментарий могли поменять, пока шла работа
        A.add(id=j['id'], created=m['created'], title=m['title'], comment=m['comment'], source=m['source'], lang=lang, lang_p=lang_p,
              duration=j['duration'], took=time.time() - t0, speakers=n, turns=turns, warn=' '.join(warn) or None, models=used,
              audio=audio and audio.relative_to(A.ROOT).as_posix())
        A.box_del(j['id'], files=False); del jobs[j['id']]  # дальше запись отдаёт архив
        if file:
            try: path.unlink(missing_ok=True)
            except OSError: pass  # ещё читает плеер, уберём при запуске
    except Exception as e:
        if not isinstance(e, E.UserError): traceback.print_exc()
        try: enc and enc.result()
        except Exception: pass
        for x in (tmp, tmp and file and dst):
            if x: x.unlink(missing_ok=True)
        err = str(e) if isinstance(e, E.UserError) else 'internal'
        A.box_set(j['id'], error=err, opt=None)  # запись остаётся в архиве нераспознанной
        j.update(stage='error', error=err)


def mark(path): return path.with_suffix('.json')  # лежит рядом с записью, пока она идёт


def stash(path, sysf, mic_t0, sys_t0):
    """Законченная запись с микрофона -> архив, пока без текста."""
    sysf = sysf if sysf and sys_t0 and sysf.is_file() else None
    st = path.stat()
    if not sysf and not st.st_size: path.unlink(); raise HTTPException(400, 'no_sound')
    E.finalize(path); n = []
    for x in (path, sysf):
        try: n.append(x and E.probe(x) or 0)
        except E.UserError: pass
    return A.box_add(created=st.st_mtime, title=path.stem, source=path.name, path=path, sys=sysf, mic_t0=mic_t0, sys_t0=sys_t0, duration=max(n, default=0) or None)


def recover():
    # программу закрыли посреди записи: сохраняем то, что успело записаться
    have = {b['path'] for b in A.box()}
    for m in REC.glob('*.json'):
        try:
            d, p = json.loads(m.read_text('utf8')), m.with_suffix('.webm')
            if p.is_file() and A.rel(p) not in have: stash(p, m.with_name(m.stem + ' (system audio).wav'), d['mic_t0'], d['sys_t0'])
        except Exception: traceback.print_exc()
        m.unlink(missing_ok=True)  # сбойная запись не должна мешать каждому запуску
    # закрыли посреди распознавания: повторяем один раз с теми же настройками
    for b in A.box():
        if not b['opt']: continue
        A.box_set(b['id'], opt=None)
        try: o = json.loads(b['opt']); check(**o); start(b['id'], o, back=True)
        except Exception: traceback.print_exc()


def bye():
    for r in list(recs.values()):
        if r['sys']: r['sys'].stop()
    os._exit(0)


BUSY = ('queued', 'load', 'work')


def working():
    return bool(recs) or any(j['stage'] != 'error' for j in list(jobs.values())) or any(s['stage'] in BUSY for s in list(sums.values()))


def summarize(i, s, writer, checker, t):
    t0 = time.monotonic()
    def progress(p):
        s.update(stage='work', p=p, left=(time.monotonic() - t0) * (1 - p) / p if p > .04 else None)
    try:
        m = A.get(i)
        if s['stop']: raise llm.LlmError('stopped')
        if not m: raise llm.LlmError('no_item')
        s['stage'] = 'load'; E.parakeet.drop()  # освобождаем память: обе модели сразу слабому компьютеру не поднять
        text = summary.make(m, writer, checker, E.CPUS, t, progress, lambda: s['stop'])
        if not A.update(i, protocol=text, keep=True): raise llm.LlmError('no_item')
        s.update(stage='done', p=1, left=0, took=time.monotonic() - t0)
    except llm.LlmError as e: s.update(stage='stopped' if str(e) == 'stopped' else 'error', error=str(e))
    except Exception: traceback.print_exc(); s.update(stage='error', error='internal')


def check(lang, speakers, terms, asr, emb, vox=''):
    two = lang.split(',')  # один язык или два через запятую
    if lang != 'auto' and (len(two) > 2 or len(set(two)) < len(two) or not set(two) <= set(E.LANGS)): raise HTTPException(400, 'bad_lang')
    if not 0 <= speakers <= 20: raise HTTPException(400, 'bad_speakers')
    if asr not in ('tiny', 'parakeet') or emb not in E.EMBS or vox and vox not in E.SEPS: raise HTTPException(400, 'bad_model')
    terms = ', '.join(x.strip() for x in terms.replace('\0', '').replace('\n', ',').split(',') if x.strip())
    if len(terms) > 5000: raise HTTPException(400, 'long_terms')
    return terms


def start(i, opt, back=False):
    m = A.box(i)
    if not m: raise HTTPException(404, 'no_item')
    with rec_lock:  # двойное нажатие не запускает работу дважды
        if active(i): return {'id': i}
        jobs[i] = dict(id=i, name=m['source'], stage='queued', p_asr=0, p_diar=0, back=back)
    A.box_set(i, error=None, opt=None if back else json.dumps(opt, ensure_ascii=False))  # если закроют посреди работы, при запуске она повторится
    queue.submit(run, jobs[i], m, **opt)
    return {'id': i}


def active(i): return i in jobs and jobs[i]['stage'] != 'error' and jobs[i]


def options(lang: str = Form('auto'), speakers: int = Form(0), terms: str = Form(''), vox: str = Form(''), asr: str = Form('tiny'), emb: str = Form('eres2net')):
    return dict(lang=lang, speakers=speakers, terms=check(lang, speakers, terms, asr, emb, vox), vox=vox, asr=asr, emb=emb)


@app.get('/')
def index():
    # браузеру запрещено всё, кроме этого сервера: ни отправить, ни загрузить что-то на стороне страница не может
    html = (HERE / 'index.html').read_text('utf8')
    js = ' '.join("'sha256-" + base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() + "'"
                  for x in re.findall(r'<script>(.*?)</script>', html, re.S))
    return HTMLResponse(html, headers={'Cache-Control': 'no-cache', 'Permissions-Policy': 'microphone=(self), camera=(), geolocation=()',
        'Content-Security-Policy': f"default-src 'none'; script-src 'self' {js}; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                                   "media-src 'self' blob:; img-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"})


@app.get('/{name}.js')
def js(name: str):
    if name not in ('text', 'minutes', 'analysis', 'anview', 'i18n', 'ui'): raise HTTPException(404)
    return FileResponse(HERE / f'{name}.js', media_type='text/javascript; charset=utf-8', headers={'Cache-Control': 'no-cache'})


@app.get('/style.css')
def css(): return FileResponse(HERE / 'style.css', media_type='text/css; charset=utf-8', headers={'Cache-Control': 'no-cache'})


@app.get('/api/versions')
def versions_(): return versions.all_(hashes=not working())  # отпечатки читают файлы целиком, распознаванию не мешаем


@app.get('/api/help')
def help_(ui: str = 'en'):
    return FileResponse(HERE / f'help.{ui if ui in console.LANGS else "en"}.md', media_type='text/plain; charset=utf-8')


@app.post('/api/ping')
def ping(): return {}


@app.get('/api/privacy')
def privacy(ui: str = 'en'):
    console.set_ui(ui)
    return {'risk': guard.folder_risk(A.ROOT)}


@app.get('/api/models')
def models():  # чего нет в папке, того страница не предлагает
    llm.refresh()  # файл могли положить или удалить, пока программа работала
    return {'parakeet': sorted(l for l in E.LANGS if E.parakeet.knows(l)), 'voices': E.EMBS, 'seps': E.SEPS, 'writers': llm.WRITERS, 'checkers': llm.CHECKERS}


@app.get('/api/fetch')
def fetch_state(): return fetch.state()


@app.post('/api/fetch/{name}')
def fetch_start(name: str):
    if name not in llm.SRC: raise HTTPException(400, 'bad_model')
    fetch.start(name)
    return fetch.state()


@app.delete('/api/fetch/{name}')
def fetch_stop(name: str):
    fetch.stop(name)
    return fetch.state()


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
    if now != r['saved']: mark(r['path']).write_text(json.dumps(now, ensure_ascii=False), 'utf8'); r['saved'] = now
    return {'sys': s and s.level, 'sys_error': s and s.error}


def finish(i):
    with rec_lock: r = recs.pop(i, None)
    if not r: raise HTTPException(404, 'no_rec')
    if r['sys']: r['sys'].stop()
    i = stash(r['path'], r['sys'] and pathlib.Path(r['sys'].path), r['mic_t0'], r['sys'] and r['sys'].t0)
    mark(r['path']).unlink(missing_ok=True)
    return {'id': i}


@app.post('/api/rec/{i}/done')
def rec_done(i: str): return finish(i)


# файл сразу ложится в архив, распознают его потом
@app.post('/api/jobs')
def create(file: UploadFile = File(...)):
    name = pathlib.PurePath(file.filename or 'Audio'); i = uuid.uuid4().hex
    path = A.NEW / (i + (name.suffix.lower() if re.fullmatch(r'\.\w{1,8}', name.suffix) else ''))
    try:
        with open(path, 'wb') as f: shutil.copyfileobj(file.file, f, 1 << 20)
        sec = E.probe(path)
        return {'id': A.box_add(id=i, title=name.stem or 'Audio', source=name.name, path=path, duration=sec)}
    except BaseException as e:
        path.unlink(missing_ok=True)
        if isinstance(e, E.UserError): raise HTTPException(400, str(e))
        raise


@app.post('/api/jobs/{i}/start')
def job_start(i: str, opt: dict = Depends(options)): return start(i, opt)


# ещё одна расшифровка того же звука. Прежняя запись с правками и саммари остаётся как была
@app.post('/api/archive/{i}/again')
def again_(i: str, opt: dict = Depends(options)):
    m = A.get(i)
    if not m: raise HTTPException(404, 'no_item')
    if not m['path']: raise HTTPException(404, 'no_sound')
    base = re.sub(r' \(\d+\)$', '', m['title']); have = {x['title'] for x in A.find() + A.box()}; k = 2
    while f'{base} ({k})' in have: k += 1
    n = uuid.uuid4().hex; dst = A.AUDIO / (n + '.webm')
    try: os.link(m['path'], dst)  # второе имя того же файла: места не занимает, удалять записи можно по отдельности
    except OSError: shutil.copy2(m['path'], dst)
    A.box_add(id=n, title=f'{base} ({k})', comment=m['comment'], source=m['source'], path=dst, duration=m['duration'])
    return start(n, opt)


@app.get('/api/jobs/{i}')
def job(i: str):
    b = A.box(i)
    if b: return dict(id=i, stage='new', **{k: b[k] for k in ('created', 'title', 'comment', 'source', 'duration', 'error')},
                      tracks=1 + bool(b['sys']), path=str(A.ROOT / b['path'])) | (active(i) or {})
    r = A.get(i)
    if not r: raise HTTPException(404, 'no_item')
    return r


@app.get('/api/archive')
def arch(q: str = ''):
    ws = A.norm(q).split()  # нераспознанные стоят в том же списке, у них есть stage
    new = [dict(id=b['id'], stage='new', p_asr=0, p_diar=0, names=[], **{k: b[k] for k in ('created', 'title', 'comment', 'duration', 'error')}) | (active(b['id']) or {})
           for b in A.box() if all(w in A.norm(b['title'] + '\n' + (b['comment'] or '')) for w in ws)]
    return sorted(new + A.find(q), key=lambda x: -x['created'])


@app.patch('/api/archive/{i}')
def arch_edit(i: str, title: str | None = Body(None), comment: str | None = Body(None), names: list[str] | None = Body(None),
              protocol: str | None = Body(None), cuts: list[list[int]] | None = Body(None), keep: bool = Body(False)):
    if A.box(i):
        if title and title.strip(): A.box_set(i, title=title.strip())
        if comment is not None: A.box_set(i, comment=comment)
        return {}
    if not A.update(i, title, comment, names, protocol, cuts, keep): raise HTTPException(404, 'no_item')
    return {}


@app.put('/api/archive/{i}/analysis')
def an_save(i: str, rev: int = Body(...), data: dict = Body(...)):
    if len(json.dumps(data)) > 5_000_000: raise HTTPException(413, 'an_big')
    r = A.analysis(i, rev, data)
    if r is None: raise HTTPException(404, 'no_item')
    if r is False: raise HTTPException(409, 'an_conflict')
    return {'rev': r}


@app.post('/api/archive/{i}/summary')
def sum_new(i: str, writer: str = Body(...), checker: str = Body(''), t: dict[str, str] = Body(...)):
    llm.refresh()
    if writer in llm.CHAT and writer not in llm.WRITERS: raise HTTPException(409, 'llm_gone')
    if writer not in llm.WRITERS or checker and checker not in llm.CHECKERS: raise HTTPException(400, 'bad_model')
    if not {'person', 'head', 'gist', 'decided', 'tasks', 'open', 'dropped', 'none', 'unsure', 'foot'} <= set(t): raise HTTPException(400, 'bad_model')
    if not A.get(i): raise HTTPException(404, 'no_item')
    if sums.get(i, {}).get('stage') not in BUSY:
        s = sums[i] = dict(stage='queued', p=0, left=None, stop=False)
        queue.submit(summarize, i, s, writer, checker or None, t)  # та же очередь: расшифровка и саммари не мешают друг другу
    return {}


@app.get('/api/archive/{i}/summary')
def sum_get(i: str): return sums.get(i) or {'stage': 'none'}


@app.delete('/api/archive/{i}/summary')
def sum_stop(i: str):
    if i in sums: sums[i]['stop'] = True
    return {}


@app.delete('/api/archive/{i}')
def arch_del(i: str):
    if active(i): raise HTTPException(409, 'in_work')
    jobs.pop(i, None)
    try: ok = A.box_del(i) or A.delete(i)
    except PermissionError: ok = True  # файл ещё читает плеер: из архива запись убрана, звук останется в папке
    if not ok: raise HTTPException(404, 'no_item')
    return {}


@app.get('/api/archive/{i}/audio')
def arch_audio(i: str, track: int = 0):
    if b := A.box(i):
        p = A.ROOT / (b['sys'] if track and b['sys'] else b['path']); t = mimetypes.guess_type(p.name)[0] or ''
        if not p.is_file(): raise HTTPException(404, 'no_sound')
        # чужой файл отдаём только как звук или видео, чтобы браузер не открыл его как страницу
        return FileResponse(p, media_type=t if t.startswith(('audio/', 'video/')) else 'application/octet-stream')
    m = A.get(i)
    if not m or not m['audio'] or not (A.ROOT / m['audio']).is_file(): raise HTTPException(404, 'no_sound')
    return FileResponse(A.ROOT / m['audio'], media_type='audio/webm')


waves = {}


# волна для плеера. Пока что-то распознаётся или пишется, не считаем: страница покажет ровную линию
@app.get('/api/archive/{i}/peaks')
def arch_peaks(i: str, track: int = 0):
    b = A.box(i); m = b or A.get(i)
    if not m: raise HTTPException(404, 'no_item')
    p = (b['sys'] if track and b['sys'] else b['path']) if b else m['audio']
    p = p and A.ROOT / p
    if not p or not p.is_file(): raise HTTPException(404, 'no_sound')
    s = p.stat(); key = (str(p), s.st_size, s.st_mtime_ns)
    if key not in waves:
        if working(): return []
        waves[key] = E.peaks(p)
    return waves[key]


@app.post('/api/quit')
def quit_():
    threading.Timer(0.3, bye).start()
    return {}


if __name__ == '__main__':
    threading.Thread(target=watch, daemon=True).start()
    if CONSOLE: console.start(f'http://127.0.0.1:{PORT}', A.DIR, recs, jobs, A.get, lambda: IDLE_MIN * 60 - (time.monotonic() - last), bye)
    recover()
    uvicorn.run(app, host='127.0.0.1', port=PORT, log_level='warning')
