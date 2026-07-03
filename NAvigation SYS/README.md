# Smart Route Planner

A high-performance navigation routing system built in Python utilizing graph algorithms to compute shortest paths, travel times, and unweighted routes between cities.

## Features
- **Shortest Distance Route**: Uses Dijkstra's algorithm to find the route with the minimum total distance in kilometers.
- **Shortest Travel Time Route**: Uses Dijkstra's algorithm to calculate the fastest path based on distance and speed limits on road connections.
- **Fewest Stops Route**: Uses Breadth-First Search (BFS) to find the route containing the fewest stops (edges).
- **All Possible Routes**: Uses Depth-First Search (DFS) with backtracking to display all possible simple paths between cities, sorted by distance.
- **Interactive Console Dashboard**: Beautiful, color-coded interactive CLI to search routes, view map statistics, and edit city nodes/roads.
- **Data Persistence**: Graph state (cities and road connections) is loaded and saved dynamically using JSON.

## Project Structure
- `main.py`: Entry point to run the application.
- `src/graph.py`: Contains the `Graph` engine, representing the adjacency list and routing algorithms (Dijkstra, BFS, DFS).
- `src/planner_app.py`: Contains the CLI flow, input sanitization, and file-based persistence.
- `data/cities_graph.json`: Pre-loaded database of cities and connection paths.
- `tests/test_graph.py`: Automated unit tests testing graph functionality and route correctness.

## Requirements
- Python 3.x

## How to Run
To run the interactive planner application, execute:
```bash
py main.py
```
*(If `py` is not found, use `python main.py` or check your Python system installation)*

## Running Tests
To run unit tests and verify implementation correctness:
```bash
py -m unittest tests/test_graph.py
```
