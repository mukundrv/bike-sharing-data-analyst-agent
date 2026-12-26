
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# 1. Define project and dataset locations
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

DATA_PATH = PROJECT_DIR / "data" / "raw" / "hour.csv"

# --------------------------------------------------
# 2. Define required dataset columns
# --------------------------------------------------

REQUIRED_COLUMNS = {
    "dteday",
    "season",
    "hr",
    "workingday",
    "weathersit",
    "casual",
    "registered",
    "cnt"
}


# --------------------------------------------------
# 3. Load and validate dataset
# --------------------------------------------------

def load_data() -> pd.DataFrame:

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    data = pd.read_csv(DATA_PATH)

    # Check required columns
    missing_columns = REQUIRED_COLUMNS - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Convert date to datetime
    data["dteday"] = pd.to_datetime(
        data["dteday"],
        errors="coerce"
    )

    if data["dteday"].isna().any():
        raise ValueError("Invalid dates found in dataset.")

    # Check rental counts
    if not (
        data["cnt"] ==
        data["casual"] + data["registered"]
    ).all():
        raise ValueError(
            "Rental count validation failed."
        )

    # Validate key categorical values
    if not data["season"].isin([1, 2, 3, 4]).all():
        raise ValueError("Unexpected season values.")

    if not data["workingday"].isin([0, 1]).all():
        raise ValueError("Unexpected workingday values.")

    if not data["hr"].between(0, 23).all():
        raise ValueError("Unexpected hour values.")

    print("Dataset loaded and validated successfully.")

    return data
