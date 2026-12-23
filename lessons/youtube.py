"""The names and the subtitles of a video. YouTube gets nothing but its id."""

import re

import requests
from youtube_transcript_api import YouTubeTranscriptApi

SECONDS = 10
MAX_CHARACTERS = 150_000  # about three hours of speech
LANGUAGES = ("en", "ru", "uk")
LINK = re.compile(
    r"(?:https?://)?(?:(?:www|m|music)\.)?"
    r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:\S*&)?v=|shorts/|live/|embed/))"
    r"([A-Za-z0-9_-]{11})(?:[?&#/]\S*)?"
)


class Session(requests.Session):
    def request(self, *args, **kwargs):
        return super().request(*args, **{"timeout": SECONDS} | kwargs)


def plain_link(text: str) -> str | None:
    """The plain address of the video, or None when the text is no link to one."""
    found = LINK.fullmatch(text)
    return found and f"https://www.youtube.com/watch?v={found[1]}"


def names(link: str) -> tuple[str, str] | None:
    """The channel and the title."""
    try:
        with Session() as session:
            answer = session.get(
                "https://www.youtube.com/oembed", params={"format": "json", "url": link}
            )
            answer.raise_for_status()
            about = answer.json()
            return str(about["author_name"]), str(about["title"])
    except (requests.RequestException, KeyError, TypeError, ValueError):
        return None


def subtitles(link: str) -> str | None:
    """What is said in the video, or None. The text is never stored."""
    try:
        with Session() as session:
            found = YouTubeTranscriptApi(http_client=session).list(link[-11:])
            best = min(found, key=preference)
            text = " ".join(" ".join(part.text for part in best.fetch()).split())
    except Exception:  # YouTube has no official interface, so anything can go wrong
        return None
    return text if 0 < len(text) <= MAX_CHARACTERS else None


def preference(transcript) -> tuple[bool, int]:
    """Written by people first, then the languages the AI most likely needs."""
    language = transcript.language_code[:2]
    rank = LANGUAGES.index(language) if language in LANGUAGES else len(LANGUAGES)
    return transcript.is_generated, rank
