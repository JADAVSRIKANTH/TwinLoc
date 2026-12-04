from analytics.metrics import (
    calculate_mean_localization_error,
    calculate_rmse,
    calculate_normalized_localization_error,
    calculate_localization_success_rate,
    calculate_localization_coverage_rate,
    calculate_anchor_supported_coverage,
)


def evaluate_localization(
    true_positions,
    estimated_positions,
    communication_range,
    measured_distances=None,
    anchor_nodes=None,
):
    """
    Evaluate wireless sensor localization performance.

    Existing metric definitions are preserved. Anchor-supported
    coverage is an additional eligibility diagnostic, not an accuracy
    score and not a replacement for localization coverage or success.
    """
    mean_error = calculate_mean_localization_error(
        true_positions,
        estimated_positions,
    )

    rmse = calculate_rmse(
        true_positions,
        estimated_positions,
    )

    normalized_error = calculate_normalized_localization_error(
        true_positions,
        estimated_positions,
        communication_range,
    )

    coverage_rate = calculate_localization_coverage_rate(
        true_positions,
        estimated_positions,
    )

    if communication_range > 0:
        error_threshold = communication_range * 0.25
    else:
        error_threshold = 10.0

    success_rate = calculate_localization_success_rate(
        true_positions,
        estimated_positions,
        error_threshold=error_threshold,
    )

    total_nodes = len(true_positions)

    localized_nodes = sum(
        1 for node_id in true_positions
        if node_id in estimated_positions
    )

    unlocalized_nodes = total_nodes - localized_nodes

    anchor_supported_nodes, anchor_supported_rate = (
        calculate_anchor_supported_coverage(
            true_positions=true_positions,
            estimated_positions=estimated_positions,
            measured_distances=measured_distances,
            anchor_nodes=anchor_nodes,
        )
    )

    anchor_unsupported_nodes = total_nodes - anchor_supported_nodes

    return {
        "mean_localization_error": round(mean_error, 4),
        "rmse": round(rmse, 4),
        "normalized_localization_error": round(normalized_error, 4),
        "localization_coverage_rate": round(coverage_rate, 2),
        "localization_success_rate": round(success_rate, 2),
        "anchor_supported_coverage_rate": round(anchor_supported_rate, 2),
        "anchor_supported_nodes": anchor_supported_nodes,
        "anchor_unsupported_nodes": anchor_unsupported_nodes,
        "error_threshold": round(error_threshold, 4),
        "localized_nodes": localized_nodes,
        "total_nodes": total_nodes,
        "unlocalized_nodes": unlocalized_nodes,
    }
