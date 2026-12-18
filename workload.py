
from collections import Counter

import sqlglot
from sqlglot import exp

from config import WORKLOAD_DIR


# Map table aliases to actual table names
def get_table_aliases(statement):

    aliases = {}

    for table in statement.find_all(exp.Table):

        table_name = table.name

        aliases[table_name] = table_name
        aliases[table.alias_or_name] = table_name

    return aliases


# Extract table and column names
def extract_columns(expression, aliases, default_table):

    columns = []

    if expression is None:
        return columns

    for column in expression.find_all(exp.Column):

        column_name = column.name

        if column.table:
            table_name = aliases.get(column.table)
        else:
            table_name = default_table

        # Ignore columns whose table cannot be identified
        if table_name is None:
            continue

        entry = (table_name, column_name)

        if entry not in columns:
            columns.append(entry)

    return columns


# Analyze an individual SQL query
def analyze_query(statement):

    aliases = get_table_aliases(statement)

    tables = sorted(set(aliases.values()))

    # Unqualified columns can be resolved
    # when only one table is involved
    default_table = None

    if len(tables) == 1:
        default_table = tables[0]

    # Extract WHERE columns
    where_columns = extract_columns(
        statement.args.get("where"),
        aliases,
        default_table
    )

    # Extract JOIN columns
    join_columns = []

    for join in statement.find_all(exp.Join):

        columns = extract_columns(
            join.args.get("on"),
            aliases,
            default_table
        )

        for column in columns:

            if column not in join_columns:
                join_columns.append(column)

    # Extract ORDER BY columns
    order_columns = extract_columns(
        statement.args.get("order"),
        aliases,
        default_table
    )

    # Extract GROUP BY columns
    group_columns = extract_columns(
        statement.args.get("group"),
        aliases,
        default_table
    )

    return {
        "sql": statement.sql(dialect="postgres"),
        "tables": tables,
        "where_columns": where_columns,
        "join_columns": join_columns,
        "order_columns": order_columns,
        "group_columns": group_columns
    }


# Read and analyze SQL workload file
def read_workload(file_path):

    with open(file_path, "r", encoding="utf-8") as file:

        sql_text = file.read()

    statements = sqlglot.parse(
        sql_text,
        read="postgres"
    )

    queries = []

    for statement in statements:

        if statement is None:
            continue

        # Only SELECT queries are supported
        if not isinstance(statement, exp.Select):

            raise ValueError(
                "Only SELECT queries are supported."
            )

        queries.append(analyze_query(statement))

    return queries


# Calculate table and column frequencies
def summarize_workload(queries):

    table_frequency = Counter()
    column_frequency = Counter()

    for query in queries:

        table_frequency.update(query["tables"])

        for category in [
            "where_columns",
            "join_columns",
            "order_columns",
            "group_columns"
        ]:

            column_frequency.update(query[category])

    return table_frequency, column_frequency


# Display workload analysis
def display_workload(queries):

    print("\nTotal queries:", len(queries))

    for i, query in enumerate(queries, start=1):

        print(f"\nQuery {i}")

        print("Tables:", query["tables"])
        print("WHERE:", query["where_columns"])
        print("JOIN:", query["join_columns"])
        print("ORDER BY:", query["order_columns"])
        print("GROUP BY:", query["group_columns"])

    table_frequency, column_frequency = (
        summarize_workload(queries)
    )

    print("\nTABLE FREQUENCY")

    for table, count in table_frequency.most_common():

        print(table, ":", count)

    print("\nCOLUMN FREQUENCY")

    for (table, column), count in (
        column_frequency.most_common()
    ):

        print(f"{table}.{column}: {count}")


# Test workload analysis
def main():

    print("=" * 50)
    print("INITIAL WORKLOAD")
    print("=" * 50)

    initial = read_workload(
        WORKLOAD_DIR / "workload1.sql"
    )

    display_workload(initial)

    print("\n" + "=" * 50)
    print("CHANGED WORKLOAD")
    print("=" * 50)

    changed = read_workload(
        WORKLOAD_DIR / "workload2.sql"
    )

    display_workload(changed)


if __name__ == "__main__":

    main()
