"""Fetch the words again: python tools/words.py <a clone of ovos-skill-alerts>   ->  ovos_sentence/words.json"""
import json
import pathlib
import sys

LANGS = ("en-US", "da-DK", "de-DE", "sv-SE", "nb-NO", "nl-NL", "fr-FR", "es-ES", "it-IT", "pt-PT")
at = pathlib.Path(sys.argv[1]) / "locale"
lines = lambda f: [x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
out = {}
for lang in LANGS:
    voc = {k: lines(at / lang / f"vocab/{k}.voc") for k in ("alarm", "timer", "reminder", "remind", "create")}
    out[lang] = {"wishes": {"alarm": voc["alarm"], "timer": voc["timer"], "reminder": voc["reminder"] + voc["remind"]}, "create": voc["create"],
                 "names": {k: lines(at / lang / f"dialog/words/{k}.dialog")[0] for k in ("alarm", "timer", "reminder")},
                 "when_line": lines(at / lang / "dialog/confirm_alert_set.dialog")[0], "how_long_line": lines(at / lang / "dialog/confirm_timer_started.dialog")[0]}
about = "Words and answers from ovos-skill-alerts, https://github.com/OpenVoiceOS/ovos-skill-alerts – BSD-3-Clause, Copyright 2008-2021 Neongecko.com Inc., and OpenVoiceOS"
target = pathlib.Path(__file__).resolve().parent.parent / "ovos_sentence/words.json"
target.write_text(json.dumps({"about": about, "languages": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
