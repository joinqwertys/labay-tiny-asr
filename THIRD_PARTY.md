# Third-party components

The program's own code is under Apache-2.0, see `LICENSE`. The release zip also contains the components below. Because it includes TinyASR and FFmpeg built with x264 and x265, the zip as a whole is distributed under GPL-3.0-or-later.

| Component | Where in the release | Licence | Source |
|---|---|---|---|
| TinyASR code | `app/tinyasr.dll`, `src` | GPL-3.0-or-later | `src`, https://github.com/dkaraush/tinyasr |
| TinyASR, tinylid, tinypar models | `models` | GPL-3.0 | https://huggingface.co/TelegramMessenger/TinyASR |
| Silero VAD | `models/silero_vad.onnx` | MIT | https://github.com/snakers4/silero-vad |
| pyannote segmentation 3.0 | `diar/seg` | MIT | https://huggingface.co/pyannote/segmentation-3.0 |
| ERes2Net (3D-Speaker) | `diar/eres2net.onnx` | Apache-2.0 | https://github.com/modelscope/3D-Speaker |
| VoxLock | `diar/voxlock`, licence and notice inside | Apache-2.0 | https://github.com/arbazsiddiqui/voxlock |
| sherpa-onnx | `python/Lib/site-packages/sherpa_onnx` | Apache-2.0 | https://github.com/k2-fsa/sherpa-onnx |
| ONNX Runtime | inside sherpa-onnx | MIT | https://github.com/microsoft/onnxruntime |
| PyAV | `python/Lib/site-packages/av` | BSD-3-Clause | https://github.com/PyAV-Org/PyAV |
| FFmpeg, x264, x265 and other codecs | `python/Lib/site-packages/av.libs` | LGPL, GPL and others | https://github.com/PyAV-Org/pyav-ffmpeg |
| SoundCard | `python/Lib/site-packages/soundcard` | BSD-3-Clause | https://github.com/bastibe/SoundCard |
| Python | `python` | PSF License, `python/LICENSE.txt` | https://github.com/python/cpython |

Smaller Python packages (FastAPI, Uvicorn, Starlette, NumPy, Pydantic and others) keep their licence files in their `*.dist-info` folders under `python/Lib/site-packages`.
