"""Run every test, several at a time: python3 -m tests"""
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

WORKERS = 6


def names(suite):
    for test in suite:
        yield from names(test) if isinstance(test, unittest.TestSuite) else [test.id()]


def run(name):
    return name, subprocess.run([sys.executable, "-m", "unittest", name], capture_output=True, text=True)


jobs = list(names(unittest.defaultTestLoader.discover("tests", top_level_dir=".")))
with ThreadPoolExecutor(WORKERS) as pool:
    results = list(pool.map(run, jobs))
failed = [(n, r.stderr) for n, r in results if r.returncode]
skipped = [n for n, r in results if "skipped=" in r.stderr]
for name, error in failed:
    print(name, error, sep="\n")
print(f"{len(jobs)} tests, {len(failed)} failed, {len(skipped)} skipped {skipped or ''}")
sys.exit(bool(failed or not jobs))
