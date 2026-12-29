# The word check

A made clip can swap a word, drop one, say one twice or add one, and it is easy to miss when you know what it should say. This finds each place and says what to do.

## 1. Get a transcript

Use what is already there, in this order:

1. A transcript or caption file the person has. Many video editors and phones can make captions and export them.
2. A transcription tool you already have. Ask it for word times if it can give them.
3. The person listens and types exactly what they hear, slips and all.

Do not install anything without asking. Do not give the script to the transcription tool as a hint, because it may then write what it expects instead of what was said.

## 2. Run the check

`python3 [this skill's folder]/scripts/check_words.py ad-1.txt transcript.srt`

The first file is the script of that version, with only the words to be said. The second is plain text, SRT, VTT or the JSON a Whisper tool writes. It lists each place as WRONG, MISSING, ADDED or REPEATED, with a time when the transcript has one. If it says it could not check, tell the person why and fix that first. With no Python, compare the two texts yourself, word by word, and say you did it by eye.

It treats these as the same, because they are said the same or mean the same: "it's" and "it is", "120" and "one hundred and twenty", "their" and "there". It cannot hear tone, a name said oddly but spelled right, or lips that do not match.

## 3. Listen, then decide

Go to each place and listen before anything is changed. If you cannot play the clip, ask the person to listen at that time.

| What you find | What to do |
|---|---|
| A name written as a word that sounds the same, like "Pause" for "Paws" | It is probably only the transcript's spelling. Listen once. Change nothing in the clip, and spell it right in the captions. Never ask for a new clip over this. |
| Any other word the clip says right | Nothing. The transcript is wrong. |
| A small word swapped or missing, with the meaning unchanged | Keep it. If the ad has captions, make them match what is said. |
| A word said twice, or an extra one | Cut it out in any video editor. The picture jumps a little there, which is normal in this kind of video. |
| An extra word that makes a new claim | Cut it out. If it cannot be cut cleanly, it needs a repair. |
| A wrong or missing word that changes the meaning, or a lost "not" | Repair it. |
| A name you can hear is a different name, or a wrong number, price, place or date | Never post it as it is. Repair it. |
| The end is cut off | Too many words for the clip. Take some out, count again, then make it again. |
| The same word wrong in two tries | Change the script, not the tool. Use an easier word, or move it away from the words around it. |
| Wrong in many places | Make it again with shorter sentences. |

**How to repair** depends on whose voice it is:

- **A recording of a real person:** they film themselves saying that sentence again, and swap it in for the bad one.
- **An AI voice, and an AI copy of a real person's voice:** make the clip again. A sentence said fresh by the person will not match the copy.

Another try may cost money, so give the reason and let the person choose. If the script's words changed, change them in all three saved versions.

## 4. When the owner filmed a presenter ad

Check the clip against the script as it was written, with "they" and the business's name. Those words are not mistakes. After the verdict, offer the same lines with "I", in case they want to film it again. Leave out the caption "Made with AI. The speaker is a presenter, not a customer.", unless the clip uses AI.

## 5. The answer

One action for each place. A place that changes the meaning comes first, whatever its time, and the rest follow in order. When the clip has to be made again whatever they hear, do not hand out the smaller cuts as jobs. List those places as "Goes away with the new clip." A cut inside a sentence that may be said again can add "This goes away if you say the sentence again."

```
## Word check: ad [number]

[right] of the script's [total] words are right in the transcript. [only with an extra or repeated word, once: A repeated word does not lower that count.]

1. At [time], the script has "[words]" and the transcript has "[words]". **Do:** [one action]

**Verdict:** [one of these]
```

- Ready to post.
- Ready after the cut.
- An AI voice: If you hear "[wrong word]" at [time], make it again. If not, it is ready [after the cut].
- A filmed clip: If you hear "[wrong word]" at [time], say that sentence again. If not, it is ready [after the cut].
- Make it again, because [reason].

Use one of the two "If you hear" lines when it all hangs on a word nobody has listened to yet. When every place is right, add "Listen to it once yourself, since a transcript can hide a stutter." A clip filmed by a real person gets the same check.
