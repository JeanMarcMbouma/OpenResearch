"""Build locally, test an isolated package consumer, then run the existing shared lab."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Timer
from xml.etree import ElementTree
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "specification" / "lab"
sys.path.insert(0, str(LAB))
import authority

PACKAGE = "OpenResearch.ChooseCheckStop"
VERSION = "0.1.0-preview.1"


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def run(args, cwd, timeout=90):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def build(temp):
    # A new feed, consumer directory and cache prevent reuse of another preview build.
    feed = temp / "feed"
    consumer = temp / "consumer"
    feed.mkdir()
    consumer.mkdir()
    run(["dotnet", "pack", "src", "-c", "Release", "-m:1", "-o", feed], HERE)
    package = feed / f"{PACKAGE}.{VERSION}.nupkg"
    binary = f"lib/net10.0/{PACKAGE}.dll"
    with ZipFile(package) as bundle:
        entries = bundle.namelist()
        expected = {"_rels/.rels", "[Content_Types].xml", "README.md", PACKAGE + ".nuspec",
                    binary, binary[:-3] + "xml"}
        extra = set(entries) - expected
        require(len(entries) == len(expected)+1 and expected <= set(entries) and len(extra) == 1
                and all(name.startswith("package/services/metadata/core-properties/")
                        and name.endswith(".psmdcp") for name in extra), "Unexpected package contents")
        spec = ElementTree.fromstring(bundle.read(PACKAGE + ".nuspec"))
        require(not spec.findall(".//{*}dependency"), "Unexpected package dependency")
        readme = bundle.read("README.md").decode("utf-8").replace("\r\n", "\n")
        require(readme.split("```csharp\n", 1)[1].split("```", 1)[0] ==
                (HERE / "samples/ResidentView.cs").read_text(), "Example differs from compiled source")
        assembly = bundle.read(binary)

    for name in ("Directory.Build.props", "NuGet.Config"):
        shutil.copy(HERE / name, consumer)
    for folder in ("tests", "samples"):
        shutil.copytree(HERE / folder, consumer / folder, ignore=shutil.ignore_patterns("bin", "obj"))
    run(["dotnet", "build", "tests", "-c", "Release", "-m:1", "-p:TestPackage=true",
         "--source", feed, "--no-incremental"], consumer)
    output = consumer / "tests/bin/Release/net10.0"
    require((output / (PACKAGE + ".dll")).read_bytes() == assembly, "Package assembly mismatch")
    print(f"PASS {PACKAGE} {VERSION} | isolated net10.0 package consumer, compiled sample, no dependencies")
    return output / "Conformance.dll", package


def round_trip(dll, temp, drop):
    # Only synthetic data. The client sends bytes, never session or channel inputs.
    path = temp / ("lost.db" if drop else "normal.db")
    authority.fixture(path)
    refs = ["C-0002", "C-0001", "C-0001"]
    binding = authority.Binding("s1", "d1")
    with subprocess.Popen(["dotnet", dll, "--pipe"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as proc:
        deadline = Timer(15, proc.kill)
        deadline.start()
        try:
            for i, reference in enumerate(refs):
                frame = bytes.fromhex(proc.stdout.readline())
                require(frame == f"CCS/0.1 CASE-STATUS/1 {reference}\n".encode("ascii"), "Wrong request")
                result = authority.release(path, binding, frame, lambda: 120)
                expected = b"STATUS IN_REVIEW\n" if i == 1 else authority.DENY
                require(result == expected, "Unexpected resource outcome")
                missing = drop and i == 1
                proc.stdin.write(("-" if missing else result.hex()) + "\n")
                proc.stdin.flush()
                label = "InReview" if i == 1 and not missing else "Unavailable"
                require(proc.stdout.readline().rstrip("\r\n") == label, "Unexpected client result")
                with closing(authority.open_store(path)) as db:
                    row = db.execute("""SELECT remaining,(SELECT COUNT(*) FROM audit),
                                        (SELECT COUNT(*) FROM grants WHERE state='used')
                                        FROM principals WHERE agency='N' AND resident='R1'""").fetchone()
                    require(row == ((2, 0, 0) if i == 0 else (1, 1, 1)), "Accounting mismatch")
            proc.stdin.close()
            require(not proc.stdout.read() and proc.wait() == 0, "Unexpected additional request")
        finally:
            deadline.cancel()
            if proc.poll() is None:
                proc.kill()


def main():
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
                      DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1")
    with TemporaryDirectory() as work:
        temp = Path(work)
        os.environ["NUGET_PACKAGES"] = str(temp / "packages")
        dll, package = build(temp)
        print(run(["dotnet", dll], temp), end="")
        output = run([sys.executable, "-B", "verify.py", "--adapter", "dotnet", dll, "--adapter"], LAB)
        require(output.splitlines() == ["PASS additional local adapter against all 40 vectors"] +
                (LAB / "results.txt").read_text().splitlines(), "Shared suite transcript changed")
        print(output, end="")
        for missing in (False, True):
            round_trip(dll, temp, missing)
        print("PASS C# to Python authority | wrong owner refused, use committed once, replay refused")
        print("PASS lost committed reply | unavailable, no automatic retry, spent grant stayed spent")
        print("RESEARCH ONLY | no production binding or release approval")
        artifacts = HERE / "artifacts"
        artifacts.mkdir(exist_ok=True)
        shutil.copyfile(package, artifacts / package.name)


if __name__ == "__main__":
    main()
