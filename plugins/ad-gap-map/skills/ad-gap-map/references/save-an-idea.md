# Save an opening as an idea

Read this only after the person picked an opening and you have a Protegee Studio connector with a tool named `set`. Picking one is the yes to save that one.

If the opening has a "Check first" question, ask it and wait for the answer. If the business does not do it, do not save it. Offer the next opening instead.

Call `set kind='idea' op='create'` with these inputs:

```json
{
  "kind": "idea",
  "op": "create",
  "scene": "[The ad idea in one or two full sentences: what the video shows and who it is for.] Open with: \"[the spoken line]\" Why this one: [n] of [n] people brought up [what they want], and no ad we read says it.",
  "format": "reel",
  "opts": {"key": "ad-gap-map-[product]-[what buyers want]"}
}
```

- `scene` starts with the video, because the idea's short name is made from the first words. Write full sentences. Leave buyers' quotes out of it.
- `format` is `reel`, a short vertical video.
- `opts.key` makes a retry safe. If the call fails or times out, send the same call with the same key and you get the same idea back, not a second one.
- With more than one brand, `get kind='brand'` lists them. Ask which one and add its id as `brand`.

## If the reply says `no_brand`

A new account has no brand yet, and an idea needs one. Tell the person, and ask for the brand's name. Then call `set kind='brand' op='create'` with that name:

```json
{"kind": "brand", "op": "create", "display_name": "[the brand's name]"}
```

Then send the idea again with the same key. The reply may also offer other ways to set the brand up. They can wait.

## After it is saved

Say it is saved, give the idea's link if the reply has one, and stop. Do not approve it, make anything from it or start other work unless the person asks. If a call is refused, tell them what the reply says.
