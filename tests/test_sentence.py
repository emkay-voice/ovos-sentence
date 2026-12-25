"""What it finds, and what it makes of it. The clock stands still on a Friday morning."""
import json
import re
from datetime import datetime

import pytest

from ovos_sentence import build, itself, languages, take_apart, words
from ovos_sentence.cli import _run, painted

NOW = datetime(2026, 12, 25, 10, 0)
SAME = {
    "en-US": "set an alarm for tuesday at two", "da-DK": "sæt en alarm til tirsdag klokken to", "de-DE": "stelle einen Wecker auf Dienstag um zwei",
    "sv-SE": "ställ larmet på tisdag klockan två", "nb-NO": "sett en alarm til tirsdag klokken to", "nl-NL": "zet een wekker voor dinsdag om twee uur",
    "fr-FR": "mets une alarme pour mardi à deux heures", "es-ES": "pon una alarma para el martes a las dos",
    "it-IT": "imposta una sveglia per martedì alle due", "pt-PT": "define um alarme para terça-feira às duas",
}


@pytest.mark.parametrize("lang", SAME)
def test_the_middle_has_no_language(lang):
    found = take_apart(SAME[lang], lang, NOW)
    assert (found["wish"], found["when"], found["how_long"]) == ("alarm", "2026-12-29T02:00", None)


@pytest.mark.parametrize("lang", SAME)
def test_every_language_can_answer(lang):
    answer = build(take_apart(SAME["en-US"], "en-US", NOW), lang)
    assert answer["text"] and "{" not in answer["text"]
    assert set(re.findall(r"\{(\w+)\}", answer["line"])) == set(answer["slots"])


def test_pieces_and_what_is_left():
    found = take_apart("Remind me to feed the cat on Tuesday at two", "en-US", NOW)
    assert found["wish"] == "reminder"
    assert found["left"] == ["me", "to", "feed", "the", "cat"]
    text = found["text"]
    assert [text[p["start"]:p["end"]] for p in found["pieces"] if p["kind"] == "when"] == ["on", "Tuesday", "at", "two"]
    assert painted(found, colour=False) == "[Remind] me to feed the cat [on Tuesday at two]"


def test_how_long():
    found = take_apart("set a timer for an hour and a half", "en-US", NOW)
    assert (found["wish"], found["how_long"], found["when"]) == ("timer", 5400, None)
    assert build(found, "en-US")["text"].startswith("Timer for one hour thirty minutes")


def test_no_time_no_answer():
    found = take_apart("don't set a timer", "en-US", NOW)
    assert found["wish"] == "timer" and "don't" in found["left"]
    assert build(found, "en-US") is None
    assert build(take_apart("tuesday at two", "en-US", NOW), "en-US") is None        # a time, but nothing to do with it


def test_a_language_nobody_knows():
    found = take_apart("blorp zonk", "xx-XX", NOW)
    assert found["left"] == ["blorp", "zonk"] and build(found, "xx-XX") is None


def test_numbers():
    assert [n["value"] for n in take_apart("forty three and seven", "en-US", NOW)["numbers"]] == ["43", "7"]


def test_it_is_json():
    json.dumps(take_apart("wake me up in ten minutes", "en-US", NOW))


def test_itself():
    rows = itself("en-US", NOW)
    assert len(rows) > 10 and all({"about", "says", "means", "reads", "ok"} == set(r) for r in rows)
    assert all(r["ok"] for r in rows if r["about"] == "number" and int(r["means"]) < 1000)


def test_words_are_whole():
    for lang in languages():
        voc = words()[lang]
        assert set(voc["wishes"]) == set(voc["names"]) == {"alarm", "timer", "reminder"}
        assert "{remaining}" in voc["how_long_line"] and {"{kind}", "{begin}", "{remaining}"} <= set(re.findall(r"\{\w+\}", voc["when_line"]))


def test_command():
    out = []
    assert _run(["-l", "da-DK", "sæt en timer på ti minutter"], out.append, out.append, "en-US", "apart", False) == 0
    assert "10 min" in "".join(out)
    assert _run([], out.append, out.append, "en-US", "apart", False) == 2


def test_apart_in_emkay_terminal():
    """The entry point brings the command, with its help and the options in it."""
    pytest = __import__("pytest")
    commands = pytest.importorskip("emkay_terminal.commands")
    from ovos_sentence import terminal  # noqa: F401
    cmd = commands.REGISTRY["apart"]
    assert "--itself" in cmd.usage and cmd.help.startswith("take a sentence apart")

    class Ctx:
        tty = False
        said = ""

        def out(self, text):
            self.said += text
        err = out
    ctx = Ctx()
    assert cmd.fn(ctx, ["-l", "en-US", "set a timer for ten minutes"]) == 0
    assert "10 min" in ctx.said and "\x1b" not in ctx.said      # no colours down a pipe
