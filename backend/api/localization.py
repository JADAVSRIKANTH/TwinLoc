from fastapi import APIRouter
import time

from algorithms.factory import AlgorithmFactory
from analytics.evaluator import evaluate_localization
from models.network import NetworkRequest
from simulation.generator import generate_random_network


router = APIRouter(
    prefix="/localization",
    tags=["Localization"]
)


# -------------------------------------------------
# COMMON ALGORITHM EXECUTION
# -------------------------------------------------

def execute_algorithm(
    request: NetworkRequest,
    algorithm_name: str,
    network=None,
):
    """
    Execute an algorithm without storing iteration snapshots.
    Preserves the existing localization API behavior.
    """
    if network is None:
        network = generate_random_network(request)

    sensor_nodes = network["sensor_nodes"]
    anchor_nodes = network["anchor_nodes"]

    true_positions = {
        node["id"]: {
            "x": node["x"],
            "y": node["y"],
        }
        for node in sensor_nodes
    }

    algorithm = AlgorithmFactory.create_algorithm(
        algorithm_name=algorithm_name,
        sensor_nodes=sensor_nodes,
        anchor_nodes=anchor_nodes,
        communication_range=request.communication_range,
        network_width=request.network_width,
        network_height=request.network_height,
        max_iterations=request.max_iterations,
        measured_distances=network["measured_distances"],
    )

    start_time = time.perf_counter()
    result = algorithm.run()
    execution_time = time.perf_counter() - start_time

    estimated_positions = result["best_position"]

    analytics = evaluate_localization(
        true_positions=true_positions,
        estimated_positions=estimated_positions,
        communication_range=request.communication_range,
        measured_distances=network["measured_distances"],
        anchor_nodes=anchor_nodes,
    )

    result["execution_time"] = round(execution_time, 4)

    return {
        "network": network,
        "localization_result": result,
        "analytics": analytics,
    }


# -------------------------------------------------
# ALGORITHM EXECUTION WITH TRACE
# -------------------------------------------------

def execute_algorithm_with_trace(
    request: NetworkRequest,
    algorithm_name: str,
):
    """
    Execute an algorithm and capture its actual iteration snapshots.
    """
    network = generate_random_network(request)

    sensor_nodes = network["sensor_nodes"]
    anchor_nodes = network["anchor_nodes"]

    true_positions = {
        node["id"]: {
            "x": node["x"],
            "y": node["y"],
        }
        for node in sensor_nodes
    }

    algorithm = AlgorithmFactory.create_algorithm(
        algorithm_name=algorithm_name,
        sensor_nodes=sensor_nodes,
        anchor_nodes=anchor_nodes,
        communication_range=request.communication_range,
        network_width=request.network_width,
        network_height=request.network_height,
        max_iterations=request.max_iterations,
        measured_distances=network["measured_distances"],
    )

    start_time = time.perf_counter()
    traced_result = algorithm.run_with_trace()
    execution_time = time.perf_counter() - start_time

    result = traced_result["result"]
    trace = traced_result["trace"]
    estimated_positions = result["best_position"]

    analytics = evaluate_localization(
        true_positions=true_positions,
        estimated_positions=estimated_positions,
        communication_range=request.communication_range,
        measured_distances=network["measured_distances"],
        anchor_nodes=anchor_nodes,
    )

    result["execution_time"] = round(execution_time, 4)

    return {
        "network": network,
        "localization_result": result,
        "analytics": analytics,
        "trace": trace,
        "trace_statistics": {
            "total_snapshots": len(trace),
            "total_iterations": request.max_iterations,
            "algorithm": algorithm_name,
        },
    }


# -------------------------------------------------
# EXISTING ENDPOINT: RUN LOCALIZATION
# -------------------------------------------------

@router.post("/run")
def run_localization(request: NetworkRequest):
    return execute_algorithm(
        request,
        request.algorithm,
    )


# -------------------------------------------------
# EXISTING ENDPOINT: COMPARE ALGORITHMS
# -------------------------------------------------

@router.post("/compare")
def compare_algorithms(request: NetworkRequest):
    # Generate one common network
    network = generate_random_network(request)

    algorithms = [
        ("MFO", "mfo"),
        ("GA", "ga"),
        ("Hybrid MFO-GA", "hybrid_mfo_ga"),
    ]

    results = []

    for display_name, algorithm_name in algorithms:
        result = execute_algorithm(
            request=request,
            algorithm_name=algorithm_name,
            network=network,
        )

        results.append({
            "algorithm": display_name,
            "rmse": result["analytics"]["rmse"],
            "mean_localization_error": (
                result["analytics"]["mean_localization_error"]
            ),
            "normalized_localization_error": (
                result["analytics"]["normalized_localization_error"]
            ),
            "execution_time": (
                result["localization_result"]["execution_time"]
            ),
            "success_rate": (
                result["analytics"]["localization_success_rate"]
            ),
            "anchor_supported_coverage_rate": (
                result["analytics"]["anchor_supported_coverage_rate"]
            ),
            "anchor_supported_nodes": (
                result["analytics"]["anchor_supported_nodes"]
            ),
            "localized_nodes": (
                result["analytics"]["localized_nodes"]
            ),
            "unlocalized_nodes": (
                result["analytics"]["unlocalized_nodes"]
            ),
        })

    return {
        "network": network,
        "results": results,
    }


# -------------------------------------------------
# NEW ENDPOINT: ALGORITHM TRACE
# -------------------------------------------------

@router.post("/trace")
def run_localization_trace(request: NetworkRequest):
    return execute_algorithm_with_trace(
        request=request,
        algorithm_name=request.algorithm,
    )
