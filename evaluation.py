
import json
import math

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from agent import run_agent

from tools import (
    get_rentals_by_hour,
    compare_seasons,
    analyse_weather,
    compare_day_types
)


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

CASES_PATH = PROJECT_DIR / "evaluation_cases.json"

LOG_DIR = PROJECT_DIR / "logs"

REPORT_PATH = LOG_DIR / "evaluation_results.json"

LOG_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. CHECK TOOL CALCULATION CONSISTENCY
# --------------------------------------------------

def evaluate_python_tools():

    checks = []

    # ----------------------------------------------
    # CHECK 1: HOURLY ANALYSIS
    # ----------------------------------------------

    hourly = get_rentals_by_hour()

    actual_peak = max(
        hourly["hourly_results"],
        key=lambda item: item["average_rentals"]
    )

    hourly_valid = (
        actual_peak["hour"] == hourly["peak_hour"]
        and math.isclose(
            actual_peak["average_rentals"],
            hourly["peak_average_rentals"],
            abs_tol=0.01
        )
    )

    checks.append({
        "test": "Hourly peak calculation",
        "passed": hourly_valid
    })

    # ----------------------------------------------
    # CHECK 2: SEASONAL ANALYSIS
    # ----------------------------------------------

    seasons = compare_seasons()

    highest_season = max(
        seasons["results"],
        key=lambda item: item["average_hourly_rentals"]
    )

    season_valid = (
        highest_season["season"]
        == seasons["highest_demand_season"]
    )

    checks.append({
        "test": "Seasonal ranking",
        "passed": season_valid
    })

    # ----------------------------------------------
    # CHECK 3: WEATHER ANALYSIS
    # ----------------------------------------------

    weather = analyse_weather()

    highest_weather = max(
        weather["results"],
        key=lambda item: item["average_hourly_rentals"]
    )

    weather_valid = (
        highest_weather["weather_category"]
        == weather["highest_demand_weather"]
    )

    checks.append({
        "test": "Weather ranking",
        "passed": weather_valid
    })

    # ----------------------------------------------
    # CHECK 4: DAY TYPE COMPARISON
    # ----------------------------------------------

    comparison = compare_day_types()

    working_peak = comparison[
        "working_days"
    ]["peak_average_rentals"]

    non_working_peak = comparison[
        "non_working_days"
    ]["peak_average_rentals"]

    expected_difference = round(
        working_peak - non_working_peak,
        2
    )

    expected_percentage = (
        round(
            expected_difference /
            non_working_peak * 100,
            2
        )
        if non_working_peak > 0
        else None
    )

    difference_valid = math.isclose(
        expected_difference,
        comparison["peak_demand_difference"],
        abs_tol=0.01
    )

    actual_percentage = comparison[
        "percentage_difference_relative_to_non_working"
    ]

    percentage_valid = (
        (
            expected_percentage is None
            and actual_percentage is None
        )
        or (
            expected_percentage is not None
            and actual_percentage is not None
            and math.isclose(
                expected_percentage,
                actual_percentage,
                abs_tol=0.01
            )
        )
    )

    checks.append({
        "test": "Working/non-working peak difference",
        "passed": difference_valid
    })

    checks.append({
        "test": "Percentage calculation",
        "passed": percentage_valid
    })

    return checks


# --------------------------------------------------
# 3. EVALUATE LLM TOOL SELECTION
# --------------------------------------------------

def evaluate_agent():

    with open(
        CASES_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        test_cases = json.load(file)

    results = []

    for case in test_cases:

        print("\n" + "=" * 60)

        print(
            f"Running {case['id']}: "
            f"{case['question']}"
        )

        trace = []

        try:

            answer = run_agent(
                case["question"],
                execution_trace=trace
            )

            actual_tools = Counter(
                item["tool"]
                for item in trace
                if item["success"]
            )

            expected_tools = Counter(
                case["required_tools"]
            )

            missing_tools = {

                tool: count - actual_tools[tool]

                for tool, count in expected_tools.items()

                if actual_tools[tool] < count

            }

            all_tools_successful = (
                len(trace) > 0
                and all(item["success"] for item in trace)
            )

            tool_selection_passed = not missing_tools

            answer_returned = (
                isinstance(answer, str)
                and len(answer.strip()) > 0
            )

            passed = (
                tool_selection_passed
                and all_tools_successful
                and answer_returned
            )

            result = {

                "test_id": case["id"],

                "passed": passed,

                "expected_tools": dict(expected_tools),

                "actual_tools": dict(actual_tools),

                "missing_tools": missing_tools,

                "all_tools_successful": all_tools_successful,

                "answer_returned": answer_returned,

                "answer": answer,

                "execution_trace": trace

            }

        except Exception as error:

            result = {

                "test_id": case["id"],

                "passed": False,

                "error": str(error),

                "execution_trace": trace

            }

        results.append(result)

        print(
            "RESULT:",
            "PASS" if result["passed"] else "REVIEW"
        )

        if "actual_tools" in result:

            print("Tools selected:", result["actual_tools"])

    return results


# --------------------------------------------------
# 4. RUN COMPLETE EVALUATION
# --------------------------------------------------

def main():

    print("\n======================================")
    print(" BIKE SHARING AGENT EVALUATION")
    print("======================================")

    print("\nRunning deterministic tool tests...")

    python_checks = evaluate_python_tools()

    print("\nRunning LLM agent tests...")

    agent_results = evaluate_agent()

    passed_tools = sum(
        1 for item in python_checks
        if item["passed"]
    )

    passed_agents = sum(
        1 for item in agent_results
        if item["passed"]
    )

    report = {

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "python_checks": python_checks,

        "agent_results": agent_results,

        "python_pass_rate": round(
            passed_tools / len(python_checks) * 100,
            2
        ),

        "agent_tool_selection_pass_rate": round(
            passed_agents / len(agent_results) * 100,
            2
        )

    }

    with open(
        REPORT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n======================================")
    print(" EVALUATION SUMMARY")
    print("======================================")

    print(
        f"Python calculation checks: "
        f"{passed_tools}/{len(python_checks)}"
    )

    print(
        f"Agent test cases passed: "
        f"{passed_agents}/{len(agent_results)}"
    )

    print(
        f"Agent tool-selection pass rate: "
        f"{report['agent_tool_selection_pass_rate']}%"
    )

    print("\nEvaluation report saved to:")

    print(REPORT_PATH)


if __name__ == "__main__":
    main()
