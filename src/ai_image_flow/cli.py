from __future__ import annotations

import argparse
from pathlib import Path

from .project import create_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-image-flow")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new image-flow project")
    init_parser.add_argument("--workspace", default=".", help="Workspace directory")
    init_parser.add_argument("--name", required=True, help="Project display name")
    init_parser.add_argument("--script-file", required=True, help="Path to the source script text file")

    return parser


def main(argv: list[str] | None = None) -> int:
    if argv == []:
        return 0

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "init":
        try:
            script_text = Path(args.script_file).read_text(encoding="utf-8")
        except OSError as exc:
            parser.error(f"could not read --script-file: {exc}")
        paths = create_project(Path(args.workspace), args.name, script_text)
        print(paths.root)
        return 0

    parser.error(f"Unhandled command {args.command!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
