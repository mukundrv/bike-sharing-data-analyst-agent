
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# 1. Locate and load the dataset
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent
DATA_PATH = PROJECT_DIR / "data" / "raw" / "hour.csv"

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATA_PATH}\n"
        "Please download and extract the UCI dataset first."
    )

df = pd.read_csv(DATA_PATH)

# Convert date column to a proper date format
df["dteday"] = pd.to_datetime(
    df["dteday"], errors="coerce"
)

print("\n========== DATASET OVERVIEW ==========")

# --------------------------------------------------
# 2. Basic dataset information
# --------------------------------------------------

print(f"\nTotal records: {len(df):,}")
print(f"Total columns: {len(df.columns)}")

print("\nColumn names:")
print(df.columns.tolist())

# --------------------------------------------------
# 3. Display sample records
# --------------------------------------------------

print("\n========== FIRST 5 RECORDS ==========")

print(df.head().to_string(index=False))

# --------------------------------------------------
# 4. Understand data types
# --------------------------------------------------

print("\n========== DATA TYPES ==========")

print(df.dtypes)

# --------------------------------------------------
# 5. Check missing values
# --------------------------------------------------

print("\n========== MISSING VALUES ==========")

print(df.isnull().sum())

total_missing = df.isnull().sum().sum()

print(f"\nTotal missing values: {total_missing}")

# --------------------------------------------------
# 6. Check duplicate records
# --------------------------------------------------

print("\n========== DUPLICATE CHECK ==========")

duplicates = df.duplicated().sum()

print(f"Duplicate records: {duplicates}")

# --------------------------------------------------
# 7. Understand the date range
# --------------------------------------------------

print("\n========== DATE RANGE ==========")

print(f"Start date: {df['dteday'].min()}")
print(f"End date:   {df['dteday'].max()}")

# --------------------------------------------------
# 8. Check rental counts
# --------------------------------------------------

print("\n========== RENTAL STATISTICS ==========")

print(df["cnt"].describe())

rental_mismatches = (
    df["cnt"] != df["casual"] + df["registered"]
).sum()

print(f"\nRental count mismatches: {rental_mismatches}")

# --------------------------------------------------
# 9. Final validation
# --------------------------------------------------

print("\n========== DATA QUALITY SUMMARY ==========")

required_columns = {
    "dteday",
    "season",
    "hr",
    "weathersit",
    "workingday",
    "casual",
    "registered",
    "cnt"
}

missing_columns = required_columns.difference(df.columns)

if missing_columns:
    print(f"Missing required columns: {missing_columns}")
else:
    print("Required columns: PASS")

if total_missing == 0:
    print("Missing values: PASS")
else:
    print("Missing values: CHECK REQUIRED")

if duplicates == 0:
    print("Duplicate records: PASS")
else:
    print("Duplicate records: CHECK REQUIRED")

if rental_mismatches == 0:
    print("Rental count reconciliation: PASS")
else:
    print("Rental count reconciliation: CHECK REQUIRED")

print("\nDataset exploration completed.")
