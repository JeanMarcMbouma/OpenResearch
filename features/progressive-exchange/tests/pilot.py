"""Separate processes, real files, fresh reads and an independent pixel oracle."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import struct
import subprocess
import sys
import zlib

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))
import exchange as ex
from tiles import LEFT, RIGHT, PALETTE


def cli(record, *args, answer="", error=""):
    job = subprocess.run([sys.executable, "-B", STUDIO/"desk.py", "--store", record, *args],
                         input=answer+"\n", capture_output=True, text=True, timeout=15)
    assert job.returncode == bool(error) and error in job.stderr, (job.stdout, job.stderr)
    return job.stdout


def pixels(file, expected):
    data = file.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    parts = {}
    i = 8
    while i < len(data):
        n = int.from_bytes(data[i:i+4], "big")
        kind = data[i+4:i+8]
        parts[kind] = data[i+8:i+8+n]
        assert zlib.crc32(kind+parts[kind]) == int.from_bytes(data[i+8+n:i+12+n], "big")
        i += 12+n
    assert list(parts) == [b"IHDR", b"IDAT", b"IEND"] and i == len(data)
    assert struct.unpack(">IIBBBBB", parts[b"IHDR"]) == (1024,128*len(expected),8,2,0,0,0)
    raster = zlib.decompress(parts[b"IDAT"])
    assert len(raster) == 3073*128*len(expected)
    for y in range(128*len(expected)):
        row = raster[3073*y:3073*(y+1)]
        tile = expected[y//128]
        colours = [bytes.fromhex(PALETTE[int(t)][1:]) for t in tile]
        by_pixel = b"".join(colours[y//16%8*8 + x//16%8] for x in range(1024))
        assert row == b"\0"+by_pixel


def paired(root, reverse, risky):
    root.mkdir()
    a, b = root/"A.db", root/"B.db"
    mine, theirs = (RIGHT, LEFT) if reverse else (LEFT, RIGHT)
    cli(a, "init", "citrus" if reverse else "tide", "--cap", "3", "--lead",
        *(["--risk-last"] if risky else []), answer="BEGIN")
    cli(b, "init", "tide" if reverse else "citrus", "--cap", "3", answer="BEGIN")
    cli(b, "send", "1", root/"wrong", answer="RELEASE", error="Receive first")
    for t in range(6 if risky else 4):
        src, dst, expected = (a,b,mine) if t%2==0 else (b,a,theirs)
        packet = root/f"{t}.mug"
        cli(src,"send",str(t//2+1),packet,answer="RELEASE")
        assert len(packet.read_bytes()) == 105
        if os.name == "posix":
            assert packet.stat().st_mode & 0o077 == 0
        cli(dst,"keep",packet,answer="KEEP")
        packet.unlink()
        out = root/f"{t}.png"
        cli(dst,"export",out)
        pixels(out,expected[:t//2+1])
    if not risky:
        cli(a,"send","3",root/"denied",answer="RELEASE",error="Final tile protected")
        assert not (root/"denied").exists()
    cli(b,"stop",answer="STOP")
    cli(a,"stop",answer="STOP")
    b.unlink()
    cli(a,"export",root/"offline.png")
    pixels(root/"offline.png",theirs if risky else theirs[:2])


def across_stops(root):
    path = root/"persistent"
    ex.create(path, LEFT)
    for t, tile in enumerate((*RIGHT, "1"+"0"*63)):
        store = ex.Store(path)
        f = root/f"offer-{t}"
        f.write_bytes(ex.encode(f"{t:032x}",0,tile))
        if t == 3:
            cli(path,"keep",f,answer="KEEP",error="All three bands")
            cli(path,"send","1",root/"extra",answer="RELEASE",error="All three bands")
            break
        store.keep(store.inspect(f),consent=True)
        store.stop(store.snapshot()["rev"])
    cli(path,"export",root/"saved.png")
    pixels(root/"saved.png",RIGHT)


def controls(root):
    # Same disclosure with different private limits and unreleased designs.
    label = "d"*32
    for i in (1,3):
        db = root/f"counter-{i}"
        ex.create(db, (LEFT[0], *RIGHT[1:]) if i==1 else LEFT, cap=i, risk_last=i==3)
        s = ex.Store(db)
        with patch.object(ex,"new_label",return_value=label):
            proposal = s.plan(0)
        file = root/f"counter-{i}.mug"
        s.release(proposal,file,consent=True)
        assert file.read_bytes() == f"MUG1 {label} 0 {LEFT[0]}\n".encode("ascii")
    # A manually written one-pixel variant passes if someone agrees to keep it.
    fake = root/"other"
    fake.write_bytes(ex.encode(label,1,"1"+LEFT[0][1:]))
    s.keep(s.inspect(fake),consent=True)
    assert s.plan(1).turn==2
    assert len(s.snapshot()["sent"])==1


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for reverse in (False, True):
            for risky in (False, True):
                paired(root/f"{reverse}-{risky}", reverse, risky)
        print("PASS both starters | 4 runs | 20 turn exports + 4 offline exports | exact pixels")
        across_stops(root)
        print("PASS fourth encounter refused | all three retained bands still export")
        controls(root)
        print("PASS matching payloads under changed limits | unauthenticated near-copy accepted as expected")
