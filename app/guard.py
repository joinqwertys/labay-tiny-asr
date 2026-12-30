"""Запрет сети: программа может общаться только с этим же компьютером. Импортировать раньше всего остального.
Одно исключение - dial(): им скачивается модель для саммари с Hugging Face, когда человек нажал кнопку."""
import ctypes, ipaddress, os, pathlib, socket, sys, threading

# адреса отправки статистики, если их кто-то задал в системе
for k in list(os.environ):
    if k.upper().startswith(('OTEL_', 'FASTAPI_')): del os.environ[k]


class Blocked(PermissionError): pass


def _local(host):
    if host in ('localhost', b'localhost', None): return True
    try: return ipaddress.ip_address(host.decode() if isinstance(host, bytes) else host).is_loopback
    except (ValueError, AttributeError): return False


_door = threading.local()  # что открыто сейчас, и только в этом потоке: host - чьё имя можно узнать, ip - куда можно соединиться


def _hf(host): return host == 'huggingface.co' or host.endswith(('.huggingface.co', '.hf.co'))


def _hook(event, args):
    if event in ('socket.connect', 'socket.bind', 'socket.sendto', 'socket.sendmsg'):
        a = args[1] if len(args) > 1 else None
        if a is None and event == 'socket.sendmsg': return
        if event == 'socket.connect' and isinstance(a, tuple) and a[1] == 443 and a[0] == getattr(_door, 'ip', ''): return
        if not (isinstance(a, tuple) and _local(a[0])): raise Blocked(f'{event}: сеть запрещена')
    elif event in ('socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyaddr'):
        if event == 'socket.getaddrinfo' and args[0] == getattr(_door, 'host', ''): return
        if not _local(args[0]): raise Blocked(f'{event}: сеть запрещена')
    elif event in ('subprocess.Popen', 'os.system', 'os.startfile', 'os.exec', 'os.spawn'):
        raise Blocked(f'{event}: запуск других программ запрещён')


def dial(host, timeout=30):
    """Соединение с Hugging Face, порт 443. Другие адреса, другие потоки и всё остальное время остаются закрытыми."""
    if not _hf(host): raise Blocked(f'{host}: сеть запрещена')
    err = OSError('no address')
    try:
        _door.host = host
        for kind, a in {(x[0], x[4]) for x in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}:
            s = socket.socket(kind, socket.SOCK_STREAM); s.settimeout(timeout); _door.ip = a[0]
            try: s.connect(a); return s
            except OSError as e: s.close(); err = e
        raise err
    finally: _door.host = _door.ip = ''


sys.addaudithook(_hook)  # снять такой запрет до выхода из программы нельзя


# asyncio в Windows соединяется в обход этих событий, поэтому закрыт отдельно
from asyncio import windows_events as _we


def _checked(real, pos):
    def f(self, *args, **kw):
        a = kw.get('addr', args[pos] if len(args) > pos else None)
        if not (isinstance(a, tuple) and _local(a[0])): raise Blocked('asyncio: сеть запрещена')
        return real(self, *args, **kw)
    return f


_we.IocpProactor.connect = _checked(_we.IocpProactor.connect, 1)
_we.IocpProactor.sendto = _checked(_we.IocpProactor.sendto, 3)


def folder_risk(p):
    """Папка в облаке или на сетевом диске: тогда записи уедут с компьютера без участия программы."""
    p = pathlib.Path(p).resolve(); low = str(p).lower()
    if low.startswith('\\\\') or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) == 4: return 'net'
    roots = [v.lower().rstrip('\\') for k, v in os.environ.items() if k.upper().startswith('ONEDRIVE') and v]
    if any(low == r or low.startswith(r + '\\') for r in roots): return 'cloud'
    names = ('onedrive', 'dropbox', 'google drive', 'googledrive', 'my drive', 'мой диск', 'yandex.disk', 'yandexdisk',
             'яндекс.диск', 'icloud', 'nextcloud', 'megasync', 'pcloud', 'box sync')
    return 'cloud' if any(x.lower().startswith(names) for x in p.parts[1:]) else None
