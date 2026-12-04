import copy
import math
import random

import numpy as np
from scipy.optimize import least_squares

from algorithms.base_algorithm import BaseLocalizationAlgorithm
from algorithms.localization_problem import LocalizationProblem
from algorithms.population import Population


class HybridMFOGA(BaseLocalizationAlgorithm):
    """
    Hybrid Moth-Flame Optimization and Genetic Algorithm
    for Wireless Sensor Network Localization.

    MFO performs exploration.
    GA performs exploitation.
    Elitism preserves the best-known solution.
    """

    def __init__(
        self,
        sensor_nodes,
        anchor_nodes,
        communication_range,
        network_width,
        network_height,
        measured_distances=None,
        max_iterations=100,
        population_size=30,
        crossover_rate=0.8,
        mutation_rate=0.1,
    ):
        super().__init__(
            sensor_nodes,
            anchor_nodes,
            communication_range,
            network_width,
            network_height,
            max_iterations,
        )

        self.population_size = max(1, population_size)
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate

        self.problem = LocalizationProblem(
                sensor_nodes,
                anchor_nodes,
                communication_range,
                measured_distances,
                )

    # =================================================
    # ANCHOR-INFORMED INITIALIZATION
    # =================================================

    def initialize_population(self):
        """Initialize candidates from anchor measurements while preserving diversity."""
        anchor_lookup = {anchor["id"]: anchor for anchor in self.anchor_nodes}
        neighbors = self.problem.get_neighbors()
        informed_positions = {}

        for sensor in self.sensor_nodes:
            sensor_id = sensor["id"]
            usable = [
                item for item in neighbors.get(sensor_id, [])
                if item["anchor_id"] in anchor_lookup
            ]
            if len(usable) < 3:
                continue

            anchors = [anchor_lookup[item["anchor_id"]] for item in usable]
            distances = [float(item["distance"]) for item in usable]
            anchor_xy = np.asarray([[a["x"], a["y"]] for a in anchors], dtype=float)

            if np.linalg.matrix_rank(anchor_xy - anchor_xy[0]) < 2:
                continue

            def residuals(xy):
                x, y = xy
                return np.asarray([
                    math.hypot(x - a["x"], y - a["y"]) - measured
                    for a, measured in zip(anchors, distances)
                ], dtype=float)

            starts = [
                np.asarray([self.network_width / 2.0, self.network_height / 2.0]),
                np.mean(anchor_xy, axis=0),
            ]
            solutions = []

            for start in starts:
                start = np.clip(
                    start,
                    [0.0, 0.0],
                    [float(self.network_width), float(self.network_height)],
                )
                try:
                    solved = least_squares(
                        residuals,
                        start,
                        bounds=(
                            [0.0, 0.0],
                            [float(self.network_width), float(self.network_height)],
                        ),
                        method="trf",
                        max_nfev=100,
                    )
                    if np.all(np.isfinite(solved.x)):
                        solutions.append(solved)
                except (ValueError, ArithmeticError, FloatingPointError):
                    continue

            if solutions:
                best = min(
                    solutions,
                    key=lambda result: float(np.sum(np.square(result.fun))),
                )
                informed_positions[sensor_id] = {
                    "x": float(best.x[0]),
                    "y": float(best.x[1]),
                }

        population = []
        first = {}
        for sensor in self.sensor_nodes:
            sensor_id = sensor["id"]
            first[sensor_id] = (
                copy.deepcopy(informed_positions[sensor_id])
                if sensor_id in informed_positions
                else {
                    "x": random.uniform(0, self.network_width),
                    "y": random.uniform(0, self.network_height),
                }
            )
        population.append(first)

        random_candidate_count = max(1, int(round(self.population_size * 0.2)))
        random_start_index = self.population_size - random_candidate_count

        for candidate_index in range(1, self.population_size):
            fully_random = candidate_index >= random_start_index
            individual = {}

            for sensor in self.sensor_nodes:
                sensor_id = sensor["id"]

                if sensor_id in informed_positions and not fully_random:
                    center = informed_positions[sensor_id]
                    x = random.gauss(
                        center["x"], max(1.0, self.network_width * 0.10)
                    )
                    y = random.gauss(
                        center["y"], max(1.0, self.network_height * 0.10)
                    )
                else:
                    x = random.uniform(0, self.network_width)
                    y = random.uniform(0, self.network_height)

                individual[sensor_id] = {
                    "x": min(max(x, 0.0), float(self.network_width)),
                    "y": min(max(y, 0.0), float(self.network_height)),
                }

            population.append(individual)

        population = Population.boundary_check(
            population, self.network_width, self.network_height
        )
        return population, len(informed_positions)

    # =================================================
    # MFO METHODS
    # =================================================

    def calculate_flame_count(self, iteration):
        """
        Gradually reduce the number of flames.
        """

        if self.max_iterations <= 0:
            return 1

        flame_count = round(
            self.population_size
            - iteration
            * (
                (self.population_size - 1)
                / self.max_iterations
            )
        )

        return max(1, flame_count)

    def calculate_a(self, iteration):
        """
        Adaptive MFO parameter decreases from -1 to -2.
        """

        if self.max_iterations <= 0:
            return -2

        return -1 - (iteration / self.max_iterations)

    def update_positions(
        self,
        population,
        flames,
        flame_count,
        a,
    ):
        """
        Update moth positions using the MFO spiral equation:

        D * exp(b*t) * cos(2*pi*t) + Flame
        """

        b = 1
        new_population = []

        for i, moth in enumerate(population):

            flame = flames[
                min(i, flame_count - 1)
            ]["position"]

            new_moth = {}

            for sensor in self.sensor_nodes:

                sensor_id = sensor["id"]

                current = moth[sensor_id]
                target = flame[sensor_id]

                t = random.uniform(a, 1)

                distance_x = abs(
                    target["x"] - current["x"]
                )

                distance_y = abs(
                    target["y"] - current["y"]
                )

                new_x = (
                    distance_x
                    * math.exp(b * t)
                    * math.cos(2 * math.pi * t)
                    + target["x"]
                )

                new_y = (
                    distance_y
                    * math.exp(b * t)
                    * math.cos(2 * math.pi * t)
                    + target["y"]
                )

                new_moth[sensor_id] = {
                    "x": new_x,
                    "y": new_y,
                }

            new_population.append(new_moth)

        return Population.boundary_check(
            new_population,
            self.network_width,
            self.network_height,
        )

    # =================================================
    # GA METHODS
    # =================================================

    def tournament_selection(
        self,
        evaluated_population,
        tournament_size=3,
    ):
        """
        Select a parent using tournament selection.
        Lower fitness is better.
        """

        if not evaluated_population:
            raise ValueError(
                "Cannot select a parent from an empty population."
            )

        actual_size = min(
            tournament_size,
            len(evaluated_population),
        )

        contestants = random.sample(
            evaluated_population,
            actual_size,
        )

        winner = min(
            contestants,
            key=lambda individual: individual["fitness"],
        )

        return copy.deepcopy(winner["position"])

    def crossover(
        self,
        parent1,
        parent2,
        return_details=False,
    ):
        """
        Perform uniform crossover.

        The default return format remains:
            child1, child2

        With return_details=True:
            child1, child2, crossover_performed
        """

        crossover_performed = (
            random.random() < self.crossover_rate
        )

        if not crossover_performed:

            child1 = copy.deepcopy(parent1)
            child2 = copy.deepcopy(parent2)

            if return_details:
                return child1, child2, False

            return child1, child2

        child1 = {}
        child2 = {}

        for sensor in self.sensor_nodes:

            sensor_id = sensor["id"]

            if random.random() < 0.5:

                child1[sensor_id] = {
                    "x": parent1[sensor_id]["x"],
                    "y": parent1[sensor_id]["y"],
                }

                child2[sensor_id] = {
                    "x": parent2[sensor_id]["x"],
                    "y": parent2[sensor_id]["y"],
                }

            else:

                child1[sensor_id] = {
                    "x": parent2[sensor_id]["x"],
                    "y": parent2[sensor_id]["y"],
                }

                child2[sensor_id] = {
                    "x": parent1[sensor_id]["x"],
                    "y": parent1[sensor_id]["y"],
                }

        if return_details:
            return child1, child2, True

        return child1, child2

    def mutation(
        self,
        chromosome,
        return_details=False,
    ):
        """
        Perform random mutation.

        Each sensor has a mutation_rate probability
        of having its coordinates modified.

        The default return format remains the chromosome.

        With return_details=True:
            chromosome, mutated_sensor_count
        """

        mutated_sensor_count = 0

        for sensor in self.sensor_nodes:

            sensor_id = sensor["id"]

            if random.random() < self.mutation_rate:

                chromosome[sensor_id]["x"] += random.uniform(
                    -20,
                    20,
                )

                chromosome[sensor_id]["y"] += random.uniform(
                    -20,
                    20,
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

                mutated_sensor_count += 1

        if return_details:
            return chromosome, mutated_sensor_count

        return chromosome

    # =================================================
    # LOCAL LEAST-SQUARES REFINEMENT
    # =================================================

    def refine_positions(self, estimated_positions):
        """
        Refine sensor estimates using nonlinear least squares.

        Only anchor coordinates and sensor-to-anchor distance
        measurements are used. Actual sensor coordinates are not
        passed to the optimizer.

        Sensors with fewer than three neighboring anchors, or with
        collinear anchor geometry, are skipped because their 2D
        position is not sufficiently constrained.
        """

        refined_positions = copy.deepcopy(estimated_positions)
        neighbors = self.problem.get_neighbors()

        anchor_lookup = {
            anchor["id"]: anchor
            for anchor in self.anchor_nodes
        }

        statistics = {
            "refined_nodes": 0,
            "skipped_insufficient_anchors": 0,
            "skipped_degenerate_geometry": 0,
            "accepted_refinements": 0,
        }

        for sensor in self.sensor_nodes:
            sensor_id = sensor["id"]
            sensor_neighbors = neighbors.get(sensor_id, [])

            if len(sensor_neighbors) < 3:
                statistics["skipped_insufficient_anchors"] += 1
                continue

            anchors = [
                anchor_lookup[item["anchor_id"]]
                for item in sensor_neighbors
                if item["anchor_id"] in anchor_lookup
            ]
            measured_distances = [
                item["distance"]
                for item in sensor_neighbors
                if item["anchor_id"] in anchor_lookup
            ]

            if len(anchors) < 3:
                statistics["skipped_insufficient_anchors"] += 1
                continue

            anchor_coordinates = np.asarray(
                [[anchor["x"], anchor["y"]] for anchor in anchors],
                dtype=float,
            )
            centered_coordinates = (
                anchor_coordinates - anchor_coordinates[0]
            )

            if np.linalg.matrix_rank(centered_coordinates) < 2:
                statistics["skipped_degenerate_geometry"] += 1
                continue

            initial_position = refined_positions.get(sensor_id)
            if initial_position is None:
                continue

            initial_coordinates = np.asarray(
                [initial_position["x"], initial_position["y"]],
                dtype=float,
            )

            def residuals(coordinates):
                x, y = coordinates
                return [
                    math.hypot(x - anchor["x"], y - anchor["y"]) - measured
                    for anchor, measured in zip(anchors, measured_distances)
                ]

            try:
                optimization_result = least_squares(
                    residuals,
                    initial_coordinates,
                    bounds=(
                        [0.0, 0.0],
                        [float(self.network_width), float(self.network_height)],
                    ),
                    method="trf",
                    max_nfev=100,
                )

                statistics["refined_nodes"] += 1

                original_error = float(
                    np.sum(np.square(residuals(initial_coordinates)))
                )
                refined_error = float(
                    np.sum(np.square(residuals(optimization_result.x)))
                )

                if optimization_result.success and refined_error < original_error:
                    refined_positions[sensor_id] = {
                        "x": float(optimization_result.x[0]),
                        "y": float(optimization_result.x[1]),
                    }
                    statistics["accepted_refinements"] += 1

            except (ValueError, ArithmeticError, FloatingPointError):
                # Keep the original estimate if an individual solve fails.
                continue

        return refined_positions, statistics

    # =================================================
    # TRACE METHODS
    # =================================================

    def create_snapshot(
        self,
        iteration,
        phase,
        operation,
        population,
        best_solution,
        convergence_curve,
        details=None,
    ):
        """
        Capture an actual algorithm state.

        Population positions and fitness values are copied
        from the algorithm, not generated by the frontend.
        """

        return {
            "iteration": iteration,
            "phase": phase,
            "operation": operation,

            "population": copy.deepcopy(population),

            "best_fitness": best_solution["fitness"],

            "best_position": copy.deepcopy(
                best_solution["position"]
            ),

            "population_size": self.population_size,

            "convergence": list(convergence_curve),

            "details": details or {},
        }

    # =================================================
    # MAIN HYBRID ALGORITHM
    # =================================================

    def _execute(self, capture_trace=False):
        """
        Execute the Hybrid MFO-GA algorithm.

        capture_trace=False:
            Execute without storing visualization snapshots.

        capture_trace=True:
            Record actual population states for visualization.
        """

        # ---------------------------------------------
        # Initialize population
        # ---------------------------------------------

        population, anchor_informed_nodes = self.initialize_population()

        best_solution = None
        convergence_curve = []
        trace = []

        # ---------------------------------------------
        # Main optimization loop
        # ---------------------------------------------

        for iteration in range(self.max_iterations):

            iteration_number = iteration + 1

            # =========================================
            # STEP 1: INITIAL POPULATION EVALUATION
            # =========================================

            evaluated_population = Population.evaluate(
                population,
                self.problem,
            )

            evaluated_population.sort(
                key=lambda individual: individual["fitness"]
            )

            # Keep moth ordering aligned with the sorted flames.
            population = [
                copy.deepcopy(individual["position"])
                for individual in evaluated_population
            ]

            # Update global best solution.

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

            # Snapshot 1: Evaluation

            if capture_trace:

                trace.append(
                    self.create_snapshot(
                        iteration=iteration_number,
                        phase="evaluation",
                        operation=(
                            "Population Evaluation and Fitness Ranking"
                        ),
                        population=evaluated_population,
                        best_solution=best_solution,
                        convergence_curve=convergence_curve,
                        details={
                            "evaluated_individuals": len(
                                evaluated_population
                            ),
                            "anchor_informed_initialization_nodes": (
                                anchor_informed_nodes
                            ),
                            "best_iteration_fitness": (
                                evaluated_population[0]["fitness"]
                            ),
                            "ranking": "Ascending fitness",
                        },
                    )
                )

            # =========================================
            # STEP 2: MFO EXPLORATION
            # =========================================

            flame_count = self.calculate_flame_count(
                iteration
            )

            a = self.calculate_a(
                iteration
            )

            flames = evaluated_population[:flame_count]

            population = self.update_positions(
                population,
                flames,
                flame_count,
                a,
            )

            # =========================================
            # STEP 3: EVALUATE AFTER MFO
            # =========================================

            evaluated_population = Population.evaluate(
                population,
                self.problem,
            )

            evaluated_population.sort(
                key=lambda individual: individual["fitness"]
            )

            # Update global best again.

            if (
                evaluated_population[0]["fitness"]
                < best_solution["fitness"]
            ):

                best_solution = copy.deepcopy(
                    evaluated_population[0]
                )

            # Store best-so-far fitness.

            convergence_curve[-1] = (
                best_solution["fitness"]
            )

            # Snapshot 2: MFO exploration

            if capture_trace:

                trace.append(
                    self.create_snapshot(
                        iteration=iteration_number,
                        phase="mfo_exploration",
                        operation="MFO Spiral Position Update",
                        population=evaluated_population,
                        best_solution=best_solution,
                        convergence_curve=convergence_curve,
                        details={
                            "flame_count": flame_count,
                            "adaptive_parameter_a": a,
                            "spiral_constant_b": 1,
                            "spiral_equation": (
                                "D * exp(b*t) * cos(2*pi*t) + Flame"
                            ),
                            "updated_moths": len(population),
                            "boundary_check": True,
                        },
                    )
                )

            # =========================================
            # STEP 4: ELITISM
            # =========================================

            new_population = [
                copy.deepcopy(
                    best_solution["position"]
                )
            ]

            # =========================================
            # STEP 5: GA EXPLOITATION
            # =========================================

            parent_pairs = 0
            crossover_attempts = 0
            successful_crossovers = 0

            mutation_calls = 0
            mutated_sensor_coordinates = 0

            while len(new_population) < self.population_size:

                # Tournament selection.

                parent1 = self.tournament_selection(
                    evaluated_population
                )

                parent2 = self.tournament_selection(
                    evaluated_population
                )

                parent_pairs += 1

                # Uniform crossover.

                child1, child2, crossover_performed = (
                    self.crossover(
                        parent1,
                        parent2,
                        return_details=True,
                    )
                )

                crossover_attempts += 1

                if crossover_performed:
                    successful_crossovers += 1

                # Mutation.

                child1, mutations1 = self.mutation(
                    child1,
                    return_details=True,
                )

                child2, mutations2 = self.mutation(
                    child2,
                    return_details=True,
                )

                mutation_calls += 2

                mutated_sensor_coordinates += (
                    mutations1 + mutations2
                )

                new_population.append(child1)

                if len(new_population) < self.population_size:
                    new_population.append(child2)

            # =========================================
            # STEP 6: BOUNDARY CHECK
            # =========================================

            population = Population.boundary_check(
                new_population,
                self.network_width,
                self.network_height,
            )

            # =========================================
            # SNAPSHOT 3: GA EXPLOITATION
            # =========================================

            if capture_trace:

                # These are actual offspring coordinates.
                # Their fitness will be calculated during
                # the next population evaluation.

                offspring_population = [
                    {
                        "position": copy.deepcopy(individual),
                        "fitness": None,
                    }
                    for individual in population
                ]

                trace.append(
                    self.create_snapshot(
                        iteration=iteration_number,
                        phase="ga_exploitation",
                        operation=(
                            "Tournament Selection, "
                            "Uniform Crossover and Mutation"
                        ),
                        population=offspring_population,
                        best_solution=best_solution,
                        convergence_curve=convergence_curve,
                        details={
                            "parent_pairs": parent_pairs,

                            "crossover_attempts": (
                                crossover_attempts
                            ),

                            "successful_crossovers": (
                                successful_crossovers
                            ),

                            "mutation_calls": mutation_calls,

                            "mutated_sensor_coordinates": (
                                mutated_sensor_coordinates
                            ),

                            "crossover_rate": (
                                self.crossover_rate
                            ),

                            "mutation_rate": (
                                self.mutation_rate
                            ),

                            "elitism": True,
                            "elite_individuals": 1,

                            "boundary_check": True,

                            "fitness_status": (
                                "Pending next evaluation"
                            ),
                        },
                    )
                )

        # =============================================
        # FINAL POPULATION EVALUATION
        # =============================================

        # Evaluate the offspring produced by the final GA iteration.
        if population:
            final_evaluated_population = Population.evaluate(
                population,
                self.problem,
            )
            final_evaluated_population.sort(
                key=lambda individual: individual["fitness"]
            )

            if (
                best_solution is None
                or final_evaluated_population[0]["fitness"]
                < best_solution["fitness"]
            ):
                best_solution = copy.deepcopy(
                    final_evaluated_population[0]
                )

            if convergence_curve:
                convergence_curve[-1] = best_solution["fitness"]

        # =============================================
        # STEP 7: LEAST-SQUARES REFINEMENT
        # =============================================

        original_best_fitness = best_solution["fitness"]
        original_best_position = copy.deepcopy(
            best_solution["position"]
        )

        refined_positions, refinement_statistics = (
            self.refine_positions(original_best_position)
        )

        refined_fitness = self.problem.fitness(refined_positions)

        # Accept the refined solution only if its total
        # distance-residual fitness improves.
        refinement_applied = refined_fitness < original_best_fitness

        if refinement_applied:
            best_solution = {
                "position": refined_positions,
                "fitness": refined_fitness,
            }

        # =============================================
        # FINAL RESULT
        # =============================================

        result = {
            "algorithm": "Hybrid MFO-GA",

            "best_fitness": best_solution["fitness"],

            "best_position": best_solution["position"],

            "localized_nodes": len(
                best_solution["position"]
            ),

            "population_size": self.population_size,

            "anchor_informed_initialization_nodes": anchor_informed_nodes,

            "iterations": self.max_iterations,

            "convergence_curve": convergence_curve,

            "pre_refinement_fitness": original_best_fitness,

            "post_refinement_fitness": refined_fitness,

            "refinement_applied": refinement_applied,

            "refinement_statistics": refinement_statistics,

            "status": "success",
        }

        if capture_trace:

            return {
                "result": result,
                "trace": trace,
            }

        return result

    # =================================================
    # PUBLIC EXECUTION METHODS
    # =================================================

    def run(self):
        """
        Execute Hybrid MFO-GA using the original result format.
        """

        return self._execute(
            capture_trace=False
        )

    def run_with_trace(self):
        """
        Execute Hybrid MFO-GA and return actual
        algorithm snapshots for the Digital Twin.
        """

        return self._execute(
            capture_trace=True
        )
