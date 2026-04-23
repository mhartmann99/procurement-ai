import sys

from analyzer import AnalysisError, analyze_text


def main() -> None:
    """Run the procurement analysis CLI."""
    if len(sys.argv) < 2 or not sys.argv[1].strip():
        print(
            "Usage: python main.py \"<procurement text>\"",
            file=sys.stderr,
        )
        sys.exit(1)

    raw_text = sys.argv[1].strip()

    try:
        result = analyze_text(raw_text)
        print(result.model_dump_json(indent=2))
    except AnalysisError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
