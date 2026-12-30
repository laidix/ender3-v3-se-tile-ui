"""Every text of the screens, and what the languages still miss.

Usage: texts.py            check klipper/languages
       texts.py new > klipper/languages/xx.json   an empty file for a new language
"""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = ROOT + "/klipper/languages"
TILES = ("Print", "Preheat", "Filament", "Control", "Settings", "Info", "bed", "nozzle")


def texts():
    """The English texts in the order of the module."""
    with open(ROOT + "/klipper/e3v3se_ui.py", encoding="utf-8") as f:
        tree = ast.parse(f.read())
    found = dict.fromkeys(TILES)

    def strings(node):
        return [n.value for n in ast.walk(node)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("TITLES", "LABELS"):
            for value in node.value.values:
                found.update(dict.fromkeys(strings(value)))
        elif isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CHOICES":
            for choice in node.value.elts:
                found[choice.elts[1].value] = None
                if isinstance(choice.elts[2], ast.Tuple):
                    for pair in choice.elts[2].elts:
                        found[pair.elts[1].value] = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr":
            found.update((text, None) for text in strings(node) if len(text) > 1)
        elif isinstance(node, ast.FunctionDef) and node.name == "_start_step":
            found.update((text, None) for text in strings(node) if text[:1].isupper()
                         and not text.startswith("What the"))
    # Same in every language
    return [text for text in found if re.search("[A-Za-z]{2}", re.sub(
        r"%[\d.+]*\w|\d+ (s|min)$", "", text)) and text not in (
            "PLA", "PETG", "TPU", "Ender-3 V3 SE", "dim")]


def problems(language, wanted):
    """Texts that are missing, unknown or have other places for the values."""
    marks = lambda text: re.findall(r"%[+\d.]*\w|%%", text)
    have = language["texts"]
    return (["missing: " + text for text in wanted if not have.get(text)]
            + ["not used: " + text for text in have if text not in wanted]
            + ["other values: " + text for text in wanted
               if have.get(text) and marks(have[text]) != marks(text)])


def main():
    wanted = texts()
    if sys.argv[1:] == ["new"]:
        json.dump({"name": "", "days": [""] * 7, "short": [""] * 7, "months": [""] * 12,
                   "date": "{day}, {number} {month}",
                   "texts": dict.fromkeys(wanted, "")}, sys.stdout,
                  ensure_ascii=False, indent=1)
        return 0
    bad = 0
    for name in sorted(os.listdir(FOLDER)):
        with open(os.path.join(FOLDER, name), encoding="utf-8") as f:
            found = problems(json.load(f), wanted)
        print("%s: %d texts, %d problems" % (name, len(wanted), len(found)))
        for line in found:
            print("  " + line)
        bad += len(found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
