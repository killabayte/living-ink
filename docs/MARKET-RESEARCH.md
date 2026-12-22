# Market research and naming

[Overview](../README.md) · [Concept](CONCEPT.md) · [Pilot design](MVP.md)

> **Working analysis · 22 December 2026.** The product direction, pricing and designs are hypotheses for discussion. The product design still needs brainstorming and testing with readers. The later [system design](SYSTEM-DESIGN.md) replaces the calendar event in the comparison described here with the same reminders for both groups.

**Recommendation.** Run a small developer pilot before building a subscription service. Actium and Mentorist already offer personalized actions and follow-up. The question worth testing is whether a reader can use one technique repeatedly at work, even after reminders stop. A second question is whether linking practice across books helps the reader choose what to try next.

## What readers can already choose

This desk review uses provider websites, developer listings and original studies. The middle column summarizes advertised features. The last column gives our interpretation. We have no hands-on product tests, interviews, competitor retention figures or sales data. An omitted feature on a product page may still exist in the product.

### Direct alternatives

| Product | What the provider describes | Implication for Living Ink |
| --- | --- | --- |
| [Actium](https://apps.apple.com/us/app/actium-self-growth-from-books/id6760178039) | Pick a book, answer questions about your situation, try daily tasks and receive mentor responses to your notes. Selected tasks can become recurring practices. | Closest match to the proposed reader journey. Ask a reader to compare a task based on their own work situation with one suggested from a book. |
| [Mentorist](https://www.mentorist.app/) | A mentor draws on a stated catalog of over 700 books, adapts a daily action to the reader's time and follows up on commitments. | Coaching, personalization and short tasks already exist. Test whether engineers value practice tied to the next specific change they make. |
| [Book2Action](https://apps.apple.com/us/app/book2action/id6772409859) | Turns a title into a seven-day plan and offers calendar events for individual steps. | A schedule is easy to substitute. Check what happens when the schedule ends. |
| [Pact](https://play.google.com/store/apps/details?id=com.developed_by_max.pact_android) | Connects reading notes and reflections to one active, time-bound commitment. | A single goal already has precedent. Test whether recording a prediction and its outcome helps on the next attempt. |

### Adjacent alternatives

| Product | What the provider describes | Implication for Living Ink |
| --- | --- | --- |
| [Readwise Mastery](https://docs.readwise.io/highlights/guides/mastery) and [review scheduling](https://docs.readwise.io/highlights/docs/faqs/reviewing-highlights) | Converts highlights into recall cards and schedules spaced reviews. | Readers with a review routine may prefer to keep it. Ask if they would add a practical task to one existing card. |
| [Shortform](https://www.shortform.com/summaries) | Includes exercises in its book guides. | Measure the effort of writing a note. Prepared exercises can be faster to start. |
| [Nugget](https://nugget.coach/) | Offers games, interactive role-play and a commitment to try an idea. | Score a simulated case separately from the reader's next real attempt. |
| [Smart Reading](https://smartreading.ru/bots) | Describes Russian-language Telegram coaching programs with short exercises on topics including planning and emotional skills. | A conversational pilot can test the workflow before a dedicated app exists. |
| [roadmap.sh](https://roadmap.sh/about/) and [its team tools](https://roadmap.sh/teams) | Provides developer learning paths, progress tracking and team skill gap analysis. | A map alone is familiar. Test whether past examples from several books help a developer decide what to practice next. |

The cheapest alternative in the pilot is a reader's own note and a calendar event. A general-purpose assistant could also draft a plan. Interview readers about the tools they already use and the last time a plan led to action.

## Where Living Ink might earn a place

| Hypothesis | Test | What would weaken the case |
| --- | --- | --- |
| A reader can turn a personal note from a book outside a prepared catalog into a useful action. | Ask five developers to choose a cue, predict a result and schedule a check without coaching. | They need someone to rewrite most tasks or cannot get started in five minutes. |
| Practice at a recurring work moment carries over after prompts stop. | Compare guided practice against a note and calendar event on days 14 and 30. | Both groups report similar repeated use, or a difference disappears once prompts end. |
| A [skill map](CONCEPT.md#skill-map) can make a second book more useful. | After follow-up, compare a skill view and a book list using identical notes. Ask readers to find a prior attempt and pick the next exercise. | The list works as well, or readers confuse the number of books with competence. |

These are possible advantages to investigate. This review cannot establish uniqueness, market size or product–market fit.

## Pricing hypotheses

The [Readwise pricing page](https://readwise.io/pricing) displayed US$9.99 per month billed annually for Full Readwise. [Actium](https://apps.apple.com/us/app/actium-self-growth-from-books/id6760178039) lists a free tier and monthly and annual subscriptions. These products bundle different services. Their offers tell us little about demand for a single practice program.

**First test.** Reading may be episodic. Offer one free program and then a second facilitated challenge for **US$9 once** after the day-30 assessment. Track actual purchases, refunds and preparation time. If readers keep returning with new goals, explore recurring plans.

| Later idea | Illustrative offer | Evidence needed first |
| --- | --- | --- |
| Free | One active program | Readers can start and try an action independently. |
| Pro · US$9 per month | Practice across books, a skill history and additional programs | Readers return for another skill within a month. |
| Pro Plus · US$19 per month | Optional coaching and workflow integrations | A manual test shows that timely feedback changes what people do. |
| Teams · price open | Shared practice templates and opt-in group learning | A team wants a pilot and individuals can keep their notes private. |

These prices are proposals. The [pilot](MVP.md#payment-experiment) tests only the one-time offer.

## What research supports

- [Roediger and Karpicke (2006)](https://pubmed.ncbi.nlm.nih.gov/16507066/) found that students who practiced retrieving studied prose retained more on delayed tests than students who restudied it. On an immediate test, restudy performed better. This supports checking recall after a delay.
- [Cepeda and colleagues (2008)](https://pubmed.ncbi.nlm.nih.gov/19076480/) found that the most effective gap between studying and reviewing facts varied with the delay before the final test. Our review days are a simple schedule to evaluate.

Both studies concern memory. Applying a skill at work, maintaining a habit and buying a subscription each require separate evidence.

## Project name

| Candidate | Preliminary screen | Decision |
| --- | --- | --- |
| Living Ink | [Living Ink Technologies](https://www.livingink.co/about) uses the English name in printing. The [living-ink](https://github.com/blendi-remade/living-ink) repository name also appears under other GitHub accounts. | Selected as the English rendering of the project name. The repository slug is `living-ink`. |
| FolioCue | An existing [FolioCue app](https://apps.apple.com/pl/app/foliocue/id6811365617) turns images into events and reminders. | Drop because the name and calendar context overlap. |
| ChapterCue | [Dashledge](https://dashledge.com/plugins/audiobookshelf) already uses it for an audiobook widget. | Drop because both relate to books. |
| MarginCue | [MarginCue](https://margincue.com/) is used by a restaurant software product. | Drop because of the identical software name. |

Searches are incomplete and time-sensitive. Domain availability, trademarks and legal clearance remain unverified. Repeat the checks before adopting a public brand.
