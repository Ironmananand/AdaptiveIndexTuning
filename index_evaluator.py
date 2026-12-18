
import uuid
import json

from psycopg2 import sql

from db_manager import connect_db
from config import WORKLOAD_DIR
from workload import read_workload
from optimizer import generate_candidates


# Get existing B-tree index columns
def get_existing_index_columns(connection):

    query = """
        SELECT
            t.relname,
            array_agg(
                a.attname::text ORDER BY k.position
            )
        FROM pg_index i
        JOIN pg_class t
            ON t.oid = i.indrelid
        JOIN pg_namespace n
            ON n.oid = t.relnamespace
        JOIN pg_class idx
            ON idx.oid = i.indexrelid
        JOIN pg_am am
            ON am.oid = idx.relam
        CROSS JOIN LATERAL
            unnest(i.indkey) WITH ORDINALITY
            AS k(attnum, position)
        JOIN pg_attribute a
            ON a.attrelid = t.oid
            AND a.attnum = k.attnum
        WHERE n.nspname = 'public'
        AND am.amname = 'btree'
        AND i.indisvalid
        AND i.indpred IS NULL
        AND i.indexprs IS NULL
        AND k.position <= i.indnkeyatts
        GROUP BY t.relname, i.indexrelid;
    """

    with connection.cursor() as cursor:

        cursor.execute(query)

        return [
            (table, tuple(columns))
            for table, columns in cursor.fetchall()
        ]


# Remove candidates covered by existing indexes
def filter_candidates(connection, candidates):

    existing = get_existing_index_columns(
        connection
    )

    filtered = []

    for candidate in candidates:

        table = candidate["table"]
        columns = candidate["columns"]

        already_exists = any(
            old_table == table
            and old_columns[:len(columns)] == columns

            for old_table, old_columns in existing
        )

        if not already_exists:
            filtered.append(candidate)

    return filtered


# Calculate estimated query cost
def get_query_cost(connection, query):

    with connection.cursor() as cursor:

        cursor.execute(
            "EXPLAIN (FORMAT JSON) " + query
        )

        result = cursor.fetchone()[0]

        if isinstance(result, str):
            result = json.loads(result)

        return float(
            result[0]["Plan"]["Total Cost"]
        )


# Calculate total cost of a workload
def get_workload_cost(connection, queries):

    total_cost = 0.0

    for query in queries:

        total_cost += get_query_cost(
            connection,
            query["sql"]
        )

    return total_cost


# Create an index for evaluation
def create_index(connection, candidate):

    index_name = "ait_" + uuid.uuid4().hex

    command = sql.SQL(
        "CREATE INDEX {} ON {}.{} ({})"
    ).format(
        sql.Identifier(index_name),
        sql.Identifier("public"),
        sql.Identifier(candidate["table"]),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in candidate["columns"]
        )
    )

    with connection.cursor() as cursor:

        cursor.execute(command)

    return index_name


# Measure storage occupied by an index
def get_index_size(connection, index_name):

    with connection.cursor() as cursor:

        cursor.execute(
            "SELECT pg_relation_size(%s::regclass)",
            ("public." + index_name,)
        )

        size_bytes = cursor.fetchone()[0]

    return size_bytes / (1024 * 1024)


# Evaluate a complete index configuration
def evaluate_configuration(
    connection, queries, candidates
):

    index_names = []

    try:

        # Create indexes
        for candidate in candidates:

            index_name = create_index(
                connection, candidate
            )

            index_names.append(index_name)

        # Calculate workload cost
        total_cost = get_workload_cost(
            connection, queries
        )

        # Calculate additional index storage
        storage_mb = sum(
            get_index_size(connection, name)
            for name in index_names
        )

        return {
            "cost": total_cost,
            "storage_mb": storage_mb,
            "index_count": len(index_names)
        }

    finally:

        # Undo all temporary index creation
        connection.rollback()


# Evaluate individual candidate indexes
def main():

    connection = connect_db()

    try:

        queries = read_workload(
            WORKLOAD_DIR / "workload1.sql"
        )

        candidates = generate_candidates(queries)

        candidates = filter_candidates(
            connection, candidates
        )

        print("Candidates:", len(candidates))

        # Cost without additional indexes
        baseline = evaluate_configuration(
            connection, queries, []
        )

        baseline_cost = baseline["cost"]

        print(
            f"\nBaseline cost: {baseline_cost:.2f}"
        )

        print("-" * 70)

        for candidate in candidates:

            result = evaluate_configuration(
                connection,
                queries,
                [candidate]
            )

            improvement = (
                100 * (
                    baseline_cost - result["cost"]
                ) / baseline_cost
                if baseline_cost > 0
                else 0
            )

            table = candidate["table"]

            columns = ", ".join(
                candidate["columns"]
            )

            print(f"\n{table}({columns})")

            print(
                f"Estimated cost: "
                f"{result['cost']:.2f}"
            )

            print(
                f"Storage: "
                f"{result['storage_mb']:.4f} MB"
            )

            print(
                f"Cost reduction: "
                f"{improvement:.2f}%"
            )

    finally:

        connection.close()


if __name__ == "__main__":

    main()
