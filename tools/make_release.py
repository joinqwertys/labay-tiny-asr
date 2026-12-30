"""Builds the zips into ../releases/VERSION, or into dist if there is no ../releases folder. Only listed folders go in, so personal recordings never do. Run: python\\python.exe tools\\make_release.py
Add --languages to build the language pack too: it is needed only when those models change."""
import pathlib, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'app'))
from version import VERSION as VER
NAME, MAIN = 'Labay-Tiny-ASR', 'en-ru-uk.tzf'
FILES = ['LICENSE', 'NOTICE', 'README.md', 'THIRD_PARTY.md', 'DISCLAIMER.md', 'start.vbs', 'block-internet.cmd']
DIRS = ['app', 'diar', 'docs', 'models', 'python', 'src', 'tools']
SKIP_DIRS = {'__pycache__', 'target', 'Scripts'}  # caches and script launchers hold paths of this computer
SKIP_EXT = {'.log', '.pyc', '.lib', '.pdb'}
PACKED = {'.tzf', '.onnx', '.bin', '.tpar', '.jpg', '.gguf'}
LLM = ['engine']  # summary models are bigger than the 2 GB limit of GitHub, people download them by the link in Help
OUT = ROOT.parent / 'releases' / VER if (ROOT.parent / 'releases').is_dir() else ROOT / 'dist'


def files():
    for f in FILES: yield ROOT / f
    for d in DIRS:
        for p in sorted((ROOT / d).rglob('*')):
            r = p.relative_to(ROOT)
            if p.is_file() and not SKIP_DIRS & set(r.parts) and p.suffix.lower() not in SKIP_EXT: yield p

    for d in LLM:
        for p in sorted((ROOT / 'llm' / d).glob('*')):
            if p.is_file(): yield p


def build(name, items):
    out = OUT / name
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p, a in items: z.write(p, a, zipfile.ZIP_STORED if p.suffix in PACKED else None)
    print(f'{name}: {out.stat().st_size / 2**20:.0f} MB')


packs = [p for p in sorted((ROOT / 'models').glob('*.tzf')) if p.name != MAIN]
build(f'{NAME}-{VER}-windows-x64.zip', [(p, f'{NAME}/{p.relative_to(ROOT).as_posix()}') for p in files() if p not in packs])
if '--languages' in sys.argv: build(f'{NAME}-{VER}-more-languages.zip', [(p, f'models/{p.name}') for p in packs])
