"""ovos-sentence, and `apart` in Emkay Terminal."""
import json
import sys
from datetime import datetime

from ovos_sentence import build, itself, languages, take_apart

USAGE = """Usage: {name} [-l LANG] [-a LANG] [--json] "sentence"  |  {name} --itself [LANG]
what was in a sentence

{name} "set an alarm for tuesday at two"        take it apart
{name} -l da-DK "sæt en alarm til tirsdag"       a sentence in another language
{name} -a de-DE "set an alarm for tuesday"       … and the answer in another one
{name} --itself da-DK                            does the language understand what it says itself?
"""
COLOURS = {"wish": "45;97", "when": "42;30", "how_long": "43;30"}


def painted(found, colour=True):
    text, out, at = found["text"], "", 0
    joined = []
    for p in found["pieces"]:                   # two words beside each other for the same thing are one piece
        if joined and joined[-1]["kind"] == p["kind"] and text[joined[-1]["end"]:p["start"]].isspace():
            joined[-1]["end"] = p["end"]
        elif not joined or p["start"] >= joined[-1]["end"]:
            joined.append(dict(p))
    for p in joined:
        out += text[at:p["start"]] + (f"\x1b[{COLOURS[p['kind']]}m {text[p['start']:p['end']]} \x1b[0m" if colour else f"[{text[p['start']:p['end']]}]")
        at = p["end"]
    return out + text[at:]


def _run(args, out, err, lang, name, colour):
    answer_in, as_json, sentence, self_test = None, False, [], False
    args = list(args)
    while args:
        a = args.pop(0)
        if a in ("-h", "--help"):
            out(USAGE.format(name=name))
            return 0
        if a in ("-l", "-a"):
            if not args:
                err(USAGE.format(name=name))
                return 2
            lang, answer_in = (args.pop(0), answer_in) if a == "-l" else (lang, args.pop(0))
        elif a == "--json":
            as_json = True
        elif a == "--itself":
            self_test = True
        else:
            sentence.append(a)
    if self_test:
        rows = itself(sentence[0] if sentence else lang)
        if as_json:
            out(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
        else:
            for r in rows:
                out(f"  {'✓' if r['ok'] else '✗'} {r['about']:14} {r['says']}" + ("" if r["ok"] else f"\n      is {r['means']}, but it reads {r['reads'] or 'nothing'}") + "\n")
            out(f"\n{sum(r['ok'] for r in rows)} of {len(rows)}\n")
        return 0 if all(r["ok"] for r in rows) else 1
    if not sentence:
        err(USAGE.format(name=name))
        return 2
    found = take_apart(" ".join(sentence), lang)
    answer = build(found, answer_in or lang)
    if as_json:
        out(json.dumps({**found, "answer": answer}, ensure_ascii=False, indent=1) + "\n")
        return 0
    out(painted(found, colour) + "\n\n")
    row = lambda k, v: out(f"  {k:10}{v}\n")
    row("wish", found["wish"] or "none it knows")
    if found["how_long"] is not None:
        m, s = divmod(found["how_long"], 60)
        row("how long", " ".join(x for x in (f"{m} min" if m else "", f"{s} s" if s else "") if x) or "0 s")
    elif found["when"]:
        d = datetime.fromisoformat(found["when"])
        row("when", f"{d:%A} {d.day} {d:%B %Y, %H:%M}")
    else:
        row("when", "no time in it")
    if found["numbers"]:
        row("numbers", ", ".join(f"{n['text']} = {n['value']}" for n in found["numbers"]))
    row("left over", " ".join(found["left"]) or "nothing")
    if answer:
        row("answer", answer["text"])
    return 0


def main():
    """The command line."""
    import locale
    lang = (locale.getlocale()[0] or "en_US").replace("_", "-")
    if lang.split("-")[0] not in {x.split("-")[0] for x in languages()}:
        lang = "en-US"
    sys.exit(_run(sys.argv[1:], sys.stdout.write, sys.stderr.write, lang, "ovos-sentence", sys.stdout.isatty()))


def apart(ctx, args):
    """take a sentence apart: the wish, the numbers, the time and what was left over"""
    lang = "en-US"
    try:
        from ovos_config import Configuration
        lang = Configuration().get("lang") or lang
    except Exception:
        pass
    return _run(args, ctx.out, ctx.err, lang, "apart", True)
