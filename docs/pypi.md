# SocialDebrief

See what works in your own LinkedIn posts. SocialDebrief reads the files you export from LinkedIn, compares your posts with each other on your computer, and tells you what stands out and how sure it is.

## Install
You need Python 3.11 or newer.

```
pipx install socialdebrief
```

Or use `python -m pip install socialdebrief`.

## Try it on made-up posts

```
socialdebrief demo
socialdebrief page --account demo
```

## Use your own posts

```
socialdebrief guide                      # how to export from LinkedIn
socialdebrief load ~/Downloads/linkedin  # a file, folder or ZIP
socialdebrief page                       # open your dashboard
```

As a rough guide, aim for 80 posts or more. With fewer, you still get your best posts, quiet winners and draft checks.

## Ask Claude Code

```
socialdebrief init --tool claude
```

Restart Claude Code, then ask "What's working in my posts?" or "Check this draft".

## Privacy
SocialDebrief sends nothing over the internet, and never opens your messages, connections or contacts. Your AI tool is separate: what it reads goes to its provider. You choose whether it may read your past posts or only the numbers.

## What has been tested
Tests ran on macOS, with made-up posts and public data. Windows and Linux are untested, and so is matching a current LinkedIn archive to current metrics. After you load an archive, check that a few posts have the right text.

SocialDebrief is an independent project. It is not affiliated with or endorsed by LinkedIn. MIT License.
