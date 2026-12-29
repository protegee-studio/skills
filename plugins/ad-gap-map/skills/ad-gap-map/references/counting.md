# Counting

## The two files

Use CSV or JSON. In CSV, put double quotes around any text with a comma in it.

Buyers, one row for each thing a person wants:

| Column | What goes in it |
|---|---|
| `person` | A number you hand out: 1, 2, 3. Never a name or a handle. |
| `want` | What they want, in a few plain words. |
| `how` | `asked`, `praised`, `complained` or `complained about us`. See below. |
| `source` | Where it was said: "review", "text", "forum thread". |
| `quote` | A few of their exact words. Give one for each row if you can. |
| `link` | Optional. The public page, never someone's profile. |
| `part_of` | Optional. The broader want this one sits inside. |

Ads, one row for each promise an ad makes:

| Column | What goes in it |
|---|---|
| `advertiser` | The company's name, written the same way each time. |
| `promise` | What the ad says the buyer gets. |
| `started` | The day it started, as YYYY-MM-DD. Leave it empty if you were not told. |
| `last_seen` | The last day somebody saw it running, if you were told or saw it yourself. For a screenshot with no date, leave it empty. Never fill in today for it. |
| `quote` | A few of the ad's exact words for that promise. |
| `link` | Optional. The ad's own page. |
| `near` | Optional. A want this ad comes close to and does not answer. |

With both dates, the counter gives a number of days. The ad may have been paused in between. With only a start date it says "running at least since" that day. With no start date the run is not known.

If someone says nothing useful, or an ad promises nothing clear, still give it a row and leave `want` or `promise` empty. They were read, so they belong in the totals.

## Asked, praised or complained

- **asked:** they want it and say so, or ask if you do it. "Any evening slots?"
- **praised:** they got it and liked it. "She was so patient with him."
- **complained:** they did not get it, somewhere else. "The last place sent him home half done."
- **complained about us:** they did not get it from the person's own business. The counter tells the owner in a line of its own.

One message can be two of these. If somebody asks and gives a complaint as the reason, write `asked`.

An opening needs two different people, whichever way they brought it up. On a tie the one with more requests comes first. Praise is weaker: it shows what people like, not what they are looking for, and the counter says so when an opening rests on it.

## Handing out numbers

- Keep counting up from one source to the next. Never start again at 1.
- One person keeps one number, however often they write.
- The same person on two sites is one person only if you know it is. If you cannot tell, use two numbers and say so in the answer.

## Choosing the words for a want

- The counter prints these words as headings the owner reads. Write them plainly: "evening visits", not "schedule flexibility".
- Write the wish, not the complaint. "It broke in a month" becomes "lasts more than a season".
- Keep the buyer's meaning. Do not bend a want toward what the business happens to do.
- **Same words for two wants** only when one answer would please both people. "Can you come after 6?" and "any evening slots?" are both "evening visits".
- **A narrower want inside a broader one** keeps its own row. "He hates the dryer" is "grooming without the dryer", with `part_of` set to "someone good with nervous dogs". It is named beside the broader want and never added to its count.

**Health.** "Regular bread wrecks my stomach" is counted like any other want, as "bread that is easy on the stomach". Then leave it out of the openings with `--skip`, even if ten people say it. One person's stomach is not a promise a bakery can make to the next one.

## Deciding if an ad says it

Ask one question: would this promise satisfy the person who wanted it?

- **Yes:** give the promise the same words as the want. Judge by meaning, and by what the ad shows as well as what it says. An ad for a mop that shows someone cleaning without bending does say "no bending".
- **Nearly:** give the promise its own words and put the want in `near`. "We love every dog" comes near "someone good with nervous dogs" and does not promise it. The answer tells the person in one line, because they may read it as the same thing.
- **No:** leave it. "Book online in 60 seconds" does not help somebody who waited days for an answer to a text. An ad that boasts the reverse is also a No: "gone by noon" beside "you ran out". You may name it in one line under that opening.

Go by the ad, not by the website behind it.

## Counting by hand

If you cannot run the counter: list the person numbers under each want and cross out repeats, then do the same with the companies under each promise. Write each count as "4 of 11: 3 asked, 1 praised", or "4 of 11 asked for it" when they all did the same. Put openings, wants that ads already say, and the person's own ideas in the table. Give wants from one person one line, and promises nobody brought up another. Call it a small sample when you read fewer than 20 people or fewer than 5 competitors. That is a rule of thumb, not statistics.
