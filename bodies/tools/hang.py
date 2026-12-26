import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from human import Human
from sew import sew
from wardrobe import WARDROBE

if __name__ == "__main__":
    sources = Path(sys.argv[1])
    names = sys.argv[2:] or [name for name, cut in WARDROBE.items() if not cut.is_on_head]
    sew(Human(sources / "mh"), sources / "packs", WARDROBE, names, sources / "hung")
