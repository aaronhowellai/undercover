"""Command-line entry point for the UnderCover Agent."""

import sys

from agent.main import run, run_queue

USAGE = "Usage: uv run -m agent [CLAIM_ID]"


def main(argv: list[str] | None = None) -> int:
    """Run the agent on one claim or every waiting claim in queue order."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1 or (len(args) == 1 and args[0] in {"-h", "--help"}):
        print(USAGE)
        return 0 if args and args[0] in {"-h", "--help"} else 2
    if len(args) == 1:
        claim_id = args[0]
        reply = run(claim_id, f"thread-{claim_id}")
        print(f"{claim_id}: {reply}")
        return 0
    processed = run_queue()
    print(f"Processed {len(processed)} waiting claims.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
