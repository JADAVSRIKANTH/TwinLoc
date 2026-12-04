
import math


def calculate_mean_localization_error(true_positions, estimated_positions):
    """
    Mean Localization Error (MLE).

    Calculates the average Euclidean distance between actual
    and estimated positions of sensors that have estimates.
    """

    errors = []

    for node_id, true_pos in true_positions.items():

        if node_id not in estimated_positions:
            continue

        est_pos = estimated_positions[node_id]

        error = math.sqrt(
            (true_pos["x"] - est_pos["x"]) ** 2
            + (true_pos["y"] - est_pos["y"]) ** 2
        )

        errors.append(error)

    if not errors:
        return 0.0

    return sum(errors) / len(errors)


def calculate_rmse(true_positions, estimated_positions):
    """
    Root Mean Square Error (RMSE).

    Measures the average positional error using squared
    Euclidean distances.
    """

    squared_errors = []

    for node_id, true_pos in true_positions.items():

        if node_id not in estimated_positions:
            continue

        est_pos = estimated_positions[node_id]

        squared_error = (
            (true_pos["x"] - est_pos["x"]) ** 2
            + (true_pos["y"] - est_pos["y"]) ** 2
        )

        squared_errors.append(squared_error)

    if not squared_errors:
        return 0.0

    return math.sqrt(sum(squared_errors) / len(squared_errors))


def calculate_normalized_localization_error(
    true_positions,
    estimated_positions,
    communication_range,
):
    """
    Normalized Localization Error (NLE).

    NLE = MLE / Communication Range
    """

    if communication_range <= 0:
        return 0.0

    mle = calculate_mean_localization_error(
        true_positions,
        estimated_positions,
    )

    return mle / communication_range


def calculate_localization_coverage_rate(
    true_positions,
    estimated_positions,
):
    """
    Localization Coverage Rate (%).

    Measures the percentage of sensors for which
    the algorithm produced an estimated position.

    This does NOT measure positional accuracy.
    """

    total_nodes = len(true_positions)

    if total_nodes == 0:
        return 0.0

    localized_nodes = sum(
        1 for node_id in true_positions
        if node_id in estimated_positions
    )

    return (localized_nodes / total_nodes) * 100


def calculate_localization_success_rate(
    true_positions,
    estimated_positions,
    error_threshold=10.0,
):
    """
    Accuracy-Based Localization Success Rate (%).

    A sensor is considered successfully localized only when
    its Euclidean positional error is less than or equal
    to the specified error threshold.

    Default threshold: 10 coordinate units (normally metres).

    Missing estimates are counted as unsuccessful.
    """

    total_nodes = len(true_positions)

    if total_nodes == 0:
        return 0.0

    if error_threshold < 0:
        raise ValueError("Error threshold cannot be negative.")

    successful_nodes = 0

    for node_id, true_pos in true_positions.items():

        if node_id not in estimated_positions:
            continue

        est_pos = estimated_positions[node_id]

        error = math.sqrt(
            (true_pos["x"] - est_pos["x"]) ** 2
            + (true_pos["y"] - est_pos["y"]) ** 2
        )

        if error <= error_threshold:
            successful_nodes += 1

    return (successful_nodes / total_nodes) * 100
