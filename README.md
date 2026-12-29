# Protegee Studio skills

Free skills your coding agent runs. MIT licensed. They need no Protegee Studio account.

| Skill | What it does |
|---|---|
| [ad-breakdown](plugins/ad-breakdown) | Give it an ad: pasted words, screenshots, a video or a link. It shows how the ad is built, then writes three hooks for your own product. |
| [ad-gap-map](plugins/ad-gap-map) | Counts what buyers ask for and what your competitors' ads say, then shows what nobody is saying, with an ad idea for each. |
| [selfie-ad](plugins/selfie-ad) | Writes a talking-to-camera ad with three openings and a video prompt, then checks every word said in the finished clip. |
| [ai-answers-audit](plugins/ai-answers-audit) | Finds out who ChatGPT, Claude, Gemini and other AI engines recommend when buyers ask, what they get wrong about you, and what to fix first. |

## Install

### Claude Code

Add the collection once, then install the ones you want.

```
/plugin marketplace add protegee-studio/skills
/plugin install ad-breakdown@protegee
/plugin install ad-gap-map@protegee
/plugin install selfie-ad@protegee
/plugin install ai-answers-audit@protegee
```

Then ask: "break down this ad", "what are my competitors not saying?", "write a selfie ad" or "run an AI answers audit for example.com".

### Cursor

```bash
git clone https://github.com/protegee-studio/skills.git protegee-skills
mkdir -p ~/.cursor/skills
cp -R protegee-skills/plugins/*/skills/* ~/.cursor/skills/
```

### Any other agent

Point the agent at the skill's `SKILL.md` and ask it to follow that file.

Made by [Protegee Studio](https://protegee.studio?utm_source=github&utm_medium=skill&utm_campaign=skills-repo).
