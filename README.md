# CIS552 DB Benchmarking

This project benchmarks normalized and denormalized MySQL database schemas using assignment dataset on salary tracking. It includes data normalization, MySQL loading, benchmarking, and metric visualization.

## Prerequisites

- **Python 3.11+** (required by `pyproject.toml`)
- **uv** (for Python package management)
- **MySQL Server** (running locally or accessible remotely)
- **MySQL user credentials** (default: `root`/`rootadmin123`, but you can use your own)
- **MySQL client tools** (optional, for manual inspection)

## Setup

1. **Clone the repository** and navigate to the project directory.

2. **Install uv and sync dependencies**:

   ```sh
   brew install uv (curl -LsSf https://astral.sh/uv/install.sh | less for ubuntu)
   uv sync (inside project directory)
   ```
3. **Ensure MySQL server is running** and you have access credentials.

## Datasets
This project uses assignment's data file located in the `data/` directory in the project root. Please download and place the `salary_tracker_*.csv` files there before running the pipeline.

## Running the Full Pipeline

The main entry point is `main.py`, which automates the entire process:

```sh
uv run main.py
```
This script will sequentially run the following steps:

### 1. Database Cleanup (`db-cleanup.py`) (Disabled by default, can be commented out in `main.py`)

- **Prompts for MySQL username** (default: `root`)
- **Prompts for MySQL password**
- Drops all databases with `CIS552` in their name.
- **If no such databases exist, it will notify you.**

### 2. Data Normalization (`db-normalizer.py`)

- No user input required.
- Reads all `salary_tracker_*.csv` files in the `data/` directory.
- Outputs normalized CSVs into `data/normalized_*` folders.

### 3. MySQL Data Loading (`mysql-loader.py --all`)

- **Prompts for MySQL host** (default: `localhost`)
- **Prompts for MySQL user** (default: `root`)
- **Prompts for MySQL password**
- Loads all normalized and denormalized CSVs into new MySQL databases.
- **No further prompts if `--all` is used.**

### 4. Benchmarking (`benchmark-db.py`)

- **Prompts for MySQL host** (default: `localhost`)
- **Prompts for MySQL user** (default: `root`)
- **Prompts for MySQL password** (default: `rootadmin123`)
- Runs a set of SQL queries on each database and records metrics.
- Saves results as `benchmark_metrics_*.json` files.

### 5. Metric Visualization (`metric_visualization.py`)

- No user input required.
- Reads the generated JSON metric files.
- Produces plots and saves `avg_query_times.png` in the project root.

## Output

- **Normalized CSVs:** in `data/normalized_*` directories.
- **MySQL Databases:** created for each dataset variant.
- **Benchmark Metrics:** as JSON files in the project root.
- **Plots:** `avg_query_times.png` and other visualizations.

## Notes

- All scripts are designed to be run from the project root directory.
- If you want to run any step individually, you can execute the corresponding script directly with the command `uv run script_name.py`. 
- The scripts will prompt for MySQL credentials as needed. Default values are provided, but you can enter your own.
- Ensure your MySQL user has privileges to create and drop databases.

### Normalized Database Schema

The normalized schema consists of the following tables:
- `employees`
- `departments`
- `salaries`
- `titles`
- `dept_emp`

The schema visual is available ![here](normalized_schema.png).

### Metric Results

The results are available at ![here](avg_query_times.png).