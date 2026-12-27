# Learnings

What building SignalPost has taught us so far. Newest facts about LinkedIn come first, because they can change the plan.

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
| Hiding post text by default broke 43 tests | Much of the program had assumed the text was always there |
| ZIP files inside a folder were skipped without a word | Our own setup steps lead people to that layout. We found it only by copying how a real download looks, and it is now fixed |
| The first page was correct but dull | We rebuilt it as a dashboard after the owner saw it |

### What we would do differently
1. Collect several people's fresh exports before writing any code.
2. Show the owner a rough page early, and ask "did you learn anything about yourself?" before polishing it.
3. Try each skill in a live AI tool as soon as it is written, not after all seven.
4. Get the automated tests running on all three systems first.

## LinkedIn data

### The December 20, 2026 change cuts connection details, not posts
*Checked 2026-12-26.*

- LinkedIn's [help page](https://www.linkedin.com/help/linkedin/answer/50191) says downloads no longer include the email address, current company and title of a member's connections. SignalPost never opens the connections file.
- The same page still lists **Shares**: "date, URL, shared comments, and visibility status". That is where SignalPost gets post text.
- **Not confirmed:** we haven't seen an archive requested after December 20. [One guide](https://www.fluxgraph.app/blog/how-to-export-linkedin-posts) says some people report the posts file is missing, and that its author found it renamed `Shares_<member-id>.csv` in a second ZIP.
- **What to do:** request only the posts category, or the larger download, and look for that file. Until someone does, treat the archive as at risk.

### Our real-data evidence comes from public files
We used files and datasets that people had already put on the internet:

| Public data | What it showed |
|---|---|
| One person's archive and top posts file, from 2024 | All 52 posts matched by time |
| Six people's archives | The time in the post ID agreed with the archive's date for all 607 posts |
| One author's dataset of 998 usable posts | How much results vary from post to post |

- **Limits:** the matching and variation results each rest on one person, and none of these files is a current export.
- **Care:** the 998-post dataset has no licence, so we don't copy it, quote it or use it in tests. All test files in this repo are made up.

### No more real files are available to us for now
- The project owner has no more exports to load, so the real-data checks moved into the field test.
- The spreadsheet loader matters more as a result. It is the only source of post text that doesn't depend on LinkedIn's archive.

### Metrics and text can be joined by time
- LinkedIn's files can give the same post different IDs. Each ID also stores the time it was made, and that is how the 52 posts above were matched.
- LinkedIn doesn't document this, and it hasn't been checked on current exports. See section 10 of the [PRD](PRD.md).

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
- **Passing on macOS says nothing about Windows or Linux.** GitHub hasn't been able to start the automated tests, because of a billing problem on the account.
- **Written skills are not tested skills.** The automated checks cover their wording. None has been tried in a live AI tool.
