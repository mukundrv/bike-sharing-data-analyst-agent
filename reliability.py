
import json
import logging
import math

from pathlib import Path


# --------------------------------------------------
# 1. SET UP LOGGING
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

LOG_DIR = PROJECT_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "agent.log"

logger = logging.getLogger("bike_sharing_agent")

logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:

    handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8"
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    handler.setFormatter(formatter)

    logger.addHandler(handler)


# --------------------------------------------------
# 2. DEFINE CUSTOM ERRORS
# --------------------------------------------------

class ToolInputError(Exception):
    """Raised when tool arguments are invalid."""


class ToolOutputError(Exception):
    """Raised when a tool returns invalid results."""


# --------------------------------------------------
# 3. VALID TOOL ARGUMENTS
# --------------------------------------------------

EXPECTED_ARGUMENTS = {

    "get_dataset_overview": set(),

    "get_rentals_by_hour": {
        "workingday"
    },

    "compare_seasons": set(),

    "analyse_weather": set(),

    "generate_chart": {
        "chart_type",
        "workingday"
    },

    "compare_day_types": set()
}


# --------------------------------------------------
# 4. INPUT VALIDATION
# --------------------------------------------------

def validate_tool_arguments(tool_name, arguments):

    # Check tool name
    if tool_name not in EXPECTED_ARGUMENTS:

        raise ToolInputError(
            f"Unknown tool: {tool_name}"
        )

    # Arguments must be a dictionary
    if not isinstance(arguments, dict):

        raise ToolInputError(
            "Tool arguments must be a dictionary."
        )

    expected = EXPECTED_ARGUMENTS[tool_name]

    actual = set(arguments.keys())

    # Check for missing arguments
    missing = expected - actual

    if missing:

        raise ToolInputError(
            f"Missing arguments: {missing}"
        )

    # Check for unexpected arguments
    unexpected = actual - expected

    if unexpected:

        raise ToolInputError(
            f"Unexpected arguments: {unexpected}"
        )

    # Validate workingday
    if tool_name == "get_rentals_by_hour":

        value = arguments["workingday"]

        if value is not None and (
            type(value) is not int or value not in (0, 1)
        ):

            raise ToolInputError(
                "workingday must be 0, 1 or null."
            )

    # Validate chart arguments
    if tool_name == "generate_chart":

        chart_type = arguments["chart_type"]

        workingday = arguments["workingday"]

        valid_chart_types = [
            "hourly_demand",
            "seasonal_comparison",
            "weather_comparison"
        ]

        if chart_type not in valid_chart_types:

            raise ToolInputError(
                f"Unsupported chart type: {chart_type}"
            )

        if workingday is not None and (
            type(workingday) is not int
            or workingday not in (0, 1)
        ):

            raise ToolInputError(
                "workingday must be 0, 1 or null."
            )

        if chart_type != "hourly_demand" and workingday is not None:

            raise ToolInputError(
                "workingday must be null for seasonal "
                "and weather charts."
            )

    return True


# --------------------------------------------------
# 5. OUTPUT VALIDATION HELPERS
# --------------------------------------------------

def is_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def require_keys(result, required_keys, tool_name):

    missing = set(required_keys) - set(result.keys())

    if missing:

        raise ToolOutputError(
            f"{tool_name} returned missing fields: {missing}"
        )


# --------------------------------------------------
# 6. TOOL OUTPUT VALIDATION
# --------------------------------------------------

def validate_tool_output(tool_name, result):

    if not isinstance(result, dict):

        raise ToolOutputError(
            f"{tool_name} must return a dictionary."
        )

    # Ensure the result can be safely serialised
    try:

        json.dumps(result, allow_nan=False)

    except (TypeError, ValueError) as error:

        raise ToolOutputError(
            f"{tool_name} returned non-serialisable data: {error}"
        )

    # ----------------------------------------------
    # DATASET OVERVIEW
    # ----------------------------------------------

    if tool_name == "get_dataset_overview":

        required = [
            "total_records",
            "total_columns",
            "columns",
            "start_date",
            "end_date",
            "unique_days",
            "total_rentals"
        ]

        require_keys(result, required, tool_name)

        if not isinstance(result["total_records"], int) or result["total_records"] <= 0:

            raise ToolOutputError(
                "Invalid dataset record count."
            )

        if not isinstance(result["columns"], list) or not result["columns"]:

            raise ToolOutputError(
                "Invalid dataset columns."
            )

    # ----------------------------------------------
    # HOURLY ANALYSIS
    # ----------------------------------------------

    elif tool_name == "get_rentals_by_hour":

        required = [
            "day_type",
            "hourly_results",
            "peak_hour",
            "peak_average_rentals"
        ]

        require_keys(result, required, tool_name)

        rows = result["hourly_results"]

        if not isinstance(rows, list) or len(rows) != 24:

            raise ToolOutputError(
                "Hourly analysis must contain 24 hourly results."
            )

        hours = set()

        for row in rows:

            if not isinstance(row, dict):

                raise ToolOutputError(
                    "Invalid hourly result."
                )

            if not is_number(row.get("average_rentals")):

                raise ToolOutputError(
                    "Invalid hourly rental average."
                )

            hour = row.get("hour")

            if type(hour) is not int or not 0 <= hour <= 23:

                raise ToolOutputError(
                    "Invalid hour value."
                )

            hours.add(hour)

        if hours != set(range(24)):

            raise ToolOutputError(
                "Hourly results do not contain every hour."
            )

        if type(result["peak_hour"]) is not int or not 0 <= result["peak_hour"] <= 23:

            raise ToolOutputError(
                "Invalid peak hour."
            )

        if not is_number(result["peak_average_rentals"]):

            raise ToolOutputError(
                "Invalid peak rental average."
            )

    # ----------------------------------------------
    # SEASONAL ANALYSIS
    # ----------------------------------------------

    elif tool_name == "compare_seasons":

        required = [
            "comparison_basis",
            "results",
            "highest_demand_season"
        ]

        require_keys(result, required, tool_name)

        rows = result["results"]

        if not isinstance(rows, list) or len(rows) != 4:

            raise ToolOutputError(
                "Seasonal analysis must contain four seasons."
            )

        for row in rows:

            if not is_number(row.get("average_hourly_rentals")):

                raise ToolOutputError(
                    "Invalid seasonal average."
                )

            if not isinstance(row.get("season"), str):

                raise ToolOutputError(
                    "Invalid season name."
                )

    # ----------------------------------------------
    # WEATHER ANALYSIS
    # ----------------------------------------------

    elif tool_name == "analyse_weather":

        required = [
            "comparison_basis",
            "results",
            "highest_demand_weather"
        ]

        require_keys(result, required, tool_name)

        rows = result["results"]

        if not isinstance(rows, list) or not rows:

            raise ToolOutputError(
                "Weather analysis returned no results."
            )

        for row in rows:

            if not is_number(row.get("average_hourly_rentals")):

                raise ToolOutputError(
                    "Invalid weather rental average."
                )

            if not isinstance(row.get("observations"), int) or row["observations"] <= 0:

                raise ToolOutputError(
                    "Invalid weather observation count."
                )

    # ----------------------------------------------
    # DAY TYPE COMPARISON
    # ----------------------------------------------

    elif tool_name == "compare_day_types":

        required = [
            "working_days",
            "non_working_days",
            "peak_demand_difference",
            "percentage_difference_relative_to_non_working"
        ]

        require_keys(result, required, tool_name)

        for day_type in ["working_days", "non_working_days"]:

            values = result[day_type]

            if not isinstance(values, dict):

                raise ToolOutputError(
                    f"Invalid {day_type} results."
                )

            if type(values.get("peak_hour")) is not int or not 0 <= values["peak_hour"] <= 23:

                raise ToolOutputError(
                    f"Invalid peak hour for {day_type}."
                )

            if not is_number(values.get("peak_average_rentals")):

                raise ToolOutputError(
                    f"Invalid peak average for {day_type}."
                )

        if not is_number(result["peak_demand_difference"]):

            raise ToolOutputError(
                "Invalid peak demand difference."
            )

        percentage = result[
            "percentage_difference_relative_to_non_working"
        ]

        if percentage is not None and not is_number(percentage):

            raise ToolOutputError(
                "Invalid percentage difference."
            )

    # ----------------------------------------------
    # CHART GENERATION
    # ----------------------------------------------

    elif tool_name == "generate_chart":

        required = [
            "status",
            "chart_type",
            "file_path"
        ]

        require_keys(result, required, tool_name)

        if result["status"] != "success":

            raise ToolOutputError(
                "Chart generation was unsuccessful."
            )

        chart_path = Path(result["file_path"])

        if not chart_path.is_file():

            raise ToolOutputError(
                "Chart file was not created."
            )

        if chart_path.stat().st_size == 0:

            raise ToolOutputError(
                "Generated chart file is empty."
            )

    return True
