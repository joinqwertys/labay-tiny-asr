"""Саммари встречи. Пишущая модель находит решения, поручения и вопросы и называет номер реплики.
Проверяющая решает по каждому пункту, что с ним стало к концу разговора. Время и ссылки ставит код, не модель."""
import re, time
import llm

PART = 7000  # символов за один раз: около 2500 токенов
TAIL = 1500  # сколько следующего куска видно в конце: дело могли отменить чуть позже
RU = dict(
    head='Расшифровка встречи, реплики пронумерованы:',
    find='Задание. Сначала одной-двумя фразами напиши, о чём этот разговор: только темы, без решений и сроков. Потом выпиши важное по трём разделам, каждый пункт с номером реплики, где это сказано:\n'
         'DECISIONS - что решили вместе, в том числе от чего отказались; TASKS - кто что берётся сделать и к какому сроку, начни с имени; OPEN - важный вопрос, который остался без ответа.\n'
         'Пиши по-русски, коротко, своими словами и только то, что прямо сказано. Болтовню и мелочи пропускай.',
    join='Ниже описания частей одной встречи по порядку. Напиши по-русски одним абзацем, от двух до пяти предложений, о чём была встреча. Ничего не добавляй от себя.',
    ask='Что стало с этим к концу разговора: «{}»?',
    took='человек сам взялся это сделать или ему это поручили, и потом это не отменили',
    opts=['об этом твёрдо договорились, это в силе', 'от этого отказались, это перенесли или решили иначе', 'это только обсуждали, решения нет'])
UK = dict(
    head='Розшифровка зустрічі, репліки пронумеровані:',
    find='Завдання. Спочатку однією-двома фразами напиши, про що ця розмова: лише теми, без рішень і строків. Потім випиши важливе за трьома розділами, кожен пункт із номером репліки, де це сказано:\n'
         'DECISIONS - що вирішили разом, зокрема від чого відмовилися; TASKS - хто що береться зробити і до якого строку, почни з імені; OPEN - важливе питання, яке лишилося без відповіді.\n'
         'Пиши українською, коротко, своїми словами і лише те, що прямо сказано. Балачки та дрібниці пропускай.',
    join='Нижче описи частин однієї зустрічі по порядку. Напиши українською одним абзацом, від двох до п’яти речень, про що була зустріч. Нічого не додавай від себе.',
    ask='Що стало з цим до кінця розмови: «{}»?',
    took='людина сама взялася це зробити або їй це доручили, і потім це не скасували',
    opts=['про це твердо домовилися, це в силі', 'від цього відмовилися, це перенесли або вирішили інакше', 'це лише обговорювали, рішення немає'])
EN = dict(
    head='Meeting transcript, lines are numbered:',
    find='Task. First say in one or two phrases what this talk is about: topics only, no decisions or dates. Then list what matters in three sections, each item with the number of the line where it was said:\n'
         'DECISIONS - what was decided together, including what was turned down; TASKS - who takes on what and by when, start with the name; OPEN - an important question left without an answer.\n'
         'Write in {lang}, briefly, in your own words and only what was said. Skip small talk.',
    join='Below are descriptions of the parts of one meeting, in order. Write one paragraph, two to five sentences, in {lang}, about what the meeting covered. Add nothing of your own.',
    ask='By the end of the talk, what happened to this: "{}"?',
    took='a person took it on or was given it, and it was not cancelled later',
    opts=['it was firmly agreed and still stands', 'it was refused, postponed or decided otherwise', 'it was only discussed, there is no decision'])
KIND = {'DECISIONS:': 'decided', 'TASKS:': 'tasks', 'OPEN:': 'open'}
clock = lambda s: (f'{s // 3600}:{s // 60 % 60:02}:{s % 60:02}' if s >= 3600 else f'{s // 60}:{s % 60:02}')


def _lines(turns, names, person):
    """Реплики -> строки [номер, время, текст]. Длинные реплики делятся по предложениям."""
    out = []
    for t in turns:
        w, who = [], (names[t['speaker']].strip() if t['speaker'] < len(names) else '') or person.replace('{0}', str(t['speaker'] + 1))
        for x in t['words']:
            w.append(x)
            if sum(len(y[2]) + 1 for y in w) > 250 and re.search(r'[.?!…]["»”)]*$', x[2]) or len(w) >= 90: out.append((w, who)); w = []
        if w: out.append((w, who))
    return [(n, w[0][0], f"{n}. {who}: {''.join(('' if x[3] or not i else ' ') + x[2] for i, x in enumerate(w))}") for n, (w, who) in enumerate(out, 1)]


def _parts(lines):
    """Куски [начало, конец, конец с хвостом]."""
    a = 0
    while a < len(lines):
        b, size = a, 0
        while b < len(lines) and (size < PART or b == a): size += len(lines[b][2]); b += 1
        c, size = b, 0
        while c < len(lines) and size + len(lines[c][2]) < TAIL: size += len(lines[c][2]); c += 1
        if c == len(lines): b = c  # короткий остаток отдельно не читаем
        yield a, b, c
        a = b


def _grammar(lines):
    nums = ' | '.join(f'"{n}"' for n, *_ in lines)  # другой номер модель назвать не сможет
    return f'root ::= "ABOUT: " text "\\nDECISIONS:\\n" item{{0,6}} "TASKS:\\n" item{{0,8}} "OPEN:\\n" item{{0,5}}\nitem ::= "- [" num "] " text "\\n"\nnum ::= {nums}\ntext ::= [^\\n\\[\\]]{{4,240}}'


def _near(lines, n):
    """Что показать проверяющей: немного до реплики и всё важное после неё."""
    a = max(0, n - 6); b, size = a, 0
    while b < len(lines) and (size < 3800 or b < n): size += len(lines[b][2]); b += 1
    return '\n'.join(x[2] for x in lines[a:b])


def make(m, writer, checker, threads, t, progress=lambda x: None, stop=lambda: False):
    """m - запись из архива, t - подписи на языке интерфейса. Возвращает готовый текст."""
    if checker == writer: checker = None  # та же модель уже в памяти
    lang = {'ru': RU, 'uk': UK}.get(m['lang'].split(',')[0].split('-')[0])
    if not lang:  # язык называем прямо: просьбу «на языке расшифровки» Gemma не выполняет
        name = t.get('lang') or 'the language of the transcript'
        lang = {**EN, **{k: EN[k].replace('{lang}', name) for k in ('find', 'join')}}
    lines = _lines(m['turns'], m['names'], t['person']); parts = list(_parts(lines)); about, items = [], []
    k = .5 / len(parts)  # доли по замеру на 81 минуте: чтение чуть дольше половины, остальное проверка
    with llm.Model(writer, threads, stop) as w:
        for i, (a, b, c) in enumerate(parts):
            text = lang['head'] + '\n' + '\n'.join(x[2] for x in lines[a:c])
            r = w.write(f"{text}\n\n{lang['find']}", 700, _grammar(lines[a:b]), lambda x: progress(k * (i + x)))
            for s in r.split('\n'):  # раздел назван один раз, дальше идут его пункты
                if s.startswith('ABOUT: '): about.append(s[7:].strip())
                elif s in KIND: kind = KIND[s]
                elif (y := re.match(r'- \[(\d+)\] [-–— ]*(.+)', s)) and not any(y[2].lower() == z['text'].lower() for z in items):
                    items.append(dict(kind=kind, n=int(y[1]), text=y[2].strip()))
            progress(k * (i + 1))
        gist = about[0] if len(about) == 1 else w.write(lang['join'] + '\n\n' + '\n'.join('- ' + x for x in about), 300, None, lambda x: progress(.5 + .05 * x)) if about else ''
        if not checker: _check(w, lines, items, lang, progress)
    if checker:
        with llm.Model(checker, threads, stop) as d: _check(d, lines, items, lang, progress)
    return _text(gist, items, lines, t)


def _check(d, lines, items, lang, progress):
    for i, x in enumerate(items):
        opts = [lang['took'], *lang['opts'][1:]] if x['kind'] == 'tasks' else lang['opts']
        p = d.choose(_near(lines, x['n']), lang['ask'].format(x['text']), opts); best = p.index(max(p))
        x['sure'] = max(p) >= .6
        if not x['sure']: best = 0 if x['kind'] != 'open' else 2  # сомневается: пункт остаётся где был, с пометкой
        if x['kind'] == 'open': x['kind'] = 'open' if best else 'decided'  # о нём всё-таки договорились
        elif best: x['kind'] = 'dropped' if best == 1 else 'open'
        progress(.55 + .45 * (i + 1) / len(items))


def _text(gist, items, lines, t):
    out = [t['head'].strip(), f"{t['gist']}:\n{gist}"]
    for k in ('decided', 'tasks', 'open', 'dropped'):
        x = sorted((x for x in items if x['kind'] == k), key=lambda x: x['n'])
        if x or k in ('decided', 'tasks'):
            out.append(f'{t[k]}:\n' + ('\n'.join(f"- [{clock(int(lines[y['n'] - 1][1]))}] {y['text']}{'' if y['sure'] else ' (' + t['unsure'] + ')'}" for y in x) or '- ' + t['none']))
    return '\n\n'.join([*out, t['foot']])
