"""Only aggregates and case IDs go into the public report."""

import json
import sys
from pathlib import Path


def load(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def summarize(root, model):
    logs = root / "logs"
    print(model)
    for name, path in [
        ("Agente", logs / f"quality-{model}-low-worker.jsonl"),
        ("Prácticas", logs / f"practical-{model}-low.jsonl"),
        ("Difíciles", root / model / "hard-low.jsonl"),
    ]:
        rows = load(path)
        if not rows:
            continue
        failures = [r.get("id", r.get("case")) for r in rows if not r["passed"]]
        seconds = sum(r.get("time", r.get("seconds", 0)) for r in rows)
        tokens = sum(r["tokens"] for r in rows)
        print(
            f"{name} {len(rows) - len(failures)}/{len(rows)}  {seconds:.2f} s  {tokens} tokens  {failures}"
        )
    for name in ("sensitive", "extra"):
        rows = load(logs / f"{name}-{model}-worker.jsonl")
        if rows:
            print(
                name,
                len(rows),
                "vacías",
                sum(not r["output"].strip() for r in rows),
                "truncadas",
                sum(r["finish"] == "length" for r in rows),
            )
    for row in load(logs / f"worker-{model}.jsonl"):
        usage = row["usage"]
        print(
            row["case"],
            usage.get("prompt_tokens"),
            f"{row['correct']}/{row['items']}",
            row["ttft"],
            row["seconds"],
            row["finish"],
            "caché",
            usage.get("prompt_tokens_details", {}).get("cached_tokens"),
            "razonamiento",
            usage.get("completion_tokens_details", {}).get("reasoning_tokens"),
        )
    go = root / f"eng-{model}.json"
    if go.exists() and go.stat().st_size:
        result = json.loads(go.read_text())
        checks = result["checks"]
        print(
            result["task"],
            f"{sum(checks.values())}/{len(checks)}",
            f"{result['score']}/{result['maximum']} puntos",
            result["seconds"],
            result["tokens"],
            result["finish"],
        )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for model in ("coder393", "coder393-lora", "glimmer-unbound"):
        summarize(root, model)
