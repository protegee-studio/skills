# Selfie ad

Your agent writes a short ad where one person talks to their phone: three openings to try, the words that follow, and a prompt you can paste into any AI video tool. You can also film it yourself.

When the clip is made, give it the captions. It checks every word against the script and tells you what to keep, cut or say again.

It never makes up a customer or a result. If you ask for a testimonial, it asks for a real one and writes an honest ad in the meantime.

## Install

In Claude Code:

```
/plugin marketplace add protegee-studio/skills
/plugin install selfie-ad@protegee
```

Then say "write a selfie ad for my business" and tell it what you sell. The word check needs Python 3.9 or newer, which most computers have.

For other agents, point them at `plugins/selfie-ad/skills/selfie-ad/SKILL.md`.

A finished answer: [example](skills/selfie-ad/references/example.md).

## After the ad

The skill offers once to save an ad as an idea in Protegee Studio. That part needs an account. Everything else does not.
