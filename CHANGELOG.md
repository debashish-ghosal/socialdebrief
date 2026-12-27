# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Releases will follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-26

### Added
- Product requirements for v0.1.0
- README, logo, banners and a concept preview of the metrics page
- MIT License and community files
- Loader for LinkedIn's archive, post performance and top posts files, and for your own spreadsheet
- Matching of metrics to post text by the time stored in LinkedIn's post IDs
- History that merges repeat exports
- Commands: `guide`, `load`, `summary`, `match`, `doctor`, `demo` and `purge`
- Pattern tests with labels, ranges and post counts, plus same-age comparison and confirmed tags
- Myth check, what changed, draft checks and single-post answers
- My playbook, call your shot, real results and calendar reminders
- Seven skills for AI tools, and `socialdebrief init` to add them
- Dashboard on `localhost` with clickable insight tiles and six tabs: Overview, Trends, Patterns, Advice check, Posts and Playbook
- Insights in plain sentences on the page, in the terminal and for AI tools, such as how often you skip what works for you
- A map of every post by reach and response
- Accessibility settings on the page: colours, larger text, higher contrast and less motion
- [Learnings](docs/learnings.md) from building it
- User docs: [what it does](docs/what-it-does.md), [how to use it](docs/how-to-use.md) and a [sample report](docs/sample-report.md)
- Name a post by a few of its words, in every command that takes a post
- `tools/simulate.py`, which measures how often the tests are right on made-up data

### Changed
- Renamed from SignalPost to SocialDebrief, because [another LinkedIn tool](https://signalpost.ai/) already uses that name
- Moved audience fit, campaigns, voice check and year in review to v0.2
- Added instant start, what changed, basic draft checks, a starter playbook, single-post answers and calendar reminders to v0.1.0
- Tightened the rule for "Weak" findings
- Removed the GitHub test workflow. Tests run locally before each commit
- Dropped the field test. Reports from users will show how it does on current exports
- "Nothing clear yet" now comes with something to do next
- Loading an archive now asks you to check a few matches, because matching is unconfirmed on current exports
- Limited 0.1.0 to Claude Code. Other AI tools come later
- A "Likely" finding now needs a range that rules out "no difference"
- An unknown file beside a real export is left out and named, instead of stopping the load

### Fixed
- After several exports, posts without a result at the age compared vanished from the dashboard and could crash it
- Loading a folder again with a new export changed the dates of the older ones
- A corrected column or date order was ignored
- Two posts on one day with the same opening words weren't matched to their text
- Semicolon spreadsheets with many commas in the text were misread
- Another local program's cookie could lock you out of the dashboard
- A guess made on the day of posting was dropped when only the date was known
- Taking a post out of a tag didn't always work, and removing a playbook entry could remove your own section with the same title
- Export dates in the future are refused
- ZIP files inside a folder were skipped without a message, so post text could go missing
- The program crashed on Python 3.11
- The built package left out the skills
- AI tools now get every rate ready to show, such as 20.2% and not 0.20213
- Impossible impression counts no longer produce absurd engagement rates
- Renamed LinkedIn files, such as `Shares_123.csv`, are now ignored by Git
