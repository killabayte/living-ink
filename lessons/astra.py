"""Astra reads notes and checks a retelling, through the reader's own Codex login."""

import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

from django.conf import settings
from django.db import transaction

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
            "Astra is already working. Wait for it to finish and try again."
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
            failed = (
                "You’ve reached your Codex usage limit. Astra changed nothing. "
                "Try again later."
            )
        elif "401 unauthorized" in message or "sign in again" in message:
            failed = "Sign in to Codex and try again. Astra changed nothing."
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
ASSESSMENTS = shape(
    assessments={
        "type": "array",
        "items": shape(
            id=NUMBER,
            label={"type": "string", "enum": Retelling.Label.values},
            quote=STRING,
            reason=STRING,
        ),
    },
)


def plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def read_notes(points: list[str], photos: list[bytes]) -> tuple[list[str], list[dict]]:
    """Return new key points and doubts about statements in the notes."""
    failed = (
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
            {name: doubt[name] for name in ("page", "statement", "reason")}
            for doubt in answer["doubts"]
            if 1 <= doubt["page"] <= len(photos)
        ]
    except (AttributeError, KeyError, TypeError):
        raise AstraError(failed) from None
    return additions[:free], doubts[:3]


def check(text: str, points: dict[int, str]) -> dict[int, dict]:
    """Return a label with a quote and a reason for each of these points."""
    failed = (
        "Astra could not check your retelling. Your own labels are saved. "
        "Try again or label by hand."
    )
    asked = [{"id": id, "text": point} for id, point in points.items()]
    data = {"retelling": text, "points": asked}
    answer = ask("check-retelling.txt", data, ASSESSMENTS, failed=failed)
    try:
        found = {}
        for one in answer["assessments"]:
            label, quote, reason = one["label"], one["quote"].strip(), one["reason"]
            if one["id"] in found or label not in Retelling.Label.values:
                raise ValueError
            if not reason.strip():
                raise ValueError
            if label == Retelling.Label.MISSING:
                proven = not quote
            else:
                proven = bool(quote) and plain(quote) in plain(text)
            found[one["id"]] = (
                {"label": label, "quote": quote, "reason": reason}
                if proven
                else {"label": "", "quote": "", "reason": UNPROVEN}
            )
        if found.keys() != points.keys():
            raise ValueError
    except (AttributeError, KeyError, TypeError, ValueError):
        raise AstraError(failed) from None
    return found


def label_open_points(retelling: Retelling) -> None:
    """Fill in the labels that are missing, and never touch one that is there."""
    still_open = {
        number: point["text"]
        for number, point in enumerate(retelling.points)
        if not point["label"]
    }
    if not still_open:
        return
    answers = check(retelling.text, still_open)
    with transaction.atomic():
        saved = Retelling.objects.filter(pk=retelling.pk).first()
        if saved is None:  # deleted while Astra was working
            return
        for number, point in enumerate(saved.points):
            if not point["label"]:
                point.update(answers.get(number, {}))
        saved.save(update_fields=["points"])
