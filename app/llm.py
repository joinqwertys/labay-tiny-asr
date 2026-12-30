"""Языковые модели для саммари через llama.cpp. Необязательные: папка llm рядом с программой.
Движок вызывается прямо из llama.dll: guard.py запрещает запускать программы, и ослаблять его не нужно.
Структуры ниже сверены с llama.h сборки b13808. При обновлении движка сверить их заново."""
import ctypes as C, os, pathlib

DIR = pathlib.Path(__file__).resolve().parent.parent / 'llm'
ENGINE = DIR / 'engine'
CTX = 8192
BUILD = 'b13808'  # сборка, под которую написаны структуры ниже
i32, u32, f32, P, B, Z = C.c_int32, C.c_uint32, C.c_float, C.c_void_p, C.c_bool, C.c_size_t

QWEN = '<|im_start|>user\n{}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'  # пустой think: отвечать сразу, без рассуждений
CHAT = {'gemma-4-e2b': '<|turn>user\n{}<turn|>\n<|turn>model\n', 'qwen3.5-4b': QWEN, 'minicpm5-2b': QWEN}  # первая стоит по умолчанию


# что умеет скачать сама программа: файл, байт, SHA-256, адрес. Ревизия в адресе закреплена: файл под ней не изменится
SRC = {'gemma-4-e2b': ('gemma-4-E2B-it-Q4_K_M.gguf', 3106738272, '740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8',
                       '/unsloth/gemma-4-E2B-it-GGUF/resolve/0314792d7f1f7e229411f620751375812bb9faf2/'),
       'qwen3.5-4b': ('Qwen3.5-4B-Q4_K_M.gguf', 2740937888, '00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4',
                      '/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/')}


def broken(name):
    """Файл на месте, но размер не тот: недокачан или скопирован не до конца."""
    f = DIR / name / SRC[name][0] if name in SRC else None
    return bool(f and f.is_file() and f.stat().st_size != SRC[name][1])


def _file(name): return next((f for f in sorted((DIR / name).glob('*.gguf')) if not (broken(name) and f.name == SRC[name][0])), None)
def _have(names): return [n for n in names if _file(n)] if (ENGINE / 'llama.dll').is_file() else []


WRITERS, CHECKERS = [], []
def refresh(): WRITERS[:] = _have(CHAT); CHECKERS[:] = _have(['qwen3.5-4b'])  # проверять может и та модель, что пишет
refresh()


class LlmError(Exception): pass


class _MP(C.Structure): _fields_ = [('devices', P), ('overrides', P), ('n_gpu_layers', i32), ('split_mode', i32), ('load_mode', i32), ('lazy_mode', i32),
    ('main_gpu', i32), ('tensor_split', P), ('progress', P), ('progress_data', P), ('kv_overrides', P),
    *((k, B) for k in ('vocab_only', 'check_tensors', 'use_extra_bufts', 'no_host', 'no_alloc', 'load_mtp'))]
class _CP(C.Structure): _fields_ = [*((k, u32) for k in ('n_ctx', 'n_batch', 'n_ubatch', 'n_seq_max', 'n_rs_seq', 'n_outputs_max', 'n_outputs_max_per_seq')),
    ('n_threads', i32), ('n_threads_batch', i32), *((k, i32) for k in ('ctx_type', 'rope', 'pooling', 'attention', 'flash_attn')),
    *((k, f32) for k in ('rope_base', 'rope_scale', 'yarn_ext', 'yarn_attn', 'yarn_fast', 'yarn_slow')), ('yarn_ctx', u32), ('cb_eval', P), ('cb_eval_data', P),
    ('type_k', i32), ('type_v', i32), ('type_act', i32), ('moe_cache', Z), ('moe_share', f32), ('moe_host', Z), ('kv_dir', P), ('abort', P), ('abort_data', P),
    *((k, B) for k in ('embeddings', 'offload_kqv', 'no_perf', 'op_offload', 'swa_full', 'kv_unified')), ('samplers', P), ('n_samplers', Z), ('ctx_other', P)]
class _Batch(C.Structure): _fields_ = [('n', i32), ('token', P), ('embd', P), ('pos', P), ('n_seq', P), ('seq', P), ('logits', P)]
class _Chain(C.Structure): _fields_ = [('no_perf', B)]


_API = dict(llama_model_default_params=(_MP,), llama_context_default_params=(_CP,), llama_model_load_from_file=(P, C.c_char_p, _MP), llama_model_free=(None, P),
    llama_init_from_model=(P, P, _CP), llama_free=(None, P), llama_model_get_vocab=(P, P), llama_get_memory=(P, P), llama_memory_clear=(None, P, B),
    llama_memory_seq_rm=(B, P, i32, i32, i32), llama_tokenize=(i32, P, C.c_char_p, i32, P, i32, B, B), llama_token_to_piece=(i32, P, i32, C.c_char_p, i32, i32, B),
    llama_batch_get_one=(_Batch, P, i32), llama_decode=(i32, P, _Batch), llama_get_logits_ith=(C.POINTER(f32), P, i32), llama_vocab_is_eog=(B, P, i32),
    llama_sampler_chain_init=(P, _Chain), llama_sampler_chain_add=(None, P, P), llama_sampler_init_greedy=(P,), llama_sampler_init_grammar=(P, P, C.c_char_p, C.c_char_p),
    llama_sampler_sample=(i32, P, P, i32), llama_sampler_free=(None, P))
_lib = None
_LOG = C.CFUNCTYPE(None, C.c_int, C.c_char_p, P)
_quiet = _LOG(lambda *a: None)


def _engine():
    global _lib
    if _lib: return _lib
    os.add_dll_directory(str(ENGINE))
    C.CDLL(str(ENGINE / 'ggml-base.dll'))
    g, L = C.CDLL(str(ENGINE / 'ggml.dll')), C.CDLL(str(ENGINE / 'llama.dll'))
    L.llama_log_set.argtypes = [_LOG, P]; L.llama_log_set(_quiet, None)
    g.ggml_backend_load_all_from_path.argtypes = [C.c_char_p]
    g.ggml_backend_load_all_from_path(str(ENGINE).encode())  # сам выбирает вариант под этот процессор
    for k, (r, *a) in _API.items(): f = getattr(L, k); f.restype, f.argtypes = r, a
    _lib = L
    return L


def _free_ram():
    class S(C.Structure): _fields_ = [('len', u32), ('load', u32), *((k, C.c_uint64) for k in 'total avail a b c d e'.split())]
    s = S(); s.len = C.sizeof(s); C.windll.kernel32.GlobalMemoryStatusEx(C.byref(s))
    return s.avail


class Model:
    """Модель в памяти. Использовать через with: после работы память освобождается."""
    def __init__(self, name, threads, stop=lambda: False):
        self.stop, self.past, self.ctx, self.model = stop, [], None, None
        self.tpl, path = CHAT[name], _file(name)
        if not path: raise LlmError('llm_gone')
        if _free_ram() < path.stat().st_size + 2 ** 29: raise LlmError('llm_ram')
        L = self.L = _engine()
        self.model = L.llama_model_load_from_file(str(path).encode(), L.llama_model_default_params())
        if not self.model: raise LlmError('llm_load')
        p = L.llama_context_default_params()
        p.n_ctx, p.n_threads, p.n_threads_batch = CTX, threads, threads
        p.n_batch = p.n_ubatch = 512
        self.ctx = L.llama_init_from_model(self.model, p)
        if not self.ctx: self.close(); raise LlmError('llm_load')
        self.vocab, self.mem, self.step = L.llama_model_get_vocab(self.model), L.llama_get_memory(self.ctx), p.n_batch

    def __enter__(self): return self
    def __exit__(self, *a): self.close()

    def close(self):
        if self.ctx: self.L.llama_free(self.ctx)
        if self.model: self.L.llama_model_free(self.model)
        self.ctx = self.model = None

    def tokens(self, text, first=False):
        b = text.encode(); a = (i32 * (len(b) + 8))()
        return list(a[:self.L.llama_tokenize(self.vocab, b, len(b), a, len(a), first, True)])

    def _read(self, text, progress=lambda x: None):
        """Читает запрос. Начало, общее с прошлым запросом, второй раз не считается."""
        t, n = self.tokens(self.tpl.format(text), True), 0
        if len(t) > CTX - 1024: raise LlmError('llm_long')
        while n < min(len(t) - 1, len(self.past)) and t[n] == self.past[n]: n += 1
        if not n or not self.L.llama_memory_seq_rm(self.mem, 0, n, -1): self.L.llama_memory_clear(self.mem, True); n = 0
        self.past = t[:n]
        for i in range(n, len(t), self.step):
            self._feed(t[i:i + self.step]); progress((i + self.step - n) / max(1, len(t) - n))

    def _feed(self, t):
        if self.stop(): raise LlmError('stopped')
        a = (i32 * len(t))(*t)  # держим ссылку: в пакете лежит только адрес, без неё память освободится раньше времени
        if self.L.llama_decode(self.ctx, self.L.llama_batch_get_one(a, len(t))): raise LlmError('llm_load')
        self.past += t

    def write(self, text, limit, grammar=None, progress=lambda x: None):
        """Ответ модели текстом. grammar - правила GBNF: по-другому модель ответить не сможет."""
        L = self.L; self._read(text, lambda x: progress(min(1, x) * .5))
        s, out = L.llama_sampler_chain_init(_Chain(True)), b''
        try:
            if grammar:
                g = L.llama_sampler_init_grammar(self.vocab, grammar.encode(), b'root')
                if not g: raise LlmError('llm_load')
                L.llama_sampler_chain_add(s, g)
            L.llama_sampler_chain_add(s, L.llama_sampler_init_greedy())
            z = C.create_string_buffer(256)
            for k in range(limit):
                t = L.llama_sampler_sample(s, self.ctx, -1)
                if L.llama_vocab_is_eog(self.vocab, t): break
                n = L.llama_token_to_piece(self.vocab, t, z, 256, 0, False); out += z.raw[:max(0, n)]
                self._feed([t]); progress(.5 + .5 * k / limit)
        finally: L.llama_sampler_free(s)
        return out.decode('utf8', 'ignore').strip()

    def choose(self, text, question, options):
        """Вероятности вариантов ответа, без генерации текста. Спрашиваем столько раз, сколько вариантов, меняя порядок ответов:
        модель склонна к первой или последней букве. На 25 утверждениях Qwen так ответила верно 23 раза вместо 18."""
        n = len(options); r = [self._ask(text, question, options[k:] + options[:k]) for k in range(n)]
        return [sum(r[k][(j - k) % n] for k in range(n)) / n for j in range(n)]

    def _ask(self, text, question, options):
        import math
        abc = 'ABCDEFGH'[:len(options)]; opts = '\n'.join(f'{a}: {o}' for a, o in zip(abc, options))
        self._read(f'{text}\n\n{question}\n{opts}\n\nAnswer with one letter only.')
        v = self.L.llama_get_logits_ith(self.ctx, -1); x = [v[self.tokens(a)[0]] for a in abc]
        e = [math.exp(a - max(x)) for a in x]
        return [a / sum(e) for a in e]
