import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_build import audit_log_text, run


def main(argv=None):
    return run(argv, translation=False)


if __name__ == "__main__":
    sys.exit(main())
