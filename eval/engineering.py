"""One-shot coding comparison using the upstream deep-eng-v2 graders."""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

root = Path(os.environ.get("GLIMMER_ROOT", "lab")).resolve()
suite = root / "recipe/deep-eng-v2"
sys.path.insert(0, str(suite))
from deep_eng_v2 import ALL_TASKS
from deep_eng_v2.models import write_files
from deep_eng_v2_bench import (
    build_oneshot_prompt,
    extract_tagged_files,
)


def grade(task, workspace):
    # The generated files are read-only inputs. Only the grader's temporary
    # filesystem and the Go build cache are writable inside the namespace.
    script = """
import json,sys
from pathlib import Path
from deep_eng_v2 import ALL_TASKS,grade_task
task = next(t for t in ALL_TASKS if t.id == sys.argv[1])
result = grade_task(task, Path('/work'))
print(json.dumps(dict(score=result.score, maximum=result.max_score, error=result.error,
    checks={c.name:c.passed for c in result.checks})))
"""
    cmd = [
        "bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/bin",
        "/bin",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib",
        "/lib64",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--ro-bind",
        str(suite),
        "/suite",
        "--ro-bind",
        str(workspace),
        "/work",
        "--setenv",
        "PATH",
        "/usr/bin",
        "--setenv",
        "HOME",
        "/tmp",
        "--setenv",
        "GOMAXPROCS",
        "4",
        "--setenv",
        "GOCACHE",
        "/tmp/cache",
        "--chdir",
        "/suite",
        "/usr/bin/python",
        "-B",
        "-c",
        script,
        task.id,
    ]
    completed = subprocess.run(
        cmd, check=True, timeout=180, capture_output=True, text=True
    )
    return json.loads(completed.stdout)


def main():
    model, task_id = sys.argv[1:3]
    task = next(t for t in ALL_TASKS if t.id == task_id)
    effort = "medium"
    payload = dict(
        model=model,
        messages=build_oneshot_prompt(task),
        temperature=0,
        max_tokens=8192,
        reasoning_effort=effort,
        chat_template_kwargs=dict(reasoning_effort=effort),
        stream=False,
    )
    req = urllib.request.Request(
        "http://127.0.0.1:8105/v1/chat/completions",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
    )
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=600) as response:
        answer = json.load(response)
    seconds = round(time.monotonic() - start, 2)
    choice = answer["choices"][0]
    files = extract_tagged_files(
        choice["message"].get("content") or "", set(task.files)
    )
    with tempfile.TemporaryDirectory() as work:
        write_files(Path(work), {**task.starter_files(), **files})
        result = grade(task, work)
    result.update(
        model=model,
        effort=effort,
        task=task_id,
        seconds=seconds,
        files=len(files),
        tokens=answer["usage"].get("completion_tokens"),
        finish=choice["finish_reason"],
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
