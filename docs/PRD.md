# PRD: SocialDebrief

**Status:** Draft for owner review
**Version:** 0.6 (covers product release 0.1.0)
**Date:** 2026-12-26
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

SocialDebrief helps people who post on social platforms learn what works for them, using their own data on their own computer. LinkedIn comes first.

The user installs it, points it at their export and talks to the AI tool they already use. A local program calculates every number. Skills tell the AI how to explain those numbers and check drafts. A `localhost` page shows the metrics. What the user learns is kept in **My playbook**, a local file that gets better with each export.

**Promise:** every recommendation points to your own posts, says how strong the evidence is, and says so when there isn't enough.

## 2. Problem

1. **Generic advice.** Claims such as "a save is worth five likes" or "post on Tuesday at 8" are widely repeated. We found no LinkedIn source for either.
2. **Conclusions from too few posts.** Results vary a lot from post to post. In our simulation, two groups of 8 posts with *no real difference* still had medians at least 1.5x apart in 32% to 53% of runs (section 12).
3. **Privacy trade-offs.** Many analytics tools need an account connection, a browser extension or an upload.
4. **Dashboards stop at charts.** They show what happened without helping with the next post.
5. **AI chats are unreliable calculators.** Given a raw export, a model can miscount rows or invent a pattern, and the user can't easily tell.
6. **Metrics and text live apart.** LinkedIn puts post metrics and post text in different downloads. Joining them takes manual work or another tool.
7. **Lessons get lost.** Each review starts again, with no record of what was tested and what turned out to be wrong.

## 3. Users

| Priority | User | What they need |
|---|---|---|
| 1 | Regular poster who already uses an AI coding tool | Honest answers about their own posts with little setup |
| 2 | Consultant, author or founder who posts to win work | To know which posts bring followers, saves and sends as well as impressions |
| 3 | Developer or skill author | A clean, tested base to extend to other platforms |

**Not for v0.1.0:** company page teams, agencies with many accounts, people who want automated posting, and people with fewer than about 20 posts. That last group can still use the metrics page and the draft check, but patterns will mostly say "not enough posts".

**Known limit:** the full experience needs an AI tool that can run commands on the user's computer, such as Claude Code, Codex, Cursor or Gemini CLI. That is a smaller audience than "everyone on LinkedIn".

## 4. User experience

### Step 1: Install
- **Package:** `pipx install socialdebrief`, then `socialdebrief init` adds the skills to the user's AI tool and shows what it will change first.
- **Repo:** clone it and open the folder in the AI tool.
- **Demo:** `socialdebrief demo` runs everything on made-up data, so people see the result before their export arrives.

### Step 2: Point to the data
The user says, "My LinkedIn data is in `~/Downloads/linkedin`." SocialDebrief recognises the files, reads only the ones it needs and reports back:

> 84 posts, March to December. 79 matched to their text. Saves missing on 12. 3 posts are under 7 days old, so they are shown but left out of comparisons.

It then says what is missing, which answers that affects and how to export it.

**No need to wait.** Either metrics file is enough to start. The user sees their best, weakest and quiet winner posts right away. Answers that need post text unlock when the archive arrives.

### Step 3: Talk to the AI
The user asks in plain words. The skill asks the program for numbers, then explains them. Example answer, with made-up numbers:

> **Likely:** posts tagged "incident story" get a higher engagement rate. About 1.8x, and plausibly anywhere from 1.2x to 2.6x. Based on 22 posts against 61. You confirmed these tags.
> **Not enough posts:** documents. You have 3.
> **Nothing clear:** links in the text.
> **Next step:** save the incident finding to your playbook?

### Step 4: See the metrics
"Show my metrics" opens a page on `localhost`. The page and the AI read the same saved results, so their numbers match. The AI can open the page at the exact posts behind a claim.

### Step 5: Come back
An optional calendar reminder prompts a monthly export. SocialDebrief merges the new file with the old one, then opens with **what changed**: new posts, the biggest surprise, settled guesses and suggested playbook updates. Guided tests follow in v0.2.

### Without a local AI tool
The user runs `socialdebrief summary` and pastes the result, with the prompt, into any chat. The page still works. The AI can't open it for them.

## 5. Use cases

Releases: **0.1** means 0.1.0, the first release. **0.2** is next. **Later** means only if people ask.

### Critical user journeys
These decide whether someone stays. An outside review of version 0.3 (Gemini, 2026-12-25) rated five of the seven weak and one missing. The last column shows the response.

| Journey | When | Success looks like | Use cases | How we strengthened it |
|---|---|---|---|---|
| J1. Start | First 10 minutes | Sees something true about their own posts | U1, U2, U43 | Instant start with one metrics file |
| J2. Load and match | Day 1 to 2 | Trusts the numbers | U3, U41, U42 | Uncertain matches wait until after the first results |
| J3. First answers | Day 1 to 2 | Learns something, even with few posts | U4 to U7, U34, U46 | Starter playbook, and rankings that need no pattern |
| J4. Next post | Every week | Changes or keeps a draft for a clear reason | U14, U45 | Basic checks that need no history |
| J5. Learn from a post | Every week | Understands a surprise without a made-up cause | U8, U33, U35 | Moved up from v0.2, and each guess gets its own result |
| J6. Monthly return | Weeks 4 to 10 | Sees what changed and updates the playbook | U25, U31, U44, U47 | What changed summary and a calendar reminder |
| J7. Try one change | From v0.2 | Knows the odds before starting a test | U19 to U21 | Still v0.2, because short tests rarely settle anything |

### Getting started
| ID | The user wants to | What SocialDebrief does | Release |
|---|---|---|---|
| U1 | See it work before exporting anything | Runs the demo on labelled, made-up data | 0.1 |
| U2 | Know which files to download | Gives export steps, including pressing "Load more" first | 0.1 |
| U41 | Use a spreadsheet they already keep | Loads any CSV or Excel file that has post text and metrics together | 0.1 |
| U42 | Get help when a file won't load | `socialdebrief doctor` writes a report on the file's layout, without personal data | 0.1 |
| U43 | Get value before the archive arrives | **Instant start:** one metrics file shows best, weakest and quiet winner posts | 0.1 |
| U3 | Know if their data is good enough | Reports posts found, match rate, gaps and which answers they affect | 0.1 |

### Understanding results
| ID | The user wants to | What SocialDebrief does | Release |
|---|---|---|---|
| U4 | Know what is working | Up to three findings, each with posts, counts and a label | 0.1 |
| U5 | See their best and weakest posts | Ranks posts against the user's own typical post, by a chosen metric | 0.1 |
| U6 | Rank by what matters to them | Goal setting: reach, conversation, followers, or saves and sends | 0.1 |
| U7 | Find quiet winners | Shows posts with low reach but strong response, and the reverse | 0.1 |
| U8 | Understand one post that flopped or took off | Compares its results and traits with the user's typical post, and marks possible reasons as guesses | 0.1 |
| U9 | Compare formats, lengths or links | Tests a fixed list of features and shows group sizes | 0.1 |
| U10 | Know whether links cost them reach | Compares their own link and no-link posts from the same period | 0.1 |
| U11 | Know if weekday matters for them | Tests weekday against weekend, usually answering "nothing clear" | 0.1 |
| U12 | Check whether reach is really falling | Compares periods, and separates fewer posts from fewer impressions per post | 0.2 |
| U38 | Know if they reach the right people | **Audience fit:** compares the job titles, seniority and industries in the export with the audience they want | 0.2 |
| U39 | See how a launch or campaign did | **Campaigns:** groups posts, then shows their reach and any logged results | 0.2 |
| U13 | See which topics and openings land | The AI suggests tags without seeing results. The user confirms them, then the program tests them | 0.1 |

### Writing the next post
| ID | The user wants to | What SocialDebrief does | Release |
|---|---|---|---|
| U14 | Check a draft before posting | Shows similar past posts, how they did and up to three specific edits | 0.1 |
| U40 | Sound like themselves | **Voice check:** shows where a draft drifts from how they normally write | 0.2 |
| U45 | Check a draft with little or no history | **Basic draft checks:** opening length, link placement, paragraph length, questions and reading level | 0.1 |
| U15 | Choose between two openings | Compares each with the user's own past openings, without predicting a winner | 0.2 |
| U16 | Reuse old ideas well | Lists strong older posts worth updating or expanding | 0.2 |
| U17 | Collect their own best openings | Builds a list of opening lines with results, from their posts only | 0.2 |
| U18 | Avoid repeating themselves | Warns when a draft is very close to a recent post | 0.2 |

### Testing and improving
| ID | The user wants to | What SocialDebrief does | Release |
|---|---|---|---|
| U19 | Know what to try next | Proposes one change, the posts needed and what result would count, before the test starts | 0.2 |
| U20 | Know if a change helped | Reads the next export and answers yes, no or too early | 0.2 |
| U21 | Know if a test is realistic | Says when it would take too many posts to get an answer | 0.2 |
| U22 | Do a monthly or quarterly review | Writes a one-page local report with findings, tests and changes | 0.2 |

### Learning over time
| ID | The user wants to | What SocialDebrief does | Release |
|---|---|---|---|
| U31 | Keep what they have learned | **My playbook:** a local file of what is supported, not supported and untested for them | 0.1 |
| U44 | See what is new since last time | **What changed:** a five-line summary after each export | 0.1 |
| U46 | Start with something in the playbook | **Starter playbook:** a few ideas to track, all marked Untested | 0.1 |
| U47 | Remember to export | **Calendar reminder:** an optional monthly reminder file for any calendar app | 0.1 |
| U32 | Use those lessons when writing anywhere | Any AI tool can read the playbook file | 0.1 |
| U33 | Find out how good their instincts are | **Call your shot:** guess above or below typical before posting, then see the result | 0.1 |
| U34 | Check popular advice | **Myth check:** "Do links hurt *me*?" answered from their own posts | 0.1 |
| U35 | Connect posts to real outcomes | **Real results:** note leads, sales, invitations or messages against a post | 0.1 |
| U36 | Compare new and old posts fairly | **Same-age comparison:** uses results recorded at a similar age | 0.1 |
| U37 | Look back on their year | **Honest year in review:** a card with best posts, a myth tested and a lesson learned | 0.2 |

### Keeping control of data
| ID | The user wants to | What SocialDebrief does | Release |
|---|---|---|---|
| U23 | Know what the AI will see | Explains what will be read, and asks before using post text the first time | 0.1 |
| U24 | Use only numbers with the AI | Numbers-only mode leaves out the text of all past posts | 0.1 |
| U25 | Keep their history | Merges repeat exports, because the Excel export only reaches back 365 days | 0.1 |
| U26 | Delete everything | `socialdebrief purge` removes stored data and leaves the original files alone | 0.1 |
| U27 | Share results safely | Exports a report with post text and exact numbers hidden if wanted | Later |

### Growing
| ID | The user wants to | What SocialDebrief does | Release |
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
10. **The AI may tag, never judge its own tags.** It suggests topics and opening styles without seeing results. The user confirms them, and the program does the testing.
11. **The user owns the playbook.** It is a plain file. Nothing is added or removed without a yes.

## 7. Features and releases

### v0.1.0: load, see, ask, check, remember

**Foundation**
- **Loader** for the LinkedIn posts CSV, analytics Excel file and archive
- **Spreadsheet loader** for any CSV or Excel file with post text and metrics together
- **Matching** of metrics to post text, with a visible match rate
- **`socialdebrief doctor`** for files that won't load
- **History:** repeat exports are merged, keeping each dated result
- **Goal setting, numbers-only mode, demo and purge**
- **Platform namespaces**, with LinkedIn as the only platform
- **macOS** support. Windows and Linux may work, but are untested in v0.1.0

**Skills**

| Skill | What it does | Use cases |
|---|---|---|
| `socialdebrief-whats-working` | Findings, best and weakest posts, quiet winners, what changed and myth check | U4 to U7, U9 to U11, U34, U43, U44 |
| `socialdebrief-check-draft` | Basic checks, similar past posts, playbook lessons and specific edits | U14, U45 |
| `socialdebrief-explain-post` | Compares one post with the user's typical post | U8 |
| `socialdebrief-tag-posts` | Suggests topics and opening styles for the user to confirm | U13 |
| `socialdebrief-playbook` | Shows, updates and explains the playbook | U31, U32, U46 |
| `socialdebrief-call-shot` | Records a guess before posting and settles it later | U33 |
| `socialdebrief-log-result` | Records a lead, sale, invitation or message | U35 |

**Page:** a dashboard with six tabs, running from broad to specific: Overview, Trends, Patterns, Advice check, Posts and Playbook. Each tab puts the headline first and more detail further down.
- **Overview** opens with the user's biggest insight in one sentence, the evidence and what to try next. Then come typical numbers, more insights, a map of every post by reach and response, and what changed. Everything opens the posts behind it
- **Insights** are facts about past posts, or come from a tested pattern with its label and range. The terminal, the AI tool and the page all give the same ones
- **Trends** shows posts and typical impressions by month, each post against the typical one, and the mix of formats
- **Advice check** shows the myth check
- **Posts** has rankings and the full table. Choosing one post shows it beside the typical post

#### Instant start
- Works with the posts CSV or the analytics Excel file alone
- Shows best, weakest and quiet winner posts, with links to them
- If the file holds only top posts, it says so, and shows no "weakest" list
- Lists what unlocks when the archive arrives

#### What changed
- At most five lines after each new export: new posts, the biggest rise or surprise, settled guesses, playbook suggestions and anything missing
- Compares dated results, so growth on older posts isn't mistaken for new posts

#### Basic draft checks
- Measured by the program and useful with no history: opening length, link placement, paragraph length, questions, hashtags and reading level
- Labelled as **readability and structure**, never as what LinkedIn's algorithm wants
- The opening is shown roughly as a phone would cut it off. The cut-off length comes from outside sources, not LinkedIn **[CONFIRM]**

#### Why did this post stand out?
- Shows how far the post was from the user's typical post, and which of its traits are unusual for them
- Lists up to three possible reasons, each marked as a guess
- May suggest adding one to the playbook as Untested. One post never proves a lesson

#### Calendar reminder
- `socialdebrief remind` makes a monthly reminder file that the user opens in their own calendar app
- Off unless asked for. It says only "Export your posts", with no personal data and no network use

#### My playbook
- A readable file, `playbook.md`, in the user's own storage folder
- Each entry has the lesson, status, evidence, number of posts, range and date last checked
- **Starts with four ideas marked Untested:** links in the text, a question at the end, length and format. The user can remove any of them
- Statuses are **Supported**, **Leaning**, **Not supported so far**, **Untested** and **My own rule**
- Every new export rechecks the entries and lists what changed. The user approves changes
- "Not supported so far" means no large effect was found. It never means "proven false"
- It holds no post quotes unless the user adds them, so it is safer to share with an AI

#### Call your shot
- Before posting, the user guesses whether the post will beat their typical post on their chosen goal
- The guess is dated and can't be changed later
- It is settled from an export made at least 7 days after posting
- Each guess gets its own result as soon as it is settled, so there is something to see after the first one
- The overall score always shows the number of guesses. Below 20, it says "too early to judge"

#### Myth check
- Part of `socialdebrief-whats-working`, not a separate skill
- Covers only advice that the exports can test: links in the text, a question at the end, post length, hashtag count and weekday
- Says plainly when advice can't be tested, such as "the first hour decides everything"
- Uses the same tests and labels as Patterns, so the two never disagree

#### Real results
- The user records the type, date, linked post and an optional value or note
- Shown as counts beside posts. No conclusion is drawn from a handful of results
- The link between a post and a result is the user's own view, and is labelled that way

#### Same-age comparison
- Each export is a dated snapshot, so a post's results are stored with its age at that time
- Posts are compared at about 7 and 28 days, when snapshots within two days of those ages exist
- Otherwise it uses lifetime totals and says so. Occasional exporters will mostly see lifetime totals

#### Spreadsheet loader
- The user names the file. SocialDebrief suggests which column is which, and the user confirms
- It needs a date, an impressions column and at least one engagement column. Text is optional but recommended
- The column choices are saved, so the next load needs no setup
- Posts already loaded from LinkedIn's files are matched, not duplicated
- **Why it matters:** it avoids the matching problem and is the fallback if LinkedIn's files can't be joined

#### `socialdebrief doctor`
- Reports the file type, sheet names, column names, row count, detected date style and the step that failed
- Never includes cell values, post text, links, names, file paths or file names
- Shows the whole report before saving it. The user decides whether to attach it to a GitHub issue. Nothing is sent automatically

### v0.2: guided tests and wider views
- **Skills:** `socialdebrief-next-test`, `socialdebrief-review-test`, `socialdebrief-report`, `socialdebrief-audience-fit`, `socialdebrief-campaign`, `socialdebrief-voice-check` and `socialdebrief-year-review`
- **Pages:** Audience, Campaigns and Year in review
- **Tests page** with planned, running and finished tests
- The opening-line list, reuse ideas, repeat warnings and a check on falling reach

A guided test must state its chance of finding a 2x effect before it starts. If that chance is under 50%, SocialDebrief advises against running it.

#### Audience fit
- The user describes the audience they want: job titles, seniority, industries, company sizes or places
- SocialDebrief compares that with the demographics in LinkedIn's Excel file, for followers and viewers where both exist **[CONFIRM]**
- It covers the whole audience, not single posts, and says so
- LinkedIn lists only the largest groups, so a missing group means "not shown", never "zero"

#### Campaigns
- The user names a campaign and picks its posts. The AI may suggest posts, but only the user adds them
- Shows reach, engagement and logged results, compared with the user's typical posts from the same period
- Reports what happened without claiming the campaign caused it

#### Voice check
- Measures the user's past posts: sentence length, contractions, first person, questions, punctuation, line breaks and favourite words
- Shows up to three places where the draft differs most, with the user's usual range
- Needs at least 20 past posts with text. The user can leave out posts they didn't write themselves
- It compares the user with themselves. It is not an AI detector and gives no verdict on who wrote the draft

#### Honest year in review
- One card with best posts, a myth tested, a lesson learned and one thing that didn't work
- Made on the user's computer and saved only when they ask. Nothing is posted for them
- Exact numbers and logged results are hidden unless the user turns them on
- Works with a partial year and says which dates it covers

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
| L11 | Merge a newer export without losing older results | Each result keeps its export date, and overlapping exports create no duplicate posts |
| L12 | Find the export date, or ask for it | Post age is never guessed |
| L13 | Work on macOS. Windows and Linux are untested in v0.1.0 | Loading tests pass on macOS |
| L14 | Load a user's spreadsheet only after they confirm the columns | No column is used on a guess |
| L15 | Avoid duplicates when a spreadsheet and LinkedIn's files overlap | Overlapping test files give one copy of each post, with sources recorded |
| L17 | Give useful results from one metrics file, without the archive | Best and quiet winner posts appear with no text loaded |
| L18 | Never hold up the first results with questions about uncertain matches | Uncertain posts are left out of text answers until the user decides |
| L16 | Give `doctor` reports no personal data | A test file full of marked private values leaves no trace in the report |

### 8.2 Matching metrics to text
| ID | Requirement | Done when |
|---|---|---|
| M1 | Match by post ID first, then by the time stored in the ID, then by date and text | Each match records its method |
| M2 | Never silently accept an uncertain match | Uncertain pairs are listed for the user |
| M3 | Always show the match rate | It appears in the load report and on the page |
| M4 | Work without text | Metrics still show, and text-based answers say what is missing |
| M5 | Count reposts without added text separately | They don't lower the match rate |
| M6 | Never visit LinkedIn to find a match | The network test passes |
| M7 | Give each post one permanent SocialDebrief ID and keep every LinkedIn ID as an alias | A post keeps its ID when a later export uses a different LinkedIn ID |

### 8.3 Analysis
| ID | Requirement | Done when |
|---|---|---|
| A1 | Show the engagement rate formula wherever the rate appears | It is on the page and in answers |
| A2 | Compare each post with the user's typical post from the same period | A growing audience creates no false pattern in test data |
| A3 | Leave posts under 7 days old out of comparisons | They are visible and marked "too new" |
| A4 | Label patterns Likely, Weak, Nothing clear or Not enough posts | Section 12 rules are followed |
| A5 | Allow for testing many patterns at once | Random data gives a "Likely" in at most 10% of reports, and any label at all in at most 25% |
| A6 | Give the same result for the same input | Repeat runs are identical |
| A7 | Say that a pattern is not proof of cause | This appears with every pattern |
| A8 | Give the number of posts beside every average | No average appears without one |
| A9 | Give a range with every effect size | No finding appears without a range |
| A10 | Compare posts at a similar age when snapshots allow | The method used is named in the answer |
| A11 | Count tag tests in the allowance for many patterns | Adding tags makes "Likely" harder to reach, never easier |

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
| S11 | Label basic draft checks as structure and readability | No answer links them to the algorithm |
| S12 | Mark reasons for one post's result as guesses | No single-post answer claims a cause |
| S10 | Say what a draft check can and can't do in numbers-only mode | It uses measurements and results of past posts, without their text. The draft itself is still visible to the AI if the user pastes it |

### 8.5 Tags, playbook and other user records
| ID | Requirement | Done when |
|---|---|---|
| K1 | Suggest tags without showing the AI any results | Tagging output contains no metrics |
| K2 | Test only tags the user confirmed | Unconfirmed tags never appear in findings |
| K3 | Keep confirmed tags until the user changes them | Repeat runs give the same groups |
| K4 | Add or change playbook entries only after a yes | A test confirms no silent change |
| K5 | Keep the user's own edits when the playbook updates | Hand-written notes survive a new export |
| K6 | Link each playbook entry to its evidence | The entry opens the posts behind it |
| K7 | Lock guesses once made, and discard any made after the post was published | Changed guesses are refused. Late ones are dropped when an export shows the publish date |
| K8 | Settle guesses only with results at least 7 days old | Early exports leave them open |
| K9 | Match a guess to its published post by text, and ask when unsure | No uncertain match is accepted silently |
| K10 | Show real results as counts, without claiming cause | Checked in test answers |
| K16 | Mark starter playbook ideas as Untested until the data says otherwise | A new playbook has no other status |
| K17 | Keep the what changed summary to five lines, all from the program | Checked with two test exports |
| K18 | Make calendar reminders only on request, with no personal data | The file contains only the title, date and repeat rule |
| K11 | **v0.2:** Treat groups missing from audience data as "not shown" | Never displayed as zero |
| K12 | **v0.2:** Add posts to a campaign only when the user agrees | Suggested posts stay out until confirmed |
| K13 | **v0.2:** Calculate voice measures in the program | The same draft and posts always give the same result |
| K14 | **v0.2:** Never say a draft was written by AI | Checked in test answers |
| K15 | **v0.2:** Hide exact numbers and logged results on the year card by default | The default card contains neither |

### 8.6 Page
| ID | Requirement | Done when |
|---|---|---|
| P1 | Label missing data instead of drawing zero | Checked with partial test data |
| P2 | Sort and filter 1,000 posts without delay | Responds within one second |
| P3 | Load nothing from the internet | Works with the network off |
| P4 | Work by keyboard and screen reader, in light and dark | Accessibility check passes |
| P5 | Open at a chosen view or set of posts | Links from the AI's answers land correctly |
| P6 | Mark demo data on every screen | Demo and real data are never mixed |
| P7 | Show patterns with labels, ranges and post counts | Thin data is visibly set apart |
| P8 | Show the playbook, with each entry linked to its posts | The page matches `playbook.md` |
| P10 | Offer accessibility settings on every tab: colours, larger text, higher contrast and less motion | Choices are kept between visits, and Reset returns to the computer's own settings |
| P9 | **v0.2:** Show Audience, Campaigns and Year in review | Each explains what is missing when data is thin |

## 9. Platform namespaces

LinkedIn is the first platform, not a special case. Each platform has a short, permanent key, such as `linkedin` or `facebook`.

| Area | Pattern | LinkedIn example |
|---|---|---|
| Code | `socialdebrief.platforms.<platform>` | `socialdebrief.platforms.linkedin` |
| Shared code | `socialdebrief.core` | Contains no platform logic |
| Post ID, permanent | `<platform>:post:<local id>` | `linkedin:post:000123` |
| Platform's own IDs, kept as aliases | `<platform>:<type>:<id>` | `linkedin:activity:7100000000000000001` |
| Playbook | `<storage>/playbook.md` | `~/.socialdebrief/data/linkedin/default/playbook.md` |
| Storage | `~/.socialdebrief/data/<platform>/<account>/` | `~/.socialdebrief/data/linkedin/default/` |
| Command | `socialdebrief <verb> --platform <platform>` | `socialdebrief load --platform linkedin PATH` |
| Page address | `/<platform>/<account>/<view>` | `/linkedin/default/posts` |
| Platform-only metric | `<platform>.<metric>` | `linkedin.sends` |
| Platform-only format | `<platform>.<format>` | `linkedin.document` |
| Docs and tests | `docs/platforms/<platform>/`, `tests/fixtures/<platform>/` | `docs/platforms/linkedin/` |

**Shared metric names:** `impressions`, `reach`, `reactions`, `comments`, `shares`, `saves`, `followers_gained`. A shared name doesn't mean the same measurement on two platforms.

**Skills are shared, not copied.** `socialdebrief-whats-working` serves every platform and reads that platform's notes for its facts and limits. The `socialdebrief-` prefix avoids clashes with other skill packs.

On Windows, storage uses the user's application data folder.

**Each platform supplies:** file detection, a loader, a metric list, a list of files it may open, a list of testable myths, and notes with evidence and export steps.

| ID | Requirement | Done when |
|---|---|---|
| N1 | Core code contains no platform-specific logic | An automated check enforces it |
| N2 | A new platform needs no change to core code | Proven with a made-up test platform |
| N3 | Raw numbers are never added or ranked across platforms | No such view or command exists |
| N4 | `--platform` can be left out when only one has data | With two or more, the program asks |
| N5 | Outside plugins are not loaded in v0.1.0 | Third-party code would weaken the privacy promise |

## 10. LinkedIn data: what we can and can't get

### Files
| File | What it gives | Confidence |
|---|---|---|
| **Posts CSV**, from Content analytics, "Most recent posts performance", "Show all posts", Export | One row per post with lifetime totals. A third-party guide lists impressions, members reached, followers gained, reactions, comments, reposts, saves and sends | Export confirmed by LinkedIn Help. Exact columns **[CONFIRM]**. Another project reads this export as an Excel file with a "POST PERFORMANCE" sheet and 19 columns, so the loader accepts both |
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
9. **The December 20, 2026 change** affects the connections export, which SocialDebrief never opens. LinkedIn's help page still lists Shares, but we haven't seen an archive made after that date **[CONFIRM]**. See [learnings](learnings.md).
10. **The archive may come as several ZIPs,** with a number added to the posts file name. One outside guide reports this **[CONFIRM]**. The loader handles both.

### The biggest unknown: matching
In another project's test file, the archive links to posts by `share` ID. The analytics links we saw in code use `activity`, `share` or `ugcPost` IDs. The same post may therefore have a different number in each file.

**First evidence (2026-12-25).** We tested one person's public archive and top posts file from 2024. No IDs matched, as feared. But each ID also stores the time it was made, and by that time all 52 posts matched, each within 2 seconds. LinkedIn doesn't document this. In six people's public archives, that time agreed with the archive's own date for all 607 posts checked, which also shows those dates are in UTC. This is one person's pair of files, so the field test (M7) still has to confirm it on current exports.

Order used, stopping at the first confident result:
1. Same ID after decoding the link
2. IDs made within 5 seconds of each other, when neither post has a second candidate
3. Same day, give or take one, plus opening words that appear in the post link, or the same text
4. IDs made within 60 seconds, or the only unmatched post on both sides for that date: marked uncertain
5. Ask the user

Posts scheduled in advance are untested. Their IDs might be made before they are published **[CONFIRM]**.

**If this fails on real data, the simple setup disappears.** It could not be tested on current exports before building, because no more real files were available. The field test checks it before release. The fallback is the spreadsheet loader, which works for people whose text and metrics already sit together, but asks more of everyone else.

### Another official route: LinkedIn's portability API
LinkedIn offers an API that lets members in the EU, EEA and Switzerland access their own data. It isn't open to members elsewhere. It would need network access and LinkedIn's approval, so it is **not in v0.1.0**, which stays file-only.

### Not available
Dwell time, the names of people who saw or engaged with a post, and why LinkedIn showed it. The first is not in any export LinkedIn's help pages describe.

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

**How much do results vary?** We checked one public file of 998 usable posts by a single author, using totals only. After comparing each post with its neighbours, the spread in impressions on a log scale was 0.9 to 1.1, depending on the measure. The spread in engagement rate, using reactions and comments only, was about 0.7. One person proves little, so we plan for 0.7 to 1.1 **[CONFIRM]**.

**Chance of earning a "Likely" label,** using the real test and the rules below. Each cell runs from the high-variation case to the low one.

| Posts in each group | A real 2x difference | A real 1.5x difference |
|---|---|---|
| 15 and 15 | 18% to 48% | 7% to 15% |
| 15 and 60 | 32% to 72% | 9% to 26% |
| 30 and 30 | 41% to 85% | 13% to 34% |
| 30 and 60 | 56% to 93% | 19% to 47% |
| 60 and 60 | 75% to 99% | 29% to 67% |

**Chance that medians look 1.5x apart when nothing is different:**

| Posts in each group | Chance |
|---|---|
| 8 | 32% to 53% |
| 15 | 20% to 41% |
| 30 | 6% to 24% |
| 60 | 1% to 10% |

*Method for the first table: `tools/simulate.py`, run on 2026-12-26 with 4,000 made-up reports per cell and spreads of 0.7 and 1.1, assuming bell-shaped variation on a log scale. To save time it used 1,000 shuffles, not the 10,000 the product uses. The second table is from an earlier run of 4,000 to 6,000 reports per cell and doesn't depend on the test.*

**False alarms, same run:** with no real effects, 8.1% to 9.7% of reports had a false "Likely" and 20.5% to 23.1% had any false label. That held when the audience grew tenfold. Both are inside the limits in A5. The ranges contained the true effect 95% to 97% of the time.

**What this means**
1. Most users will find only large differences, and many first reports will say "nothing clear yet". The playbook, draft checks and guesses have to carry the product in that case.
2. **Found effects look bigger than they are.** With 15 posts per group, a real 2x effect typically showed up as 2.6x to 3.7x when it was labelled "Likely". Every finding therefore needs a range.
3. **Short tests rarely settle anything.** With 6 new posts against 60 older ones, a real 2x effect was found only 41% to 71% of the time, even when testing just that one thing. *(From the earlier stand-in test, not repeated.)*

### Rules (proposed)
- **Engagement rate:** (reactions + comments + reposts + saves + sends) / impressions. If some posts lack saves or sends, both groups use only the parts they share, and the answer says so.
- **Relative reach:** a post's impressions divided by the median of up to 10 posts before and 10 after it.
- **Default measure:** engagement rate, because it varied less in our one check. Relative reach is always shown beside it, since engagement rate often falls when a post reaches more strangers. The user's chosen goal can replace the default.
- **Fixed list of patterns:** format, length, link in the text, question at the end, hashtag count, and weekday against weekend.
- **Confirmed tags:** up to four topics or opening styles, chosen before seeing results. They count as extra patterns, so the chances above get lower.
- **Test:** shuffle the labels 10,000 times within time periods, using a fixed seed, then correct for the number of patterns tested.

Labels and playbook statuses match: Likely becomes "Supported" and Weak becomes "Leaning". "Not enough posts" and "Nothing clear" stay "Untested", unless the range rules out a 1.5x effect, which becomes "Not supported so far".

| Label | Rule |
|---|---|
| Not enough posts | Fewer than 8 posts in either group |
| Nothing clear | Enough posts, but neither rule below is met |
| Weak | At least 10 posts per group, medians at least 1.25x apart and p under 0.25 after correction |
| Likely | At least 15 posts per group, medians at least 1.25x apart and p under 0.10 after correction |

**Why "Weak" is strict.** An earlier rule needed only 8 posts and used no correction. In made-up reports with 80 posts and no real effects, it gave at least one false label 41% to 63% of the time. The rule above did so 23% to 24% of the time, and still found a real 2x effect in 63% to 96% of reports. *(3,000 reports per case, 6 or 10 patterns, spreads of 0.7 and 1.1, with the earlier stand-in test.)*

**Why 1.25x and 1.5x both appear.** They do different jobs. A pattern must be at least 1.25x to be worth mentioning. An idea becomes "Not supported so far" only when the range rules out an effect as large as 1.5x. In between, the honest answer is "Untested".

**Known weak spots**
- Real reach may have more extreme outliers than our simulations assume. The field test (M7) must check this with real data.
- The first and last 10 posts have uneven neighbours. With fewer than 30 posts, relative reach uses the median of all posts instead.
- Every like, comment and save counts the same in the engagement rate. A user who cares about saves should set that as their goal.

The thresholds are reviewed once we know how much real posts vary.

### Draft check
Basic checks always run first. When there is enough history, the program finds up to five similar past posts by shared words, format and confirmed tags. The AI then suggests up to three edits, each tied to one of those posts, a playbook entry or marked as general advice. With fewer than three similar posts, it says so. It never predicts impressions.

We test usefulness by hiding a user's latest posts and checking whether similar posts say anything about how they did. If they don't, the skill presents them as examples only.

## 13. Privacy and security

### What goes where
| Data | SocialDebrief | The user's AI provider |
|---|---|---|
| Raw export files | Read locally | Not sent by the skills |
| Calculated numbers | Saved locally | Sent when the user asks a question |
| Post text | Saved locally | Sent for content questions and draft checks, after a notice. Never in numbers-only mode |
| Playbook, guesses and campaigns | Saved locally | Sent when a skill uses them |
| Audience demographics (v0.2) | Saved locally | Sent for audience questions |
| Voice measures (v0.2) | Saved locally | Sent for voice checks. They are numbers and common words, not past posts |
| `doctor` report | Saved only when the user asks | Not sent by the skills |
| Real results, such as leads or sales | Saved locally | Counts only, unless the user asks about the details |
| Messages, connections, contacts | Never opened | Not sent by the skills |

**Honest limit:** an AI tool with file access could open the raw files itself. The skills tell it not to, but SocialDebrief can't enforce that. People who need full privacy should use a local model.

**Allowed claim:** "SocialDebrief sends nothing. Your AI tool sends what it reads to its provider."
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
| X8 | The user wants everything gone | `purge` asks first, offers to keep a copy of the playbook, then deletes stored data and never the original export |
| X9 | Usage tracking | None, including opt-in |
| X10 | Real results name customers or contacts | Notes warn against names, and details are left out of summaries |
| X11 | A `doctor` report or year card reveals private data | The user sees everything in it before it is saved |

**Platform rules:** section 8.2 of LinkedIn's User Agreement bans software that scrapes or copies its services, including browser plugins. SocialDebrief reads only files the member exported. This is a design position, not legal advice.

## 14. Competition

Based on reading documentation and some code on 2026-12-25. We did not run these tools. Star counts are from the same day and cover whole repos, not single skills.

### Open source
| Project | Stars | What it does | Gap we see |
|---|---|---|---|
| `alirezarezvani/claude-skills` | 31,632 | Its LinkedIn skill runs locally on the user's own data, tests patterns with shuffling, plans experiments and refuses weak conclusions. It includes a template for logging leads and enquiries by hand | Expects its own column names. Topic and length are supplied as columns, not read from the post. Its engagement rate leaves out saves and sends |
| `sergebulaev/linkedin-skills` | 6,847 | Writing, commenting and draft audits. **Keeps a lasting rules file** that changes only with the user's approval | Its rules come from the user's edits, complaints and hand-written posts, not from tested results. We found no export loading. Some features need outside services |
| `charlie947/social-media-skills` | 5,026 | Builds a dashboard from the Excel export. **Its `post-scorer` already checks drafts against the user's own post history** | The AI does the calculations, giving scores from 1 to 10 based on the top 10% of posts. History comes from an export or a paid scraper |
| `BenAbdou1001/creator-analytics` | 25 | Stores exports from four platforms, compares posts with the user's typical post and connects to AI tools | Needs a PostgreSQL database. Aimed at archiving more than writing advice |
| `TaplioOfficial/taplio-linkedin-claude-skills` | 12 | Compares top and bottom posts, checks drafts and suggests actions | Requires a Taplio account |
| `belsterns/linkedin-insights` | 9 | Private browser dashboard | Charts only |
| `obrenoalvim/linkedin-insights` | 1 | Private browser dashboard with weekday, topic and momentum views in two languages | We saw no significance testing, AI advice or draft check |

### Paid
| Product | What it does | Gap we see |
|---|---|---|
| **AuthoredUp** | Imports the LinkedIn archive, collects post analytics and **connects posts and metrics to Claude and ChatGPT**. The closest paid rival | Needs an account and a subscription. Its pricing page says fuller analytics come from its browser extension |
| **Taplio** | Writing, scheduling and analytics, with a connection to AI tools | Needs an account |

### What this means
None of these is different enough alone: privacy, honest statistics, dashboards, draft checks, or a saved rules file. Each already exists somewhere.

### Where SocialDebrief can win
The combination, for people who want no account, extension or subscription:
1. Reads LinkedIn's real files with no manual reshaping, or a spreadsheet the user already has
2. Joins metrics to the actual post text on the user's own computer
3. Turns **tested results** into a lasting playbook that any AI can use
4. Checks drafts against that playbook and the posts behind it
5. Gives the AI and the local page the same numbers

**Alternative to consider:** contribute a loader to the largest bundle instead of launching a new project. It would reach more people sooner, but gives up the name, the page, the playbook and the path to other platforms.

## 15. Success measures

With no usage tracking, these come from field testing and public signals.

| Question | Target for v0.1.0 |
|---|---|
| Can people start? | 4 of 5 testers see something true about their own posts within 10 minutes of having one metrics file, without help |
| Is matching good enough? | At least 90% of posts matched, with no wrong matches in a hand check |
| Are the numbers right? | Full agreement with a hand-checked sample |
| Is the AI faithful? | No invented numbers across the test questions on each supported tool |
| Is it useful? | 3 of 5 testers change a draft or save a playbook lesson because of it |
| Do they return? | 3 of 5 load a second export within 45 days, measured after release |
| Does the playbook matter? | 3 of 5 have at least three entries, and use it for a draft |

**Stop or rethink if** matching stays under 70% and testers have no usable spreadsheet either, fewer than 2 of 5 testers find it useful, or another project ships the same combination first.

## 16. Risks

| Risk | Likelihood | Impact | Response |
|---|---|---|---|
| Metrics can't be matched to text | High | High | Test first, on real files. Fall back to the spreadsheet loader |
| Most users have too few posts for firm patterns | High | High | Make draft checks, the playbook and guesses useful without patterns |
| The posts CSV hasn't reached everyone | High | Medium | Support the Excel file too, and say what is missing |
| LinkedIn changes its files | High | Medium | Recognise layouts by content, fail clearly and keep a test file for each layout |
| A large skill bundle adds the same features | Medium | High | Ship small and early, focused on real files and matching |
| The AI ignores the skill's rules | Medium | High | Keep all numbers in the program and test every supported tool |
| Terminal setup puts people off | Medium | High | Test installation first with real people |
| Users read patterns as proof | Medium | Medium | Fixed labels, ranges and wording, with guided tests in v0.2 |
| v0.1.0 is too big to finish or test well | High | High | Build in the order in section 17. Each milestone must work alone, and the owner can release early if M5 already proves useful. Seven skills may still confuse an AI, so routing is tested |
| New users see little value before patterns appear | High | High | Instant start, basic draft checks, starter playbook and single-post answers |
| People forget to export again | High | High | Calendar reminder and the what changed summary |
| A year card or audience view (v0.2) gets read as proof | Medium | Medium | Show dates, gaps and limits on the card itself |
| Playbook entries go stale or look more certain than they are | Medium | High | Recheck on each export, show dates and ranges, and never say "proven" |
| AI tags shape the results | Medium | High | Hide results while tagging, require confirmation and keep tags fixed |
| A paid tool already does enough | Medium | Medium | Focus on people who want no account, extension or subscription |
| Upkeep grows with each platform | Medium | Medium | Add one only with real demand and a maintainer |

## 17. Milestones and release gates

**Status on 2026-12-26**

| Milestone | Status |
|---|---|
| M0 Data check | Moved into M7. No more real files were available |
| M1 Loader and history | Built. Tests pass on macOS. Windows and Linux are not part of v0.1.0 |
| M2 Analysis | Built. Random-data and planted-pattern tests pass, and the main section 12 table is repeated. The real-data check moved into M7 |
| M3 Core skills | Built. Ten live tests in Claude Code with Sonnet passed: right skill each time, every number traced to the program, and a planted instruction ignored. Codex, Cursor and Gemini CLI are untested |
| M4 Page | Built. Security and offline tests pass. Keyboard, contrast and structure were checked. No screen reader has been tried |
| M5 Playbook | Built, and its tests pass |
| M6 Learning extras | Built, and their tests pass |
| M7 Field test | Not started |
| M8 Release 0.1.0 | Not started |

| Milestone | Outcome | Gate |
|---|---|---|
| **M0 Data check, now part of M7** | Real files from the owner and two or three volunteers, each checked on their own computer. None are added to the repo | Match rate for each person. At least 90% for all means go, 70% to 90% means fix first, under 70% for most means fall back to the spreadsheet loader, or stop. Also ask each person whether they already keep such a spreadsheet |
| **M1 Loader and history** | All three LinkedIn files and user spreadsheets load, match and merge. Instant start and `doctor` work | Loading and matching requirements pass on macOS |
| **M2 Analysis** | Numbers, labels, ranges, tags and same-age comparison | Random-data and planted-pattern tests pass. Section 12 tables are repeated with the real test |
| **M3 Core skills** | `whats-working`, `check-draft`, `explain-post` and `tag-posts` | Faithfulness tests pass on each supported tool |
| **M4 Page** | Overview, Trends, Patterns, Advice check and Posts | Security, offline and accessibility checks pass |
| **M5 Playbook** | The playbook file, skill and page view, starter ideas, what changed and the reminder, tested across two exports | Nothing changes without approval, and user edits survive |
| **M6 Learning extras** | Call your shot and real results | Their section 8.5 requirements pass |
| **M7 Field test** | At least five people use it on their own data. Includes the M0 data check, and M2's check of how much real posts vary | The M0 gate is met, and section 15 targets are reviewed |
| **M8 Release 0.1.0** | Public release, if the owner approves | All gates below are met |

**v0.1.0 ships only when:**
- [ ] The M0 data check passed, as part of the field test
- [ ] Every v0.1.0 requirement has a passing test
- [ ] The network-off and security tests pass
- [ ] Skills pass on every AI tool named in the README, and plain questions reach the right skill
- [ ] Field test results are written up, including failures
- [ ] No real user data is in the repo or its history
- [ ] The name has had a trademark check. A web and registry search is done, and trademark registers are not checked
- [ ] Private vulnerability reporting is turned on

## 18. Open questions

1. Can metrics be matched to post text on a current export? One 2024 pair matched fully. **The field test (M7) still has to confirm it.**
2. Does the posts CSV include post text, post type or time of day?
3. Does the Excel file list all recent posts, or only top ones?
4. ~~Which time zone does `Shares.csv` use?~~ UTC, in all six archives checked. See section 10.
5. How much do posts vary for people other than the one author we checked?
6. Which AI tools does v0.1.0 officially support? Only Claude Code is tested so far.
7. Do the demographics cover viewers as well as followers, and how many groups are listed?
8. Does the archive hold reaction and comment counts? LinkedIn Help doesn't list them, but AuthoredUp's pricing page says the export has them.
9. Do people without a coding tool want this enough to justify a no-terminal version?

## 19. Decisions

**Decided by the owner**
- Open source, run by users on their own data, with no upload to us
- Users install a package or clone the repo, point to their data and work through prompts or skills
- Metrics open on a `localhost` page
- The name is SocialDebrief. It was SignalPost until 2026-12-26, when we found another product with that name, then briefly PostHindsight (not catchy) and DidThatLand (no link to social posts)
- LinkedIn first, with namespaces so Facebook and others can follow
- The repo is private for now
- v0.1.0 includes the playbook, call your shot, myth check, real results and same-age comparison, plus all fixes from the 2026-12-25 review
- v0.1.0 also includes the spreadsheet loader and `doctor`
- After the Gemini review: v0.1.0 gains instant start, what changed, basic draft checks, the starter playbook, single-post answers and calendar reminders
- Audience fit, campaigns, voice check and year in review move to v0.2. Myth check becomes part of "What's working?"
- The real-data checks in M0 and M2 move into the field test (M7), so building could go on without more exports (2026-12-26)
- The page has an accessibility toggle (2026-12-26)
- The page is a dashboard with clickable insight tiles and tabs that run from broad to specific (2026-12-26)

**Proposed here, awaiting the owner**
- Python for the local program
- The MIT licence, now in the repo and easy to change before release
- Which other features wait for v0.2 or Later
- Engagement rate as the default measure
- Sample size rules, the 7-day cutoff and success targets
- Skill, command and storage names
- The features listed as "Not planned"
- Choices made while building M2: each format is compared with all other formats, hashtags are tested as three or more against fewer, and shuffling uses rank totals within time periods
- Same-age results are used only when at least 30 posts, and at least half of all posts, have them. Otherwise lifetime totals are used

## 20. Sources

**LinkedIn**
- [An Industrial-Scale Sequential Recommender for LinkedIn Feed Ranking](https://arxiv.org/html/2602.12354v1), February 2026
- [Large Scale Retrieval for the LinkedIn Feed using Causal Language Models](https://arxiv.org/html/2510.14223v1), October 2025
- [LiRank: Industrial Large Scale Ranking Models at LinkedIn](https://arxiv.org/html/2402.06859v1), February 2024
- [View your creator analytics](https://www.linkedin.com/help/linkedin/answer/a704175)
- [Combined post analytics](https://www.linkedin.com/help/linkedin/answer/a701208)
- [Data archive contents](https://www.linkedin.com/help/linkedin/answer/50191)
- [Member portability APIs](https://www.linkedin.com/help/linkedin/answer/a6214075)
- [User Agreement](https://www.linkedin.com/legal/user-agreement)

**Outside studies and guides**
- [Buffer: Do links hurt your reach on LinkedIn?](https://buffer.com/resources/data-linkedin-links/), December 2026
- [Melanie Goodman: LinkedIn year-end checklist](https://melaniegoodmanlinkedinconsultant.substack.com/p/linkedin-year-end-checklist), for the posts CSV steps and columns

**Outside review**
- [Gemini review of version 0.3](https://gemini.google.com/app/9aa312c8c300b458), Helium at Medium, 2026-12-25. The link opens only for the owner. Its points were checked before use

**Data used for a spread check only**
- [BrianClone/linkedin_posts](https://huggingface.co/datasets/BrianClone/linkedin_posts). It has no licence, so it is not copied, quoted or used in tests

**Paid products**
- [AuthoredUp pricing and features](https://authoredup.com/pricing)
- [AuthoredUp: analyze LinkedIn posts with Claude](https://authoredup.com/blog/analyze-linkedin-posts-with-claude)

**Projects reviewed**
- [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills)
- [sergebulaev/linkedin-skills](https://github.com/sergebulaev/linkedin-skills)
- [charlie947/social-media-skills](https://github.com/charlie947/social-media-skills)
- [BenAbdou1001/creator-analytics](https://github.com/BenAbdou1001/creator-analytics)
- [TaplioOfficial/taplio-linkedin-claude-skills](https://github.com/TaplioOfficial/taplio-linkedin-claude-skills)
- [belsterns/linkedin-insights](https://github.com/belsterns/linkedin-insights)
- [obrenoalvim/linkedin-insights](https://github.com/obrenoalvim/linkedin-insights)
- [alexewerlof/linkedout](https://github.com/alexewerlof/linkedout), for the archive's file layout
