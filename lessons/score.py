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
    def coverage(self) -> int:
        """Percent, a partial point counts half, halves are rounded up."""
        points = sum(len(getattr(self, label)) for label in LABELS)
        weight = 2 * len(self.recalled) + len(self.partial)
        return (100 * weight + points) // (2 * points)

    @property
    def is_low(self) -> bool:
        return self.coverage < 60

    @property
    def study_again(self) -> list[str]:
        return self.partial + self.missing

    @property
    def donut(self) -> str:
        """The colours of a CSS conic-gradient."""
        points = sum(len(getattr(self, label)) for label in LABELS)
        parts, end = [], 0
        for label in LABELS:
            start, end = end, end + len(getattr(self, label))
            if end > start:
                sides = f"{360 * start / points:.1f}deg {360 * end / points:.1f}deg"
                parts.append(f"var(--{label}) {sides}")
        return ", ".join(parts)


def score(points: list[dict]) -> Score | None:
    """None until every point has a label."""
    if not points or not all(point["label"] for point in points):
        return None
    return Score(
        *([p["text"] for p in points if p["label"] == label] for label in LABELS)
    )
