# Worked example

Everything here is invented: the bakery, its rivals, the ads and the people. The answer is only the part between the two marker lines. The rest is for you.

## What the person sent

> What are the other bakeries not saying? I run Crumbwell, a small sourdough bakery. We are open until six, and since October we bake a second batch at two, so there is bread until we close. We mill our own flour and I would love to talk about that. I took the names out.
>
> **My reviews**
> - "Best crust in the state."
> - "Got here at five and you were sold out again."
> - "Regular bread wrecks my stomach and yours never does."
> - "Lovely crust, and they sliced it for me without a fuss."
>
> **Emails I got**
> - "Do you have anything left after five? I work." Then, a week later, same person: "Is there still bread at half past five?"
> - "Can I buy half a loaf? I live alone."
> - "Any chance of a smaller one? Mine goes to the birds."
>
> **A thread in the town group**
> - First person: "Supermarket bread sits in my stomach like a rock."
> - Second person: "Wish somebody here sliced it for you."
> - Third person: "Stale by the next morning, wherever I buy it."
>
> **Ads**
> - Ovenwick, started 2026-09-01, I saw it running on 2026-12-20: "Real crust. Real bread. Gone by noon, so come early."
> - Rye & Tandem, a screenshot, started 2026-11-12: "Tiny rolls, big flavor."
> - Loafmoor, a screenshot with no dates: "Order online, collect on Saturday."

## The notes you make from it

```csv
person,want,how,source,quote
1,a good crust,praised,review,Best crust in the state
2,bread left after work,complained about us,review,Got here at five and you were sold out again
3,bread that is easy on the stomach,praised,review,Regular bread wrecks my stomach and yours never does
4,a good crust,praised,review,Lovely crust
4,bread sliced for you,praised,review,they sliced it for me without a fuss
5,bread left after work,asked,email,Do you have anything left after five? I work.
5,bread left after work,asked,email,Is there still bread at half past five?
6,a loaf for one,asked,email,Can I buy half a loaf? I live alone.
7,a loaf for one,asked,email,Any chance of a smaller one?
8,bread that is easy on the stomach,complained,town group,Supermarket bread sits in my stomach like a rock
9,bread sliced for you,asked,town group,Wish somebody here sliced it for you
10,bread that stays fresh,complained,town group,"Stale by the next morning, wherever I buy it"
```

```csv
advertiser,promise,started,last_seen,quote,near
Ovenwick,a good crust,2026-09-01,2026-12-20,Real crust. Real bread.,
Ovenwick,sells out early,2026-09-01,2026-12-20,"Gone by noon, so come early.",
Rye & Tandem,small rolls,2026-11-12,,"Tiny rolls, big flavor.",a loaf for one
Loafmoor,order online,,,"Order online, collect on Saturday.",
```

Then: `python3 scripts/gap_table.py buyers.csv ads.csv --rivals "bakeries" --ours "flour we mill ourselves" --skip "bread that is easy on the stomach" "it is about health, and an ad should not promise that"`

**[THE ANSWER STARTS HERE]**

## Ad gap map: Crumbwell

**In short:** People want a loaf for one, and bread left after work. 2 of 10 people brought up each one, and no ad I read says either.

**Read:** 10 different people. Bakeries whose ads I read: 3 (Ovenwick, Rye & Tandem, Loafmoor).

**This is a small sample.** Treat it as a hint, not as an answer.

## Best openings

An opening is something people want that no ad I read says.

**1. A loaf for one**
- 2 of 10 people asked for it. No ad I read says it.
- They said: "Can I buy half a loaf? I live alone" (email) and "Any chance of a smaller one?" (email)
- Near match: Rye & Tandem says "Tiny rolls, big flavor". If you read that as the same thing, this is not an opening.
- Ad idea: One plate, one chair, and a loaf so big it covers the table. Then the same table with a small loaf that fits.
- Say first: "Table for one. Loaf for six."
- Check first: Do you sell half loaves or a smaller one? You have not told me.

**2. Bread left after work**
- 2 of 10 people brought it up: 1 asked, 1 complained. No ad I read says it.
- They said: "Do you have anything left after five? I work" (email) and "Got here at five and you were sold out again" (review)
- Ad idea: The shop clock says half past five. Somebody in work clothes comes in, and the shelf behind the counter still has bread on it.
- Say first: "It is half past five. Look at this shelf."
- The reverse: Ovenwick boasts that its bread is "Gone by noon".

**3. Bread sliced for you**
- 2 of 10 people brought it up: 1 asked, 1 praised. No ad I read says it. This rests on praise: take the praise away and only one person is left.
- They said: "Wish somebody here sliced it for you" (town group) and "they sliced it for me without a fuss" (review)
- Ad idea: A whole loaf goes across the counter and comes back in even slices, in one shot.
- Say first: "Whole when you point at it. Sliced when you leave."
- Check first: Will you slice a loaf for anyone who asks? One review says you did it once.

I would try number 2 first, because you told me a second batch is ready at two and there is bread until you close.

Counted, and not used for an ad: bread that is easy on the stomach (2 of 10 people), because it is about health, and an ad should not promise that.

## The count

| What people want | Who brought it up | Bakeries whose ads say it |
| --- | --- | --- |
| A loaf for one | 2 of 10 asked for it | None. **Opening** |
| Bread left after work | 2 of 10: 1 asked, 1 complained | None. **Opening** |
| Bread sliced for you | 2 of 10: 1 asked, 1 praised | None. **Opening** |
| Bread that is easy on the stomach | 2 of 10: 1 complained, 1 praised. "Supermarket bread sits in my stomach like a rock" (town group) | None |
| A good crust | 2 of 10 praised it. "Best crust in the state" (review) | 1 of 3: Ovenwick, seen running for 110 days: "Real crust. Real bread" |
| Flour we mill ourselves (your idea) | Nobody | None |

One person each also mentioned: bread that stays fresh, "Stale by the next morning, wherever I buy..." (town group).

Ads say, and nobody in what I read brought up: Ovenwick (seen running for 110 days): "Gone by noon, so come early"; Rye & Tandem (running at least since 12 November 2026): "Tiny rolls, big flavor"; Loafmoor (start date not known): "Order online, collect on Saturday".

Your idea, flour we mill ourselves: nobody mentioned it in what I read, and no ad I read says it. It can still be a detail in an ad.

**A complaint about your own business:** "Got here at five and you were sold out again" (review).

## What I could not see or use
- I read only what you pasted. I did not look at public reviews or the ad libraries.
- Someone in the town group may also be one of your reviewers. I counted them as different people.
- Any ad these three bakeries run that you did not paste could close an opening.

To keep one as a video idea, connect Protegee Studio (it needs an account, free to start) and give me the number: https://protegee.studio/connect?utm_source=github&utm_medium=skill&utm_campaign=ad-gap-map

Saving an idea is free. Making the video needs a plan.

**[THE ANSWER ENDS HERE]**

## Notes for you, never for the person

- The person who emailed twice about five o'clock is one person, number 5.
- Three openings tie on two people. The one two people asked for comes first, and "In short" names the first two.
- Two people brought up their stomachs. That is counted and shown, and no ad idea uses it.
- "Tiny rolls" would not satisfy somebody who wants a small loaf, so it is a near match. "Gone by noon" is the reverse of bread after work, so it is not a match at all.
- "Sold out again" is a complaint about this bakery. The person had already told us about the second batch, so the opening stays and needs no "Check first".
- "Best crust in the state" is quoted in the count as a customer's words. No spoken line claims it.
- Rye & Tandem's screenshot has a start date and no date of its own, so there is no number of days. Loafmoor's has neither.
- Ovenwick's ad was seen running for 110 days. That is a fact about the ad, not proof that it sells.
