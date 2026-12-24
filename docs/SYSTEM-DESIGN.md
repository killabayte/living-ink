# System design · first version

[Overview](../README.md) · [Later](LATER.md) · [Concept](CONCEPT.md) · [Pilot design](MVP.md) · [Market research](MARKET-RESEARCH.md)

> **Design of 22 December 2026, narrowed the same day by the owner to notes and retelling.** This document decides how Living Ink is built. Where another document says something different, this one applies. Screens and wording stay open until readers have tried them.

## The product in four steps

| Step | What the reader does | First version |
| --- | --- | --- |
| **1. Write** | Makes detailed notes by hand while reading or watching | Yes: photograph the pages and see them in the application |
| **2. Repeat** | Goes through the material again and retells it again | Yes: add pages, and retell as often as needed |
| **3. Retell** | Explains the lesson from memory, without the notes | Yes: by voice or typing, with a score |
| **4. Apply** | Does exercises and uses the knowledge | No. How this should work is open. See [Later](LATER.md) |

```mermaid
flowchart LR
    Write["Name the video or book,<br>photograph notes if you like"] --> Retell["Retell without<br>the notes"]
    Retell --> Gaps["See the score,<br>the gaps and the notes"]
    Gaps -->|"study again, add to the notes"| Retell
```

A lesson is a chapter of a book, a part of a course or a video. The owner is the only reader of the first version. It answers one question: **does retelling against their own notes show the owner what to study again, and do they keep using it?**

The owner uses it for two weeks with real lessons. It earns more work if they retold at least three lessons, retold at least one of them again after studying the gaps, and want to go on. Then they choose one next step from [Later](LATER.md).

## Decisions

| Area | Decision | Reconsider when |
| --- | --- | --- |
| Application | One Django 6.1 application on Python 3.13. Pages rendered on the server, ordinary forms, minimal CSS. Plain JavaScript prepares photos, displays them when opened, and keeps a retelling on the page until it is saved. No JavaScript build. | A screen that readers need cannot work as a form |
| Accounts | Django's standard user model. The operator creates accounts by hand. No public sign-up. | Creating accounts by hand becomes a burden |
| Database | SQLite in WAL mode in `~/Library/Application Support/Living Ink/`, with short write transactions. The data survives a change of checkout. | Measured write contention or a second application host |
| Language | English, Ukrainian and Russian, in that order. Readers can choose a language at the bottom of a page. A cookie saves that choice on the device. Without a saved choice, the application uses the first supported language in the browser's preferences and falls back to English. Messages from `./start` follow the Mac's language. The repository includes compiled Django catalogues for Ukrainian and Russian. The AI writes key points in the language of the page and answers in the language of the notes or the retelling. | A reader needs another language |
| Hosting | The owner's Mac. One Gunicorn worker with two threads. Only the Mac can connect by default. The owner can enable access from a phone on trusted home Wi-Fi while the Mac is awake. | The owner needs access away from home, greater availability or another reader |
| Deployment | Run `./start` from a checkout that passed the checks. The launcher uses the locked dependencies, backs up existing data when due, applies migrations and starts Gunicorn. `./start phone` also enables Wi-Fi access and prevents idle system sleep while running. | Starting or updating the application by hand becomes a burden |
| Checks | One GitHub Actions workflow runs Ruff and pytest, builds the production image and smoke-tests the container. Dependencies are locked with uv. The owner checks photo capture and keyboard dictation on a real phone before first use. | |
| Voice | The dictation built into the reader's phone or computer, in an ordinary text field. The application receives text and never audio. | At least two of three real retellings are abandoned or need heavy correction |
| Notes | The reader writes notes on paper and photographs them. They can ask the AI to suggest key points and flag possible mistakes. The reader reviews and saves the key points. | The AI often misreads the owner's handwriting, or another reader needs this |
| Assessment | The AI writes the key points for the first retelling and labels them, and the reader can change any label. Code computes the score. The AI also judges how well the reader understood the author. That never counts for the score. | The reader often has to correct the AI, or another reader needs this |
| Videos | An optional YouTube link. Its public subtitles go to the AI and are not stored. `youtube-transcript-api` reads them, because YouTube offers no official way without an account. | YouTube refuses often, or a needed video is elsewhere |
| Model | Opus 5.6 through the `claude` command. `LIVING_INK_MODEL` chooses another one from the table in `config/ai.py`. | A cheaper model gives the same labels on real retellings |
| Reward | Experience for a finished retelling, six levels, a personal record, twelve things, a shelf with the progress of every book and one goal. Computed from the saved records on each request. Nothing is stored and the AI is not asked. | The history of one reader makes the page slow |
| Reminders | None | |

**Rejected.** Next.js with Supabase adds a second language, a second vendor and access rules to maintain. Cloudflare Workers with D1 leaves authentication to us. A Telegram bot has cheap reminders, but it keeps private notes in a third party's chat. A transcription service costs little, but it adds a recording screen, stored audio and another company that hears the reader. A rented server is not needed while the owner is the only reader and uses the application at home.

## Light by design

- Memory. Run one Gunicorn worker with two threads. Keep measured memory use and the upload test in `docs/LATER.md` for future hosting decisions. Add workers only if measurements show a need.
- Notes. Aim for 300 KB or less per photographed handwritten page. Enforce 2 MB per stored page and ten pages per lesson. Load photos only when opened.
- Pages. Keep a cold page load within 50 KB transferred for HTML, CSS and JavaScript combined, excluding reader content. Use system fonts.
- Dependencies. Use no client libraries, JavaScript build or additional services. Pillow is the only new runtime dependency for photos. Justify any further dependency by a measured need.
- Operation. One foreground command starts the application. No container, background service or separate database server is required on the Mac.
- Cost. Pay nothing for hosting in the personal version. Agree a new budget before moving to paid hosting.

## Notes

The application asks the reader to write by hand, on paper. The reader photographs each page and adds it to the lesson, up to ten pages. Pages can be added and removed at any time, so the notes grow with every pass through the material.

Add one photo at a time, up to ten per lesson. The reader's browser prepares an image it can read, up to 10 MB and 30 million pixels. This includes JPEG, PNG and, where supported, HEIC/HEIF. A small script applies the orientation, reduces the long side to at most 2,000 pixels without enlarging the image, and submits only a JPEG of at most 2 MB through an ordinary form. If preparation fails, explain how to try again and send nothing. The server accepts one JPEG of at most 2 MB, checks its actual format and dimensions before fully decoding it, and refuses either side over 2,000 pixels. Apply any remaining orientation and re-encode the pixels without source metadata. Store only the resulting JPEG, at most 2 MB, in the database, so one backup and one deletion cover everything. Serve it only to the authenticated owner of the lesson with `Content-Type: image/jpeg`, `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff`.

We do not promise that writing by hand works better than typing. Repeated studies of note-taking found small and unreliable differences.

## Key points

A retelling is compared with three to twelve key points. Nobody has to write them. The owner tried typing them on a phone on 23 December 2026 and rejected it.

- **The AI writes them** when the first retelling of a lesson is checked: from the subtitles of the video, or from memory when it knows this exact part well. That call does not contain the retelling, or the points would follow what the reader said. The points are saved with the lesson, so later retellings are compared with the same ones.
- **The AI reads them from the photographed notes** when the reader asks for it. The suggestions open in the edit form, together with up to three statements in the notes that look wrong, or with a line saying that the AI found none. Nothing is saved until the reader saves.
- **The reader types them** only without the AI. With the AI the edit form does not show them. For another set, delete the lesson and add it again.

When the AI does not know the part and there are no subtitles, it writes nothing. The page then asks for a link, a more exact name or photos of the notes. The retelling stays saved and can be checked later. Each retelling keeps the points it was compared with.

The result page says “The score covers only the key points saved with this retelling. It doesn’t measure recall of the whole chapter or check whether the points are correct.”

The application does not accept the text of a commercial chapter or slides.

## Videos

A link to a YouTube video is enough for a new lesson. The code takes only the video's id out of it and stores the plain address, so the server never opens an address that a reader typed. The channel and the title come from YouTube's oEmbed address and fill only the fields the reader left empty.

The subtitles are fetched when the reader asks for a check. Prefer human-written subtitles to automatically generated ones. Within each group, prefer English, then Ukrainian, then Russian, then other languages. More than 150,000 characters, about three hours, are not used. The text goes to the AI and is never stored, shown or logged. Without subtitles the lesson works like one without a link, and the page says so.

## Retelling

1. The reader starts a retelling. The page shows the title of the lesson and an empty text field. The page and its HTML source contain no notes, key points or earlier retellings.
2. The reader dictates with the device's own dictation or types up to 20,000 characters, corrects misheard words and submits. Living Ink receives no audio and stores no drafts. With JavaScript enabled, the writing page keeps the text until the server confirms the save. The submitted text and the key points saved with it are then frozen.
3. The page offers the check by the AI. If the retelling already has key points, the reader can also label them by hand, and the AI fills in only the labels that are still open. Afterwards the score and the next step come first, then the AI's judgement, then the points that need attention. A saved label can be changed behind a fold. The AI gives a short reason for each label and quotes the retelling unless the point is missing. The same press also asks how well the reader understood the author, see [AI](#ai).
4. The page shows the score, the gaps and the advice.

Until every point has a label there is no score. An unfinished labelling can be continued later. The reader can correct a label afterwards. A new retelling is always a new record, and the lesson page lists all of them with date and score.

### The score

| Label | Weight | Rule |
| --- | ---: | --- |
| Recalled | 1 | The essential meaning is there without a material error. Other words are fine. |
| Partial | 0.5 | A meaningful part is there and something essential is missing. |
| Missing | 0 | The retelling says nothing about it. |
| Contradicted | 0 | The reader says something materially incompatible. This wins over partial, unless the reader clearly corrects themselves. |

The recall score is `100 × (recalled + 0.5 × partial) / points`, rounded to a whole percent, halves up. Show the weighted score and the actual counts separately, for example “67% · 3 recalled, 2 partial, 1 missing, 0 contradicted”. A contradiction means that the retelling conflicts with a saved key point. Check the source to establish which is right.

A donut chart shows how many key points received each of the four labels, with the recall score in the middle. The counts beside it give the same information without relying on colour.

Below 60% the page first says “Go through the whole lesson again, then retell it.” This limit is a product rule to try out and has no proven educational value. At 60% or above, if a key point is contradicted, the page says “Check the source where the key points and your retelling disagree.” Otherwise, if any points are missing or only partly recalled, it says “Review the points you missed or only partly recalled, then try again.” Even a high score can hide a contradiction.

At every score, show the partial and missing points under “What to review” and the contradicted points under “Check against the source”. Omit empty groups. If every point was recalled, say “You recalled all your key points.”

Two scores of one lesson can be compared only when the key points were the same. The list marks where they changed.

## Reward

A finished retelling earns experience, XP for short. The rules reward what makes a chapter stay in memory, and repeating by itself gains nothing.

- 1 XP for each full 10%, at most 10. At most 7 if a point is contradicted or the AI corrected the reader.
- A pause between two neighbouring retellings of a chapter adds 3 XP after 7 days or 5 after 30, if the first earned at least 5 and the second at least 8.
- For each chapter only the best retelling and the best pause count, together at most 15. Lessons of the same kind with the same source and title are one chapter.
- Levels start at 0, 10, 35, 80, 150 and 300 XP: Reader, Learner, Seeker, Scholar, Master of the Pen, Keeper.

A result page shows what that retelling added in order of submission. Changing a label or deleting a retelling changes the experience. The reader competes only with their own record. Percentages are compared only between retellings with the same key points.

### Library

The home page shows the reader's books, courses and channels on a shelf. Lessons with the same kind and source name stand together as one source, and lessons with the same title are one chapter. Upper and lower case and extra spaces don't matter. A source has its own page with its chapters. A chapter opens its newest lesson, with links to the earlier ones below.

- A chapter is mastered once a retelling earned 8 XP, and it stays mastered.
- A brass plate on every book says how many of the added chapters are mastered, such as 2/3. The application doesn't know how many chapters a book has. When all added ones are mastered, the plate gets a tick until the next chapter is added.
- A chapter shows its best percentage only for the key points the lesson has now.
- Covers come from three patterns in four colours. A checksum of the name chooses them, so a book keeps its look.

### One goal

The home page suggests one thing. The first rule that fits wins.

1. The newest retelling of a chapter still waits for its check, or for material to check it with. Not while a check is running.
2. A chapter is due, the longest overdue first. After less than 5 XP that is one day, to study the mistakes. After 5 or more it is 7 days, or 30 when the week already gave its bonus. When both pauses are earned, a chapter comes back only after a result below 8 XP.
3. A chapter was never retold, the oldest first.
4. Otherwise the page says when the next chapter is due. Repeating earlier would restart the pause.

### Things

The library panel links to “My study”. Both show a reader at a desk, the reader’s level and experience, and the number of things collected. The server puts only the things the reader has earned into the scene. The study lists these things and explains how to get the rest. There are twelve things. Each is awarded once, for the first finished retelling that meets its condition, and adds no experience. Above the score, the result page shows the things earned for that retelling and explains why. If one of them marks a new level, it comes first.

- Levels 2 to 6 bring a notebook, round glasses, ivy, a bow tie and a mountain view, respectively.
- The first experience earned for a retelling brings a quill.
- A retelling worth 10 XP before bonuses brings a typewriter, even if it adds less than 10 XP to the total.
- Raising the chapter’s best result by at least 3 XP before bonuses brings a teacup. The reader must have an earlier score above 0% for the same key points in that chapter.
- A retelling that qualifies for the pause bonus brings a desk lamp after at least 7 full days and a wall clock after at least 30. One retelling can bring both.
- Mastering three distinct chapters from one source brings a three-volume set.
- Mastering at least one chapter each from a book, a course and a video brings a globe.

## AI

The AI works only when the reader presses a button. The application runs a command on the owner's Mac with the owner's own login: `claude` for Opus 5.6 (the default) and Sonnet 5.6, `codex` for Astra 6.3, Terra 6.1 and Luna 6, all with high effort. The page names the model and the company that gets the data. The buttons exist in home mode and development when the command is found. The production container has none.

On 23 December 2026 all five models checked one invented retelling of a public video against the same eleven points. They gave the same labels and found both planted mistakes. That is one example and no proof of equal quality. With Opus 5.6 the first check of a retelling, two calls, took 20 seconds, and reading one photographed page took 3.

Living Ink allows one call at a time per application process and gives it a two-minute timeout. One press starts one call, or two for the first retelling of a lesson. Living Ink never repeats a call by itself. The commands' tools and their own long instructions are left out. The command does not get the application's secret key or an API key, so a call uses the owner's subscription. Neither command keeps a record of the conversation.

Code requires each requested point exactly once. For a missing point the quote must be empty. For every other label the quote must occur in the retelling, ignoring case and differences in whitespace. If the quote fails this check, the label stays open. Code computes the score. When a call fails, nothing it was asked for is changed. The label form preserves labels the reader left alone. If the reader changes the same label on two pages, the last manual save wins. The reader's labels are saved as soon as the button is pressed, and the AI only fills in the ones still missing. The lesson form is refused when the lesson has changed since, and keeps the typed text.

A check of a retelling has two levels, answered in one call.

1. **What the reader remembered.** The AI compares the retelling with the saved key points and labels them. It does not ask whether a point is true. The score comes from these labels alone.
2. **How well the reader understood the author.** The AI compares the retelling with the subtitles, or with what it knows about the source, and gives the author's main idea, a verdict, up to three corrections and a question. The application shows this below the score and says whether it rests on subtitles or on memory.

Without subtitles the AI says how well it knows the part studied: well, roughly or not. For a source it does not know there is no judgement, only advice. Every correction must quote the retelling or a key point, otherwise the code drops it. A new judgement replaces the previous one. When the source, the chapter or the link was changed during the call, the answer is discarded. When one of them is changed later, the page hides the judgement and the reader can ask again. The AI does not search the web: in a trial on 23 December 2026 with one well-known book, Astra found the same three planted mistakes with and without a search, and the search used five times as many input tokens.

## Data

| Record | Holds |
| --- | --- |
| `Lesson` | Owner, source kind (book, course or video), source title, title of the chapter or lesson, link to a video, current key points |
| `NotePage` | Lesson, processed image |
| `Retelling` | Lesson, submission token, text, time submitted, a frozen copy of the key points, one editable label per point, with the AI's quote and reason where it gave the label, and its latest judgement of how well the reader understood the author, with the name of the model |

There are no tables for books, courses, audio, schedules or scores. The score is computed from the labels.

## Privacy, recovery and deletion

- Every reader page requires a login, and a reader can reach only their own records. Repeated failed logins are slowed down.
- Notes, photos, key points and retellings never appear in application logs or error output. Debug mode is off during ordinary use. There is no Django admin, analytics or third-party script. The public repository holds fictional examples only.
- Only when the reader asks, Living Ink sends lesson photos and saved key points, or a retelling with its key points and the source type, author, source title and chapter or lesson, with the subtitles of a linked video, to the company of the chosen model through the reader's own account: Anthropic for Claude, OpenAI for Codex. Temporary photo copies are removed after the call. Living Ink does not log the submitted content or the answers.
- YouTube gets the id of the video when a lesson with a link is saved without its names, and when a check needs the subtitles. It learns nothing about the reader except the network address of the Mac.
- The application receives no audio. Whether speech is processed on the device or by its maker depends on the device, and the page says so.
- Credentials, kubeconfig files, private cluster details and raw terminal output do not belong in the application, in a prompt or in the repository. Neither do real exam questions.
- The owner is the only reader and operates the application. The database, secret key and local backups are kept outside the repository in a directory accessible only to the owner's macOS account. FileVault protects the Mac's storage at rest.
- By default the application accepts connections only from the Mac itself. The owner can enable HTTP access on the current Wi-Fi address for use on trusted home Wi-Fi. Passwords, session cookies and reader content travel unencrypted. Use a unique password, sign out on the phone after use and stop phone access before changing networks.
- On the first start of each day and before pending migrations, the launcher uses SQLite's online backup facility to make a consistent copy of the existing database. It checks the copy before retaining it. One copy covers both conditions when they coincide. Keep the five most recent successful copies. There is no fixed expiry period and no scheduled backup while the application is running.
- Local backups protect against some mistakes and failed updates. Loss or failure of the Mac can destroy the database and all local backups. The owner can keep an independent copy by transferring a completed backup to an encrypted external disk. Recovery can lose everything written since the latest usable copy.
- Stop the application before restoring. Set aside the current database and its WAL and shared-memory files together. Restore a completed backup, check the recovered records, invalidate restored sessions and repeat any applicable deletions before enabling phone access.
- The reader deletes one lesson, retelling or photo on its own page, or several things at once on the page "Delete items". A ticked source includes its lessons, and a ticked lesson includes its retellings and photos. The confirmation lists all of it and says that experience, the level and things can change. The page for one lesson does the same. If anything on that list has changed by the time it is confirmed, such as a new chapter in a ticked book, a new retelling or another title, nothing is deleted and the reader sees the new list.
- Deleted records disappear from the live application immediately. Older backups can still contain them. The owner is responsible for repeating deletions after a restore and managing independent copies. Deleting a photograph from Living Ink does not delete the original on the phone.
- Before inviting another reader, provide encrypted access, explain the operator's access to the database, agree backup retention and recovery rules, and introduce a private deletion register outside the restored data. Record only the record type, stable identifier and deletion date. Repeat applicable deletions before returning a restored database to service. Remove register entries when every relevant backup has expired.
