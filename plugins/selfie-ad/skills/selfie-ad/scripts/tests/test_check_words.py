"""Tests for check_words.py. Run them with: python3 scripts/tests/test_check_words.py"""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import check_words as cw

AD = "If your drain gurgles, call us. We clear it the same day."
DOLLAR = "$"


def differences(script: str, heard: str) -> list[tuple[str, str, str]]:
    """Each difference as (kind, the script's words, the clip's words)."""
    s, h = cw.split_words(script), cw.split_words(heard)
    return [(d.kind, " ".join(w.text for w in s[slice(*d.script)]), " ".join(w.text for w in h[slice(*d.heard)])) for d in cw.compare(s, h)[0]]


class Compare(unittest.TestCase):
    def same(self, script: str, heard: str) -> None:
        with self.subTest(script=script, heard=heard):
            self.assertEqual(differences(script, heard), [])
            self.assertEqual(differences(heard, script), [])

    def test_exact(self):
        self.same(AD, AD)

    def test_case_and_punctuation_are_not_words(self):
        self.same(AD, "if your drain gurgles - call us! we clear it, the same day")
        self.same("Wait \u2014 what?", "Wait, what?")
        self.same("It\u2019s caf\u00e9 time", "it's cafe time")

    def test_wrong_word(self):
        self.assertEqual(differences(AD, AD.replace("drain", "train")), [("wrong", "drain", "train")])
        self.assertEqual(differences("Get a free quote today", "Get a full estimate today"), [("wrong", "free quote", "full estimate")])

    def test_two_places_are_two_differences(self):
        self.assertEqual(differences(AD, "If your train gurgles, call us. We clear it the next day."),
                         [("wrong", "drain", "train"), ("wrong", "same", "next")])

    def test_missing_word(self):
        self.assertEqual(differences(AD, "If your drain gurgles, call us. We clear it the day."), [("missing", "same", "")])

    def test_the_end_cut_off(self):
        self.assertEqual(differences(AD, "If your drain gurgles, call us. We clear it"), [("missing", "the same day.", "")])

    def test_the_start_cut_off(self):
        self.assertEqual(differences(AD, "drain gurgles, call us. We clear it the same day."), [("missing", "If your", "")])

    def test_added_word(self):
        self.assertEqual(differences(AD, "So, if your drain gurgles, call us. We clear it the very same day."),
                         [("added", "", "So,"), ("added", "", "very")])

    def test_stutter(self):
        self.assertEqual(differences(AD, AD.replace("your", "your your")), [("repeated", "", "your")])
        self.assertEqual(differences(AD, AD.replace("drain", "dr- drain")), [("repeated", "", "dr-")])
        self.assertEqual(differences(AD, AD.replace("drain", "dra drain")), [("repeated", "", "dra")])
        self.assertEqual([d[0] for d in differences(AD, AD.replace("We clear", "We clear we clear"))], ["repeated"])

    def test_a_repeat_the_script_asks_for(self):
        self.same("It is very, very quiet", "it is very very quiet")
        self.assertEqual([d[0] for d in differences("It is very, very quiet", "It is very quiet")], ["missing"])

    def test_numbers_said_as_words(self):
        for script, heard in (
                ("120 homes", "one hundred and twenty homes"), ("120 homes", "a hundred twenty homes"), ("1,200 homes", "twelve hundred homes"),
                ("1,200 homes", "one thousand two hundred homes"), ("250,000 people", "two hundred and fifty thousand people"),
                ("open 24/7", "open twenty-four seven"), ("since 1998", "since nineteen ninety-eight"), ("in 2026", "in twenty twenty six"),
                ("at 7:30 pm", "at seven thirty p.m."), ("at 7:00", "at seven o'clock"), ("at 7:00", "at seven"), ("by 2pm", "by two PM"),
                ("our 3rd shop", "our third shop"), ("the 21st", "the twenty-first"), ("a 30-second look", "a thirty second look"),
                ("20% less", "twenty percent less"), ("4.5 stars", "four point five stars"), (DOLLAR + "40 each", "forty dollars each"),
                (DOLLAR + "19.99", "nineteen ninety nine"), (DOLLAR + "19.99", "nineteen dollars and ninety nine cents"),
                ("call 555-0134", "call five five five zero one three four"), ("10-15 minutes", "ten to fifteen minutes")):
            self.same(script, heard)

    def test_a_wrong_number(self):
        self.assertEqual(differences("We have 15 vans", "We have fifty vans"), [("wrong", "15", "fifty")])
        self.assertEqual(differences("forty dollars", "forty"), [("missing", "dollars", "")])
        self.assertEqual(differences("one hundred and twenty homes", "one hundred homes"), [("missing", "and twenty", "")])

    def test_short_forms(self):
        for script, heard in (("We don't", "We do not"), ("It's ready", "It is ready"), ("It's been a week", "It has been a week"),
                              ("I'd go", "I would go"), ("You're set", "You are set"), ("We cannot", "We can't"), ("dont wait", "don't wait"),
                              ("Let's go", "Let us go"), ("I'm gonna go", "I am going to go")):
            self.same(script, heard)

    def test_a_lost_not_shows_the_whole_word(self):
        self.assertEqual(differences("You can't miss it", "You can miss it"), [("wrong", "can't", "can")])

    def test_words_that_sound_the_same(self):
        for script, heard in (("They're here", "There here"), ("your drain", "you're drain"), ("the drainpipe", "the drain pipe"),
                              ("for two", "four too"), ("Dana's van", "Danas van")):
            self.same(script, heard)

    def test_names(self):
        self.same("Ask for Pellworth's", "ask for pellworths")
        self.assertEqual(differences("Ask for Pellworth today", "Ask for Bellworth today"), [("wrong", "Pellworth", "Bellworth")])
        self.assertEqual(differences("Ask for Pellworth today", "Ask for Pell worse today"), [("wrong", "Pellworth", "Pell worse")])


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def file(self, name: str, content: str | bytes | dict | list) -> Path:
        path = self.folder / name
        data = json.dumps(content) if isinstance(content, (dict, list)) else content
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path

    def run_on(self, *paths: Path) -> tuple[int, str]:
        """The exit code and everything printed."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = cw.main([str(p) for p in paths])
        return code, said.getvalue()

    def check(self, name: str, content: str | bytes | dict | list, script: str = AD) -> tuple[int, str]:
        return self.run_on(self.file("ad.txt", script), self.file(name, content))

    def test_plain_text(self):
        code, said = self.check("t.txt", AD)
        self.assertEqual(code, 0)
        self.assertIn("12 of the script's 12 words are in the transcript as written. The transcript has 12 words.", said)
        code, said = self.check("t.txt", AD.replace("drain", "train"))
        self.assertEqual(code, 0)
        self.assertIn('1. WRONG: the script has "drain", the transcript has "train", after "If your"', said)

    def test_plain_text_with_times(self):
        for stamps in (("0:00", "0:03"), ("[00:00]", "[00:03]"), ("[00:00.000 --> 00:03.000]", "[00:03.000 --> 00:06.000]")):
            code, said = self.check("t.txt", f"{stamps[0]} If your drain gurgles, call us.\n{stamps[1]} We clear it the next day.\n")
            self.assertEqual(code, 0)
            self.assertIn('1. WRONG in the line that starts at 0:03: the script has "same", the transcript has "next"', said)

    def test_a_sentence_that_opens_with_a_time_keeps_it(self):
        self.assertEqual(self.check("t.txt", "7:30 is when we open", script="Seven thirty is when we open")[0], 0)

    def test_srt(self):
        srt = "1\r\n00:00:00,000 --> 00:00:02,500\r\n<i>If your drain gurgles,</i>\r\ncall us.\r\n\r\n2\r\n00:00:02,500 --> 00:00:05,000\r\nWe clear the same day.\r\n"
        code, said = self.check("t.srt", "\ufeff" + srt)
        self.assertEqual(code, 0)
        self.assertIn('1. MISSING in the line that starts at 0:02: "it", after "us. We clear"', said)

    def test_vtt(self):
        vtt = ("WEBVTT\n\nNOTE made by a tool\n\n00:01.000 --> 00:03.000 align:start\n<v Dana>If your <00:01.500><c>drain</c> gurgles, call us.\n\n"
               "00:03.000 --> 00:05.000\n[music] We clear it it the same day.\n")
        code, said = self.check("t.vtt", vtt)
        self.assertEqual(code, 0)
        self.assertIn("The transcript has 13 words.", said)
        self.assertIn('1. REPEATED in the line that starts at 0:03: "it"', said)

    def test_whisper_json_with_word_times(self):
        words = [{"word": f" {w}", "start": n / 2, "end": n / 2 + 0.4} for n, w in enumerate(AD.replace("drain", "train").split())]
        for data in ({"text": "x", "segments": [{"start": 0, "text": "x", "words": words}]}, {"text": "x", "words": words}, [{"text": "x", "words": words}]):
            code, said = self.check("t.json", data)
            self.assertEqual(code, 0)
            self.assertIn('1. WRONG at 0:01: the script has "drain", the transcript has "train"', said)

    def test_missing_words_say_where_to_listen(self):
        words = [{"word": w, "start": 60 + n / 2} for n, w in enumerate(AD.split()) if w != "same"]
        self.assertIn("1. MISSING after 1:04:", self.check("t.json", {"words": words})[1])
        self.assertIn("1. MISSING before 1:00:", self.check("t.json", {"words": [w for n, w in enumerate(words) if n]})[1])

    def test_the_words_around_a_place_are_the_ones_in_the_transcript(self):
        said = self.check("t.txt", "If your train gurgles, call us. We clear it the the day.")[1]
        self.assertIn('2. WRONG: the script has "same", the transcript has "the", after "clear it the"', said)
        self.assertIn('1. MISSING: "gurgles", after "If your train"', self.check("t.txt", "If your train call us. We clear it the same day.", script=AD.replace("drain", "train"))[1])

    def test_an_extra_word_does_not_lower_the_count(self):
        note = "An extra or repeated word does not lower that count."
        said = self.check("t.txt", AD.replace("clear", "clear clear"))[1]
        self.assertIn("12 of the script's 12 words", said)
        self.assertEqual(said.count(note), 1)
        self.assertNotIn(note, self.check("t.txt", AD.replace("drain", "train"))[1])

    def test_whisper_json_with_line_times(self):
        late = "We clear it the next day."
        for data in ({"segments": [{"start": 0.0, "text": " If your drain gurgles, call us."}, {"start": 3.0, "text": late}]},
                     {"chunks": [{"timestamp": [0.0, 3.0], "text": "If your drain gurgles, call us."}, {"timestamp": [3.0, None], "text": late}]},
                     {"transcription": [{"offsets": {"from": 0}, "text": " If your drain gurgles, call us."}, {"offsets": {"from": 3000}, "text": " " + late}]}):
            code, said = self.check("t.json", data)
            self.assertEqual(code, 0)
            self.assertIn('1. WRONG in the line that starts at 0:03: the script has "same", the transcript has "next"', said)

    def test_whisper_json_that_cuts_a_word_in_two(self):
        parts = [" If", " your", " dr", "ain", " gurg", "les", ",", " call", " us", ".", " We clear it the same day."]
        self.assertEqual(self.check("t.json", {"transcription": [{"offsets": {"from": n * 100}, "text": p} for n, p in enumerate(parts)]})[0], 0)

    def test_whisper_json_with_text_only(self):
        self.assertEqual(self.check("t.json", {"text": AD})[0], 0)

    def test_nothing_to_read(self):
        for name, content in (("t.txt", ""), ("t.txt", " \n "), ("t.txt", "[Music]"), ("t.srt", "1\n00:00:00,000 --> 00:00:01,000\n\n"), ("t.json", {}), ("t.json", [])):
            code, said = self.check(name, content)
            self.assertEqual(code, 2, content)
            self.assertIn("Could not check. I found no spoken words in t.", said)
        code, said = self.check("t.txt", AD, script=" \n")
        self.assertEqual(code, 2)
        self.assertIn("ad.txt has no words in it", said)

    def test_the_wrong_file(self):
        code, said = self.check("t.txt", "Today we are baking a lemon cake with my aunt in Lisbon.")
        self.assertEqual(code, 2)
        self.assertIn("transcript of another clip", said)
        code, said = self.check("t.txt", AD + " and then we talked about boats for a while" * 20)
        self.assertEqual(code, 2)
        self.assertIn("another, longer clip", said)

    def test_a_file_that_is_no_transcript(self):
        for name, content, why in (("clip.mp4", b"\x00\x00\x00\x18ftypmp42\xff\xfe", "is not a text file"), ("clip.txt", b"\x00\x00\x00\x18", "is not a text file"),
                                   ("t.json", '{"segments": [', "not complete JSON")):
            code, said = self.check(name, content)
            self.assertEqual(code, 2)
            self.assertIn(why, said)
        code, said = self.run_on(self.file("ad.txt", AD), self.folder / "nothing.txt")
        self.assertEqual(code, 2)
        self.assertIn("I could not open", said)

    def test_the_two_files_the_wrong_way_round(self):
        code, said = self.run_on(self.file("t.srt", f"1\n00:00:00,000 --> 00:00:05,000\n{AD}\n"), self.file("ad.txt", AD))
        self.assertEqual(code, 2)
        self.assertIn("Put the script first", said)

    def test_a_blank_left_in_the_script(self):
        code, said = self.check("t.txt", AD, script="We clear it in [how long it takes].")
        self.assertEqual(code, 2)
        self.assertIn("[how long it takes]", said)

    def test_the_length_of_a_script(self):
        code, said = self.run_on(self.file("ad.txt", AD))
        self.assertEqual(code, 0)
        self.assertEqual(said, "12 words / 2.5 words a second = 4.8 seconds of talking. With 1 second of quiet at the end: 5.8 seconds.\n")


if __name__ == "__main__":
    unittest.main()
