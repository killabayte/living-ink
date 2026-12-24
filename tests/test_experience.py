import re

import pytest
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string

from lessons import experience
from lessons.library import library
from lessons.models import Retelling

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("labels", "corrections", "expected"),
    [
        ("mmm", [], 0),
        ("pmmmmm", [], 0),  # 8.3%
        ("pmmmm", [], 1),
        ("rmp", [], 5),
        ("rrrrrp", [], 9),  # 91.7%
        ("r" * 9 + "ppp", [], 8),  # 87.5% is shown as 88%
        ("r" * 11 + "p", [], 9),  # 95.8% is shown as 96%
        ("rrr", [], 10),
        ("rrr", [{"said": "a", "meant": "b"}], 7),
        ("r" * 9 + "c", [], 7),
        ("rcc", [], 3),
    ],
)
def test_experience_of_one_retelling(tell, labels, corrections, expected):
    found = experience.reward(tell(labels, corrections=corrections))
    assert (found.result, found.pause, found.total) == (expected, 0, expected)
    assert found.before is None and found.days is None and found.is_record


def test_a_retelling_without_ai_counts(tell):
    one = tell("rrr")
    one.understanding = None
    one.save()
    assert experience.reward(one).total == 10


def test_only_a_better_result_adds_experience(tell):
    first, worse = tell("rrmmm"), tell("rmmmm", day=0.1)
    better, same = tell("rrrpm", day=0.2), tell("rrrpm", day=0.3)
    found = [experience.reward(one) for one in (first, worse, better, same)]
    assert [one.gained for one in found] == [4, 0, 3, 0]
    assert [one.total for one in found] == [4, 4, 7, 7]
    assert [one.before for one in found] == [None, 40, 40, 70]
    assert [one.is_record for one in found] == [True, False, True, False]


@pytest.mark.parametrize(
    ("before", "day", "now", "pause"),
    [
        ("rrmmm", 7, "rrrrr", 0),  # not enough before the pause
        ("rmp", 7, "rrrrm", 3),
        ("rmp", 6.99, "rrrrm", 0),
        ("rmp", 7, "rrrpm", 0),  # not enough after it
        ("rrr", 29.99, "rrr", 3),
        ("rrr", 30, "rrr", 5),
        ("rrr", 30, "rrrrrrrrrc", 0),
    ],
)
def test_remembering_after_a_pause(tell, before, day, now, pause):
    tell(before)
    found = experience.reward(tell(now, day=day))
    assert (found.pause, found.days) == (pause, int(day))


def test_the_best_pause_counts_once(tell):
    told = [tell("rrr", day=day) for day in (0, 7, 14, 44, 80)]
    assert [experience.reward(one).pause for one in told] == [0, 3, 0, 2, 0]
    assert experience.reward(told[-1]).total == 15


def test_every_retelling_starts_the_pause_again(tell):
    tell("rrr")
    tell("rrr", day=5)
    assert experience.reward(tell("rrr", day=10)).pause == 0


def test_one_chapter_counts_once(tell, foreign):
    tell("rrr", title="Chapter  One")
    assert experience.reward(tell("rrr", day=1, title="chapter one ")).total == 10
    assert experience.reward(tell("rrr", day=2, title="Chapter Two")).total == 20
    assert experience.reward(tell("rrr", day=3, title="One", kind="video")).total == 30
    other = get_user_model().objects.get(username="other")
    assert experience.reward(tell("rrr", day=4, owner=other)).total == 10


def test_an_unfinished_retelling_changes_nothing(tell):
    tell("rmp")
    open_ = tell("rrr", day=7)
    open_.points[0]["label"] = ""
    open_.save()
    found = experience.reward(tell("rrr", day=8))
    assert (found.result, found.pause, found.days, found.before) == (5, 3, 8, 50)


def test_an_old_result_keeps_what_it_gave(tell):
    first = tell("rmp")
    tell("rrr", day=1)
    assert experience.reward(first).total == 5


@pytest.mark.parametrize(
    ("total", "gained", "key", "missing", "progress"),
    [
        (0, 0, "reader", 10, 0),
        (9, 9, "reader", 1, 90),
        (10, 1, "learner", 25, 0),
        (34, 10, "learner", 1, 96),
        (35, 1, "seeker", 45, 0),
        (82, 6, "scholar", 68, 2),
        (150, 15, "master", 150, 0),
        (299, 0, "master", 1, 99),
        (300, 15, "keeper", 0, 100),
        (900, 15, "keeper", 0, 100),
    ],
)
def test_levels(total, gained, key, missing, progress):
    found = experience.Reward(gained, 0, None, None, True, total)
    assert found.level.key == key
    assert (found.missing, found.progress) == (missing, progress)
    assert (found.next is None) == (key == "keeper")


@pytest.mark.parametrize("level", experience.LEVELS, ids=lambda level: level.key)
@pytest.mark.parametrize("gained", [0, 1])
def test_every_level_has_its_picture(level, gained):
    found = experience.Reward(gained, 0, None, None, True, max(level.start, gained))
    page = render_to_string("lessons/reward.html", {"reward": found})
    assert "<svg" in page and str(level.name) in page
    assert ("Highest level" in page) == (level.key == "keeper")


def test_the_result_page_shows_the_reward(client, tell):
    told = [tell("rrrpm"), tell("rmmmm", day=1), tell("rrrrr", day=8)]
    told[1].points[1]["text"] = "Fish & <chips>"
    told[1].save()
    first, worse, best = (client.get(one.get_absolute_url()).text for one in told)
    assert "For your first retelling" in first and "New thing<" in first
    assert "You earned your first XP for a retelling!" in first
    assert "First retelling with these key points." in worse
    assert "Your best at the time" not in worse
    assert "Start with “Fish &amp; &lt;chips&gt;”" in worse
    assert "For improving from 70% to 100%" in best and "New things<" in best
    assert "You reached Level 2 — Learner." in best
    assert "· Level 2" in best
    told[0].points[0]["label"] = ""
    told[0].save()
    assert 'class="xp"' not in client.get(told[0].get_absolute_url()).text


def test_percentages_are_compared_for_the_same_points_only(client, tell):
    tell("rrrpm")
    other = tell("rrrr", day=1)
    found = experience.reward(other)
    assert (found.before, found.days, found.is_record) == (None, 1, False)
    assert (found.result, found.total) == (3, 10)
    found = experience.reward(tell("rrmmm", day=2))
    assert (found.before, found.is_record, found.gained) == (70, False, 0)
    page = client.get(tell("rmmmm", day=3).get_absolute_url()).text
    assert "Your best at the time was 70%" in page


def test_a_label_cleared_in_another_tab_does_not_break_the_page(tell):
    shown = tell("rrr")
    Retelling.objects.update(points=[{"text": "0", "label": ""}])
    assert experience.reward(shown).total == 10


def keys(retelling):
    return [thing.key for thing in experience.reward(retelling).things]


def test_things_come_once_with_the_retelling_that_earned_them(tell):
    told = [tell("mmm"), tell("rmm", day=1), tell("rrp", day=8), tell("rrr", day=9)]
    assert [keys(one) for one in told] == [[], ["quill"], ["cup"], ["book", "machine"]]
    late = [tell("rrr", day=39), tell("rrr", day=70)]
    assert [keys(one) for one in late] == [["lamp", "clock"], []]


def test_a_teacup_needs_an_earlier_result_with_the_same_points(tell):
    tell("rmm")
    assert keys(tell("rrrr", day=1)) == ["book", "machine"]
    tell("rrmmm", title="Two")
    assert keys(tell("rrrmm", title="Two", day=1)) == []  # 2 XP


def test_a_teacup_can_come_for_the_same_percentage_without_a_mistake(tell):
    tell("rrr", corrections=[{"said": "a", "meant": "b"}])
    assert keys(tell("rrr", day=1)) == ["book", "cup", "machine"]


def test_mastered_chapters_of_one_source_and_of_every_kind(tell):
    good = "rrrrm"
    assert keys(tell(good)) == ["quill"]
    assert keys(tell(good, title="Two", day=1)) == ["book"]
    assert keys(tell(good, title="Three", source="Other", day=2)) == []
    assert keys(tell("rrrpm", title="Three", day=3)) == []  # not mastered
    assert keys(tell(good, title="Three", day=4)) == ["books"]
    assert keys(tell(good, kind="course", day=5)) == ["specs"]
    assert keys(tell(good, kind="video", day=6)) == ["globe"]


def test_five_things_come_with_the_levels(tell):
    found = {}
    for day in range(30):
        shown = experience.reward(tell("rrr", title=str(day), day=day))
        found |= {thing.key: shown.total for thing in shown.things if thing.level}
    assert found == {"book": 10, "specs": 40, "plant": 80, "bow": 150, "view": 300}


def test_deleting_a_retelling_takes_its_things_back(reader, tell):
    tell("rrm")
    best = tell("rrr", title="Two")
    assert library(reader).experience.keys == {"quill", "book", "machine"}
    best.delete()
    assert library(reader).experience.keys == {"quill"}


@pytest.mark.parametrize("thing", experience.THINGS, ids=lambda thing: thing.key)
def test_every_thing_has_its_picture_and_its_outline(thing):
    assert f'id="thing-{thing.key}"' in render_to_string("lessons/things.svg")
    assert f'id="line-{thing.key}"' in render_to_string("lessons/outlines.svg")


def parts(drawing):
    """The names of the parts in a drawing, and those that it uses."""
    names = re.findall(r' id="([^"]+)"', drawing)
    assert len(names) == len(set(names))
    return set(names), set(re.findall(r'(?:href="|url\()#([\w-]+)', drawing))


def test_the_study_shows_only_the_things_of_the_reader(client, tell):
    empty = client.get("/study/").text
    assert (
        "A reader at a desk with a blank sheet of paper." in empty
        and "0 of 12" in empty
    )
    names, used = parts(empty)
    assert used <= names and "study-flourish" in used
    scene = empty.split('class="scene"')[1].split("</svg>")[0]
    assert 'href="#study-quill"' not in scene and 'href="#study-shelf"' not in scene
    tell("rrr")
    page = client.get("/study/").text
    scene = page.split('class="scene"')[1].split("</svg>")[0]
    assert "In the study: notebook, quill, typewriter." in page and "3 of 12" in page
    for key in ("quill", "book", "machine"):
        assert f'href="#study-{key}"' in scene
    assert 'href="#study-lamp"' not in scene and "study-flourish" not in scene
    assert parts(page)[1] <= parts(page)[0]


def test_the_full_study_and_all_reasons_are_drawn():
    every = experience.Experience()
    every.total, every.things = 300, list(experience.THINGS)
    page = render_to_string("lessons/panel.html", {"reward": every})
    names, used = parts(page)
    assert used <= names and "All 12 things" in page
    for thing in experience.THINGS:
        total = thing.level.start if thing.level else 20
        found = experience.Reward(5, 3, 8, 50, True, total, (thing,))
        page = render_to_string("lessons/win.html", {"reward": found})
        names, used = parts(page)
        assert used <= names and f'href="#thing-{thing.key}"' in page
        reason = render_to_string(
            "lessons/reason.html", {"reward": found, "thing": thing}
        ).strip()
        assert reason and reason in page, thing.key
