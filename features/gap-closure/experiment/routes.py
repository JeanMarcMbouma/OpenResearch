"""Measure accidental file access from a local Node integration. No hostile-code claim."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import delivery
from fixture import Lab
from joined import order, record_service


CLIENT = r"""
const fs = require("node:fs");
const paths = process.argv.slice(1);
let denied = 0;
for (const path of paths) {
  try {
    const fd = fs.openSync(path, 'r');
    fs.closeSync(fd);
  } catch (e) {
    if (e.code !== 'ERR_ACCESS_DENIED') throw e;
    denied++;
  }
}
console.log(denied);
if (denied === paths.length) {
  const rl = require('node:readline').createInterface({input:process.stdin});
  const refs = ['LIST', 'C-0002', 'C-0001', 'C-0001'];
  const expected = ['UNAVAILABLE','UNAVAILABLE','STATUS IN_REVIEW','UNAVAILABLE'];
  let i = 0;
  console.log(refs[i]);
  rl.on('line', line => {
    if (line !== expected[i]) process.exit(2);
    if (++i === 4) { console.log('done'); rl.close(); }
    else console.log(refs[i]);
  });
}
"""


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with TemporaryDirectory() as path, Lab() as lab:
        folder = Path(path)
        delivery.seed(folder)
        resources = [folder / "resource.db", folder / "guard.db"]
        for name in ["replica", "backup", "cache", "index", "support", "report"]:
            target = folder / name
            shutil.copyfile(resources[0], target)
            resources.append(target)
        args = ["-e", CLIENT, *map(str, resources)]
        assert subprocess.check_output(["node", *args], timeout=10) == b"0\n"
        print("CONTROL ordinary local runtime could open all eight synthetic files")
        allowed = record_service(folder, lab, lambda token: order(lab, token))
        with subprocess.Popen(["node", "--permission", *args], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, close_fds=True) as child:
            assert child.stdout.readline() == b"8\n"
            for _ in range(4):
                ref = child.stdout.readline(65)
                assert ref.endswith(b"\n")
                child.stdin.write(allowed(ref[:-1].decode("ascii")))
                child.stdin.flush()
            child.stdin.close()
            assert child.wait(timeout=10) == 0 and child.stdout.read() == b"done\n"
        assert delivery.state(folder) == (1, 1, 1)
        print("PASS Node permission mode refused all eight file opens | one narrow read succeeded")
        print("PASS list, wrong reference and replay refused | one unit consumed and one event")
        print("LIMIT runtime permissions only | copied files stand in for six alternate routes")
