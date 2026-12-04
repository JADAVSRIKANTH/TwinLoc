"""
Controlled comparison: original vs anchor-informed Hybrid MFO-GA.

Run from the backend directory:
    python -m experiments.compare_hybrid_initialization

The script does not modify production files. It generates one fixed WSN,
then evaluates both algorithm versions on deep copies of that same network.
"""

import copy
import csv
import importlib.util
import random
import statistics
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

# Run from backend/ so these project imports resolve.
from algorithms.metaheuristic.hybrid_mfo_ga import HybridMFOGA as UpdatedHybridMFOGA
from analytics.evaluator import evaluate_localization
from simulation.generator import generate_random_network


NETWORK_CONFIG = {
    "network_width": 100,
    "network_height": 100,
    "sensor_nodes": 100,
    "anchor_nodes": 20,
    "communication_range": 25,
    "seed": 12345,
    "max_iterations": 100,
    "population_size": 30,
}
RUN_SEEDS = [101, 202, 303, 404, 505]
BACKUP_FILENAME = "hybrid_mfo_ga - BACKUP-2.py"


def load_original_class(backend_dir: Path):
    algorithms_dir = backend_dir / "algorithms"
    matches = list(algorithms_dir.rglob(BACKUP_FILENAME))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected exactly one '{BACKUP_FILENAME}' under "
            f"'{algorithms_dir}', found {len(matches)}. "
            "Keep the original backup in the algorithms folder."
        )

    backup_path = matches[0]
    spec = importlib.util.spec_from_file_location(
        "hybrid_mfo_ga_original_experiment", backup_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load original algorithm from {backup_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.HybridMFOGA, backup_path


def build_request():
    return SimpleNamespace(**NETWORK_CONFIG)


def run_one(algorithm_class, network, run_seed, version_name):
    # Reset both RNGs before each version/run for reproducible paired trials.
    random.seed(run_seed)
    np.random.seed(run_seed)

    sensors = copy.deepcopy(network["sensor_nodes"])
    anchors = copy.deepcopy(network["anchor_nodes"])
    measured = copy.deepcopy(network["measured_distances"])

    algorithm = algorithm_class(
        sensor_nodes=sensors,
        anchor_nodes=anchors,
        communication_range=NETWORK_CONFIG["communication_range"],
        network_width=NETWORK_CONFIG["network_width"],
        network_height=NETWORK_CONFIG["network_height"],
        measured_distances=measured,
        max_iterations=NETWORK_CONFIG["max_iterations"],
        population_size=NETWORK_CONFIG["population_size"],
    )

    started = time.perf_counter()
    result = algorithm.run()
    elapsed = time.perf_counter() - started

    true_positions = {
        node["id"]: {"x": node["x"], "y": node["y"]}
        for node in network["sensor_nodes"]
    }
    metrics = evaluate_localization(
        true_positions=true_positions,
        estimated_positions=result["best_position"],
        communication_range=NETWORK_CONFIG["communication_range"],
        measured_distances=network["measured_distances"],
        anchor_nodes=network["anchor_nodes"],
    )

    row = {
        "version": version_name,
        "run_seed": run_seed,
        "execution_time": round(elapsed, 4),
        "best_fitness": round(float(result["best_fitness"]), 6),
        **metrics,
    }
    if version_name == "anchor_informed":
        row["anchor_informed_initialization_nodes"] = result.get(
            "anchor_informed_initialization_nodes"
        )
    else:
        row["anchor_informed_initialization_nodes"] = ""
    return row


def mean_for(rows, key):
    values = [float(row[key]) for row in rows]
    return statistics.mean(values) if values else 0.0


def main():
    backend_dir = Path.cwd()
    if not (backend_dir / "algorithms").is_dir():
        raise SystemExit(
            "Run this script from your backend directory "
            "(the directory containing algorithms/ and analytics/)."
        )

    OriginalHybridMFOGA, backup_path = load_original_class(backend_dir)

    # Generate exactly one network and reuse it for all ten algorithm runs.
    network = generate_random_network(build_request())

    all_rows = []
    for run_seed in RUN_SEEDS:
        print(f"\nPaired run seed: {run_seed}")

        original = run_one(
            OriginalHybridMFOGA, network, run_seed, "original"
        )
        updated = run_one(
            UpdatedHybridMFOGA, network, run_seed, "anchor_informed"
        )
        all_rows.extend([original, updated])

        print(
            f"  Original: RMSE={original['rmse']}, "
            f"MLE={original['mean_localization_error']}, "
            f"Success={original['localization_success_rate']}%"
        )
        print(
            f"  Updated:  RMSE={updated['rmse']}, "
            f"MLE={updated['mean_localization_error']}, "
            f"Success={updated['localization_success_rate']}%"
        )

    output_dir = backend_dir / "experiments" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "hybrid_initialization_comparison.csv"

    fieldnames = list(all_rows[0].keys())
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print("\n========== FIVE-RUN MEAN RESULTS ==========")
    metric_keys = [
        "rmse",
        "mean_localization_error",
        "normalized_localization_error",
        "localization_success_rate",
        "localization_coverage_rate",
        "anchor_supported_coverage_rate",
        "execution_time",
        "best_fitness",
    ]

    for version in ("original", "anchor_informed"):
        subset = [row for row in all_rows if row["version"] == version]
        print(f"\n{version.upper()}")
        for key in metric_keys:
            print(f"  {key}: {mean_for(subset, key):.4f}")

    print("\nComparison setup:")
    print(f"  Fixed WSN seed: {NETWORK_CONFIG['seed']}")
    print(f"  Paired optimization seeds: {RUN_SEEDS}")
    print(f"  Original backup: {backup_path}")
    print(f"  CSV results: {csv_path}")
    print("\nNote: paired seeds improve reproducibility, but the two initializers")
    print("consume random numbers differently. Five runs are an initial")
    print("controlled comparison, not conclusive statistical proof.")


if __name__ == "__main__":
    main()
