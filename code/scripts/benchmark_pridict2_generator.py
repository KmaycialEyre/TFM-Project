"""Benchmark deterministic model-free generation for 1/10/100 requests."""

from __future__ import annotations

import argparse
import json
import platform
import resource
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

from tfm_pe.generation.pridict2 import EditRequest, GenerationConfig, generate_batch

SMOKE_SEQUENCE = (
    "GCCTGGAGGTGTCTGGGTCCCTCCCCCACCCGACTACTTCACTCTCTGTCCTCTCTGCCCAGGAGCCCAGGAT"
    "GTGCGAGTTCAAGTGGCTACGGCCGA(G/C)GTGCGAGGCCAGCTCGGGGGCACCGTGGAGCTGCCGTGCCACC"
    "TGCTGCCACCTGTTCCTGGACTGTACATCTCCCTGGTGACCTGGCAGCGCCCAGATGCACCTGCGAACCACCAG"
    "AATGTGGCCGC"
)


def benchmark(size: int) -> dict:
    requests = [EditRequest(f"benchmark_{index:03d}", SMOKE_SEQUENCE) for index in range(size)]
    tracemalloc.start()
    start = time.perf_counter()
    result = generate_batch(requests, GenerationConfig())
    elapsed = time.perf_counter() - start
    _current, peak_python = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform != "darwin":
        peak_rss *= 1024
    return {
        "requests": size,
        "candidate_rows": len(result.candidates),
        "unique_feature_rows": len(result.features),
        "errors": len(result.errors),
        "wall_seconds": round(elapsed, 6),
        "python_peak_bytes": peak_python,
        "process_peak_rss_bytes": peak_rss,
    }


def benchmark_isolated(size: int) -> dict:
    completed = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--worker-size", str(size)],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="1,10,100")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker-size", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker_size is not None:
        print(json.dumps(benchmark(args.worker_size)))
        return
    sizes = [int(value) for value in args.sizes.split(",")]
    report = {
        "benchmark_version": 2,
        "benchmark": "model_free_pridict2_generator",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "method": "one fresh subprocess per size with tracemalloc and getrusage",
        "results": [benchmark_isolated(size) for size in sizes],
    }
    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
