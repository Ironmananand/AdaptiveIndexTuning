
from collections import defaultdict
from itertools import combinations

from config import (
    MAX_CANDIDATES,
    MAX_INDEX_COLUMNS,
    WORKLOAD_DIR
)

from workload import read_workload


# Weights for different column usage patterns
COLUMN_WEIGHTS = {
    "where_columns": 4,
    "join_columns": 3,
    "order_columns": 2,
    "group_columns": 1
}


# Generate candidate indexes from SQL workloads
def generate_candidates(queries):

    candidate_scores = defaultdict(float)

    for query in queries:

        # Store columns separately for each table
        table_columns = defaultdict(dict)

        for category, weight in COLUMN_WEIGHTS.items():

            for table, column in query[category]:

                # Generate single-column candidate
                key = (table, (column,))

                candidate_scores[key] += weight

                # Store column and its highest priority
                previous_weight = table_columns[table].get(
                    column, 0
                )

                table_columns[table][column] = max(
                    previous_weight, weight
                )

        # Generate composite index candidates
        for table, columns in table_columns.items():

            column_names = list(columns.keys())

            max_width = min(
                MAX_INDEX_COLUMNS,
                len(column_names)
            )

            for width in range(2, max_width + 1):

                for combo in combinations(
                    column_names, width
                ):

                    score = sum(
                        columns[column]
                        for column in combo
                    ) / width

                    key = (table, combo)

                    candidate_scores[key] += score

    # Convert candidates into dictionaries
    candidates = []

    for (table, columns), score in (
        candidate_scores.items()
    ):

        candidates.append({
            "table": table,
            "columns": columns,
            "score": score
        })

    # Sort candidates by their scores
    candidates.sort(
        key=lambda candidate: candidate["score"],
        reverse=True
    )

    # Limit number of candidates
    return candidates[:MAX_CANDIDATES]


# Display generated candidates
def display_candidates(candidates):

    print("\nTotal candidates:", len(candidates))

    print("-" * 60)

    for i, candidate in enumerate(candidates, start=1):

        table = candidate["table"]

        columns = ", ".join(candidate["columns"])

        score = candidate["score"]

        print(
            f"{i}. {table}({columns}) "
            f"| Score: {score:.2f}"
        )


# Test candidate generation
def main():

    initial_queries = read_workload(
        WORKLOAD_DIR / "workload1.sql"
    )

    changed_queries = read_workload(
        WORKLOAD_DIR / "workload2.sql"
    )

    print("=" * 60)
    print("INITIAL WORKLOAD CANDIDATES")
    print("=" * 60)

    initial_candidates = generate_candidates(
        initial_queries
    )

    display_candidates(initial_candidates)

    print("\n" + "=" * 60)
    print("CHANGED WORKLOAD CANDIDATES")
    print("=" * 60)

    changed_candidates = generate_candidates(
        changed_queries
    )

    display_candidates(changed_candidates)


if __name__ == "__main__":

    main()
