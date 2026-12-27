# Sample report

**Every post and number here is made up.** They come from SocialDebrief's built-in demo, so you can make the same report yourself:

```
socialdebrief demo
socialdebrief page --account demo
```

- [Summary](#summary)
- [In pictures](#in-pictures)
- [In text](#in-text)
- [From an AI tool](#from-an-ai-tool)

## Summary

| | |
|---|---|
| Posts compared | 71. One more is under 7 days old, so it isn't compared yet |
| Typical post | 1,082 impressions, 3.0% engagement rate |
| Likely | Posts that end with a question get 2.2x the engagement rate, plausibly 1.7x to 3.4x |
| Tell it again | "What our interns taught us about docs." got 20.2%, but only 658 impressions |
| Nothing clear | Format, length, and weekend or weekday |
| Not enough posts | Links and hashtags |
| Next step | End the next post with a question. Only 4 of the last 10 did |

## In pictures

### The top insight
![The Overview tab: the top insight, typical numbers and five more insights](images/overview.png)

### Where every post landed
Posts on the right were seen more. Posts higher up got a better response. Hidden gems, at the top left, got a good response from the few people who saw them.

![The post map with 20 hits, 16 hidden gems, 16 seen but not felt and 19 quiet posts](images/post-map.png)

### The evidence behind a finding
The bar shows the plausible range. It stays clear of the dashed "same" line, which a pattern needs before it can be called "Likely".

![The question pattern: 2.2x, plausibly 1.7x to 3.4x, from 28 posts against 43](images/evidence.png)

### What isn't clear
These bars cross the "same" line, so the report doesn't recommend a format.

![The Patterns tab: one Likely pattern above several marked Nothing clear](images/patterns.png)

### Popular advice
![The Advice check tab with five pieces of advice and their labels](images/advice-check.png)

### A single post
![A post with 658 impressions and a 20.2% engagement rate, each metric beside the typical post](images/one-post.png)

## In text
The same results in the terminal, from `socialdebrief findings --account demo`. Shortened where marked.

```
* Your posts that end with a question get 2.2x the engagement rate of the rest.
  You left it out of 43 of 71 posts. Likely, and plausibly 1.7x to 3.4x. A pattern in your past posts, not proof.
  4 of your last 10 posts did this. Try it in your next one.

* One of your best-received posts was shown only 658 times.
  "What our interns taught us about docs." got a 20.2% engagement rate. Your typical post gets 3.0%.
  The idea landed and few people saw it. Consider telling it again.

* Just 15 of your 71 posts brought half of all your impressions.
  The biggest one alone brought 8%. A few posts carry the rest, so one quiet post is normal.
  See the posts that carried you.

* 19 posts brought half of your 134 new followers.
  Only 7 of them are also among your 19 most seen posts. Being seen and being followed aren't the same thing.
  See what made people follow you.

[two more insights]

Measure: engagement rate = (reactions + comments + reposts + saves + sends) / impressions
Compared: 71 posts, lifetime totals, so older posts have had longer to grow

Likely: posts that end with a question have a higher engagement rate than posts that don't. About 2.2x, and plausibly 1.7x to 3.4x. Based on 28 posts against 43.
  Reach: about 0.91x, and plausibly 0.57x to 1.6x.
  Posts: linkedin:post:000049, linkedin:post:000037, linkedin:post:000039
Nothing clear: Format: image, Format: video, Format: text, Format: document, Length, Weekend or weekday
Not enough posts: Links in the text, Hashtags

This is a pattern in your past posts, not proof of what caused it.
The labels allow for testing 7 patterns at once.

Best by engagement rate
  linkedin:post:000049  2025-12-16  20.2%  5.9x typical  What our interns taught us about docs.
  linkedin:post:000037  2026-02-02  13.8%  4.7x typical  The outage started with a one line change.
  linkedin:post:000002  2026-06-22  15.3%  4.5x typical  Our best engineer writes the least code.

Weakest by engagement rate
  linkedin:post:000028  2026-03-10  0.80%  0.29x typical  A small habit that saved our on-call week.
  linkedin:post:000060  2025-11-02  1.1%  0.38x typical  I asked ten teams how they deploy.
  linkedin:post:000067  2025-10-05  1.1%  0.40x typical  Three questions I ask before every launch.
```

## From an AI tool
A real answer from Claude Code (Sonnet), using the skill on the same made-up posts, to "What's working in my LinkedIn posts?" Shortened. Your wording will differ, but the numbers come from the program.

> **Your posts that end with a question get 2.2x the engagement rate of your other posts.**
>
> **Likely:** posts ending with a question typically get 5.2%, against 2.3% for the rest. The effect is plausibly 1.7x to 3.4x, based on 28 posts against 43.
> - **Examples:** "The outage started with a one line change" (2026-02-02, #37) and "What I got wrong about microservices" (2026-01-25, #39).
> - **Reach:** there's no clear gain. It's about 0.91x, plausibly 0.57x to 1.6x.
>
> **Worth retelling:** "What our interns taught us about docs" (2025-12-16, #49) got a 20.2% engagement rate, while your typical post gets 3.0%. It was shown only 658 times.
>
> **Nothing clear:** format (image, video, text, document), length and weekend posting show no clear effect on engagement rate. There aren't enough posts with links or with 3 or more hashtags to compare.
>
> These are patterns in your past posts, not proof of cause.
>
> **Next step:** end your next post with a question. Only 4 of your last 10 did.

Next: [How to use it](how-to-use.md) on your own posts.
