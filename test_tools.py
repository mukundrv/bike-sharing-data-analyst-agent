import json

from tools import (
    get_dataset_overview,
    get_rentals_by_hour,
    compare_seasons,
    analyse_weather,
    generate_chart,
    compare_day_types
)


def display_result(title, result):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    print(json.dumps(result, indent=2))


# --------------------------------------------------
# Test Tool 1
# --------------------------------------------------

overview = get_dataset_overview()

display_result(
    "TEST 1: DATASET OVERVIEW",
    overview
)


# --------------------------------------------------
# Test Tool 2
# --------------------------------------------------

hourly = get_rentals_by_hour()

display_result(
    "TEST 2: HOURLY RENTAL ANALYSIS",
    hourly
)


# Test working-day filter
working_days = get_rentals_by_hour(workingday=1)

display_result(
    "TEST 2B: WORKING DAY ANALYSIS",
    working_days
)


# --------------------------------------------------
# Test Tool 3
# --------------------------------------------------

seasons = compare_seasons()

display_result(
    "TEST 3: SEASONAL COMPARISON",
    seasons
)


# --------------------------------------------------
# Test Tool 4
# --------------------------------------------------

weather = analyse_weather()

display_result(
    "TEST 4: WEATHER ANALYSIS",
    weather
)


# --------------------------------------------------
# Test Tool 5
# --------------------------------------------------

chart1 = generate_chart("hourly_demand")

display_result(
    "TEST 5A: HOURLY CHART",
    chart1
)


chart2 = generate_chart("seasonal_comparison")

display_result(
    "TEST 5B: SEASONAL CHART",
    chart2
)


chart3 = generate_chart("weather_comparison")

display_result(
    "TEST 5C: WEATHER CHART",
    chart3
)


print("\nALL TOOL TESTS COMPLETED.")


# --------------------------------------------------
# TEST 6: WORKING VS NON-WORKING DAY COMPARISON
# --------------------------------------------------

day_comparison = compare_day_types()

display_result(
    "TEST 6: WORKING VS NON-WORKING DAYS",
    day_comparison
)


# --------------------------------------------------
# TEST 7: GENERATE SEPARATE HOURLY CHARTS
# --------------------------------------------------

working_chart = generate_chart(
    "hourly_demand",
    workingday=1
)

display_result(
    "TEST 7A: WORKING DAY CHART",
    working_chart
)


non_working_chart = generate_chart(
    "hourly_demand",
    workingday=0
)

display_result(
    "TEST 7B: NON-WORKING DAY CHART",
    non_working_chart
)