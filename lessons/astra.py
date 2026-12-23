"""Astra reads notes and checks a retelling, through the reader's own Codex login."""

import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils.translation import gettext as _

from lessons.models import MAX_POINTS, Retelling

SECONDS = 120
PROMPTS = Path(__file__).parent / "prompts"
# Codex is made for programming. Astra only has to read and answer once here, so
# its tools and its long instructions are left out. This reduces input tokens.
FEATURES_OFF = (
    "fast_mode shell_tool unified_exec multi_agent apps plugins hooks memories "
    "browser_use computer_use image_generation"
).split()
TEXTS_OFF = (
    "skills.include_instructions include_permissions_instructions "
    "include_environment_context include_apps_instructions "
    "include_collaboration_mode_instructions"
).split()
UNPROVEN = "Astra’s evidence could not be verified. Choose a label."

one_call = threading.Lock()


class AstraError(Exception):
    """Says to the reader why there is no answer. Nothing was changed."""


def ask(prompt: str, data: dict, answer: dict, photos=(), *, failed: str) -> dict:
    """Send one prompt with its data and photos, return the answer as JSON."""
    if not one_call.acquire(blocking=False):
        raise AstraError(
            _("Astra is already working. Wait for it to finish and try again.")
        )
    try:
        with tempfile.TemporaryDirectory(prefix="living-ink-") as name:
            folder = Path(name)  # only this macOS account can open it
            (folder / "answer.json").write_text(json.dumps(answer))
            command = [settings.CODEX, "exec", "--model=gpt-6.3-astra"]
            command += ["--config=model_reasoning_effort=high"]
            command += ["--config=web_search=disabled"]
            command += [f"--config=features.{name}=false" for name in FEATURES_OFF]
            command += [f"--config={name}=false" for name in TEXTS_OFF]
            instructions = PROMPTS / "instructions.txt"
            command += [f"--config=model_instructions_file={instructions}"]
            command += ["--ignore-user-config", "--ignore-rules", "--ephemeral"]
            command += ["--skip-git-repo-check", "--sandbox=read-only"]
            command += [f"--output-schema={folder / 'answer.json'}"]
            for number, photo in enumerate(photos, start=1):
                path = folder / f"page-{number}.jpg"
                path.write_bytes(photo)
                command.append(f"--image={path}")
            result = subprocess.run(
                [*command, "-"],
                input=(PROMPTS / prompt).read_text()
                + json.dumps(data, ensure_ascii=False),
                capture_output=True,
                text=True,
                timeout=SECONDS,
                cwd=folder,
                # Without the secret key of this application.
                env={
                    name: os.environ[name]
                    for name in ("PATH", "HOME", "CODEX_HOME")
                    if name in os.environ
                },
            )
        if result.returncode == 0:
            return json.loads(result.stdout)
        # Codex's own message can hold private text, so it is only recognised here.
        message = result.stderr.lower()
        if "usage limit" in message:
            failed = _(
                "You’ve reached your Codex usage limit. Astra changed nothing. "
                "Try again later."
            )
        elif "401 unauthorized" in message or "sign in again" in message:
            failed = _("Sign in to Codex and try again. Astra changed nothing.")
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    finally:
        one_call.release()
    raise AstraError(failed)


def shape(**fields) -> dict:
    """A JSON schema for an object with exactly these fields."""
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


STRING, NUMBER = {"type": "string"}, {"type": "integer"}
NOTES = shape(
    additions={"type": "array", "items": STRING},
    doubts={
        "type": "array",
        "items": shape(page=NUMBER, statement=STRING, reason=STRING),
    },
)
KNOWLEDGE = ["well", "roughly", "not"]
CHECKED = shape(
    assessments={
        "type": "array",
        "items": shape(
            id=NUMBER,
            label={"type": "string", "enum": Retelling.Label.values},
            quote=STRING,
            reason=STRING,
        ),
    },
    view=shape(
        knowledge={"type": "string", "enum": KNOWLEDGE},
        author=STRING,
        verdict=STRING,
        corrections={"type": "array", "items": shape(said=STRING, meant=STRING)},
        question=STRING,
    ),
)


def plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def read_notes(points: list[str], photos: list[bytes]) -> tuple[list[str], list[dict]]:
    """Return new key points and doubts about statements in the notes."""
    failed = _(
        "Astra could not read your notes. Nothing was changed. "
        "Try again or enter the key points by hand."
    )
    free = MAX_POINTS - len(points)
    data = {"existing_points": points, "available_slots": free}
    answer = ask("read-notes.txt", data, NOTES, photos, failed=failed)
    try:
        known, additions = {plain(point) for point in points}, []
        for text in answer["additions"]:
            if plain(text) and plain(text) not in known:
                known.add(plain(text))
                additions.append(" ".join(text.split()))
        doubts = [
            {
                "page": doubt["page"] if 1 <= doubt["page"] <= len(photos) else None,
                "statement": doubt["statement"],
                "reason": doubt["reason"],
            }
            for doubt in answer["doubts"]
        ]
    except (AttributeError, KeyError, TypeError):
        raise AstraError(failed) from None
    return additions[:free], doubts[:3]


def occurs(quote: str, *texts: str) -> bool:
    return bool(plain(quote)) and any(plain(quote) in plain(text) for text in texts)


def check(retelling: Retelling) -> tuple[dict[int, dict], dict]:
    """Return a label for each open point, and how well the author was understood."""
    failed = _(
        "Astra could not check your retelling. Your own labels are saved. "
        "Try again or label by hand."
    )
    text, points = retelling.text, [point["text"] for point in retelling.points]
    still_open = [n for n, point in enumerate(retelling.points) if not point["label"]]
    data = {
        "source": retelling.lesson.source,
        "part": retelling.lesson.title,
        "points": [{"id": n, "text": point} for n, point in enumerate(points)],
        "to_label": still_open,
        "retelling": text,
    }
    answer = ask("check-retelling.txt", data, CHECKED, failed=failed)
    try:
        labels = read_labels(answer["assessments"], still_open, text)
        return labels, read_understanding(answer["view"], [text, *points])
    except (AttributeError, KeyError, TypeError, ValueError):
        raise AstraError(failed) from None


def read_labels(assessments: list, still_open: list[int], text: str) -> dict:
    found = {}
    for one in assessments:
        label, quote, reason = one["label"], one["quote"].strip(), one["reason"]
        if one["id"] in found or label not in Retelling.Label.values:
            raise ValueError
        if not reason.strip():
            raise ValueError
        missing = label == Retelling.Label.MISSING
        proven = not quote if missing else occurs(quote, text)
        found[one["id"]] = (
            {"label": label, "quote": quote, "reason": reason}
            if proven
            else {"label": "", "quote": "", "reason": UNPROVEN}
        )
    if sorted(found) != still_open:
        raise ValueError
    return found


def read_understanding(view: dict, texts: list[str]) -> dict:
    if view["knowledge"] not in KNOWLEDGE:
        raise ValueError
    if view["knowledge"] == "not":
        return {"knowledge": "not"}
    if not all(view[name].strip() for name in ("author", "verdict", "question")):
        raise ValueError
    corrections = [
        {"said": one["said"].strip(), "meant": one["meant"]}
        for one in view["corrections"]
        if one["meant"].strip() and occurs(one["said"], *texts)
    ]
    names = ("knowledge", "author", "verdict", "question")
    return {name: view[name] for name in names} | {"corrections": corrections[:3]}


def check_retelling(retelling: Retelling) -> None:
    """Fill in the missing labels, never touch one that is there. Save the judgement."""
    lesson = retelling.lesson
    labels, understanding = check(retelling)
    with transaction.atomic():
        saved = Retelling.objects.select_related("lesson").filter(pk=retelling.pk)
        saved = saved.first()
        if saved is None:  # deleted while Astra was working
            return
        if (saved.lesson.source, saved.lesson.title) != (lesson.source, lesson.title):
            raise AstraError(
                _(
                    "The lesson was changed while Astra was working. Your own labels "
                    "are saved. Try again."
                )
            )
        for number, point in enumerate(saved.points):
            if not point["label"]:
                point.update(labels.get(number, {}))
        saved.understanding = understanding | {
            "source": saved.lesson.source,
            "part": saved.lesson.title,
        }
        saved.save(update_fields=["points", "understanding"])
