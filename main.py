import subprocess
import sys


def run_script(script, args=None):
    cmd = [sys.executable, script]
    if args:
        cmd.extend(args)
    print(f"\nRunning: {' '.join(cmd)}\n")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"Error running {script}. Exiting.")
        sys.exit(result.returncode)


def main():
    print("CIS552 DB Benchmarking: Full Pipeline\n")
    # Cleanup existing CIS552 databases
    # run_script("db-cleanup.py")
    # 1. Normalize data
    run_script("db-normalizer.py")
    # 2. Load all data into MySQL
    run_script("mysql-loader.py", ["--all"])
    # 3. Run benchmarks
    run_script("benchmark-db.py")
    # 4. Visualize metrics
    run_script("metric_visualization.py")
    print("\nAll steps completed. Check output files for results.")


if __name__ == "__main__":
    main()
