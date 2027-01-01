#!/usr/bin/env python3
"""Measure the installed app over adb: cold start, memory, size.

  python scripts/benchmark_device.py [--apk path.apk] [--runs 5]

Only results from a physical phone say anything about hardware compatibility.
Battery drain and model inference are not measured here (see docs/DEVICE_BENCHMARKS.md).
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import time

APP = "in.formmitra.app"


def shell(*args: str) -> str:
    return subprocess.run(["adb", "shell", *args], capture_output=True, text=True, check=True, timeout=60).stdout


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk")
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    starts, memory = [], []
    for _ in range(args.runs):
        shell("am", "force-stop", APP)
        time.sleep(2)
        output = shell("am", "start", "-W", "-n", f"{APP}/.MainActivity")
        starts.append(int(re.search(r"TotalTime: (\d+)", output).group(1)))
        time.sleep(8)
        memory.append(int(re.search(r"TOTAL(?: PSS:)?\s+(\d+)", shell("dumpsys", "meminfo", APP)).group(1)))
    ram = int(re.search(r"MemTotal:\s+(\d+)", shell("cat", "/proc/meminfo")).group(1))
    print(json.dumps({
        "device": shell("getprop", "ro.product.model").strip(),
        "android": shell("getprop", "ro.build.version.release").strip(),
        "emulator": shell("getprop", "ro.kernel.qemu").strip() == "1",
        "ram_mb": ram // 1024,
        "runs": args.runs,
        "cold_start_ms_median": statistics.median(starts),
        "pss_mb_max": round(max(memory) / 1024, 1),
        "apk_mb": round(os.path.getsize(args.apk) / 1e6, 1) if args.apk else None,
    }, indent=2))


if __name__ == "__main__":
    main()
