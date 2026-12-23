# System design · first version

[Overview](../README.md) · [Later](LATER.md) · [Concept](CONCEPT.md) · [Pilot design](MVP.md) · [Market research](MARKET-RESEARCH.md)

> **Design of 22 December 2026, narrowed the same day by the owner to notes and retelling.** This document decides how Living Ink is built. Where another document says something different, this one applies. Screens and wording stay open until readers have tried them.

## The product in four steps

| Step | What the reader does | First version |
| --- | --- | --- |
| **1. Write** | Makes detailed notes by hand while reading or watching | Yes: photograph the pages and see them in the application |
| **2. Repeat** | Goes through the material again and retells it again | Yes: add pages and key points, and retell as often as needed |
| **3. Retell** | Explains the lesson from memory, without the notes | Yes: by voice or typing, with a score |
| **4. Apply** | Does exercises and uses the knowledge | No. How this should work is open. See [Later](LATER.md) |

```mermaid
flowchart LR
    Write["Write notes by hand<br>and photograph them"] --> Points["Name the<br>key points"]
    Points --> Retell["Retell without<br>the notes"]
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
| Language | Russian, whatever the language of the browser. A reader can choose English at the foot of a page, and a cookie remembers it on that device. Django's translation with one compiled catalogue in the repository. Astra answers in the language of the notes or the retelling. | A reader needs Ukrainian or another language |
| Hosting | The owner's Mac. One Gunicorn worker with two threads. Only the Mac can connect by default. The owner can enable access from a phone on trusted home Wi-Fi while the Mac is awake. | The owner needs access away from home, greater availability or another reader |
| Deployment | Run `./start` from a checkout that passed the checks. The launcher uses the locked dependencies, backs up existing data when due, applies migrations and starts Gunicorn. `./start phone` also enables Wi-Fi access and prevents idle system sleep while running. | Starting or updating the application by hand becomes a burden |
| Checks | One GitHub Actions workflow runs Ruff and pytest, builds the production image and smoke-tests the container. Dependencies are locked with uv. The owner checks photo capture and keyboard dictation on a real phone before first use. | |
| Voice | The dictation built into the reader's phone or computer, in an ordinary text field. The application receives text and never audio. | At least two of three real retellings are abandoned or need heavy correction |
| Notes | The reader writes notes on paper and photographs them. They can ask Astra to suggest key points and flag possible mistakes. The reader reviews and saves the key points. | Astra often misreads the owner's handwriting, or another reader needs this |
| Assessment | The reader can label each key point by hand or ask Astra to assess the remaining points against the retelling. The reader can change any label. Code computes the score. In the same call Astra judges how well the reader understood the author. That never counts for the score. | The reader often has to correct Astra, or another reader needs this |
| Reward | Drops of ink for a finished retelling, six levels and a personal record on the result page. Computed from the saved retellings on each request. Nothing is stored and Astra is not asked. | The history of one reader makes the page slow |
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

After writing the notes, the reader names three to twelve key points of the lesson in their own words, one per line. Astra can read the photos and suggest them. The suggestions open in the ordinary edit form, together with up to three statements in the notes that look wrong, or with a line saying that Astra found none, and nothing is saved until the reader saves. They are what a retelling is compared with. The reader can change them later. Each retelling keeps the points it was compared with.

The result page says “This score covers your own saved key points. It doesn’t measure recall of the whole chapter or check whether your notes are right.”

The application does not accept the text of a commercial chapter, a transcript or slides. A reader's own notes in their own words are enough for a book, a course and a video alike.

## Retelling

1. The reader starts a retelling. The page shows the title of the lesson and an empty text field. The page and its HTML source contain no notes, key points or earlier retellings.
2. The reader dictates with the device's own dictation or types up to 20,000 characters, corrects misheard words and submits. Living Ink receives no audio and stores no drafts. With JavaScript enabled, the writing page keeps the text until the server confirms the save. The submitted text and the key points saved with it are then frozen.
3. The page offers the check by Astra first and labelling by hand second. The text and the photographed notes are at hand. The reader gives each point one label, or asks Astra to fill in the labels that are still open. Afterwards the score and the next step come first, then Astra's judgement, then the points that need attention. A saved label can be changed behind a fold. Astra gives a short reason for each label and quotes the retelling unless the point is missing. The same press also asks how well the reader understood the author, see [Astra](#astra).
4. The page shows the score, the gaps and the advice.

Until every point has a label there is no score. An unfinished labelling can be continued later. The reader can correct a label afterwards. A new retelling is always a new record, and the lesson page lists all of them with date and score.

### The score

| Label | Weight | Rule |
| --- | ---: | --- |
| Recalled | 1 | The essential meaning is there without a material error. Other words are fine. |
| Partial | 0.5 | A meaningful part is there and something essential is missing. |
| Missing | 0 | The retelling says nothing about it. |
| Contradicted | 0 | The reader says something materially incompatible. This wins over partial, unless the reader clearly corrects themselves. |

Recall coverage is `100 × (recalled + 0.5 × partial) / points`, rounded to a whole percent, halves up. Show the weighted score and the actual counts separately, for example “67% recall coverage · 3 recalled, 2 partial, 1 missing, 0 contradicted”. A contradiction means that the retelling conflicts with a saved key point. Check the source to establish which is right.

A donut shows the number of points in each of the four labels, with the coverage in the middle. The counts beside it say the same without colour.

Below 60% the page first says “Go through the whole lesson again, then retell it.” This limit is a product rule to try out and has no proven educational value. A higher score gets no advice of its own, because even a high score can hide a contradiction.

At every score, show the partial and missing points under “Study again” and the contradicted points under “Check against the source”. Omit empty groups. If every point was recalled, say “You recalled all your key points.”

Two scores of one lesson can be compared only when the key points were the same. The list marks where they changed.

## Reward

A finished retelling earns drops of ink. The rules reward what makes a chapter stay in memory, and repeating by itself gains nothing.

- One drop for each full 10%, at most 10. At most 7 if a point is contradicted or Astra corrected the reader.
- A pause between two neighbouring retellings of a chapter adds 3 drops after 7 days or 5 after 30, if the first earned at least 5 and the second at least 8.
- For each chapter only the best retelling and the best pause count, together at most 15. Lessons of the same kind with the same source and title are one chapter.
- Levels start at 0, 10, 35, 80, 150 and 300 drops: Reader, Learner, Seeker, Scholar, Master of the Pen, Keeper.

A result page shows what that retelling added in order of submission. Changing a label or deleting a retelling changes the drops. The reader competes only with their own record. Percentages are compared only between retellings with the same key points.

## Astra

Astra helps only when the reader presses a button, and everything can be done by hand. The application runs `codex exec` on the owner's Mac with the model `gpt-6.3-astra`, high effort and fast mode off, using the owner's own Codex login. The buttons exist in home mode and development when the `codex` command is found. The production container has none.

Living Ink allows one Codex call at a time per application process and gives it a two-minute timeout. One press starts at most one Codex call. A successful call returns one answer. Codex's tools and its own long instructions are left out, and Living Ink never repeats a call by itself. Measured on 23 December 2026: about 6,500 input tokens to check a retelling, about 12,000 to read two photographed pages. When the connection breaks, Codex itself can reconnect up to five times within the two minutes. The photos are read only when the reader asks for key points. Checking a retelling sends text only. Code requires each requested point exactly once. For a missing point the quote must be empty. For every other label the quote must occur in the retelling, ignoring case and differences in whitespace. If the quote fails this check, Astra leaves the label unchanged. Code computes the score. When a call fails, Astra changes nothing. A call uses the owner's Codex allowance. The label form preserves labels the reader left alone. If the reader changes the same label on two pages, the last manual save wins. The reader's labels are saved as soon as the button is pressed, and Astra only fills in the ones still missing. The lesson form is refused when the lesson has changed since, and keeps the typed text.

A check of a retelling has two levels, answered in one call.

1. **What the reader remembered.** Astra compares the retelling with the reader's own key points and labels them. It does not ask whether a point is true. The score comes from these labels alone.
2. **How well the reader understood the author.** Astra uses what it knows about the source, compares it with the key points and the retelling, and gives the author's main idea, a verdict, up to three corrections and a question. The application shows this below the score and warns that it comes from memory and can be wrong.

Astra says how well it knows the part studied: well, roughly or not. For a source it does not know there is no judgement, only the advice to name the source exactly and ask again. Every correction must quote the retelling or a key point, otherwise the code drops it. A new judgement replaces the previous one. When the title of the source or the chapter was changed during the call, the answer is discarded. When one of them is changed later, the page hides the judgement and the reader can ask again. Astra does not search the web: in a trial on 23 December 2026 with one well-known book it found the same three planted mistakes with and without a search, and the search used five times as many input tokens.

## Data

| Record | Holds |
| --- | --- |
| `Lesson` | Owner, source kind (book, course or video), source title, title of the chapter or lesson, current key points |
| `NotePage` | Lesson, processed image |
| `Retelling` | Lesson, submission token, text, time submitted, a frozen copy of the key points, one editable label per point, with Astra's quote and reason where Astra gave the label, and Astra's latest judgement of how well the reader understood the author |

There are no tables for books, courses, audio, schedules or scores. The score is computed from the labels.

## Privacy, recovery and deletion

- Every reader page requires a login, and a reader can reach only their own records. Repeated failed logins are slowed down.
- Notes, photos, key points and retellings never appear in application logs or error output. Debug mode is off during ordinary use. There is no Django admin, analytics or third-party script. The public repository holds fictional examples only.
- Only when the reader asks, Living Ink sends lesson photos and saved key points, or a retelling with its key points and the details entered for the author, source title and chapter or lesson, to OpenAI through the reader's Codex account. Temporary photo copies are removed after the call. Living Ink does not log the submitted content or Astra's answers.
- The application receives no audio. Whether speech is processed on the device or by its maker depends on the device, and the page says so.
- Credentials, kubeconfig files, private cluster details and raw terminal output do not belong in the application, in a prompt or in the repository. Neither do real exam questions.
- The owner is the only reader and operates the application. The database, secret key and local backups are kept outside the repository in a directory accessible only to the owner's macOS account. FileVault protects the Mac's storage at rest.
- By default the application accepts connections only from the Mac itself. The owner can enable HTTP access on the current Wi-Fi address for use on trusted home Wi-Fi. Passwords, session cookies and reader content travel unencrypted. Use a unique password, sign out on the phone after use and stop phone access before changing networks.
- On the first start of each day and before pending migrations, the launcher uses SQLite's online backup facility to make a consistent copy of the existing database. It checks the copy before retaining it. One copy covers both conditions when they coincide. Keep the five most recent successful copies. There is no fixed expiry period and no scheduled backup while the application is running.
- Local backups protect against some mistakes and failed updates. Loss or failure of the Mac can destroy the database and all local backups. The owner can keep an independent copy by transferring a completed backup to an encrypted external disk. Recovery can lose everything written since the latest usable copy.
- Stop the application before restoring. Set aside the current database and its WAL and shared-memory files together. Restore a completed backup, check the recovered records, invalidate restored sessions and repeat any applicable deletions before enabling phone access.
- Deleted records disappear from the live application immediately. Older backups can still contain them. The owner is responsible for repeating deletions after a restore and managing independent copies. Deleting a photograph from Living Ink does not delete the original on the phone.
- Before inviting another reader, provide encrypted access, explain the operator's access to the database, agree backup retention and recovery rules, and introduce a private deletion register outside the restored data. Record only the record type, stable identifier and deletion date. Repeat applicable deletions before returning a restored database to service. Remove register entries when every relevant backup has expired.
