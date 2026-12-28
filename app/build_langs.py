# Список языков каждого пакета -> langs.json (запускается один раз при установке)
import ctypes as C, json, pathlib, concurrent.futures as F
R = pathlib.Path(__file__).resolve().parent.parent
L = C.CDLL(str(R/'app/tinyasr.dll'))
L.tinyasr_load_file.restype = C.c_void_p
L.tinyasr_load_file.argtypes = [C.c_char_p, C.c_char_p, C.c_char_p, C.c_size_t]
L.tinyasr_lang_count.argtypes = [C.c_void_p]
L.tinyasr_lang.argtypes = [C.c_void_p, C.c_uint32]; L.tinyasr_lang.restype = C.c_char_p
L.tinyasr_free.argtypes = [C.c_void_p]
def one(p):
    e = C.create_string_buffer(512)
    m = L.tinyasr_load_file(str(p).encode(), str(R/'models/silero_vad.onnx').encode(), e, 512)
    if not m: raise SystemExit(f'{p}: {e.value}')
    r = [L.tinyasr_lang(m, i).decode() for i in range(L.tinyasr_lang_count(m))]
    L.tinyasr_free(m); return p.name, r
with F.ThreadPoolExecutor(4) as ex: packs = dict(ex.map(one, sorted((R/'models').glob('*.tzf'))))
out = {}
for name in sorted(packs, key=lambda n: n != 'en-ru-uk.tzf'):   # en берём из пакета en-ru-uk
    for l in packs[name]: out.setdefault(l, name)
(R/'app/langs.json').write_text(json.dumps(out, indent=1))
print(len(packs), len(out), ascii(list(out)))
