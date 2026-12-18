# Adaptive Workload-Aware Index Tuning

A Python-based database optimization system that automatically
identifies, evaluates, and recommends indexes for PostgreSQL
based on changing SQL workload patterns.

## Objective

The project aims to reduce query execution costs while limiting
additional index storage and avoiding unnecessary changes to
index configurations.

## Features

- Automated SQL workload analysis using SQLGlot
- Single-column and composite index generation
- Frequency-based candidate ranking
- Cost estimation using PostgreSQL EXPLAIN
- Greedy index selection under a storage constraint
- Structural workload drift using Jaccard distance
- Adaptive index selection using hysteresis
- Performance benchmarking using EXPLAIN ANALYZE
- Automated CSV reports and performance visualization
- Transaction-based experimental index management

## Technology Stack

- Python
- PostgreSQL
- SQL
- Psycopg2
- SQLGlot
- NumPy
- Matplotlib

## System Workflow

```text
SQL Workload
     |
     v
Workload Analysis
     |
     v
Candidate Index Generation
     |
     v
Cost and Storage Evaluation
     |
     v
Greedy Index Selection
     |
     v
Workload Drift Analysis
     |
     v
Adaptive Index Recommendation
     |
     v
Performance Benchmarking
     |
     v
CSV Reports and Graphs
```

## Dataset

The project uses a synthetic e-commerce PostgreSQL database.

Dataset source:
https://databasesample.com/datasets/ecommerce-sample-database

The 100K dataset was used for the experiments.

- Orders: 36,000
- Order items: 100,000
- Existing indexes: 49
- Initial workload: 10 SELECT queries
- Changed workload: 10 SELECT queries

Existing primary key and unique constraint indexes are preserved
throughout the experiments.

## Optimization Approach

Candidate indexes are generated from columns appearing in WHERE,
JOIN, ORDER BY, and GROUP BY clauses.

The greedy algorithm selects indexes based on marginal query cost
reduction per unit of additional storage, subject to a storage
budget of 50 MB.

When the workload changes, the previous and proposed index
configurations are evaluated on the new workload. The previous
configuration is retained unless the proposed configuration
provides sufficient improvement or the old configuration
exceeds the storage budget.

## Project Structure

```text
AdaptiveIndexTuning/
|
|-- config.py
|-- db_manager.py
|-- workload.py
|-- optimizer.py
|-- index_evaluator.py
|-- greedy.py
|-- adaptive.py
|-- main.py
|-- requirements.txt
|-- .gitignore
|-- README.md
|
|-- database/
|   |-- postgres.sql
|
|-- workloads/
|   |-- workload1.sql
|   |-- workload2.sql
|
|-- results/
    |-- benchmark_results.csv
    |-- performance_comparison.png
```

## Module Description

| File | Purpose |
|---|---|
| config.py | Database configuration and optimization parameters |
| db_manager.py | PostgreSQL connectivity and database operations |
| workload.py | SQL parsing and workload analysis |
| optimizer.py | Candidate index generation and ranking |
| index_evaluator.py | Index cost and storage evaluation |
| greedy.py | Greedy index selection |
| adaptive.py | Workload drift and adaptive index selection |
| main.py | Complete experiments and performance reporting |

## Installation and Usage

### 1. Clone the repository

```powershell
git clone https://github.com/Ironmananand/AdaptiveIndexTuning.git

cd AdaptiveIndexTuning
```

### 2. Install dependencies

Create a virtual environment:

```powershell
python -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Set up PostgreSQL

Install PostgreSQL and create a new database:

```sql
CREATE DATABASE adaptive_index_tuning;
```

Download the 100K PostgreSQL dataset from the dataset source,
extract it, and place postgres.sql inside the database folder.

Import the database:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -d adaptive_index_tuning -v ON_ERROR_STOP=1 -f ".\database\postgres.sql"
```

### 4. Configure database credentials

Create a .env file in the project root:

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=adaptive_index_tuning
DB_USER=postgres
DB_PASSWORD="your_password"
```

The .env file and downloaded database dump are excluded from
version control.

### 5. Run the project

```powershell
.\.venv\Scripts\python.exe main.py
```

## Experimental Evaluation

The system benchmarks five configurations:

1. Initial workload without additional indexes.
2. Initial workload with recommended indexes.
3. Changed workload without additional indexes.
4. Changed workload with the initial recommended indexes.
5. Changed workload with the final adapted configuration.

Each query receives one warm-up execution followed by three
measured executions. The median execution time is used for
performance comparison.

The following metrics are recorded:

- Actual query execution time
- Estimated query plan cost
- Number of recommended indexes
- Additional index storage
- Workload drift
- Performance improvement

## Results

After successful execution, benchmark reports are generated
inside the results directory.

- [Benchmark Results](results/benchmark_results.csv)
- [Performance Comparison](results/performance_comparison.png)

## Limitations

- Greedy optimization does not guarantee global optimality.
- Candidate analysis primarily supports simple SELECT queries
  and joins.
- Physical index creation introduces evaluation overhead.
- Workload adaptation is based on predefined SQL workloads.
- Write-operation overhead is not experimentally evaluated.
- Index recommendations are evaluated temporarily rather than
  permanently deployed.

## Author

Anand Patel

B.Tech - Mathematics and Computing

Indian Institute of Technology Ropar