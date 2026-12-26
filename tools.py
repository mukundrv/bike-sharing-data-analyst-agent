
from pathlib import Path
import pandas as pd
import plotly.express as px

from data import load_data


# Load dataset once for all tools
df = load_data()

PROJECT_DIR = Path(__file__).resolve().parent

CHART_DIR = PROJECT_DIR / "output" / "charts"

CHART_DIR.mkdir(parents=True, exist_ok=True)


# Dataset category descriptions
SEASON_NAMES = {
    1: "Winter",
    2: "Spring",
    3: "Summer",
    4: "Fall"
}

WEATHER_NAMES = {
    1: "Clear or partly cloudy",
    2: "Mist or cloudy",
    3: "Light snow or rain",
    4: "Heavy rain, snow or fog"
}


# --------------------------------------------------
# TOOL 1: Dataset overview
# --------------------------------------------------

def get_dataset_overview():

    return {
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "columns": list(df.columns),
        "start_date": df["dteday"].min().strftime("%Y-%m-%d"),
        "end_date": df["dteday"].max().strftime("%Y-%m-%d"),
        "unique_days": int(df["dteday"].nunique()),
        "total_rentals": int(df["cnt"].sum())
    }


# --------------------------------------------------
# TOOL 2: Analyse rentals by hour
# --------------------------------------------------

def get_rentals_by_hour(workingday=None):

    filtered_df = df

    if workingday is not None:

        if type(workingday) is not int or workingday not in (0, 1):
            raise ValueError(
                "workingday must be 0, 1 or None."
            )

        filtered_df = df[df["workingday"] == workingday]

    grouped = (
        filtered_df
        .groupby("hr")["cnt"]
        .agg(["mean", "count"])
        .reset_index()
        .sort_values("hr")
    )

    hours = []

    for _, row in grouped.iterrows():

        hours.append({
            "hour": int(row["hr"]),
            "average_rentals": round(float(row["mean"]), 2),
            "observations": int(row["count"])
        })

    peak = max(
        hours,
        key=lambda item: item["average_rentals"]
    )

    if workingday is None:
        day_type = "All days"
    elif workingday == 1:
        day_type = "Working days"
    else:
        day_type = "Non-working days"

    return {
        "day_type": day_type,
        "hourly_results": hours,
        "peak_hour": peak["hour"],
        "peak_average_rentals": peak["average_rentals"]
    }


# --------------------------------------------------
# TOOL 6: Compare working and non-working days
# --------------------------------------------------

def compare_day_types():

    # Get hourly analysis for both day types
    working = get_rentals_by_hour(workingday=1)

    non_working = get_rentals_by_hour(workingday=0)

    # Extract peak-hour information
    working_peak = working["peak_average_rentals"]

    non_working_peak = non_working["peak_average_rentals"]

    # Calculate difference in peak demand
    difference = working_peak - non_working_peak

    # Calculate percentage difference
    if non_working_peak > 0:

        percentage_difference = (
            difference / non_working_peak
        ) * 100

    else:

        percentage_difference = None

    # Build hourly comparison
    working_hours = {
        item["hour"]: item["average_rentals"]
        for item in working["hourly_results"]
    }

    non_working_hours = {
        item["hour"]: item["average_rentals"]
        for item in non_working["hourly_results"]
    }

    hourly_comparison = []

    for hour in sorted(working_hours):

        working_average = working_hours[hour]

        non_working_average = non_working_hours[hour]

        hourly_comparison.append({

            "hour": hour,

            "working_day_average": working_average,

            "non_working_day_average": non_working_average,

            "difference": round(
                working_average - non_working_average,
                2
            )

        })

    return {

        "working_days": {

            "peak_hour": working["peak_hour"],

            "peak_average_rentals": working_peak

        },

        "non_working_days": {

            "peak_hour": non_working["peak_hour"],

            "peak_average_rentals": non_working_peak

        },

        "peak_demand_difference": round(
            difference, 2
        ),

        "percentage_difference_relative_to_non_working": (
            round(percentage_difference, 2)
            if percentage_difference is not None
            else None
        ),

        "hourly_comparison": hourly_comparison,

        "comparison_note": (
            "Non-working days include weekends and holidays. "
            "The percentage difference compares the two "
            "peak-hour average rental values."
        )

    }



# --------------------------------------------------
# TOOL 3: Compare rental demand by season
# --------------------------------------------------

def compare_seasons():

    grouped = (
        df.groupby("season")["cnt"]
        .agg(["mean", "median", "count", "sum"])
        .reset_index()
    )

    results = []

    for _, row in grouped.iterrows():

        season_code = int(row["season"])

        results.append({
            "season": SEASON_NAMES[season_code],
            "average_hourly_rentals": round(
                float(row["mean"]), 2
            ),
            "median_hourly_rentals": round(
                float(row["median"]), 2
            ),
            "observations": int(row["count"]),
            "total_rentals": int(row["sum"])
        })

    results.sort(
        key=lambda item: item["average_hourly_rentals"],
        reverse=True
    )

    return {
        "comparison_basis": "Average rentals per recorded hour",
        "results": results,
        "highest_demand_season": results[0]["season"]
    }


# --------------------------------------------------
# TOOL 4: Analyse rental demand by weather
# --------------------------------------------------

def analyse_weather():

    grouped = (
        df.groupby("weathersit")["cnt"]
        .agg(["mean", "median", "count"])
        .reset_index()
    )

    results = []

    for _, row in grouped.iterrows():

        weather_code = int(row["weathersit"])

        results.append({
            "weather_category": WEATHER_NAMES[weather_code],
            "weather_code": weather_code,
            "average_hourly_rentals": round(
                float(row["mean"]), 2
            ),
            "median_hourly_rentals": round(
                float(row["median"]), 2
            ),
            "observations": int(row["count"])
        })

    results.sort(
        key=lambda item: item["average_hourly_rentals"],
        reverse=True
    )

    return {
        "comparison_basis": "Average rentals per recorded hour",
        "results": results,
        "highest_demand_weather": results[0]["weather_category"],
        "interpretation_note": (
            "These are historical associations, "
            "not proof that weather caused the differences."
        )
    }


# --------------------------------------------------
# TOOL 5: Generate charts
# --------------------------------------------------

def generate_chart(chart_type, workingday=None):

    if chart_type == "hourly_demand":

        hourly_data = get_rentals_by_hour(workingday)

        chart_df = pd.DataFrame(
            hourly_data["hourly_results"]
        )

        fig = px.line(
            chart_df,
            x="hour",
            y="average_rentals",
            markers=True,
            title=f"Average Bike Rentals by Hour - "
                  f"{hourly_data['day_type']}"
        )

        fig.update_layout(
            xaxis_title="Hour of Day",
            yaxis_title="Average Bike Rentals"
        )

    elif chart_type == "seasonal_comparison":

        seasonal_data = compare_seasons()

        chart_df = pd.DataFrame(
            seasonal_data["results"]
        )

        fig = px.bar(
            chart_df,
            x="season",
            y="average_hourly_rentals",
            title="Average Bike Rentals by Season",
            text_auto=".1f"
        )

        fig.update_layout(
            xaxis_title="Season",
            yaxis_title="Average Hourly Rentals"
        )

    elif chart_type == "weather_comparison":

        weather_data = analyse_weather()

        chart_df = pd.DataFrame(
            weather_data["results"]
        )

        fig = px.bar(
            chart_df,
            x="weather_category",
            y="average_hourly_rentals",
            title="Average Bike Rentals by Weather",
            text_auto=".1f"
        )

        fig.update_layout(
            xaxis_title="Weather Category",
            yaxis_title="Average Hourly Rentals"
        )

    else:

        raise ValueError(
            "Unsupported chart type. Choose: "
            "hourly_demand, seasonal_comparison "
            "or weather_comparison."
        )

    # Save interactive chart as HTML
    if chart_type == "hourly_demand":

        if workingday == 1:
            suffix = "working_days"

        elif workingday == 0:
            suffix = "non_working_days"

        else:
            suffix = "all_days"

        filename = f"hourly_demand_{suffix}.html"

    else:

        filename = f"{chart_type}.html"

    output_path = CHART_DIR / filename

    fig.write_html(
        str(output_path),
        include_plotlyjs=True
    )

    return {
        "status": "success",
        "chart_type": chart_type,
        "file_path": str(output_path)
    }
