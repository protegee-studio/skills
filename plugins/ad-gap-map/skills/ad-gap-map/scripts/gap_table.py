#!/usr/bin/env python3
"""Count who brings up what and which competitors' ads say it, then print the counted parts of an ad-gap-map answer.

    python3 gap_table.py buyers.csv ads.csv [--rivals groomers] [--ours "a claim of our own"]... [--skip "a want" "why it is left out"]...

Both files are CSV or JSON (a list of objects). Columns, in any order; the starred ones must be there:
    buyers  person*  want*  how*  source*  quote  link  part_of
    ads     advertiser*  promise*  started  last_seen  quote  link  near

A `want` and a `promise` that mean the same thing use the same words. That is how the two files meet.
`how` is asked, praised, complained, or complained about us. `part_of` names the broader want this one sits inside.
`near` names a want this ad comes close to and does not answer.
Leave `want` or `promise` empty for a person or an ad that was read and said nothing useful: it still counts as read.
Dates are YYYY-MM-DD. `person` is a number you hand out (1, 2, 3), never a name.
Python 3.9 or newer, standard library only. It reads the two files, prints, and writes nothing."""
from __future__ import annotations

import argparse
import calendar
import csv
import datetime
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

ENOUGH_PEOPLE = 2                # one person never makes an opening
SMALL_PEOPLE, SMALL_ADS = 20, 5  # fewer than this is called a small sample: a rule of thumb, not statistics
QUOTE_WORDS = 14
BEST = 3
HOW = ("asked", "complained", "praised")   # a request counts for more than praise when two wants tie
ALL_DID = {"asked": "asked for it", "complained": "complained about it", "praised": "praised it"}
ABOUT_US = "complained about us"
CHECK = "CHECK THESE FIRST. NOT FOR THE PERSON:"
COLUMNS = {"buyers": ("person", "want", "how", "source"), "ads": ("advertiser", "promise")}
CONTACT = re.compile(r"\S+@\S+\.\w+|(?<!\w)@\w[\w.]*|(?:https?://|www\.)\S+|\+?\d(?:[\s().-]{0,3}\d){8,}")


class Problem(Exception):
    """Something in a file that has to be fixed before anything can be counted."""


def clean(value: object) -> str:
    """One line of plain text: no line breaks, no control or invisible characters."""
    text = unicodedata.normalize("NFC", "" if value is None else str(value))
    kinds = [(c, unicodedata.category(c)) for c in text]
    return " ".join("".join(" " if kind == "Cc" else "" if kind == "Cf" and c != "\u200d" else c for c, kind in kinds).split())


def key(text: str) -> str:
    """Two spellings that differ only in capitals, spacing or a closing full stop are one label."""
    return clean(unicodedata.normalize("NFKC", text)).casefold().replace("\u2019", "'").strip(" .!")


def read(path: str, kind: str) -> list[dict[str, str]]:
    name = Path(path).name
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise Problem(f"{name} is not UTF-8 text. Save it as CSV (UTF-8) or JSON.") from None
    except OSError as e:
        raise Problem(f"{name} could not be opened: {e.strerror}.") from None
    if not text.strip():
        return []
    return from_json(text, name, kind) if text.lstrip()[0] in "[{" else from_csv(text, name, kind)


def column(value: object) -> str:
    return clean(value).lower().replace(" ", "_")


def need(columns: list[str], kind: str, where: str) -> None:
    missing = [c for c in COLUMNS[kind] if c not in columns]
    if missing:
        raise Problem(f"{where} does not look like the {kind} file. It has no {', '.join(missing)}. It has: {', '.join(columns) or 'nothing'}.")


def from_json(text: str, name: str, kind: str) -> list[dict[str, str]]:
    try:
        data = json.loads(text)
    except ValueError as e:
        raise Problem(f"{name} is not valid JSON: {e}.") from None
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise Problem(f"{name} must be a JSON list of objects, one object a row.")
    for n, row in enumerate(data, 1):
        nested = [k for k, v in row.items() if isinstance(v, (list, dict, bool))]
        if nested:
            raise Problem(f"{name} row {n}: {nested[0]} must be text or a number. Write one row for each want or promise.")
    rows = [{column(k): clean(v) for k, v in row.items()} for row in data]
    for n, row in enumerate(rows, 1):
        need(list(row), kind, f"{name} row {n}")
    return rows


def from_csv(text: str, name: str, kind: str) -> list[dict[str, str]]:
    try:
        lines = [r for r in csv.reader(io.StringIO(text, newline="")) if any(c.strip() for c in r)]
    except csv.Error as e:
        raise Problem(f"{name} is not valid CSV: {e}.") from None
    head = [column(c) for c in lines[0]]
    need(head, kind, name)
    for n, row in enumerate(lines[1:], 1):
        if len(row) > len(head):
            raise Problem(f"{name} row {n} has more cells than the header. Put double quotes around text that has a comma in it.")
    return [dict(zip(head, [clean(c) for c in row] + [""] * (len(head) - len(row)))) for row in lines[1:]]


def person_number(value: str, name: str, n: int) -> int:
    """The value itself is never repeated in the message: it may be somebody's name or phone number."""
    if not re.fullmatch(r"[0-9]{1,5}(\.0+)?", value):
        raise Problem(f"{name} row {n}: person must be a short number you hand out, like 1, 2, 3. Never a name, a handle or a phone number.")
    return int(value.split(".")[0])


def short(quote: str, most: int = QUOTE_WORDS) -> str:
    """A few words of a quote, with any contact detail taken out."""
    words = CONTACT.sub("[removed]", quote).split()
    return " ".join(words[:most]) + ("..." if len(words) > most else "")


def cell(text: str) -> str:
    """Text that cannot break out of a Markdown table cell or turn into a link."""
    return re.sub(r"([\\|`*_\[\]<>])", r"\\\1", text)


def linked(text: str, link: str) -> str:
    if not re.match(r"https?://[^\s/]", link, re.I):
        return cell(text)
    for bad, good in ((" ", "%20"), ("(", "%28"), (")", "%29"), ("|", "%7C"), ("<", "%3C"), (">", "%3E")):
        link = link.replace(bad, good)
    return f"[{cell(text)}]({link})"


def day(d: datetime.date) -> str:
    return f"{d.day} {calendar.month_name[d.month]} {d.year}"


def dates(ad: dict[str, str], today: datetime.date) -> tuple[datetime.date | None, datetime.date | None, str]:
    """The start, the day it was last seen, and what is wrong with them. A missing date stays missing: it is never today."""
    found: list[datetime.date | None] = []
    for column in ("started", "last_seen"):
        value = ad.get(column, "")
        if value and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return None, None, f"{column} is not a YYYY-MM-DD date"
        try:
            found.append(datetime.date.fromisoformat(value) if value else None)
        except ValueError:
            return None, None, f"{column} is not a real date"
        if found[-1] and found[-1] > today + datetime.timedelta(days=1):   # a day of slack for time zones
            return None, None, f"{column} is in the future"
    start, end = found
    if start and end and end < start:
        return None, None, "last_seen is before started"
    return start, end, ""


class Said:
    """What one advertiser's ads say about one thing."""
    def __init__(self, name: str, label: str):
        self.name, self.label, self.link, self.quote = name, label, "", ""
        self.days: int | None = None
        self.since: datetime.date | None = None

    def add(self, ad: dict[str, str], start: datetime.date | None, end: datetime.date | None) -> None:
        self.link, self.quote = self.link or ad.get("link", ""), self.quote or ad.get("quote", "")
        if start and end:
            self.days = max(self.days or 0, (end - start).days)
        elif start:
            self.since = min(self.since or start, start)

    def run(self) -> str:
        if self.days is not None:
            return f"seen running for {plural(self.days, 'day', 'days')}" if self.days else "seen running the day it started"
        return f"running at least since {day(self.since)}" if self.since else "start date not known"


class Row:
    def __init__(self, label: str):
        self.label = label
        self.people: dict[int, list[dict[str, str]]] = {}
        self.ads: dict[str, Said] = {}
        self.near: list[dict[str, str]] = []
        self.parts: list[Row] = []
        self.ours = False      # the person's own idea
        self.failed = False    # somebody complained that this business does not do it

    def split(self) -> dict[str, int]:
        """How many people asked, complained and praised. Each person is counted once, under the first of those that fits."""
        ways = [min((n["how"] for n in notes), key=HOW.index) for notes in self.people.values()]
        return {how: ways.count(how) for how in HOW if how in ways}

    def quotes(self) -> list[dict[str, str]]:
        """One note with a quote from each person, requests first."""
        best = [min(quoted, key=lambda n: HOW.index(n["how"])) for notes in self.people.values() if (quoted := [n for n in notes if n.get("quote")])]
        return sorted(best, key=lambda n: HOW.index(n["how"]))


class Count:
    def __init__(self) -> None:
        self.rows: list[Row] = []
        self.people = 0
        self.word = "Competitors"              # what the person calls them
        self.rivals: list[str] = []            # each advertiser's name, once
        self.about_us: list[dict[str, str]] = []
        self.checks: list[str] = []
        self.skipped: list[tuple[Row, str]] = []   # counted, and never offered as an opening: why

    def is_opening(self, row: Row) -> bool:
        """Silence means something only when ads were read."""
        return bool(self.rivals) and len(row.people) >= ENOUGH_PEOPLE and not row.ads and all(r is not row for r, _ in self.skipped)


def count(buyers: list[dict[str, str]], ads: list[dict[str, str]], ours: list[str], today: datetime.date, names: tuple[str, str] = ("buyers", "ads"),
          skip: list[list[str]] | None = None) -> Count:
    out = Count()
    rows: dict[str, Row] = {}
    seen_in: dict[int, set[str]] = {}
    rivals: dict[str, str] = {}
    inside: dict[str, str] = {}
    near: list[tuple[int, dict[str, str]]] = []

    for n, given in enumerate(buyers, 1):
        person = person_number(given["person"], names[0], n)
        seen_in.setdefault(person, set()).add(key(given["source"]))
        want = key(given["want"])
        if not want:
            continue
        note, how = dict(given), key(given["how"])
        if how not in (*HOW, ABOUT_US):
            raise Problem(f"{names[0]} row {n}: how must be one of: {', '.join((*HOW, ABOUT_US))}.")
        if how == ABOUT_US:
            how = "complained"
            out.about_us.append(note)
        note["how"] = how
        row = rows.setdefault(want, Row(given["want"]))
        row.people.setdefault(person, []).append(note)
        row.failed = row.failed or note in out.about_us
        if key(given.get("part_of", "")) not in ("", want):
            inside[want] = given["part_of"]

    for n, ad in enumerate(ads, 1):
        who = key(ad["advertiser"])
        if not who:
            raise Problem(f"{names[1]} row {n} has no advertiser.")
        name = rivals.setdefault(who, ad["advertiser"])
        start, end, wrong = dates(ad, today)
        if wrong:
            out.checks.append(f"{names[1]} row {n}: {wrong}, so its run is not counted. Correct the date, or leave it empty.")
        if key(ad["promise"]):
            rows.setdefault(key(ad["promise"]), Row(ad["promise"])).ads.setdefault(who, Said(name, ad["promise"])).add(ad, start, end)
        if key(ad.get("near", "")):
            near.append((n, {**ad, "advertiser": name}))

    for claim in ours:
        if key(claim):
            rows.setdefault(key(claim), Row(clean(claim))).ours = True

    for want, broader in inside.items():
        if key(broader) in rows:
            rows[key(broader)].parts.append(rows[want])
        else:
            out.checks.append(f"part_of says \"{broader}\", and no want has those words. Use the same words as the broader want.")
    for n, ad in near:
        if key(ad["near"]) in rows:
            rows[key(ad["near"])].near.append(ad)
        else:
            out.checks.append(f"{names[1]} row {n}: near says \"{ad['near']}\", and no want has those words. Use the same words as the want.")

    for want, why in skip or []:
        if key(want) in rows:
            out.skipped.append((rows[key(want)], clean(why).rstrip(".")))
        else:
            out.checks.append(f"--skip says \"{clean(want)}\", and no want has those words. Use the same words as the want.")

    out.rows = sorted(rows.values(), key=lambda r: (-len(r.people), -r.split().get("asked", 0), -r.split().get("complained", 0), len(r.ads) if r.people else -len(r.ads)))
    out.people, out.rivals = len(seen_in), list(rivals.values())
    shared = sorted(p for p, sources in seen_in.items() if len(sources) > 1)
    if shared:
        out.checks.append(f"Person {', '.join(map(str, shared))} is in more than one source. Do you know it is the same person? If not, give each one a new number.")
    openings = [r.label for r in out.rows if out.is_opening(r)]
    settled = {key(ad["promise"]) for _, ad in near}
    promises = [r.label for r in out.rows if r.ads and not r.people and key(r.label) not in settled]
    if openings and promises:
        out.checks.append(f"Compare each opening ({'; '.join(openings)}) with each promise nobody brought up ({'; '.join(promises)}). Would the promise satisfy the people who wanted it? "
                          "Yes: give both the same words. Nearly: put the want in that ad's `near` column. No: leave it.")
    single = [r.label for r in out.rows if len(r.people) == 1 and key(r.label) not in inside]
    if single and sum(bool(r.people) for r in out.rows) > 1:
        out.checks.append(f"Look at each want from one person ({'; '.join(single)}). Would one answer please that person and the people behind another want? "
                          "Yes: give both the same words. It is a narrower part of another want: put that want in its `part_of` column. No: leave it.")
    for r in out.rows:
        if out.is_opening(r) and r.failed:
            out.checks.append(f"\"{r.label}\" is an opening, and somebody complained that this business does not do it. If the person told you it is fixed, go on. If not, ask under Check first."
                              " If they cannot do it, use --skip.")
    return out


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def title(label: str) -> str:
    text = cell(short(label))
    return text[:1].upper() + text[1:]


def said(quote: str, words: int = QUOTE_WORDS) -> str:
    text = cell(short(quote, words))
    return f'"{text if text.endswith("...") else text.removesuffix(".")}"'   # the line it sits in has its own full stop


def spoken(note: dict[str, str], words: int = QUOTE_WORDS) -> str:
    """A buyer's words and where they are from, or only where."""
    source = linked(note["source"] or "source not given", note.get("link", ""))
    return f"{said(note['quote'], words)} ({source})" if note.get("quote") else f"({note['how']}, {source})"


def named(row: Row) -> str:
    note = (row.quotes() or next(iter(row.people.values())))[0]
    return f"{cell(short(row.label))}{',' if note.get('quote') else ''} {spoken(note, 8)}"


def ways(row: Row, people: int, noun: str = "") -> str:
    """How many of the people read brought it up. The split is given only when they did not all do the same thing."""
    split, total = row.split(), f"{len(row.people)} of {people}{noun}"
    if len(split) == 1:
        return f"{total} {ALL_DID[next(iter(split))]}"
    return f"{total}{' brought it up' if noun else ''}: {', '.join(f'{n} {how}' for how, n in split.items())}"


def praise(row: Row) -> str:
    """Said out loud when the two people an opening needs are there only because praise counts."""
    split = row.split()
    real = sum(n for how, n in split.items() if how != "praised")
    if real >= ENOUGH_PEOPLE:
        return ""
    return " This rests on praise: take the praise away and only one person is left." if real else " This rests on praise alone: nobody asked for it."


def opening(n: int, row: Row, found: Count) -> list[str]:
    out = [f"**{n}. {title(row.label)}**", f"- {ways(row, found.people, ' people')}. No ad I read says it.{praise(row)}"]
    quotes = row.quotes()[:2]
    if quotes:
        out.append(f"- They said: {' and '.join(spoken(q) for q in quotes)}")
    if row.parts:
        out.append(f"- Close to it: {', '.join(cell(short(p.label)) + ' (' + plural(len(p.people), 'person', 'people') + ')' for p in row.parts)}")
    for ad in row.near:
        out.append(f"- Near match: {linked(ad['advertiser'], ad.get('link', ''))} says {said(ad.get('quote') or ad['promise'])}. If you read that as the same thing, this is not an opening.")
    return out


def table(rows: list[Row], shown: list[Row], found: Count) -> list[str]:
    """A side that was not read gets no column."""
    out = [["What people want"] + ["Who brought it up"] * bool(found.people) + [f"{found.word} whose ads say it"] * bool(found.rivals)]
    for row in rows:
        line = [title(row.label) + (" (your idea)" if row.ours else "")]
        if found.people:
            who = ways(row, found.people) if row.people else "Nobody"
            quotes = [] if row in shown else row.quotes()[:1]
            line.append(". ".join([who, *map(spoken, quotes)]))
        if found.rivals:
            ads = "; ".join(f"{linked(a.name, a.link)}, {a.run()}" + (f": {said(a.quote)}" if a.quote else "") for a in row.ads.values())
            line.append(f"{len(row.ads)} of {len(found.rivals)}: {ads}" if ads else "None. **Opening**" if found.is_opening(row) else "None")
        out.append(line)
    out.insert(1, ["---"] * len(out[0]))
    return ["| " + " | ".join(line) + " |" for line in out]


def only_in_ads(rows: list[Row]) -> str:
    """Grouped by advertiser, so each name and its run are written once."""
    by: dict[str, list[Said]] = {}
    for row in rows:
        for ad in row.ads.values():
            by.setdefault(ad.name, []).append(ad)
    parts = []
    for name, ads in by.items():
        best = max(ads, key=lambda a: (a.days is not None, a.days or 0, -(a.since or datetime.date.max).toordinal()))
        words = list(dict.fromkeys(said(a.quote) if a.quote else cell(short(a.label)) for a in ads))
        parts.append(f"{linked(name, next((a.link for a in ads if a.link), ''))} ({best.run()}): {' and '.join(words)}")
    return "; ".join(parts)


def report(found: Count) -> str:
    """The parts of the answer that are counted, in the answer's order. Only the lines after CHECK are not for the person."""
    names = f" ({', '.join(cell(n) for n in found.rivals)})" if found.rivals else ""
    parts = [f"**Read:** {plural(found.people, 'person', 'different people')}. {found.word} whose ads I read: {len(found.rivals)}{names}."]
    if found.people < SMALL_PEOPLE or len(found.rivals) < SMALL_ADS:
        parts.append("**This is a small sample.** Treat it as a hint, not as an answer.")
    if not found.rivals:
        parts.append("I read no ads, so I cannot say yet what is missing from them.")
    if not found.people:
        parts.append("I read nobody's own words, so I cannot say yet what people want.")

    best = [r for r in found.rows if found.is_opening(r)][:BEST]
    if best:
        parts += ["## Best openings", "An opening is something people want that no ad I read says."]
        parts += ["\n".join(opening(n, row, found)) for n, row in enumerate(best, 1)]

    if found.skipped:
        parts.append("Counted, and not used for an ad: " + "; ".join(f"{cell(short(r.label))} ({len(r.people)} of {found.people} people), because {cell(why)}" for r, why in found.skipped) + ".")

    rows = [r for r in found.rows if r.ours or (r.people and r.ads) or len(r.people) >= ENOUGH_PEOPLE]
    if rows and (found.people or found.rivals):
        parts += ["## The count", "\n".join(table(rows, best, found))]
    one = [r for r in found.rows if r not in rows and len(r.people) == 1 and not r.failed]
    if one:
        parts.append("One person each also mentioned: " + "; ".join(map(named, one)) + ".")
    unasked = [r for r in found.rows if r not in rows and r.ads]
    if unasked:
        parts.append(("Ads say, and nobody in what I read brought up: " if found.people else "Ads say: ") + only_in_ads(unasked) + ".")
    for r in rows:
        if r.ours and not r.people and found.people:
            parts.append(f"Your idea, {cell(short(r.label))}: nobody mentioned it in what I read" + (", and no ad I read says it" if found.rivals and not r.ads else "") + ". It can still be a detail in an ad.")
    if found.about_us:
        words = "; ".join(spoken(n) if n.get("quote") else f"{cell(short(n['want']))} {spoken(n)}" for n in found.about_us)
        parts.append(f"**{'A complaint' if len(found.about_us) == 1 else 'Complaints'} about your own business:** {words}.")
    if found.checks:
        parts.append("\n".join([CHECK, *(f"- {c}" for c in found.checks), "When these are settled, copy everything above this list into the answer."]))
    return "\n\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    ask = argparse.ArgumentParser(description="Count who brings up what, and which competitors' ads say it.")
    ask.add_argument("buyers", help="CSV or JSON: person, want, how, source, quote, link, part_of")
    ask.add_argument("ads", help="CSV or JSON: advertiser, promise, started, last_seen, quote, link, near")
    ask.add_argument("--rivals", default="competitors", metavar="WORD", help="the person's own word for their competitors, like groomers or bakers")
    ask.add_argument("--ours", action="append", default=[], metavar="CLAIM", help="something the person would like to say themselves; may be repeated")
    ask.add_argument("--skip", action="append", nargs=2, default=[], metavar=("WANT", "WHY"), help="a want to count and never offer as an opening, and the reason; may be repeated")
    given = ask.parse_args(argv)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")   # a Windows console may not be
    try:
        buyers, ads = read(given.buyers, "buyers"), read(given.ads, "ads")
        found = count(buyers, ads, given.ours, datetime.date.today(), (Path(given.buyers).name, Path(given.ads).name), given.skip)
    except Problem as e:
        print(f"Stopped: {e}", file=sys.stderr)
        return 1
    found.word = title(clean(given.rivals)) or found.word
    print(report(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
