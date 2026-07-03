import heapq
from collections import deque

class Graph:
    def __init__(self):
        # adjacency_list structure: 
        # { city_name: { neighbor_city: { "distance": float, "speed_limit": float } } }
        self.adjacency_list = {}

    def add_city(self, city_name: str) -> bool:
        """Adds a city to the graph if it doesn't exist."""
        city_name = city_name.strip()
        if not city_name:
            return False
        if city_name not in self.adjacency_list:
            self.adjacency_list[city_name] = {}
            return True
        return False

    def remove_city(self, city_name: str) -> bool:
        """Removes a city and all its connections from the graph."""
        city_name = city_name.strip()
        if city_name in self.adjacency_list:
            # Remove connection from neighbors
            neighbors = list(self.adjacency_list[city_name].keys())
            for neighbor in neighbors:
                if city_name in self.adjacency_list[neighbor]:
                    del self.adjacency_list[neighbor][city_name]
            # Delete city
            del self.adjacency_list[city_name]
            return True
        return False

    def add_connection(self, city1: str, city2: str, distance: float, speed_limit: float) -> bool:
        """Adds or updates a bidirectional connection between city1 and city2."""
        city1 = city1.strip()
        city2 = city2.strip()
        if not city1 or not city2 or city1 == city2:
            return False
        if distance <= 0 or speed_limit <= 0:
            return False

        # Ensure both cities exist
        self.add_city(city1)
        self.add_city(city2)

        # Add bidirectional connections
        self.adjacency_list[city1][city2] = {
            "distance": float(distance),
            "speed_limit": float(speed_limit)
        }
        self.adjacency_list[city2][city1] = {
            "distance": float(distance),
            "speed_limit": float(speed_limit)
        }
        return True

    def remove_connection(self, city1: str, city2: str) -> bool:
        """Removes a bidirectional connection between city1 and city2."""
        city1 = city1.strip()
        city2 = city2.strip()
        removed = False
        if city1 in self.adjacency_list and city2 in self.adjacency_list[city1]:
            del self.adjacency_list[city1][city2]
            removed = True
        if city2 in self.adjacency_list and city1 in self.adjacency_list[city2]:
            del self.adjacency_list[city2][city1]
            removed = True
        return removed

    def get_cities(self) -> list:
        """Returns a sorted list of all cities in the graph."""
        return sorted(list(self.adjacency_list.keys()))

    def get_connections(self) -> list:
        """Returns a list of unique connections in the graph."""
        connections = []
        seen = set()
        for u in self.adjacency_list:
            for v, info in self.adjacency_list[u].items():
                pair = tuple(sorted([u, v]))
                if pair not in seen:
                    seen.add(pair)
                    connections.append({
                        "from": u,
                        "to": v,
                        "distance": info["distance"],
                        "speed_limit": info["speed_limit"]
                    })
        return connections

    def shortest_path_dijkstra(self, start: str, end: str, optimize_by: str = "distance") -> dict:
        """
        Finds the shortest path between start and end cities using Dijkstra's algorithm.
        optimize_by can be "distance" (km) or "time" (hours).
        Returns a dict with {"path": list, "distance": float, "time": float} or None.
        """
        start = start.strip()
        end = end.strip()
        if start not in self.adjacency_list or end not in self.adjacency_list:
            return None

        # Min-heap element: (priority_cost, current_node, path_list, accumulated_distance, accumulated_time)
        pq = [(0.0, start, [start], 0.0, 0.0)]
        min_costs = {city: float('inf') for city in self.adjacency_list}
        min_costs[start] = 0.0

        while pq:
            cost, u, path, total_dist, total_time = heapq.heappop(pq)

            if u == end:
                return {
                    "path": path,
                    "distance": round(total_dist, 2),
                    "time": round(total_time, 2)
                }

            if cost > min_costs[u]:
                continue

            for v, info in self.adjacency_list[u].items():
                edge_dist = info["distance"]
                edge_speed = info["speed_limit"]
                edge_time = edge_dist / edge_speed if edge_speed > 0 else float('inf')

                edge_cost = edge_dist if optimize_by == "distance" else edge_time
                new_cost = cost + edge_cost

                if new_cost < min_costs[v]:
                    min_costs[v] = new_cost
                    new_path = path + [v]
                    new_dist = total_dist + edge_dist
                    new_time = total_time + edge_time
                    heapq.heappush(pq, (new_cost, v, new_path, new_dist, new_time))

        return None

    def shortest_path_bfs(self, start: str, end: str) -> dict:
        """
        Finds the path with the fewest stops (unweighted shortest path) between start and end.
        Returns a dict with {"path": list, "distance": float, "time": float} or None.
        """
        start = start.strip()
        end = end.strip()
        if start not in self.adjacency_list or end not in self.adjacency_list:
            return None

        if start == end:
            return {
                "path": [start],
                "distance": 0.0,
                "time": 0.0
            }

        # Queue elements: (current_node, path_list, accumulated_distance, accumulated_time)
        queue = deque([(start, [start], 0.0, 0.0)])
        visited = {start}

        while queue:
            u, path, total_dist, total_time = queue.popleft()

            for v, info in self.adjacency_list[u].items():
                if v not in visited:
                    edge_dist = info["distance"]
                    edge_speed = info["speed_limit"]
                    edge_time = edge_dist / edge_speed if edge_speed > 0 else 0.0

                    new_path = path + [v]
                    new_dist = total_dist + edge_dist
                    new_time = total_time + edge_time

                    if v == end:
                        return {
                            "path": new_path,
                            "distance": round(new_dist, 2),
                            "time": round(new_time, 2)
                        }

                    visited.add(v)
                    queue.append((v, new_path, new_dist, new_time))

        return None

    def find_all_paths_dfs(self, start: str, end: str) -> list:
        """
        Finds all simple paths (without cycles) between start and end.
        Returns a list of dicts: [{"path": list, "distance": float, "time": float}]
        """
        start = start.strip()
        end = end.strip()
        if start not in self.adjacency_list or end not in self.adjacency_list:
            return []

        paths = []

        def dfs(current, visited_set, path_so_far, total_dist, total_time):
            if current == end:
                paths.append({
                    "path": list(path_so_far),
                    "distance": round(total_dist, 2),
                    "time": round(total_time, 2)
                })
                return

            for neighbor, info in self.adjacency_list[current].items():
                if neighbor not in visited_set:
                    visited_set.add(neighbor)
                    edge_dist = info["distance"]
                    edge_speed = info["speed_limit"]
                    edge_time = edge_dist / edge_speed if edge_speed > 0 else 0.0

                    dfs(neighbor, visited_set, path_so_far + [neighbor], 
                        total_dist + edge_dist, total_time + edge_time)
                    visited_set.remove(neighbor)

        dfs(start, {start}, [start], 0.0, 0.0)
        # Sort paths by distance
        paths.sort(key=lambda x: x["distance"])
        return paths
