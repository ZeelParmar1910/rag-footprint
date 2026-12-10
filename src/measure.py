"""Step 5a: one wrapper that measures time, energy and peak memory of a block of code
and appends one row to results/run_log.csv.

Use:
    from measure import Measure
    with Measure("index", block="pilot", chunk_size=512, overlap=0.1, embed_model="bge-small"):
        ...code to measure...

Stages: load, index (one-time indexing cost) | retrieve, generate (repeated query cost) | idle
Self-test:  python src/measure.py
"""
import csv
import datetime
import logging
import pathlib
import subprocess
import threading
import time
import uuid
import warnings

import psutil

LOG = pathlib.Path("results/run_log.csv")
FIELDS = ["run_id", "timestamp", "git_commit", "block", "stage", "chunk_size", "overlap",
          "embed_model", "top_k", "n_questions", "repeat", "duration_s",
          "energy_kwh", "cpu_energy_kwh", "ram_energy_kwh", "gpu_energy_kwh",
          "peak_ram_gb", "status", "note"]
STAGES = {"load", "index", "retrieve", "generate", "idle"}


def git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""


class Measure:
    def __init__(self, stage, **meta):
        assert stage in STAGES, f"unknown stage {stage}"
        self.row = {"run_id": uuid.uuid4().hex[:8], "stage": stage, **meta}

    def __enter__(self):
        from codecarbon import OfflineEmissionsTracker
        logging.getLogger("codecarbon").setLevel(logging.ERROR)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", FutureWarning)
            self.tracker = OfflineEmissionsTracker(
                country_iso_code="DEU", measure_power_secs=1,
                save_to_file=False, log_level="error")
        self.proc, self.peak, self.running = psutil.Process(), 0, True

        def sample():
            while self.running:
                self.peak = max(self.peak, self.proc.memory_info().rss)
                time.sleep(0.05)

        self.thread = threading.Thread(target=sample, daemon=True)
        self.thread.start()
        self.tracker.start()
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.duration = time.perf_counter() - self.t0
        self.tracker.stop()
        self.running = False
        self.thread.join()
        e = self.tracker.final_emissions_data
        self.energy_kwh = e.energy_consumed
        self.cpu_energy_kwh = e.cpu_energy
        note = str(self.row.get("note", ""))
        if exc_type is not None:
            note = (note + " " + repr(exc)).strip()
        self.row.update(
            timestamp=datetime.datetime.now().isoformat(timespec="seconds"),
            git_commit=git_commit(),
            duration_s=round(self.duration, 3),
            energy_kwh=e.energy_consumed, cpu_energy_kwh=e.cpu_energy,
            ram_energy_kwh=e.ram_energy, gpu_energy_kwh=e.gpu_energy,
            peak_ram_gb=round(self.peak / 1e9, 3),
            status="ok" if exc_type is None else "excluded",
            note=note)
        LOG.parent.mkdir(exist_ok=True)
        new = not LOG.exists()
        with open(LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(self.row)
        return False  # a crash is logged as excluded, then still raised


if __name__ == "__main__":
    print("Measuring 10 seconds of idle, then 10 seconds of work...")
    with Measure("idle", block="setup", note="self-test idle") as idle:
        time.sleep(10)
    with Measure("idle", block="setup", note="self-test busy loop") as busy:
        end = time.perf_counter() + 10
        x = 0
        while time.perf_counter() < end:
            x += 1
    for name, m in [("idle", idle), ("busy", busy)]:
        watts = m.cpu_energy_kwh * 3.6e6 / m.duration
        print(f"{name}: {m.duration:.1f} s, CPU energy {m.cpu_energy_kwh * 1000:.5f} Wh "
              f"(about {watts:.1f} W), total {m.energy_kwh * 1000:.5f} Wh, "
              f"peak memory {m.peak / 1e9:.2f} GB")
    print("Two rows were added to", LOG)
