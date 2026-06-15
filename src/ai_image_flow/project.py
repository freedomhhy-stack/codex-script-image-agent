from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .storage import write_json, write_text


PINYIN_FALLBACKS = {
    "都": "du",
    "市": "shi",
    "夜": "ye",
    "归": "gui",
    "人": "ren",
}


@dataclass(frozen=True)
class ProjectPaths:
    root: Path
    raw_script: Path
    parsed_script: Path
    style_bible: Path
    characters_index: Path
    scenes_index: Path
    props_index: Path
    shot_list: Path
    review_notes: Path
    retry_log: Path


def slugify_project_name(name: str) -> str:
    pieces: list[str] = []
    has_unknown_non_ascii = False
    for char in name.strip():
        if char in PINYIN_FALLBACKS:
            pieces.append(f"-{PINYIN_FALLBACKS[char]}-")
        elif char.isascii() and char.isalnum():
            pieces.append(char.lower())
        else:
            if not char.isascii():
                has_unknown_non_ascii = True
            pieces.append("-")
    slug = re.sub(r"-+", "-", "".join(pieces)).strip("-")
    if not slug and has_unknown_non_ascii:
        digest = hashlib.sha1(name.strip().encode("utf-8")).hexdigest()[:8]
        return f"project-{digest}"
    return slug or "untitled-project"


def project_paths(root: Path) -> ProjectPaths:
    return ProjectPaths(
        root=root,
        raw_script=root / "script" / "raw.md",
        parsed_script=root / "script" / "parsed.json",
        style_bible=root / "bible" / "style.md",
        characters_index=root / "bible" / "characters.json",
        scenes_index=root / "bible" / "scenes.json",
        props_index=root / "bible" / "props.json",
        shot_list=root / "shots" / "shot-list.json",
        review_notes=root / "review" / "notes.md",
        retry_log=root / "review" / "retries.json",
    )


def create_project(workspace: Path, name: str, script_text: str) -> ProjectPaths:
    root = workspace / "projects" / slugify_project_name(name)
    paths = project_paths(root)

    if root.exists():
        raise FileExistsError(f"Project already exists: {root}")

    for directory in [
        root / "script",
        root / "bible",
        root / "characters",
        root / "scenes",
        root / "props",
        root / "shots" / "prompts",
        root / "shots" / "images",
        root / "review",
    ]:
        directory.mkdir(parents=True, exist_ok=True)

    write_text(paths.raw_script, script_text)
    write_json(paths.parsed_script, {"status": "draft", "characters": [], "scenes": [], "shots": []})
    write_text(paths.style_bible, "# Style Bible\n\nLive-action short drama, cinematic realism.\n")
    write_json(paths.characters_index, {"status": "draft", "characters": []})
    write_json(paths.scenes_index, {"status": "draft", "scenes": []})
    write_json(paths.props_index, {"status": "draft", "props": []})
    write_json(paths.shot_list, {"status": "draft", "shots": []})
    write_text(paths.review_notes, "# Review Notes\n")
    write_json(paths.retry_log, {"retries": []})
    return paths


def ensure_project_layout(root: Path) -> ProjectPaths:
    paths = project_paths(root)
    for directory in [
        root / "script",
        root / "bible",
        root / "characters",
        root / "scenes",
        root / "props",
        root / "shots" / "prompts",
        root / "shots" / "images",
        root / "review",
    ]:
        directory.mkdir(parents=True, exist_ok=True)

    _write_json_if_missing(paths.props_index, {"status": "draft", "props": []})
    return paths


def _write_json_if_missing(path: Path, data: dict[str, object] | list[object]) -> None:
    if not path.exists():
        write_json(path, data)
