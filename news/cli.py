import argparse
import json
from pathlib import Path

from .routes import plan


def main():
    parser = argparse.ArgumentParser(description="Plan English news translation routes")
    parser.add_argument("command", choices=["plan"])
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--targets", nargs="+", required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/routes.json"))
    args = parser.parse_args()
    try:
        script = args.input.read_text(encoding="utf-8-sig")
        if not script.strip():
            raise ValueError("English script is empty")
        result = plan(args.targets, args.config)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
