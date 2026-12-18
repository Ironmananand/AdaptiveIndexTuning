
import psycopg2

from config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD
)


# Create database connection
def connect_db():

    connection = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )

    return connection


# Get available tables
def get_tables(connection):

    query = """
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
        ORDER BY tablename;
    """

    with connection.cursor() as cursor:

        cursor.execute(query)

        return [row[0] for row in cursor.fetchall()]


# Get existing indexes
def get_indexes(connection):

    query = """
        SELECT tablename, indexname, indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
        ORDER BY tablename;
    """

    with connection.cursor() as cursor:

        cursor.execute(query)

        return cursor.fetchall()


# Update database statistics
def analyze_database(connection):

    with connection.cursor() as cursor:

        cursor.execute("ANALYZE;")

    connection.commit()


# Test database connection
def main():

    connection = None

    try:

        connection = connect_db()

        print("Database connected successfully!")

        tables = get_tables(connection)

        print("Total tables:", len(tables))

        for table in tables:
            print("-", table)

        indexes = get_indexes(connection)

        print("\nTotal existing indexes:", len(indexes))

        analyze_database(connection)

        print("Database statistics updated.")

    except Exception as error:

        print("Error:", error)

    finally:

        if connection is not None:

            connection.close()

            print("Database connection closed.")


if __name__ == "__main__":

    main()
