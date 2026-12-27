<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" alt="SocialDebrief. Find out what works in your own posts, on your own computer." width="100%">
</picture>

<br><br>

![Version: 0.1.0](https://img.shields.io/badge/version-0.1.0-F5A524?style=for-the-badge)
![First platform: LinkedIn](https://img.shields.io/badge/first_platform-LinkedIn-14B8A6?style=for-the-badge)
![Data: stays local](https://img.shields.io/badge/your_files-stay_local-7C6CF2?style=for-the-badge)
![Tracking: none](https://img.shields.io/badge/tracking-none-0F1B2D?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/license-MIT-F5A524?style=for-the-badge)](LICENSE)

### See what works in your own LinkedIn posts

[Install](#install) · [See it](#see-it) · [How it works](#how-it-works) · [Features](#features) · [Privacy](#privacy) · [Docs](#docs) · [Roadmap](#roadmap)

</div>

> [!NOTE]
> **This is the first release, 0.1.0.** So far it has been tested on macOS, with made-up posts and public data. The skills work with Claude Code in this version. Windows and Linux are untested, and so is matching a current LinkedIn archive to current metrics. If you try it, please [tell us how it went](SUPPORT.md), without sharing your data.

You've probably been told to never use links and never post on a weekend. That may be true for someone else's account and wrong for yours.

SocialDebrief checks it against the posts you export from LinkedIn. A small program on your computer does the math, and you can ask Claude Code to explain the result. When you don't have enough posts to tell, it says so.

A pattern needs at least 8 posts on each side, such as 8 with links and 8 without. As a rough guide, aim for 80 posts or more. With fewer, you still get your best posts, quiet winners and draft checks, but many patterns will say "not enough posts".

## Install

You need Python 3.11 or newer.

```
pipx install socialdebrief
```

No pipx? Use `python -m pip install socialdebrief`. Then try it on made-up posts:

```
socialdebrief demo
socialdebrief page --account demo
```

The [user guide](docs/how-to-use.md) covers loading your own posts. Short on time? [Flip through the slides](docs/carousel/socialdebrief-carousel.pdf).

## See it

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/preview-dark.png">
  <img src="assets/preview.png" alt="The dashboard on made-up data. The top insight says posts that end with a question get 2.2x the engagement rate of the rest. Below are typical numbers and five more insights." width="100%">
</picture>

<div align="center"><sub>The real dashboard, running on made-up data. See the full <a href="docs/sample-report.md">sample report</a>.</sub></div>

## Questions you can ask

| You say | You get |
|---|---|
| "What's working?" | Up to three findings, each with the posts behind it |
| "Check this draft" | Similar posts you've written, how they did and specific edits |
| "Do links hurt me?" | Popular advice, tested on your own posts |
| "Why did this post take off?" | What was unusual about it, with possible reasons marked as guesses |
| "What changed this month?" | Up to five lines on what's new since your last export |
| "Show my metrics" | A dashboard on `localhost`. Click any insight to see the posts behind it |

## How it works

```mermaid
flowchart LR
    A["Your export"] --> B["SocialDebrief<br/>does the math"]
    B --> C["Your AI tool<br/>explains it"]
    B --> D["localhost page<br/>shows it"]
    C --> E["My playbook<br/>remembers it"]
    E -->|next export| B
```

1. [Install it](#install), then run `socialdebrief init --tool claude` to add the skills to Claude Code. If you open a clone of this repo in Claude Code, the skills are already there, but you still need to install the program.
2. Point to your data: "My LinkedIn export is in `~/Downloads/linkedin`."
3. Ask anything in the table above.
4. Keep what you learn. Each new export rechecks your playbook.

No export yet? A demo with made-up data will let you try everything first.

## Features

<table>
<tr>
<td width="50%" valign="top">

### Your strongest insights
What stands out in your own posts, how sure it is and what to try next.

### Draft check
Works from your first post. Once you have a history, it also shows how similar posts did.

### What changed
Each new export starts with a summary of up to five lines. A calendar reminder can prompt you every month.

### Why did this post stand out?
Lists what was unusual about a hit or a flop, with possible reasons marked as guesses.

### Myth check
Test popular advice against your own history. It also names the advice your files can't test.

### Start with one file
A metrics file is enough. See your best posts and quiet winners while the rest of your data is on its way.

</td>
<td width="50%" valign="top">

### My playbook
A plain file of what works for you, built from tested results and your own rules. Claude Code can use it when you write.

### Bring your own spreadsheet
Already track your posts? Load that file instead.

### `socialdebrief doctor`
Describes a file that won't load without revealing what's in it, so you can report it.

### Call your shot
Guess how a post will do before you publish it, then see how often you were right.

### Real results
Note the leads, sales or invitations that came from a post.

</td>
</tr>
</table>

## How it judges your posts

- It compares your posts with your own typical post, so there are no benchmarks from other accounts.
- Findings show the posts behind them, how many there are and a likely range.
- With 3 carousels it tells you that's too few to judge.
- When a lesson in your playbook stops holding up, it tells you and asks before changing it.

## Privacy

- SocialDebrief sends nothing. It has no server, signup or tracking, and it doesn't scrape LinkedIn.
- It never opens your messages, connections or contacts.
- **Your AI tool is separate.** Whatever it reads goes to its provider, which can include your numbers and post text.
- You choose how much to share. In numbers-only mode, SocialDebrief leaves out the text of your past posts. The skills tell your AI tool not to open your export files, but SocialDebrief can't enforce that.
- The dashboard and commands work without any AI tool.

## Docs

| Read this | To |
|---|---|
| [Seven-slide carousel](docs/carousel/socialdebrief-carousel.pdf) (PDF) | Get the whole story in two minutes: the problem, what it does and what I learned |
| [What it does](docs/what-it-does.md) | See what it is for, what you put in and what you take away |
| [How to use it](docs/how-to-use.md) | Install it, load your files and read the dashboard, with screenshots |
| [Sample report](docs/sample-report.md) | See a full report in text and pictures |
| [Learnings](docs/learnings.md) | Read what we got right and wrong while building it |
| [PRD](docs/PRD.md) | Check the rules, the evidence and the plan |

## Roadmap

| Stage | What happens |
|---|---|
| v0.1.0 | The dashboard, playbook and other features above, with skills for Claude Code |
| After v0.1.0 | Feedback from early users on their own exports, including whether metrics match post text |
| v0.2 | More AI tools, guided tests, audience fit, campaigns, voice check and an honest year in review |
| Later | Other platforms, such as Facebook, each kept separate |

The full plan, evidence and risks are in the [PRD](docs/PRD.md).

## Contributing

Corrections and tough questions are welcome, and so are ideas. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and please use **made-up data only** in issues and pull requests.

[Code of Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [Support](SUPPORT.md) · [Changelog](CHANGELOG.md) · [MIT License](LICENSE)

---

<div align="center">

<img src="assets/logo.svg" alt="SocialDebrief logo" width="64">

<sub>SocialDebrief is an independent project. It is not affiliated with or endorsed by LinkedIn.</sub>

</div>
