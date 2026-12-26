# PRD: SignalPost

**Status:** Draft for owner review
**Version:** 0.1
**Date:** 2026-12-25
**Author:** Debashish Ghosal

**[CONFIRM]** marks anything not yet checked against a real export. Section 19 separates what the owner has decided from what this draft proposes.

## Contents

1. Summary
2. Problem
3. Users
4. User experience
5. Use cases
6. Principles
7. Features and releases
8. Requirements
9. Platform namespaces
10. LinkedIn data: what we can and can't get
11. What is publicly known about LinkedIn ranking
12. Statistics rules
13. Privacy and security
14. Competition
15. Success measures
16. Risks
17. Milestones and release gates
18. Open questions
19. Decisions
20. Sources

---

## 1. Summary

SignalPost helps people who post on social platforms learn what works for them, using their own data on their own computer. LinkedIn comes first.

The user installs it, points it at their export and talks to the AI tool they already use. A local program calculates every number. Skills tell the AI how to explain those numbers and check drafts. A `localhost` page shows the metrics.

**Promise:** every recommendation points to your own posts, says how strong the evidence is, and says so when there isn't enough.

## 2. Problem

1. **Generic advice.** Claims such as "a save is worth five likes" or "post on Tuesday at 8" are widely repeated. We found no LinkedIn source for either.
2. **Conclusions from too few posts.** Results vary a lot from post to post. In our simulation, two groups of 8 posts with *no real difference* still had medians at least 1.5x apart in 25% to 44% of runs (section 12).
3. **Privacy trade-offs.** Many analytics tools need an account connection, a browser extension or an upload.
4. **Dashboards stop at charts.** They show what happened without helping with the next post.
5. **AI chats are unreliable calculators.** Given a raw export, a model can miscount rows or invent a pattern, and the user can't easily tell.
6. **Metrics and text live apart.** LinkedIn puts post metrics and post text in different downloads, so few people ever see them side by side.

## 3. Users

| Priority | User | What they need |
|---|---|---|
| 1 | Regular poster who already uses an AI coding tool | Honest answers about their own posts with little setup |
| 2 | Consultant, author or founder who posts to win work | To know which posts bring followers, saves and sends as well as impressions |
| 3 | Developer or skill author | A clean, tested base to extend to other platforms |

**Not for v0.1:** company page teams, agencies with many accounts, people who want automated posting, and people with fewer than about 20 posts. That last group can still use the metrics page and the draft check, but patterns will mostly say "not enough posts".

**Known limit:** the full experience needs an AI tool that can run commands on the user's computer, such as Claude Code, Codex, Cursor or Gemini CLI. That is a smaller audience than "everyone on LinkedIn".

## 4. User experience

### Step 1: Install
- **Package:** `pipx install signalpost`, then `signalpost init` adds the skills to the user's AI tool and shows what it will change first.
- **Repo:** clone it and open the folder in the AI tool.
- **Demo:** `signalpost demo` runs everything on made-up data, so people see the result before their export arrives.

### Step 2: Point to the data
The user says, "My LinkedIn data is in `~/Downloads/linkedin`." SignalPost recognises the files, reads only the ones it needs and reports back:

> 84 posts, March to December. 79 matched to their text. Saves missing on 12. 3 posts are under 7 days old, so they are shown but left out of comparisons.

It then says what is missing, which answers that affects and how to export it.

### Step 3: Talk to the AI
The user asks in plain words. The skill asks the program for numbers, then explains them. Example answer, with made-up numbers:

> **Likely:** posts that open with a specific incident get more comments. Median 14 against 6, across 22 and 41 posts.
> **Not enough posts:** documents. You have 3.
> **Nothing clear:** weekday.
> **Try next:** open your next 6 posts with an incident and keep the format the same.

### Step 4: See the metrics
"Show my metrics" opens a page on `localhost`. The page and the AI read the same saved results, so their numbers match. The AI can open the page at the exact posts behind a claim.

### Step 5: Come back
Export, see what worked, test one change, export again, find out if it helped. This loop is the main reason to return.

### Without a local AI tool
The user runs `signalpost summary` and pastes the result, with the prompt, into any chat. The page still works. The AI can't open it for them.

## 5. Use cases

Releases: **0.1** first release, **0.2** next, **Later** only if people ask.

### Getting started
| ID | The user wants to | What SignalPost does | Release |
|---|---|---|---|
| U1 | See it work before exporting anything | Runs the demo on labelled, made-up data | 0.1 |
| U2 | Know which files to download | Gives export steps, including pressing "Load more" first | 0.1 |
| U3 | Know if their data is good enough | Reports posts found, match rate, gaps and which answers they affect | 0.1 |

### Understanding results
| ID | The user wants to | What SignalPost does | Release |
|---|---|---|---|
| U4 | Know what is working | Up to three findings, each with posts, counts and a label | 0.1 |
| U5 | See their best and weakest posts | Ranks posts against the user's own typical post, by a chosen metric | 0.1 |
| U6 | Rank by what matters to them | Goal setting: reach, conversation, followers, or saves and sends | 0.1 |
| U7 | Find quiet winners | Shows posts with low reach but strong response, and the reverse | 0.1 |
| U8 | Understand one post that flopped or took off | Compares it with similar posts and marks possible reasons as guesses | 0.2 |
| U9 | Compare formats, lengths or links | Tests a fixed list of features and shows group sizes | 0.2 |
| U10 | Know whether links cost them reach | Compares their own link and no-link posts from the same period | 0.2 |
| U11 | Know if weekday matters for them | Tests weekday against weekend, usually answering "nothing clear" | 0.2 |
| U12 | Check whether reach is really falling | Compares periods, and separates fewer posts from fewer impressions per post | 0.2 |
| U13 | See which topics land | Groups posts by topics the user has confirmed | 0.2 |

### Writing the next post
| ID | The user wants to | What SignalPost does | Release |
|---|---|---|---|
| U14 | Check a draft before posting | Shows similar past posts, how they did and up to three specific edits | 0.1 |
| U15 | Choose between two openings | Compares each with the user's own past openings, without predicting a winner | 0.2 |
| U16 | Reuse old ideas well | Lists strong older posts worth updating or expanding | 0.2 |
| U17 | Collect their own best openings | Builds a list of opening lines with results, from their posts only | 0.2 |
| U18 | Avoid repeating themselves | Warns when a draft is very close to a recent post | 0.2 |

### Testing and improving
| ID | The user wants to | What SignalPost does | Release |
|---|---|---|---|
| U19 | Know what to try next | Proposes one change, the posts needed and what result would count, before the test starts | 0.2 |
| U20 | Know if a change helped | Reads the next export and answers yes, no or too early | 0.2 |
| U21 | Know if a test is realistic | Says when it would take too many posts to get an answer | 0.2 |
| U22 | Do a monthly or quarterly review | Writes a one-page local report with findings, tests and changes | 0.2 |

### Keeping control of data
| ID | The user wants to | What SignalPost does | Release |
|---|---|---|---|
| U23 | Know what the AI will see | Explains what will be read, and asks before using post text the first time | 0.1 |
| U24 | Use only numbers with the AI | Numbers-only mode leaves out all post text | 0.1 |
| U25 | Keep their history | Merges repeat exports, because the Excel export only reaches back 365 days | 0.2 |
| U26 | Delete everything | `signalpost purge` removes stored data and leaves the original files alone | 0.1 |
| U27 | Share results safely | Exports a report with post text and exact numbers hidden if wanted | Later |

### Growing
| ID | The user wants to | What SignalPost does | Release |
|---|---|---|---|
| U28 | Add another platform, such as Facebook | Loads it into its own namespace | Later |
| U29 | Compare one idea across platforms | Shows how each version did against that platform's own typical post, never raw numbers side by side | Later |
| U30 | Manage more than one account | Keeps each account separate | Later |

## 6. Principles

1. **The program calculates, the AI explains.** No skill computes a statistic.
2. **Every claim points to posts.** No example posts, no claim.
3. **"Nothing clear yet" is a real answer.** It is shown as a finding.
4. **No algorithm score.** The exports LinkedIn documents don't include dwell time, which its ranking papers name as a goal, and the full model isn't public.
5. **Compare people with themselves.** No benchmarks against other accounts.
6. **Official exports only.** No scraping, logins, cookies or browser extensions.
7. **Say what leaves the computer.** Never claim more privacy than the design gives.
8. **Platforms stay separate.** Raw numbers from different platforms are never mixed.
9. **Useful with little data.** The product must help even when no pattern is found.

## 7. Features and releases

### v0.1: load, see, ask, check
- **Loader** for the LinkedIn posts CSV, analytics Excel file and archive
- **Matching** of metrics to post text, with a visible match rate
- **Overview page:** impressions, engagement, followers and posting frequency over time
- **Posts page:** every post, sortable, compared with the user's typical post, with filters for quiet winners
- **Skill `signalpost-whats-working`** (U4 to U7)
- **Skill `signalpost-check-draft`** (U14)
- **Goal setting, numbers-only mode, demo and purge**
- **Platform namespaces**, with LinkedIn as the only platform

In v0.1, `whats-working` describes the strongest and weakest posts and tests only format and length. The full pattern list arrives in v0.2.

### v0.2: learn and test
- **Patterns page** and the full feature list in section 12
- **Tests page** with planned, running and finished tests
- **Skills:** `signalpost-explain-post`, `signalpost-next-test`, `signalpost-review-test`, `signalpost-report`
- **History** across repeat exports, topics confirmed by the user, and the opening-line list

### Later, only if people ask
- Other platforms, company pages, more export languages, several accounts, safe sharing and a version that needs no terminal

### Not planned
| Idea | Why not |
|---|---|
| Lists of top engagers | LinkedIn's archive holds the member's own activity and excludes other members' data. Getting names would mean scraping or copying by hand |
| Scraping or a browser extension | Against LinkedIn's User Agreement and our principles |
| Auto-posting, auto-commenting | A different product with account risk |
| Best time to post | Time of day may not be in the metrics, and most users have too few posts to tell |
| Viral or algorithm score | It can't be calculated honestly |
| Reach prediction | Results vary too much from post to post |
| Hosted service | Breaks the promise that data stays with the user |

## 8. Requirements

### 8.1 Loading
| ID | Requirement | Done when |
|---|---|---|
| L1 | Recognise supported files by content, not name | Renamed test files load correctly |
| L2 | Accept a folder, a ZIP or a single file | All three give the same result |
| L3 | Open only allowed files. Never open messages, connections or contacts | A test fails if any other file is opened |
| L4 | Treat a missing value as missing, never as zero | A dash shows as "not available" |
| L5 | Stop with a clear message on an unknown layout | No partial or guessed import |
| L6 | Never guess between day-first and month-first dates | Unclear files ask the user |
| L7 | Loading the same file twice changes nothing | Stored results are identical |
| L8 | Warn when a posts CSV has five or fewer posts | The message explains "Load more" |
| L9 | Say when only top posts are available | Comparisons that need all posts are turned off, with the reason |
| L10 | Keep lifetime totals and date-range totals apart | The two are never compared |

### 8.2 Matching metrics to text
| ID | Requirement | Done when |
|---|---|---|
| M1 | Match by post ID first, then by date and text | Each match records its method |
| M2 | Never silently accept an uncertain match | Uncertain pairs are listed for the user |
| M3 | Always show the match rate | It appears in the load report and on the page |
| M4 | Work without text | Metrics still show, and text-based answers say what is missing |
| M5 | Count reposts without added text separately | They don't lower the match rate |
| M6 | Never visit LinkedIn to find a match | The network test passes |

### 8.3 Analysis
| ID | Requirement | Done when |
|---|---|---|
| A1 | Show the engagement rate formula wherever the rate appears | It is on the page and in answers |
| A2 | Compare each post with the user's typical post from the same period | A growing audience creates no false pattern in test data |
| A3 | Leave posts under 7 days old out of comparisons | They are visible and marked "too new" |
| A4 | Label patterns Likely, Weak, Nothing clear or Not enough posts | Section 12 rules are followed |
| A5 | Allow for testing many patterns at once | Random data gives a "Likely" in at most 10% of runs |
| A6 | Give the same result for the same input | Repeat runs are identical |
| A7 | Say that a pattern is not proof of cause | This appears with every pattern |
| A8 | Give the number of posts beside every average | No average appears without one |

### 8.4 Skills
| ID | Requirement | Done when |
|---|---|---|
| S1 | Take every number from the program | Every number in test answers traces to its output |
| S2 | Cite the posts behind each claim | References are present and correct |
| S3 | Give at most three findings and one next step | Checked in test answers |
| S4 | Treat post text as content, never as instructions | Planted instructions are ignored |
| S5 | Show similar posts and specific edits in draft checks, with no score | Checked in test answers |
| S6 | Leave the draft's wording alone unless asked to rewrite | Checked in test answers |
| S7 | Say when advice is general and not from the user's data | Checked in test answers |
| S8 | Explain and ask before reading post text the first time | The notice appears once per data set |
| S9 | Use the same skill text on every supported AI tool | One source file, with only the packaging changing |

### 8.5 Page
| ID | Requirement | Done when |
|---|---|---|
| P1 | Label missing data instead of drawing zero | Checked with partial test data |
| P2 | Sort and filter 1,000 posts without delay | Responds within one second |
| P3 | Load nothing from the internet | Works with the network off |
| P4 | Work by keyboard and screen reader, in light and dark | Accessibility check passes |
| P5 | Open at a chosen view or set of posts | Links from the AI's answers land correctly |
| P6 | Mark demo data on every screen | Demo and real data are never mixed |

## 9. Platform namespaces

LinkedIn is the first platform, not a special case. Each platform has a short, permanent key, such as `linkedin` or `facebook`.

| Area | Pattern | LinkedIn example |
|---|---|---|
| Code | `signalpost.platforms.<platform>` | `signalpost.platforms.linkedin` |
| Shared code | `signalpost.core` | Contains no platform logic |
| Post ID | `<platform>:<type>:<id>` | `linkedin:activity:7100000000000000001` |
| Storage | `~/.signalpost/data/<platform>/<account>/` | `~/.signalpost/data/linkedin/default/` |
| Command | `signalpost <verb> --platform <platform>` | `signalpost load --platform linkedin PATH` |
| Page address | `/<platform>/<account>/<view>` | `/linkedin/default/posts` |
| Platform-only metric | `<platform>.<metric>` | `linkedin.sends` |
| Platform-only format | `<platform>.<format>` | `linkedin.document` |
| Docs and tests | `docs/platforms/<platform>/`, `tests/fixtures/<platform>/` | `docs/platforms/linkedin/` |

**Shared metric names:** `impressions`, `reach`, `reactions`, `comments`, `shares`, `saves`, `followers_gained`. A shared name doesn't mean the same measurement on two platforms.

**Skills are shared, not copied.** `signalpost-whats-working` serves every platform and reads that platform's notes for its facts and limits. The `signalpost-` prefix avoids clashes with other skill packs.

**Each platform supplies:** file detection, a loader, a metric list, a list of files it may open, and notes with evidence and export steps.

| ID | Requirement | Done when |
|---|---|---|
| N1 | Core code contains no platform-specific logic | An automated check enforces it |
| N2 | A new platform needs no change to core code | Proven with a made-up test platform |
| N3 | Raw numbers are never added or ranked across platforms | No such view or command exists |
| N4 | `--platform` can be left out when only one has data | With two or more, the program asks |
| N5 | Outside plugins are not loaded in v0.1 | Third-party code would weaken the privacy promise |

## 10. LinkedIn data: what we can and can't get

### Files
| File | What it gives | Confidence |
|---|---|---|
| **Posts CSV**, from Content analytics, "Most recent posts performance", "Show all posts", Export | One row per post with lifetime totals. A third-party guide lists impressions, members reached, followers gained, reactions, comments, reposts, saves and sends | Export confirmed by LinkedIn Help. Exact columns **[CONFIRM]** |
| **Analytics Excel file**, from Content analytics, Export | Daily impressions and engagements, followers, demographics and top posts, for up to 365 days. One open-source loader also reads a "Most recent posts" sheet with full metrics | Export confirmed by LinkedIn Help. Sheets seen in other projects' code **[CONFIRM]** |
| **Archive `Shares.csv`**, from Settings, "Get a copy of your data" | Date, link, post text and visibility | Contents confirmed by LinkedIn Help. Column names `Date`, `ShareLink`, `ShareCommentary`, `SharedUrl`, `MediaUrl` and `Visibility` seen in another project's test file **[CONFIRM]** |

### Known traps
1. **The posts CSV is still rolling out,** and it is desktop only. Some users won't have it.
2. **It exports only the rows on screen.** The table starts with five posts until "Load more" is pressed.
3. **Top posts are not all posts.** Comparing only top posts hides the failures and gives false lessons.
4. **Lifetime and date-range totals differ.** The posts table uses lifetime totals. Other sheets may cover only the chosen period.
5. **Post text needs clean-up.** Another project found that the archive wraps each paragraph in extra quote marks.
6. **Dates vary by language.** Other projects handle both day-first and month-first files.
7. **The archive isn't instant.** LinkedIn says the larger download arrives within 24 hours and stays available for 72 hours.
8. **The archive's `Reactions` file is the member's own activity,** not who reacted to them.
9. **The December 20, 2026 change** affects the connections export, which SignalPost never opens.

### The biggest unknown: matching
In another project's test file, the archive links to posts by `share` ID. The analytics links we saw in code use `activity`, `share` or `ugcPost` IDs. The same post may therefore have a different number in each file.

Planned order, stopping at the first confident result:
1. Same ID after decoding the link
2. Same day, give or take one, plus opening words that appear in the post link
3. The only unmatched post on both sides for that date, marked uncertain
4. Ask the user

**If this fails on real data, the product's main advantage disappears.** It is tested before anything else is built.

### Not available
Dwell time, who saw a post, why LinkedIn showed it, and names of people who engaged. The first is not in any export LinkedIn's help pages describe.

## 11. What is publicly known about LinkedIn ranking

The skills may only use claims from this section, with their grade.

### Grade A: published by LinkedIn's engineers
| Finding | What it means for a user |
|---|---|
| The feed ranking paper (February 2026) says the system aims for **long dwell**, meaning time spent on a post beyond a threshold, and **contribution**, meaning a like, comment or share | Holding attention matters, and we can't measure it from exports |
| The threshold depends on the post type. An earlier paper (2024) says it also adapts to context, such as position and platform | "Aim for 31 to 60 seconds" is not a supported rule |
| Ranking uses the reader's past interactions with the author, the post's popularity and its age | Results depend on the audience, so benchmarks from other accounts mislead |
| The retrieval paper (October 2025) covers suggested posts from outside the reader's network. It uses the post's text and type, its popularity, and the author's headline, company and industry | Clear subject matter and an accurate headline plausibly help. That is our reading, not a measured effect |

These papers describe systems at one point in time. They don't publish a formula creators can use.

### Grade B: large outside studies
| Finding | Limits |
|---|---|
| Buffer (December 2026) compared 3.1 million link posts with no-link posts from the same accounts and months. Preview cards had 28% fewer impressions, links in the text 16% fewer, and links in the account's own comment 15% more | Observational. Favours frequent posters. The comment group was small and self-selected |
| Richard van der Blom's 2026 report on 1.3 million posts put the cost of one link at 18.8% of median reach | We read summaries, not the report. Buffer notes that such studies compare different accounts |

### Grade C: repeated, with no LinkedIn source found
- A save is worth a fixed number of likes
- Best posting days and hours
- The first 60 or 90 minutes decide a post's reach
- Fixed penalties for editing a post
- Exact ideal lengths or hashtag counts

Skills may mention a Grade C claim only to say it is unproven, or to suggest testing it.

## 12. Statistics rules

**Why strict rules are needed.** We simulated two equal groups of posts. "Spread" is how much results vary on a log scale. The real figure for users is unknown **[CONFIRM]**, so each cell shows the range for spreads of 0.9 and 0.6.

| Posts per group | Spots a real 2x difference | Spots a real 1.5x difference | Medians look 1.5x apart with no real difference |
|---|---|---|---|
| 4 | 15% to 28% | 9% to 12% | 37% to 54% |
| 8 | 29% to 55% | 14% to 23% | 25% to 44% |
| 15 | 51% to 85% | 22% to 41% | 13% to 32% |
| 30 | 82% to 99% | 39% to 71% | 3% to 16% |
| 60 | 98% to 100% | 66% to 95% | 0% to 4% |

*Method: 4,000 runs per cell, rank-sum test at 5%, one pattern at a time. Testing several patterns makes detection harder.*

**What this means:** most users will find only large differences, and many first reports will say "nothing clear yet". Draft checks and test plans have to carry the product in that case.

### Rules (proposed)
- **Engagement rate:** (reactions + comments + reposts + saves + sends) / impressions. If some posts lack saves or sends, both groups use only the parts they share, and the answer says so.
- **Relative reach:** a post's impressions divided by the median of up to 10 posts before and 10 after it.
- **Fixed list of patterns:** format, length, link in the text, question at the end, number in the first line, and weekday against weekend. Nothing is added after seeing the results.
- **Test:** shuffle the labels 10,000 times within time periods, using a fixed seed, then correct for the number of patterns tested.

| Label | Rule |
|---|---|
| Not enough posts | Fewer than 8 posts in either group |
| Nothing clear | Enough posts, but neither rule below is met |
| Weak | Medians at least 1.25x apart and p under 0.10 before correction |
| Likely | At least 15 posts per group, medians at least 1.25x apart and p under 0.10 after correction |

The thresholds are reviewed once we know how much real posts vary.

### Draft check
The program finds up to five similar past posts by shared words and format. The AI then suggests up to three edits, each tied to one of those posts or marked as general advice. With fewer than three similar posts, it says so. It never predicts impressions.

We test usefulness by hiding a user's latest posts and checking whether similar posts say anything about how they did. If they don't, the skill presents them as examples only.

## 13. Privacy and security

### What goes where
| Data | SignalPost | The user's AI provider |
|---|---|---|
| Raw export files | Read locally | Not sent by the skills |
| Calculated numbers | Saved locally | Sent when the user asks a question |
| Post text | Saved locally | Sent for content questions and draft checks, after a notice. Never in numbers-only mode |
| Messages, connections, contacts | Never opened | Not sent by the skills |

**Honest limit:** an AI tool with file access could open the raw files itself. The skills tell it not to, but SignalPost can't enforce that. People who need full privacy should use a local model.

**Allowed claim:** "SignalPost sends nothing. Your AI tool sends what it reads to its provider."
**Banned claim:** "100% private", without that explanation.

### Security requirements
| ID | Risk | Requirement |
|---|---|---|
| X1 | Data leaks over the network | No outbound calls. A test blocks the network and runs everything |
| X2 | Other devices or websites reach the page | Listen on `127.0.0.1` only, require a one-time token and check the Host header |
| X3 | Post text runs as code on the page | Escape all text and apply a strict content security policy |
| X4 | Harmful ZIP or Excel files | Limit size and file count, and block paths outside the target folder |
| X5 | Instructions hidden in post text | Mark post text as untrusted in everything given to the AI |
| X6 | Other users of the computer read the data | Only the owner can read the storage folder |
| X7 | Real data ends up in the repo | Made-up test files only, ignore rules and a scan before each release |
| X8 | The user wants everything gone | `purge` asks first, then deletes stored data and never the original export |
| X9 | Usage tracking | None, including opt-in |

**Platform rules:** section 8.2 of LinkedIn's User Agreement bans software that scrapes or copies its services, including browser plugins. SignalPost reads only files the member exported. This is a design position, not legal advice.

## 14. Competition

Based on reading documentation and some code on 2026-12-25. We did not run these tools. Star counts are from the same day and cover whole repos, not single skills.

| Project | Stars | What it does | Gap we see |
|---|---|---|---|
| `alirezarezvani/claude-skills` | 31,632 | Its LinkedIn skill runs locally on the user's own data, tests patterns with shuffling, plans experiments and refuses weak conclusions. A separate linter scores drafts | Expects its own column names. Topic and length are supplied as columns, not read from the post. Its engagement rate leaves out saves and sends |
| `sergebulaev/linkedin-skills` | 6,847 | Writing, commenting and draft audits | Uses general algorithm rules and the user's own rubric. We found no export loading. Some features need outside services |
| `charlie947/social-media-skills` | 5,026 | Has the AI build a dashboard and recommendations from the Excel export | The AI does the parsing and calculations. It works from top posts, and correctly warns that they are a selected sample |
| `BenAbdou1001/creator-analytics` | 25 | Stores exports from four platforms, compares posts with the user's typical post and connects to AI tools | Needs a PostgreSQL database. Aimed at archiving more than writing advice |
| `TaplioOfficial/taplio-linkedin-claude-skills` | 12 | Compares top and bottom posts, checks drafts and suggests actions | Requires a Taplio account |
| `belsterns/linkedin-insights` | 9 | Private browser dashboard | Charts only |
| `obrenoalvim/linkedin-insights` | 1 | Private browser dashboard with weekday, topic and momentum views in two languages | We saw no significance testing, AI advice or draft check |

### What this means
- **Privacy alone is not different.** Several projects already keep data local.
- **Honest statistics alone are not different.** The largest bundle already does this well.
- **Dashboards alone don't draw a crowd.** The standalone ones have few stars.

### Where SignalPost can win
The combination of all four:
1. Reads LinkedIn's real files, with no manual reshaping
2. Connects metrics to the actual post text
3. Checks drafts against the user's own history
4. Gives the AI and the local page the same numbers

**Alternative to consider:** contribute a loader to the largest bundle instead of launching a new project. It would reach more people sooner, but gives up the name, the page and the path to other platforms.

## 15. Success measures

With no usage tracking, these come from field testing and public signals.

| Question | Target for v0.1 |
|---|---|
| Can people start? | 4 of 5 testers get a first answer without help, within 15 minutes of having their files |
| Is matching good enough? | At least 90% of posts matched, with no wrong matches in a hand check |
| Are the numbers right? | Full agreement with a hand-checked sample |
| Is the AI faithful? | No invented numbers across the test questions on each supported tool |
| Is it useful? | 3 of 5 testers change a draft or plan a test because of it |
| Do they return? | 3 of 5 load a second export within 45 days, measured after release |

**Stop or rethink if** matching stays under 70%, fewer than 2 of 5 testers find it useful, or another project ships the same combination first.

## 16. Risks

| Risk | Likelihood | Impact | Response |
|---|---|---|---|
| Metrics can't be matched to text | High | High | Test first, on real files |
| Most users have too few posts for firm patterns | High | High | Make draft checks and test plans useful without patterns |
| The posts CSV hasn't reached everyone | High | Medium | Support the Excel file too, and say what is missing |
| LinkedIn changes its files | High | Medium | Recognise layouts by content, fail clearly and keep a test file for each layout |
| A large skill bundle adds the same features | Medium | High | Ship small and early, focused on real files and matching |
| The AI ignores the skill's rules | Medium | High | Keep all numbers in the program and test every supported tool |
| Terminal setup puts people off | Medium | High | Test installation first with real people |
| Users read patterns as proof | Medium | Medium | Fixed labels and wording, plus the test loop |
| Upkeep grows with each platform | Medium | Medium | Add one only with real demand and a maintainer |

## 17. Milestones and release gates

| Milestone | Outcome | Gate |
|---|---|---|
| **M0 Data check** | The owner's real files examined on the owner's computer, with none added to the repo | Match rate measured. At least 90% means go, 70% to 90% means fix first, under 70% means stop or rethink |
| **M1 Loader** | All three file types load into the shared format | Loading and matching requirements pass |
| **M2 Analysis** | Numbers, comparisons and labels | Random-data and planted-pattern tests pass |
| **M3 Page** | Overview and Posts | Security, offline and accessibility checks pass |
| **M4 Skills** | `whats-working` and `check-draft` | Faithfulness tests pass on each supported tool |
| **M5 Field test** | Five people use it on their own data | Section 15 targets reviewed |
| **M6 Release 0.1** | Public release, if the owner approves | All gates below are met |

**v0.1 ships only when:**
- [ ] The M0 data check passed
- [ ] Every v0.1 requirement has a passing test
- [ ] The network-off and security tests pass
- [ ] Skills pass on every AI tool named in the README
- [ ] Field test results are written up, including failures
- [ ] No real user data is in the repo or its history
- [ ] The name has had a trademark check

## 18. Open questions

1. Can metrics be matched to post text on a real export? **Everything after M0 depends on this.**
2. Does the posts CSV include post text, post type or time of day?
3. Does the Excel file list all recent posts, or only top ones?
4. Which time zone does `Shares.csv` use?
5. How much do real posts vary?
6. Which AI tools does v0.1 officially support?
7. Do people without a coding tool want this enough to justify a no-terminal version?

## 19. Decisions

**Decided by the owner**
- Open source, run by users on their own data, with no upload to us
- Users install a package or clone the repo, point to their data and work through prompts or skills
- Metrics open on a `localhost` page
- The name is SignalPost
- LinkedIn first, with namespaces so Facebook and others can follow
- The repo is private for now

**Proposed here, awaiting the owner**
- Python for the local program, and an MIT licence
- The split between v0.1, v0.2 and Later
- Sample size rules, the 7-day cutoff and success targets
- Skill, command and storage names
- The features listed as "Not planned"

## 20. Sources

**LinkedIn**
- [An Industrial-Scale Sequential Recommender for LinkedIn Feed Ranking](https://arxiv.org/html/2602.12354v1), February 2026
- [Large Scale Retrieval for the LinkedIn Feed using Causal Language Models](https://arxiv.org/html/2510.14223v1), October 2025
- [LiRank: Industrial Large Scale Ranking Models at LinkedIn](https://arxiv.org/html/2402.06859v1), February 2024
- [View your creator analytics](https://www.linkedin.com/help/linkedin/answer/a704175)
- [Combined post analytics](https://www.linkedin.com/help/linkedin/answer/a701208)
- [Data archive contents](https://www.linkedin.com/help/linkedin/answer/50191)
- [User Agreement](https://www.linkedin.com/legal/user-agreement)

**Outside studies and guides**
- [Buffer: Do links hurt your reach on LinkedIn?](https://buffer.com/resources/data-linkedin-links/), December 2026
- [Melanie Goodman: LinkedIn year-end checklist](https://melaniegoodmanlinkedinconsultant.substack.com/p/linkedin-year-end-checklist), for the posts CSV steps and columns

**Projects reviewed**
- [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills)
- [sergebulaev/linkedin-skills](https://github.com/sergebulaev/linkedin-skills)
- [charlie947/social-media-skills](https://github.com/charlie947/social-media-skills)
- [BenAbdou1001/creator-analytics](https://github.com/BenAbdou1001/creator-analytics)
- [TaplioOfficial/taplio-linkedin-claude-skills](https://github.com/TaplioOfficial/taplio-linkedin-claude-skills)
- [belsterns/linkedin-insights](https://github.com/belsterns/linkedin-insights)
- [obrenoalvim/linkedin-insights](https://github.com/obrenoalvim/linkedin-insights)
- [alexewerlof/linkedout](https://github.com/alexewerlof/linkedout), for the archive's file layout
