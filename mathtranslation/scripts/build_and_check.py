import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_build import run


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:], translation=True))
