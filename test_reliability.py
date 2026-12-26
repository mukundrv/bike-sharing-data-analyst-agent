
from reliability import (
    validate_tool_arguments,
    validate_tool_output,
    ToolInputError,
    ToolOutputError
)

from tools import (
    get_dataset_overview,
    get_rentals_by_hour,
    compare_seasons,
    analyse_weather,
    generate_chart,
    compare_day_types
)


# --------------------------------------------------
# 1. TEST VALID TOOL EXECUTION
# --------------------------------------------------

valid_tests = [

    (
        "get_dataset_overview",
        {},
        get_dataset_overview
    ),

    (
        "get_rentals_by_hour",
        {"workingday": 1},
        lambda: get_rentals_by_hour(workingday=1)
    ),

    (
        "compare_seasons",
        {},
        compare_seasons
    ),

    (
        "analyse_weather",
        {},
        analyse_weather
    ),

    (
        "compare_day_types",
        {},
        compare_day_types
    ),

    (
        "generate_chart",
        {
            "chart_type": "hourly_demand",
            "workingday": 1
        },
        lambda: generate_chart(
            "hourly_demand",
            workingday=1
        )
    )
]


print("\n========== VALIDATION TESTS ==========")

for name, arguments, function in valid_tests:

    validate_tool_arguments(name, arguments)

    result = function()

    validate_tool_output(name, result)

    print(f"PASS: {name}")


# --------------------------------------------------
# 2. TEST INVALID TOOL ARGUMENTS
# --------------------------------------------------

def expect_error(label, function, expected_error):

    try:

        function()

    except expected_error:

        print(f"PASS: {label} correctly rejected")

    else:

        raise AssertionError(
            f"FAIL: {label} should have been rejected."
        )


print("\n========== INVALID INPUT TESTS ==========")


expect_error(
    "Invalid workingday value",

    lambda: validate_tool_arguments(
        "get_rentals_by_hour",
        {"workingday": 5}
    ),

    ToolInputError
)


expect_error(
    "Invalid chart type",

    lambda: validate_tool_arguments(
        "generate_chart",
        {
            "chart_type": "invalid_chart",
            "workingday": None
        }
    ),

    ToolInputError
)


expect_error(
    "Unexpected argument",

    lambda: validate_tool_arguments(
        "compare_seasons",
        {"unexpected": True}
    ),

    ToolInputError
)


expect_error(
    "Missing argument",

    lambda: validate_tool_arguments(
        "get_rentals_by_hour",
        {}
    ),

    ToolInputError
)


# --------------------------------------------------
# 3. TEST INVALID TOOL OUTPUT
# --------------------------------------------------

print("\n========== INVALID OUTPUT TESTS ==========")


expect_error(
    "Incomplete hourly results",

    lambda: validate_tool_output(
        "get_rentals_by_hour",
        {
            "day_type": "Working days",
            "hourly_results": [],
            "peak_hour": 17,
            "peak_average_rentals": 525.29
        }
    ),

    ToolOutputError
)


# --------------------------------------------------
# 4. SUMMARY
# --------------------------------------------------

print("\n====================================")
print("ALL RELIABILITY TESTS COMPLETED.")
print("====================================")
