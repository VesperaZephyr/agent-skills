"""Named references. For a book use --entry main.tex --plan edits.json."""
import os
from pathlib import Path
import sys

from reference_plan import apply_review, main, plan


def standalone(root):
    # Compatibility for single-fragment P0 projects without a master TeX file.
    fragments = list(root.glob("part*.tex"))
    if len(fragments) != 1:
        raise SystemExit("Specify --entry and use a reviewed --plan for this project.")
    data = plan(fragments[0], None, False, None, root / "main.aux")
    import copy
    reviewed = copy.deepcopy(data)
    macros = dict(theorem="thm", definition="def", lemma="lem", proposition="prop",
                  corollary="cor", remark="rem", example="ex", problem="prob")
    for row in reviewed["rows"]:
        print(row)
        if row["label"] and row["kind"] in macros and row["number"].count(".") == 1:
            row["approved"] = True
    if "--apply" in sys.argv and any(r["approved"] for r in reviewed["rows"]):
        apply_review(data, reviewed, root, legacy=macros)


if __name__ == "__main__":
    root = Path(os.environ.get("MT_ROOT", ".")).resolve()
    if not (root / "main.tex").exists() and sys.argv[1:] in ([], ["--apply"]):
        standalone(root)
    else:
        os.chdir(root)
        main()
