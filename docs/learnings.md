# Learnings

*Last updated 2026-12-26.*

## The ten that matter most
1. Test on real data as early as you can. Real posts broke our top insight in one minute.
2. Test repeat use. The worst bugs needed months of exports, a second file or a correction.
3. Say what is true, how sure we are and what to do next. People learned nothing from a number alone.
4. Always show the range, because small groups exaggerate a difference.
5. We depend on files LinkedIn controls, and it changed one while we were building.
6. Open the page and look at it. The tests have passed while it was broken.
7. Install the built package early, on the oldest supported Python.
8. Run AI skills live, and check the steps as well as the answer.
9. Agree the name first. We did three full renames in one day.
10. Read the text for personal data as well as scanning for it.

## Contents
- [Expected and not expected](#expected-and-not-expected)
- [LinkedIn data](#linkedin-data)
- [Statistics](#statistics)
- [Dashboard](#dashboard)
- [The full review](#the-full-review)
- [An outside review of the docs](#an-outside-review-of-the-docs)
- [Testing](#testing)
- [AI skills](#ai-skills)
- [Packaging and platforms](#packaging-and-platforms)
- [Privacy](#privacy)
- [Writing the docs](#writing-the-docs)
- [Naming](#naming)
- [What we would do differently](#what-we-would-do-differently)

## Expected and not expected

### What went as expected
| We expected | What happened |
|---|---|
| IDs wouldn't match between LinkedIn's files | None did in the public pair we checked. Matching by time did the job |
| Most people would have too few posts for firm patterns | The simulation with the real test agrees. Chances were slightly lower than the first estimate |
| The strict rules would keep false findings low | At first, false "Likely" labels appeared in 8.1% to 9.7% of reports with no real effect. The limit is 10%, so there was little room to loosen them. A later, stricter rule brought it to 6.5% to 8.2% |
| Shared code could stay free of LinkedIn logic | It did, and an automated check enforces it |

### What we didn't expect
| Surprise | What it changed |
|---|---|
| The IDs hide the time each post was made | It gave us a matching method LinkedIn doesn't document, so it could stop working |
| We ran out of real files before the data check | M0 was meant to come first. We built M2 to M6 without it, and that risk is still open |
| LinkedIn changed its export while we were building | The change covers connections, but it showed how much we depend on a file we don't control |
| The page and the AI could disagree by rounding alone | All results are now rounded in the program |
| Python's small web server looks up the computer's name when it starts | That can touch the network, so we turned it off |
| The build followed our shortcut links to the skills, then left out the real folder | The package now lists exactly what goes in |
| Hiding post text by default broke 43 tests | Much of the program had assumed the text was always there |
| ZIP files inside a folder were skipped without a word | Our own setup steps lead people to that layout. We found it only by copying how a real download looks, and it is now fixed |
| The first page was correct but dull | We rebuilt it as a dashboard after the owner saw it |

## LinkedIn data
### The December 20, 2026 change cuts connection details, not posts
*Checked 2026-12-26.*

- LinkedIn's [help page](https://www.linkedin.com/help/linkedin/answer/50191) says downloads no longer include the email address, current company and title of a member's connections. SocialDebrief never opens the connections file.
- The same page still lists **Shares**: "date, URL, shared comments, and visibility status". SocialDebrief gets post text from that file.
- Not confirmed: we haven't seen an archive requested after December 20. [One guide](https://www.fluxgraph.app/blog/how-to-export-linkedin-posts) says some people report the posts file is missing, and that its author found it renamed `Shares_<member-id>.csv` in a second ZIP.
- Seen on 2026-12-26: "Basic" archives made after the change have no posts file. The tool said so correctly and told the user to ask for the larger archive. We still haven't seen a larger ("Complete") archive from after the change.
- What to do: request the larger download and look for that file. LinkedIn's request page no longer offers posts as a separate choice (seen 2026-12-26). Until someone does, treat the archive as at risk.

### Our real-data evidence comes from public files
| Public data | What it showed |
|---|---|
| One person's archive and top posts file, from 2024 | All 52 posts matched by time |
| Six people's archives | The time in the post ID agreed with the archive's date for all 607 posts |
| One author's dataset of 998 usable posts | How much results vary from post to post |

- Limits: the matching and variation results each rest on one person, and none of these files is a current export.
- Care: the 998-post dataset has no licence, so we don't copy it, quote it or use it in tests. All test files in this repo are made up.

### What real posts showed us
On 2026-12-26 we ran everything on the public data we could find: 991 usable posts from the dataset above, and 16 public archives.

| We found | What we did |
|---|---|
| A post with 148 impressions and thousands of reactions, giving a "3,021.6% engagement rate". It was our top insight | Impression counts lower than the reactions are now treated as missing |
| Zero impressions on posts from 2015 | Also treated as missing |
| "Tell it again" suggested a post from 2022 | Posts from the last year now come first |
| An opening line that was only a hashtag | We now show the first line that says something |
| No clear patterns in 991 posts | Correct, and useful: five common writing choices made no big difference, so the page now says so |
| One archive with an unusual file name was refused | Any file name with "shares" in it is now accepted |

The demo data had none of these, because it only contains problems we thought of ourselves.

### A current metrics export works
*Checked in December 2026.*

- The file loaded first time and every column was recognised. LinkedIn asks for a **Confirm** after Export, so the guide now says so.
- LinkedIn lists only a few posts at a time, so someone who posts daily has to press **Load more** many times to export a full year.
- Testing beyond made-up data led to three stricter rules:

| The risk | The rule now |
|---|---|
| Telling someone to drop a habit that costs responses but brings views | The advice says it is a choice between views and responses |
| Calling a pattern "Likely" when its range still allows no difference | That is "Weak" at most |
| Calling a post well received on a few reactions | A quiet winner needs at least 10 responses |

- Still untested: matching a current metrics file to post text. The archive that holds the text couldn't be obtained.
- Privacy: no real export, and nothing taken from one, is stored in this repo.

### No more real files are available to us for now
- The project owner has no more exports to load, so we dropped the plan for a field test. Don't make a release depend on people you don't have. Reports from users will show how it does on current exports.
- That makes the spreadsheet loader more important. It is the only source of post text that doesn't depend on LinkedIn's archive.

### Metrics and text can be joined by time
- LinkedIn's files can give the same post different IDs. Each ID also stores the time it was made, which let us match the 52 posts above.
- LinkedIn doesn't document this, and it hasn't been checked on current exports. See section 10 of the [PRD](PRD.md).

## Statistics

- Small groups exaggerate a difference, so always show the range. With 15 posts in each group, a real 2x difference looks like 2.6x to 3.8x when it gets a "Likely".
- Most honest reports will say little. With 15 posts in each group, a real 2x difference gets a "Likely" only 15% to 42% of the time.
- Run statistical tests on many random seeds. A check that used one seed failed by chance.
- When a rule changes, rerun the numbers published about it. The stricter "Likely" rule changed the figures in the PRD. False "Likely" labels fell to between 6.5% and 8.2% of reports, and real effects are found a little less often.

## Dashboard

- The owner looked at the first two versions and saw nothing insightful. Tiles such as "1,082 typical impressions" tell people nothing about themselves. "Posts that end with a question get 2.2x the response, and you skip it in 43 of 71" does.
- A useful insight has four parts: what is true about you, the evidence, how sure we are, and what to do next.
- An honest report can still be interesting. Many striking insights are plain facts and need no test, such as "15 of your 71 posts brought half of all your impressions".
- Go from broad to specific twice: tabs from left to right, and each tab from top to bottom.
- Round numbers in one place. The page showed 2.3x beside a sentence saying 2.2x, because the page and the program rounded separately. The program now sends finished text.
- Build accessibility in from the start. The settings panel came after the design, and its first version hid the name of the selected tab in high contrast.

## The full review
*2026-12-26. We read all the code and reproduced each suspected bug on made-up data before fixing it. All 220 tests were passing at the time.*

| We found | Why the tests missed it | What we did |
|---|---|---|
| After a few monthly exports, posts are compared at one age. Posts no export had caught at that age vanished from the totals and the post list, and could crash the dashboard | No test had several months of exports. This would have hit the most loyal users first | They are always shown, and marked as not compared |
| Adding a new file to a folder and loading it again gave the old files the new date | Tests loaded one file at a time | An old file keeps its date. Two new files can't share one |
| Correcting a column or the date order was ignored as "already loaded" | We tested a corrected export date, but not the other corrections | The new reading replaces the old one |
| One unrelated spreadsheet stopped a whole folder from loading | A test required that behaviour | The file is left out and named |
| Two posts on one day with the same opening words blocked each other's match | Test posts all opened differently | Exact times are settled first |
| Another local program's cookie could lock the user out of the page | Tests sent only our own cookie | We read only our own cookie |
| Semicolon files with many commas in the text were misread | Test posts were short | We check which separator gives even columns |
| AI tools read every post just to find one the user named | We checked that the answer was right, not how it got there | Commands now accept a few words from a post |

- Test repeat use as well as the first run. First-run tests couldn't have found most of the bugs above.
- The folder rule had a test, so it looked deliberate, but it was a bad decision. When a test passes, also ask whether the user would want what it checks.

## An outside review of the docs
*2026-12-26. Gemini read the README, user docs, sample report, PRD, learnings and release checklist. It didn't use the tool, so its scores are opinions. Its verdict was "fix first".*

- Its top concern was that nobody has shown metrics and post text match on a current export. It didn't name any new feature that 0.1.0 must have.
- It rated the top insights, draft check, what changed, the single-post view, `doctor` and the sample report highest. Call your shot and real results came last, along with the advice check.
- Only two insights in the sample report would change its next post: end with a question, and retell the post few people saw. Facts such as "15 posts brought half of your impressions" were interesting but gave it nothing to do.
- The tool suits people who post often. Gemini called it borderline at about 80 posts a year and rarely useful under 30.
- "Nothing clear yet" is honest, but Gemini saw it as a reason to quit. Those users need something useful to do next.
- A risk written in the learnings doesn't reach users. We noted here that the larger archive hasn't been seen since the December 20 change, but the user guide didn't say so. It does now.
- Check a reviewer's claims against the code. Gemini asked for tests we already had, and two of the contradictions it listed weren't contradictions.
- Ask a reviewing AI one question at a time. Two requests with nine questions and three pictures failed. Five short stages with one file worked.

### What we changed after it
- "Nothing clear yet" was true but left people stuck. It now names the pattern closest to an answer and how many more posts it needs.
- Put a doubt where it matters. The README said matching was unconfirmed, but someone loading an archive wouldn't have seen that. The program now asks them to check a few matches right after loading.
- A new line in the program's output reaches the AI's answers too. In the next live test, one answer passed on the request to check a match without being told to.
- Lead the feature list with what people get on day one. Guesses and logged results need months of use, so they moved to the end.
- Keep the script that takes the screenshots. Retaking all twelve took one run, at the same sizes and from the same demo data.

## Testing

- The Python tests can't see a broken page. All of them passed while the Overview showed only an error, because an edit had removed three functions. A test now checks that every function the page calls exists.
- Test data can hide a second pattern. Made-up posts that ended with a question were also longer, so the test found "length" instead.
- Look at the page as well as the tests. The tests passed while the page showed the wrong number above, and while the playbook showed `[object HTMLElement]`.
- Check that a screenshot shows the right thing. One batch captured an empty browser tab, because the command that opens the page had failed.

## AI skills

- Run skills live. In ten live tests every question reached the right skill, every number traced back to the program, and a planted instruction was ignored. They also showed the AI struggling with temporary files, so drafts are now passed straight in.
- Repeat the live tests after a change. We ran all ten questions three times, once under each new name, and the right skill opened every time. That is still one model, Sonnet, in one tool, Claude Code.
- Give the AI finished text, because it repeats raw numbers as they are. One draft check showed "0.076695" as an engagement rate. We fixed drafts only, and then a single-post answer showed "0.20213". The finished text is now made in the one place all commands share. When one command shows a problem like this, look for it in the shared code first.
- A test question can miss its target. We asked to log a client from a post that isn't in the test data. The AI rightly refused to guess, so the logging step never ran, and we had counted it as a pass. Asked about a post that exists, it logged the sale, and we checked the saved record.
- Check that a run has finished before calling it a pass or a failure. One live test looked empty because it was still going.
- Watch how the AI gets its answer. The live questions had passed three times. Reading the steps showed the wasted work, and more post text sent to the AI provider than needed.

## Packaging and platforms

- Install the package before calling it done. The first clean install found two bugs that would have broken the release. The program crashed on Python 3.11, and the package contained no skills. All tests had passed, because they ran from the source folder on a newer Python.
- Passing on macOS says nothing about Windows or Linux. GitHub never managed to start the automated tests, and the owner decided the project doesn't need them there. We run the tests on a Mac before each commit, and the README says Windows and Linux are untested.
- Give PyPI its own short page. It can't show a README's local pictures or diagrams, and links to a private repo lead nowhere.

## Privacy

- Searching for exact values isn't enough to find personal data. A scan for IDs, links and figures found nothing. Reading the text found softer traces: a private link, and sentences that hinted at what one person's data showed. A check now needs a scan and a read-through.
- Keep real files outside the repo folder. Load them into a temporary home and delete that afterwards.
- Findings are personal too. A sentence about what someone's data showed can give away as much as a number. Write down the rule it led to and leave the finding out.
- Check pictures as well as text. Every screenshot comes from the demo and carries its "made up" banner, except close-ups cropped below it.

## Writing the docs

- Writing the user guide tests the product. Taking its screenshots showed a squeezed list and a date one day ahead that no test had caught.
- Use real output in the sample report. The text, the pictures and the AI's answer all came from running the demo, so readers can make the same report themselves.
- Edit for tone at the end, with tools and by reading. The docs had no long dashes, but they were full of bold labels, "X, not Y" lines and short slogans that closed a section. The skills repeated one of those slogans seven times.
- Answer the reader's questions in order: what is it for, what do I put in, what do I get, how do I use it.
- Recheck every user doc after the last code change. The program had a new warning and a new next step that the guide didn't mention, and the README sent people to a support page with nowhere to report how it went.
- Check the README against the released program, claim by claim. Ours opened with advice about Tuesdays, which the program can't test, and it promised more than the program does in a few other places.
- Rerun the sample report and compare it line by line. It still matched.

## Naming

- Search for the name before building the brand. We designed a logo and pushed a repo as SignalPost, then found [another LinkedIn tool](https://signalpost.ai/) with that name that also works with Claude. A two-minute search on day one would have caught it.
- Check live websites as well as package names. WhatLanded was free on PyPI, npm and GitHub, but whatlanded.com is a live tool that shows which moments in a video land.
- PostHindsight had no clash but was long and forgettable. DidThatLand was catchy, but nothing in it said "social posts". SocialDebrief says what it is about and what it does.
- Test a name with no context around it. On PyPI or in a search result there is no logo or tagline to explain it. The owner spotted that DidThatLand failed this only after everything had been renamed.
- Settle the name before renaming the code. We did three full renames in one day.
- A rename also covers the command, the saved-data folder, the environment variable, the skill folders and the links to them, the logo, the screenshots, the GitHub repo and the history notes, which a blind replace makes false.
- Rename while the project is private. Nobody had installed it, so nothing broke for anyone. After a release, each of those changes would break someone's setup.
- A longer name can break the layout. PostHindsight pushed the Accessibility button onto a second line. Look at the page after every rename.
- Show the owner a shortlist before applying a name. PostHindsight was picked and applied to everything before the owner had seen any options. It works better to list the problems of each name too.
- Read a name for its other meanings. PostDoctor was catchy, but it reads as "postdoc", and "doctoring" also means faking, which is wrong for a tool built on honest numbers.
- Check for lookalikes too. PostHunch had no exact clash, but it is close to PostHog, a well-known analytics company.

## What we would do differently
1. Collect several people's fresh exports before writing any code.
2. Show the owner a rough page early, and ask "did you learn anything about yourself?" before polishing it.
3. Try each skill in a live AI tool as soon as it is written. We waited until all seven were done.
4. Decide early whether GitHub should run the tests. Ours failed on every push until we removed them.
5. Install the built package on the oldest supported Python in the first week.
6. Agree the name with the owner before writing it into the code.
7. Test several months of exports, corrections and mixed folders from the first milestone.
8. Write the user guide while building. It finds problems that tests don't.
