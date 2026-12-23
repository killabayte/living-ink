# Later · hosting, quiz, practice and automatic assessment

[Overview](../README.md) · [System design](SYSTEM-DESIGN.md) · [Concept](CONCEPT.md) · [Pilot design](MVP.md)

> **On hold since 22 December 2026.** The first version has notes and retelling only. These rules were worked out before that decision and are kept so that nobody has to work them out again. Nothing here is scheduled, and each part is reviewed before it is built. How a reader should apply what they learned is an open question; it may become a paid feature.

## Hosting

If the owner needs access away from home or greater availability, evaluate a DigitalOcean Droplet with persistent local storage for SQLite. The 512 MiB Droplet was listed at US$4 per month on 23 December 2026. Confirm the price, memory requirements, backup arrangements and budget before purchasing. DigitalOcean App Platform does not provide the persistent local filesystem this design requires.

Keep the production container and its smoke test in CI. On 22 December 2026 the container, limited to 256 MB, took 100 uploads near both limits, two at a time. The peak memory of all processes together was 170 MiB in one run and 183 MiB in another. Repeat the measurement before choosing a server size.

## Learning items and the quiz

A learning item holds the reader's note, a question, an answer key and, where it makes sense, a small practical task. Up to three items are approved together as one practice set. Any number of drafts can wait without a schedule.

The reader checks each question and key against the cited source before approving it. If an approved question turns out to be wrong, the reader withdraws it, and it produces no further reviews.

The quiz asks for a written answer, or an explicit "I couldn't recall". Only then does it show the key, the source and the practical task, and the reader rates the answer:

- **Remembered**: the essential behavior or steps are there without a material error.
- **Partial**: some essential points are missing or wrong.
- **Missed**: no answer, or the reader would act on a wrong understanding.

There are no multiple-choice questions. The Kubernetes administrator exam consists of tasks on a command line, and recognizing an answer says little about doing the task.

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

## Automatic assessment

A model could read the photographed notes, propose key points and label a retelling. The reader agrees before anything is sent to a provider, corrects the text read from a photo before it is used, and can always label by hand. Requests are bounded and share a monthly spending limit.

### Can the score be trusted?

The first version does not need a model: the reader labels the points. Before any automatic assessment, one experiment runs outside the application. It uses one six-point reference and three Russian retellings: an accurate paraphrase, an incomplete one, and one with a confident factual error such as a reversed condition. At least one is a real retelling by the owner, who labels all three before seeing a model's answer. The same model setup then assesses each text three times.

It passes when all of these hold:

- at least five of six labels match the owner's on every run;
- every planted contradiction is found;
- Every label except **Missing** has a nonempty verbatim excerpt from the retelling that supports the judgement. The owner checks that the evidence supports the label. Missing points require no excerpt.
- the scores of one text differ by at most half a point, and the advice stays the same.

Start with Claude Haiku 5.5. Try Claude Sonnet 5.6 on the same texts only if it fails. Passing allows a provisional assessor whose every judgement the reader can correct. It proves nothing about grading in general.
