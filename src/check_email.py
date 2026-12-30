# file: src/check_email.py
"""Check a whole email, text and links together.

  python src/check_email.py message.eml
  python src/check_email.py message.txt
  python src/check_email.py "email text"
"""
import sys
from pathlib import Path

from detector import check_email, load_models, read_eml


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.stdout.reconfigure(errors="backslashreplace")
    argument, links, eml = sys.argv[1], None, None
    if argument.lower().endswith((".eml", ".txt")):
        path = Path(argument)
        if not path.is_file():
            raise SystemExit(f"File not found: {argument}")
        if path.suffix.lower() == ".eml":
            eml = path.read_bytes()
        else:
            text = path.read_text(encoding="utf-8", errors="replace")
    else:
        text = argument

    try:
        if eml is not None:
            text, links = read_eml(eml)
        result = check_email(text, links, load_models())
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(str(error))

    def mark(name):
        return "ALARM" if result["alarms"][name] else "ok"

    print(f"Verdict: {result['verdict']} ({sum(result['alarms'].values())} of 3 checks raised an alarm)\n")
    print(f"  {mark('wording'):<6} Wording      {result['words']:.0%}")
    print(f"  {mark('indicators'):<6} Indicators   {result['indicators']:.0%}")
    for name, phrases in result["phrases"].items():
        print(f"           {name}: {', '.join(phrases[:6])}")
    print(f"  {mark('links'):<6} Links        {len(result['links'])} checked")
    for link in result["links"][:10]:
        # hxxp: so nobody opens it by accident. Control characters could change what the terminal shows.
        shown = "".join(c if c.isprintable() else "?" for c in link["url"].replace("http", "hxxp", 1)[:90])
        score = link["status"] if link["status"] != "checked" else f"{link['score']:.0%}"
        print(f"           {score:<8} {shown}")
        if link["signs"]:
            print(f"                    contains {'; '.join(link['signs'])}")
    if result["links_skipped"]:
        print(f"           {result['links_skipped']} more links were not checked")


if __name__ == "__main__":
    main()
