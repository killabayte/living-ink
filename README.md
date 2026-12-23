# Живые чернила (Living Ink)

> **Early stage.** The [system design](docs/SYSTEM-DESIGN.md) describes the first version. The skill map and the practice plans are earlier ideas and are on hold. The application so far saves lessons with photographed notes and key points, and compares a retelling with them.

**Write it down, retell it, see what you missed.**

Living Ink is a proposed SaaS for people who learn from books, courses and videos. The reader makes notes by hand, photographs them, and names the key points. Then they retell the chapter or lesson from memory, by voice or by typing, and see which points came back, which are missing and which conflict with their notes. They study the gaps and retell it again. Applying the knowledge is the fourth step, and how it should work is still open.

*A line to test with readers* — “Turn what you read into who you become.”

## Earlier ideas for applying a book

| Book | A moment in a developer's day | A question to revisit a month later |
| --- | --- | --- |
| [The Pragmatic Programmer](docs/MVP.md#the-pragmatic-programmer) | Before running a check on a change, predict how one unusual input will behave. Compare the prediction with what actually happens. | When did you catch an assumption without a reminder? |
| [A Dog Called Money](docs/MVP.md#a-dog-called-money) | At an ordinary personal checkout, pause to notice what prompted the decision and whether you had planned it. | Where else did you notice that cue on your own? |

A proposed [skill map](docs/CONCEPT.md#skill-map) brings examples from different books together. A reader could see that they remember a testing technique, used it on three separate days and have yet to try it in code review.

## First decision

The first version has notes and retelling only, and the project owner is its only reader. They use it for two weeks with real lessons and then choose the next step. The quiz, the practice exercises and the pilot with other readers are on hold.

| Document | What to review |
| --- | --- |
| [System design](docs/SYSTEM-DESIGN.md) | What the first version does, on which components, where it runs, and the rules for the score and privacy |
| [Later](docs/LATER.md) | Rules worked out for the quiz, practice and automatic assessment, on hold |
| [Concept and skill map](docs/CONCEPT.md) | How several books can support one skill, how readers choose the next exercise and [what to brainstorm](docs/CONCEPT.md#design-questions-for-the-next-session) |
| [MVP and pilot](docs/MVP.md) | Two worked schedules, sample cards, evidence of practice, the comparison group and decision thresholds |
| [Market research](docs/MARKET-RESEARCH.md) | Nine alternatives, possible differentiation, pricing hypotheses and reasons to stop or continue |

The exercises are original examples. The project is independent of the named authors and publishers.

## Run it locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). It fetches Python 3.13 if you do not have it.

```bash
export LIVING_INK_DEBUG=1
uv run python manage.py migrate
uv run python manage.py create_reader yourname
uv run python manage.py runserver
```

Open http://127.0.0.1:8000 and sign in. There is no public registration: the operator creates every account with `create_reader`. After five failed attempts for the same username within 15 minutes, sign-in is blocked until the oldest of those attempts expires. A successful sign-in clears the count.

Run the checks:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
docker build --tag living-ink . && scripts/smoke.sh living-ink
```

Without `LIVING_INK_DEBUG=1` the application runs in production mode and does not start until these are set:

| Variable | Meaning |
| --- | --- |
| `LIVING_INK_SECRET_KEY` | A long random value, kept secret |
| `LIVING_INK_HOSTS` | Host names the application answers to, separated by commas |
| `LIVING_INK_DATABASE` | Path of the SQLite file, on storage that survives a restart |

In production mode the application expects a proxy that ends HTTPS and sets `X-Forwarded-Proto`. It must not be reachable in any other way.
