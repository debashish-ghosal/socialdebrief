# Learnings

What building SocialDebrief has taught us so far. Newest facts about LinkedIn come first, because they can change the plan.

## Expected and not expected

### What went as expected
| We expected | What happened |
|---|---|
| IDs wouldn't match between LinkedIn's files | None did in the public pair we checked. Matching by time did the job |
| Most people would have too few posts for firm patterns | The simulation with the real test agrees. Chances were slightly lower than the first estimate |
| The strict rules would keep false findings low | False "Likely" labels appeared in 8.1% to 9.7% of reports with no real effect. The limit is 10%, so there is little room to loosen them |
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

### What we would do differently
1. Collect several people's fresh exports before writing any code.
2. Show the owner a rough page early, and ask "did you learn anything about yourself?" before polishing it.
3. Try each skill in a live AI tool as soon as it is written, not after all seven.
4. Get the automated tests running on all three systems first.
5. Install the built package on the oldest supported Python in the first week, not the last.
6. Agree the name with the owner before writing it into the code.

## LinkedIn data

### The December 20, 2026 change cuts connection details, not posts
*Checked 2026-12-26.*

- LinkedIn's [help page](https://www.linkedin.com/help/linkedin/answer/50191) says downloads no longer include the email address, current company and title of a member's connections. SocialDebrief never opens the connections file.
- The same page still lists **Shares**: "date, URL, shared comments, and visibility status". That is where SocialDebrief gets post text.
- **Not confirmed:** we haven't seen an archive requested after December 20. [One guide](https://www.fluxgraph.app/blog/how-to-export-linkedin-posts) says some people report the posts file is missing, and that its author found it renamed `Shares_<member-id>.csv` in a second ZIP.
- **Seen on 2026-12-26:** two fresh "Basic" archives, made after the change, had no posts file. The tool said so correctly and told the user to ask for the larger archive. We still haven't seen a larger ("Complete") archive from after the change.
- **What to do:** request the larger download and look for that file. LinkedIn's request page no longer offers posts as a separate choice (seen 2026-12-26). Until someone does, treat the archive as at risk.

### Our real-data evidence comes from public files
We used files and datasets that people had already put on the internet:

| Public data | What it showed |
|---|---|
| One person's archive and top posts file, from 2024 | All 52 posts matched by time |
| Six people's archives | The time in the post ID agreed with the archive's date for all 607 posts |
| One author's dataset of 998 usable posts | How much results vary from post to post |

- **Limits:** the matching and variation results each rest on one person, and none of these files is a current export.
- **Care:** the 998-post dataset has no licence, so we don't copy it, quote it or use it in tests. All test files in this repo are made up.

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

**The lesson:** demo data only contains the problems we thought of. Real posts broke the top insight in one minute.

### A current metrics export works
*Checked 2026-12-26, on a post performance file exported the same day.*

- The file loaded first time and every column was recognised. LinkedIn asks for a **Confirm** after Export, so the guide now says so.
- LinkedIn lists only a few posts at a time, so someone who posts daily has to press **Load more** many times to export a full year.
- Fresh real data again found what made-up data hadn't:

| We found | What we did |
|---|---|
| Advice to drop a format that got fewer responses but clearly more views | The advice now says it is a choice between views and responses |
| "Likely" on a pattern whose range still allowed no difference | That now earns "Weak" at most |
| A "well-received" post with only a handful of reactions | A quiet winner now needs at least 10 responses |

- **Still untested:** matching a current metrics file to post text. The archive that holds the text couldn't be obtained.
- **Privacy:** the file stayed outside this repo. No post, link or figure from it is stored here.

### No more real files are available to us for now
- The project owner has no more exports to load, so the real-data checks moved into the field test.
- The spreadsheet loader matters more as a result. It is the only source of post text that doesn't depend on LinkedIn's archive.

### Metrics and text can be joined by time
- LinkedIn's files can give the same post different IDs. Each ID also stores the time it was made, and that is how the 52 posts above were matched.
- LinkedIn doesn't document this, and it hasn't been checked on current exports. See section 10 of the [PRD](PRD.md).

## Naming

- **Search for the name before building the brand.** We designed a logo and pushed a repo as SignalPost, then found [another LinkedIn tool](https://signalpost.ai/) with that name that also works with Claude. A two-minute search on day one would have caught it.
- **Check live websites, not only package names.** WhatLanded was free on PyPI, npm and GitHub, but whatlanded.com is a live tool that shows which moments in a video land.
- **Free is not the same as good.** PostHindsight had no clash but was long and forgettable. DidThatLand was catchy, but nothing in it said "social posts". SocialDebrief says what it is about and what it does.
- **Test a name with no context around it.** On PyPI or in a search result there is no logo or tagline to explain it. The owner spotted that DidThatLand failed this only after everything had been renamed.
- **Settle the name before renaming the code.** We did three full renames in one day.
- **A rename is more than find and replace.** It also covers the command, the saved-data folder, the environment variable, the skill folders and the links to them, the logo, the screenshots, the GitHub repo and the history notes, which a blind replace makes false.
- **Rename while the project is private.** Nobody had installed it, so nothing broke for anyone. After a release, each of those changes would break someone's setup.
- **A longer name can break the layout.** PostHindsight pushed the Accessibility button onto a second line. Look at the page after every rename.
- **Show the owner a shortlist, not a decision.** PostHindsight was picked and applied to everything before the owner had seen any options. A shortlist with the problems of each name works better.
- **Read a name for its other meanings.** PostDoctor was catchy, but it reads as "postdoc", and "doctoring" also means faking, which is wrong for a tool built on honest numbers.
- **Check for lookalikes too.** PostHunch had no exact clash, but it is close to PostHog, a well-known analytics company.

## Statistics

- **Small groups exaggerate.** With 15 posts in each group, a real 2x difference looks like 2.6x to 3.7x when it earns a "Likely". Always show the range.
- **Most honest reports will say little.** With 15 posts in each group, a real 2x difference earns a "Likely" only 18% to 48% of the time.
- **One random seed proves nothing.** A check that used a single seed failed by chance. Statistical tests now use many.

## Dashboard

- **A number is not an insight.** The owner looked at the first two versions and saw nothing insightful. Tiles such as "1,082 typical impressions" tell people nothing about themselves. "Posts that end with a question get 2.2x the response, and you skip it in 43 of 71" does.
- **A useful insight has four parts:** what is true about you, the evidence, how sure we are, and what to do next.
- **Honest doesn't have to mean dull.** Many striking insights are plain facts and need no test, such as "15 of your 71 posts brought half of all your impressions".
- **Go from broad to specific twice:** tabs from left to right, and each tab from top to bottom.
- **Round numbers in one place.** The page showed 2.3x beside a sentence saying 2.2x, because the page and the program rounded separately. The program now sends finished text.

- **Build accessibility in from the start.** The settings panel came after the design, and its first version hid the name of the selected tab in high contrast.

## Testing

- **The Python tests can't see a broken page.** All of them passed while the Overview showed only an error, because an edit had removed three functions. A test now checks that every function the page calls exists.
- **Test data can hide a second pattern.** Made-up posts that ended with a question were also longer, so the test found "length" instead.
- **Look at the page as well as the tests.** The tests passed while the page showed the wrong number above, and while the playbook showed `[object HTMLElement]`.
- **Check that a screenshot shows the right thing.** One batch captured an empty browser tab, because the command that opens the page had failed.
- **Passing on macOS says nothing about Windows or Linux.** GitHub hasn't been able to start the automated tests, because of a billing problem on the account. The owner chose to release 0.1.0 without them, so the README says both are untested.
- **Install the package before calling it done.** The first clean install found two bugs that would have broken the release. The program crashed on Python 3.11, and the package contained no skills. All tests had passed, because they ran from the source folder on a newer Python.
- **Run skills live.** In ten live tests every question reached the right skill, every number traced back to the program, and a planted instruction was ignored. They also showed the AI struggling with temporary files, so drafts are now passed straight in.
- **Repeat the live tests after a change.** We ran all ten questions three times, once under each new name, and the right skill opened every time. That is still one model, Sonnet, in one tool, Claude Code.
- **Give the AI finished text, not raw numbers.** One draft check showed "0.076695" as an engagement rate. We fixed drafts only, and then a single-post answer showed "0.20213". The finished text is now made in the one place all commands share. Fix the source, not the command where you noticed it.
- **A test question can miss its target.** We asked to log a client from a post that isn't in the test data. The AI rightly refused to guess, so the logging step never ran, and we had counted it as a pass. Asked about a post that exists, it logged the sale, and we checked the saved record.
- **No output is not a result.** A live test run looked empty because it was still going. Check that a run has finished before calling it a pass or a failure.
