
import random
import math
import copy

from algorithms.base_algorithm import BaseLocalizationAlgorithm
from algorithms.localization_problem import LocalizationProblem
from algorithms.population import Population


class MFO(BaseLocalizationAlgorithm):
    """
    Moth-Flame Optimization (MFO)
    for Wireless Sensor Network Localization.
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

        self.problem = LocalizationProblem(
            sensor_nodes,
            anchor_nodes,
            communication_range,
            measured_distances,
        )

    def sort_flames(self, evaluated_population):
        """
        Sort moths according to fitness.
        Lower fitness is better.
        """

        return sorted(
            evaluated_population,
            key=lambda moth: moth["fitness"]
        )

    def calculate_flame_count(self, iteration):
        """
        Number of flames decreases gradually.
        """

        flame_count = round(
            self.population_size -
            iteration * (
                (self.population_size - 1)
                / self.max_iterations
            )
        )

        return max(1, flame_count)

    def update_positions(
        self,
        population,
        flames,
        flame_count,
        a,
        movement_metadata=None,
    ):
        """
        Update moth positions using the spiral equation.
        """

        b = 1
        new_population = []

        for i, moth in enumerate(population):

            flame_index = min(i, flame_count - 1)
            flame = flames[flame_index]["position"]

            new_moth = {}
            sensor_parameters = {}

            for sensor in self.sensor_nodes:

                sensor_id = sensor["id"]

                current = moth[sensor_id]
                target = flame[sensor_id]

                t = random.uniform(a, 1)

                dx = abs(target["x"] - current["x"])
                dy = abs(target["y"] - current["y"])

                new_x = (
                    dx *
                    math.exp(b * t) *
                    math.cos(2 * math.pi * t)
                    + target["x"]
                )

                new_y = (
                    dy *
                    math.exp(b * t) *
                    math.cos(2 * math.pi * t)
                    + target["y"]
                )

                new_moth[sensor_id] = {
                    "x": new_x,
                    "y": new_y,
                }

                # Record the actual random spiral parameter only when
                # trace capture is requested. No additional random calls.
                if movement_metadata is not None:
                    sensor_parameters[str(sensor_id)] = t

            if movement_metadata is not None:
                movement_metadata.append({
                    "moth_index": i,
                    "flame_index": flame_index,
                    # Preserve the exact candidate and flame used by this
                    # update, before the population is re-ranked.
                    "source_position": copy.deepcopy(moth),
                    "flame_position": copy.deepcopy(flame),
                    "spiral_parameters": sensor_parameters,
                })

            new_population.append(new_moth)

        return new_population

    def calculate_a(self, iteration):
        """
        Adaptive parameter that decreases linearly from -1 to -2.
        """

        return -1 - (iteration / self.max_iterations)

    def create_snapshot(
        self,
        iteration,
        phase,
        operation,
        population,
        best_flame,
        flame_count,
        a,
        convergence_curve,
        details=None,
    ):
        """
        Create a trace snapshot containing actual algorithm data.
        """

        return {
            "iteration": iteration,
            "phase": phase,
            "operation": operation,
            "population": copy.deepcopy(population),
            "best_fitness": best_flame["fitness"],
            "best_position": copy.deepcopy(
                best_flame["position"]
            ),
            "population_size": self.population_size,
            "flame_count": flame_count,
            "a": a,
            "convergence": list(convergence_curve),
            "details": details or {},
        }

    def _execute(self, capture_trace=False):
        """
        Internal MFO execution.

        capture_trace=False:
            Executes the original algorithm without storing snapshots.

        capture_trace=True:
            Records actual MFO population states at each phase.
        """

        # Initialize population
        population = Population.initialize(
            sensor_nodes=self.sensor_nodes,
            population_size=self.population_size,
            network_width=self.network_width,
            network_height=self.network_height,
        )

        best_flame = None
        convergence_curve = []
        trace = []

        for iteration in range(self.max_iterations):

            iteration_number = iteration + 1

            # Adaptive parameter
            a = self.calculate_a(iteration)

            # Evaluate current population
            evaluated_population = Population.evaluate(
                population,
                self.problem,
            )

            # Sort flames
            flames = self.sort_flames(evaluated_population)

            # Update global best
            if (
                best_flame is None or
                flames[0]["fitness"] < best_flame["fitness"]
            ):
                best_flame = copy.deepcopy(flames[0])

            # Store convergence
            convergence_curve.append(flames[0]["fitness"])

            # Calculate current flame count
            flame_count = self.calculate_flame_count(iteration)

            # Record actual evaluated population
            if capture_trace:
                trace.append(
                    self.create_snapshot(
                        iteration=iteration_number,
                        phase="evaluation",
                        operation="Population Evaluation and Flame Ranking",
                        population=evaluated_population,
                        best_flame=best_flame,
                        flame_count=flame_count,
                        a=a,
                        convergence_curve=convergence_curve,
                        details={
                            "evaluated_moths": len(evaluated_population),
                            "best_iteration_fitness": flames[0]["fitness"],
                            "flame_count": flame_count,
                            "adaptive_parameter": a,
                            "ranking": "Ascending fitness",
                        },
                    )
                )

            # Update moth positions using spiral equation
            movement_metadata = [] if capture_trace else None

            updated_population = self.update_positions(
                population,
                flames,
                flame_count,
                a,
                movement_metadata=movement_metadata,
            )

            # Keep moths inside search space
            updated_population = Population.boundary_check(
                updated_population,
                self.network_width,
                self.network_height,
            )

            # Store each moth's actual post-boundary position against its
            # original index. This remains correct even after fitness sorting
            # and elitism reorder the evaluated population below.
            if capture_trace:
                for moth_metadata, updated_moth in zip(
                    movement_metadata,
                    updated_population,
                ):
                    moth_metadata["updated_position"] = copy.deepcopy(
                        updated_moth
                    )

            # Evaluate updated population
            evaluated_population = Population.evaluate(
                updated_population,
                self.problem,
            )

            # Sort updated population
            evaluated_population = self.sort_flames(
                evaluated_population
            )

            # Preserve improvements discovered by the spiral update.
            # This check must happen before elitism and before the next
            # iteration; otherwise an improvement found in the final
            # iteration could be lost when the algorithm returns.
            if evaluated_population[0]["fitness"] < best_flame["fitness"]:
                best_flame = copy.deepcopy(evaluated_population[0])

            # Record the global best-so-far fitness for this completed
            # iteration, including improvements from the spiral update.
            # The curve therefore remains non-increasing.
            convergence_curve[-1] = best_flame["fitness"]

            # Elitism
            elitism_applied = False

            if best_flame["fitness"] < evaluated_population[-1]["fitness"]:
                evaluated_population[-1] = copy.deepcopy(best_flame)
                elitism_applied = True

            # Prepare population for next iteration
            population = [
                moth["position"]
                for moth in evaluated_population
            ]

            # Record actual updated population
            if capture_trace:
                trace.append(
                    self.create_snapshot(
                        iteration=iteration_number,
                        phase="spiral_update",
                        operation="Moth Spiral Position Update and Elitism",
                        population=evaluated_population,
                        best_flame=best_flame,
                        flame_count=flame_count,
                        a=a,
                        convergence_curve=convergence_curve,
                        details={
                            "updated_moths": len(updated_population),
                            "flame_count": flame_count,
                            "adaptive_parameter": a,
                            "spiral_constant_b": 1,
                            "spiral_equation": (
                                "D * exp(b*t) * cos(2*pi*t) + Flame"
                            ),
                            "boundary_check": True,
                            "elitism_applied": elitism_applied,
                            "moth_flame_assignments": movement_metadata,
                        },
                    )
                )

        result = {
            "algorithm": "MFO",
            "best_fitness": best_flame["fitness"],
            "best_position": best_flame["position"],
            "localized_nodes": len(best_flame["position"]),
            "population_size": self.population_size,
            "iterations": self.max_iterations,
            "convergence_curve": convergence_curve,
            "status": "success",
        }

        if capture_trace:
            return {
                "result": result,
                "trace": trace,
            }

        return result

    def run(self):
        """
        Execute MFO using the original result format.
        """

        return self._execute(capture_trace=False)

    def run_with_trace(self):
        """
        Execute MFO and return iteration-by-iteration snapshots.
        """

        return self._execute(capture_trace=True)
