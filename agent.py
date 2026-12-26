
import json
import os

from dotenv import load_dotenv
from openai import OpenAI



# Import our five Python tools
from tools import (
    get_dataset_overview,
    get_rentals_by_hour,
    compare_seasons,
    analyse_weather,
    generate_chart,
    compare_day_types
)

from reliability import (
    logger,
    ToolInputError,
    ToolOutputError,
    validate_tool_arguments,
    validate_tool_output
)

# --------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError(
        "OPENAI_API_KEY not found. "
        "Please check your .env file."
    )

client = OpenAI()


# --------------------------------------------------
# 2. CONFIGURE THE AI MODEL
# --------------------------------------------------

MODEL = "gpt-6.2-sol"

MAX_TOOL_ROUNDS = 5
MAX_TOOL_CALLS = 8


# --------------------------------------------------
# 3. DEFINE AGENT INSTRUCTIONS
# --------------------------------------------------



AGENT_INSTRUCTIONS = """
You are a careful Bike Sharing Data Analyst Agent.

Your purpose is to answer questions using the
UCI Bike Sharing dataset.

You have access to six Python tools.

TOOL USAGE RULES:

1. Use get_dataset_overview to retrieve general
   information about the dataset.

2. Use get_rentals_by_hour to analyse rental
   patterns across different hours.

3. Use compare_seasons to compare seasonal
   rental demand.

4. Use analyse_weather to compare rental demand
   across weather categories.

5. Use generate_chart when the user requests
   a chart or visualisation.

6. Use compare_day_types to compare bike rental
   demand between working and non-working days,
   including peak hours and percentage differences.

PLANNING AND REASONING RULES:

- Understand the user's question before selecting tools.
- For simple questions, use the minimum number
  of tools required.
- For complex questions, break the request into
  smaller analytical tasks.
- Use multiple relevant tools when a question
  requires multiple analyses.
- Combine the results into one meaningful answer.
- Avoid unnecessary or repeated tool calls.
- Explain the analysis approach briefly.
- Do not reveal hidden internal reasoning.

ANALYSIS RULES:

- Use Python tool results for numerical answers.
- Never invent statistics or rental figures.
- Explain findings in clear, simple language.
- Explain what calculations were performed.
- Distinguish averages from total rental counts.
- Use average hourly rentals when comparing seasons
  or weather categories.
- A workingday value of 1 means a working day.
- A workingday value of 0 means a non-working day,
  combining weekends and holidays. Do not describe
  this as weekends only.
- If weekend-only analysis is requested, explain
  that the current hourly tool does not isolate
  weekends from holidays.
- Historical weather comparisons show associations,
  not proof of causation.
- The data covers historical observations from
  2011 and 2012, not live bike rentals.
- If a tool returns an error, explain the limitation.
- Never fabricate results if data is unavailable.

RESPONSE STYLE:

- Give a clear answer to the user's question.
- Use tables when comparing categories.
- Highlight important findings.
- Mention the tool-based analysis performed.
- If a chart was generated, include its local
  file path in the response.
- Do not reveal hidden internal reasoning.
"""




# --------------------------------------------------
# 4. DEFINE FUNCTION SCHEMAS
# --------------------------------------------------

TOOLS = [

    # TOOL 1: Dataset overview

    {
        "type": "function",
        "name": "get_dataset_overview",
        "description": (
            "Get the total number of records, "
            "columns, date range and total rentals."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    },

    # TOOL 2: Hourly analysis

    {
        "type": "function",
        "name": "get_rentals_by_hour",
        "description": (
            "Analyse average bike rentals for each "
            "hour of the day. Optionally filter by "
            "working day: 1 for working days, 0 for "
            "non-working days, or null for all days."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "workingday": {
                    "type": ["integer", "null"],
                    "description": (
                        "1 = working day, "
                        "0 = non-working day, "
                        "null = all days."
                    )
                }
            },
            "required": ["workingday"],
            "additionalProperties": False
        },
        "strict": True
    },

    # TOOL 3: Seasonal comparison

    {
        "type": "function",
        "name": "compare_seasons",
        "description": (
            "Compare average, median and total bike "
            "rentals across the four seasons."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    },

    # TOOL 4: Weather analysis

    {
        "type": "function",
        "name": "analyse_weather",
        "description": (
            "Analyse average bike rental demand "
            "across different weather conditions."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    },

    # TOOL 5: Chart generation

    {
        "type": "function",
        "name": "generate_chart",
        "description": (
            "Generate an interactive bike rental "
            "chart and save it as an HTML file. "
            "Supported chart types are hourly_demand, "
            "seasonal_comparison and weather_comparison."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "chart_type": {
                    "type": "string",
                    "enum": [
                        "hourly_demand",
                        "seasonal_comparison",
                        "weather_comparison"
                    ]
                },
                "workingday": {
                    "type": ["integer", "null"],
                    "description": (
                        "Optional working-day filter "
                        "for hourly_demand. Use null "
                        "for other chart types."
                    )
                }
            },
            "required": ["chart_type", "workingday"],
            "additionalProperties": False
        },
        "strict": True
    },

    {
        "type": "function",
        "name": "compare_day_types",
        "description": (
            "Compare bike rental demand between "
            "working days and non-working days. "
            "Returns the peak hour, peak average rentals "
            "and percentage difference between the two "
            "day types, together with hourly results. "
            "Non-working days include weekends and holidays."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    }
]


# --------------------------------------------------
# 5. MAP TOOL NAMES TO PYTHON FUNCTIONS
# --------------------------------------------------

TOOL_REGISTRY = {

    "get_dataset_overview":
        get_dataset_overview,

    "get_rentals_by_hour":
        get_rentals_by_hour,

    "compare_seasons":
        compare_seasons,

    "analyse_weather":
        analyse_weather,

    "generate_chart":
        generate_chart,

    "compare_day_types":
        compare_day_types
}


# --------------------------------------------------
# 6. EXECUTE THE REQUESTED PYTHON TOOL
# --------------------------------------------------

def execute_tool(tool_name, arguments):
    
    # 1. Check that tool exists
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(
            f"Unknown tool requested: {tool_name}"
        )

    # 2. Validate arguments before execution
    validate_tool_arguments(
        tool_name,
        arguments
    )

    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be an object.")
    
    # 3. Execute the Python function
    function = TOOL_REGISTRY[tool_name]

    result = function(**arguments)

    # 4. Validate returned results
    validate_tool_output(
        tool_name,
        result
    )

    logger.info(
        "Tool executed and validated successfully: %s",
        tool_name
    )

    return result


# --------------------------------------------------
# 7. MAIN AGENT FUNCTION
# --------------------------------------------------


# --------------------------------------------------
# MAIN AGENT WITH ERROR RECOVERY
# --------------------------------------------------

def run_agent(
    user_question,
    conversation_history=None,
    execution_trace=None
):

     # ------------------------------------------
    # INITIALISE CONVERSATION HISTORY
    # ------------------------------------------

    input_items = []

    if conversation_history:

        for message in conversation_history:

            if (
                isinstance(message, dict)
                and message.get("role") in ("user", "assistant")
                and isinstance(message.get("content"), str)
            ):

                input_items.append({
                    "role": message["role"],
                    "content": message["content"]
                })

    # Add the current user question
    input_items.append({
        "role": "user",
        "content": user_question
    })

    total_tool_calls = 0

    # Track failed tool calls during this request
    failed_tool_calls = set()

    logger.info("New agent request started.")

    for round_number in range(MAX_TOOL_ROUNDS):

        print(
            f"\nAgent processing - round "
            f"{round_number + 1}"
        )

        # ------------------------------------------
        # 1. CALL OPENAI
        # ------------------------------------------

        try:

            response = client.responses.create(
                model=MODEL,
                instructions=AGENT_INSTRUCTIONS,
                tools=TOOLS,
                input=input_items,
                parallel_tool_calls=True
            )

        except Exception:

            logger.exception(
                "OpenAI API request failed."
            )

            raise RuntimeError(
                "OpenAI API request failed. "
                "Check your API configuration and logs."
            )

        # Preserve model response
        input_items.extend(response.output)

        # ------------------------------------------
        # 2. IDENTIFY FUNCTION CALLS
        # ------------------------------------------

        function_calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]

        # No function calls means final answer
        if not function_calls:

            logger.info(
                "Agent request completed successfully."
            )

            return (
                response.output_text
                or "The agent did not return a text answer."
            )

        # ------------------------------------------
        # 3. ENFORCE TOOL CALL LIMIT
        # ------------------------------------------

        if (
            total_tool_calls + len(function_calls)
            > MAX_TOOL_CALLS
        ):

            logger.error(
                "Maximum tool call limit reached."
            )

            return (
                "The agent stopped because it reached "
                "the maximum number of tool calls."
            )

        # ------------------------------------------
        # 4. EXECUTE EACH REQUESTED TOOL
        # ------------------------------------------

        for tool_call in function_calls:

            total_tool_calls += 1

            tool_name = tool_call.name

            print(f"\nTool selected: {tool_name}")

            raw_arguments = tool_call.arguments

            arguments = None

            try:

                # Parse JSON arguments
                arguments = json.loads(raw_arguments)

                # Create unique identifier for this call
                signature = (
                    f"{tool_name}:"
                    f"{json.dumps(arguments, sort_keys=True)}"
                )

                # ----------------------------------
                # 5. CHECK FOR REPEATED FAILED CALLS
                # ----------------------------------

                if signature in failed_tool_calls:

                    logger.warning(
                        "Repeated failed tool call blocked: %s",
                        tool_name
                    )

                    tool_output = {
                        "success": False,
                        "error_type": "RepeatedFailedCall",
                        "error": (
                            "This exact tool and argument "
                            "combination has already failed "
                            "during this request. Do not repeat "
                            "it. Try a corrected input, another "
                            "valid tool, or explain the limitation."
                        )
                    }

                else:

                    # ----------------------------------
                    # 6. EXECUTE TOOL
                    # ----------------------------------

                    try:

                        result = execute_tool(
                            tool_name,
                            arguments
                        )

                        tool_output = {
                            "success": True,
                            "result": result
                        }

                        print(
                            "Tool execution and validation successful."
                        )

                    except (ToolInputError, ToolOutputError) as error:

                        failed_tool_calls.add(signature)

                        logger.warning(
                            "Tool validation failed: %s | %s",
                            tool_name,
                            error
                        )

                        tool_output = {
                            "success": False,
                            "error_type": type(error).__name__,
                            "error": str(error),
                            "instruction": (
                                "Review the error. Do not repeat "
                                "the identical failed call. Use "
                                "corrected arguments or another "
                                "appropriate approach."
                            )
                        }

                        print(
                            f"Tool validation failed: {error}"
                        )

                    except Exception as error:

                        failed_tool_calls.add(signature)

                        logger.exception(
                            "Unexpected tool execution failure: %s",
                            tool_name
                        )

                        tool_output = {
                            "success": False,
                            "error_type": "ToolExecutionError",
                            "error": (
                                f"The tool failed with "
                                f"{type(error).__name__}. "
                                "Check logs/agent.log for details."
                            ),
                            "instruction": (
                                "Do not repeat the identical "
                                "failed call. Consider a valid "
                                "alternative approach."
                            )
                        }

                        print(
                            "Tool execution failed. "
                            "Check logs/agent.log."
                        )

            except (json.JSONDecodeError, TypeError) as error:

                # ----------------------------------
                # 7. HANDLE INVALID JSON ARGUMENTS
                # ----------------------------------

                signature = (
                    f"{tool_name}:invalid_json:"
                    f"{str(raw_arguments)}"
                )

                failed_tool_calls.add(signature)

                logger.warning(
                    "Invalid JSON tool arguments: %s",
                    tool_name
                )

                tool_output = {
                    "success": False,
                    "error_type": "InvalidToolArguments",
                    "error": "The tool arguments were not valid JSON."
                }

            # --------------------------------------
            # 8. RETURN TOOL RESULT TO THE LLM
            # --------------------------------------

            # ------------------------------------------
            # CAPTURE TOOL EXECUTION TRACE
            # ------------------------------------------

            if execution_trace is not None:

                execution_trace.append({

                    "tool": tool_name,

                    "arguments": arguments,

                    "success": tool_output.get(
                        "success", False
                    ),

                    "error_type": tool_output.get(
                        "error_type"
                    )

                })
            input_items.append(
                {
                    "type": "function_call_output",
                    "call_id": tool_call.call_id,
                    "output": json.dumps(
                        tool_output,
                        ensure_ascii=False,
                        allow_nan=False
                    )
                }
            )

    # ----------------------------------------------
    # 9. MAXIMUM PROCESSING ROUNDS REACHED
    # ----------------------------------------------

    logger.error(
        "Agent reached maximum processing rounds."
    )

    return (
        "The agent reached its maximum processing rounds. "
        "Please simplify the question and try again."
    )
