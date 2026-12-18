
from config import (
    STORAGE_BUDGET_MB,
    WORKLOAD_DIR
)

from workload import read_workload
from optimizer import generate_candidates

from index_evaluator import (
    filter_candidates,
    evaluate_configuration
)

from db_manager import connect_db


# Calculate percentage cost reduction
def calculate_improvement(baseline, optimized):

    if baseline <= 0:
        return 0.0

    return (
        (baseline - optimized) / baseline
    ) * 100


# Select indexes using greedy optimization
def select_indexes(connection, queries):

    # Generate and filter candidates
    candidates = generate_candidates(queries)

    remaining = filter_candidates(
        connection, candidates
    )

    selected = []

    # Calculate initial baseline cost
    baseline = evaluate_configuration(
        connection, queries, []
    )

    baseline_cost = baseline["cost"]

    current_cost = baseline_cost
    current_storage = 0.0

    iteration = 1

    print(f"Candidates: {len(remaining)}")

    print(f"Storage budget: {STORAGE_BUDGET_MB} MB")

    print(f"Baseline cost: {baseline_cost:.2f}")

    # Continue while candidates are available
    while remaining:

        best_candidate = None
        best_result = None
        best_score = 0.0

        print(f"\nIteration {iteration}")

        # Evaluate every remaining candidate
        for candidate in remaining:

            # Add candidate to current configuration
            trial = selected + [candidate]

            result = evaluate_configuration(
                connection,
                queries,
                trial
            )

            # Check total storage constraint
            if result["storage_mb"] > STORAGE_BUDGET_MB:
                continue

            # Calculate marginal improvement
            benefit = current_cost - result["cost"]

            additional_storage = (
                result["storage_mb"] - current_storage
            )

            # Ignore unhelpful indexes
            if benefit <= 0:
                continue

            # Benefit per MB
            score = benefit / max(
                additional_storage, 0.000001
            )

            # Keep the best candidate
            if score > best_score:

                best_score = score

                best_candidate = candidate

                best_result = result

        # Stop if no beneficial index remains
        if best_candidate is None:

            print("No more beneficial indexes.")

            break

        # Add best index to selected configuration
        selected.append(best_candidate)

        remaining.remove(best_candidate)

        current_cost = best_result["cost"]

        current_storage = best_result["storage_mb"]

        table = best_candidate["table"]

        columns = ", ".join(
            best_candidate["columns"]
        )

        print(f"Selected: {table}({columns})")

        print(f"Current cost: {current_cost:.2f}")

        print(
            f"Storage used: "
            f"{current_storage:.4f} MB"
        )

        iteration += 1

    improvement = calculate_improvement(
        baseline_cost, current_cost
    )

    return {
        "indexes": selected,
        "baseline_cost": baseline_cost,
        "cost": current_cost,
        "storage_mb": current_storage,
        "improvement": improvement
    }


# Display final optimization results
def display_results(result):

    print("\n" + "=" * 60)
    print("OPTIMIZATION RESULTS")
    print("=" * 60)

    print(
        f"Baseline cost: "
        f"{result['baseline_cost']:.2f}"
    )

    print(
        f"Optimized cost: "
        f"{result['cost']:.2f}"
    )

    print(
        f"Cost reduction: "
        f"{result['improvement']:.2f}%"
    )

    print(
        f"Storage used: "
        f"{result['storage_mb']:.4f} MB"
    )

    print(
        "Selected indexes:",
        len(result["indexes"])
    )

    print("\nRECOMMENDED INDEXES")

    for candidate in result["indexes"]:

        table = candidate["table"]

        columns = ", ".join(
            candidate["columns"]
        )

        print(f"{table}({columns})")


# Test optimization
def main():

    connection = connect_db()

    try:

        queries = read_workload(
            WORKLOAD_DIR / "workload1.sql"
        )

        result = select_indexes(
            connection, queries
        )

        display_results(result)

    finally:

        connection.close()


if __name__ == "__main__":

    main()
