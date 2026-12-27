# What SocialDebrief does

SocialDebrief shows you what works in your own social posts. It reads the files you export from LinkedIn, compares your posts with each other on your computer, and tells you what stands out and how sure it is.

Setup steps are in [How to use it](how-to-use.md). To see the output before you install anything, open the [sample report](sample-report.md).

## The purpose
Most posting advice comes from other people's accounts, and their audience isn't yours. Your own export has better evidence, but LinkedIn gives it to you as a table of numbers and leaves the conclusions to you.

SocialDebrief turns that table into plain sentences, each with the posts behind it.

## What you take away
After one load you can answer:

| Question | Example from the made-up demo |
|---|---|
| What should I do more of? | Posts that end with a question get 2.2x the engagement rate of the rest. 4 of your last 10 did this |
| Which idea deserves another go? | One of your best-received posts was shown only 658 times |
| Is this a bad result, or a normal one? | An ordinary post of yours gets 660 to 1,516 impressions |
| Is this advice true for me? | "Never post on a weekend": nothing clear, based on 20 posts against 51 |
| What can't I tell yet? | You have no posts with links in this file, so there is nothing to compare |

![The Overview tab. The top insight says posts that end with a question get 2.2x the engagement rate of the rest, with five more insights below.](images/overview.png)

*Every screenshot here shows the demo. All of its posts and numbers are made up.*

## What you put in

| You give it | What it adds | Needed? |
|---|---|---|
| LinkedIn metrics export (`.xlsx`) | Impressions, reactions, comments and more for each post | Yes, or your own spreadsheet |
| LinkedIn data archive (`.zip`) | The text of your posts | Optional. Needed for links, length, questions, hashtags, topics and similar posts |
| Your own spreadsheet (`.csv` or `.xlsx`) | The same, if you already track your posts | Optional |
| Your choices | Your goal, your tags, your guesses and any leads or sales you note | Optional |

You point it to a file or folder. Nothing is typed in by hand, and it never logs in to LinkedIn.

## How it works

```mermaid
flowchart LR
    A["Your export files"] --> B["Read and match<br/>metrics to text"]
    B --> C["Compare each post with<br/>your typical post"]
    C --> D["Test each pattern<br/>and label the evidence"]
    D --> E["Dashboard"]
    D --> F["Your AI tool"]
    D --> G["Your playbook"]
```

1. It reads your files and keeps a history, so each new export adds to the last.
2. It finds your typical post. Each post is compared with your posts from around the same time, so a growing audience doesn't make old posts look bad.
3. It tests patterns, such as posts with and without a question at the end.
4. It labels the evidence:

| Label | What it means |
|---|---|
| Likely | Enough posts, a clear difference, and hard to explain by chance |
| Weak | A hint worth watching |
| Nothing clear | Tested, with no firm answer either way |
| Not enough posts | Too few posts to compare |

If no pattern is clear, it still suggests a next step, such as how many more posts a pattern needs.

The program does all the math. An AI tool only explains the results. The exact rules are in [section 12 of the PRD](PRD.md).

## Features

| Feature | What it does for you |
|---|---|
| Biggest insight | Opens with your strongest finding, and what to do next |
| Post map | Places every compared post by how far it went and how well it landed |
| Patterns | Tests formats, links, length, questions, hashtags, weekends and your own topics |
| Advice check | Tests popular advice on your posts, and says which advice can't be tested |
| Quiet winners | Finds posts that few people saw but those people liked |
| Draft check | Checks a draft's structure and shows similar posts you have written |
| Why did this post stand out? | Shows what was unusual about a post, with reasons marked as guesses |
| What changed | Sums up each new export in five lines or fewer |
| Playbook | A plain file of what you have learned. Nothing changes in it without your yes |
| Call your shot | Guess how a post will do, then see how often you are right |
| Real results | Note the leads, sales and invitations that came from a post |

![The post map. Each dot is a post, placed by impressions and engagement rate, in four groups: hits, hidden gems, seen but not felt, and quiet posts.](images/post-map.png)

## What it doesn't do
- Predict how a post will do. There is no viral score.
- Prove causes. It finds patterns in past posts.
- Explain LinkedIn's ranking, which nobody outside LinkedIn fully knows.
- Post for you, scrape LinkedIn or log in to it.

As a rough guide, aim for 80 posts or more. With fewer, expect "not enough posts" often. A pattern needs at least 8 posts on each side to be tested, and at least 15 on each side to be called Likely.

## Your privacy
- SocialDebrief sends nothing over the internet.
- It never opens messages, connections or contacts.
- Your data stays in a folder only you can read. `socialdebrief purge` deletes it.
- **Your AI tool is separate.** What it reads goes to its provider. You choose whether it may read your past posts or only the numbers.

## What has been tested
Tests so far ran on macOS, with made-up posts and public data. The skills are for Claude Code in this version. Windows and Linux are untested, and so is matching a current LinkedIn archive to current metrics. After you load an archive, it asks you to check a few matches.
