# Labay Tiny ASR: audio transcription

The program turns audio and video into text and marks who was speaking. Everything runs on this computer, and files are never sent anywhere.

Version 1.2. Author: [Ihor Baibuzenko](https://www.linkedin.com/in/ihor-baibuzenko-b5956712a/)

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
- **Draft meeting minutes:** finds likely agreements and questions for you to check and copy.
- **Export:** copy the text, or download .txt or .srt subtitles.

What it cannot do: write summaries, translate, recognise a person by voice in a new recording, or show text live while you speak.

### How to use it

- Open `start.vbs` in the program folder. The page opens in your browser by itself.
- Click “A meeting in the room” or “A call” and recording starts at once. Or drag a finished file onto the page.
- The recording is saved to the archive and its page opens. Give it a name. You can go on right away or come back to it later.
- Choose the recording language and the number of speakers, then press “Transcribe”. If you do not know, tick automatic detection under that setting. That adds load and makes mistakes more likely.
- If two languages are spoken, choose the second one too.
- The speech model is chosen further down. The program recommends Parakeet for Russian, Ukrainian and English, and TinyASR for other languages. The choice is remembered for each language.
- You can leave the page while it works. The finished text appears on the page of the same recording.
- In the archive, the line under the title shows which models made the transcript. Older recordings do not have this note.
- When the text is ready, type names under “Who was speaking”. The ▶ button plays that voice. Names appear in the text, in copies and in files.
- Enter the names of people who speak often once, in Settings under “People”. Then click a name box and choose from the list.
- If one person was split into two, give both the same name.
- If a line went to the wrong person, click the person icon next to it and choose the right one or “New person”.
- If one line holds words of two people, select the other person's words with the mouse and choose who said them. The line is cut there. “Undo” next to the search box takes back the last changes until you leave the page of the recording.
- “Spoke at the same time” under a line marks places worth checking. Click the time to listen.
- Click a word to listen from that point.
- Copy the text or download it as .txt or .srt subtitles.
- Change the interface language with the EN, UA and RU buttons at the top.
- Switch between the light and dark theme with the moon or sun button at the top of the page. Until you press it, the theme follows the system.
- Smooth transitions can be turned off in Settings, under “Animation”. “Smooth” works even if animation is off in Windows, “As in Windows” follows the system.
- Versions of models and libraries are shown in Settings. They are read from the program's own files. “Not stated” means the model file has no version number, so the start of the file's checksum is shown instead.
- The version history and the links to the author and the project are in Settings, on the “About” tab.

### Starting and stopping

- Open `start.vbs`. A terminal window with the program's status opens, then the page `http://127.0.0.1:7878` in your browser. Other computers cannot reach it.
- **The terminal window** shows what is happening now: waiting, recording or transcribing, and what has been saved. It shows file names, but never the text of transcripts. Its language follows the page.
- **To stop the program,** press Ctrl+C twice in that window, close the window, or click the “Shut down” button on the page: the power icon at the top right. After the first Ctrl+C you have 5 seconds for the second one.
- **If you stop it during a recording,** the sound saved so far is kept. At the next start it appears in the archive, ready to be transcribed. The last few seconds may be lost.
- **If you stop it while it is transcribing,** it starts over at the next launch with the same settings.
- An uploaded file that was not finished has to be added again.
- If it is already running, the page simply opens. There is never a second copy.
- It does not start with Windows.
- It shuts down by itself after 30 minutes of doing nothing. Transcribing, recording, playback and clicks on the page restart the countdown.
- The model loads with the first file and stays in memory until shutdown: TinyASR in under a second, Parakeet in about a second.

## Recordings and archive

### Recording meetings and calls

- The browser asks for microphone access the first time. Allow it.
- **A meeting in the room:** one microphone is recorded, and it has to hear everyone.
- **A call:** Zoom, Teams, Telegram and others, on speakers or in headphones. The program records you from the microphone and the others from the computer sound, including notifications and music.
- On speakers, the microphone hears the other side a second time. The program subtracts their voices from the microphone, so words are kept even when you speak at the same time. Now and then a repeat can still remain.
- If someone sits next to you during the call, you both share one microphone, and some words are lost when you talk over each other.
- Sound is saved to disk every few seconds. If you close the tab, the program finishes the recording a minute or two later and puts it in the archive. You can transcribe it later.
- Before recording, get permission from everyone taking part. See “Responsibility”.

### Archive

- Every recording is saved automatically, even before it is transcribed. Until there is text, it says “Not transcribed” under the title. Such recordings are also listed on the first page.
- Open a recording to transcribe it, read the text, make a summary or see the analysis. If transcribing fails, it stays in the archive and you can try other settings.
- You can change the title, comment and names at any time. Changes save themselves.
- In the archive list every recording has a pencil to rename it and a bin to delete it.
- Search looks in titles, comments, names and text. Part of a word is enough.
- Auto-replace and the profanity mask only change what you see and copy. The archive keeps the original text.
- “Delete” removes the text and the audio for good.
- The archive is in the `archive` folder, microphone recordings are in `recordings`. To make a backup, copy both.

### The audio file and transcribing again

- Every recording shows where its audio is stored. “Copy path” helps you find the file in Explorer.
- Listen in the player above the text: click the waveform to jump to a place. Next to it are volume, speed from 0.75 to 2 and a button that downloads the audio. The waveform is not drawn during transcription, so it does not slow it down.
- “Transcribe again” takes the same audio with other settings: language, model, number of people, key terms, voice separation.
- The result becomes a new recording with a number in its title. The old one stays with all its edits, names and summary. Type the names again in the new one.
- You can make a separate summary for the new recording. If there is one already, the button says “Redo summary”.
- If the program found places where people talk at once, it suggests transcribing again with the voices separated.
- A call is stored as one track, with the microphone and computer sound already mixed. When you transcribe it again, the sides are told apart by voice, not by track.

### Meeting summary

- Open a recording and press “Make summary”. Type the names in first and they will appear in the tasks.
- The model reads the conversation and lists what was decided, who took on what and what stays open. Then each item is checked: agreed, cancelled or still open. The same model or another one can do the checking.
- Every item has a time. Put the cursor on a line and press “Play the line at the cursor” to check it by ear.
- “Check this” means the checking model is unsure. Mistakes happen without the mark too, so compare important items with the recording.
- The models are loaded only by this button and leave memory afterwards. You see the percentage done and roughly how much time is left. You can close the tab, the text is saved in the archive.
- **How it differs from the minutes:** AI writes the summary in its own words, the minutes are exact quotes and are ready at once.
- The summary goes into the same field as the minutes and replaces what was there. The program asks first.
- For an important meeting tick “Important conversation”: more accurate, but slower. It is remembered for the next recordings. Settings has the same choice in more detail. Without the `llm` folder there is no summary.
- How long an hour of talk takes: Gemma about 4 minutes, Gemma checked by Qwen 14, Qwen alone 19. This is worked out from five minutes of a recording on a Ryzen 7 9700X, an office computer will take longer. The time for your recording is shown next to the button, and after your first summary the program adjusts it to your computer.

### How to add the summary

A language model writes the summary. It is about 3 GB, so it is not part of the program download. The program checks whether the model is there and offers to download it if it is not.

- Open a recording and click “Download” in the “Summary” block. When the model is ready, “Make summary” appears in the same place. No restart is needed.
- Settings has the same under “Models for the summary” and shows which models are installed. Gemma 4 E2B is for everyday meetings, Qwen3.5 4B is more accurate and slower. One is enough.
- You can stop the download or close the tab. If the connection drops or you shut the program down, click “Continue download” later: what is already downloaded is kept.
- After the download the program compares the checksum of the file. It deletes a damaged file and tells you.
- If the block from `block-internet.cmd` is on, remove it first with `block-internet.cmd off`, and turn it on again after the download.

By hand, for example for a computer without internet: download [Gemma 4 E2B, 3.1 GB](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/main/gemma-4-E2B-it-Q4_K_M.gguf) into the folder `llm\gemma-4-e2b` or [Qwen3.5 4B, 2.7 GB](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf) into `llm\qwen3.5-4b`. Do not rename the file, then reload the page of the program.

### Meeting minutes

- Open a recording and click “Draft minutes”. If you type the names first, they appear in the minutes.
- The program looks for phrases such as “I'll send”, “we agreed”, “need to by Friday”, and for questions. It does not understand meaning, so it misses some and picks up extra. Check the list and delete what you do not need.
- The + button to the right of a line adds it to the minutes.
- Put the cursor on a line and click “Play the line at the cursor” to check it by ear.
- Edit the minutes as plain text. They save automatically and stay in the archive with the recording.
- Automatic search works for English, Ukrainian and Russian. For other languages, add lines with the + button.

### Speech analysis

- Open a recording and click **Speech analysis**. The result appears at once, without neural networks: the program counts words and looks for phrases by rules.
- **Overview:** the main points, what changed, what was promised, which questions came up. **Topics and points:** what was discussed, in order, and what was repeated. **Decisions and questions:** promises, requests, proposals and refusals, kept apart. **Speakers:** who spoke and how much. **Words and numbers:** frequent words, money, dates, and a word search with context.
- Click any item to see the sentences around it, listen to it and check it. You can also add it to the minutes or give it your own label.
- Choose a person and a part of the recording at the top. The type of recording changes the order of blocks in the overview.
- The method, its authors and year are shown under the heading of each block. Click them to read about the method. **How it is counted** explains the calculation.
- **Checking:** open a phrase to confirm it, reject it or leave it for later. **Only unchecked** works in every section.
- **Similar phrases:** separate one that does not belong, or merge two and give them a name. Differences are highlighted. **Not related** removes a wrong link.
- **Your own words:** in **Words and numbers** you can set synonyms and words to hide. Select text with the mouse and a **Find in the recording** button appears.
- Before a file is saved or a line goes to the minutes, the program shows what will be added.
- **Comparison:** similar phrases, different numbers and characteristic words in two recordings or two parts of one.
- The program does not understand meaning. It misses a promise made in unusual words and may pick up a phrase that only looks like one.
- The rules work for English, Ukrainian and Russian. Other languages get the counts only.
- **Export** at the bottom saves the result as TXT, Markdown, CSV or JSON. Names can be replaced with numbers.
- If a summary or new minutes replaced your text, click **Restore previous text**.

### Dictionary

- **Key terms:** names, companies and jargon. The model takes them into account, so add them before transcribing. Not everything gets fixed.
- **Auto-replace:** what to change and what to change it to. It matches whole words. An empty “To” removes the word.
- **Add as a list:** key terms separated by commas or new lines, replacements one per line as `akme = Acme`.
- **Profanity mask:** keeps the first letter and adds asterisks. It works from a list of word roots, mainly Russian, and can miss some words.
- The dictionary is stored in this browser.

## Privacy

### How the program protects recordings

- **The program goes online only for the summary model,** and only when you click “Download”. It takes the file from huggingface.co and sends nothing there, but the site sees your IP address, as any site does. The other models are already in the folder. There is no account, no update check and no online service.
- **Network lock.** At start the program forbids its Python code to connect anywhere except this computer (and huggingface.co while the model downloads), and to start other programs. If something tries, it gets an error.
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

- **1. Sound.** The file is converted to one common format. For a call, the microphone and computer sound are levelled. They are recognised separately and mixed only for the archive copy.
- **2. Language.** If you ticked automatic detection, a small model listens to the beginning and picks one. With two languages, the text is recognised in both and each phrase keeps the one that is heard in it.
- **3. Words.** TinyASR or Parakeet turns speech into text and notes the time of every word. It takes your key terms into account.
- **4. Voices.** Other models find where the speaker changes and group similar voices.
- **5. Putting it together.** Each word goes to the voice that was speaking at that moment. This gives “Speaker 1”, “Speaker 2” and so on.
- **6. Archive.** The text and compressed audio are saved on this computer.

Auto-replace, names and the profanity mask are applied on the page, on top of the saved text.

### Models and what they are for

| Model | What it does | Size |
|---|---|---|
| TinyASR | Turns speech into text, adds punctuation and word times. One pack per group of languages | 38 MB for English, Russian and Ukrainian |
| Parakeet v3, optional | Does the same as TinyASR. Slightly more accurate, but slower and heavier. Knows 25 languages, including Russian, Ukrainian and English | 672 MB |
| tinylid | Detects which language is spoken | 4 MB |
| Silero VAD | Finds speech and skips silence and noise | 2 MB |
| tinypar | Splits long text into paragraphs | 1 MB |
| pyannote segmentation 3.0 | Finds where one speaker stops and another starts | 6 MB |
| ERes2Net (3D-Speaker) | Compares voices and works out which parts belong to one person | 40 MB |
| CAM++ (3D-Speaker) | Does the same as ERes2Net, about twice as fast | 28 MB |
| ResNet34 (WeSpeaker) | Does the same as ERes2Net, in between on speed | 27 MB |
| Gemma 4 E2B | Writes and checks the summary, the default. For everyday meetings | 3.1 GB |
| Qwen3.5 4B | Does the same more accurately, but takes longer. For important meetings | 2.7 GB |
| TIGER, optional | Splits places where people talk at once into two voices | 44 MB |
| MossFormer2, optional | The same, slower. Can be chosen in Settings | 245 MB |
| VoxLock, optional | Isolates one voice where several people speak at once | 79 MB |

- [TinyASR](https://huggingface.co/TelegramMessenger/TinyASR) is an open model from Telegram. Code author: [dkaraush](https://github.com/dkaraush/tinyasr). tinylid and tinypar come with it.
- TinyASR does not separate speakers, so the voice models were added for that. sherpa-onnx runs them and Parakeet.
- ERes2Net, CAM++ and ResNet34 replace each other: only one of them works at a time. Choose it under “Settings”.
- [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) is an open model from NVIDIA. It is in the `models\parakeet-v3` folder. Without that folder the page does not offer the choice.
- All models run on the processor, without a graphics card or internet.

### Speed and quality

- On an 8-core Ryzen 7 9700X, an hour with voice separation should take about 4–5 minutes, estimated from an 11-minute recording. Office computers will be slower.
- “One, do not separate” is several times faster.
- Measured on 5 minutes of speech on the same computer, without separating voices: TinyASR 2 seconds, Parakeet 5.
- Wrong words in the same test: Russian 6.3% with TinyASR and 6.0% with Parakeet, Ukrainian 6.8% and 6.3%, English 7.9% and 7.2%. That is 10 minutes of reading aloud per language. Live conversation gives more mistakes.
- Parakeet takes about 1.3 GB of memory. It is slower when key terms are used, and they do not always help.
- The voice models were compared on a short talk between three synthetic voices and on 10 minutes of a real recording. They were not compared on large meetings.
- In a small test on Russian speech about 9% of words had errors, mostly rare words and names.
- Expect more errors when people talk over each other or sit far from the microphone.
- **People talk over each other: separate the voices** is for recordings where people speak at the same time. It is off by default. Those places are transcribed again, each voice separately. Choose the model under the checkbox or in Settings: TIGER, MossFormer2 or the older VoxLock. TIGER and MossFormer2 split sound into two voices only. For 10 minutes of overlap TIGER takes about 6 minutes and MossFormer2 about 9 (estimated from short runs on a Ryzen 7 9700X).
- A recording can have one or two languages. Phrases in any other language come out badly, and very short phrases can go to the wrong language.

## Speech analysis methods

### How to read this section

These are all the methods used in Speech analysis. They work without neural networks: the program counts words and looks for phrases by rules. The method and its authors are shown under the heading of each block, and clicking them opens the description. “Simplified” means that only part of the scientific method is used.

### TextRank: key passages

- **What it is:** A way to find the main sentences. Sentences are compared with each other, and one ranks higher when it is similar to many other important ones.
- **What it is for:** To see the point of a long recording in people’s own words.
- **Who came up with it:** Rada Mihalcea and Paul Tarau, 2004. It builds on PageRank, which Google used to rank pages.
- **How the program does it:** Similarity is based on shared words. The first five quotes come from different parts of the conversation, and near-duplicates are skipped.

### TextTiling: topics in order

- **What it is:** A way to split a text into topics. When the topic changes, the words change too.
- **What it is for:** To see what was discussed and in what order, and go straight to the right place.
- **Who came up with it:** Marti Hearst, 1997.
- **How the program does it:** The program compares about 120 words before and after each point. A topic starts where they differ the most. You can correct the boundary.

### TF-IDF: characteristic words and similar phrases

- **What it is:** The weight of a word. It is higher when the word is frequent here and rare elsewhere.
- **What it is for:** To name topics and find sentences that share many important words.
- **Who came up with it:** Karen Spärck Jones proposed counting how rare a word is in 1972. Gerard Salton and Christopher Buckley compared ways to calculate the weight in 1988.
- **How the program does it:** The weights give the cosine similarity of sentences: the more important words they share, the higher it is. The same idea in other words is not found.

### n-grams: repeats and frequent phrases

- **What it is:** An n-gram is several words in a row. “Delivery date” is two words, “by the end of next week” is six.
- **What it is for:** To see which phrases people repeat.
- **Who came up with it:** Shannon described such chains in 1948 in a paper on communication theory.
- **How the program does it:** The program looks for identical chains of two words or longer inside sentences. A short one is not shown separately if it is part of a longer one already found.

### Collocations: words used side by side

- **What it is:** Pairs of words that people put close together more often than chance would explain.
- **What it is for:** To see what an important word is linked with: “deadline” with “delivery” or with “penalty”.
- **Who came up with it:** Kenneth Church and Patrick Hanks, 1990.
- **How the program does it:** The words are no more than four words apart and the pair occurs at least three times. Being close does not mean that one causes the other.

### Repair organization: corrections and cancellations

- **What it is:** The study of how people correct themselves and others in conversation: “I mean”, “no, not Friday”.
- **What it is for:** To avoid taking an old agreement for the current one.
- **Who came up with it:** Emanuel Schegloff, Gail Jefferson and Harvey Sacks, 1977.
- **How the program does it:** Simplified. The program looks for correction words and for similar sentences with a different number. What exactly was corrected is only a guess.

### Dictionary content analysis: search by word list

- **What it is:** Counting words and phrases from a list prepared in advance.
- **What it is for:** To find conditions, key terms and filler words.
- **Who came up with it:** Philip Stone and colleagues, 1966, the General Inquirer program.
- **How the program does it:** The lists cover English, Ukrainian and Russian. You set the key terms and filler words yourself.

### Speech acts: promises, requests, decisions

- **What it is:** The idea that people do things with words as well as report: they promise, ask and refuse.
- **What it is for:** To tell a promise from a request, and a proposal from a decision.
- **Who came up with it:** John Austin, a book published in 1962. John Searle developed the idea in 1969 and sorted speech acts into types in 1976.
- **How the program does it:** Simplified, by phrases like “I will send” or “please prepare”. Hints and unusual wording are missed.

### Adjacency pairs: questions and answers

- **What it is:** Remarks that come in pairs: a question expects an answer, an invitation expects a yes or a no.
- **What it is for:** To see questions that got no immediate answer.
- **Who came up with it:** Emanuel Schegloff and Harvey Sacks, 1973.
- **How the program does it:** Simplified. Under a question you see what another person said within a minute. Whether it is an answer is for you to decide.

### Argument model: reasons, examples, conclusions

- **What it is:** A scheme of an argument: what is claimed, what it rests on and when it does not hold.
- **What it is for:** To see how a person explains what they say.
- **Who came up with it:** Stephen Toulmin, 1958.
- **How the program does it:** Very simplified. The program only finds words like “because”, “for example”, “however” and “to sum up”. It does not build the full scheme or judge who is right.

### Participation: taking part in the conversation

- **What it is:** Observing who takes part in a group’s work and how much.
- **What it is for:** To see who spoke a lot and who was almost silent.
- **Who came up with it:** Robert Bales, 1950, studied small groups.
- **How the program does it:** The program counts each person’s words, time, turns and questions. These numbers do not show who is more important or right.

### MATTR: word variety

- **What it is:** The average share of different words in every 50 words in a row.
- **What it is for:** To compare how varied people’s speech is. The ordinary share of different words falls as a text gets longer, this one hardly does.
- **Who came up with it:** Michael Covington and Joe McFall, 2010.
- **How the program does it:** It is not shown for anyone who said fewer than 50 words. It can be compared only within one language.

### Turn-taking: turns and pauses

- **What it is:** The study of how people pass the floor to each other in conversation.
- **What it is for:** To find long pauses and see how speakers changed.
- **Who came up with it:** Harvey Sacks, Emanuel Schegloff and Gail Jefferson, 1974.
- **How the program does it:** A pause is 2 seconds or more without speech. The threshold was chosen for this program and is not from the paper.

### Lag-sequential analysis: who spoke after whom

- **What it is:** Counting what usually follows what.
- **What it is for:** To see who tends to speak after whom.
- **Who came up with it:** Roger Bakeman and John Gottman, a book from 1997.
- **How the program does it:** Simplified: only changes between neighbouring speakers are counted, with no test for chance. It does not mean one person was answering the other.

### Frequency profile: frequent words

- **What it is:** A list of words by frequency. In any text a few words are very frequent and most are rare.
- **What it is for:** To see what the conversation revolved around.
- **Who came up with it:** George Zipf, 1949, described this pattern.
- **How the program does it:** Function words are hidden, and you can turn them on. The number per 1000 words lets you compare recordings of different length.

### KWIC: a word in context

- **What it is:** A list of every place where a word occurs, with the words around it. The name stands for key word in context.
- **What it is for:** To check in what sense a word was used.
- **Who came up with it:** Hans Peter Luhn, 1960, for indexes to scientific articles.
- **How the program does it:** You can open and listen to every place.

### Entity extraction: money, dates, numbers

- **What it is:** Finding specific data in a text: amounts, dates, names, addresses.
- **What it is for:** To collect all the figures from a conversation in one place.
- **Who came up with it:** There is no single author. David Nadeau and Satoshi Sekine described how these methods developed in a 2007 survey.
- **How the program does it:** Simplified, by patterns and without a neural network. The program does not find names of people or companies by itself.

### Content analysis: my labels

- **What it is:** Sorting a text into categories: a person decides what to look for and marks the passages.
- **What it is for:** To count what the program cannot understand, such as complaints or risks.
- **Who came up with it:** Bernard Berelson, 1952, and Klaus Krippendorff, 1980. The “topic by person” table was proposed by Jane Ritchie and Liz Spencer, 1994.
- **How the program does it:** You set the labels. Passages marked by hand and found by words are counted separately.

### Log-likelihood G²: words that set recordings apart

- **What it is:** A check of whether a difference in word frequency is due to chance.
- **What it is for:** To show only noticeable differences when you compare two recordings.
- **Who came up with it:** Ted Dunning proposed using it for texts in 1993.
- **How the program does it:** A word is shown when G² is at least 10.83. With a chance difference, that happens less than once in a thousand.

## Setup and licences

### Moving it to another computer

- Copy the whole folder and open `start.vbs`. Nothing needs installing: Python and the models are inside.
- You need 64-bit Windows 10 or 11 and a browser: Chrome or Edge. No graphics card and no internet are needed.
- Before giving the folder to someone else, delete `archive` and `recordings` from the copy, or they will get your meetings.
- To save space, you can delete language packs you do not need from `models`. Keep `silero_vad.onnx`, `tinylid.bin`, `tinypar.tpar` and the packs for your languages. `en-ru-uk.tzf` is English, Russian and Ukrainian.
- The `llm` and `models\parakeet-v3` folders take the most space. If you do not need summaries or the more accurate recognition, you can delete them.

### If something goes wrong

- Details are in `app\server.log`.
- If the page hangs, close the terminal window and open `start.vbs` again.
- To remove the program, stop it and delete the folder. The archive is inside it.

### Licences

The program and models are free and open. You can use them for any purpose, including at work.

- **This program's own code:** Apache License 2.0, see `LICENSE`.
- **TinyASR, code and models:** GPL-3.0 or later, see `src\LICENSE`. Trained mainly on YODAS v3 (CC BY 3.0).
- **If you pass the whole program on,** GPL-3.0 applies: include the source code and keep the licence. Personal use and your transcripts are not affected.
- **Voice models:** pyannote segmentation 3.0 is MIT, ERes2Net, CAM++ (3D-Speaker), VoxLock, TIGER and MossFormer2 are Apache 2.0, ResNet34 (WeSpeaker, trained on VoxCeleb) is CC BY 4.0.
- **Parakeet v3:** CC BY 4.0, by NVIDIA, see `models\parakeet-v3\LICENSE`.
- **Qwen3.5 and Gemma 4:** Apache 2.0. They run through llama.cpp under MIT, file `llm\engine\LICENSE`.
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
