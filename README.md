# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-sentence/main/icon.png' card_color='#A8551C' width='50' height='50' style='vertical-align:bottom'/> ovos-sentence

> **Alpha** – it works, but what it returns may still change.

What was in a sentence? It takes one apart with [OpenVoiceOS](https://openvoiceos.org)' own parsers: the wish, the numbers, the time, and what was left
over. Then it builds the answer, in any of ten languages. Made for [Emkay](https://emkay.ai), works on any OpenVoiceOS.

[ovos-xray](https://github.com/emkay-voice/ovos-xray) shows *who* took a sentence. This shows *what was in it*.

```
pip install --pre ovos-sentence
```

## Examples

```
$ ovos-sentence "set an alarm for tuesday at two" -a da-DK
[set] an [alarm] for [tuesday at two]

  wish      alarm
  when      Tuesday 29 December 2026, 02:00
  numbers   two = 2
  left over an for
  answer    Din alarm er indstillet til tirsdag, den ni og tyvende klokken to, i fire dage.
```

`-l` is the language of the sentence, `-a` that of the answer, and `--json` gives it all as data.

It comes with [Emkay](https://app.emkay.ai). In [Emkay Terminal](https://github.com/emkay-voice/terminal) the command is called `apart`, and speaks the assistant's language:

```
apart "wake me up tomorrow at half past seven"
```

## From Python

```python
from ovos_sentence import take_apart, build

found = take_apart("remind me to feed the cat on tuesday at two", "en-US")
found["wish"]    # 'reminder'
found["when"]    # '2026-12-29T02:00'
found["left"]    # ['me', 'to', 'feed', 'the', 'cat']
found["pieces"]  # which words were used for what: start, end, kind

build(found, "de-DE")["text"]
```

What comes out of `take_apart` has no language in it. The same sentence in Danish, French or Italian gives the same wish and the same time, so any language can answer.

## Does a language understand itself?

OpenVoiceOS writes *half past seven* when it speaks, and reads *half past seven* when it listens. Those are two different pieces of code. This asks a language to read
what it has just said:

```
$ ovos-sentence --itself da-DK
  ✓ number         treogfyrre
  ✗ how long       to minuter
      is 0:02:00, but it reads nothing
```

A ✗ is a word the assistant says, and doesn't know when it hears it. It is a quick way to find something to mend in your own language, in
[ovos-date-parser](https://github.com/OpenVoiceOS/ovos-date-parser) or [ovos-number-parser](https://github.com/OpenVoiceOS/ovos-number-parser).

## What it doesn't do

- It doesn't decide who gets a sentence. In OpenVoiceOS that is the pipeline's job. Here the wish is found by looking for a word: a timer, an alarm or a reminder.
- It doesn't mend anything. If the parser takes *two* for the night, you see 02:00, because that is what the assistant would do.
- The answers are filled in just as the skill does it. If the grammar comes out wrong, that is worth knowing too.

## Languages

English, Danish, German, Swedish, Norwegian Bokmål, Dutch, French, Spanish, Italian and Portuguese. The words are in
[words.json](https://github.com/emkay-voice/ovos-sentence/blob/main/ovos_sentence/words.json), fetched from ovos-skill-alerts by
[tools/words.py](https://github.com/emkay-voice/ovos-sentence/blob/main/tools/words.py). `--itself` works for every language the parsers know.

## Questions and ideas

Ask, share an idea or show what you made in [Emkay's discussions](https://github.com/orgs/emkay-voice/discussions) – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-sentence/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.

The words and the answers in `words.json` are from [ovos-skill-alerts](https://github.com/OpenVoiceOS/ovos-skill-alerts) (BSD-3-Clause, Copyright 2008-2021 Neongecko.com Inc.
All rights reserved, and OpenVoiceOS); its licence is in [LICENSE-ALERTS](https://github.com/emkay-voice/ovos-sentence/blob/main/LICENSE-ALERTS).
