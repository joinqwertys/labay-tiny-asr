# Third-party components

The program's own code is under Apache-2.0, see `LICENSE`. The release zip also contains the components below. Because it includes TinyASR and FFmpeg built with x264 and x265, the zip as a whole is distributed under GPL-3.0-or-later.

| Component | Where in the release | Licence | Source |
|---|---|---|---|
| TinyASR code | `app/tinyasr.dll`, `src` | GPL-3.0-or-later | `src`, https://github.com/dkaraush/tinyasr |
| TinyASR, tinylid, tinypar models | `models` | GPL-3.0 | https://huggingface.co/TelegramMessenger/TinyASR |
| Silero VAD | `models/silero_vad.onnx` | MIT | https://github.com/snakers4/silero-vad |
| pyannote segmentation 3.0 | `diar/seg` | MIT | https://huggingface.co/pyannote/segmentation-3.0 |
| ERes2Net (3D-Speaker) | `diar/eres2net.onnx` | Apache-2.0 | https://github.com/modelscope/3D-Speaker |
| CAM++ (3D-Speaker) | `diar/campplus.onnx` | Apache-2.0 | https://github.com/modelscope/3D-Speaker |
| ResNet34 (WeSpeaker, trained on VoxCeleb) | `diar/resnet34.onnx` | CC-BY-4.0 | https://github.com/wenet-e2e/wespeaker |
| Parakeet TDT 0.6B v3 by NVIDIA, int8 | `models/parakeet-v3`, licence inside | CC-BY-4.0 | https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3, converted by https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8 |
| VoxLock | `diar/voxlock`, licence and notice inside | Apache-2.0 | https://github.com/arbazsiddiqui/voxlock |
| TIGER-speech (Tsinghua University) | `diar/overlap/tiger.onnx`, licence inside | Apache-2.0 | https://huggingface.co/JusperLee/TIGER-speech, converted by https://huggingface.co/zune218/tiger-speech-onnx |
| MossFormer2_SS_16K (Alibaba, ClearerVoice-Studio) | `diar/overlap/mossformer2.onnx`, licence inside | Apache-2.0 | https://huggingface.co/alibabasglab/MossFormer2_SS_16K, converted by https://huggingface.co/mhavo/mossformer2-ss-16k-onnx |
| Qwen3.5-4B, Q4_K_M | not in the zip, downloaded by the program into `llm/qwen3.5-4b` | Apache-2.0 | https://huggingface.co/Qwen/Qwen3.5-4B, converted by https://huggingface.co/unsloth/Qwen3.5-4B-GGUF |
| Gemma 4 E2B, Q4_K_M | not in the zip, downloaded by the program into `llm/gemma-4-e2b` | Apache-2.0 | https://huggingface.co/google/gemma-4-E2B-it, converted by https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF |
| llama.cpp b13808, processor build | `llm/engine` | MIT | https://github.com/ggml-org/llama.cpp |
| LLVM OpenMP (libomp) | `llm/engine/libomp.dll`, licence inside | Apache-2.0 with LLVM exceptions | https://github.com/llvm/llvm-project |
| sherpa-onnx | `python/Lib/site-packages/sherpa_onnx` | Apache-2.0 | https://github.com/k2-fsa/sherpa-onnx |
| ONNX Runtime | inside sherpa-onnx | MIT | https://github.com/microsoft/onnxruntime |
| PyAV | `python/Lib/site-packages/av` | BSD-3-Clause | https://github.com/PyAV-Org/PyAV |
| FFmpeg, x264, x265 and other codecs | `python/Lib/site-packages/av.libs` | LGPL, GPL and others | https://github.com/PyAV-Org/pyav-ffmpeg |
| SoundCard | `python/Lib/site-packages/soundcard` | BSD-3-Clause | https://github.com/bastibe/SoundCard |
| Lucide icons, partly from Feather | inside `app/index.html` | ISC, Feather icons MIT | https://github.com/lucide-icons/lucide |
| Python | `python` | PSF License, `python/LICENSE.txt` | https://github.com/python/cpython |

Smaller Python packages (FastAPI, Uvicorn, Starlette, NumPy, Pydantic and others) keep their licence files in their `*.dist-info` folders under `python/Lib/site-packages`.
