"""Search the original or retypeset PDF using the same phrase normalization."""
import argparse
import os
import find_orig_page

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("which", choices=["orig", "ours"])
    parser.add_argument("phrases", nargs="+")
    parser.add_argument("--pdf")
    parser.add_argument("--folio-offset", type=int, default=0)
    a = parser.parse_args()
    path = a.pdf or (os.getenv("ORIG_PDF") if a.which == "orig" else "main.pdf")
    if not path:
        parser.error("set ORIG_PDF or supply --pdf")
    raise SystemExit(find_orig_page.main(["--pdf", path, "--folio-offset", str(a.folio_offset), *a.phrases]))
