"""Tests for gap_table.py. From the skill's folder: python3 scripts/tests/test_gap_table.py"""
from __future__ import annotations

import datetime
import importlib
import json
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "gap_table.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
g = importlib.import_module("gap_table")

TODAY = datetime.date(2030, 6, 30)


def buyer(person, want, source="our reviews", how="asked", **more):
    return {k: g.clean(v) for k, v in {"person": person, "want": want, "how": how, "source": source, **more}.items()}


def ad(advertiser, promise, started="", last_seen="", link="", quote="", near=""):
    return {"advertiser": advertiser, "promise": promise, "started": started, "last_seen": last_seen, "link": link, "quote": quote, "near": near}


def counted(buyers, ads, *ours):
    return g.count(buyers, ads, list(ours), TODAY)


def rows(buyers, ads, *ours):
    return {r.label: r for r in counted(buyers, ads, *ours).rows}


def text(buyers, ads, *ours):
    return g.report(counted(buyers, ads, *ours))


class Counting(unittest.TestCase):
    def test_same_person_twice_is_one(self):
        found = counted([buyer(1, "quiet"), buyer(1, "quiet"), buyer("1.0", " Quiet. ")], [ad("Pim", "")])
        self.assertEqual((len(found.rows), len(found.rows[0].people), found.people), (1, 1, 1))

    def test_one_person_can_want_two_things(self):
        found = counted([buyer(1, "quiet"), buyer(1, "light")], [])
        self.assertEqual(([len(r.people) for r in found.rows], found.people), ([1, 1], 1))

    def test_same_advertiser_twice_is_one(self):
        found = counted([], [ad("Pim", "quiet"), ad("PIM ", "Quiet"), ad("Oona", "quiet")])
        self.assertEqual((list(found.rows[0].ads), found.rivals), (["pim", "oona"], ["Pim", "Oona"]))

    def test_somebody_who_said_nothing_useful_still_counts_as_read(self):
        found = counted([buyer(1, "quiet"), buyer(2, "", how="")], [ad("Pim", "")])
        self.assertEqual(([r.label for r in found.rows], found.people, found.rivals), (["quiet"], 2, ["Pim"]))

    def test_one_person_is_kept_out_of_the_openings_and_the_table(self):
        said = text([buyer(1, "quiet", quote="so loud"), buyer(1, "quiet"), buyer(2, "light"), buyer(3, "light")], [ad("Pim", "cheap")])
        self.assertIn("**1. Light**", said)
        self.assertNotIn("**2.", said)
        self.assertNotIn("| Quiet", said)
        self.assertIn('One person each also mentioned: quiet, "so loud" (our reviews).', said)

    def test_the_table_holds_openings_what_is_already_said_and_our_own_idea(self):
        said = text([buyer(1, "light"), buyer(2, "light"), buyer(1, "cheap", quote="too dear")], [ad("Pim", "cheap", quote="Costs less"), ad("Pim", "stylish")], "made by hand", "Light")
        self.assertEqual([x for x in said.splitlines() if x.startswith("| ")][2:], [
            "| Light (your idea) | 2 of 2 asked for it | None. **Opening** |",
            '| Cheap | 1 of 2 asked for it. "too dear" (our reviews) | 1 of 1: Pim, start date not known: "Costs less" |',
            "| Made by hand (your idea) | Nobody | None |"])
        self.assertIn("nobody in what I read brought up: Pim (start date not known): stylish.", said)
        self.assertIn("Your idea, made by hand: nobody mentioned it in what I read, and no ad I read says it. It can still be a detail in an ad.", said)

    def test_a_side_nobody_read_is_never_called_silent(self):
        said = text([buyer(1, "light"), buyer(2, "light")], [], "by hand")
        self.assertNotIn("pening", said)
        self.assertNotIn("no ad I read", said)
        self.assertIn("| Light | 2 of 2 asked for it |", said)
        self.assertIn("I read no ads, so I cannot say yet", said)
        said = text([], [ad("Pim", "stylish")], "by hand")
        self.assertNotIn("obody mentioned", said)
        self.assertNotIn("brought up", said)
        self.assertIn("| By hand (your idea) | None |", said)
        self.assertIn("Ads say: Pim", said)

    def test_a_promise_two_advertisers_make_names_both_once(self):
        said = text([buyer(1, "a")], [ad("Pim", "x", quote="X now"), ad("Pim", "y", "2030-01-01", "2030-01-11"), ad("Oona", "x")])
        self.assertIn('Pim (seen running for 10 days): "X now" and y; Oona (start date not known): x.', said)


class AskedOrPraised(unittest.TestCase):
    def test_each_person_counts_once_and_a_request_comes_first(self):
        row = rows([buyer(1, "light", how="praised", quote="so light"), buyer(1, "light", how="Asked"), buyer(2, "light", how="praised"), buyer(3, "light", how="complained")], [])["light"]
        self.assertEqual(row.split(), {"asked": 1, "complained": 1, "praised": 1})

    def test_on_a_tie_more_requests_come_first(self):
        found = counted([buyer(1, "a", how="praised"), buyer(2, "a", how="praised"), buyer(1, "b", how="praised"), buyer(2, "b"), buyer(1, "c"), buyer(2, "c")], [ad("Pim", "")])
        self.assertEqual([r.label for r in found.rows], ["c", "b", "a"])

    def test_an_opening_that_rests_on_praise_says_so(self):
        for ways, words in ((("asked", "praised"), "only one person is left"), (("praised", "praised"), "nobody asked for it"), (("asked", "complained"), None), (("asked", "asked", "praised"), None)):
            said = text([buyer(n, "light", how=how) for n, how in enumerate(ways)], [ad("Pim", "")])
            self.assertIn("**1. Light**", said)
            self.assertIn(words, said) if words else self.assertNotIn("rests on praise", said)

    def test_a_complaint_about_us_is_told_once_and_checked_when_it_is_an_opening(self):
        mine = buyer(1, "quick replies", how="complained about us", quote="took ages")
        said = text([mine], [ad("Pim", "")])
        self.assertIn('**A complaint about your own business:** "took ages" (our reviews).', said)
        self.assertEqual(said.split(g.CHECK)[0].count("took ages"), 1)
        self.assertTrue(any("does not do it" in c for c in counted([mine, buyer(2, "quick replies")], [ad("Pim", "")]).checks))
        self.assertFalse(any("does not do it" in c for c in counted([buyer(1, "x", how="complained"), buyer(2, "x")], [ad("Pim", "")]).checks))

    def test_the_split_is_given_only_when_it_is_mixed(self):
        for ways, words in ((("asked", "asked"), "2 of 2 people asked for it."), (("praised", "praised"), "2 of 2 people praised it."), (("complained", "complained"), "2 of 2 people complained about it."),
                            (("praised", "asked"), "2 of 2 people brought it up: 1 asked, 1 praised.")):
            said = text([buyer(n, "light", how=how) for n, how in enumerate(ways)], [ad("Pim", "")])
            self.assertIn(f"- {words} No ad I read says it.", said)
            self.assertIn(f"| Light | {words.replace(' people', '').replace(' brought it up', '')[:-1]} |", said)

    def test_a_want_left_out_is_counted_and_is_never_an_opening(self):
        buyers, ads = [buyer(n, want) for want in ("easy on the stomach", "sliced") for n in (1, 2)], [ad("Pim", "")]
        found = g.count(buyers, ads, [], TODAY, skip=[["Easy on the stomach", "it is about health."], ["nothing", "x"]])
        said = g.report(found)
        self.assertIn("**1. Sliced**", said)
        self.assertNotIn("**2.", said)
        self.assertIn("Counted, and not used for an ad: easy on the stomach (2 of 2 people), because it is about health.", said)
        self.assertIn("| Easy on the stomach | 2 of 2 asked for it | None |", said)
        self.assertTrue(any('--skip says "nothing"' in c for c in found.checks))

    def test_any_other_word_stops(self):
        with self.assertRaisesRegex(g.Problem, "row 1: how must be one of"):
            counted([buyer(1, "light", how="liked")], [])


class Matching(unittest.TestCase):
    def test_a_narrower_want_keeps_its_own_count_and_is_named_beside_the_broader_one(self):
        said = text([buyer(1, "calm"), buyer(2, "calm"), buyer(3, "no dryer", part_of="Calm")], [ad("Pim", "")])
        self.assertIn("- 2 of 3 people asked for it. No ad", said)
        self.assertIn("- Close to it: no dryer (1 person)", said)

    def test_a_near_match_is_told_and_does_not_close_the_opening(self):
        said = text([buyer(1, "calm"), buyer(2, "calm")], [ad("Pim", "kind staff", quote="We love pets", near="calm")])
        self.assertIn('- Near match: Pim says "We love pets".', said)
        self.assertIn("**1. Calm**", said)

    def test_a_name_that_matches_nothing_is_pointed_out(self):
        checks = counted([buyer(1, "calm", part_of="clam")], [ad("Pim", "x", near="cam")]).checks
        self.assertTrue(any('part_of says "clam"' in c for c in checks) and any('near says "cam"' in c for c in checks))

    def test_what_to_compare_is_said(self):
        checks = counted([buyer(1, "less noise"), buyer(2, "less noise"), buyer(3, "silence")], [ad("Pim", "quiet")]).checks
        self.assertTrue(any("(less noise)" in c and "(quiet)" in c for c in checks))
        self.assertTrue(any("(silence)" in c for c in checks))

    def test_what_is_settled_is_not_asked_again(self):
        self.assertEqual(counted([buyer(1, "calm"), buyer(2, "calm"), buyer(3, "no dryer", part_of="calm")], [ad("Pim", "kind", near="calm")]).checks, [])

    def test_a_number_used_in_two_sources_is_pointed_out(self):
        checks = counted([buyer(1, "a"), buyer(1, "b", "a forum"), buyer(2, "a")], []).checks
        self.assertTrue(any(c.startswith("Person 1 is in more than one source") for c in checks))


class Dates(unittest.TestCase):
    def run_of(self, *pairs):
        found = counted([], [ad("Pim", "quiet", *pair) for pair in pairs])
        return found.rows[0].ads["pim"].run(), found.checks

    def test_the_longest_run(self):
        self.assertEqual(self.run_of(("2030-01-01", "2030-01-31"), ("2030-01-01", "2030-03-02"), ("2029-01-01", ""))[0], "seen running for 60 days")
        self.assertEqual(self.run_of(("2030-01-01", "2030-01-02"))[0], "seen running for 1 day")
        self.assertEqual(self.run_of(("2030-01-01", "2030-01-01"))[0], "seen running the day it started")

    def test_with_only_a_start_date_there_is_no_day_count(self):
        self.assertEqual(self.run_of(("2030-02-03", ""), ("2030-01-03", "")), ("running at least since 3 January 2030", []))

    def test_without_a_start_date_the_run_is_not_known(self):
        self.assertEqual(self.run_of(("", "2030-01-31")), ("start date not known", []))

    def test_a_bad_date_is_said_and_not_counted(self):
        for pair, why in ((("01/02/2030", "2030-03-01"), "not a YYYY-MM-DD"), (("2030-02-30", ""), "not a real date"),
                          (("2030-03-02", "2030-03-01"), "before started"), (("2030-03-02", "2031-03-01"), "in the future"), (("2031-03-02", ""), "in the future")):
            run, checks = self.run_of(pair)
            self.assertEqual(run, "start date not known")
            self.assertIn(why, checks[0])


class Text(unittest.TestCase):
    def test_odd_characters_stay_inside_their_cell(self):
        said = text([buyer(1, "a | b\nc", "thread", quote="[x](http://bad.example) \u201cna\u00efve\u201d \U0001f600 | <b>", link="https://a.example/q?(1)|2")], [ad("Caf\u00e9 | Co", "a | b c")])
        lines = [x for x in said.splitlines() if x.startswith("| A")]
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0].replace("\\|", "").count("|"), 4)
        for piece in ("na\u00efve", "\U0001f600", "Caf\u00e9", "\\<b\\>", "(https://a.example/q?%281%29%7C2)"):
            self.assertIn(piece, lines[0])
        self.assertNotIn("bad.example)", lines[0])

    def test_only_a_web_link_becomes_a_link(self):
        self.assertEqual(g.linked("page", "javascript:alert(1)"), "page")
        self.assertEqual(g.linked("page", ""), "page")
        self.assertEqual(g.linked("page", "https://a.example/1"), "[page](https://a.example/1)")

    def test_a_quote_is_short_and_carries_no_contact_detail(self):
        at = chr(64)
        self.assertEqual(g.short(f"write to sam{at}post.example or {at}sam_x or +1 (555) 010-0199 now"), "write to [removed] or [removed] or [removed] now")
        self.assertEqual(g.short("it broke in 2029, after 14 days"), "it broke in 2029, after 14 days")
        self.assertEqual(g.short("a " * 40), " ".join(["a"] * g.QUOTE_WORDS) + "...")

    def test_two_people_are_quoted_for_an_opening_requests_first(self):
        said = text([buyer(1, "light", how="praised", quote="feels like air"), buyer(1, "light", how="praised", quote="air again"), buyer(2, "light"), buyer(2, "light", quote="my arm hurts")], [ad("Pim", "")])
        self.assertIn('They said: "my arm hurts" (our reviews) and "feels like air" (our reviews)', said)

    def test_only_the_check_lines_are_not_for_the_person(self):
        said = text([buyer(1, "light"), buyer(2, "light")], [ad("Pim", "quiet")])
        self.assertEqual(said.count(g.CHECK), 1)
        self.assertNotIn("CHECK", text([buyer(1, "light"), buyer(2, "light")], [ad("Pim", "")]))


class Files(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def file(self, name, text):
        path = Path(self.folder.name) / name
        path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        return str(path)

    def script(self, buyers, ads, *more):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), buyers, ads, *more], capture_output=True, text=True, encoding="utf-8")

    def stopped(self, buyers, ads, *words):
        done = self.script(buyers, ads)
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertNotIn("Traceback", done.stderr)
        for w in words:
            self.assertIn(w, done.stderr)
        return done.stderr

    BUYERS = 'person,want,how,source,quote\n1,light,complained,our reviews,"so heavy, my arm hurts"\n2,light,asked,a forum,\n'
    ADS = "Advertiser,Promise,Started,Last seen,Link\nPim,quiet,2025-01-01,2025-01-11,https://a.example/1\n"

    def test_csv_and_json_give_the_same_answer(self):
        as_csv = self.script(self.file("b.csv", "\ufeff" + self.BUYERS.replace("\n", "\r\n")), self.file("a.csv", self.ADS))
        self.assertEqual(as_csv.returncode, 0, as_csv.stderr)
        self.assertIn("| Light | 2 of 2: 1 asked, 1 complained | None. **Opening** |", as_csv.stdout)
        self.assertIn("[Pim](https://a.example/1) (seen running for 10 days)", as_csv.stdout)
        as_json = self.script(
            self.file("b.json", json.dumps([{"person": 1, "want": "light", "how": "complained", "source": "our reviews", "quote": "so heavy, my arm hurts"}, {"person": 2, "want": "light", "how": "asked", "source": "a forum", "quote": None}])),
            self.file("a.json", json.dumps([{"advertiser": "Pim", "promise": "quiet", "started": "2025-01-01", "last_seen": "2025-01-11", "link": "https://a.example/1"}])))
        self.assertEqual(as_json.stdout, as_csv.stdout)

    def test_empty_files(self):
        for empty in ("", "\n\n", "[]"):
            done = self.script(self.file("b", empty), self.file("a", empty))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("0 different people. Competitors whose ads I read: 0.", done.stdout)
            self.assertIn("I read nobody's own words", done.stdout)
        done = self.script(self.file("b.csv", self.BUYERS.split("\n")[0]), self.file("a.csv", self.ADS))
        self.assertIn("0 different people. Competitors whose ads I read: 1 (Pim).", done.stdout)

    def test_the_worked_example_is_what_the_counter_prints(self):
        example = (HERE.parent.parent / "references" / "example.md").read_text(encoding="utf-8")
        buyers, ads = re.findall(r"```csv\n(.*?)```", example, re.S)
        command = re.search(r"`python3 scripts/gap_table.py buyers.csv ads.csv (.*)`", example)[1]
        done = self.script(self.file("b.csv", buyers), self.file("a.csv", ads), *shlex.split(command))
        self.assertEqual(done.returncode, 0, done.stderr)
        answer = example.split("STARTS HERE]**")[1].split("ENDS HERE]**")[0]
        for line in done.stdout.split(g.CHECK)[0].splitlines():
            self.assertIn(line, answer.splitlines())

    def test_their_own_word_for_competitors(self):
        done = self.script(self.file("b.csv", self.BUYERS), self.file("a.csv", self.ADS), "--rivals", "bakers")
        self.assertIn("Bakers whose ads I read: 1 (Pim).", done.stdout)
        self.assertIn("| Bakers whose ads say it |", done.stdout)

    def test_a_wrong_file_is_named_and_stops(self):
        buyers, ads = self.file("b.csv", self.BUYERS), self.file("a.csv", self.ADS)
        self.stopped(ads, buyers, "a.csv does not look like the buyers file", "person")
        self.stopped(buyers, str(Path(self.folder.name) / "none.csv"), "none.csv could not be opened")
        self.stopped(buyers, self.folder.name, "could not be opened")
        self.stopped(self.file("p.png", b"\x89PNG\r\n\x1a\n\xff"), ads, "p.png is not UTF-8 text")
        self.stopped(self.file("b.json", "[{"), ads, "not valid JSON")
        self.stopped(self.file("o.json", '{"person": 1}'), ads, "must be a JSON list")
        self.stopped(self.file("n.json", '[{"person": 1, "want": ["a", "b"], "how": "asked", "source": "x"}]'), ads, "row 1", "one row for each")
        self.stopped(self.file("semi.csv", self.BUYERS.replace(",", ";")), ads, "does not look like the buyers file")
        self.stopped(self.file("comma.csv", "person,want,how,source\n1,light, small,asked,x\n"), ads, "row 1", "double quotes")

    def test_a_name_is_refused_and_not_repeated(self):
        for who in ("Sam Vale", "5550100199", "", "-1"):
            said = self.stopped(self.file("b.csv", f"person,want,how,source\n{who},light,asked,x\n"), self.file("a.csv", self.ADS), "never a name".capitalize())
            self.assertNotIn(who or "no value", said)


if __name__ == "__main__":
    unittest.main()
