# SignalPost

**Find out what works in your own posts, on your own computer.**

> **Status: planning.** There is no code yet, so the steps below describe the planned v0.1.0. Read the [PRD](docs/PRD.md) for the full design.

SignalPost reads the LinkedIn data you export and helps you learn from it through the AI tool you already use. A small local program does the math, your AI explains it, and a page on `localhost` shows the metrics.

## How it will work

1. **Install** the package, or clone this repo and open it in your AI tool.
2. **Point to your data:** "My LinkedIn export is in `~/Downloads/linkedin`."
3. **Ask:** "What's working?" or "Check this draft."
4. **See your numbers:** "Show my metrics" opens a page on your own computer.

5. **Keep what you learn.** My playbook is a local file of what works for you, and it is rechecked with every new export.

A demo with made-up data will let you try it before your export arrives.

## What makes it different

- **Tested lessons, not tips.** Your playbook is built from your own results, and any AI tool can use it when you write.
- **Your posts are the evidence.** Every finding points to the posts behind it.
- **It says when it doesn't know.** With too few posts, the answer is "not enough posts".
- **Drafts are checked against your own history,** with no made-up viral score.
- **The AI and the page share the same numbers,** because one program calculates them.

## Also planned for v0.1.0

- **Call your shot:** guess how a post will do, then find out how good your instincts are.
- **Myth check:** "Do links hurt *me*?" answered from your own posts.
- **Real results:** note the leads, sales or invitations that came from a post.
- **Same-age comparison:** compare new and old posts fairly.
- **Audience fit:** see whether you reach the people you want to reach.
- **Campaigns:** group the posts from a launch and see how they did together.
- **Voice check:** see where a draft stops sounding like you.
- **Honest year in review:** a card with your best posts, a myth you tested and a lesson learned.
- **Bring your own spreadsheet:** load a file that already has your post text and metrics.
- **`signalpost doctor`:** report a file that won't load without sharing personal data.

## Privacy

SignalPost will have no server, no signup, no tracking and no scraping. It sends nothing.

Your AI tool is separate. Whatever it reads goes to its provider, which can include your numbers and post text. Use numbers-only mode to leave out post text, or a local model to keep everything on your computer.

SignalPost will never open your messages, connections or contacts.

## Platforms

LinkedIn comes first. Each platform has its own namespace, so others such as Facebook can be added later without mixing their data.

## What's next

The first step is a check on real LinkedIn exports: can post metrics be matched to post text? The rest of the plan depends on the answer. See [milestones](docs/PRD.md#17-milestones-and-release-gates).

---

SignalPost is an independent project. It is not affiliated with or endorsed by LinkedIn.
