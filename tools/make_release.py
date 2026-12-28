"""Builds dist/*.zip. Only listed folders go in, so personal recordings never do. Run: python\\python.exe tools\\make_release.py"""
import pathlib, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME, VER, MAIN = 'Labay-Tiny-ASR', '1.0', 'en-ru-uk.tzf'
FILES = ['LICENSE', 'NOTICE', 'README.md', 'THIRD_PARTY.md', 'DISCLAIMER.md', 'start.vbs', 'block-internet.cmd']
DIRS = ['app', 'diar', 'docs', 'models', 'python', 'src', 'tools']
SKIP_DIRS = {'__pycache__', 'target', 'Scripts'}  # caches and script launchers hold paths of this computer
SKIP_EXT = {'.log', '.pyc', '.lib', '.pdb'}
PACKED = {'.tzf', '.onnx', '.bin', '.tpar', '.jpg'}


def files():
    for f in FILES: yield ROOT / f
    for d in DIRS:
        for p in sorted((ROOT / d).rglob('*')):
            r = p.relative_to(ROOT)
            if p.is_file() and not SKIP_DIRS & set(r.parts) and p.suffix.lower() not in SKIP_EXT: yield p


def build(name, items):
    out = ROOT / 'dist' / name
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p, a in items: z.write(p, a, zipfile.ZIP_STORED if p.suffix in PACKED else None)
    print(f'{name}: {out.stat().st_size / 2**20:.0f} MB')


packs = [p for p in sorted((ROOT / 'models').glob('*.tzf')) if p.name != MAIN]
build(f'{NAME}-{VER}-windows-x64.zip', [(p, f'{NAME}/{p.relative_to(ROOT).as_posix()}') for p in files() if p not in packs])
build(f'{NAME}-{VER}-more-languages.zip', [(p, f'models/{p.name}') for p in packs])
