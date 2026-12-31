"""Supervised loopback server for one experiment at a time."""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

MIB = 1024**2
GPU = Path("/sys/bus/pci/devices") / os.getenv("GLIMMER_GPU", "0000:03:00.0")
ROOT = Path(os.getenv("GLIMMER_ROOT", "lab")).resolve()
BASE = Path(__file__).resolve().parent
UNBOUND = "Muse-Glimmer-1.5-30B-Unbound-STQ-3.00bpw-Attn3.50.basalt"


def stats():
    available = (
        int(
            next(
                line.split()[1]
                for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:")
            )
        )
        // 1024
    )
    total, used = (
        (int((GPU / f"mem_info_vram_{name}").read_text()) // MIB)
        for name in ("total", "used")
    )
    hotspot = int(next(GPU.glob("hwmon/hwmon*/temp2_input")).read_text()) // 1000
    return available, total - used, hotspot


def launch(engine):
    env = os.environ.copy()
    env.update(
        ROCR_VISIBLE_DEVICES="GPU-" + (GPU / "unique_id").read_text().strip(),
        HIP_VISIBLE_DEVICES="0",
        LD_LIBRARY_PATH="/opt/rocm/lib:" + env.get("LD_LIBRARY_PATH", ""),
    )
    if engine == "radiance":
        env.update(
            RADIANCE_HOME=str(ROOT / "build/radiance_home"),
            RADIANCE_GLIMMER_SELECTOR_GTT="1",
            GLIMMER_RAD_TREE="1",
            GLIMMER_RAD_CHAIN="1",
        )
        cmd = [ROOT / "build/bin/radiance", "--config", BASE / "radiance.yaml"]
    else:
        env["BASALT_KV_LAZY_VMM"] = "0"
        model = Path(os.getenv("UNBOUND_FILE", ROOT / "models" / UNBOUND)).resolve()
        cmd = [
            ROOT / "tempest/bin/tempest",
            "serve",
            "--python",
            sys.executable,
            "--model",
            model,
            "--alias",
            "glimmer-unbound",
            "--host",
            "127.0.0.1",
            "--port",
            "8105",
            "--kv",
            "nvfp4",
            "--max-context",
            "204800",
            "--spec",
            "16",
            "--max-running",
            "1",
            "--prompt-cache",
            "3",
            "--vram-reserve-mib",
            "1024",
            "--ram-reserve-mib",
            "10240",
        ]
    return subprocess.Popen(cmd, cwd=ROOT, env=env)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["radiance", "tempest"])
    args = parser.parse_args()
    services = [
        "qwen4-unbound14",
        "phone-exec",
        "phone-exec-vision",
        "qwen4-radiance",
        "qwen4-exl3",
        "qwen4",
        "qwen4-100k",
        "qwen38",
        "anima-llm",
        "inkling",
    ]
    if (
        subprocess.run(
            ["systemctl", "--user", "is-active", "--quiet", *services], check=False
        ).returncode
        == 0
    ):
        sys.exit("Otro servicio de inferencia está activo")
    ram, vram, temp = stats()
    if ram < 14336 or vram < 14500 or temp >= 90:
        sys.exit(
            f"Margen de arranque insuficiente: RAM {ram}, VRAM {vram}, hotspot {temp}"
        )
    process = launch(args.engine)
    try:
        while process.poll() is None:
            ram, vram, temp = stats()
            print(f"mem {time.time():.1f} {ram} {vram} {temp}", flush=True)
            if ram < 10240 or vram < 640 or temp >= 99:
                sys.exit("Parada preventiva por memoria o temperatura")
            time.sleep(0.5)
        sys.exit(process.returncode)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()
