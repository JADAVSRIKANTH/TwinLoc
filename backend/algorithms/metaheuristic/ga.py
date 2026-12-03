
import random
import copy

from algorithms.base_algorithm import BaseLocalizationAlgorithm
from algorithms.localization_problem import LocalizationProblem
from algorithms.population import Population


class GA(BaseLocalizationAlgorithm):
    """
    Genetic Algorithm (GA)
    for Wireless Sensor Network Localization.

    Supports:
    - Normal execution through run()
    - Iteration-level visualization through run_with_trace()
    """

    def __init__(
        self,
        sensor_nodes,
        anchor_nodes,
        communication_range,
        network_width,
        network_height,
        max_iterations=100,
        population_size=30,
        crossover_rate=0.8,
        mutation_rate=0.1,
        measured_distances=None,
    ):
        super().__init__(
            sensor_nodes,
            anchor_nodes,
            communication_range,
            network_width,
            network_height,
            max_iterations,
        )

        self.population_size = population_size
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate

        self.problem = LocalizationProblem(
            sensor_nodes,
            anchor_nodes,
            communication_range,
            measured_distances,
        )

    # -----------------------------------------
    # TOURNAMENT SELECTION
    # -----------------------------------------

    def tournament_selection(
        self,
        evaluated_population,
        tournament_size=3,
    ):
        contestants = random.sample(
            evaluated_population,
            min(tournament_size, len(evaluated_population)),
        )

        winner = min(
            contestants,
            key=lambda individual: individual["fitness"],
        )

        return copy.deepcopy(winner["position"])

    # -----------------------------------------
    # UNIFORM CROSSOVER
    # -----------------------------------------

    def crossover(self, parent1, parent2):

        if random.random() > self.crossover_rate:
            return (
                copy.deepcopy(parent1),
                copy.deepcopy(parent2),
            )

        child1 = {}
        child2 = {}

        for sensor in self.sensor_nodes:

            sensor_id = sensor["id"]

            if random.random() < 0.5:

                child1[sensor_id] = copy.deepcopy(
                    parent1[sensor_id]
                )

                child2[sensor_id] = copy.deepcopy(
                    parent2[sensor_id]
                )

            else:

                child1[sensor_id] = copy.deepcopy(
                    parent2[sensor_id]
                )

                child2[sensor_id] = copy.deepcopy(
                    parent1[sensor_id]
                )

        return child1, child2

    # -----------------------------------------
    # MUTATION
    # -----------------------------------------

    def mutation(self, chromosome):

        mutated_nodes = []

        for sensor in self.sensor_nodes:

            sensor_id = sensor["id"]

            if random.random() < self.mutation_rate:

                chromosome[sensor_id]["x"] += random.uniform(
                    -20, 20
                )

                chromosome[sensor_id]["y"] += random.uniform(
                    -20, 20
                )

                chromosome[sensor_id]["x"] = max(
                    0,
                    min(
                        self.network_width,
                        chromosome[sensor_id]["x"],
                    ),
                )

                chromosome[sensor_id]["y"] = max(
                    0,
                    min(
                        self.network_height,
                        chromosome[sensor_id]["y"],
                    ),
                )

                mutated_nodes.append(sensor_id)

        return chromosome, mutated_nodes

    # -----------------------------------------
    # POPULATION SNAPSHOT
    # -----------------------------------------

    def create_snapshot(
        self,
        iteration,
        phase,
        operation,
        evaluated_population,
        best_solution,
        convergence_curve,
        details=None,
    ):

        return {
            "iteration": iteration,
            "phase": phase,
            "operation": operation,

            "population": [
                {
                    "fitness": individual["fitness"],
                    "position": copy.deepcopy(
                        individual["position"]
                    ),
                }
                for individual in evaluated_population
            ],

            "best_fitness": best_solution["fitness"],

            "best_position": copy.deepcopy(
                best_solution["position"]
            ),

            "population_size": len(evaluated_population),

            "convergence": list(convergence_curve),

            "details": details or {},
        }

    # -----------------------------------------
    # GENETIC ALGORITHM WITH TRACE
    # -----------------------------------------

    def run_with_trace(self):

        population = Population.initialize(
            sensor_nodes=self.sensor_nodes,
            population_size=self.population_size,
            network_width=self.network_width,
            network_height=self.network_height,
        )

        best_solution = None

        convergence_curve = []
        trace = []

        for iteration in range(self.max_iterations):

            # 1. EVALUATE POPULATION

            evaluated_population = Population.evaluate(
                population,
                self.problem,
            )

            evaluated_population.sort(
                key=lambda individual: individual["fitness"]
            )

            # 2. UPDATE GLOBAL BEST

            if (
                best_solution is None
                or evaluated_population[0]["fitness"]
                < best_solution["fitness"]
            ):

                best_solution = copy.deepcopy(
                    evaluated_population[0]
                )

            convergence_curve.append(
                best_solution["fitness"]
            )

            # 3. RECORD ACTUAL POPULATION

            trace.append(
                self.create_snapshot(
                    iteration=iteration + 1,
                    phase="evaluation",
                    operation="Population Evaluation",
                    evaluated_population=evaluated_population,
                    best_solution=best_solution,
                    convergence_curve=convergence_curve,
                    details={
                        "population_size": self.population_size,
                        "best_candidate_fitness":
                            evaluated_population[0]["fitness"],
                    },
                )
            )

            # 4. ELITISM

            new_population = [
                copy.deepcopy(best_solution["position"])
            ]

            # 5. GENERATE NEW POPULATION

            selection_count = 0
            crossover_count = 0
            mutation_count = 0

            while len(new_population) < self.population_size:

                # Tournament selection

                parent1 = self.tournament_selection(
                    evaluated_population
                )

                parent2 = self.tournament_selection(
                    evaluated_population
                )

                selection_count += 2

                # Uniform crossover

                child1, child2 = self.crossover(
                    parent1,
                    parent2,
                )

                crossover_count += 1

                # Mutation

                child1, mutated1 = self.mutation(child1)
                child2, mutated2 = self.mutation(child2)

                mutation_count += len(mutated1) + len(mutated2)

                new_population.append(child1)

                if len(new_population) < self.population_size:
                    new_population.append(child2)

            # 6. BOUNDARY CHECK

            population = Population.boundary_check(
                new_population,
                self.network_width,
                self.network_height,
            )

            # 7. RECORD GENERATION OPERATIONS

            trace.append(
                {
                    "iteration": iteration + 1,
                    "phase": "reproduction",
                    "operation": "Selection → Crossover → Mutation",

                    "population": [
                                        {
                                            "position": copy.deepcopy(individual)
                                        }
                                        for individual in population
                                ],

                    "best_fitness": best_solution["fitness"],

                    "best_position": copy.deepcopy(
                        best_solution["position"]
                    ),

                    "population_size": len(population),

                    "convergence": list(convergence_curve),

                    "details": {
                        "selection_operations": selection_count,
                        "crossover_operations": crossover_count,
                        "mutated_sensor_coordinates": mutation_count,
                        "elitism": True,
                        "boundary_check": True,
                    },
                }
            )

        # -------------------------------------
        # FINAL RESULT
        # -------------------------------------

        result = {
            "algorithm": "GA",
            "best_fitness": best_solution["fitness"],
            "best_position": best_solution["position"],
            "localized_nodes": len(best_solution["position"]),
            "population_size": self.population_size,
            "iterations": self.max_iterations,
            "convergence_curve": convergence_curve,
            "status": "success",
        }

        return {
            "result": result,
            "trace": trace,
        }

    # -----------------------------------------
    # ORIGINAL RUN INTERFACE
    # -----------------------------------------

    def run(self):

        traced_result = self.run_with_trace()

        return traced_result["result"]
