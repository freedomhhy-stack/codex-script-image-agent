from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .project import project_paths
from .storage import read_json


class WorkflowError(RuntimeError):
    pass


def _read_json_or_workflow_error(path: Path, label: str) -> Any:
    try:
        return read_json(path)
    except OSError as exc:
        raise WorkflowError(f"{label} file is missing or unreadable: {path}") from exc
    except json.JSONDecodeError as exc:
        raise WorkflowError(f"{label} file contains invalid JSON: {path}") from exc


def _expect_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise WorkflowError(f"{label} must be a JSON object")
    return value


def _expect_list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise WorkflowError(f"{label} must be a JSON array")
    return value


def _character_id_for_error(character: dict[str, Any]) -> str:
    character_id = character.get("id")
    if not isinstance(character_id, str) or not character_id.strip():
        return "unknown-character"
    return character_id


def _shot_id_for_error(shot: dict[str, Any]) -> str:
    shot_id = shot.get("id")
    if not isinstance(shot_id, str) or not shot_id.strip():
        return "unknown-shot"
    return shot_id


def validate_ready_for_storyboards(project_root: Path) -> dict[str, int]:
    paths = project_paths(project_root)
    characters_data = _expect_object(
        _read_json_or_workflow_error(paths.characters_index, "characters index"),
        "characters index",
    )
    shot_data = _expect_object(
        _read_json_or_workflow_error(paths.shot_list, "shot list"),
        "shot list",
    )

    characters = _expect_list(characters_data.get("characters"), "characters")
    shots = _expect_list(shot_data.get("shots"), "shots")

    if shot_data.get("status") != "approved":
        raise WorkflowError("shot list must be approved before storyboard generation")
    if not shots:
        raise WorkflowError("shot list must contain at least one shot")

    for shot in shots:
        shot_obj = _expect_object(shot, "shot")
        shot_id = _shot_id_for_error(shot_obj)
        if "status" in shot_obj and shot_obj["status"] != "approved":
            raise WorkflowError(f"shot {shot_id} must be approved before storyboard generation")

    for character in characters:
        character_obj = _expect_object(character, "character")
        character_id = _character_id_for_error(character_obj)
        if character_obj.get("status") != "locked":
            raise WorkflowError(f"character {character_id} must be locked before storyboard generation")

    if not characters:
        raise WorkflowError("at least one locked character is required before storyboard generation")

    return {"characters": len(characters), "shots": len(shots)}
