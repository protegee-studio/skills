"""Check what was said in a clip against the script it was made from.

    python3 check_words.py ad-1.txt                 how long the script takes to say
    python3 check_words.py ad-1.txt transcript.srt  what was said wrong, left out, added or repeated

The script is plain text: only the words to be said. The transcript is plain text, SRT, VTT, or the JSON a Whisper tool writes.
It needs Python 3.9 or newer and nothing else. It reads the two files, and it does not write or send anything.
Exit code: 0 when it could check, whatever it found, and 2 when it could not.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

WORDS_A_SECOND = 2.5     # an easy talking pace
QUIET_END = 1.0          # seconds left after the last word
SAME_AD = 0.5            # when less of the script than this was heard, the two files do not belong together
TOO_LONG = 3             # nor do they when the clip has this many times the words that match
GAP, SWAP = 2, 3         # cost of a word with no partner, and of two different words side by side

DIGITS = "zero one two three four five six seven eight nine"
TEENS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
UNITS = {w: n for n, w in enumerate(f"{DIGITS} {TEENS}".split())}
TENS = {w: n * 10 for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SCALES = {"thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000}
ORDINALS = {w: n for n, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
                                       "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split(), 1)}
MONEY = {"$": "dollars", "\u00a3": "pounds", "\u20ac": "euros"}
SHORT = {"n't": "not", "'re": "are", "'ve": "have", "'ll": "will", "'m": "am", "'d": "would|had"}     # endings; "|" means either word
IS_SHORT = set("it he she that what who where there here how when why".split())        # after these, 's is short for a word
SPELLED = {"won't": "will not", "can't": "can not", "shan't": "shall not", "let's": "let us", "cannot": "can not", "gonna": "going to",
           "wanna": "want to", "gotta": "got to", "okay": "ok", "'cause": "because", "alright": "all right", "'til": "until", "till": "until"}
ALIKE = [set(line.split()) for line in ("to too two", "for four", "one won", "eight ate", "there their they're", "your you're", "its it's",
                                        "whose who's", "here hear", "no know", "new knew", "by buy bye", "right write", "week weak", "hour our",
                                        "wait weight", "sale sail", "piece peace", "whole hole", "brake break", "see sea", "we've weave")]


class CannotCheck(Exception):
    """A reason to stop, in words for the person."""


@dataclass
class Word:
    """One word as it was written, with its time in seconds when the transcript has one."""
    text: str
    at: float | None = None
    exact: bool = False      # False: `at` is the start of the line the word is in


@dataclass
class Unit:
    """The smallest thing compared: a plain word or a number. It comes from the written words `first` to `last`."""
    forms: frozenset[str]
    first: int
    last: int
    silent: bool = False     # may be left unsaid, like the "dollars" in a price


# ---------- written words into units ----------

def bare(text: str) -> str:
    """Lower case, no accents, plain apostrophes."""
    text = unicodedata.normalize("NFKD", text.lower().replace("\u2019", "'").replace("\u2018", "'"))
    return "".join(c for c in text if not unicodedata.combining(c))


def pieces(written: str) -> list[tuple[str, bool]]:
    """One written word as plain lower case parts, each with whether it may go unsaid. A price gives its number first and its currency last, as it is said."""
    word = re.sub(r"(?<=\d),(?=\d{3})", "", bare(written))
    if re.fullmatch(r"\W*(?:[a-z]\.){2,}\W*", word):       # p.m. and U.S.
        return [(re.sub(r"\W", "", word), False)]
    sign = next((MONEY[c] for c in word if c in MONEY), None)
    parts: list[tuple[str, bool]] = []
    for m in re.finditer(r"\d+:\d\d|\d+\.\d+|\d+(?:st|nd|rd|th)\b|\d+-(?=\d)|\d+|[%&#+]|'?[a-z]+(?:'[a-z]+)*'?|(?<=[a-z])\.(?=[a-z])", word):
        p = m[0]
        if ":" in p:
            hour, minute = p.split(":")
            parts += [(hour, False), ("oclock", True) if minute == "00" else (minute, False)]
        elif "." in p and len(p) > 1:
            whole, rest = p.split(".")
            if sign:
                parts += [(whole, False), (sign, True), ("and", True), (rest, False), ("cents", True)]
                sign = None
            else:
                parts += [(whole, False), ("point", False), (rest, False)]
        elif p.endswith("-"):
            parts += [(p[:-1], False), ("to", True)]
        elif p[0].isdigit() and p[-1].isalpha():
            n = int(p[:-2])
            parts += [(str(n // 10 * 10), False), (f"{n % 10}th", False)] if n > 20 and n % 10 else [(f"{n}th", False)]
        elif p in "%&#+.":
            parts.append(({"%": "percent", "&": "and", "#": "number", "+": "plus", ".": "dot"}[p], False))
        elif p[0].isdigit():
            parts.append((p, False))
        else:
            parts += [(w, False) for w in spelled_out(p)]
    if sign:
        parts.append((sign, False))
    return parts


def spelled_out(word: str) -> list[str]:
    """A short form as its full words, so "it's" and "it is" compare as the same."""
    word = word if word in SPELLED else word.strip("'")
    if word in SPELLED:
        return SPELLED[word].split()
    for end, full in SHORT.items():
        if word.endswith(end) and len(word) > len(end):
            return [word[:-len(end)], full]
    if word.endswith("'s") and word[:-2] in IS_SHORT:
        return [word[:-2], "is|has"]
    if word in ORDINALS:
        return [f"{ORDINALS[word]}th"]
    word = word.replace("'", "")
    return [word] if word else []


def number_at(words: list[str], i: int) -> tuple[int, int] | None:
    """The number that starts at `i`, said in words or digits, and where it ends."""
    def small(k: int) -> tuple[int, int] | None:
        w = words[k] if k < len(words) else ""
        if w in TENS:
            unit = UNITS.get(words[k + 1], 0) if k + 1 < len(words) else 0
            return (TENS[w] + unit, k + 2) if 0 < unit < 10 else (TENS[w], k + 1)
        if w in UNITS:
            return UNITS[w], k + 1
        return (int(w), k + 1) if w.isdecimal() and (w == "0" or w[0] != "0") else None

    def big(k: int) -> bool:
        return k < len(words) and (words[k] == "hundred" or words[k] in SCALES)

    def more(k: int) -> int:
        """Where the number goes on after a "hundred" or a "thousand", or -1."""
        k += k < len(words) and words[k] == "and"
        got = small(k)
        return k if got and not words[k].isdecimal() else -1

    total, got = 0, (1, i + 1) if words[i] in ("a", "an") and big(i + 1) else small(i)
    if not got:
        return None
    value, i = got
    while big(i):
        w, i = words[i], i + 1
        if w == "hundred":
            value *= 100
            tail = small(more(i)) if more(i) >= 0 else None
            if tail and not (tail[1] < len(words) and words[tail[1]] == "hundred"):
                value, i = value + tail[0], tail[1]
            continue
        total, value = total + value * SCALES[w], 0
        rest = small(more(i)) if more(i) >= 0 else None
        if not rest:
            break
        value, i = rest
    return total + value, i


def units(words: list[Word]) -> list[Unit]:
    """All the words as units, with numbers put together: "one hundred and twenty" and "120" are one unit each, and equal."""
    parts = [(p, quiet, n) for n, w in enumerate(words) for p, quiet in pieces(w.text)]
    plain = [p for p, _, _ in parts]
    out: list[Unit] = []
    i = 0
    while i < len(parts):
        text, quiet, n = parts[i]
        number = number_at(plain, i)
        if number:
            value, end = number
            out.append(Unit(frozenset({str(value)}), n, parts[end - 1][2]))
            i = end
            continue
        out.append(Unit(frozenset(text.split("|")), n, n, quiet))
        i += 1
    return out


# ---------- comparing ----------

class Column(NamedTuple):
    """A place in the script beside a place in what was heard; None is an empty place."""
    script: int | None
    heard: int | None
    fine: bool


def align(script: list[Unit], heard: list[Unit]) -> list[Column]:
    """The two lists side by side, with as few differences as possible."""
    def gap(u: Unit) -> int:
        return 0 if u.silent else GAP

    rows, cols = len(script), len(heard)
    cost = [[0] * (cols + 1) for _ in range(rows + 1)]
    for i in range(rows - 1, -1, -1):
        cost[i][cols] = cost[i + 1][cols] + gap(script[i])
    for j in range(cols - 1, -1, -1):
        cost[rows][j] = cost[rows][j + 1] + gap(heard[j])
    for i in range(rows - 1, -1, -1):
        for j in range(cols - 1, -1, -1):
            pair = 0 if script[i].forms & heard[j].forms else SWAP
            cost[i][j] = min(cost[i + 1][j + 1] + pair, cost[i + 1][j] + gap(script[i]), cost[i][j + 1] + gap(heard[j]))
    out: list[Column] = []
    i = j = 0
    while i < rows or j < cols:
        if i < rows and j < cols:
            same = bool(script[i].forms & heard[j].forms)
            if cost[i][j] == cost[i + 1][j + 1] + (0 if same else SWAP):
                out.append(Column(i, j, same))
                i, j = i + 1, j + 1
                continue
        if i < rows and cost[i][j] == cost[i + 1][j] + gap(script[i]):
            out.append(Column(i, None, script[i].silent))
            i += 1
        else:
            out.append(Column(None, j, heard[j].silent))
            j += 1
    return out


def letters(words: list[Word]) -> str:
    return "".join(re.sub(r"[^a-z0-9]", "", bare(w.text)) for w in words)


def sounds_same(said: list[Word], heard: list[Word]) -> bool:
    """Words a listener cannot tell apart: "they're" and "there", "drain pipe" and "drainpipe", "2026" and "twenty twenty six"."""
    if not said or not heard:
        return False
    if letters(said) == letters(heard):
        return True
    numbers = ["".join("|".join(sorted(u.forms)) for u in units(side) if not u.silent) for side in (said, heard)]
    if numbers[0] == numbers[1]:
        return True
    return len(said) == len(heard) and all(
        letters([a]) == letters([b]) or any({re.sub(r"[^a-z']", "", bare(w.text)) for w in (a, b)} <= group for group in ALIKE)
        for a, b in zip(said, heard))


@dataclass
class Difference:
    kind: str                # wrong, missing, added or repeated
    script: tuple[int, int]  # from and up to, in the script's words
    heard: tuple[int, int]   # the same, in the transcript's words


def repeated(heard: list[Word], a: int, b: int) -> bool:
    """Whether the extra words `a` up to `b` say again what stands right before or after them, or start a word that then comes whole."""
    keys = [letters([w]) for w in heard]
    if b - a == 1 and b < len(heard) and keys[b].startswith(keys[a]) and (heard[a].text.rstrip(".,\u2026").endswith("-") or len(keys[a]) > 1):
        return True
    n = b - a
    while True:
        if keys[a:b] in (keys[max(0, a - n):a], keys[b:b + n]):
            return True
        if not a or keys[a - 1] != keys[b - 1]:    # the same extra words can sit one place to the left
            return False
        a, b = a - 1, b - 1


def compare(script: list[Word], heard: list[Word]) -> tuple[list[Difference], int]:
    """Every difference in the order it comes, and how many of the script's words were heard as written."""
    s_units, h_units = units(script), units(heard)
    columns = align(s_units, h_units)

    def span(a: int, b: int, side: int) -> tuple[int, int]:
        """The written words that the columns `a` up to `b` come from; with none, the empty place where they would be."""
        side_units = (s_units, h_units)[side]
        here = [side_units[c[side]] for c in columns[a:b] if c[side] is not None]
        if here:
            return here[0].first, here[-1].last + 1
        before = [side_units[c[side]] for c in columns[:a] if c[side] is not None]
        place = before[-1].last + 1 if before else 0
        return place, place

    def joined(k: int) -> bool:
        """Whether the column `k` goes on with a written word that began before it."""
        for side, side_units in enumerate((s_units, h_units)):
            left = next((c[side] for c in reversed(columns[:k]) if c[side] is not None), None)
            right = next((c[side] for c in columns[k:] if c[side] is not None), None)
            if left is not None and right is not None and side_units[left].last >= side_units[right].first:
                return True
        return False

    out: list[Difference] = []
    lost: set[int] = set()
    k = 0
    while k < len(columns):
        if columns[k].fine:
            k += 1
            continue
        a, b = k, k + 1
        while a > 0 and joined(a):
            a -= 1
        while b < len(columns) and (not columns[b].fine or joined(b)):
            b += 1
        k = b
        s, h = span(a, b, 0), span(a, b, 1)
        while s[0] < s[1] and h[0] < h[1] and sounds_same(script[s[0]:s[0] + 1], heard[h[0]:h[0] + 1]):
            s, h = (s[0] + 1, s[1]), (h[0] + 1, h[1])
        while s[0] < s[1] and h[0] < h[1] and sounds_same(script[s[1] - 1:s[1]], heard[h[1] - 1:h[1]]):
            s, h = (s[0], s[1] - 1), (h[0], h[1] - 1)
        said, got = script[s[0]:s[1]], heard[h[0]:h[1]]
        if not said and not got or sounds_same(said, got):
            continue
        kind = "wrong" if said and got else "missing" if said else "repeated" if repeated(heard, *h) else "added"
        out.append(Difference(kind, s, h))
        lost |= set(range(*s))
    return out, len(script) - len(lost)


# ---------- reading the files ----------

STAMP = r"(?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d+)?"
CUE = re.compile(rf"^\s*({STAMP})\s*-->\s*{STAMP}")
LINE_STAMP = re.compile(rf"^\s*(?:\[\s*({STAMP})(?:\s*-->\s*{STAMP})?\s*\]|({STAMP})(?=\s))[\s:-]*")


def seconds(stamp: str) -> float:
    total = 0.0
    for part in stamp.replace(",", ".").split(":"):
        total = total * 60 + float(part)
    return total


def split_words(text: str, at: float | None = None, exact: bool = False) -> list[Word]:
    """The words of a piece of text. Marks for sounds, like [music] or (laughs), are not words."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>|\*[^*]*\*", " ", text)
    text = re.sub(r"\u2026|\.{2,}|[\u2013\u2014/]|--+", " ", text)
    return [Word(w, at, exact) for w in text.split() if pieces(w)]


def from_cues(text: str) -> list[Word]:
    """SRT and VTT: each block's words, with the time its line starts."""
    words: list[Word] = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.split("\n")
        at = next((n for n, line in enumerate(lines) if CUE.match(line)), None)
        if at is not None:
            stamp = CUE.match(lines[at])
            words += split_words(" ".join(lines[at + 1:]), seconds(stamp[1]) if stamp else None)
    return words


def from_plain(text: str) -> list[Word]:
    """Plain text, with a time at the start of each line or none at all."""
    lines = [line for line in text.split("\n") if line.strip()]
    marks = [LINE_STAMP.match(line) for line in lines]
    if not lines or not all(marks) or (len(lines) == 1 and marks[0] and marks[0][2]):   # one line that opens with "7:30" is a sentence
        return split_words(" ".join(lines))
    return [w for line, m in zip(lines, marks) if m for w in split_words(line[m.end():], seconds(m[1] or m[2]))]


def from_json(data: object) -> list[Word]:
    """What the common Whisper tools write. Each keeps its times in another place; the time of each word is used when there is one."""
    def number(v: object) -> float | None:
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    def rows(holder: dict, key: str) -> list[dict]:
        found = holder.get(key)
        return [r for r in found if isinstance(r, dict)] if isinstance(found, list) else []

    def timed(row: dict) -> list[Word]:
        return [w for r in rows(row, "words") if isinstance(r.get("word"), str)
                for w in split_words(r["word"], number(r.get("start")), number(r.get("start")) is not None)]

    top = {"segments": data} if isinstance(data, list) else data if isinstance(data, dict) else {}
    if timed(top):
        return timed(top)
    words: list[Word] = []
    for row in rows(top, "segments"):
        words += timed(row) or split_words(str(row.get("text") or ""), number(row.get("start")))
    for row in rows(top, "chunks"):
        when = row.get("timestamp")
        start = number(when[0]) if isinstance(when, list) and when else None
        text = str(row.get("text") or "")
        words += split_words(text, start, start is not None and len(text.split()) == 1)
    glued: list[tuple[str, float | None]] = []      # whisper.cpp may cut a word in two; a part with no space before it goes on the last one
    for row in rows(top, "transcription"):
        text, offsets = str(row.get("text") or ""), row.get("offsets")
        ms = number(offsets.get("from")) if isinstance(offsets, dict) else None
        if glued and text[:1].strip() and not glued[-1][0][-1:].isspace():
            glued[-1] = (glued[-1][0] + text, glued[-1][1])
        elif text:
            glued.append((text, ms / 1000 if ms is not None else None))
    for text, start in glued:
        words += split_words(text, start, start is not None and len(text.split()) == 1)
    return words or split_words(str(top.get("text") or ""))


def read(path: Path) -> str:
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except OSError as e:
        raise CannotCheck(f"I could not open {path}: {e.strerror}.") from e
    except UnicodeDecodeError as e:
        raise CannotCheck(f"{path.name} is not a text file. If it is the clip, get a transcript of it first.") from e
    if "\0" in text:
        raise CannotCheck(f"{path.name} is not a text file. If it is the clip, get a transcript of it first.")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def is_cues(text: str) -> bool:
    return any(CUE.match(line) for line in text.split("\n"))


def read_script(path: Path) -> list[Word]:
    text = read(path)
    if is_cues(text) or text.lstrip()[:1] == "{":
        raise CannotCheck(f"{path.name} looks like a transcript. Put the script first and the transcript second.")
    blank = re.search(r"\[[^\]]*\]", text)
    if blank:
        raise CannotCheck(f"The script still has something in square brackets: {blank[0]}. Fill it in or take it out first.")
    words = [w for w in re.sub(r"\u2026|\.{2,}|[\u2013\u2014/]|--+", " ", text).split() if pieces(w)]
    if not words:
        raise CannotCheck(f"{path.name} has no words in it.")
    return [Word(w) for w in words]


def read_transcript(path: Path) -> list[Word]:
    text = read(path)
    words: list[Word] = []
    if text.lstrip()[:1] in ("{", "[") and path.suffix.lower() == ".json" or text.lstrip()[:1] == "{":
        try:
            words = from_json(json.loads(text))
        except json.JSONDecodeError as e:
            raise CannotCheck(f"{path.name} is damaged: it is not complete JSON.") from e
    else:
        words = from_cues(text) if is_cues(text) else from_plain(text)
    if not words:
        raise CannotCheck(f"I found no spoken words in {path.name}. Either nobody speaks in the clip, or the transcript did not come out.")
    return words


# ---------- the report ----------

def clock(at: float) -> str:
    """Whole seconds, rounded down, so playing from there never starts too late."""
    return f"{int(at) // 60}:{int(at) % 60:02d}"


def when(heard: list[Word], h: tuple[int, int]) -> str:
    """Where to listen: the first word of the difference, or for missing words the last one said before them."""
    gone = h[0] == h[1]
    n = h[0] - 1 if gone and h[0] else h[0]
    word = heard[n] if n < len(heard) else None
    if word is None or word.at is None:
        return ""
    if not word.exact:
        return f" in the line that starts at {clock(word.at)}"
    return f" {'after' if gone and h[0] else 'before' if gone else 'at'} {clock(word.at)}"


def show(words: list[Word]) -> str:
    return '"' + " ".join(w.text for w in words).strip(" \"'.,;:!?\u201c\u201d") + '"'


def report(script: list[Word], heard: list[Word]) -> str:
    differences, right = compare(script, heard)
    if right < SAME_AD * len(script):
        raise CannotCheck(f"Only {right} of the script's {len(script)} words were heard. This is the transcript of another clip, another "
                          "language, or a take that has to be made again.")
    if len(heard) > TOO_LONG * right:
        raise CannotCheck(f"The transcript has {len(heard)} words and the script has {len(script)}. This is the transcript of another, longer clip.")
    lines = [f"{right} of the script's {len(script)} words are in the transcript as written. The transcript has {len(heard)} words."]
    if any(d.kind in ("added", "repeated") for d in differences):
        lines.append("An extra or repeated word does not lower that count.")
    for n, d in enumerate(differences, 1):
        said, got = script[slice(*d.script)], heard[slice(*d.heard)]
        what = f"the script has {show(said)}, the transcript has {show(got)}" if d.kind == "wrong" else show(said or got)
        before, after = heard[max(0, d.heard[0] - 3):d.heard[0]], heard[d.heard[1]:d.heard[1] + 3]    # what a listener hears around it
        place = f"after {show(before)}" if before else f"before {show(after)}"
        lines.append(f"{n}. {d.kind.upper()}{when(heard, d.heard)}: {what}, {place}")
    lines.append("Listen to each place before you change anything: a transcript can be wrong too." if differences
                 else "No differences. Listen once all the same: a transcript can tidy up a stutter without saying so.")
    return "\n".join(lines)


def length(script: list[Word]) -> str:
    talk = len(script) / WORDS_A_SECOND
    return (f"{len(script)} words / {WORDS_A_SECOND} words a second = {talk:.1f} seconds of talking. "
            f"With {QUIET_END:g} second of quiet at the end: {talk + QUIET_END:.1f} seconds.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check what was said in a clip against its script.")
    parser.add_argument("script", type=Path, help="a text file with only the words to be said")
    parser.add_argument("transcript", type=Path, nargs="?", help="text, SRT, VTT or Whisper JSON; leave it out to get the script's length")
    args = parser.parse_args(argv)
    try:
        script = read_script(args.script)
        text = report(script, read_transcript(args.transcript)) if args.transcript else length(script)
    except CannotCheck as e:
        print(f"Could not check. {e}", file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
