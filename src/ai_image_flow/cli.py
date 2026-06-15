from __future__ import annotations

import argparse
from pathlib import Path
from urllib.parse import quote

from .prompts import (
    write_character_prompts,
    write_prop_prompts,
    write_scene_prompts,
)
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

    scene_prompts_parser = subparsers.add_parser(
        "scene-prompts", help="Write scene reference prompt files"
    )
    scene_prompts_parser.add_argument("--project", required=True, help="Project root directory")

    prop_prompts_parser = subparsers.add_parser(
        "prop-prompts", help="Write key prop reference prompt files"
    )
    prop_prompts_parser.add_argument("--project", required=True, help="Project root directory")

    retry_parser = subparsers.add_parser("retry", help="Record a targeted retry reason")
    retry_parser.add_argument("--project", required=True, help="Project root directory")
    retry_parser.add_argument("--asset-id", required=True, help="Asset identifier")
    retry_parser.add_argument("--failure-class", required=True, help="Retry failure class")
    retry_parser.add_argument("--reason", required=True, help="Human review reason for retry")
    retry_parser.add_argument("--previous-prompt", required=True, help="Previous prompt path")
    retry_parser.add_argument("--retry-prompt", required=True, help="Retry prompt path")

    web_parser = subparsers.add_parser("web", help="Start the local read-only dashboard")
    web_parser.add_argument("--workspace", default=".", help="Workspace directory")
    web_parser.add_argument("--host", default="127.0.0.1", help="Bind host")
    web_parser.add_argument("--port", type=int, default=8765, help="Bind port")
    web_parser.add_argument("--project", help="Project id to open in the printed dashboard URL")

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

    if args.command == "scene-prompts":
        try:
            written = write_scene_prompts(Path(args.project))
        except WorkflowError as exc:
            print(f"blocked: {exc}")
            return 1
        for prompt_path in written:
            print(prompt_path)
        return 0

    if args.command == "prop-prompts":
        try:
            written = write_prop_prompts(Path(args.project))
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

    if args.command == "web":
        workspace = Path(args.workspace)
        print(dashboard_url(args.host, args.port, args.project), flush=True)
        try:
            run_web_dashboard(workspace, host=args.host, port=args.port, project=args.project)
        except RuntimeError as exc:
            print(f"blocked: {exc}")
            return 1
        return 0

    parser.error(f"Unhandled command {args.command!r}")
    return 2


def dashboard_url(host: str, port: int, project: str | None = None) -> str:
    base_url = f"http://{host}:{port}"
    if project:
        base_url = f"{base_url}/projects/{quote(project)}"
    return f"Dashboard: {base_url}"


def run_web_dashboard(
    workspace: Path,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    project: str | None = None,
) -> None:
    try:
        import uvicorn

        from .web import create_app
    except ImportError as exc:
        raise RuntimeError("install Web support with `pip install -e .[web]`") from exc

    uvicorn.run(create_app(workspace), host=host, port=port)


if __name__ == "__main__":
    raise SystemExit(main())
