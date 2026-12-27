<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" alt="PostHindsight. Find out what works in your own posts, on your own computer." width="100%">
</picture>

<br><br>

![Status: in development](https://img.shields.io/badge/status-in_development-F5A524?style=for-the-badge)
![First platform: LinkedIn](https://img.shields.io/badge/first_platform-LinkedIn-14B8A6?style=for-the-badge)
![Data: stays local](https://img.shields.io/badge/your_files-stay_local-7C6CF2?style=for-the-badge)
![Tracking: none](https://img.shields.io/badge/tracking-none-0F1B2D?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/license-MIT-F5A524?style=for-the-badge)](LICENSE)

### Everyone has LinkedIn advice. You have the data.

**[See it](#-see-it) · [How it works](#-how-it-works) · [Features](#-features) · [Privacy](#-privacy) · [Roadmap](#-roadmap) · [PRD](docs/PRD.md)**

</div>

> [!NOTE]
> **PostHindsight is in development and not released.** This page describes v0.1.0. Everything on this page is built. It has been tested on macOS, with made-up posts and public data. The skills were tested in Claude Code only. We haven't yet tested a current LinkedIn export, Windows or Linux.
>
> To try it from a clone, with Python 3.11 or newer: `python -m pip install .`, then `posthindsight demo`. To open the dashboard on the demo data: `posthindsight page --account demo`.

"Post on Tuesday." "Never use links." "Carousels win." Maybe. But do they win **for you**?

PostHindsight reads the data you export from LinkedIn and answers from your own posts. A small program on your computer does the math. The AI tool you already use explains it. And when there isn't enough evidence, it says so.

## 👀 See it

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/preview-dark.png">
  <img src="assets/preview.png" alt="The dashboard on made-up data. The top insight says posts that end with a question get 2.2x the engagement rate of the rest. Below are typical numbers and five more insights." width="100%">
</picture>

<div align="center"><sub>The real dashboard, running on made-up data.</sub></div>

## 💬 Just ask

| You say | You get |
|---|---|
| "What's working?" | Up to three findings, each with the posts behind it |
| "Check this draft" | Similar posts you've written, how they did and specific edits |
| "Do links hurt me?" | Popular advice, tested on your own posts |
| "Why did this post take off?" | What was unusual about it, with possible reasons marked as guesses |
| "What changed this month?" | Five lines on what's new since your last export |
| "Show my metrics" | A dashboard on `localhost`. Click any insight to see the posts behind it |

## ⚡ How it works

```mermaid
flowchart LR
    A["📦 Your export"] --> B["🧮 PostHindsight<br/>does the math"]
    B --> C["🤖 Your AI tool<br/>explains it"]
    B --> D["📊 localhost page<br/>shows it"]
    C --> E["📓 My playbook<br/>remembers it"]
    E -->|next export| B
```

1. **Install** the package, then run `posthindsight init --tool claude` (or `codex`, `cursor`, `gemini`, which are untested) to add the skills to your AI tool. Or clone this repo and open it there.
2. **Point to your data:** "My LinkedIn export is in `~/Downloads/linkedin`."
3. **Ask** anything in the table above.
4. **Keep what you learn.** Each new export rechecks your playbook.

No export yet? A demo with made-up data will let you try everything first.

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### ⚡ Instant start
One metrics file is enough. See your best posts and quiet winners while the rest of your data is on its way.

### 📓 My playbook
A plain file of what works for you, built from tested results. Any AI tool can use it when you write.

### ✍️ Draft check
Useful from your first post, and better as your history grows.

### 🔎 Why did this post stand out?
See what was different about a hit or a flop.

### 🔍 Myth check
Test popular advice against your own history.

</td>
<td width="50%" valign="top">

### 🔄 What changed
Each new export starts with a five-line summary. A calendar reminder can prompt you every month.

### 🎯 Call your shot
Guess how a post will do before you publish it. Find out how good your instincts really are.

### 💼 Real results
Note the leads, sales or invitations that came from a post.

### 📄 Bring your own spreadsheet
Already track your posts? Load that file instead.

### 🩺 `posthindsight doctor`
Report a file that won't load without sharing personal data.

</td>
</tr>
</table>

## 🧭 What makes it different

| Most tools | PostHindsight |
|---|---|
| "Carousels get 3x more reach" | "You have 3 carousels. That's not enough to tell" |
| A viral score out of 100 | The posts, the counts and a range |
| Other people's benchmarks | You, compared with you |
| A dashboard you open once | A playbook that improves with each export |

## 🔒 Privacy

- **No server, no signup, no tracking, no scraping.** PostHindsight sends nothing.
- **It never opens** your messages, connections or contacts.
- **Your AI tool is separate.** Whatever it reads goes to its provider, which can include your numbers and post text.
- **You choose how much to share.** Numbers-only mode leaves out the text of your past posts. A local model keeps everything on your computer.

## 📍 Roadmap

| Stage | What happens |
|---|---|
| **Now: field test** | Try it on real exports, including whether metrics match post text |
| **v0.1.0** | Everything on this page |
| **v0.2** | Guided tests, audience fit, campaigns, voice check and an honest year in review |
| **Later** | Other platforms, such as Facebook, each kept separate |

The full plan, evidence and risks are in the **[PRD](docs/PRD.md)**.

## 🤝 Contributing

Ideas, corrections and tough questions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and please use **made-up data only** in issues and pull requests.

[Code of Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [Support](SUPPORT.md) · [Changelog](CHANGELOG.md) · [MIT License](LICENSE)

---

<div align="center">

<img src="assets/logo.svg" alt="PostHindsight logo" width="64">

**Hindsight, before your next post.**

<sub>PostHindsight is an independent project. It is not affiliated with or endorsed by LinkedIn.</sub>

</div>
