# Живые чернила (Living Ink)

> **Early stage.** The [system design](docs/SYSTEM-DESIGN.md) describes the first version. The skill map and the practice plans are earlier ideas and are on hold. The application so far saves lessons, takes photographed notes and compares a retelling with key points. On the owner's Mac, an AI model writes the key points, checks the retelling and judges how well the author was understood. Books stand on a shelf and fill with colour as their chapters are remembered.

**Write it down, retell it, see what you missed.**

Living Ink is a proposed SaaS for people who learn from books, courses and videos. The reader names a chapter or pastes a link to a video, and can photograph handwritten notes. Then they retell it from memory, by voice or by typing, and see which key points came back, which are missing and which they got wrong. They study the gaps and retell it again. Applying the knowledge is the fourth step, and how it should work is still open.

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
| [Later](docs/LATER.md) | Rules worked out for hosting, the quiz and practice, on hold |
| [Concept and skill map](docs/CONCEPT.md) | How several books can support one skill, how readers choose the next exercise and [what to brainstorm](docs/CONCEPT.md#design-questions-for-the-next-session) |
| [MVP and pilot](docs/MVP.md) | Two worked schedules, sample cards, evidence of practice, the comparison group and decision thresholds |
| [Market research](docs/MARKET-RESEARCH.md) | Nine alternatives, possible differentiation, pricing hypotheses and reasons to stop or continue |

The exercises are original examples. The project is independent of the named authors and publishers.

## Run it on your Mac

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). It fetches Python 3.13 if you do not have it. Then, in this folder:

```bash
./start
```

The first start asks for a name and a password and prints the address. `Ctrl+C` stops the application. To update, run `git pull` and start again.

**On your phone.** `./start phone` also opens the application to the Wi-Fi the Mac is in, prints the address for the phone, and keeps the Mac awake while it runs. Closing the lid can still put it to sleep. The connection is not encrypted, so use this only in your trusted home Wi-Fi and stop it before you change networks. Use a password that you use nowhere else and a private browser tab, and sign out when you are done.

**AI.** Sign in to the [`claude` command](https://code.claude.com/docs/en/setup), and Opus 5.6 checks your retellings through your Claude subscription. Paste a YouTube link or name a book and its chapters, retell it, and press "Check with AI". For the first retelling of a lesson the AI also writes the key points. It uses the subtitles of the video. Without them it relies on its memory, so name the author and the chapters exactly. It labels each point, explains the label, and suggests up to three things to reconsider. It can be wrong. You can change every label. "Read my notes with AI" takes key points from photos of your notes and points out statements that look wrong. The page says what is sent and to which company. Without the command there are no AI buttons, and you type the key points yourself.

To try another model, name it at the start: `LIVING_INK_MODEL=sonnet ./start`. The others are `astra`, `terra` and `luna`, which use the [`codex` command](https://learn.chatgpt.com/docs/codex/cli) and your Codex allowance.

**Your data** is in `~/Library/Application Support/Living Ink/`, not in this folder: the database, a secret key and `backups/`. Only your macOS account can open it.

**Backups.** Initial setup makes no backup. After that, the first start of each day makes a checked copy. A start with pending migrations always makes a checked copy before applying them. One copy covers both cases. The last five copies are kept. Nothing is copied while the application keeps running, so the newest copy can be days old. The copies are on the same disk: if the Mac is lost or breaks, they are gone too. Now and then copy the newest file from `backups/` to an encrypted external disk. Do not copy the database itself while the application runs.

**Restore a backup.** Stop the application, then put the present database and the key aside and copy the backup into its place:

```bash
(
    set -e
    cd "$HOME/Library/Application Support/Living Ink"
    mkdir before-restore
    cp backups/CHOSEN-FILE.sqlite3 before-restore/replacement
    for file in living-ink.sqlite3 living-ink.sqlite3-wal \
                living-ink.sqlite3-shm living-ink.sqlite3-journal secret-key
    do
        if [ -e "$file" ]; then
            mv "$file" before-restore/
        fi
    done
    mv before-restore/replacement living-ink.sqlite3
    echo "Restore complete."
)
```

Run `./start` only after you see `Restore complete.` Check your lessons, photos and retellings. The new key signs out every browser. Everything written after the backup is missing, records you deleted since then are back and have to be deleted again, and an older password may apply. When all is well, delete the folder `before-restore`.

**Forgotten password.** `./start manage changepassword NAME`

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

The texts in the code are English. The Russian ones are in `config/locale/ru/LC_MESSAGES/django.po`. After changing a text, install GNU gettext, run these commands and commit both files:

```bash
uv run python manage.py makemessages --locale ru --no-obsolete --no-wrap --add-location file --ignore .venv --ignore tests
uv run python manage.py compilemessages --locale ru --ignore .venv
```

Without `LIVING_INK_DEBUG=1` the application does not start until these are set. `./start` sets them for you.

| Variable | Meaning |
| --- | --- |
| `LIVING_INK_SECRET_KEY` | A long random value, kept secret |
| `LIVING_INK_HOSTS` | Host names the application answers to, separated by commas |
| `LIVING_INK_DATABASE` | Path of the SQLite file, on storage that survives a restart |

`LIVING_INK_TIME_ZONE`, such as `Europe/Berlin`, sets the time zone of dates on the pages. Without it they are in UTC. `./start` takes it from the Mac.

`LIVING_INK_HOME=1` is the mode of `./start`. Debug is off and plain HTTP is allowed. With neither home mode nor debug enabled, the application expects a proxy that ends HTTPS and sets `X-Forwarded-Proto`, and must not be reachable in any other way.
