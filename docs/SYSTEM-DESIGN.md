# System design · proof of concept and MVP

[Overview](../README.md) · [Concept](CONCEPT.md) · [Pilot design](MVP.md) · [Market research](MARKET-RESEARCH.md)

> **Design of 22 December 2026.** This document decides how Living Ink is built. Where another document says something different about scope, dates, evidence, reminders or data, this one applies. Screens and wording stay open until readers have tried them.

## The product in one loop

**Tell Living Ink what you remember, discover what you missed, and practise the parts worth keeping.**

```mermaid
flowchart LR
    Read["Read a chapter<br>or watch a lesson"] --> Retell["Retell it<br>from memory"]
    Retell --> Gaps["Compare with<br>key points"]
    Gaps --> Keep["Keep up to<br>three gaps"]
    Keep --> Quiz["Quiz on days<br>1, 3 and 7"]
    Quiz --> Try["Try it in a lab<br>or at work"]
    Note["One idea<br>worth keeping"] --> Keep
```

A source is a book, a course or a video. Retelling shows what is missing, the quiz brings it back, and practice shows whether the reader can use it. Someone who already knows what they want to keep can skip the retelling and write the idea down directly.

## What we build first

| Stage | Who uses it | Question it answers | What lets us start the next stage |
| --- | --- | --- | --- |
| **Trial on paper** | The owner, without an application | Is comparing a retelling with six key points fair and useful? | The owner finds the feedback useful |
| **Proof of concept** | The owner, with one lesson of the Kubernetes administrator course they are taking | Does the loop change what the owner studies next, and can they do the exercise without help two weeks later? | The owner's result on day 14 |
| **One follow-up** | The owner | Either automatic assessment or new items week by week, whichever obstacle the run showed | |

Inviting five readers and the [controlled pilot](MVP.md#validate-the-developer-pilot-in-stages) remain a separate track. They test one engineering routine from *The Pragmatic Programmer* and also depend on the interviews. The owner's course run does not validate that audience, and a weak interview result does not end the course work.

## Decisions

| Area | Decision | Reconsider when |
| --- | --- | --- |
| Application | One Django 6.1 application on Python 3.13. Pages rendered on the server, ordinary forms, minimal CSS. No JavaScript build. | A screen that readers need cannot work as a form |
| Accounts | Django's standard user model. The operator creates accounts by hand. No public sign-up. | Creating accounts by hand becomes a burden |
| Database | SQLite in WAL mode on the server's volume, with short write transactions. | Measured lock contention, or a second Machine |
| Hosting | Fly.io in Frankfurt: one always-on Machine with 512 MB, a 1 GB volume and a neutral `*.fly.dev` address. About US$4.50 a month at the prices of 22 December 2026. | Readers need more uptime than one Machine gives |
| Deployment | One Docker image, deployed by hand from a commit that passed the checks. Migrations run when the container starts, because Fly's release command cannot see the volume. | Deploying by hand slows the work down |
| Checks | One GitHub Actions workflow: Ruff, pytest, image build and a smoke test of the container. Dependencies are locked with uv. | |
| Voice | The dictation built into the reader's phone or computer, in an ordinary text field. The application receives text and never audio. | At least two of three real retellings are abandoned or need heavy correction |
| Handwriting | The reader writes on paper and uploads a photo. In the first version the photo is shown beside the key points and the reader labels them. Nothing reads the handwriting. | Automatic assessment is built |
| Assessment | The reader labels six prepared points after submitting. Code computes the score. Automatic assessment is a separate step that must first pass [the experiment](#can-the-score-be-trusted). | The experiment passes and the owner asks for it |
| Questions | Written by the reader from a selected gap, using an editable template. | Writing questions becomes the obstacle |
| Reminders | None in the proof of concept. Neutral email for both groups in the pilot. | |

**Rejected.** Next.js with Supabase adds a second language, a second vendor and access rules to maintain. Cloudflare Workers with D1 leaves authentication to us. A Telegram bot has cheap reminders, but it keeps private notes in a third party's chat. A transcription service costs little, but it adds a recording screen, stored audio and another company that hears the reader. A self-managed server costs about the same as Fly.io and adds the operating system to look after.

## Retelling

### What a retelling is compared with

The reference is a list of key points. It exists before the retelling, is prepared without sight of it, and stays hidden until the reader submits.

| Material | Permitted reference |
| --- | --- |
| Kubernetes lesson | The official documentation of that topic, with version, section and attribution |
| Commercial course or video | The reader's own notes, or other permitted material |
| Purchased book | The reader's own notes and key points written independently |
| Open or public-domain text | The text itself, with attribution |

The application does not accept the text of a commercial chapter, a transcript or slides, not even for one request. It never uses a model's memory of a book as the reference, because the model could invent both the chapter and the score. So a score always says what it covers: the reader's notes, or the official topic. It does not claim to cover a whole commercial chapter.

In the proof of concept a reference has exactly six points. Each has an identifier, one essential claim and a place to reread. The operator loads it with a command, so the reader does not see it first. Later references may have six to twelve points.

### The score

| Label | Weight | Rule |
| --- | ---: | --- |
| Recalled | 1 | The essential meaning is there without a material error. Other words are fine. |
| Partial | 0.5 | A meaningful part is there and something essential is missing. |
| Missing | 0 | The retelling says nothing about it. |
| Contradicted | 0 | The reader says something materially incompatible. This wins over partial, unless the reader clearly corrects themselves. |

Coverage is `100 × (recalled + 0.5 × partial) / points`, rounded to a whole percent. The page calls it **recall coverage** and shows the points beside it, for example "67% · 4 of 6 points". It is not a percentage of correctness: a retelling can leave things out without being wrong, so contradictions are always named separately. Claims outside the reference are not judged.

A donut shows the number of points in each of the four labels, with the coverage in the middle. The same breakdown is written out in words.

| Coverage | Advice |
| --- | --- |
| Below 60% | Reread the relevant section before writing questions |
| 60–79% | Reread the parts with gaps |
| 80% or more | Go on to the quiz; no general reread |
| Any contradiction | Check that point, whatever the total |

These limits are product rules to try out. They have no proven educational value.

The submitted text and reference are frozen. A second attempt is a new record. The reader can correct a label or flag an unfair point. Keep the original label. Exclude a point only after explicit confirmation showing the revised denominator. Excluded points remain visible separately and contribute neither to the weighted total nor to the denominator, donut or advice. Show no score until all included points have labels. If no points remain, show “No scorable points” without a percentage or recommendation. Compare scores across attempts only when the reference and included points are the same.

### Writing by hand

A retelling can be spoken, typed or written by hand on paper. From the local calendar day after the first submitted retelling in the application, offer one optional invitation to close the source and write what the reader remembers on paper. Stop offering it when the reader submits or dismisses it, or when scheduled practice ends. The reference stays hidden until submission. The submitted image is frozen and the attempt is marked as a repeat. A handwritten retelling does not settle a quiz question, count as practical use or change any scheduled date.

After any retelling, show the verified reference statement and rereading location for every included point marked partial, missing or contradicted. An excluded point is shown separately and is not presented as a correction. The application does not judge spelling, grammar or handwriting.

A handwritten attempt contains one photo or screenshot of one page written by the reader. Accept JPEG or PNG up to 10 MB and 30 million pixels, which covers the 24-megapixel photos that recent iPhones take by default. Check the actual image format and dimensions before fully decoding it. Apply the orientation, reduce the long side to at most 2,000 pixels without enlarging smaller images, and re-encode without metadata. Show the processed image for confirmation before submission so the reader can replace an unreadable photo. Store only the processed image in the database. Serve it through an authenticated owner-only endpoint with `Cache-Control: private, no-store`.

We do not promise that writing by hand works better than speaking or typing. Repeated studies of note-taking found small and unreliable differences. It is a second way to recall the same material.

### Can the score be trusted?

The first version does not need a model: the reader labels the points. Before any automatic assessment, one experiment runs outside the application. It uses one six-point reference and three Russian retellings: an accurate paraphrase, an incomplete one, and one with a confident factual error such as a reversed condition. At least one is a real retelling by the owner, who labels all three before seeing a model's answer. The same model setup then assesses each text three times.

It passes when all of these hold:

- at least five of six labels match the owner's on every run;
- every planted contradiction is found;
- Every label except **Missing** has a nonempty verbatim excerpt from the retelling that supports the judgement. The owner checks that the evidence supports the label. Missing points require no excerpt.
- the scores of one text differ by at most half a point, and the advice stays the same.

Start with Claude Haiku 5.5. Try Claude Sonnet 5.6 on the same texts only if it fails. Passing allows a provisional assessor whose every judgement the reader can correct. It proves nothing about grading in general.

## Learning items and the quiz

A learning item holds the reader's note, a question, an answer key and, where it makes sense, a small practical task. Up to three items are approved together as one practice set. Any number of drafts can wait without a schedule.

The reader checks each question and key against the cited source before approving it. If an approved question turns out to be wrong, the reader withdraws it, and it produces no further reviews.

The quiz asks for a written answer, or an explicit "I couldn't recall". Only then does it show the key, the source and the practical task, and the reader rates the answer:

- **Remembered**: the essential behavior or steps are there without a material error.
- **Partial**: some essential points are missing or wrong.
- **Missed**: no answer, or the reader would act on a wrong understanding.

There are no multiple-choice questions. The Kubernetes administrator exam consists of tasks on a command line, and recognizing an answer says little about doing the task.

## Data

| Record | Holds |
| --- | --- |
| `Challenge` | Source kind, title, optional reading stage, goal, time zone, available weekdays, local practice time, time budget, start date, and an optional prepared reference with its scope, version, attribution and points |
| `Retelling` | How it was made (spoken, typed or handwritten), submitted text or one processed image, and the reader-confirmed transcript when automatic handwriting assessment is used, time, a frozen copy of the reference, the original labels, the reader's corrections and the way it was assessed |
| `LearningItem` | Note, optional lesson or timestamp, skill name, cue, question, answer key, optional task and its check, source link and version, the retelling and point it came from, approval date, withdrawal |
| `RecallAttempt` | Learning item, local date, answer and rating; one completed rating per item and local date |
| `PracticeEntry` | Learning item, local date, status, setting, situation, intended action, prediction, action taken, observed result, whether a prompt came first, whether help was used, whether the objective was reached |

One challenge per account is enough for the proof of concept. A book challenge with one idea is the same thing with a single learning item. A `PracticeEvent` record appears when a reader can move a single event. There is no table for courses, question banks, audio, model runs or skills.

## Date rules

These rules live in one Python module that has no database or web code. What is due today is computed from the records, so nothing has to run at midnight. Each learning item follows them on its own.

| Subject | Rule |
| --- | --- |
| Day 0 | The local date on which the practice set is approved, in the time zone the reader chose. Saving a source or submitting a retelling does not start the schedule. In the pilot, day 0 is the date of enrollment and assignment, and a late approval does not move it. |
| Day number | The difference between local calendar dates in the challenge's time zone, which never changes. Travel, device settings and daylight-saving changes do not renumber days. |
| Availability | The reader selects at least one weekday and a local practice time. Each selected weekday in days 1–13 is one planned opportunity. The reader sees the actual dates before approving. |
| Base reviews | For each of days 1, 3 and 7, take the first selected weekday on or after it. Drop dates after day 13 and merge equal dates. |
| Overdue reviews | On an available day, an item is due if any of its outstanding review dates is today or earlier. An attempt settles every review of that item outstanding on its date. Later base dates do not move. |
| Retries | A rating of **Partial** or **Missed** adds one retry for that item on the next available day after the attempt, through day 13. A retry that meets a review is one question. A day without a visit creates no rating. |
| Quiz and practice size | At most three questions per local date across all visits, each item at most once. On a selected practice date offer one optional practical task, chosen by the reader from eligible items. Additional genuine attempts can still be recorded. |
| End | From the start of day 14 there are no questions, retries, practice prompts or reminders. The diary and the history stay open. |

Three examples that the tests must contain:

- Approval on a Friday, with Monday to Friday available. The reviews for days 1 and 3 both fall on Monday, and each item is asked once.
- One item, every day available. The reader misses day 1, answers **Partial** on day 2 and returns on day 3. The retry and the day-3 review are one question. Remembering it leaves day 7 in place.
- Three items, every day available. On day 1 the reader remembers A, partly remembers B and misses C. Day 2 asks B and C. Day 3 asks all three.

The answer comes before the key. Opening, leaving or refreshing a page never records a rating.

## What counts as practice

Every entry has one status (**Tried**, **No opportunity** or **Skipped**) and, when tried, one setting. Work and lab days are counted separately and never added together.

| Setting | An entry qualifies only when its current status is **Tried** and it has all of these |
| --- | --- |
| **Work** | A real work situation and its local date, a specific boundary case, a prediction made before checking, and the observed result |
| **Lab** | A local date and starting state, an intended task, the effect expected before checking, an action really performed in a practice environment the reader may use, and the result the reader checked |
| **Rehearsal** | Never qualifies |

A wrong prediction or a failed task still counts as an attempt. A quiz answer, a command that was never run, and watching the instructor do it do not count. Only work entries count in the engineering pilot.

- Count distinct qualifying local dates from the corrected entries, from day 1. Day 0 is setup. Entries may describe an earlier date, never a future one, and no planned opportunity has to exist on that date.
- **Day 14 counts.** Prompts have stopped, but a real use on day 14 belongs to the second week (days 8–14). Days 15–29 are the separate window for continued use.
- Keep **No opportunity**, **Skipped** and no entry at all apart.
- Record whether a prompt came before the use, with **Unknown** as a choice. Never infer independent use from an unopened reminder.
- Show retelling, recall, lab use and work use separately. There is no combined score.

## Privacy, recovery and deletion

- Every reader page requires a login, and a reader can reach only their own records. Repeated failed logins are slowed down.
- Retellings, notes, answers and diary text appear neither in Django admin nor in application logs or error output. There is no analytics and no third-party script. The public repository holds fictional examples only.
- The application receives no audio. Whether speech is processed on the device or by its maker depends on the device, and the page says so.
- Credentials, kubeconfig files, private cluster details and raw terminal output do not belong in the application, in a prompt or in the repository. Neither do real exam questions.
- The operator can technically read the database. The privacy notice for invited readers says so.
- Fly.io takes one snapshot of the volume a day and keeps it for five days. The operator also uses SQLite's online backup facility to make a consistent, encrypted copy outside the Machine's volume before each deployment and before the last independent copy expires while any real reader data is stored. Each copy is deleted after five days. A disk failure can lose everything written since the latest usable snapshot or copy. The owner accepts this risk for the proof of concept and reviews it before inviting readers.
- Deleted records disappear from the live database immediately. Older snapshots and copies expire after five days. From the first invited reader on, the operator keeps a private deletion list outside the volume, containing only the record type, stable identifier and deletion date for each deleted entry, learning item, challenge, retelling or account. Before returning a restored database to service, repeat all applicable deletions. Remove list items when every backup that could contain the deleted records has expired. Apply the same rule to pilot evaluation records.

## Later, and only then

| When | What is added |
| --- | --- |
| After the owner's run, if the owner asks for it and the experiment passes | Optional automatic assessment with prior consent, bounded requests and a shared spending limit. Handwriting first goes through transcription and reader confirmation without hints. The confirmed text is then assessed like any other retelling. Manual assessment remains available throughout. |
| After the owner's run, if it earns more work | Each newly activated item gets its own day 0. Its scheduled activity ends at the earlier of the start of its day 14 and the start of the optional exam date. The daily limit remains three questions across all items and visits, oldest outstanding review first. |
| Before other readers | Moving, skipping and pausing events, changing a cue, export, deletion, the privacy notice |
| Before the pilot | Email reminders from a small process on the same Machine, at most one per challenge and local date, with a delivery record; a verified sending domain; the comparison group; assessments and blind scoring |
| Not planned | Importing video, audio, transcripts or books, connecting to a cluster, exam simulation and readiness scores, an adaptive scheduling library, a cross-book map, the spending exercise from *A Dog Called Money*, a billing platform |

Moving or skipping an event affects that event alone and leaves recall dates unchanged. A pause hides prompts without extending the challenge, and resuming brings back at most one due review of each item. Changing a cue asks the reader to confirm the revised action and keeps the original note.
