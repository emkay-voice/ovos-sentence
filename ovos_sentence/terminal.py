"""`apart` in Emkay Terminal (the emkay.terminal.command entry point)."""
from emkay_terminal.commands import command

from ovos_sentence.cli import _run


def _lang():
    try:
        from ovos_config import Configuration
        return Configuration().get("lang") or "en-US"
    except Exception:
        return "en-US"


@command("apart", group="ovos", usage='apart [-l lang] [-a lang] [--json] "sentence" | --itself [lang]',
         help="take a sentence apart: the wish, the numbers, the time and what was left over")
def apart(ctx, args):
    return _run(args, ctx.out, ctx.err, _lang(), "apart", ctx.tty)
