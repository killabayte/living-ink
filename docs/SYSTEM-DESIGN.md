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
| Database | SQLite in WAL mode on the server's volume, with short write transactions. | Measured lock contention, or a second Machine |
| Hosting | Fly.io in Frankfurt with one always-on shared-cpu-1x Machine, 256 MB of memory, one Gunicorn worker with two threads, a 1 GB volume and a neutral `*.fly.dev` address. About US$2.70 per 30 days for the Machine and volume at the prices of 22 December 2026. | Measured memory use exceeds the budget below or readers need more uptime than one Machine gives |
| Deployment | One Docker image, deployed by hand from a commit that passed the checks. Migrations run when the container starts, because Fly's release command cannot see the volume. | Deploying by hand slows the work down |
| Checks | One GitHub Actions workflow: Ruff, pytest, image build and a smoke test of the container. Dependencies are locked with uv. | |
| Voice | The dictation built into the reader's phone or computer, in an ordinary text field. The application receives text and never audio. | At least two of three real retellings are abandoned or need heavy correction |
| Notes | Handwritten on paper and photographed. The application shows the photos and does not read them. | Automatic assessment is built |
| Assessment | The reader takes the key points from their own notes and labels each one after retelling. Code computes the score. | The owner asks for [automatic assessment](LATER.md#automatic-assessment) |
| Reminders | None | |

**Rejected.** Next.js with Supabase adds a second language, a second vendor and access rules to maintain. Cloudflare Workers with D1 leaves authentication to us. A Telegram bot has cheap reminders, but it keeps private notes in a third party's chat. A transcription service costs little, but it adds a recording screen, stored audio and another company that hears the reader. A self-managed server costs about the same as Fly.io and adds the operating system to look after.

## Light by design

- Memory. One 256 MB Machine. Keep peak memory for the whole application, including the Gunicorn master, below 192 MiB during 20 consecutive full-size uploads with two requests in flight.
- Notes. Aim for 300 KB or less per photographed handwritten page. Enforce 2 MB per stored page and ten pages per lesson. Load photos only when opened.
- Pages. Keep a cold page load within 50 KB transferred for HTML, CSS and JavaScript combined, excluding reader content. Use system fonts.
- Dependencies. Use no client libraries, JavaScript build or additional services. Pillow is the only new runtime dependency for photos. Justify any further dependency by a measured need.
- Cost. Keep hosting within US$3 per 30 days at ordinary single-reader use, including storage and traffic, before credits and taxes. Revisit this rule before exceeding any budget.

## Notes

The application asks the reader to write by hand, on paper. The reader photographs each page and adds it to the lesson, up to ten pages. Pages can be added and removed at any time, so the notes grow with every pass through the material.

Add one photo at a time, up to ten per lesson. The reader's browser prepares an image it can read, up to 10 MB and 30 million pixels. This includes JPEG, PNG and, where supported, HEIC/HEIF. A small script applies the orientation, reduces the long side to at most 2,000 pixels without enlarging the image, and submits only a JPEG of at most 2 MB through an ordinary form. If preparation fails, explain how to try again and send nothing. The server accepts one JPEG of at most 2 MB, checks its actual format and dimensions before fully decoding it, and refuses either side over 2,000 pixels. Apply any remaining orientation and re-encode the pixels without source metadata. Store only the resulting JPEG, at most 2 MB, in the database, so one backup and one deletion cover everything. Serve it only to the authenticated owner of the lesson with `Content-Type: image/jpeg`, `Cache-Control: private, no-store` and `X-Content-Type-Options: nosniff`.

We do not promise that writing by hand works better than typing. Repeated studies of note-taking found small and unreliable differences.

## Key points

After writing the notes, the reader names three to twelve key points of the lesson in their own words, one per line. They are what a retelling is compared with. The reader can change them later. Each retelling keeps the points it was compared with.

The result page says “This score covers your own saved key points. It doesn’t measure recall of the whole chapter or check whether your notes are right.”

The application does not accept the text of a commercial chapter, a transcript or slides. A reader's own notes in their own words are enough for a book, a course and a video alike.

## Retelling

1. The reader starts a retelling. The page shows the title of the lesson and an empty text field. The page and its HTML source contain no notes, key points or earlier retellings.
2. The reader dictates with the device's own dictation or types up to 20,000 characters, corrects misheard words and submits. Living Ink receives no audio and stores no drafts. With JavaScript enabled, the writing page keeps the text until the server confirms the save. The submitted text and the key points saved with it are then frozen.
3. The page shows the text beside the key points and the photographed notes. The reader gives each point one label.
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

## Data

| Record | Holds |
| --- | --- |
| `Lesson` | Owner, source kind (book, course or video), source title, title of the chapter or lesson, current key points |
| `NotePage` | Lesson, processed image |
| `Retelling` | Lesson, submission token, text, time submitted, a frozen copy of the key points, one editable label per point |

There are no tables for books, courses, audio, schedules or scores. The score is computed from the labels.

## Privacy, recovery and deletion

- Every reader page requires a login, and a reader can reach only their own records. Repeated failed logins are slowed down.
- Notes, photos, key points and retellings never appear in application logs or error output. There is no Django admin. There is no analytics and no third-party script. The public repository holds fictional examples only.
- The application receives no audio. Whether speech is processed on the device or by its maker depends on the device, and the page says so.
- Credentials, kubeconfig files, private cluster details and raw terminal output do not belong in the application, in a prompt or in the repository. Neither do real exam questions.
- The operator can technically read the database. The privacy notice for invited readers says so.
- Fly.io takes one snapshot of the volume a day and keeps it for five days. The operator also uses SQLite's online backup facility to make a consistent, encrypted copy outside the Machine's volume before each deployment and before the last independent copy expires while any real reader data is stored. Each copy is deleted after five days. A disk failure can lose everything written since the latest usable snapshot or copy. The owner accepts this risk for the proof of concept and reviews it before inviting readers.
- Deleted records disappear from the live database immediately. Older snapshots and copies expire after five days. From the first real lesson on, the operator keeps a private deletion list outside the volume, containing only the record type, stable identifier and deletion date for each deleted lesson, page, retelling or account. Before returning a restored database to service, repeat all applicable deletions. Remove list items when every backup that could contain the deleted records has expired.
