
from collections import Counter

from config import (
    WORKLOAD_DIR,
    STORAGE_BUDGET_MB
)

from workload import read_workload

from greedy import (
    select_indexes,
    display_results,
    calculate_improvement
)

from index_evaluator import evaluate_configuration

from db_manager import connect_db


# Minimum improvement required for adaptation
MIN_IMPROVEMENT = 1.0


# Create a structural signature of a query
def query_signature(query):

    return (
        tuple(sorted(query["tables"])),
        tuple(sorted(query["where_columns"])),
        tuple(sorted(query["join_columns"])),
        tuple(sorted(query["order_columns"])),
        tuple(sorted(query["group_columns"]))
    )


# Calculate structural workload drift
def calculate_workload_drift(old_queries, new_queries):

    old_patterns = Counter(
        query_signature(query)
        for query in old_queries
    )

    new_patterns = Counter(
        query_signature(query)
        for query in new_queries
    )

    intersection = sum(
        (old_patterns & new_patterns).values()
    )

    union = sum(
        (old_patterns | new_patterns).values()
    )

    if union == 0:
        return 0.0

    return (1 - intersection / union) * 100


# Represent an index using its table and columns
def index_key(candidate):

    return (
        candidate["table"],
        tuple(candidate["columns"])
    )


# Compare two index configurations
def compare_indexes(old_indexes, new_indexes):

    old_set = {
        index_key(index)
        for index in old_indexes
    }

    new_set = {
        index_key(index)
        for index in new_indexes
    }

    return {
        "added": sorted(new_set - old_set),
        "removed": sorted(old_set - new_set),
        "retained": sorted(old_set & new_set)
    }


# Display changes in index configuration
def display_changes(changes):

    for category in [
        "added",
        "removed",
        "retained"
    ]:

        print(f"\n{category.upper()} INDEXES")

        if not changes[category]:
            print("None")

        for table, columns in changes[category]:

            print(
                f"{table}({', '.join(columns)})"
            )


# Adapt indexes to the changed workload
def adapt_indexes(
    connection,
    old_queries,
    new_queries,
    previous_result
):

    # Measure change in workload structure
    drift = calculate_workload_drift(
        old_queries, new_queries
    )

    print(f"\nWorkload drift: {drift:.2f}%")

    old_indexes = previous_result["indexes"]

    # Evaluate old indexes on the new workload
    old_evaluation = evaluate_configuration(
        connection,
        new_queries,
        old_indexes
    )

    # Generate optimized configuration
    # for the new workload
    proposed = select_indexes(
        connection, new_queries
    )

    old_cost = old_evaluation["cost"]

    new_cost = proposed["cost"]

    improvement = calculate_improvement(
        old_cost, new_cost
    )

    print("\nADAPTATION ANALYSIS")

    print(f"Old configuration cost: {old_cost:.2f}")

    print(f"Proposed configuration cost: {new_cost:.2f}")

    print(f"Possible improvement: {improvement:.2f}%")

    # Decide whether adaptation is worthwhile
    if (
        improvement >= MIN_IMPROVEMENT
        or old_evaluation["storage_mb"] > STORAGE_BUDGET_MB
    ):

        final_indexes = proposed["indexes"]

        final_cost = proposed["cost"]

        final_storage = proposed["storage_mb"]

        decision = "ADAPTED"

    else:

        final_indexes = old_indexes

        final_cost = old_cost

        final_storage = old_evaluation["storage_mb"]

        decision = "RETAINED OLD CONFIGURATION"

    changes = compare_indexes(
        old_indexes, final_indexes
    )

    return {
        "indexes": final_indexes,
        "previous_indexes": old_indexes,
        "proposed_indexes": proposed["indexes"],
        "baseline_cost": proposed["baseline_cost"],
        "old_cost": old_cost,
        "proposed_cost": new_cost,
        "cost": final_cost,
        "storage_mb": final_storage,
        "drift": drift,
        "decision": decision,
        "changes": changes,
        "improvement": calculate_improvement(
            proposed["baseline_cost"],
            final_cost
        ),
        "adaptation_improvement": calculate_improvement(
            old_cost, final_cost
        )
    }


# Test adaptive index tuning
def main():

    connection = connect_db()

    try:

        initial = read_workload(
            WORKLOAD_DIR / "workload1.sql"
        )

        changed = read_workload(
            WORKLOAD_DIR / "workload2.sql"
        )

        print("=" * 60)
        print("INITIAL WORKLOAD")
        print("=" * 60)

        initial_result = select_indexes(
            connection, initial
        )

        display_results(initial_result)

        print("\n" + "=" * 60)
        print("CHANGED WORKLOAD")
        print("=" * 60)

        adapted_result = adapt_indexes(
            connection,
            initial,
            changed,
            initial_result
        )

        print("\nDecision:", adapted_result["decision"])

        display_changes(
            adapted_result["changes"]
        )

        display_results(adapted_result)

        print(
            "\nImprovement over old configuration: "
            f"{adapted_result['adaptation_improvement']:.2f}%"
        )

    finally:

        connection.close()


if __name__ == "__main__":

    main()
