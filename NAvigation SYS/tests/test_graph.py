import unittest
from src.graph import Graph

class TestGraph(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()

    def test_add_and_remove_city(self):
        # Initial empty
        self.assertEqual(self.graph.get_cities(), [])
        
        # Add cities
        self.assertTrue(self.graph.add_city("Hyderabad"))
        self.assertTrue(self.graph.add_city("Secunderabad"))
        # Adding duplicate should return False
        self.assertFalse(self.graph.add_city("Hyderabad"))
        
        self.assertEqual(self.graph.get_cities(), ["Hyderabad", "Secunderabad"])
        
        # Remove city
        self.assertTrue(self.graph.remove_city("Hyderabad"))
        self.assertEqual(self.graph.get_cities(), ["Secunderabad"])
        self.assertFalse(self.graph.remove_city("Hyderabad"))

    def test_add_and_remove_connection(self):
        self.graph.add_city("Hyderabad")
        self.graph.add_city("Secunderabad")
        
        # Add connection
        self.assertTrue(self.graph.add_connection("Hyderabad", "Secunderabad", 10.0, 40.0))
        
        # Verify connection exists
        connections = self.graph.get_connections()
        self.assertEqual(len(connections), 1)
        self.assertEqual(connections[0]["from"], "Hyderabad")
        self.assertEqual(connections[0]["to"], "Secunderabad")
        self.assertEqual(connections[0]["distance"], 10.0)
        self.assertEqual(connections[0]["speed_limit"], 40.0)
        
        # Verify neighbors
        self.assertIn("Secunderabad", self.graph.adjacency_list["Hyderabad"])
        self.assertIn("Hyderabad", self.graph.adjacency_list["Secunderabad"])
        
        # Remove connection
        self.assertTrue(self.graph.remove_connection("Hyderabad", "Secunderabad"))
        self.assertEqual(self.graph.get_connections(), [])

    def test_pathfinding_algorithms(self):
        # Construct graph:
        # Hyderabad --- 10 km @ 40 km/h ---> Secunderabad --- 5 km @ 30 km/h ---> Miyapur
        # Hyderabad ------------------------ 20 km @ 80 km/h ------------------> Miyapur
        self.graph.add_connection("Hyderabad", "Secunderabad", 10.0, 40.0)
        self.graph.add_connection("Secunderabad", "Miyapur", 5.0, 30.0)
        self.graph.add_connection("Hyderabad", "Miyapur", 20.0, 80.0)

        # 1. Dijkstra by Distance:
        # Hyderabad -> Secunderabad -> Miyapur (15.0 km) is shorter than Hyderabad -> Miyapur (20.0 km)
        res_dist = self.graph.shortest_path_dijkstra("Hyderabad", "Miyapur", optimize_by="distance")
        self.assertIsNotNone(res_dist)
        self.assertEqual(res_dist["path"], ["Hyderabad", "Secunderabad", "Miyapur"])
        self.assertEqual(res_dist["distance"], 15.0)
        # Time = 10/40 + 5/30 = 0.25 + 0.1667 = 0.4167 hours -> 0.42 rounded
        self.assertEqual(res_dist["time"], 0.42)

        # 2. Dijkstra by Time:
        # Hyderabad -> Miyapur takes 20/80 = 0.25 hours.
        # Hyderabad -> Secunderabad -> Miyapur takes 0.417 hours.
        # Shortest time path should be Hyderabad -> Miyapur
        res_time = self.graph.shortest_path_dijkstra("Hyderabad", "Miyapur", optimize_by="time")
        self.assertIsNotNone(res_time)
        self.assertEqual(res_time["path"], ["Hyderabad", "Miyapur"])
        self.assertEqual(res_time["distance"], 20.0)
        self.assertEqual(res_time["time"], 0.25)

        # 3. BFS by Stops:
        # Fewest stops path should be Hyderabad -> Miyapur (1 edge/stop)
        res_bfs = self.graph.shortest_path_bfs("Hyderabad", "Miyapur")
        self.assertIsNotNone(res_bfs)
        self.assertEqual(res_bfs["path"], ["Hyderabad", "Miyapur"])
        self.assertEqual(res_bfs["distance"], 20.0)
        self.assertEqual(res_bfs["time"], 0.25)

        # 4. DFS for All Paths:
        # Should return both routes
        all_paths = self.graph.find_all_paths_dfs("Hyderabad", "Miyapur")
        self.assertEqual(len(all_paths), 2)
        # Sorted by distance
        self.assertEqual(all_paths[0]["path"], ["Hyderabad", "Secunderabad", "Miyapur"])
        self.assertEqual(all_paths[1]["path"], ["Hyderabad", "Miyapur"])

if __name__ == "__main__":
    unittest.main()
