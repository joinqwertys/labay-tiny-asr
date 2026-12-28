"""Запрет сети: программа может общаться только с этим же компьютером. Импортировать раньше всего остального."""
import ctypes, ipaddress, os, pathlib, sys

# адреса отправки статистики, если их кто-то задал в системе
for k in list(os.environ):
    if k.upper().startswith(('OTEL_', 'FASTAPI_')): del os.environ[k]


class Blocked(PermissionError): pass


def _local(host):
    if host in ('localhost', b'localhost', None): return True
    try: return ipaddress.ip_address(host.decode() if isinstance(host, bytes) else host).is_loopback
    except (ValueError, AttributeError): return False


def _hook(event, args):
    if event in ('socket.connect', 'socket.bind', 'socket.sendto', 'socket.sendmsg'):
        a = args[1] if len(args) > 1 else None
        if a is None and event == 'socket.sendmsg': return
        if not (isinstance(a, tuple) and _local(a[0])): raise Blocked(f'{event}: сеть запрещена')
    elif event in ('socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyaddr'):
        if not _local(args[0]): raise Blocked(f'{event}: сеть запрещена')
    elif event in ('subprocess.Popen', 'os.system', 'os.startfile', 'os.exec', 'os.spawn'):
        raise Blocked(f'{event}: запуск других программ запрещён')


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
