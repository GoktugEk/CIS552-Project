import json
import matplotlib.pyplot as plt
import os

# Define metric files for each size and type
sizes = ["1MB", "10MB", "100MB"]
plain_files = [f"benchmark_metrics_CIS552_plain_{size}.json" for size in sizes]
normalized_files = [f"benchmark_metrics_CIS552_{size}.json" for size in sizes]


# Function to load metrics from a file
def load_metrics(filepath):
    with open(filepath, "r") as f:
        return json.load(f)


# Load all metrics
def load_all_metrics():
    metrics = {"plain": {}, "normalized": {}}
    for size, plain_file, norm_file in zip(sizes, plain_files, normalized_files):
        if os.path.exists(plain_file):
            metrics["plain"][size] = load_metrics(plain_file)
        if os.path.exists(norm_file):
            metrics["normalized"][size] = load_metrics(norm_file)
    return metrics


# Extract a list of metric names from one of the files
def get_metric_names(metrics):
    for db_type in metrics:
        for size in metrics[db_type]:
            return list(metrics[db_type][size].keys())
    return []


# Plot comparison for each metric
def plot_metrics(metrics):
    metric_names = get_metric_names(metrics)
    for metric in metric_names:
        plain_vals = [metrics["plain"][size][metric] for size in sizes]
        norm_vals = [metrics["normalized"][size][metric] for size in sizes]
        x = range(len(sizes))
        width = 0.35
        plt.figure(figsize=(8, 5))
        plt.bar([i - width / 2 for i in x], plain_vals, width, label="Denormalized")
        plt.bar([i + width / 2 for i in x], norm_vals, width, label="Normalized")
        plt.xticks(x, sizes)
        plt.xlabel("Database Size")
        plt.ylabel(metric.replace("_", " ").title())
        plt.title(f'{metric.replace("_", " ").title()} Comparison')
        plt.legend()
        plt.tight_layout()
        plt.show()


def plot_query_processing_times(metrics):
    # Use 'query_times' as the key based on the sample JSON
    key = "query_times"
    plt.figure(figsize=(10, 6))
    colors = ["tab:blue", "tab:green", "tab:purple"]
    styles = ["-", "--"]
    for db_type, label_prefix, style in [
        ("plain", "Denormalized", styles[0]),
        ("normalized", "Normalized", styles[1]),
    ]:
        for idx, size in enumerate(sizes):
            if size in metrics[db_type] and key in metrics[db_type][size]:
                times = metrics[db_type][size][key]
                plt.plot(
                    range(1, len(times) + 1),
                    times,
                    label=f"{label_prefix} {size}",
                    color=colors[idx],
                    linestyle=style,
                    marker="o",
                )
    plt.xlabel("Query Number")
    plt.ylabel("Processing Time (s)")
    plt.title("Query Processing Times for Normalized vs Denormalized Databases")
    plt.legend()
    plt.tight_layout()
    plt.show()


def plot_avg_query_times(metrics):
    key = "query_times"
    avg_times = {"plain": [], "normalized": []}
    for db_type in ["plain", "normalized"]:
        for size in sizes:
            if size in metrics[db_type] and key in metrics[db_type][size]:
                times = metrics[db_type][size][key]
                avg = sum(times) / len(times) if times else 0
                avg_times[db_type].append(avg)
            else:
                avg_times[db_type].append(None)
    plt.figure(figsize=(8, 5))
    plt.plot(sizes, avg_times["plain"], marker="o", linestyle="-", label="Denormalized")
    plt.plot(
        sizes, avg_times["normalized"], marker="o", linestyle="--", label="Normalized"
        )
    plt.xlabel("Database Size")
    plt.ylabel("Average Query Time (s)")
    plt.title("Average Query Processing Time vs Database Size")
    plt.legend()
    plt.tight_layout()
    plt.savefig("avg_query_times.png")


if __name__ == "__main__":
    metrics = load_all_metrics()
    plot_avg_query_times(metrics)
