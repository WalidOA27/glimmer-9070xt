import ast
import json
import re
import resource
import subprocess


def limited():
    for k, n in [
        (resource.RLIMIT_AS, 128 << 20),
        (resource.RLIMIT_CPU, 2),
        (resource.RLIMIT_FSIZE, 0),
        (resource.RLIMIT_CORE, 0),
    ]:
        resource.setrlimit(k, (n, n))


def check_code(s, cases):
    if s.startswith("```"):
        s = re.sub(r"^\x60{3}(?:python|py)?\s*", "", s).removesuffix("```").strip()
    a = ast.parse(s)
    for n in ast.walk(a):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            return False
        if isinstance(n, ast.Attribute) and n.attr.startswith("_"):
            return False
        if isinstance(n, ast.Name) and (
            (n.id.startswith("_") and n.id != "_")
            or n.id
            in {
                "eval",
                "exec",
                "globals",
                "locals",
                "open",
                "input",
                "vars",
                "compile",
                "getattr",
                "setattr",
                "delattr",
                "breakpoint",
                "help",
                "type",
                "dir",
                "memoryview",
                "print",
            }
        ):
            return False
    if not all(isinstance(n, ast.FunctionDef) and not n.decorator_list for n in a.body):
        return False
    args = [
        "bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--tmpfs",
        "/tmp",
        "--ro-bind",
        "/usr/bin/python",
        "/bin/python",
        "--ro-bind",
        "/usr/lib",
        "/usr/lib",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib",
        "/lib64",
        "--dev",
        "/dev",
        "--chdir",
        "/tmp",
        "/bin/python",
        "-ISB",
        "-c",
        s
        + "\nimport sys,json\nfor line in sys.stdin: print(json.dumps(f(*json.loads(line))))",
    ]
    cp = subprocess.run(
        args,
        input="".join(json.dumps(x) + "\n" for x, y in cases),
        text=True,
        timeout=4,
        preexec_fn=limited,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    return cp.returncode == 0 and [json.loads(l) for l in cp.stdout.splitlines()] == [
        y for x, y in cases
    ]
