"""What was in a sentence?

    >>> from ovos_sentence import take_apart, build
    >>> found = take_apart("set an alarm for tuesday at two", "en-US")
    >>> found["wish"], found["when"], found["left"]
    ('alarm', '2026-12-29T02:00', ['an', 'for'])
    >>> build(found, "da-DK")["text"]
    'Din alarm er indstillet til tirsdag, …'

The time and the numbers are read by OpenVoiceOS' own parsers, ovos-date-parser and ovos-number-parser, so this shows what an assistant
finds – and what it gets wrong. In between there is no language: `found` is the same, whoever said it. Any language can answer.

The words for a wish and the answers are those of ovos-skill-alerts (timers, alarms and reminders); see words.json. Another skill's can be
given as `words`.
"""
import difflib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

_words = None
WORD = re.compile(r"[^\W_](?:[\w'’:.-]*[^\W_])?")


def words():
    """ovos-skill-alerts' own words and answers, by language."""
    global _words
    if _words is None:
        _words = json.loads((Path(__file__).parent / "words.json").read_text(encoding="utf-8"))["languages"]
    return _words


def languages():
    """The languages that can both take a sentence apart and build the answer."""
    return list(words())


def _voc(lang, book):
    book = book or words()
    if lang in book:
        return book[lang]
    short = lang.lower().split("-")[0]
    return next((v for k, v in book.items() if k.lower().split("-")[0] == short), None)


def _find(text, phrases):
    """Where the longest of the phrases is, as whole words."""
    for p in sorted(phrases, key=len, reverse=True):
        m = re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", text, re.I)
        if p and m:
            return m.span()
    return None


def _used(text, rest):
    """The words a parser used: those that aren't in what it gave back."""
    spans = [m.span() for m in WORD.finditer(text)]
    said = [text[s:e].lower() for s, e in spans]
    back = [m[0].lower() for m in WORD.finditer(rest)]
    kept = set()
    for block in difflib.SequenceMatcher(None, said, back, autojunk=False).get_matching_blocks():
        kept |= set(range(block.a, block.a + block.size))
    return [spans[i] for i in range(len(spans)) if i not in kept]


def _numbers(text, lang):
    try:
        from numtag import tag_numbers
        return [{"text": n.text, "value": str(n.value), "start": n.char_span[0], "end": n.char_span[1]} for n in tag_numbers(text, lang.split("-")[0].lower())]
    except Exception:                           # a language numtag doesn't read
        return []


def take_apart(text, lang, now=None, words=None):
    """What is in the sentence, as plain data (it goes straight into JSON):

    wish      "alarm", "timer", "reminder" or None
    how_long  seconds, when it says how long
    when      "2026-12-29T02:00", when it says a time instead
    numbers   every number: text, value, start, end
    pieces    which words were used for what: start, end, kind ("wish", "how_long", "when")
    left      the words nobody used
    """
    from ovos_date_parser import extract_datetime, extract_duration
    now = (now or datetime.now()).replace(second=0, microsecond=0)
    voc = _voc(lang, words) or {}
    out = {"text": text, "lang": lang, "now": now.replace(tzinfo=None).isoformat(timespec="minutes"),
           "wish": None, "how_long": None, "when": None, "numbers": _numbers(text, lang), "pieces": [], "left": []}

    def piece(span, kind):
        out["pieces"].append({"start": span[0], "end": span[1], "kind": kind})

    for kind, phrases in (voc.get("wishes") or {}).items():
        if span := _find(text, phrases):
            out["wish"] = kind
            piece(span, "wish")
            break
    if span := _find(text, voc.get("create", [])):
        piece(span, "wish")
    # as the skill does it: first how long, then when
    try:
        found = extract_duration(text, lang=lang)
    except Exception:                           # the parser doesn't know the language
        found = None
    if found and found[0]:
        out["how_long"], kind = int(found[0].total_seconds()), "how_long"
    else:
        try:
            found = extract_datetime(text, lang=lang, anchorDate=now)
        except Exception:
            found = None
        kind = "when"
        if found:
            out["when"] = found[0].replace(tzinfo=None).isoformat(timespec="minutes")
    if out["how_long"] is not None or out["when"]:
        for span in _used(text, found[1]):
            piece(span, kind)
    out["pieces"].sort(key=lambda p: (p["start"], p["end"]))
    out["left"] = [m[0] for m in WORD.finditer(text) if not any(p["start"] < m.end() and m.start() < p["end"] for p in out["pieces"])]
    return out


def build(found, lang, words=None):
    """The answer to what take_apart() found, in any language: {"line", "slots", "text"}, or None when there is nothing to answer.

    The line and the way it is filled are ovos-skill-alerts' own, so a hole in it that doesn't fit the word beside it is shown as it is.
    """
    from ovos_date_parser import nice_date_time, nice_duration, nice_time
    voc = _voc(lang, words)
    now, wish = datetime.fromisoformat(found["now"]), found["wish"]
    if not voc:
        return None
    if found["how_long"]:
        secs = found["how_long"]
        if wish in (None, "timer"):
            slots = {"remaining": nice_duration(secs, lang=lang)}
            return {"line": voc["how_long_line"], "slots": slots, "text": _fill(voc["how_long_line"], slots)}
        at = now + timedelta(seconds=secs)
    elif found["when"] and wish:
        at = datetime.fromisoformat(found["when"])
        secs = max(0, int((at - now).total_seconds()))
    else:
        return None
    begin = nice_date_time(at, lang=lang, now=now) if at.date() != now.date() else nice_time(at, lang=lang)
    secs -= secs % (3600 if secs >= 86400 else 60)          # after a day, nobody counts the minutes
    slots = {"kind": voc["names"][wish], "begin": begin, "remaining": nice_duration(secs, lang=lang)}
    return {"line": voc["when_line"], "slots": slots, "text": _fill(voc["when_line"], slots)}


def _fill(line, slots):
    return re.sub(r"\{(\w+)\}", lambda m: str(slots.get(m[1], m[0])), line)


def itself(lang, now=None):
    """Does the language understand itself? What OpenVoiceOS says is given back to it, and it should mean the same.

    A list of {"about", "says", "means", "reads", "ok"}. For whoever looks after a language: a no here is a word it says and doesn't know.
    """
    from ovos_date_parser import extract_datetime, extract_duration, nice_date, nice_date_time, nice_duration, nice_time
    from ovos_number_parser import extract_number, pronounce_number
    now = (now or datetime.now()).replace(second=0, microsecond=0)
    day = (now + timedelta(days=4)).replace(hour=14, minute=0)
    out = []

    def ask(about, say, means, read):
        try:
            says = say()
        except Exception as e:
            says, reads = f"{type(e).__name__}: {e}", None
        else:
            try:
                reads = read(says)
            except Exception:
                reads = None
        out.append({"about": about, "says": says, "means": str(means), "reads": None if reads is None else str(reads), "ok": str(reads) == str(means)})

    first = lambda r: r and r[0]
    for n in (7, 21, 43, 97, 143, 2026, 100000):
        ask("number", lambda: pronounce_number(n, lang=lang).strip(), n, lambda s: (lambda x: None if x is False or x is None else int(x) if float(x).is_integer() else x)(extract_number(s, lang=lang)))
    for m in (1, 2, 30, 90, 1500):
        ask("how long", lambda: nice_duration(m * 60, lang=lang), timedelta(minutes=m), lambda s: first(extract_duration(s, lang=lang)))
    for hour, minute in ((19, 30), (19, 45), (19, 15)):
        at = now.replace(hour=0, minute=1), now.replace(hour=hour, minute=minute)
        # 7 or 19: a clock with twelve hours can't say which
        ask("time", lambda: nice_time(at[1], lang=lang), f"{hour % 12:02d}:{minute:02d}", lambda s: (lambda d: d and f"{d.hour % 12:02d}:{d.minute:02d}")(first(extract_datetime(s, lang=lang, anchorDate=at[0]))))
    ask("date", lambda: nice_date(day, lang=lang, now=now), day.date(), lambda s: (lambda d: d and d.date())(first(extract_datetime(s, lang=lang, anchorDate=now))))
    ask("date and time", lambda: nice_date_time(day, lang=lang, now=now), f"{day.date()} {day.hour % 12:02d}:00", lambda s: (lambda d: d and f"{d.date()} {d.hour % 12:02d}:{d.minute:02d}")(first(extract_datetime(s, lang=lang, anchorDate=now))))
    return out
