"""Repeat the tables in PRD section 12 with the real test. For developers, not part of the package.

    python tools/simulate.py [REPORTS]

Every number is made up: bell-shaped variation on a log scale, with spreads of 0.7 and 1.1.
"""

from __future__ import annotations

import random
import sys
from concurrent.futures import ProcessPoolExecutor
from math import exp, log
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from socialdebrief.core import stats  # noqa: E402

SHUFFLES = 1_000  # fewer than the product's 10,000, which only adds a little noise
SPREADS = (1.1, 0.7)


def one_report(job):
    """One made-up user. Returns each pattern's label, effect and range. Pattern 0 is the planted one."""
    seed, small, large, times, spread, tests, growth = job
    pick = random.Random(repr(job))
    count = small + large
    flags = []
    for _ in range(tests):
        flag = [True] * small + [False] * large
        pick.shuffle(flag)
        flags.append(flag)
    raw = [exp(pick.gauss(0, spread) + growth * i / count + (log(times) if flags[0][i] else 0))
           for i in range(count)]
    values = [v / t for v, t in zip(raw, stats.typical(raw), strict=True)]
    p = stats.adjust([stats.shuffle_test(values, f, f"{seed}:{k}", SHUFFLES) for k, f in enumerate(flags)])
    result = []
    for k, flag in enumerate(flags):
        a = [v for v, f in zip(values, flag, strict=True) if f]
        b = [v for v, f in zip(values, flag, strict=True) if not f]
        effect = stats.ratio(a, b)
        # Working out a range is slow, so skip it where it can't change the label.
        span = stats.ratio_range(a, b, f"{seed}:{k}", 300) if k == 0 or p[k] < stats.P_LIKELY else (None, None)
        result.append((stats.label(min(small, large), effect, p[k], *span), effect, span))
    return result


def main(reports: int) -> None:
    with ProcessPoolExecutor() as pool:
        def run(small, large, times, spread, tests=6, growth=0.0):
            jobs = [(i, small, large, times, spread, tests, growth) for i in range(reports)]
            return list(pool.map(one_report, jobs, chunksize=20))

        def share(rows, wanted):
            return sum(map(wanted, rows)) / len(rows)

        print("Chance of a false label when nothing is different (20 against 60 posts)")
        for tests in (6, 10):
            for growth in (0.0, 2.3):
                for spread in SPREADS:
                    rows = run(20, 60, 1, spread, tests, growth)
                    print(f"  {tests} patterns, spread {spread}, growth x{exp(growth):.0f}: "
                          f"Likely {share(rows, lambda r: any(x[0] == stats.LIKELY for x in r)):.1%}, any "
                          f"{share(rows, lambda r: any(x[0] in (stats.LIKELY, stats.WEAK) for x in r)):.1%}")
        print("\nChance of finding a real difference, six patterns (spread 1.1, then 0.7)")
        for small, large in ((15, 15), (15, 60), (30, 30), (30, 60), (60, 60)):
            for times in (2, 1.5):
                cells = []
                for spread in SPREADS:
                    rows = run(small, large, times, spread)
                    likely = [r[0][1] for r in rows if r[0][0] == stats.LIKELY]
                    cells.append(f"Likely {len(likely) / len(rows):.0%}, Likely or Weak "
                                 f"{share(rows, lambda r: r[0][0] in (stats.LIKELY, stats.WEAK)):.0%}, "
                                 f"range holds the truth {share(rows, lambda r: r[0][2][0] <= times <= r[0][2][1]):.0%}, "
                                 f"looks like {median(likely) if likely else 0:.1f}x when Likely")
                print(f"  {small} and {large}, {times}x: " + " | ".join(cells))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2_000)
