"""Wait for the local API and verify the actual KV capacity before use."""

import argparse
import json
import re
import time
import urllib.request

URL = "http://127.0.0.1:8105"
CONTEXT = 204800


def check(engine):
    with urllib.request.urlopen(URL + "/v1/models", timeout=2) as res:
        models = {m["id"]: m for m in json.load(res)["data"]}
    if engine == "tempest":
        return "glimmer-unbound" in models
    for name in ("coder393", "coder393-lora"):
        if models.get(name, {}).get("state") != "resident":
            return False
    with urllib.request.urlopen(URL + "/metrics", timeout=2) as res:
        metrics = res.read().decode()
    match = re.search(
        r'^radiance:kv_cache_max_tokens\{[^}]*model_name="coder393"[^}]*\}\s+(\d+)',
        metrics,
        re.MULTILINE,
    )
    if not match:
        return False
    capacity = min(int(match[1]), int(models["coder393"]["max_model_len"]))
    if capacity < CONTEXT:
        raise SystemExit(f"Caché insuficiente para {CONTEXT} tokens. Caben {capacity}.")
    print(f"Contexto efectivo de Radiance: {capacity} tokens")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["radiance", "tempest"])
    args = parser.parse_args()
    deadline = time.monotonic() + 120
    while True:
        try:
            if check(args.engine):
                break
        except (OSError, ValueError):
            pass
        if time.monotonic() > deadline:
            raise SystemExit("La API local no está lista")
        time.sleep(1)
