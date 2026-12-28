# Labay Tiny ASR 1.0

Turns recordings and calls into text on your own Windows computer and marks who said what. Free and open source, with no cloud, no account and no graphics card.

Author: [Ihor Baibuzenko](https://www.linkedin.com/in/ihor-baibuzenko-b5956712a/)

![A finished transcript with named speakers](docs/transcript.jpg)

**Contents:** [Why I made it](#why-i-made-it) · [Download and run](#download-and-run) · [What it does](#what-it-does) · [How it works](#how-it-works) · [Models](#models) · [Network lock](#network-lock) · [Your responsibility](#your-responsibility) · [Speed and accuracy](#speed-and-accuracy) · [Working on the code](#working-on-the-code) · [Licence](#licence)

## Why I made it

There is good software for turning speech into text, but what I came across was paid and worked in the cloud. That means sending recordings of work conversations to someone else's server. I had not found a ready-made program that did what I needed on my own computer.

Then Telegram released TinyASR, a small open speech recognition model that runs on an ordinary processor. I decided to try it, and it works very well for me.

A model alone is not a tool you can use every day, so I added what I was missing for work:

- recording both sides of a call;
- separating speakers and giving them names;
- an archive with search, titles and comments;
- a dictionary for names, companies and repeated mistakes;
- a folder that runs without installation;
- a lock that keeps the program off the network.

This is an unofficial project. It is not made or endorsed by Telegram or the TinyASR author.

## Download and run

1. Download `Labay-Tiny-ASR-1.0-windows-x64.zip` from [Releases](../../releases). It includes English, Russian and Ukrainian.
2. Right-click the zip, open Properties, tick **Unblock** if it is there, and extract the whole folder.
3. Open `start.vbs`. A terminal window with the status opens, then the page in your browser.

Nothing is installed: Python and the models are inside the folder. You need 64-bit Windows 10 or 11 and Chrome or Edge. The program is not code-signed, so Windows may show a warning.

For the other languages, download `Labay-Tiny-ASR-1.0-more-languages.zip` as well and extract it into the program folder. Together they cover 75 languages.

To stop the program, press Ctrl+C twice in the terminal window, or click “Shut down” on the page. It also stops by itself after 30 minutes of doing nothing.

## What it does

- Reads m4a (iPhone Voice Memos), mp3, wav, ogg, flac, mp4 and most other audio and video formats.
- Records the microphone, or the microphone and computer sound together for calls.
- Separates speakers. You type a name once and it appears everywhere.
- Plays the sound from any word you click.
- Uses your key terms, replaces repeated mistakes and can mask profanity.
- Keeps an archive with audio, titles, comments and search.
- Exports plain text and .srt subtitles.
- Finishes an interrupted recording at the next start.
- Has an English, Ukrainian and Russian interface.

It does not write summaries, translate, recognise a person by voice in a new recording, or show text live while you speak.

![The start page](docs/start.jpg)

## How it works

The program is a small web server on your computer and a page in your browser. The page talks only to that server at `127.0.0.1`.

1. **Sound.** PyAV (FFmpeg) converts the file to 16 kHz mono. For a call, the browser records the microphone while the server records what Windows is playing. The two are levelled and mixed into one track.
2. **Language.** If you did not choose the language, tinylid listens to the beginning and picks one.
3. **Words.** Silero VAD finds the speech, and TinyASR turns it into text with punctuation and a time for every word. Your key terms are passed to the model as hints.
4. **Voices.** At the same time, pyannote finds where the speaker changes, and ERes2Net compares the voices and groups similar ones.
5. **Putting it together.** Each word goes to the voice that was speaking at that moment. tinypar splits long text into paragraphs.
6. **Archive.** The text goes into a SQLite database and the audio is saved as compressed Opus, both in the program folder.

Names, auto-replace and the profanity mask are applied on the page. The archive keeps the original text.

## Models

All of them run on the processor and are included in the download.

| Model | What it does | Size |
|---|---|---|
| [TinyASR](https://huggingface.co/TelegramMessenger/TinyASR) | Speech to text, punctuation, word times | 38 MB for English, Russian and Ukrainian |
| tinylid (part of TinyASR) | Detects the language | 4 MB |
| tinypar (part of TinyASR) | Splits text into paragraphs | 1 MB |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Finds speech, skips silence and noise | 2 MB |
| [pyannote segmentation 3.0](https://huggingface.co/pyannote/segmentation-3.0) | Finds where one speaker stops and another starts | 6 MB |
| [ERes2Net, 3D-Speaker](https://github.com/modelscope/3D-Speaker) | Works out which parts belong to the same voice | 40 MB |

TinyASR runs through `tinyasr.dll`, built from the source in `src`. The two voice models run through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx).

## Network lock

The program has no reason to go online: the models are in the folder, and there is no account, update check or online service. The lock is there in case some component tries anyway.

### What is closed

| Layer | How it works |
|---|---|
| Python code | `app/guard.py` loads before everything else. It installs a Python audit hook, which cannot be removed while the program runs. The hook refuses connections and name lookups for anything except this computer, listening on other addresses, and starting other programs. Windows `asyncio` connections bypass the hook, so they are checked separately. |
| Server | It listens only on `127.0.0.1`. It answers 403 to requests with a foreign `Host` or `Origin`, and to cross-site requests. |
| Page | A strict Content Security Policy lets the page load from and send to this server only. |
| Audio decoder | FFmpeg is allowed to open only local files, so a playlist disguised as audio cannot make it fetch a link. |
| Telemetry settings | OpenTelemetry and FastAPI environment variables are cleared at start, so they cannot turn on sending statistics. |
| Folder | A warning appears if the program is in a known cloud folder, such as OneDrive or Dropbox, or on a network drive. |
| Windows Firewall, optional | `block-internet.cmd` adds rules that block this copy of Python in both directions. It needs administrator rights. |

### How it was checked

- **Seven ways out of Python:** an HTTPS request, a direct connection to an IP address, a DNS lookup, a UDP packet, listening on all addresses, starting `curl`, and an `asyncio` connection. The first run found that `asyncio` got through. It was closed, and in the repeat run all seven were blocked.
- **The page:** `fetch` to an outside site and to another local port, `sendBeacon` and an outside image. The browser blocked all four.
- **The server:** requests with a foreign `Origin`, a foreign `Host` and a cross-site mark. All three got 403.
- **The decoder:** two playlist files with links to a test server. The test server received no requests.
- **Connections during work:** the program's connections were listed about three times a second while it transcribed a 46-second file. All of them were to `127.0.0.1`.

You can check it yourself: turn off the internet and transcribe a file. Everything works the same.

### What it does not guarantee

- **Built-in native libraries.** The Python lock does not control compiled code such as FFmpeg or ONNX Runtime. Only the firewall rules cover it.
- **The firewall script has not been tested yet.** Check that it reports success. The rules must be added again after the folder is moved.
- **Windows diagnostics.** ONNX Runtime can pass technical events to Windows. No sign was found that they contain audio or text, but this was not studied in depth.
- **The checks were limited.** They were done by the project itself on one computer, without recording network traffic and without an independent audit.
- **Everything outside the program.** Someone with access to the computer, malware, backup tools, browser extensions and clipboard sync can still reach your recordings or text. Recordings are ordinary files without a password, so use disk encryption such as BitLocker.

## Your responsibility

**You are responsible for how you use this program, including the personal data of other people.** Before recording, you must ask every participant for permission to record the conversation and to store and transcribe the recording, as the applicable law requires. The program does not do this for you.

The program is provided “as is”, without warranty. To the fullest extent permitted by applicable law, the authors are not liable for any claims, losses, fines or damages arising from its use. Read the full [disclaimer](DISCLAIMER.md) before using the program.

## Speed and accuracy

- On a Ryzen 7 9700X, an 11-minute recording with speaker separation took about 46 seconds. Slower computers take longer.
- On 14 short Russian test clips, about 9% of words had errors. This is a small check, not a benchmark. The [TinyASR benchmark](https://dkaraush.github.io/tinyasr/benchmark.html) has proper numbers.
- Overlapping speech and distant microphones give more errors.
- Each recording uses one language. Phrases in another language come out badly.
- Windows on ARM has not been tested.

## Working on the code

The repository holds the source. The `python`, `models` and `diar` folders are too large for Git, so take them from the release:

1. Clone the repository.
2. Copy `python`, `models` and `diar` from the extracted release into it.
3. Open `start.vbs`.

| Path | What is there |
|---|---|
| `app/server.py` | Local web server, recording, job queue |
| `app/engine.py` | Decoding, speech recognition, speaker separation |
| `app/syscap.py` | Recording of computer sound |
| `app/archive.py` | Archive and search |
| `app/guard.py` | Network lock |
| `app/console.py` | Terminal window |
| `app/index.html`, `app/text.js`, `app/i18n.js` | The page and its translations |
| `src` | TinyASR source code, used to build `app/tinyasr.dll` |
| `tools/make_release.py` | Builds the release zips |

To rebuild `tinyasr.dll`, install Rust and run this in `src`:

```
cargo rustc --release --features c-api --lib --crate-type cdylib
```

## Licence

Copyright 2026 Ihor Baibuzenko. The program's own code is under the [Apache License 2.0](LICENSE).

TinyASR, in `src`, `app/tinyasr.dll` and `models`, is under [GPL-3.0-or-later](src/LICENSE). The release as a whole is therefore distributed under GPL-3.0-or-later. Other components are listed in [THIRD_PARTY.md](THIRD_PARTY.md).
