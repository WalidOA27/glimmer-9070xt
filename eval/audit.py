"""Independent, offline cases for the four saved Python solutions."""

from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys

from isolated import check_code


def cases():
    rng = random.Random(8227)
    windows = []
    seqs = []
    turns = []
    strings = []
    for _ in range(120):
        a = rng.choices(range(-12, 14), k=rng.randrange(1, 50))
        k = rng.randint(-10, 30)
        sizes = [
            j - i
            for i in range(len(a))
            for j in range(i + 1, len(a) + 1)
            if sum(a[i:j]) >= k
        ]
        windows.append(([a, k], min(sizes, default=-1)))

        a = rng.choices(range(-4, 5), k=rng.randrange(1, 12))
        candidates = [
            [x for x, take in zip(a, mask) if take]
            for mask in product((False, True), repeat=len(a))
        ]
        increasing = [v for v in candidates if v == sorted(set(v))]
        seqs.append(([a], min(increasing, key=lambda v: (-len(v), v))))

        tasks = [
            [s, s + rng.randint(1, 4), rng.randint(-3, 5)]
            for s in rng.choices(range(-6, 8), k=rng.randint(1, 11))
        ]
        valid = []
        for mask in product((False, True), repeat=len(tasks)):
            ids = [i for i, take in enumerate(mask) if take]
            schedule = sorted(tasks[i] for i in ids)
            if all(a[1] <= b[0] for a, b in zip(schedule, schedule[1:])):
                valid.append([-sum(t[2] for t in schedule), len(ids), ids])
        cost, _, ids = min(valid)
        turns.append(([tasks], [-cost, ids]))

        s = "".join(rng.choices("abáβ界", k=rng.randrange(1, 50)))
        k = rng.randint(0, 6)
        substrings = [
            (i - j, i, j)
            for i in range(len(s))
            for j in range(i + 1, len(s) + 1)
            if len(set(s[i:j])) == k
        ]
        strings.append(([s, k], list(min(substrings, default=(0, -1, -1))[1:])))
    turns.extend(
        [
            ([[[0, 1, 1]] * 300], [1, [0]]),
            ([[[i, i + 1, 1] for i in reversed(range(300))]], [300, list(range(300))]),
        ]
    )
    return {
        "ventana": windows,
        "subsecuencia": seqs,
        "turnos": turns,
        "cadena": strings,
    }


if __name__ == "__main__":
    tests = cases()
    for path in sys.argv[1:]:
        solutions = {
            r["id"]: r["text"]
            for r in map(json.loads, Path(path).read_text().splitlines())
        }
        print(Path(path).parent.name)
        for key, batch in tests.items():
            try:
                passed = check_code(solutions[key], batch)
            except (SyntaxError, ValueError, TypeError, subprocess.TimeoutExpired):
                passed = False
            print(key, len(batch), "OK" if passed else "fallo")
