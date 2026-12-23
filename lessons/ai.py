"""The AI reads notes, writes key points and checks a retelling, see config.ai."""

import base64
import json
import os
import subprocess
import tempfile
import threading
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils.translation import get_language, get_language_info, gettext_noop
from django.utils.translation import gettext as _

from lessons import youtube
from lessons.models import MAX_POINTS, MIN_POINTS, Lesson, Retelling

SECONDS = 120
PROMPTS = Path(__file__).parent / "prompts"
INSTRUCTIONS = PROMPTS / "instructions.txt"
ENVIRONMENT = "PATH HOME USER CLAUDE_CONFIG_DIR CODEX_HOME".split()
LIMIT = ("usage limit", "hit your")
SIGNED_OUT = ("401", "sign in again", "/login")
# Both commands are made for programming. The model only has to read and answer once
# here, so tools and long instructions are left out. This reduces input tokens.
FEATURES_OFF = (
    "fast_mode shell_tool unified_exec multi_agent apps plugins hooks memories "
    "browser_use computer_use image_generation"
).split()
TEXTS_OFF = (
    "skills.include_instructions include_permissions_instructions "
    "include_environment_context include_apps_instructions "
    "include_collaboration_mode_instructions"
).split()
CHANGED = gettext_noop(
    "The lesson was changed while the AI was working. Your own labels are saved. "
    "Try again."
)
UNPROVEN = "The AI’s evidence could not be verified. Choose a label."

one_call = threading.Lock()


class AIError(Exception):
    """Says to the reader why there is no answer. Nothing was changed."""


def ask(prompt: str, data: dict, answer: dict, photos=(), *, failed: str) -> dict:
    """Send one prompt with its data and photos, return the answer as JSON."""
    if not one_call.acquire(blocking=False):
        raise AIError(_("The AI is already working. Wait and try again."))
    try:
        text = (PROMPTS / prompt).read_text() + json.dumps(data, ensure_ascii=False)
        account = settings.AI.account
        through = through_claude if account == "Claude" else through_codex
        with tempfile.TemporaryDirectory(prefix="living-ink-") as name:
            # Only this macOS account can open the folder.
            found, message = through(text, answer, photos, Path(name))
        if found is not None:
            return found
        # The message can hold private text, so it is only recognised here.
        message = message.lower()
        if any(words in message for words in LIMIT):
            failed = _(
                "You’ve reached your %(account)s usage limit. Try again later."
            ) % {"account": account}
        elif any(words in message for words in SIGNED_OUT):
            failed = _("Sign in to %(account)s and try again.") % {"account": account}
    except (OSError, subprocess.TimeoutExpired, ValueError, LookupError):
        pass
    finally:
        one_call.release()
    raise AIError(failed)


def run(command: list[str], text: str, folder: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        input=text,
        capture_output=True,
        text=True,
        timeout=SECONDS,
        cwd=folder,
        # Without the secret key of this application, and without an API key: then
        # Claude would send a bill instead of using the reader's subscription.
        env={name: os.environ[name] for name in ENVIRONMENT if name in os.environ},
    )


def through_claude(text, answer, photos, folder) -> tuple[dict | None, str]:
    command = [settings.AI.program, "--print", f"--model={settings.AI.code}"]
    command += ["--effort=high", "--tools", "", "--safe-mode", "--strict-mcp-config"]
    command += ["--no-session-persistence", "--verbose"]
    command += ["--input-format=stream-json", "--output-format=stream-json"]
    command += ["--system-prompt", INSTRUCTIONS.read_text()]
    command += ["--json-schema", json.dumps(answer)]
    content = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": base64.b64encode(photo).decode(),
            },
        }
        for photo in photos
    ]
    content.append({"type": "text", "text": text})
    message = {"type": "user", "message": {"role": "user", "content": content}}
    result = run(command, json.dumps(message) + "\n", folder)
    last = json.loads(result.stdout.splitlines()[-1])
    if result.returncode or last["is_error"]:
        return None, str(last["result"])
    return last["structured_output"], ""


def through_codex(text, answer, photos, folder) -> tuple[dict | None, str]:
    (folder / "answer.json").write_text(json.dumps(answer))
    command = [settings.AI.program, "exec", f"--model={settings.AI.code}"]
    command += ["--config=model_reasoning_effort=high"]
    command += ["--config=web_search=disabled"]
    command += [f"--config=features.{name}=false" for name in FEATURES_OFF]
    command += [f"--config={name}=false" for name in TEXTS_OFF]
    command += [f"--config=model_instructions_file={INSTRUCTIONS}"]
    command += ["--ignore-user-config", "--ignore-rules", "--ephemeral"]
    command += ["--skip-git-repo-check", "--sandbox=read-only"]
    command += [f"--output-schema={folder / 'answer.json'}"]
    for number, photo in enumerate(photos, start=1):
        path = folder / f"page-{number}.jpg"
        path.write_bytes(photo)
        command.append(f"--image={path}")
    result = run([*command, "-"], text, folder)
    if result.returncode:
        return None, result.stderr
    return json.loads(result.stdout), ""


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
WRITTEN = shape(
    knowledge={"type": "string", "enum": KNOWLEDGE},
    points={"type": "array", "items": STRING},
)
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


def different(texts: list[str], points=()) -> list[str]:
    """The texts on one line each, without those already among the points."""
    known, found = {plain(point) for point in points}, []
    for text in texts:
        if plain(text) and plain(text) not in known:
            known.add(plain(text))
            found.append(" ".join(text.split()))
    return found


def words_of(lesson: Lesson) -> str | None:
    """What the AI has to read, because it cannot know every video."""
    return youtube.subtitles(lesson.link) if lesson.link else None


def write_points(lesson: Lesson, content: str | None) -> list[str]:
    """Save and return key points for a lesson that has none, if the AI knows it."""
    failed = _(
        "The AI could not check your retelling. The retelling is saved. Try again."
    )
    data = {
        "kind": lesson.kind,
        "source": lesson.source,
        "part": lesson.title,
        "content": content,
        "language": get_language_info(get_language())["name"],
    }
    answer = ask("write-points.txt", data, WRITTEN, failed=failed)
    try:
        known, points = answer["knowledge"] == "well", different(answer["points"])
    except (AttributeError, KeyError, TypeError):
        raise AIError(failed) from None
    if not known:
        return []
    if not MIN_POINTS <= len(points) <= MAX_POINTS:
        raise AIError(failed)
    same = Lesson.objects.filter(
        pk=lesson.pk,
        kind=lesson.kind,
        source=lesson.source,
        title=lesson.title,
        link=lesson.link,
        key_points="",
    )
    if not same.update(key_points="\n".join(points)):
        raise AIError(_(CHANGED))
    return points


def read_notes(points: list[str], photos: list[bytes]) -> tuple[list[str], list[dict]]:
    """Return new key points and doubts about statements in the notes."""
    failed = _("The AI could not read your notes. Try again with clearer photos.")
    free = MAX_POINTS - len(points)
    data = {"existing_points": points, "available_slots": free}
    answer = ask("read-notes.txt", data, NOTES, photos, failed=failed)
    try:
        additions = different(answer["additions"], points)
        doubts = [
            {
                "page": doubt["page"] if 1 <= doubt["page"] <= len(photos) else None,
                "statement": doubt["statement"],
                "reason": doubt["reason"],
            }
            for doubt in answer["doubts"]
        ]
    except (AttributeError, KeyError, TypeError):
        raise AIError(failed) from None
    return additions[:free], doubts[:3]


def occurs(quote: str, *texts: str) -> bool:
    return bool(plain(quote)) and any(plain(quote) in plain(text) for text in texts)


def check(retelling: Retelling, content: str | None) -> tuple[dict[int, dict], dict]:
    """Return a label for each open point, and how well the author was understood."""
    failed = _(
        "The AI could not check your retelling. Your own labels are saved. "
        "Try again or label by hand."
    )
    text, points = retelling.text, [point["text"] for point in retelling.points]
    still_open = [n for n, point in enumerate(retelling.points) if not point["label"]]
    data = {
        "kind": retelling.lesson.kind,
        "source": retelling.lesson.source,
        "part": retelling.lesson.title,
        "content": content,
        "points": [{"id": n, "text": point} for n, point in enumerate(points)],
        "to_label": still_open,
        "retelling": text,
    }
    answer = ask("check-retelling.txt", data, CHECKED, failed=failed)
    try:
        labels = read_labels(answer["assessments"], still_open, text)
        return labels, read_understanding(answer["view"], [text, *points])
    except (AttributeError, KeyError, TypeError, ValueError):
        raise AIError(failed) from None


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
    """Fill in the missing labels, never touch one that is there. Save the judgement.

    The first retelling of a lesson without key points needs a call before that. It
    does not contain the retelling, or the points would follow what the reader said.
    """
    lesson = retelling.lesson
    content = words_of(lesson)
    if not retelling.points:
        points = lesson.points or write_points(lesson, content)
        pending = [{"text": point, "label": ""} for point in points]
        # Another tab can have finished the same check in the meantime.
        same = Retelling.objects.filter(
            pk=retelling.pk,
            points=[],
            lesson__kind=lesson.kind,
            lesson__source=lesson.source,
            lesson__title=lesson.title,
            lesson__link=lesson.link,
            lesson__key_points=lesson.key_points or "\n".join(points),
        )
        if not same.update(points=pending):
            raise AIError(_(CHANGED))
        retelling.points = pending
    labels, understanding = {}, {"knowledge": "not"}
    if retelling.points:
        labels, understanding = check(retelling, content)
    with transaction.atomic():
        saved = Retelling.objects.select_related("lesson").filter(pk=retelling.pk)
        saved = saved.first()
        if saved is None:  # deleted while the AI was working
            return
        now = saved.lesson
        if (now.kind, now.source, now.title, now.link) != (
            lesson.kind,
            lesson.source,
            lesson.title,
            lesson.link,
        ):
            raise AIError(_(CHANGED))
        if [p["text"] for p in saved.points] != [p["text"] for p in retelling.points]:
            raise AIError(_(CHANGED))
        for number, point in enumerate(saved.points):
            if not point["label"]:
                point.update(labels.get(number, {}))
        saved.understanding = understanding | {
            "kind": now.kind,
            "source": saved.lesson.source,
            "part": saved.lesson.title,
            "link": saved.lesson.link,
            "model": settings.AI.name,
            "from_video": bool(content),
            "no_subtitles": bool(lesson.link) and not content,
        }
        saved.save(update_fields=["points", "understanding"])
