# Живые чернила (Living Ink)

> **Early stage.** The [system design](docs/SYSTEM-DESIGN.md) describes the first version. The skill map and the practice plans are earlier ideas and are on hold.

**Write it down, retell it, see what you missed.** [Website](https://killabayte.github.io/living-ink/) ·
[Guide](https://killabayte.github.io/living-ink/guide.html) ·
[Інструкція](https://killabayte.github.io/living-ink/uk/guide.html) ·
[Инструкция](https://killabayte.github.io/living-ink/ru/guide.html)

Living Ink is a free, open-source application for the Mac that helps people remember what they learn from books, courses and videos. The reader names a chapter or pastes a video link and can add photos of handwritten notes. Then they retell the material from memory, by typing or dictating. Living Ink shows which key points they recalled, which they missed and which they got wrong. The library can remind them when to review a chapter. A hosted version and ways to help readers apply what they learn are still open design questions.

*A line to test with readers* — “Turn what you read into who you become.”

## What works today

- **Lessons.** The reader can save a book chapter, a course lesson or a video and add photos of handwritten notes.
- **Retelling.** The reader types or dictates a retelling from memory and sees which key points they recalled, missed or got wrong. They can assess the retelling themselves or correct the AI’s assessment.
- **AI, only on request.** The AI can write key points, check a retelling, assess how well the reader understood the author and read photographed notes. For a retelling check, Living Ink sends the lesson details, key points, retelling and any available video subtitles. To read notes, it sends the photos and any saved key points. The selected model determines whether the data goes to Anthropic or OpenAI.
- **Library.** Books, courses and channels stand on a shelf. A brass plate on each shows how many of the added chapters the reader has mastered. Below the shelf, a card suggests what to do next.
- **Experience.** The reader progresses through six levels. Each chapter contributes up to 10 experience points (XP) for the best retelling. A successful review after at least 7 days can earn a bonus of 3 XP. After at least 30 days, the total bonus for that chapter can rise to 5 XP.
- **My study.** The reader can collect 12 things by retelling chapters and reaching new levels. Each one, from a quill to a typewriter or a globe, appears in an illustration of a reader at a desk. The study shows how to earn the rest.
- **Deleting.** Lessons, retellings and photos can be deleted one by one or several at once.

## Earlier ideas for applying a book

| Book | A moment in a developer's day | A question to revisit a month later |
| --- | --- | --- |
| [The Pragmatic Programmer](docs/MVP.md#the-pragmatic-programmer) | Before running a check on a change, predict how one unusual input will behave. Compare the prediction with what actually happens. | When did you catch an assumption without a reminder? |
| [A Dog Called Money](docs/MVP.md#a-dog-called-money) | At an ordinary personal checkout, pause to notice what prompted the decision and whether you had planned it. | Where else did you notice that cue on your own? |

A proposed [skill map](docs/CONCEPT.md#skill-map) brings examples from different books together. A reader could see that they remember a testing technique, used it on three separate days and have yet to try it in code review.

## First decision

The first version focuses on notes and retelling. The project owner is its only reader. They use it for two weeks with real lessons and then choose the next step. The quiz, the practice exercises and the pilot with other readers are on hold.

| Document | What to review |
| --- | --- |
| [System design](docs/SYSTEM-DESIGN.md) | What the first version does, on which components, where it runs, and the rules for the score and privacy |
| [Later](docs/LATER.md) | Rules worked out for hosting, the quiz and practice, on hold |
| [Concept and skill map](docs/CONCEPT.md) | How several books can support one skill, how readers choose the next exercise and [what to brainstorm](docs/CONCEPT.md#design-questions-for-the-next-session) |
| [MVP and pilot](docs/MVP.md) | Two worked schedules, sample cards, evidence of practice, the comparison group and decision thresholds |
| [Market research](docs/MARKET-RESEARCH.md) | Nine alternatives, possible differentiation, pricing hypotheses and reasons to stop or continue |

The exercises are original examples. The project is independent of the named authors and publishers.

## Run it on your Mac

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and, for the AI, sign in to the [`claude` command](https://code.claude.com/docs/en/setup). Then:

```bash
git clone https://github.com/killabayte/living-ink.git ~/living-ink
cd ~/living-ink
./start
```

`./start phone` makes Living Ink accessible over your Mac’s Wi-Fi network. The connection is not encrypted. Use this mode only on a trusted home network, use a password you don’t use anywhere else, and press `Ctrl+C` to stop Living Ink before changing networks. Sign out when you’re done. The [guide](https://killabayte.github.io/living-ink/guide.html) goes through the first lesson step by step, on a phone and on a computer. It also covers notes, dictation, labels, deleting, other models and what to do when something doesn't work.

**Your data** is in `~/Library/Application Support/Living Ink/`, not in this folder: the database, a secret key and `backups/`. Only your macOS account can open it.

**Backups.** Initial setup makes no backup. After that, the first start of each day makes a checked copy. A start with pending migrations always makes a checked copy before applying them. One copy covers both cases. The last five copies are kept. Nothing is copied while the application keeps running, so the newest copy can be days old. The copies are on the same disk: if the Mac is lost or breaks, they are gone too. Now and then copy the newest file from `backups/` to an encrypted external disk. Do not copy the database itself while the application runs.

**Restore a backup.** The [guide](https://killabayte.github.io/living-ink/guide.html#restore) has the commands. They put the present database aside, so you can check the restored one first.

## Develop

```bash
export LIVING_INK_DEBUG=1
uv run python manage.py migrate
uv run python manage.py create_reader yourname
uv run python manage.py runserver
```

Open http://127.0.0.1:8000 and sign in. There is no public registration. After five failed attempts for the same username within 15 minutes, sign-in is blocked until the oldest of those attempts expires. A successful sign-in clears the count.

Run the checks:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
docker build --tag living-ink . && scripts/smoke.sh living-ink
```

Write application text in English. The Ukrainian and Russian translations are in `config/locale/uk/LC_MESSAGES/django.po` and `config/locale/ru/LC_MESSAGES/django.po`. With GNU gettext installed, run the first command below, update both `django.po` files, then run the second command. Commit both `django.po` files and both compiled `django.mo` files.

```bash
uv run python manage.py makemessages --locale uk --locale ru --no-obsolete --no-wrap --add-location file --ignore .venv --ignore tests
uv run python manage.py compilemessages --locale uk --locale ru --ignore .venv
```

The website is in `site/`. English pages are at the root, Ukrainian pages in `uk/` and Russian pages in `ru/`. Update all three languages together. The files in `en/` redirect old English URLs. After merging, publish the site with `make publish-site`.

Without `LIVING_INK_DEBUG=1` the application does not start until these are set. `./start` sets them for you.

| Variable | Meaning |
| --- | --- |
| `LIVING_INK_SECRET_KEY` | A long random value, kept secret |
| `LIVING_INK_HOSTS` | Host names the application answers to, separated by commas |
| `LIVING_INK_DATABASE` | Path of the SQLite file, on storage that survives a restart |

`LIVING_INK_TIME_ZONE`, such as `Europe/Berlin`, sets the time zone of dates on the pages. Without it they are in UTC. `./start` takes it from the Mac.

`LIVING_INK_HOME=1` is the mode of `./start`. Debug is off and plain HTTP is allowed. With neither home mode nor debug enabled, the application expects a proxy that ends HTTPS and sets `X-Forwarded-Proto`, and must not be reachable in any other way.
