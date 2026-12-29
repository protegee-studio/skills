# Ad gap map

Give your agent what buyers write to you and what your competitors' ads say. It counts both and shows you what people want that none of those ads mention, with real quotes and an ad idea for each.

It counts people, not messages, and says so when the sample is small. It never tells you an ad will work, and it keeps health remarks out of ad ideas.

## Install

In Claude Code:

```
/plugin marketplace add protegee-studio/skills
/plugin install ad-gap-map@protegee
```

Then paste your reviews or messages and your competitors' ads, and ask "what should my next ad say?". The counting needs Python 3.9 or newer, which most computers have.

For other agents, point them at `plugins/ad-gap-map/skills/ad-gap-map/SKILL.md`.

A finished answer: [example](skills/ad-gap-map/references/example.md).

## After the map

The skill offers once to save an opening as an idea in Protegee Studio. That part needs an account. Everything else does not.
