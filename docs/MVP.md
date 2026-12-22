# A 14-day practice challenge

[Overview](../README.md) · [Reader journey](CONCEPT.md) · [Market research](MARKET-RESEARCH.md)

**Decision to make** — Does guided practice lead more readers to use one idea repeatedly than their own note and a calendar reminder? All sample sizes, prices, intervals and thresholds below are proposals. This is a plan for a future trial.

## Smallest usable version

A private web prototype can use one hand-written exercise template. A facilitator can prepare the first plans with permission. The reader approves every practice prompt. Choosing a technology stack can wait.

| Surface | Required behavior |
| --- | --- |
| Account and goal | Register, set a time zone and enter a book title, reading stage, original note, goal, likely cue, available days and time budget. Allow one active challenge. |
| Plan and calendar | Preview and edit a recall question, answer key and small action. Schedule local practice events. Move, skip or pause an event. Offer one optional reminder per chosen day with neutral text. |
| Today's card | Request an answer before revealing the key. Start reviews on days 1, 3 and 7. A partial or missed answer adds a retry on the next available day through day 13. Merge duplicates and never stack missed cards. |
| Practice log | Offer **Tried**, **No opportunity** and **Skipped**. A tried action needs a date, context, action and observed result to count. The reader can report an unexpected outcome. |
| Progress | Display recall attempts, distinct practice days, missed opportunities and the next event separately. Allow export and deletion. |

Test the flow once across a missed day and a time-zone change. A rescheduled event must leave prior attempts intact and produce at most one reminder. Deletion must cancel future events.

**Outside this version** — a book catalog, full-text ingestion, generated summaries, open-ended coaching, native apps, two-way calendar sync, repository access, financial integrations, social challenges, leaderboards and automated billing.

## Validate in stages

1. **Interview 10 readers.** Ask for the last idea they tried to apply, the moment they missed and what they did with their notes. Proceed to a pilot if at least six describe a concrete missed opportunity in the past month and at least five agree to try the workflow. Otherwise revisit the audience.
2. **Rehearse with five readers.** Have each turn a note into a scheduled task without coaching. Aim for four to do so in five minutes. Fix unclear tasks before recruiting a fresh pilot cohort.
3. **Run a directional comparison.** Enroll 30 adult engineers who expect at least three relevant work opportunities per week and do not already use the routine consistently. Record the previous week's frequency. Randomly assign 15 per group, balancing prior use where possible.
4. **Follow up with both groups.** Collect the same short diary and assessments. Ask participants who stopped what got in the way. Keep payment offers until after the day-30 assessment.

### Fair comparison

Both groups choose their own note about checking assumptions, define the same target behavior and select a reminder schedule on day 0. Day 1 is the next local calendar day. Freeze the enrollment time zone for analysis.

- **Guided group** receives recall cards, an editable action at the chosen cue and feedback on what to try next.
- **Comparison group** receives its own note and a recurring calendar event at the same chosen cadence. It receives no guided cards or task adaptation.

Give both groups an identical private diary. Count reports from this diary for both groups. A guided practice entry goes into that same diary once. Neither opening a reminder nor answering a card qualifies as practice. Collect a neutral diary check on days 7 and 14. Stop all practice prompts after day 14. On day 30, ask about use during days 15–29 before showing any hint.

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
| Continued use at day 30 | People reporting the routine on at least two distinct days in days 15–29, with context and outcome | At least 4 of 15 guided and more than comparison |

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
