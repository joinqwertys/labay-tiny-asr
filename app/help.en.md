# Labay Tiny ASR: audio transcription

The program turns audio and video into text and marks who was speaking. Everything runs on this computer, and files are never sent anywhere.

Version 1.0. Author: [Ihor Baibuzenko](https://www.linkedin.com/in/ihor-baibuzenko-b5956712a/)

## Getting started

### What it can do

- **Turn audio and video into text:** m4a from iPhone Voice Memos, mp3, wav, ogg, flac, mp4 and most other formats.
- **Record by itself:** from the microphone, or the microphone and computer sound together for calls.
- **Understand 75 languages:** it detects the language, or you choose it.
- **Tell speakers apart:** it finds how many voices there are, or uses the number you set.
- **Put in names:** type a name once and it replaces “Speaker 1” everywhere.
- **Format the text:** punctuation, capital letters, paragraphs and the time of each part.
- **Follow the sound:** click a word to hear it. The word being played is highlighted.
- **Learn your words:** key terms help with names, companies and jargon.
- **Correct the text:** auto-replace fixes repeated mistakes, and the mask hides profanity.
- **Search:** inside one recording and across the whole archive.
- **Keep everything:** an archive with audio, titles and comments.
- **Export:** copy the text, or download .txt or .srt subtitles.

What it cannot do: write summaries, translate, recognise a person by voice in a new recording, or show text live while you speak.

### How to use it

- Open `start.vbs` in the program folder. The page opens in your browser by itself.
- Drag a file onto the page or click “Record from microphone”.
- If you know how many people are speaking, choose the number first: voices are separated more reliably.
- When the text is ready, type names under “Who was speaking”. The ▶ button plays that voice. Names appear in the text, in copies and in files.
- If one person was split into two, give both the same name.
- Click a word to listen from that point.
- Copy the text or download it as .txt or .srt subtitles.
- Change the interface language with the EN, UA and RU buttons at the top.

### Starting and stopping

- Open `start.vbs`. A terminal window with the program's status opens, then the page `http://127.0.0.1:7878` in your browser. Other computers cannot reach it.
- **The terminal window** shows what is happening now: waiting, recording or transcribing, and what has been saved. It shows file names, but never the text of transcripts. Its language follows the page.
- **To stop the program,** press Ctrl+C twice in that window, close the window, or click “Shut down” on the page. After the first Ctrl+C you have 5 seconds for the second one.
- **If you stop it during a recording,** the sound saved so far is kept. At the next start the program finishes it and puts it in the archive. The last few seconds may be lost.
- An uploaded file that was not finished has to be added again.
- If it is already running, the page simply opens. There is never a second copy.
- It does not start with Windows.
- It shuts down by itself after 30 minutes of doing nothing. Transcribing, recording, playback and clicks on the page restart the countdown.
- The model loads with the first file, usually in under a second, and stays in memory until shutdown.

## Recordings and archive

### Recording meetings and calls

- The browser asks for microphone access the first time. Allow it.
- For Zoom, Teams, Telegram and other calls, tick “Also record computer sound”. The program then records you from the microphone and the others from what the computer plays.
- It records all computer sound, including notifications and music.
- Use headphones on calls. With speakers, the microphone hears the other side a second time.
- Sound is saved to disk every few seconds. If you close the tab, the program finishes the recording a minute or two later and puts it in the archive.
- Before recording, get permission from everyone taking part. See “Responsibility”.

### Archive

- Every finished transcript is saved automatically, together with its audio.
- You can change the title, comment and names at any time. Changes save themselves.
- Search looks in titles, comments, names and text. Part of a word is enough.
- Auto-replace and the profanity mask only change what you see and copy. The archive keeps the original text.
- “Delete” removes the text and the audio for good.
- The archive is in the `archive` folder, microphone recordings are in `recordings`. To make a backup, copy both.

### Dictionary

- **Key terms:** names, companies and jargon. The model takes them into account, so add them before transcribing. Not everything gets fixed.
- **Auto-replace:** what to change and what to change it to. It matches whole words. An empty “To” removes the word.
- **Add as a list:** key terms separated by commas or new lines, replacements one per line as `akme = Acme`.
- **Profanity mask:** keeps the first letter and adds asterisks. It works from a list of word roots, mainly Russian, and can miss some words.
- The dictionary is stored in this browser.

## Privacy

### How the program protects recordings

- **The program has no reason to go online.** Models are inside the folder. There is no account, no update check and no online service.
- **Network lock.** At start the program forbids its Python code to connect anywhere except this computer, and to start other programs. If something tries, it gets an error.
- **Locked page.** The browser is told not to let the page send or load anything outside the program. Other sites cannot read your recordings through it.
- **Own temporary files.** Uploaded files are processed in `archive\tmp` and deleted right after.
- **Folder warning.** If the folder is in OneDrive, Dropbox or a similar cloud, or on a network drive, a warning appears at the top of the page. Not every cloud service can be recognised.
- **Windows Firewall, optional.** Open `block-internet.cmd` once and agree to the administrator request. Windows itself will then block the network for this copy of the program. Run it again after moving the folder. `block-internet.cmd off` removes the rules.

### What it cannot protect from

- **Someone with access to the computer.** Recordings and texts are ordinary files without a password. Lock the screen and turn on BitLocker disk encryption.
- **Other programs.** Backup tools, viruses and browser extensions with access to all sites can read what you can read. A separate browser profile without extensions is safer.
- **Copied text.** Once pasted into a chat, an email or an online service, it is outside the program. Windows clipboard sync can also send it to your other devices.
- **Windows diagnostics.** The voice separation library can give Windows technical events about its own work. We found no sign that they contain sound or text.

### How to check it yourself

Turn off the internet and transcribe a file: everything works the same.

## How it works

### From sound to text

- **1. Sound.** The file is converted to one common format. For a call, the microphone and computer sound are levelled and mixed into one track.
- **2. Language.** If you did not choose it, a small model listens to the beginning and picks one.
- **3. Words.** TinyASR turns speech into text and notes the time of every word. It takes your key terms into account.
- **4. Voices.** At the same time, other models find where the speaker changes and group similar voices.
- **5. Putting it together.** Each word goes to the voice that was speaking at that moment. This gives “Speaker 1”, “Speaker 2” and so on.
- **6. Archive.** The text and compressed audio are saved on this computer.

Auto-replace, names and the profanity mask are applied on the page, on top of the saved text.

### Models and what they are for

| Model | What it does | Size |
|---|---|---|
| TinyASR | Turns speech into text, adds punctuation and word times. One pack per group of languages | 38 MB for English, Russian and Ukrainian |
| tinylid | Detects which language is spoken | 4 MB |
| Silero VAD | Finds speech and skips silence and noise | 2 MB |
| tinypar | Splits long text into paragraphs | 1 MB |
| pyannote segmentation 3.0 | Finds where one speaker stops and another starts | 6 MB |
| ERes2Net (3D-Speaker) | Compares voices and works out which parts belong to one person | 40 MB |

- [TinyASR](https://huggingface.co/TelegramMessenger/TinyASR) is an open model from Telegram. Code author: [dkaraush](https://github.com/dkaraush/tinyasr). tinylid and tinypar come with it.
- TinyASR does not separate speakers, so the last two models were added for that. sherpa-onnx runs them.
- All models run on the processor, without a graphics card or internet.

### Speed and quality

- On an 8-core Ryzen 7 9700X, an hour with voice separation should take about 4–5 minutes, estimated from an 11-minute recording. Office computers will be slower.
- “One, do not separate” is several times faster.
- In a small test on Russian speech about 9% of words had errors, mostly rare words and names.
- Expect more errors when people talk over each other or sit far from the microphone.
- Each recording uses one language. Phrases in another language come out badly.

## Setup and licences

### Moving it to another computer

- Copy the whole folder and open `start.vbs`. Nothing needs installing: Python and the models are inside.
- You need 64-bit Windows 10 or 11 and a browser: Chrome or Edge. No graphics card and no internet are needed.
- Before giving the folder to someone else, delete `archive` and `recordings` from the copy, or they will get your meetings.
- To save space, you can delete language packs you do not need from `models`. Keep `silero_vad.onnx`, `tinylid.bin`, `tinypar.tpar` and the packs for your languages. `en-ru-uk.tzf` is English, Russian and Ukrainian.

### If something goes wrong

- Details are in `app\server.log`.
- If the page hangs, close the terminal window and open `start.vbs` again.
- To remove the program, stop it and delete the folder. The archive is inside it.

### Licences

The program and models are free and open. You can use them for any purpose, including at work.

- **This program's own code:** Apache License 2.0, see `LICENSE`.
- **TinyASR, code and models:** GPL-3.0 or later, see `src\LICENSE`. Trained mainly on YODAS v3 (CC BY 3.0).
- **If you pass the whole program on,** GPL-3.0 applies: include the source code and keep the licence. Personal use and your transcripts are not affected.
- **Voice models:** pyannote segmentation 3.0 is MIT, ERes2Net (3D-Speaker) is Apache 2.0.
- **Silero VAD:** MIT. **sherpa-onnx:** Apache 2.0. **SoundCard:** BSD. **Python:** PSF License.
- **PyAV:** BSD. It contains FFmpeg under LGPL-3.0, built with the x264 codec under GPL.
- **FastAPI, Uvicorn, NumPy, python-multipart:** MIT, BSD and Apache.

## Responsibility

### Your responsibility and disclaimer

**You are responsible for how you use this program.** By using it, you accept what is written here.

- **Consent to record.** Before recording, ask every participant for permission to record the conversation, store the recording and transcribe it, as the applicable law requires. The rules depend on the country, and in some places recording without consent is an offence. The program does not ask for consent and does not notify anyone.
- **Personal data of other people.** Voices, names and the content of conversations can be personal data. You, or the organisation you act for, decide why and how they are processed. You are responsible for the legal basis, informing people, storage periods, security, access, deletion and answering their requests.
- **Files from elsewhere.** Transcribe only recordings that you have the right to use. This also covers copyright, trade secrets and professional secrecy.
- **Rules at work.** If you use the program at work, follow your employer's rules and the law on monitoring employees.
- **Mistakes in the text.** Words, names, times and speakers can be wrong. Check the text against the recording before relying on it. Do not use an unchecked transcript as evidence or for medical, legal, financial or personnel decisions.
- **Security.** The protective measures reduce the risk of a leak but do not guarantee that none will happen. You are responsible for protecting the computer, making backups and controlling access.

**No warranty.** The program is provided “as is”, without warranties of any kind, express or implied, including fitness for a particular purpose, accuracy, uninterrupted operation and non-infringement.

**No liability.** To the fullest extent permitted by applicable law, the authors and contributors are not liable for any claims, losses, fines or damages arising from the program or its use. This includes unlawful recording, processing of personal data, leaks, lost recordings and mistakes in transcripts.

The authors do not receive your recordings or transcripts, have no access to them and do not process them for you. Nothing here is legal advice. If you are unsure, ask a lawyer in your country. This notice does not change the terms of the open-source licences and does not limit liability that the law does not allow to be limited.
