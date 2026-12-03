#!/usr/bin/env python3
"""My speed meter: runs networkQuality once, pulls out the download figure itself (no retyping),
appends it to wifi-results.csv with a label and a timestamp, and prints the number large.

usage: wifi_meter.py LABEL [--runs N]     (N runs, each logged; the median is printed)
"""
import argparse, csv, datetime, re, statistics, subprocess, sys
from pathlib import Path

CSV = Path(__file__).resolve().parent.parent / "wifi-results.csv"

def one_run():
    out = subprocess.run(["networkQuality"], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        sys.exit(f"networkQuality exited {out.returncode}; nothing logged.\n{out.stderr}")
    m = re.search(r"Downlink capacity:\s*([\d.]+)\s*Mbps", out.stdout)
    if not m:
        sys.exit("Couldn't find a download figure in networkQuality's output; nothing logged.")
    return float(m.group(1))

def log(label, mbps):
    new = not CSV.exists()
    with CSV.open("a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["time", "label", "download_mbps"])
        w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), label, f"{mbps:.1f}"])

def banner(text):
    bar = "=" * (len(text) + 8)
    print(f"\n{bar}\n=   {text}   =\n{bar}\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("label"); ap.add_argument("--runs", type=int, default=1)
    a = ap.parse_args()
    got = []
    for i in range(a.runs):
        v = one_run(); log(a.label, v); got.append(v)
        print(f"run {i + 1}/{a.runs}: {v:.1f} Mbps")
    banner(f"{a.label}: {statistics.median(got):.1f} Mbps" + (f" (median of {len(got)})" if len(got) > 1 else ""))
