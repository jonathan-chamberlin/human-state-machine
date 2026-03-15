import argparse
import sys

from functions import add_activity, set_state, transition_state, stop


def main():
    parser = argparse.ArgumentParser(description="Notion State Tracker")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_add = subparsers.add_parser("add_activity")
    p_add.add_argument("activities", nargs="+", type=str)

    p_set = subparsers.add_parser("set_state")
    p_set.add_argument("current_state", type=str)

    p_trans = subparsers.add_parser("transition_state")
    p_trans.add_argument("current_state", type=str)

    subparsers.add_parser("stop")

    args = parser.parse_args()

    try:
        if args.command == "add_activity":
            add_activity(args.activities)
        elif args.command == "set_state":
            set_state(args.current_state)
        elif args.command == "transition_state":
            transition_state(args.current_state)
        elif args.command == "stop":
            stop()
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
