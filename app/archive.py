"""Архив расшифровок: archive/archive.db и звук рядом."""
import json, pathlib, sqlite3, time
from contextlib import closing

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / 'archive'
AUDIO = DIR / 'audio'
COLS = 'id created title comment source lang lang_p duration took speakers names turns audio warn'.split()


def norm(s): return s.lower().replace('ё', 'е')


def db():
    c = sqlite3.connect(DIR / 'archive.db', timeout=10)
    c.row_factory = sqlite3.Row
    return c


def init():
    AUDIO.mkdir(parents=True, exist_ok=True)
    with closing(db()) as c, c:
        c.execute(f"create table if not exists meetings({', '.join(COLS)}, search, primary key(id))")
        # отдельной таблицей: так архив открывается и в версии 1.0
        c.execute('create table if not exists protocols(id primary key, text)')


def _search(title, comment, names, turns, protocol=''):
    return norm('\n'.join([title, comment, protocol, *names, *(t['text'] for t in turns)]))


def add(**m):
    m = {'created': time.time(), 'comment': '', 'names': [''] * m['speakers'], 'warn': None, 'lang_p': None, **m}
    s = _search(m['title'], m['comment'], m['names'], m['turns'])
    m['names'], m['turns'] = json.dumps(m['names'], ensure_ascii=False), json.dumps(m['turns'], ensure_ascii=False)
    with closing(db()) as c, c:
        c.execute(f"insert into meetings values({','.join('?' * (len(COLS) + 1))})", [m[k] for k in COLS] + [s])


def _protocol(c, i):
    r = c.execute('select text from protocols where id=?', [i]).fetchone()
    return r[0] if r else ''


def get(i):
    with closing(db()) as c:
        r = c.execute('select * from meetings where id=?', [i]).fetchone(); p = _protocol(c, i)
    if not r: return None
    m = {k: r[k] for k in COLS}
    m['names'], m['turns'] = json.loads(m['names']), json.loads(m['turns'])
    m['stage'], m['protocol'] = 'done', p
    return m


def find(q=''):
    words = norm(q).split()
    with closing(db()) as c:
        rows = c.execute('select id,created,title,comment,duration,speakers,names' + (',turns' if words else '') +
                         ' from meetings' + (' where ' + ' and '.join(['instr(search,?)>0'] * len(words)) if words else '') +
                         ' order by created desc', words).fetchall()
    out = []
    for r in rows:
        m = {k: r[k] for k in ('id', 'created', 'title', 'comment', 'duration', 'speakers')}
        m['names'] = [n for n in dict.fromkeys(json.loads(r['names'])) if n.strip()]
        if words:  # кусок текста вокруг первого найденного слова
            for t in json.loads(r['turns']):
                n = norm(t['text']); a = min((x for x in map(n.find, words) if x >= 0), default=-1)
                if a >= 0:
                    b = max(0, a - 60)
                    m['snippet'] = ('…' if b else '') + t['text'][b:a + 120] + ('…' if len(t['text']) > a + 120 else '')
                    break
        out.append(m)
    return out


def _join(ws): return ''.join((' ' if n and not w[3] else '') + w[2] for n, w in enumerate(ws))


def relay(turns, cuts, people):
    """Заново делит те же слова на реплики. cuts - [говорящий, сколько слов, 1 если граница перед репликой сделана вручную].
    То же самое делает relay в index.html. None, если деление не подходит к записи."""
    ws = [w for t in turns for w in t['words']]
    if not all(len(x) == 3 and 0 <= x[0] < people and x[1] > 0 for x in cuts) or sum(x[1] for x in cuts) != len(ws): return None
    out, ends, p = [], [], 0
    for k, n, cut in cuts:
        w = ws[p:p + n]; p += n; ends.append(p)
        out.append({'speaker': k, 'start': w[0][0], 'end': w[-1][1], 'text': _join(w), 'words': w, **({'cut': 1} if cut else {})})
    p = 0
    for t in turns:  # пометки «говорили одновременно» уходят к той части, где ближайшее слово
        for a in t.get('over', []):
            n = p + min(range(len(t['words'])), key=lambda j: max(t['words'][j][0] - a, a - t['words'][j][1], 0))
            out[next(i for i, e in enumerate(ends) if n < e)].setdefault('over', []).append(a)
        p += len(t['words'])
    return out


def update(i, title=None, comment=None, names=None, protocol=None, cuts=None):
    """cuts - новое деление на реплики, см. relay; новые люди добавляются в конец names."""
    with closing(db()) as c, c:
        c.execute('begin immediate')
        r = c.execute('select title,comment,names,turns from meetings where id=?', [i]).fetchone()
        if not r: return False
        title = (title.strip() or r['title']) if title is not None else r['title']
        comment = comment if comment is not None else r['comment']
        old = json.loads(r['names'])
        names = names if names is not None and len(old) <= len(names) <= 50 else old
        turns = json.loads(r['turns'])
        if cuts is not None: turns = relay(turns, cuts, len(names)) or turns
        if protocol is None: protocol = _protocol(c, i)
        else: c.execute('insert or replace into protocols values(?,?)', [i, protocol])
        c.execute('update meetings set title=?,comment=?,names=?,speakers=?,turns=?,search=? where id=?',
                  [title, comment, json.dumps(names, ensure_ascii=False), len(names), json.dumps(turns, ensure_ascii=False),
                   _search(title, comment, names, turns, protocol), i])
    return True


def delete(i):
    m = get(i)
    if not m: return False
    with closing(db()) as c, c:
        c.execute('delete from meetings where id=?', [i]); c.execute('delete from protocols where id=?', [i])
    if m['audio']: (ROOT / m['audio']).unlink(missing_ok=True)
    return True
