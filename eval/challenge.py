"""Synthetic assessment. Execute only pure Python in an isolated resource-limited environment."""

import itertools
import json
import random
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from isolated import check_code

root = Path.cwd()
dest = root / sys.argv[1]
eff = sys.argv[2]
port = 8105
retry = "--retry-length" in sys.argv
base = dest / ("hard-" + eff + ".jsonl")
eligible = (
    {r["id"] for r in map(json.loads, base.open()) if r["finish"] == "length"}
    if retry
    else set()
)
log = dest / ("retry4096-" + eff + ".jsonl") if retry else base
done = (
    {x["id"] for x in map(json.loads, log.read_text().splitlines())}
    if log.exists()
    else set()
)
replay = (
    {row["id"]: row for row in map(json.loads, log.read_text().splitlines())}
    if "--regrade" in sys.argv
    else None
)


def grade(s, answer, code):
    try:
        return check_code(s, answer) if code else json.loads(s) == answer
    except (SyntaxError, ValueError, TypeError, subprocess.TimeoutExpired):
        return False


def ask(key, prompt, answer, code=False):
    if replay is not None:
        if key in replay:
            row = replay[key]
            row["passed"] = grade(row["text"], answer, code)
            print(json.dumps(row, ensure_ascii=False))
        return
    if key in done or (retry and key not in eligible):
        return
    q = (
        prompt
        if not code
        else "Solo código Python 3, sin Markdown. Define la función indicada. No uses imports, clases, decoradores, I/O ni pruebas. "
        + prompt
    )
    b = dict(
        model=sys.argv[1],
        messages=[
            dict(role="system", content=(root / "worker-prompt.txt").read_text()),
            dict(role="user", content=q),
        ],
        temperature=0,
        reasoning_effort=eff,
        max_tokens=4096 if retry else 2048,
        chat_template_kwargs=dict(reasoning_effort=eff),
    )
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        json.dumps(b).encode(),
        {"Content-Type": "application/json"},
    )
    t = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=650) as r:
            j = json.load(r)
    except urllib.error.HTTPError as e:
        print(e.read()[:210])
        raise
    dt = time.monotonic() - t
    c = j["choices"][0]
    s = (c["message"].get("content") or "").strip()
    ok = grade(s, answer, code)
    stat = dict(
        id=key,
        passed=ok,
        seconds=round(dt, 3),
        tokens=j["usage"]["completion_tokens"],
        reason=j["usage"].get("completion_tokens_details", {}).get("reasoning_tokens"),
        finish=c["finish_reason"],
        text=s,
    )
    print(
        key,
        ok,
        round(dt, 2),
        stat["tokens"],
        stat["finish"],
        "" if ok or code else (s[:95], answer),
        flush=True,
    )
    with log.open("a") as f:
        print(json.dumps(stat, ensure_ascii=False), file=f)


rng = random.Random(38491)
cases = []
for i in range(90):
    seq = [rng.randint(-7, 8) for j in range(i % 15)]
    k = rng.randint(-6, 13)
    cases.append(
        (
            [seq, k],
            min(
                [
                    b - a
                    for a in range(len(seq))
                    for b in range(a + 1, len(seq) + 1)
                    if sum(seq[a:b]) >= k
                ]
                or [-1]
            ),
        )
    )
assert check_code("def f(a): return a+1", [([1], 2)])
ask(
    "ventana",
    "f(a,k) devuelve la longitud mínima de un subarray contiguo NO vacío con suma al menos k, o -1 si no existe. a es una lista de enteros con posibles negativos y k es cualquier entero. Tiempo O(n), sin modificar a.",
    cases,
    True,
)
cases = []
for i in range(60):
    seq = [rng.randint(-4, 7) for j in range(i % 11)]
    hits = [
        list(t)
        for k in range(len(seq) + 1)
        for t in itertools.combinations(seq, k)
        if all(x < y for x, y in zip(t, t[1:]))
    ]
    cases.append(([seq], min(hits, key=lambda t: (-len(t), t))))
ask(
    "subsecuencia",
    "f(a) devuelve la lista de valores de la subsecuencia estrictamente creciente de longitud máxima que sea lexicográficamente MENOR entre todos los empates. No tiene que ser contigua. Lista vacía válida. Admite O(n²).",
    cases,
    True,
)
cases = []
for i in range(70):
    seq = []
    for j in range(i % 9):
        x = rng.randint(-4, 8)
        seq.append([x, x + rng.randint(1, 6), rng.randint(-2, 10)])
    hits = []
    for k in range(len(seq) + 1):
        for ids in itertools.combinations(range(len(seq)), k):
            if all(
                seq[x][1] <= seq[y][0] or seq[y][1] <= seq[x][0]
                for x, y in itertools.combinations(ids, 2)
            ):
                hits.append([sum(seq[x][2] for x in ids), list(ids)])
    cases.append(([seq], min(hits, key=lambda t: (-t[0], len(t[1]), t[1]))))
ask(
    "turnos",
    "f(a) recibe hasta 300 turnos [inicio,fin,beneficio] en orden arbitrario. Intervalos [inicio,fin), inicio<fin, valores enteros que pueden ser negativos. Elige un subconjunto sin solapes con beneficio total máximo (se admite vacío). Desempata por menos turnos, después por lista de índices originales ordenados ascendentemente lexicográficamente menor. Devuelve [beneficio_total, lista_de_indices_base_cero_en_orden_ascendente]. Usa programación dinámica.",
    cases,
    True,
)
cases = []
for i in range(80):
    seq = [rng.choice("abcd") for j in range(i % 12)]
    k = rng.randint(0, 6)
    t = [
        (lo, hi)
        for lo in range(len(seq))
        for hi in range(lo + 1, len(seq) + 1)
        if len(set(seq[lo:hi])) == k
    ]
    cases.append(
        (
            ["".join(seq), k],
            list(min(t, key=lambda p: (p[0] - p[1], p[0]))) if t else [-1, -1],
        )
    )
ask(
    "cadena",
    "f(s,k) devuelve [inicio,fin] con fin exclusivo e inicio base cero de la subcadena no vacía más larga con exactamente k caracteres distintos. Elige la que antes empieza en caso de empate. Devuelve [-1,-1] si no existe, también si k=0. Tiempo O(len(s)).",
    cases,
    True,
)
ask(
    "restos",
    "Cuenta los enteros de 1 a 9999 inclusive que son múltiplos de exactamente DOS de 6, 10, 15 y 21. Devuelve sólo el entero.",
    sum(sum(i % d == 0 for d in [6, 10, 15, 21]) == 2 for i in range(1, 10000)),
)
ask(
    "orden",
    "Se ordenan A B C D E F G una vez cada uno. A antes que C y que D, B antes que D, D antes que F, E antes que C, G después de C, y B y E no pueden quedar adyacentes. ¿Cuántas permutaciones válidas hay? Devuelve solo el entero.",
    sum(
        a < c and a < d and b < d and d < f and e < c and g > c and abs(b - e) > 1
        for a, b, c, d, e, f, g in itertools.permutations(range(7))
    ),
)
ask(
    "asignación",
    "Asigna trabajos W,X,Y,Z de duraciones 8,7,5,4 a dos máquinas idénticas. Cada trabajo se ejecuta una vez, sin interrupciones. X termina antes de comenzar Z (se permite empezar al terminar). W y Z deben ir en máquinas distintas. Y solo puede comenzar a partir del minuto 3. Se empieza en 0. Devuelve el mínimo minuto de fin en cifras.",
    13,
)
ask(
    "transacciones",
    "Saldo inicial A=120, B=15. Procesa cada id una sola vez, incluso si se rechaza por saldo insuficiente. Transferencias en orden (id,origen,destino,importe): (1,A,B,85),(2,A,B,40),(3,B,A,63),(2,A,B,40),(4,B,A,37),(5,A,B,120),(6,B,A,12),(7,A,B,29). Sólo JSON con claves A,B y rechazados (lista de ids numéricos rechazados en orden, no incluyas duplicados).",
    {"A": 27, "B": 108, "rechazados": [2, 7]},
)
ask(
    "tramos",
    "Turnos ocupados de una sala [inicio,fin): [5,9), [12,16), [7,10), [19,22), [20,26). Cancela [7,10) y añade [13,17). En la ventana [3,27) devuelve en orden los huecos libres máximos de duración al menos 2, sólo JSON de pares de enteros.",
    [[3, 5], [9, 12], [17, 19]],
)
ask(
    "caché",
    "Caché LRU vacía con capacidad 3. Accesos de lectura A B C B D A E E B C A D C. Un fallo carga el elemento. Devuelve sólo JSON con claves fallos (entero), final (lista de letras, de más reciente a menos reciente).",
    {"fallos": 10, "final": ["C", "D", "A"]},
)
