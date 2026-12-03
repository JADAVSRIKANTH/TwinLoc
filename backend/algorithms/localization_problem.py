
import math


class LocalizationProblem:
    """
    WSN localization objective based on measured
    sensor-to-anchor distances.
    """

    def __init__(
        self,
        sensor_nodes,
        anchor_nodes,
        communication_range,
        measured_distances,
    ):
        if measured_distances is None:
            raise ValueError("Measured distances are required.")

        self.sensor_nodes = sensor_nodes
        self.anchor_nodes = anchor_nodes
        self.communication_range = communication_range
        self.measured_distances = measured_distances

        self.anchor_lookup = {
            anchor["id"]: anchor
            for anchor in anchor_nodes
        }

    def euclidean_distance(self, p1, p2):
        return math.hypot(
            p1["x"] - p2["x"],
            p1["y"] - p2["y"],
        )

    def get_neighbors(self):
        neighbors = {}

        for sensor in self.sensor_nodes:
            sensor_id = sensor["id"]

            measurements = self.measured_distances.get(
                sensor_id,
                self.measured_distances.get(str(sensor_id), {}),
            )

            sensor_neighbors = []

            for anchor_id, distance in measurements.items():
                if anchor_id not in self.anchor_lookup:
                    continue

                sensor_neighbors.append({
                    "anchor_id": anchor_id,
                    "distance": float(distance),
                })

            neighbors[sensor_id] = sensor_neighbors

        return neighbors

    def compute_distance_matrix(self):
        return {
            sensor_id: {
                anchor_id: float(distance)
                for anchor_id, distance in measurements.items()
                if anchor_id in self.anchor_lookup
            }
            for sensor_id, measurements in self.measured_distances.items()
        }

    def fitness(self, estimated_positions):
        neighbors = self.get_neighbors()
        total_error = 0.0

        for sensor in self.sensor_nodes:
            sensor_id = sensor["id"]

            estimated_sensor = estimated_positions.get(
                sensor_id,
                estimated_positions.get(str(sensor_id)),
            )

            if estimated_sensor is None:
                continue

            for neighbor in neighbors.get(sensor_id, []):
                anchor = self.anchor_lookup[neighbor["anchor_id"]]

                measured_distance = neighbor["distance"]

                estimated_distance = self.euclidean_distance(
                    estimated_sensor,
                    anchor,
                )

                residual = measured_distance - estimated_distance
                total_error += residual ** 2

        return float(total_error)
