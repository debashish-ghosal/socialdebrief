# Release checklist: v0.1.0

Last run: 2026-12-26. A box is ticked only when the check was run and passed.

## Product
- [x] Loading, matching, history, spreadsheets and `doctor`
- [x] Tested patterns, advice check, draft checks and single-post answers
- [x] Insights first, on the page, in the terminal and for AI tools
- [x] Playbook, guesses, real results, what changed and reminders
- [x] Dashboard with six tabs and accessibility settings

## Name
- [x] Found a name with no clash. SignalPost was dropped because [another LinkedIn tool](https://signalpost.ai/) uses it, PostHindsight because it was not catchy, and DidThatLand because it did not suggest social posts
- [x] SocialDebrief was free on PyPI, npm and GitHub, and no live website uses it
- [ ] Web search for products called SocialDebrief
- [x] Package, command, skills, docs and logo renamed
- [x] GitHub repo renamed
- [ ] Trademark registers checked by the owner. A web search is not a legal check

## Quality
- [x] All tests pass on macOS
- Windows and Linux tests: not part of 0.1.0. The owner decided this on 2026-12-26. The README says they are untested
- [x] Skills pass live in Claude Code: eleven questions, using made-up data
- [ ] Skills tried in Codex, Cursor and Gemini CLI. Until then they are listed as untested
- [x] Page works by keyboard, in light, dark and high contrast, and in a narrow window
- [ ] Page tried with a real screen reader

## Real data
- [x] 991 real posts by one author analysed from a public dataset
- [x] 16 public archives loaded
- [x] 52 of 52 posts matched in the one public pair of files that has both text and metrics
- [x] A current LinkedIn metrics export loads, with every column recognised
- [ ] Metrics matched to text on a current export. **Blocked:** the archive with post text can't be obtained
- [ ] Field test with five people

## Privacy and security
- [x] Nothing connects to the internet, checked by a test
- [x] No export files in the repo, checked by a test
- [x] Secret scan of the whole history, with two scanners
- [ ] Private vulnerability reporting turned on. GitHub offers this only once the repo is public

## Release
- [x] Version set to 0.1.0
- [ ] Changelog dated on release day
- [x] Package builds, installs in a clean environment and runs the demo, on Python 3.11 and 3.14
- [ ] **Owner approves going public**
- [ ] Repo made public, tag pushed and package published
