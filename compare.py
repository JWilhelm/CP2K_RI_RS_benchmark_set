#!/usr/bin/env python3
"""Compares two versions of CP2K after run_benchmark.sh.

Usage: compare.py <reference run>[,<repetition>...] <new run>[,<repetition>...]
e.g.   compare.py results/master results/pull_request
       compare.py results/master,results/master_2 results/pull_request,results/pull_request_2

Prints one line per test: total time, node memory, verdict and every reason for it. A repetition may contain only some
of the tests. Of several repetitions the smallest time and memory count, but the results of every repetition are checked.
Tests of tests.txt that were not run are listed at the end. Exit code 1 if a test fails."""
import os
import re
import sys

# A slowdown counts only if it exceeds the relative AND the absolute limit.
TEST_WARNING, TEST_WARNING_SECONDS = 0.015, 0.5
TEST_FAILURE, TEST_FAILURE_SECONDS = 0.03, 1.0
ROUTINE_SHARE, ROUTINE_FAILURE, ROUTINE_SECONDS = 0.05, 0.05, 2.0  # routines above this share of the total time (self time)
SET_FAILURE, SET_SECONDS = 0.01, 2.0                               # sum of all tests
MEMORY_FAILURE, MEMORY_MB = 0.05, 2000.0
# largest allowed change of the results
LIMITS = {"energy": 1.0e-6,      # hartree per atom
          "band energy": 0.0015,  # eV, printed with three decimals: band edges and gaps of SCF, Hartree-Fock and GW
          "force": 1.0e-5,       # hartree/bohr
          "stress": 10.0,        # bar
          "cell": 0.001}         # angstrom, printed with three decimals
# results that a test must print, by the beginning of its name
REQUIRED = {"HSE06": ["energy"], "PBE0": ["energy"], "CAM-B3LYP": ["energy"], "wB97X-D": ["energy", "force"],
            "RPA": ["energy"], "RPA_forces": ["energy", "force"], "GW": ["energy", "band energy"], "evGW0": ["energy", "band energy"], "COHSEX": ["energy", "band energy"]}

NUMBER = r"(-?\d+\.\d+(?:E[-+]\d+)?)"


def read(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def read_run(folder):
    """total time, self times, node memory, algorithms and results of one calculation; None if it did not finish"""
    text = read(f"{folder}/run.out")
    rows = re.findall(r"^ (\S+) +\d+ +[\d.]+ +[\d.]+ +([\d.]+) +[\d.]+ +([\d.]+)$", text, flags=re.M)
    total = next((float(t) for name, _, t in rows if name == "CP2K"), None)
    if total is None or "PROGRAM ENDED" not in text or (read(f"{folder}/exit_code") or "0").strip() != "0":
        return None
    atoms = re.search(r"- Atoms: +(\d+)", text)
    energies = re.findall(r"^ (?:ENERGY\| Total FORCE_EVAL|RI-RS-RPA\| .*E).*? " + NUMBER + r"\s*$", text, flags=re.M)
    tensors = re.findall(r"STRESS\| Analytical stress tensor \[bar\]\n.*\n((?: STRESS\| +[xyz] .*\n){3})", text)
    numbers = lambda lines: [float(x) for x in re.findall(NUMBER, "\n".join(lines))]
    return {
        "time": total,
        "self": {name: float(s) for name, s, _ in rows},
        "memory": float(read(f"{folder}/node_memory_MB") or "nan"),
        "algorithm": re.findall(r"^ ((?:RI-RS d_lP computation|Total grid points used for RI-RS|AUTO_RI\| Number of automatic RI"
                                r"|d_lP analytic space-group operations|d_lP derivative space-group operations|d_lP analytic ranks per group"
                                r"|d_lP memory group size|d_lP independent integration groups|RI_RS\| HFX batches of grid columns)\S*.*?) +(\S+)$"
                                r"|^ (GW .*?): (.*(?:split over|one group of|k group).*)$", text, flags=re.M),
        "scf": re.findall(r"SCF run (NOT converged|converged in +\d+ steps)", text),
        "energy": [float(e) / int(atoms.group(1)) for e in energies] if atoms else [],
        "band energy": numbers(re.findall(r"^ .*(?:maximum|minimum|gap|HOMO|LUMO) \(eV\): +(\S+)$", text, flags=re.M)),
        "force": numbers(re.findall(r"^ FORCES\| +\d+ +(\S+ +\S+ +\S+)", text, flags=re.M)),
        "stress": numbers(tensors),
        "cell": numbers(re.findall(r"^ CELL\| Vector [abc] \[angstrom\]:(.*?)\|", text, flags=re.M)),
    }


def slower(new, old, relative, absolute):
    return new - old > max(relative * old, absolute)


def fastest(runs):
    """smallest time and memory of the repetitions; the remaining data are those of the fastest one"""
    return dict(min(runs, key=lambda r: r["time"]), memory=min(r["memory"] for r in runs))


def judge(test, old, new, new_runs):
    """lists of failures and warnings of one test"""
    fail, warn = [], []
    change = f"total time {100 * (new['time'] / old['time'] - 1):+.1f} %"
    if slower(new["time"], old["time"], TEST_FAILURE, TEST_FAILURE_SECONDS):
        fail.append(change)
    elif slower(new["time"], old["time"], TEST_WARNING, TEST_WARNING_SECONDS):
        warn.append(change)
    for name, t_new in sorted(new["self"].items()):
        t_old = old["self"].get(name)
        if t_new > ROUTINE_SHARE * old["time"] and slower(t_new, t_old or 0.0, ROUTINE_FAILURE, ROUTINE_SECONDS):
            if t_old is None:
                warn.append(f"{name} is new or renamed, {t_new:.1f} s")
            else:
                fail.append(f"{name} {t_old:.1f} -> {t_new:.1f} s")
    if slower(new["memory"], old["memory"], MEMORY_FAILURE, MEMORY_MB):
        fail.append(f"node memory {old['memory'] / 1000:.0f} -> {new['memory'] / 1000:.0f} GB")
    if new["memory"] != new["memory"] or old["memory"] != old["memory"]:
        warn.append("node memory not measured")
    required = max((name for name in REQUIRED if test.startswith(name)), key=len, default=None)
    for key, limit in LIMITS.items():
        if not old[key] and key in REQUIRED.get(required, []):
            fail.append(f"no {key} printed in the reference run")
        if any(len(run[key]) != len(old[key]) for run in new_runs):
            fail.append(f"other number of values printed: {key}")
        elif old[key]:
            deviation = max(abs(a - b) for run in new_runs for a, b in zip(old[key], run[key]))
            if not deviation <= limit:
                fail.append(f"{key} differs by {deviation:.1e}")
    if any(run["scf"] != old["scf"] for run in new_runs):
        lost = any(run["scf"].count("NOT converged") > old["scf"].count("NOT converged") for run in new_runs)
        (fail if lost else warn).append(f"SCF: {', '.join(old['scf'])} -> {', '.join(new['scf'])}")
    if old["algorithm"] != new["algorithm"]:
        changed = [f"{(n[0] or n[2]).strip(' :')}: {n[1] or n[3]}" for n in new["algorithm"] if n not in old["algorithm"]]
        warn.append("other algorithm (" + "; ".join(changed) + ")")
    return fail, warn


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    reference, new = (arg.split(",") for arg in sys.argv[1:3])
    tests = sorted({t for folder in reference + new for t in os.listdir(folder)})
    if not tests:
        sys.exit("no tests found")
    total_old = total_new = 0.0
    failed = []
    print(f"{'test':54s}{'reference':>10s}{'new':>10s}{'change':>9s}{'memory':>9s}  verdict")
    for test in tests:
        a, b = ([read_run(f"{f}/{test}") for f in version if os.path.isdir(f"{f}/{test}")] for version in (reference, new))
        missing = [n for n, runs in (("the reference run", a), ("the new run", b)) if not runs or None in runs]
        if missing:
            failed.append(test)
            print(f"{test:54s}  FAIL: missing or not finished in " + " and ".join(missing))
            continue
        old, best = fastest(a), fastest(b)
        total_old, total_new = total_old + old["time"], total_new + best["time"]
        fail, warn = judge(test, old, best, b)
        if fail:
            failed.append(test)
        verdict = "; ".join((["FAIL: " + ", ".join(fail)] if fail else []) + (["warning: " + ", ".join(warn)] if warn else [])) or "ok"
        print(f"{test:54s}{old['time']:8.1f} s{best['time']:8.1f} s{100 * (best['time'] / old['time'] - 1):+7.1f} %{best['memory'] / 1000:6.0f} GB  {verdict}")
    if total_old:
        print(f"{'sum':54s}{total_old:8.1f} s{total_new:8.1f} s{100 * (total_new / total_old - 1):+7.1f} %")
        if slower(total_new, total_old, SET_FAILURE, SET_SECONDS):
            failed.append("sum of all tests")
    print(f"{len(failed)} of {len(tests)} tests failed: {', '.join(failed)}" if failed else f"all {len(tests)} tests that were run passed")
    not_run = [t for t in read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests.txt")).split() if t not in tests]
    if not_run:
        print(f"INCOMPLETE SET: {len(not_run)} tests of tests.txt were not run: {', '.join(not_run)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
