
from analytics.metrics import (
    calculate_mean_localization_error,
    calculate_rmse,
    calculate_normalized_localization_error,
    calculate_localization_success_rate,
    calculate_localization_coverage_rate,
)


def evaluate_localization(
    true_positions,
    estimated_positions,
    communication_range,
):
    """
    Evaluate wireless sensor localization performance.

    Metrics:
    - Mean Localization Error (MLE)
    - Root Mean Square Error (RMSE)
    - Normalized Localization Error (NLE)
    - Localization Coverage Rate
    - Accuracy-Based Localization Success Rate
    """

    # -----------------------------------------
    # 1. Calculate Mean Localization Error
    # -----------------------------------------

    mean_error = calculate_mean_localization_error(
        true_positions,
        estimated_positions,
    )

    # -----------------------------------------
    # 2. Calculate Root Mean Square Error
    # -----------------------------------------

    rmse = calculate_rmse(
        true_positions,
        estimated_positions,
    )

    # -----------------------------------------
    # 3. Calculate Normalized Localization Error
    # -----------------------------------------

    normalized_error = calculate_normalized_localization_error(
        true_positions,
        estimated_positions,
        communication_range,
    )

    # -----------------------------------------
    # 4. Calculate Localization Coverage
    # -----------------------------------------

    coverage_rate = calculate_localization_coverage_rate(
        true_positions,
        estimated_positions,
    )

    # -----------------------------------------
    # 5. Define Accuracy Threshold
    # -----------------------------------------

    if communication_range > 0:
        error_threshold = communication_range * 0.25
    else:
        error_threshold = 10.0

    # -----------------------------------------
    # 6. Calculate Accuracy-Based Success Rate
    # -----------------------------------------

    success_rate = calculate_localization_success_rate(
        true_positions,
        estimated_positions,
        error_threshold=error_threshold,
    )

    # -----------------------------------------
    # 7. Calculate Node Statistics
    # -----------------------------------------

    total_nodes = len(true_positions)

    localized_nodes = sum(
        1 for node_id in true_positions
        if node_id in estimated_positions
    )

    unlocalized_nodes = total_nodes - localized_nodes

    # -----------------------------------------
    # 8. Return Evaluation Results
    # -----------------------------------------

    return {
        "mean_localization_error": round(mean_error, 4),

        "rmse": round(rmse, 4),

        "normalized_localization_error": round(
            normalized_error, 4
        ),

        "localization_coverage_rate": round(
            coverage_rate, 2
        ),

        "localization_success_rate": round(
            success_rate, 2
        ),

        "error_threshold": round(error_threshold, 4),

        "localized_nodes": localized_nodes,

        "total_nodes": total_nodes,

        "unlocalized_nodes": unlocalized_nodes,
    }
