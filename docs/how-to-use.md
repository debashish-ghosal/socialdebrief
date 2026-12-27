# How to use SocialDebrief

For what it is and why you'd want it, see [What it does](what-it-does.md).

- [1. Install](#1-install)
- [2. Try the demo](#2-try-the-demo)
- [3. Get your files from LinkedIn](#3-get-your-files-from-linkedin)
- [4. Load them](#4-load-them)
- [5. Read the dashboard](#5-read-the-dashboard)
- [6. Ask Claude Code](#6-ask-claude-code)
- [7. Your monthly routine](#7-your-monthly-routine)
- [Every command](#every-command)
- [When something goes wrong](#when-something-goes-wrong)

## 1. Install
You need Python 3.11 or newer.

```
pipx install socialdebrief
```

[pipx](https://pipx.pypa.io/) keeps it apart from your other Python programs. Without pipx, use `python -m pip install socialdebrief`.

Check that it worked with `socialdebrief --version`.

| To | Run |
|---|---|
| Update it | `pipx upgrade socialdebrief`, or `python -m pip install --upgrade socialdebrief` |
| Remove it | `pipx uninstall socialdebrief`. Run `socialdebrief purge` first if you want your saved data gone too |
| Install from a copy of this repo | `python -m pip install .` |

## 2. Try the demo
The demo uses made-up posts and keeps them apart from yours.

```
socialdebrief demo
socialdebrief page --account demo
```

## 3. Get your files from LinkedIn

**Your metrics.** Use a computer, not the app.
1. Open your LinkedIn content analytics.
2. Under "Most recent posts performance", choose **Show all posts**.
3. Press **Load more** until every post is listed. Only listed posts are exported.
4. Press **Export**, then **Confirm**.

If you don't see **Show all posts**, use the main **Export** button.

**Your post text (optional).**
1. Open Settings, Data privacy, **Get a copy of your data**.
2. Choose the **larger data archive**. The Basic one leaves out your posts. It can take about 24 hours.
3. If you get several ZIP files, keep them in one folder. Don't unzip them.

LinkedIn changed its archive on December 20, 2026, and we haven't seen a larger one since. If yours has no posts file, load a spreadsheet with your post text and numbers instead. After loading an archive, open a few posts and check that the text and the numbers belong together.

As a rough guide, aim for 80 posts or more. With fewer, you still get your best posts, quiet winners and draft checks, but many patterns will say "not enough posts".

You can start with the metrics and add the text later. `socialdebrief guide` shows these steps too.

## 4. Load them

```
socialdebrief load ~/Downloads/linkedin
```

It accepts a file, a folder or a ZIP. In a folder, it leaves out files it doesn't know and names them.

| If it asks | Add |
|---|---|
| When you exported the file | `--exported 2026-06-30` |
| Whether dates are month first or day first | `--dates mdy` or `--dates dmy` |
| Which columns to use in your own spreadsheet | `--column "impressions=Views"`, once for each column |

If two new metrics files were exported on different days, load each one on its own, so each gets its own date. If you gave a wrong date, order or column, load the same file again with the right one. The new reading replaces the old one.

Posts are ranked by engagement rate unless you choose another goal:

```
socialdebrief settings --goal reach
```

The choices are `response`, `reach`, `conversation`, `followers` and `saves`.

## 5. Read the dashboard

```
socialdebrief page
```

It opens in your browser, on your computer only. The link works once. Press Ctrl-C in the terminal to stop it.

### Overview
The top box shows your strongest finding. Below it are your typical numbers and more insights. Click any of them to see the posts behind it.

![The Overview tab on made-up data](images/overview.png)

### Trends
How often you post, how far posts travel, and each post against your typical post.

![The Trends tab: monthly charts and a timeline of posts above and below typical](images/trends.png)

### Patterns
Each card compares two groups of your posts. The dot is the size of the difference, and the bar is the range it plausibly falls in. If the bar crosses the dashed "same" line, there may be no difference at all.

When no pattern stands out, it says "Nothing clear yet" and suggests what to do next, such as how many more posts a pattern needs.

![One pattern: posts that end with a question, labelled Likely, 2.2x, plausibly 1.7x to 3.4x](images/evidence.png)

### Advice check
Popular advice, tested on your posts. Advice your files can't test is listed apart, with the reason.

![The Advice check tab with five pieces of advice and their labels](images/advice-check.png)

### Posts
Your best, weakest and quiet winners, then a table you can sort and search.

![The Posts tab: best, weakest and quiet winners above a table of every post](images/posts.png)

Click a post to see it beside your typical post.

![A single post, with each metric shown beside the typical post](images/one-post.png)

### Playbook
Your lessons, your guesses and the results you noted.

![The Playbook tab: one supported lesson, three untested ideas and one own rule](images/playbook.png)

### Accessibility settings
The button at the top right has light and dark colours, larger text, higher contrast and less motion. The page also works on a narrow screen.

## 6. Ask Claude Code
This version's skills are for Claude Code. Add them once, then restart it:

```
socialdebrief init --tool claude
```

Then ask in plain words:

| Say | What happens |
|---|---|
| "What's working in my posts?" | The top insight, the evidence and one next step |
| "Check this draft: ..." | Structure, similar past posts and up to three edits |
| "Why did this post take off?" | What was unusual about it, marked as guesses |
| "Do links hurt my reach?" | The answer from your own posts |
| "Which topics work for me?" | Suggests topic tags, and tests them after you agree |
| "I bet this beats my usual post" | Saves your guess before you publish |
| "I got a client from that post" | Notes the result beside the post |
| "What have I learned so far?" | Your playbook |

The first time an AI tool needs your past posts, it has to ask. You can also decide up front:

```
socialdebrief settings --text yes    # it may read your past posts
socialdebrief settings --text no     # numbers only
```

## 7. Your monthly routine
1. Export your metrics again and load the file.
2. Read what changed.
3. Accept or dismiss the playbook suggestions.
4. Try one idea in your next few posts.

For a calendar reminder, run `socialdebrief remind`. It makes a file you can open in any calendar app.

Loading every month makes comparisons fairer, because older posts have had longer to collect views. Once enough exports catch your posts at the same age, SocialDebrief compares them at that age. It still shows the posts no export caught at that age, but doesn't compare them.

## Every command

| Command | What it does |
|---|---|
| `demo` | Try it on made-up posts |
| `guide` | Show the export steps |
| `load PATH` | Load a file, folder or ZIP |
| `summary` | Best, weakest and quiet winner posts |
| `findings` | What's working, with the evidence |
| `myths` | Popular advice, tested on your posts |
| `changes` | What changed since your last export |
| `explain POST` | How one post differed. Takes a link, an ID, a number or a few words from the post |
| `draft` | Check a draft |
| `page` | Open the dashboard |
| `match` | Settle matches it wasn't sure about |
| `tag` | Group posts by topic or opening style |
| `playbook` | Show or change what you have learned |
| `guess`, `guesses` | Guess how a draft will do, and see your score |
| `result`, `results` | Note and count leads, sales, invitations and messages |
| `settings` | Your goal, and what an AI tool may read |
| `remind` | Make a calendar reminder |
| `notes` | What is publicly known about LinkedIn, with sources |
| `init` | Add the skills to Claude Code |
| `doctor PATH` | Describe a file that won't load, without revealing what is in it |
| `purge` | Delete everything SocialDebrief saved. Your original files are never touched |

Add `--help` to any command for its options, or `--account NAME` to keep two profiles apart.

## When something goes wrong

| You see | Do this |
|---|---|
| "This is a LinkedIn archive without your posts" | You have the Basic archive. Ask LinkedIn for the larger one. If that has no posts either, load your own spreadsheet |
| "Please check: Matching posts to their text hasn't been confirmed" | Open a few posts on the dashboard and check that the text and the numbers belong together. If they don't, [tell us](../SUPPORT.md) |
| "Nothing clear yet" | Nothing is wrong. Follow the suggestion beside it, or go back to an idea few people saw |
| "This file lists only your top posts" | Export from **Show all posts** instead. Patterns need the weak posts too |
| Fewer posts than you published | Press **Load more** until every post is listed, then export again |
| "Not enough posts" | Nothing is wrong. Keep posting, and load again next month |
| "This link has been used or has expired" | Run `socialdebrief page` again |
| A file won't load | Run `socialdebrief doctor PATH`, check the report, then [open an issue](../SUPPORT.md) |
