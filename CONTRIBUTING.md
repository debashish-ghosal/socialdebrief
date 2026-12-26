# Contributing to SignalPost

Thanks for helping. SignalPost is still being planned, so the most useful contributions right now are ideas, corrections and tests of the plan. Code comes after the [data check](docs/PRD.md#17-milestones-and-release-gates).

## Never share real data

**Don't put real exports, post text or screenshots of private metrics in an issue, pull request or test file.** That includes your own. Use made-up data.

If a file won't load, describe its layout: sheet names, column names and date style, with no values. Once it exists, `signalpost doctor` will write that report for you.

## Good ways to help now

- Challenge the [PRD](docs/PRD.md), especially the statistics rules and use cases
- Correct a claim about LinkedIn's ranking or exports, with a source
- Tell us how your export's column names differ from the ones we list
- Volunteer for the data check, which runs on your own computer

## Rules for every change

1. **The program calculates, the AI explains.** Skills never do the math.
2. **Every claim points to posts.** Uncertain results are labelled as uncertain.
3. **No network calls.** SignalPost sends nothing.
4. **No scraping,** logins, cookies or browser extensions.
5. **Core code stays free of platform logic.** LinkedIn code belongs in the `linkedin` namespace.
6. **Facts need sources.** Mark anything unchecked with `[CONFIRM]`.

## Making a change

1. Open an issue first for anything bigger than a small fix.
2. Keep each pull request to one topic.
3. Add a line to [CHANGELOG.md](CHANGELOG.md).
4. Say how you checked your work.

You can use AI tools. Please check the result yourself, since you are responsible for what you submit.

By contributing, you agree that your work is released under the [MIT License](LICENSE) and that you will follow the [Code of Conduct](CODE_OF_CONDUCT.md).
