#!/usr/bin/env python3
"""Write or check SHA256SUMS for the release files.

    python scripts/make_checksums.py            write
    python scripts/make_checksums.py --check    compare (also: sha256sum -c SHA256SUMS)
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = ["cad/stl/*.stl", "cad/3mf/*.3mf", "cad/step/*.step", "media/assembly_film.mp4",
            "simulation/params.json", "simulation/budget/mass_budget.csv", "docs/fmea.csv", "electronics/kicad/bom.csv"]


def main():
    files = sorted((q for pattern in PATTERNS for q in ROOT.glob(pattern)), key=lambda q: q.as_posix())
    text = "".join(f"{hashlib.sha256(q.read_bytes()).hexdigest()}  {q.relative_to(ROOT).as_posix()}\n" for q in files)
    out = ROOT / "SHA256SUMS"
    if "--check" in sys.argv[1:]:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print("PASS  SHA256SUMS" if same else "FAIL  SHA256SUMS is out of date: run scripts/make_checksums.py")
        return 0 if same else 1
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {len(files)} checksums")
    return 0


if __name__ == "__main__":
    sys.exit(main())
