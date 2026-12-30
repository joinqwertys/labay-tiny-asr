"""Окно терминала: журнал событий, строка состояния и остановка по двойному Ctrl+C. Текст расшифровок сюда не выводится."""
import ctypes, os, shutil, sys, threading, time
from ctypes import wintypes
from version import VERSION

LANGS = ('en', 'uk', 'ru')
AGAIN = 5  # секунд на второе нажатие
S = {
 'title': (f'Labay Tiny ASR {VERSION}: audio transcription', f'Labay Tiny ASR {VERSION}: розшифрування аудіо', f'Labay Tiny ASR {VERSION}: расшифровка аудио'),
 'page': ('Page:    {}', 'Сторінка:  {}', 'Страница:   {}'),
 'local': ('Everything stays on this computer. The network is blocked.', 'Усе лишається на цьому комп’ютері. Мережу заборонено.', 'Всё остаётся на этом компьютере. Сеть запрещена.'),
 'how': ('To stop: press Ctrl+C twice. Closing this window also stops the program.', 'Зупинити: двічі натисніть Ctrl+C. Якщо закрити це вікно, програма теж зупиниться.', 'Остановить: дважды нажмите Ctrl+C. Если закрыть это окно, программа тоже остановится.'),
 'ready': ('Ready', 'Готово до роботи', 'Готова к работе'),
 'idle': ('Waiting. Shuts down in {} min', 'Очікує. Вимкнеться через {} хв', 'Ждёт. Выключится через {} мин'),
 'rec': ('Recording {}', 'Іде запис {}', 'Идёт запись {}'),
 'rec+': ('Recording started: {}', 'Запис почався: {}', 'Запись началась: {}'),
 'rec-': ('Recording finished: {}', 'Запис закінчено: {}', 'Запись закончена: {}'),
 'job+': ('Transcribing: {}', 'Розшифровується: {}', 'Расшифровывается: {}'),
 'back+': ('Unfinished recording found, transcribing: {}', 'Знайдено незавершений запис, розшифровується: {}', 'Найдена незаконченная запись, расшифровывается: {}'),
 'done': ('Saved to the archive: {} ({} of audio, voices: {}, took {} s)', 'Збережено в архів: {} ({} звуку, голосів: {}, за {} с)', 'Сохранено в архив: {} ({} звука, голосов: {}, за {} с)'),
 'error': ('Failed: {}. The reason is shown on the page', 'Не вдалося: {}. Причина показана на сторінці', 'Не получилось: {}. Причина показана на странице'),
 'queued': ('In the queue', 'У черзі', 'В очереди'), 'decode': ('Reading the audio', 'Читає звук', 'Читает звук'),
 'lang': ('Detecting the language', 'Визначає мову', 'Определяет язык'),
 'work': ('Transcribing: text {}%', 'Розшифровує: текст {}%', 'Расшифровывает: текст {}%'),
 'work2': ('Transcribing: text {}%, voices {}%', 'Розшифровує: текст {}%, голоси {}%', 'Расшифровывает: текст {}%, голоса {}%'),
 'again': ('Press Ctrl+C again to stop', 'Натисніть Ctrl+C ще раз, щоб зупинити', 'Нажмите Ctrl+C ещё раз, чтобы остановить'),
 'again_busy': ('Work is in progress! Press Ctrl+C again to stop anyway', 'Робота ще триває! Натисніть Ctrl+C ще раз, щоб усе одно зупинити', 'Работа ещё идёт! Нажмите Ctrl+C ещё раз, чтобы всё равно остановить'),
 'bye': ('Stopped', 'Зупинено', 'Остановлена'),
}
ui, _file = 'en', None


def set_ui(x):
    """Язык окна следует за языком страницы и запоминается до следующего запуска."""
    global ui
    if x in LANGS and x != ui:
        ui = x
        try: _file.write_text(x)
        except (OSError, AttributeError): pass


def T(k, *a): return S[k][LANGS.index(ui)].format(*a)
def clock(s): return f'{int(s) // 60}:{int(s) % 60:02}'
def clean(s): return ''.join(c if c.isprintable() else ' ' for c in s)[:80]  # имя файла не должно управлять терминалом


def start(url, folder, recs, jobs, get, idle_left, bye):
    global ui, _file
    _file = folder / 'ui.txt'
    try: ui = _file.read_text().strip()
    except OSError: pass
    if ui not in LANGS: ui = 'en'
    out, lock = open('CONOUT$', 'w', encoding='utf8'), threading.Lock()
    k32, pressed = ctypes.windll.kernel32, [-1e9]

    def put(s): out.write(s); out.flush()

    def on_ctrl(kind):
        if kind > 1:  # окно закрывают: Windows даёт несколько секунд дописать файлы
            bye(); return True
        if time.monotonic() - pressed[0] < AGAIN:
            put('\r\x1b[K' + T('bye') + '\n'); bye()
        pressed[0] = time.monotonic()
        return True

    global _cb  # иначе обработчик соберёт сборщик мусора
    _cb = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)(on_ctrl)
    k32.SetConsoleCtrlHandler(None, False); k32.SetConsoleCtrlHandler(_cb, True)
    h, mode = k32.GetStdHandle(-11), wintypes.DWORD()
    if k32.GetConsoleMode(h, ctypes.byref(mode)): k32.SetConsoleMode(h, mode.value | 4)  # управляющие коды для строки состояния

    def head():
        k32.SetConsoleTitleW(T('title'))
        put('\r\x1b[K\n' + '\n'.join('  ' + x for x in (T('title'), '', T('page', url), T('local'), T('how'))) + '\n\n')

    def state():
        if time.monotonic() - pressed[0] < AGAIN: return T('again_busy' if recs or active() else 'again')
        for r in list(recs.values()): return T('rec', clock(time.monotonic() - r['began']))
        for j in active():
            if j['stage'] != 'work': return T(j['stage'])
            p, d = int(100 * j['p_asr']), j['p_diar']
            return T('work', p) if d is None else T('work2', p, int(100 * d))
        return T('idle', max(1, int(idle_left() / 60 + .99)))

    def active(): return [j for j in list(jobs.values()) if j['stage'] != 'error']

    def loop():
        shown, seen_r, seen_j, line = None, {}, {}, None
        while True:
            log = []
            if ui != shown:
                head(); line = None
                if shown is None: log.append(T('ready'))
                shown = ui
            r, j = dict(recs), dict(jobs)
            log += [T('rec+', clean(x['path'].name)) for i, x in r.items() if i not in seen_r]
            log += [T('rec-', clean(x['path'].name)) for i, x in seen_r.items() if i not in r]
            log += [T('back+' if x.get('back') else 'job+', clean(x['name'])) for i, x in j.items() if i not in seen_j]
            for i, x in j.items():
                if x['stage'] == 'error' and seen_j.get(i) != 'error': log.append(T('error', clean(x['name'])))
            for i in seen_j:
                if i not in j and (m := get(i)):
                    log.append(T('done', clean(m['title']), clock(m['duration']), m['speakers'], f"{m['took']:.0f}"))
            seen_r, seen_j = r, {i: x['stage'] for i, x in j.items()}
            for x in log: put('\r\x1b[K' + time.strftime('  %H:%M  ') + x + '\n'); line = None
            s = ('  ' + state())[:shutil.get_terminal_size().columns - 1]
            if s != line: put('\r\x1b[K' + s); line = s
            time.sleep(.25)

    threading.Thread(target=loop, daemon=True).start()
