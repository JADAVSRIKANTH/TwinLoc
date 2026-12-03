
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
    sensor_nodes=network["sensor_nodes"],
    anchor_nodes=network["anchor_nodes"],
    communication_range=request.communication_range
)

neighbors = problem.get_neighbors()

print("\n========== ANCHOR NEIGHBOR ANALYSIS ==========\n")

counts = []

for sensor_id, sensor_neighbors in neighbors.items():

    count = len(sensor_neighbors)
    counts.append(count)

    print(
        f"Sensor {sensor_id}: "
        f"{count} neighboring anchors"
    )

print("\n========== SUMMARY ==========")

print("Total sensors:", len(counts))
print("Zero neighbors:", sum(c == 0 for c in counts))
print("One neighbor:", sum(c == 1 for c in counts))
print("Two neighbors:", sum(c == 2 for c in counts))
print("Three or more:", sum(c >= 3 for c in counts))

print("Average neighbors:", round(sum(counts) / len(counts), 2))

print("\n==============================================")
