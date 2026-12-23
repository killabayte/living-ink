from dataclasses import dataclass

LABELS = ("recalled", "partial", "missing", "contradicted")


@dataclass(frozen=True)
class Score:
    """The key points of a finished retelling, grouped by label."""

    recalled: list[str]
    partial: list[str]
    missing: list[str]
    contradicted: list[str]

    @property
    def points(self) -> int:
        return sum(len(getattr(self, label)) for label in LABELS)

    @property
    def weight(self) -> int:
        return 2 * len(self.recalled) + len(self.partial)

    @property
    def coverage(self) -> int:
        """Percent, a partial point counts half, halves are rounded up."""
        return (100 * self.weight + self.points) // (2 * self.points)

    @property
    def tenths(self) -> int:
        """How many full 10% are recalled, before the percentage is rounded."""
        return 5 * self.weight // self.points

    @property
    def is_low(self) -> bool:
        return self.coverage < 60

    @property
    def study_again(self) -> list[str]:
        return self.partial + self.missing

    @property
    def focus(self) -> str | None:
        """The one point to start with next time."""
        return next(iter(self.contradicted + self.missing + self.partial), None)

    @property
    def donut(self) -> str:
        """The colours of a CSS conic-gradient."""
        parts, end = [], 0
        for label in LABELS:
            start, end = end, end + len(getattr(self, label))
            if end > start:
                sides = f"{360 * start / self.points:.1f}deg {360 * end / self.points:.1f}deg"
                parts.append(f"var(--{label}) {sides}")
        return ", ".join(parts)


def score(points: list[dict]) -> Score | None:
    """None until every point has a label."""
    if not points or not all(point["label"] for point in points):
        return None
    return Score(
        *([p["text"] for p in points if p["label"] == label] for label in LABELS)
    )
