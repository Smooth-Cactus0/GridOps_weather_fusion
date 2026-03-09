from __future__ import annotations

import argparse
import json

from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build GridOps Weather Fusion dataset artifacts")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Optional path to TOML config (defaults to config/default_config.toml)",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    result = run_pipeline(args.config)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
