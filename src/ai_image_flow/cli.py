from __future__ import annotations

import argparse
from pathlib import Path

from .prompts import write_character_prompts, write_shot_prompts
from .project import create_project
from .retries import record_retry
from .validate import WorkflowError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-image-flow")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new image-flow project")
    init_parser.add_argument("--workspace", default=".", help="Workspace directory")
    init_parser.add_argument("--name", required=True, help="Project display name")
    init_parser.add_argument("--script-file", required=True, help="Path to the source script text file")

    character_prompts_parser = subparsers.add_parser(
        "character-prompts", help="Write character reference prompt files"
    )
    character_prompts_parser.add_argument("--project", required=True, help="Project root directory")

    shot_prompts_parser = subparsers.add_parser(
        "shot-prompts", help="Write storyboard shot prompt files"
    )
    shot_prompts_parser.add_argument("--project", required=True, help="Project root directory")

    retry_parser = subparsers.add_parser("retry", help="Record a targeted retry reason")
    retry_parser.add_argument("--project", required=True, help="Project root directory")
    retry_parser.add_argument("--asset-id", required=True, help="Character or shot identifier")
    retry_parser.add_argument("--failure-class", required=True, help="Retry failure class")
    retry_parser.add_argument("--reason", required=True, help="Human review reason for retry")
    retry_parser.add_argument("--previous-prompt", required=True, help="Previous prompt path")
    retry_parser.add_argument("--retry-prompt", required=True, help="Retry prompt path")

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
        try:
            paths = create_project(Path(args.workspace), args.name, script_text)
        except FileExistsError as exc:
            print(f"blocked: {exc}")
            return 1
        print(paths.root)
        return 0

    if args.command == "character-prompts":
        try:
            written = write_character_prompts(Path(args.project))
        except WorkflowError as exc:
            print(f"blocked: {exc}")
            return 1
        for prompt_path in written:
            print(prompt_path)
        return 0

    if args.command == "shot-prompts":
        try:
            written = write_shot_prompts(Path(args.project))
        except WorkflowError as exc:
            print(f"blocked: {exc}")
            return 1
        for prompt_path in written:
            print(prompt_path)
        return 0

    if args.command == "retry":
        try:
            entry = record_retry(
                Path(args.project),
                asset_id=args.asset_id,
                failure_class=args.failure_class,
                reason=args.reason,
                previous_prompt_path=args.previous_prompt,
                retry_prompt_path=args.retry_prompt,
            )
        except ValueError as exc:
            print(f"blocked: {exc}")
            return 1
        print(entry.asset_id)
        return 0

    parser.error(f"Unhandled command {args.command!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
