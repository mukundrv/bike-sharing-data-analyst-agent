
import os

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError(
        "API key missing. Please check your .env file."
    )

from agent import run_agent


def main():

    print("\n====================================")
    print(" BIKE SHARING DATA ANALYST AGENT")
    print("====================================")

    print("\nAsk questions about bike rental data.")
    print("Type 'exit' to quit.")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit"]:
            print("\nAgent session ended.")
            break

        if not question:
            continue

        try:

            answer = run_agent(question)

            print("\nAgent:")
            print(answer)

        except Exception as error:

            print("\nApplication error:")
            print(error)


if __name__ == "__main__":
    main()
