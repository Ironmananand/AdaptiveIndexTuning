
import csv
import json
import statistics

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from config import (
    WORKLOAD_DIR,
    RESULTS_DIR,
    REPETITIONS
)

from db_manager import connect_db
from workload import read_workload

from greedy import (
    select_indexes,
    calculate_improvement
)

from adaptive import adapt_indexes

from index_evaluator import (
    create_index,
    get_index_size
)


# Measure actual execution time of one query
def measure_query(connection, query):

    times = []
    costs = []

    command = (
        "EXPLAIN (ANALYZE, FORMAT JSON) " + query
    )

    with connection.cursor() as cursor:

        # Warm-up execution
        cursor.execute(command)
        cursor.fetchone()

        # Repeated measurements
        for _ in range(REPETITIONS):

            cursor.execute(command)

            result = cursor.fetchone()[0]

            if isinstance(result, str):
                result = json.loads(result)

            result = result[0]

            times.append(
                float(result["Execution Time"])
            )

            costs.append(
                float(result["Plan"]["Total Cost"])
            )

    return (
        statistics.median(times),
        statistics.median(costs)
    )


# Measure performance of an entire workload
def benchmark_configuration(
    connection,
    queries,
    indexes,
    label
):

    print(f"\nBenchmarking: {label}")

    index_names = []

    try:

        # Create recommended indexes temporarily
        for candidate in indexes:

            name = create_index(
                connection, candidate
            )

            index_names.append(name)

        total_time = 0.0
        total_cost = 0.0

        # Execute workload
        for query in queries:

            execution_time, plan_cost = measure_query(
                connection,
                query["sql"]
            )

            total_time += execution_time

            total_cost += plan_cost

        # Measure index storage
        storage = sum(
            get_index_size(connection, name)
            for name in index_names
        )

        result = {
            "configuration": label,
            "query_count": len(queries),
            "index_count": len(indexes),
            "storage_mb": storage,
            "execution_time_ms": total_time,
            "plan_cost": total_cost
        }

        print(f"Execution time: {total_time:.2f} ms")

        print(f"Plan cost: {total_cost:.2f}")

        print(f"Index storage: {storage:.4f} MB")

        return result

    finally:

        # Remove experimental indexes
        connection.rollback()


# Save benchmark results to CSV
def save_results(results):

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = RESULTS_DIR / "benchmark_results.csv"

    fieldnames = [
        "configuration",
        "query_count",
        "index_count",
        "storage_mb",
        "execution_time_ms",
        "plan_cost"
    ]

    with open(
        file_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        writer.writerows(results)

    print(f"\nResults saved: {file_path}")


# Generate performance comparison graphs
def save_graphs(results):

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    fig, axes = plt.subplots(
        1, 2,
        figsize=(12, 5)
    )

    groups = [
        (
            results[:2],
            ["Baseline", "Recommended"],
            "Initial Workload"
        ),
        (
            results[2:],
            ["Baseline", "Old indexes", "Adapted"],
            "Changed Workload"
        )
    ]

    colors = [
        "#94a3b8",
        "#2563eb",
        "#16a34a"
    ]

    for ax, (group, labels, title) in zip(
        axes, groups
    ):

        times = [
            result["execution_time_ms"]
            for result in group
        ]

        bars = ax.bar(
            labels,
            times,
            color=colors[:len(times)]
        )

        ax.set_title(title)

        ax.set_ylabel("Execution Time (ms)")

        ax.set_ylim(
            0, max(times) * 1.2 + 1
        )

        ax.grid(
            axis="y",
            alpha=0.25
        )

        ax.set_axisbelow(True)

        for bar, value in zip(bars, times):

            ax.annotate(
                f"{value:.2f}",
                (
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height()
                ),
                ha="center",
                va="bottom"
            )

    fig.suptitle(
        "Adaptive Index Tuning - Performance Comparison"
    )

    fig.tight_layout()

    file_path = RESULTS_DIR / "performance_comparison.png"

    fig.savefig(
        file_path,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(f"Graph saved: {file_path}")


# Execute the complete project
def main():

    connection = connect_db()

    try:

        initial = read_workload(
            WORKLOAD_DIR / "workload1.sql"
        )

        changed = read_workload(
            WORKLOAD_DIR / "workload2.sql"
        )

        # Optimize initial workload
        print("\nINITIAL WORKLOAD OPTIMIZATION")

        initial_result = select_indexes(
            connection, initial
        )

        # Optimize changed workload
        print("\nADAPTIVE INDEX TUNING")

        adapted_result = adapt_indexes(
            connection,
            initial,
            changed,
            initial_result
        )

        old_indexes = initial_result["indexes"]

        adapted_indexes = adapted_result["indexes"]

        # Initial workload benchmarks
        initial_baseline = benchmark_configuration(
            connection,
            initial,
            [],
            "Initial - Baseline"
        )

        initial_optimized = benchmark_configuration(
            connection,
            initial,
            old_indexes,
            "Initial - Recommended"
        )

        # Changed workload benchmarks
        changed_baseline = benchmark_configuration(
            connection,
            changed,
            [],
            "Changed - Baseline"
        )

        changed_old = benchmark_configuration(
            connection,
            changed,
            old_indexes,
            "Changed - Old Indexes"
        )

        changed_adapted = benchmark_configuration(
            connection,
            changed,
            adapted_indexes,
            "Changed - Adapted Indexes"
        )

        results = [
            initial_baseline,
            initial_optimized,
            changed_baseline,
            changed_old,
            changed_adapted
        ]

        # Calculate actual performance improvements
        initial_improvement = calculate_improvement(
            initial_baseline["execution_time_ms"],
            initial_optimized["execution_time_ms"]
        )

        changed_improvement = calculate_improvement(
            changed_baseline["execution_time_ms"],
            changed_adapted["execution_time_ms"]
        )

        adaptation_improvement = calculate_improvement(
            changed_old["execution_time_ms"],
            changed_adapted["execution_time_ms"]
        )

        # Display final summary
        print("\n" + "=" * 60)
        print("FINAL EXPERIMENT RESULTS")
        print("=" * 60)

        print(
            f"Initial workload improvement: "
            f"{initial_improvement:.2f}%"
        )

        print(
            f"Changed workload improvement: "
            f"{changed_improvement:.2f}%"
        )

        print(
            f"Improvement due to adaptation: "
            f"{adaptation_improvement:.2f}%"
        )

        print(
            f"Workload drift: "
            f"{adapted_result['drift']:.2f}%"
        )

        print(
            f"Adaptation decision: "
            f"{adapted_result['decision']}"
        )

        print(
            f"Initial selected indexes: "
            f"{len(old_indexes)}"
        )

        print(
            f"Final selected indexes: "
            f"{len(adapted_indexes)}"
        )

        save_results(results)

        save_graphs(results)

        print("\nExperiment completed successfully!")

    finally:

        connection.close()


if __name__ == "__main__":

    main()
