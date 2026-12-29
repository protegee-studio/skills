# Ad breakdown

Give your agent an ad and it shows you how the ad is built: the hook, the format, the promise, the order of the parts, the offer and the ask. Then it writes three new hooks for your own product.

It works from pasted words, screenshots, a video file or a link. If it could not see part of the ad, it says so. It never tells you an ad "works", because nobody can know that from the ad alone.

## Install

In Claude Code:

```
/plugin marketplace add protegee-studio/ai-answers-audit
/plugin install ad-breakdown@protegee
```

Then paste an ad and say "break down this ad". Tell it what you sell and who it is for, and it writes the hooks.

For other agents, point them at `plugins/ad-breakdown/skills/ad-breakdown/SKILL.md`.

A finished answer: [example](skills/ad-breakdown/references/example.md).

## After the breakdown

The skill offers once to save a hook as an idea in Protegee Studio. That part needs an account. Everything else does not.
