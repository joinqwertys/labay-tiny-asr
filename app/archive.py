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


def _search(title, comment, names, turns):
    return norm('\n'.join([title, comment, *names, *(t['text'] for t in turns)]))


def add(**m):
    m = {'created': time.time(), 'comment': '', 'names': [''] * m['speakers'], 'warn': None, 'lang_p': None, **m}
    s = _search(m['title'], m['comment'], m['names'], m['turns'])
    m['names'], m['turns'] = json.dumps(m['names'], ensure_ascii=False), json.dumps(m['turns'], ensure_ascii=False)
    with closing(db()) as c, c:
        c.execute(f"insert into meetings values({','.join('?' * (len(COLS) + 1))})", [m[k] for k in COLS] + [s])


def get(i):
    with closing(db()) as c: r = c.execute('select * from meetings where id=?', [i]).fetchone()
    if not r: return None
    m = {k: r[k] for k in COLS}
    m['names'], m['turns'] = json.loads(m['names']), json.loads(m['turns'])
    m['stage'] = 'done'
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


def update(i, title=None, comment=None, names=None):
    with closing(db()) as c, c:
        c.execute('begin immediate')
        r = c.execute('select title,comment,names,turns from meetings where id=?', [i]).fetchone()
        if not r: return False
        title = (title.strip() or r['title']) if title is not None else r['title']
        comment = comment if comment is not None else r['comment']
        old = json.loads(r['names'])
        names = names if names is not None and len(names) == len(old) else old
        c.execute('update meetings set title=?,comment=?,names=?,search=? where id=?',
                  [title, comment, json.dumps(names, ensure_ascii=False), _search(title, comment, names, json.loads(r['turns'])), i])
    return True


def delete(i):
    m = get(i)
    if not m: return False
    with closing(db()) as c, c: c.execute('delete from meetings where id=?', [i])
    if m['audio']: (ROOT / m['audio']).unlink(missing_ok=True)
    return True
