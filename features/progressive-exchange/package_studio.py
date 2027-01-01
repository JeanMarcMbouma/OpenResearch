"""Build the portable source archive deterministically. No user records included."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

here = Path(__file__).resolve().parent
with ZipFile(here/"Pattern-Studio.zip","w") as bundle:
    for name in ("START-HERE.md","artwork.py","demo.py","desk.py","exchange.py",
                 "layouts.py","studio.py","tiles.py","workshop.py"):
        item = ZipInfo("Pattern-Studio/"+name)
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        bundle.writestr(item,(here/"studio"/name).read_bytes(),compress_type=ZIP_DEFLATED)
