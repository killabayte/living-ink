# Developer MVP · Two 14-day practice plans

[Overview](../README.md) · [System design](SYSTEM-DESIGN.md) · [Reader journey](CONCEPT.md) · [Market research](MARKET-RESEARCH.md)

> **Draft for design brainstorming.** Both walkthroughs, the screens and the success thresholds are provisional. This page covers the engineering routine from a book, for invited readers and the pilot. The owner's own first run uses a course and is described in the [system design](SYSTEM-DESIGN.md), which also settles the implementation, the date rules and what counts as practice. See also the [open design questions](CONCEPT.md#design-questions-for-the-next-session).

**Decision to make** — Does guided practice lead more readers to use one idea repeatedly than their own note and the same scheduled reminders? All sample sizes, prices, intervals and thresholds below are proposals. This is a plan for a future trial.

## Smallest usable version

Start with a developer who wants to catch assumptions before shipping a change. The first pilot uses [The Pragmatic Programmer](#the-pragmatic-programmer). [A Dog Called Money](#a-dog-called-money) shows how the same developer could practice a personal routine outside work in a separate program. Test the second design independently. Keep its results out of the engineering scorecard.

Use one original exercise template for each walkthrough. A facilitator can prepare the first plans with permission. The reader approves every practice prompt. The rehearsal needs no reminders.

| Step | Proposed behavior |
| --- | --- |
| Account and goal | Sign in to an account the operator created, set a time zone and enter a book title, reading stage, original note, goal, likely cue, available days and time budget. Allow one active challenge. |
| Plan and calendar | Preview and edit a recall question, answer key and small action. Schedule local practice events. In the MVP, move, skip or pause an event. In the pilot, offer both groups one optional reminder per chosen day with neutral text. |
| Today's card | Request an answer before revealing the key. Start reviews on days 1, 3 and 7. A partial or missed answer adds a retry on the next available day through day 13. Merge duplicates and never stack missed cards. The [date rules](SYSTEM-DESIGN.md#date-rules) are exact. |
| Practice log | Offer **Tried**, **No opportunity** and **Skipped**. An engineering entry needs a date, a real situation, a boundary case, a prediction made before checking and the observed result to count. The reader can report an unexpected outcome. |
| Progress | Show a [one-skill view](CONCEPT.md#skill-map) with the source note, recall attempts, distinct practice days, missed opportunities and the next event. Allow corrections, export and deletion. |

Test the flow once across a missed day and a time-zone change. A rescheduled event must leave prior attempts intact and produce at most one reminder. Deletion must cancel future events.

**Outside this version** — a book catalog, full-text ingestion, generated summaries, open-ended coaching, native apps, two-way calendar sync, repository access, financial integrations, social challenges, leaderboards, a cross-book graph, automatic skill matching and automated billing.

### Build order

The owner's [proof of concept](SYSTEM-DESIGN.md#what-we-build-first) comes first and does not wait for the interviews. It builds the parts below that a course and a book share. The 14 days of practice start separately for each participant.

| Stage | Deliverable | How to check it |
| --- | --- | --- |
| Proof of concept | Approved questions and tasks, a two-week calendar, spaced review, a private diary and a history for each item | Replay a missed day, a retry, an edited entry and the end of day 14, also for a book challenge with one item. The diary counts one day once, and prompts stop. |
| MVP | Movable events, changes to the cue, export, deletion and a privacy notice | Changing the cue keeps the original note and past attempts. Five readers try the flow. |
| Pilot | The comparison path, optional reminders, assessments and blind scoring | Both groups get the same diary, assessment and reminders. |

A partial or missed recall brings the card back sooner. In the MVP, readers can change the cue or reduce the action themselves. Offering a different setting after repeated use is a possible pilot intervention. The proof of concept and MVP do not classify contexts or recommend new exercises automatically.

## The Pragmatic Programmer

**Developer pilot.** A developer is halfway through [*The Pragmatic Programmer*](https://pragprog.com/titles/tpp20/the-pragmatic-programmer-20th-anniversary-edition/) by David Thomas and Andrew Hunt. They are about to simplify two functions that enforce the same limit. Their private note reads “I assume the two rules agree. I want to test the edge before I change either one.”

**Target skill** · Predict what will happen at a boundary, run a check and compare the observed result with the prediction. The developer chooses a five-minute workday slot before their first local check. The calendar title can simply be “Practice”.

**Example card**

- **Front** — Two functions accept values up to a limit. What could reveal a difference between them?
- **Back, after an attempt** — Pick the limit itself. State what each function should do at that value, then run each check and compare. A wrong prediction can reveal a useful difference.

The schedule illustrates one possible path. Move practice to the next suitable work item if the opportunity does not arise.

| Day | What the developer does | What Living Ink records or asks |
| --- | --- | --- |
| 0 | Choose **Still reading**, save the note, set the cue and approve the plan. | Ask how often the developer used this routine last week. |
| 1 | Answer the card from memory. Rehearse on an invented example. | Reveal the key. Record recall separately from workplace use. |
| 2 | Find a real change, such as the two similar rules. Write a prediction before running the first check. | Ask what actually happened and whether the two results agreed. |
| 3 | Recall the routine again. If the behavior is understood and a refactor is appropriate, make a small change and repeat the check. | Record a new attempt only if the reader made and tested a prediction that day. |
| 4–6 | Apply the routine to another change, such as an empty collection or a limit of zero. | If no change is available, move the event. If the task is too broad, narrow it to one input. |
| 7 | Attempt the recall card and review the first week's diary. | Ask which cue worked. Show distinct practice days alongside missed opportunities. |
| 8–10 | Try a different context, such as a code review. Predict an outcome before inspecting a test or running an authorized local check. | Ask how the outcome was checked. Record an untested suggestion as a rehearsal. |
| 11–13 | Try again on a different work item with fewer hints. | Ask whether the reader initiated the check before seeing a prompt. |
| 14 | Recall the routine and solve a fresh case before opening any notes. | Score memory and use in an unfamiliar case separately. End practice prompts. |
| 15–29 | Continue normal work. The diary remains available without reminders. | Send no exercises or practice notifications. |
| 30 | Describe any use since day 14 before seeing a hint. | Ask for dates, context and outcomes. Offer a private review of the skill history. |

**Example private entry** · Day 2, local change. “I expected both rules to accept the exact limit. One rejected it. I checked the intended behavior before combining them.” The service needs no branch name, diff, test output, customer data or access to a repository.

## A Dog Called Money

**Separate design exercise.** The same adult developer has finished Bodo Schäfer's [*A Dog Called Money*](https://www.jaicobooks.com/shop/business/personal-finance/a-dog-called-money/). A promotion sometimes takes them straight to checkout. Their note reads “I want to notice what drew me here before I decide.”

**Target skill** · Pause at an ordinary decision point, identify the cue and recall whether the decision was planned. The reader chooses a private check-in after the event. A fictional rehearsal is always available. The exercise never requires a purchase, a change in spending or disclosure of a decision.

**Example card**

- **Front** — An app you use at home displays a limited-time upgrade. What two things could you notice before deciding?
- **Back, after an attempt** — Name the cue that caught your attention and whether you had already planned to consider the upgrade. Either answer is valid.

| Day | What the reader does | What Living Ink records or asks |
| --- | --- | --- |
| 0 | Choose **Finished**, reconstruct the idea in their own words and select a familiar cue. | Preview a neutral calendar event. Give the reader the option to disable notifications. |
| 1 | Answer the card and rehearse a fictional example. | Record recall only. Hide the answer until the reader tries. |
| 2–3 | At the next naturally occurring decision, try a short pause. Recall the card again on day 3. | Ask for a date, a broad cue category, whether the reader paused and whether the decision was planned. |
| 4–6 | If the cue was easy to miss, choose an earlier moment, such as opening a checkout screen. | Let the reader mark **No opportunity**. Never suggest making a purchase to create one. |
| 7 | Recall the routine, then look back at the week. | Ask where a pause felt easiest. Show opportunities and actual pauses separately. |
| 8–10 | Try the same pause in a different setting, such as a routine renewal notice, if one appears. | Ask whether the reader noticed the cue in time. Keep the outcome private. |
| 11–13 | Try recognizing the cue before opening the card. | Record whether a reminder was involved. Offer a fictional exercise when there was no opportunity. |
| 14 | Recall the routine and describe what to notice in a new fictional situation. | Score recall and the scenario separately. End prompts. |
| 15–29 | Go about ordinary life. Make a private note only if useful. | Leave the diary available without sending practice prompts. |
| 30 | Recall any unprompted pauses and the situations in which they occurred. | Ask which cue was useful and whether to keep, change or retire the routine. |

**Example private entry** · Day 3, promotion. “I paused before deciding and noticed I had no prior plan.” A dated pause with an identified cue and planning status counts as an attempt regardless of the eventual decision. A missed pause can still guide the next exercise.

For this separate test, record opportunity days, including days when the cue was missed. Report how many readers had an opportunity in both weeks. Among those readers, count how many described a qualifying pause in each week. At day 30, report who described at least one unprompted pause in days 15–29. Show missing responses and lack of opportunity separately. A scenario rehearsal never counts as real use.

**Privacy boundary** · Use broad categories such as promotion, routine or other. Avoid amounts, merchants, account details, receipts and purchase outcomes. The exercise measures awareness only. It gives no personalized financial advice and has no savings target.

## Questions to resolve before building

- Can readers explain the suggested action in their own words and edit it before scheduling?
- Does the first screen work better as one card for today or as a two-week calendar?
- Can readers record an attempt in a few seconds without sharing work or financial details?
- When a reader remembers a card but misses the real moment, should the next step change the cue, reduce the task or let them pause?
- Can readers tell when a skill entry came from a rehearsal, a prompted attempt or independent use?

Try the engineering workflow with paper sketches before the rehearsal. See the [interaction questions](CONCEPT.md#design-questions-for-the-next-session). The comparison below tests the engineering routine only.

## Validate the developer pilot in stages

1. **Interview 10 developers who read practical nonfiction.** Ask for the last idea they tried to apply, the moment they missed and what they did with their notes. Run the interviews while the proof of concept is being built, and walk through the flow on paper once. Record a positive interview result if at least six describe a concrete missed opportunity in the past month and at least five agree to try the workflow. Otherwise revisit the audience.
2. **Rehearse with five readers.** Have each pick a cue, predict a result and schedule a check without coaching. Aim for four to do so in five minutes. Fix unclear tasks before recruiting a fresh pilot cohort.
3. **Run a directional comparison.** Enroll 30 adult engineers who expect at least three relevant work opportunities per week and do not already use the routine consistently. Record the previous week's frequency. Randomly assign 15 per group, balancing prior use where possible.
4. **Follow up with both groups.** Collect the same short diary and assessments. Ask participants who stopped what got in the way. Complete the day-30 assessment before showing the cross-book map or offering a paid challenge.

### Fair comparison

Both groups choose their own note about checking assumptions, define the same target behavior and select a reminder schedule on day 0, the date of enrollment and assignment. Record baseline use before assignment. Day 1 is the next local calendar day. Schedule enrollment so that day 1 is an available day for the participant. A late approval of the plan does not move day 0. Freeze the enrollment time zone for analysis.

- **Guided group** receives recall cards, an editable action at the chosen cue and feedback on what to try next.
- **Comparison group** receives its own note and the same in-app calendar. It receives no guided cards or task adaptation.

Both groups can choose the same neutral email reminders at the same cadence. The pilot therefore tests what guidance adds to a note with reminders. It does not test one reminder channel against another.

Give both groups an identical private diary. Count reports from this diary for both groups. A guided practice entry goes into that same diary once. Neither opening a reminder nor answering a card qualifies as practice. Collect a neutral diary check on days 7 and 14. Stop all practice prompts at the start of day 14. A real use on day 14 still counts. On day 30, ask about use during days 15–29 before showing any hint.

### What counts

A qualifying report identifies a real work situation, the boundary case and prediction made before checking, and the observed outcome. A reader might report “On an export change I expected zero rows to produce an empty file. The result included a header.” A check mark alone fails. Count at most one qualifying day per participant per local date. Exclude rehearsals and assessment exercises. These are structured self-reports.

Use a separate, unseen test on day 14 before any review. Ask the reader to recall the routine unaided, then present a new situation such as a booking window closing at midnight. Score recall as a pass if the reader names both prediction and comparison with observation. Score transfer separately if the reader proposes a relevant boundary input and a specific expected result. Have a reviewer who cannot see group assignment score de-identified answers with consent.

## Scorecard and decisions

Count each person once per measure. Use all 15 assigned participants in each relevant group as the denominator, even if they never start. Treat missing evidence as no demonstrated success, show missing counts separately and also report results among respondents. Report raw counts and percentage-point differences for comparisons.

| Measure | Numerator | Provisional signal |
| --- | --- | --- |
| **Repeated application by day 14** (primary) | People with qualifying reports on at least three distinct days, including one in days 1–7 and one in days 8–14 | At least 6 of 15 guided and at least 3 more people than in comparison |
| Activation | Guided readers who approve a plan and attempt a card by the end of day 1 | At least 10 of 15 |
| Week-one product retention | Guided readers who attempt a card or record a qualifying action on days 6–8, excluding assessment activity | At least 7 of 15 |
| Day-14 recall and transfer | People passing each unaided test, reported separately by group | At least 8 of 15 guided on each test. Check both against comparison |
| Continued use at day 30 | People reporting unprompted use on at least two distinct days in days 15–29, with context and outcome | At least 4 of 15 guided and more than comparison |

**Next decision.** Advance to a larger trial only if repeated application and continued use meet both criteria in their rows. If recall improves alone, revise cues and task size. If people use the skill while product visits fall, test a one-off challenge. If the simple reminder matches the guided group on both behavioral measures, stop expanding features and revisit the premise.

These gates guide investment in the next test. With 15 people per group, one person moves a rate by roughly 6.7 percentage points. A result here cannot establish causality with confidence, lasting habit formation or product–market fit.

## Payment experiment

Make the first challenge free. After follow-up, offer all 15 guided participants a second facilitated challenge for **US$9 once**, with explicit terms and no renewal. Count actual purchases within seven days. Three purchases would justify another price test. Record offer reach, refunds and minutes of facilitation separately. If repeat demand emerges, test a monthly subscription for ongoing practice across books. A survey response or checkout click does not count as a sale.

## Failure modes to watch

| Risk | Mitigation or diagnostic |
| --- | --- |
| Participants report what they think we want | Include missed opportunities, accept unexpected outcomes and score examples without group labels. Compare baseline frequency and attrition. |
| Reminders become a burden | Cap, pause and mute them. Review opt-outs alongside use. Never penalize skipped days. |
| Notes expose book text or private work | Ask for short paraphrases and generic examples. Collect no source code, employer identifiers, financial details or attachments. Keep raw text out of analytics. |
| Tracking creates long-lived personal records | Separate account details from pseudonymous event dates and scores. Delete pilot evaluation records within 30 days of follow-up or sooner on request. |
| Personalization misrepresents an author or takes too much staff time | Use approved original prompts, let readers correct them and measure preparation time per plan. |
