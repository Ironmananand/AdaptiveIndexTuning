
import os
from pathlib import Path
from dotenv import load_dotenv


# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")


# PostgreSQL settings
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")


# Project folders
WORKLOAD_DIR = BASE_DIR / "workloads"
RESULTS_DIR = BASE_DIR / "results"


# Index optimization settings
STORAGE_BUDGET_MB = 50

MAX_CANDIDATES = 20

MAX_INDEX_COLUMNS = 2

REPETITIONS = 3
