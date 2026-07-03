import os
import json
from src.graph import Graph

# ANSI colors and formatting
if os.name == 'nt':
    os.system('')  # Enable virtual terminal processing on Windows

RESET = "\033[0m"
BOLD = "\033[1m"
UNDERLINE = "\033[4m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"

class PlannerApp:
    def __init__(self, data_file: str = "data/cities_graph.json"):
        self.data_file = data_file
        self.graph = Graph()
        self.load_graph()

    def load_graph(self):
        """Loads cities and connections from the JSON data file."""
        if not os.path.exists(self.data_file):
            # Create directories if they do not exist
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            return

        try:
            with open(self.data_file, 'r') as f:
                data = json.load(f)

            for city in data.get("cities", []):
                self.graph.add_city(city)

            for conn in data.get("connections", []):
                self.graph.add_connection(
                    conn["from"],
                    conn["to"],
                    conn["distance"],
                    conn["speed_limit"]
                )
        except Exception as e:
            print(f"{RED}Error loading graph database: {e}{RESET}")

    def save_graph(self) -> bool:
        """Saves current cities and connections to the JSON data file."""
        try:
            data = {
                "cities": self.graph.get_cities(),
                "connections": self.graph.get_connections()
            }
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            with open(self.data_file, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"{RED}Error saving graph database: {e}{RESET}")
            return False

    def print_header(self):
        """Prints a styled header for the app."""
        os.system('cls' if os.name == 'nt' else 'clear')
        print(f"{CYAN}{BOLD}┌──────────────────────────────────────────────┐{RESET}")
        print(f"{CYAN}{BOLD}│            SMART ROUTE PLANNER               │{RESET}")
        print(f"{CYAN}{BOLD}│       Graph-Based Navigation System          │{RESET}")
        print(f"{CYAN}{BOLD}└──────────────────────────────────────────────┘{RESET}\n")

    def run(self):
        """Main application loop."""
        while True:
            self.print_header()
            print(f"{BOLD}Main Menu:{RESET}")
            print(f"  {CYAN}1.{RESET} Find Route between Cities")
            print(f"  {CYAN}2.{RESET} View Map (Cities & Roads)")
            print(f"  {CYAN}3.{RESET} Add New City")
            print(f"  {CYAN}4.{RESET} Add or Update Road")
            print(f"  {CYAN}5.{RESET} Remove City")
            print(f"  {CYAN}6.{RESET} Remove Road")
            print(f"  {CYAN}7.{RESET} Save Map Configuration")
            print(f"  {CYAN}8.{RESET} Exit")
            print()

            choice = input(f"{BOLD}Enter choice (1-8): {RESET}").strip()
            if choice == '1':
                self.handle_find_route()
            elif choice == '2':
                self.handle_view_map()
            elif choice == '3':
                self.handle_add_city()
            elif choice == '4':
                self.handle_add_road()
            elif choice == '5':
                self.handle_remove_city()
            elif choice == '6':
                self.handle_remove_road()
            elif choice == '7':
                if self.save_graph():
                    print(f"\n{GREEN}✓ Map configuration saved successfully!{RESET}")
                input(f"\nPress Enter to return to main menu...")
            elif choice == '8':
                self.save_graph()
                print(f"\n{GREEN}Thank you for using Smart Route Planner. Goodbye!{RESET}")
                break
            else:
                print(f"\n{RED}✗ Invalid choice. Please try again.{RESET}")
                input(f"\nPress Enter to return to main menu...")

    def handle_find_route(self):
        """Interactive route planning menu."""
        self.print_header()
        cities = self.graph.get_cities()
        if len(cities) < 2:
            print(f"{YELLOW}⚠ At least 2 cities are required to plan a route.{RESET}")
            input(f"\nPress Enter to return...")
            return

        print(f"{BOLD}Available Cities:{RESET}")
        for idx, city in enumerate(cities, 1):
            print(f"  {CYAN}{idx:2}.{RESET} {city}")
        print()

        # Input source
        source = self.prompt_city_selection("Select SOURCE city: ", cities)
        if not source: return

        # Input destination
        dest = self.prompt_city_selection("Select DESTINATION city: ", cities)
        if not dest: return

        if source == dest:
            print(f"\n{YELLOW}⚠ Source and Destination are the same city.{RESET}")
            input(f"\nPress Enter to return...")
            return

        # Choose pathfinding criterion
        print(f"\n{BOLD}Optimization Options:{RESET}")
        print(f"  {CYAN}1.{RESET} Shortest Distance (Dijkstra)")
        print(f"  {CYAN}2.{RESET} Shortest Travel Time (Dijkstra)")
        print(f"  {CYAN}3.{RESET} Fewest Stops (BFS)")
        print(f"  {CYAN}4.{RESET} Show All Possible Routes (DFS)")
        print()

        opt = input(f"{BOLD}Choose option (1-4): {RESET}").strip()
        
        self.print_header()
        print(f"Route from {BOLD}{GREEN}{source}{RESET} to {BOLD}{GREEN}{dest}{RESET}:\n")

        if opt == '1':
            res = self.graph.shortest_path_dijkstra(source, dest, optimize_by="distance")
            self.display_route_result(res, "Shortest Distance (Dijkstra)")
        elif opt == '2':
            res = self.graph.shortest_path_dijkstra(source, dest, optimize_by="time")
            self.display_route_result(res, "Shortest Travel Time (Dijkstra)")
        elif opt == '3':
            res = self.graph.shortest_path_bfs(source, dest)
            self.display_route_result(res, "Fewest Stops (BFS)")
        elif opt == '4':
            paths = self.graph.find_all_paths_dfs(source, dest)
            self.display_all_paths_dfs(paths)
        else:
            print(f"{RED}✗ Invalid option selection.{RESET}")

        input(f"\nPress Enter to return to main menu...")

    def prompt_city_selection(self, prompt_text: str, cities: list) -> str:
        """Prompts user to enter a city name or its list index."""
        while True:
            val = input(prompt_text).strip()
            if not val:
                return None
            
            # Check if index is typed
            if val.isdigit():
                idx = int(val) - 1
                if 0 <= idx < len(cities):
                    return cities[idx]
            
            # Check if name is typed directly (case-insensitive check)
            matched = [c for c in cities if c.lower() == val.lower()]
            if matched:
                return matched[0]
                
            print(f"{RED}✗ Invalid city. Please enter a valid name or number.{RESET}")

    def display_route_result(self, res: dict, method_name: str):
        """Displays the path, distance, and time results formatted beautifully."""
        if not res:
            print(f"{RED}✗ No route found between the selected cities.{RESET}")
            return

        print(f"{BOLD}{BLUE}--- {method_name} ---{RESET}")
        print(f"{BOLD}Shortest Path:{RESET}")
        
        # Displaying the path vertically as requested
        path = res["path"]
        for i, city in enumerate(path):
            print(f" {GREEN}{city}{RESET}")
            if i < len(path) - 1:
                # Add connection details if available
                u, v = path[i], path[i+1]
                edge_info = self.graph.adjacency_list[u][v]
                dist = edge_info["distance"]
                speed = edge_info["speed_limit"]
                print(f"  {YELLOW}↓ {RESET}({dist} km @ {speed} km/h)")
        
        print()
        dist_km = res["distance"]
        time_hours = res["time"]
        time_mins = round(time_hours * 60, 1)

        print(f"{BOLD}Distance = {RESET}{dist_km} km")
        print(f"{BOLD}Time Taken = {RESET}{time_hours} hours ({time_mins} mins)")

    def display_all_paths_dfs(self, paths: list):
        """Displays all routes computed by DFS."""
        if not paths:
            print(f"{RED}✗ No paths found.{RESET}")
            return

        print(f"{BOLD}{BLUE}--- All Possible Routes (DFS) ---{RESET}")
        print(f"Found {len(paths)} simple paths (sorted by distance):\n")

        for idx, path_dict in enumerate(paths, 1):
            path = path_dict["path"]
            dist = path_dict["distance"]
            time_hours = path_dict["time"]
            time_mins = round(time_hours * 60, 1)
            
            path_str = f" → ".join([f"{GREEN}{c}{RESET}" for c in path])
            print(f" {BOLD}{idx:2}.{RESET} {path_str}")
            print(f"     Distance: {dist} km | Travel Time: {time_hours} hrs ({time_mins} mins)")
            print(f"     Stops: {len(path) - 2}\n")

    def handle_view_map(self):
        """Displays the entire graph structure."""
        self.print_header()
        cities = self.graph.get_cities()
        if not cities:
            print(f"{YELLOW}⚠ Map is currently empty. Add cities and roads.{RESET}")
            input(f"\nPress Enter to return...")
            return

        print(f"{BOLD}Current Map Database:{RESET}")
        print(f"Total Cities: {len(cities)}")
        connections = self.graph.get_connections()
        print(f"Total Roads (Connections): {len(connections)}\n")

        print(f"{BOLD}City Connections:{RESET}")
        for city in cities:
            neighbors = self.graph.adjacency_list[city]
            if not neighbors:
                print(f"  * {BOLD}{GREEN}{city}{RESET} -> {YELLOW}(No connections){RESET}")
            else:
                conn_strs = []
                for n, info in neighbors.items():
                    conn_strs.append(f"{n} ({info['distance']} km @ {info['speed_limit']} km/h)")
                print(f"  * {BOLD}{GREEN}{city}{RESET} -> {', '.join(conn_strs)}")
                
        input(f"\nPress Enter to return...")

    def handle_add_city(self):
        """Interactive tool to add a city."""
        self.print_header()
        print(f"{BOLD}Add New City:{RESET}")
        city_name = input("Enter city name (or leave empty to cancel): ").strip()
        if not city_name:
            return

        if self.graph.add_city(city_name):
            print(f"\n{GREEN}✓ City '{city_name}' added successfully.{RESET}")
        else:
            print(f"\n{YELLOW}⚠ City '{city_name}' already exists in map.{RESET}")
        input(f"\nPress Enter to return...")

    def handle_add_road(self):
        """Interactive tool to add or update a connection."""
        self.print_header()
        cities = self.graph.get_cities()
        print(f"{BOLD}Add or Update Road Connection:{RESET}")
        
        city1 = input("Enter City 1 name: ").strip()
        if not city1: return
        
        city2 = input("Enter City 2 name: ").strip()
        if not city2: return

        if city1.lower() == city2.lower():
            print(f"\n{RED}✗ Cannot connect a city to itself.{RESET}")
            input(f"\nPress Enter to return...")
            return

        # Input distance
        try:
            distance_str = input("Enter distance (in km): ").strip()
            if not distance_str: return
            distance = float(distance_str)
            if distance <= 0:
                raise ValueError
        except ValueError:
            print(f"\n{RED}✗ Distance must be a positive number.{RESET}")
            input(f"\nPress Enter to return...")
            return

        # Input speed limit
        try:
            speed_str = input("Enter speed limit (in km/h): ").strip()
            if not speed_str: return
            speed_limit = float(speed_str)
            if speed_limit <= 0:
                raise ValueError
        except ValueError:
            print(f"\n{RED}✗ Speed limit must be a positive number.{RESET}")
            input(f"\nPress Enter to return...")
            return

        if self.graph.add_connection(city1, city2, distance, speed_limit):
            print(f"\n{GREEN}✓ Road connection between '{city1}' and '{city2}' established successfully.{RESET}")
        else:
            print(f"\n{RED}✗ Failed to add connection. Check inputs.{RESET}")
        input(f"\nPress Enter to return...")

    def handle_remove_city(self):
        """Interactive tool to remove a city."""
        self.print_header()
        cities = self.graph.get_cities()
        if not cities:
            print(f"{YELLOW}⚠ No cities to remove.{RESET}")
            input(f"\nPress Enter to return...")
            return

        print(f"{BOLD}Remove City:{RESET}")
        for idx, city in enumerate(cities, 1):
            print(f"  {CYAN}{idx:2}.{RESET} {city}")
        print()

        city_to_remove = self.prompt_city_selection("Select city to remove (name or number): ", cities)
        if not city_to_remove: return

        confirm = input(f"Are you sure you want to remove '{city_to_remove}' and all its roads? (y/n): ").strip().lower()
        if confirm == 'y':
            if self.graph.remove_city(city_to_remove):
                print(f"\n{GREEN}✓ City '{city_to_remove}' and its connections removed successfully.{RESET}")
            else:
                print(f"\n{RED}✗ Failed to remove city.{RESET}")
        else:
            print(f"\n{YELLOW}Cancelled.{RESET}")
        input(f"\nPress Enter to return...")

    def handle_remove_road(self):
        """Interactive tool to remove a road connection."""
        self.print_header()
        connections = self.graph.get_connections()
        if not connections:
            print(f"{YELLOW}⚠ No road connections to remove.{RESET}")
            input(f"\nPress Enter to return...")
            return

        print(f"{BOLD}Remove Road Connection:{RESET}")
        for idx, conn in enumerate(connections, 1):
            print(f"  {CYAN}{idx:2}.{RESET} {conn['from']} <-> {conn['to']} ({conn['distance']} km)")
        print()

        choice = input("Select road connection to remove (number): ").strip()
        if not choice.isdigit():
            print(f"\n{RED}✗ Invalid input. Must be a number.{RESET}")
            input(f"\nPress Enter to return...")
            return

        idx = int(choice) - 1
        if 0 <= idx < len(connections):
            conn = connections[idx]
            city1, city2 = conn["from"], conn["to"]
            confirm = input(f"Are you sure you want to remove the road between '{city1}' and '{city2}'? (y/n): ").strip().lower()
            if confirm == 'y':
                if self.graph.remove_connection(city1, city2):
                    print(f"\n{GREEN}✓ Road between '{city1}' and '{city2}' removed successfully.{RESET}")
                else:
                    print(f"\n{RED}✗ Failed to remove road.{RESET}")
            else:
                print(f"\n{YELLOW}Cancelled.{RESET}")
        else:
            print(f"\n{RED}✗ Selection out of range.{RESET}")

        input(f"\nPress Enter to return...")
