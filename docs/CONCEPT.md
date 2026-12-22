# From a reading note to a repeatable skill

[Overview](../README.md) · [System design](SYSTEM-DESIGN.md) · [Pilot design](MVP.md) · [Market research](MARKET-RESEARCH.md)

> **Concept draft.** The skill map, interactions and examples are proposals for a design brainstorm. The team still needs to test them with readers. This page describes the journey of a book reader. The [system design](SYSTEM-DESIGN.md) decides what the first version contains and which rules it follows. It also covers courses, videos and retelling from memory.

## The reader's problem

A reader can explain a useful idea on Sunday and still miss the moment to use it on Monday. We suspect two things get in the way. The reader has to remember the idea at the right moment and decide what to do in that particular situation. Either can fail independently.

Start with engineers who read practical nonfiction, make small changes several times a week and already take notes. Their work offers recurring opportunities to try one behavior. Whether they want a separate service for this is an open question.

## One reader, one change

An engineer is partway through [*The Pragmatic Programmer*](https://pragprog.com/titles/tpp20/the-pragmatic-programmer-20th-anniversary-edition/) by David Thomas and Andrew Hunt. The reader wants to catch mistaken assumptions earlier. All notes, prompts and outcomes below are fictional examples written for this concept.

| Moment | What the reader sees or does |
| --- | --- |
| Sign up | Create a private account. Enter the title, choose **Still reading**, pick workdays and allow five minutes per session. |
| Write a note | “I tend to assume the usual input. I want to predict one unusual case before running a check.” Choose **Before my first check on a change** as the cue. |
| Approve the plan | Edit the proposed task and schedule short practice events. The calendar shows the next two weeks. Optional reminders come with the pilot. |
| Recall | With the note hidden, answer “What would you decide before checking a boundary case?” Reveal the reader's answer key and mark **Remembered**, **Partial** or **Missed**. |
| Act | On the next real change, name one boundary input, predict what will happen and compare that prediction with the observed result. |
| Reflect | “I expected an empty list. The check returned an error. I clarified the expected behavior.” Record the date, context, action and observation in private. |
| Adapt | If the reader missed the cue, move the event to the next likely change. If the prompt was too broad, narrow it to a single input. A missed recall brings the card back sooner. |
| Revisit | After two weeks, try an unfamiliar case. Later, look back for examples of using the same routine after the reminders stopped. |

**An example card back** might read “Choose one input at the edge of normal use and write down the outcome I expect before checking.” The reader edits this key. An unexpected result can still be a successful application.

### While reading or after finishing

- **Still reading.** Start from the idea encountered today. Keep later notes parked until this challenge ends. The service never assumes the reader has reached a particular chapter.
- **Finished.** Reconstruct one useful idea from memory, check it against personal notes and select the next real opportunity to apply it. If the idea is vague, ask “When would you have used this last week?” before suggesting a task.

The same note can lead to different tasks. A developer predicts a boundary result before running a local check. A reviewer privately identifies a missing case before reading the proposed tests. The pilot uses the developer version so the comparison stays interpretable.

## A personal routine outside work

An adult developer finishes Bodo Schäfer's [*A Dog Called Money*](https://www.jaicobooks.com/shop/business/personal-finance/a-dog-called-money/) and wants to notice routine spending decisions. The [second MVP walkthrough](MVP.md#a-dog-called-money) explores the same product flow outside work. It would have its own evaluation.

- **Reader's note** — “I want to notice what prompts an unplanned purchase.”
- **Recall card** — “What will I look for the next time I reach checkout?” The reader's key is to identify the trigger and whether the decision was planned.
- **Practice event** — At the next ordinary checkout, pause briefly. Later, mark the trigger category and whether the pause happened. There is no right purchase decision.
- **Weekly reflection** — Which situation made the pause easiest to remember? Pick one cue to try again. Track the number of separate occasions.

This exercise concerns awareness only. It requires no amounts, merchant names, account connections, savings targets or recommendations about spending, investing or borrowing.

## What progress means

Show three independent observations. A reader can remember the idea, use it regularly, or demonstrate it in a new situation. A single score would hide which part needs attention.

| Observation | Useful next step |
| --- | --- |
| The reader recalls the idea but logs no attempts | Ask whether the situation occurred. Change the cue or shrink the action. |
| The reader applies the idea but forgets the wording | Keep the practice. Rewrite the card in the reader's language. |
| The reader repeats the action across weeks | Try a new situation, turn off prompts and check again later. |

## Skill map

**What should I practice next, given everything I have read?** A reader might have notes from four engineering books and still find the same assumption slipping into each change. The map would let them follow that one skill across books.

The reader gives a skill a verb and an observable outcome, then attaches notes to it. One note can support several skills. Several notes can point to the same skill. These are illustrative connections a reader might make. They do not describe an official curriculum for any book.

```mermaid
flowchart LR
    PP["The Pragmatic Programmer"] --> Predict["Predict a boundary result"]
    RF["Refactoring"] --> Predict
    RF --> Dup["Check whether duplicated rules agree"]
    CC["Clean Code"] --> Dup
    PP --> Retry["Predict what a retry will do"]
    DD["Designing Data-Intensive Applications"] --> Retry
```

A reader who adds a note from *Refactoring* to **Predict a boundary result** can see earlier attempts from *The Pragmatic Programmer*. The new note adds another way to practice. It does not create another completed attempt.

### What a reader might see

The examples below are fictional. Each skill has its own history. A reader can inspect any entry and correct it.

| Skill | Recall | Reported practice | Use in a new setting | Suggested next step |
| --- | --- | --- | --- | --- |
| Predict a boundary result | Recalled unaided on day 7 | Days 2, 5 and 9 on local changes | No review example yet | Predict a missing boundary case before looking at a colleague's tests |
| Check whether duplicated rules agree | Partial recall on day 3 | No opportunity yet | Unknown | Schedule the next attempt when two similar rules appear |
| Notice a decision cue | Recalled unaided on day 7 | Paused at checkout on days 3 and 8 | Paused at a renewal notice on day 19 without an app reminder | Decide whether another reminder would help |

A card answer records recall. A dated report records an attempt. A separate exercise can show how a reader handles an unfamiliar scenario. Keep that exercise distinct from an actual unprompted use. Show dates and whether a prompt was involved whenever the reader knows. Leave missing evidence marked **Unknown**. Avoid inferring mastery or skill loss from gaps.

### Smallest useful test

1. **During the pilot**, show the guided group a private list with one active skill, its note, recall history, distinct practice days and the next planned event. Let the reader rename the skill and correct, export or delete its records.
2. **After the day-30 check**, show a paper prototype with two books and a shared skill. Ask the reader to attach a second note, find the last real use and choose a next action. Compare it with a list organized by book, alternating which view people try first. Record whether they find the right attempt unaided, how long it takes and whether they count it twice.
3. **If the map helps**, try a longer history across challenges. Let readers confirm suggested links, split unrelated skills and undo merges. Count an event once even if two notes refer to it. Deleting a note removes its link. Deleting an attempt updates every view of that attempt.

A visual graph, automatic skill matching and optional checks on days 60 and 90 are ideas for later tests. A reader who returns to practice another skill would give us a reason to explore ongoing access across books.

## Design questions for the next session

| Question to brainstorm | What to put in front of readers |
| --- | --- |
| Should the first screen ask for a title, a goal or the next situation? | Try two entry paths and time how long it takes to approve a useful task. |
| When should a prompt appear? | Compare a calendar slot with a cue chosen by the reader, such as opening a code review. Ask what would interrupt focused work. |
| How much detail makes an attempt useful? | Compare a quick choice with a one-line reflection. Ask what the reader would feel comfortable saving. |
| Which view makes the next action clearer? | Compare the skill list, a timeline and a graph using the same sample history. Ask readers to explain why an exercise was suggested. |
| What should happen after a missed opportunity? | Let readers try rescheduling, reducing the action or taking a break. Check that they can distinguish no opportunity from forgetting. |

A future GitHub or IDE integration could offer a prompt during a review, with the developer's explicit permission. First simulate that moment manually. The initial prototype needs no account connection or access to anyone's code.

## Content boundaries

The only required source is a short note the reader wrote and has the right to use. The title provides context. Original exercise templates supply the structure. A title alone cannot generate a claimed account of the author's advice.

Keep notes and reflections private. Use publisher pages for bibliographic facts. Record source, permitted use and attribution before adding any licensed or public-domain material. Exclude book scans, copied passages, chapter reconstructions and shared decks based on protected text. Readers can edit, export or delete their own material.

The longer-term aim is a habit the reader can sustain independently. A completed challenge is only an early signal.
