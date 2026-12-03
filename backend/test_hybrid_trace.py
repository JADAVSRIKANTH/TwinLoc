
from algorithms.factory import AlgorithmFactory
from simulation.generator import generate_random_network
from models.network import NetworkRequest

request = NetworkRequest(
    network_width=100,
    network_height=100,
    sensor_nodes=20,
    anchor_nodes=5,
    communication_range=40,
    deployment="Random",
    algorithm="hybrid_mfo_ga",
    seed=12345,
    max_iterations=100
)

network = generate_random_network(request)

algorithm = AlgorithmFactory.create_algorithm(
    algorithm_name="hybrid_mfo_ga",
    sensor_nodes=network["sensor_nodes"],
    anchor_nodes=network["anchor_nodes"],
    communication_range=request.communication_range,
    network_width=request.network_width,
    network_height=request.network_height,
    max_iterations=request.max_iterations
)

traced = algorithm.run_with_trace()

print("\n========== HYBRID MFO-GA TRACE TEST ==========")
print("Iterations:", len(traced["result"]["convergence_curve"]))
print("Snapshots:", len(traced["trace"]))
print("Best Fitness:", traced["result"]["best_fitness"])
print("Initial Population:", len(traced["trace"][0]["population"]))
print("Final Population:", len(traced["trace"][-1]["population"]))

print("\nPhase Verification:")

for snapshot in traced["trace"][:3]:
    print(
        "Iteration:", snapshot["iteration"],
        "| Phase:", snapshot["phase"],
        "| Population:", len(snapshot["population"])
    )

print("==============================================")
