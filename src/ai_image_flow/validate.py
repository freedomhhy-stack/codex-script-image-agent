from __future__ import annotations

from pathlib import Path
from typing import Any

from .project import project_paths
from .storage import read_json


class WorkflowError(RuntimeError):
    pass


def _expect_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise WorkflowError(f"{label} must be a JSON object")
    return value


def _expect_list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise WorkflowError(f"{label} must be a JSON array")
    return value


def validate_ready_for_storyboards(project_root: Path) -> dict[str, int]:
    paths = project_paths(project_root)
    characters_data = _expect_object(read_json(paths.characters_index), "characters index")
    shot_data = _expect_object(read_json(paths.shot_list), "shot list")

    characters = _expect_list(characters_data.get("characters"), "characters")
    shots = _expect_list(shot_data.get("shots"), "shots")

    if shot_data.get("status") != "approved":
        raise WorkflowError("shot list must be approved before storyboard generation")
    if not shots:
        raise WorkflowError("shot list must contain at least one shot")

    for character in characters:
        character_obj = _expect_object(character, "character")
        character_id = str(character_obj.get("id", "unknown-character"))
        if character_obj.get("status") != "locked":
            raise WorkflowError(f"character {character_id} must be locked before storyboard generation")

    if not characters:
        raise WorkflowError("at least one locked character is required before storyboard generation")

    return {"characters": len(characters), "shots": len(shots)}
