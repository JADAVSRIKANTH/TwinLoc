from models.network import NetworkRequest
from simulation.generator import generate_random_network
from algorithms.localization_problem import LocalizationProblem


request = NetworkRequest(
    network_width=100,
    network_height=100,
    sensor_nodes=20,
    anchor_nodes=10,
    communication_range=60,
    deployment="Random",
    algorithm="hybrid_mfo_ga",
    seed=12345,
    max_iterations=100
)


network = generate_random_network(request)

problem = LocalizationProblem(
    network["sensor_nodes"],
    network["anchor_nodes"],
    request.communication_range
)

actual_positions = {
    sensor["id"]: {
        "x": sensor["x"],
        "y": sensor["y"]
    }
    for sensor in network["sensor_nodes"]
}

fitness = problem.fitness(actual_positions)

print("Fitness using actual sensor positions:", fitness)
estimated_positions = {
    1: {"x": 71.0385, "y": 26.0813},
    2: {"x": 37.4463, "y": 2.5997},
    3: {"x": 28.8515, "y": 0.0500},
    4: {"x": 67.6464, "y": 85.9458},
    5: {"x": 1.3865, "y": 4.2810},
    6: {"x": 99.0859, "y": 73.4406},
    7: {"x": 21.9173, "y": 0.4880},
    8: {"x": 44.8018, "y": 94.5502},
    9: {"x": 51.0620, "y": 72.8253},
    10: {"x": 22.0896, "y": 51.2037},
    11: {"x": 66.4371, "y": 76.8515},
    12: {"x": 75.3659, "y": 29.6993},
    13: {"x": 90.2199, "y": 23.7926},
    14: {"x": 85.6292, "y": 53.4480},
    15: {"x": 3.0243, "y": 37.9269},
    16: {"x": 11.5800, "y": 32.8706},
    17: {"x": 7.4390, "y": 28.7826},
    18: {"x": 100.0, "y": 90.2450},
    19: {"x": 20.4750, "y": 20.9831},
    20: {"x": 48.0894, "y": 25.1515}
}
estimated_fitness = problem.fitness(estimated_positions)

print("Actual position fitness:", fitness)
print("Estimated position fitness:", estimated_fitness)
print("Actual position count:", len(actual_positions))
print("Estimated position count:", len(estimated_positions))

print("Actual position fitness:", problem.fitness(actual_positions))
print("Estimated position fitness:", problem.fitness(estimated_positions))
print("\n--- Individual Sensor Fitness ---")

neighbors = problem.get_neighbors()

anchor_lookup = {
    anchor["id"]: anchor
    for anchor in network["anchor_nodes"]
}

total_error = 0.0

for sensor in network["sensor_nodes"]:

    sensor_id = sensor["id"]

    estimated_sensor = estimated_positions[sensor_id]

    sensor_error = 0.0

    for neighbor in neighbors[sensor_id]:

        anchor = anchor_lookup[neighbor["anchor_id"]]

        measured_distance = neighbor["distance"]

        estimated_distance = problem.euclidean_distance(
            estimated_sensor,
            anchor
        )

        sensor_error += (
            measured_distance - estimated_distance
        ) ** 2

    total_error += sensor_error

    print(
        f"Sensor {sensor_id}: "
        f"Neighbors = {len(neighbors[sensor_id])}, "
        f"Fitness = {sensor_error:.4f}"
    )

print("\nTotal individual fitness:", total_error)
print("\n--- Detailed Analysis: Sensors 4 and 20 ---")

for sensor_id in [4, 20]:

    sensor = next(
        s for s in network["sensor_nodes"]
        if s["id"] == sensor_id
    )

    estimated_sensor = estimated_positions[sensor_id]

    print(f"\nSensor {sensor_id}")
    print("Actual position:", sensor)
    print("Estimated position:", estimated_sensor)

    for neighbor in neighbors[sensor_id]:

        anchor = anchor_lookup[neighbor["anchor_id"]]

        measured = neighbor["distance"]

        estimated = problem.euclidean_distance(
            estimated_sensor,
            anchor
        )

        residual = measured - estimated

        print(
            f"Anchor {anchor['id']}: "
            f"Measured = {measured:.4f}, "
            f"Estimated = {estimated:.4f}, "
            f"Residual = {residual:.4f}"
        )