import sys
from src.planner_app import PlannerApp

def main():
    try:
        app = PlannerApp()
        app.run()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted by user. Exiting...")
        sys.exit(0)

if __name__ == "__main__":
    main()
