from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .project import project_paths
from .storage import read_json, read_text, write_json, write_text
from .validate import WorkflowError, validate_ready_for_storyboards


_SAFE_ASSET_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def safe_asset_id(value: object, label: str) -> str:
    if not isinstance(value, str) or not _SAFE_ASSET_ID_RE.fullmatch(value):
        raise WorkflowError(f"{label} must be a safe id")
    return value


def _expect_object(value: object, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise WorkflowError(f"{label} must be a JSON object")
    return value


def _expect_list(value: object, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise WorkflowError(f"{label} must be a JSON array")
    return value


def _read_json_or_workflow_error(path: Path, label: str) -> Any:
    try:
        return read_json(path)
    except OSError as exc:
        raise WorkflowError(f"{label} file is missing or unreadable: {path}") from exc
    except json.JSONDecodeError as exc:
        raise WorkflowError(f"{label} file contains invalid JSON: {path}") from exc


def _read_text_or_workflow_error(path: Path, label: str) -> str:
    try:
        return read_text(path)
    except OSError as exc:
        raise WorkflowError(f"{label} file is missing or unreadable: {path}") from exc


def _value(data: dict[str, Any], key: str, default: str = "") -> str:
    if key not in data:
        return default

    value = data[key]
    if value is None:
        return default

    if isinstance(value, list):
        return ", ".join(str(item) for item in value if item is not None)

    return str(value)


def build_character_reference_prompt(character: dict[str, Any], style_text: str) -> str:
    display_name = _value(character, "display_name")
    lines = [
        "Create one cinematic live-action character reference sheet on a pure white background.",
        "The image must contain four clearly separated panels in one canvas:",
        "1. front full-body view",
        "2. side full-body view",
        "3. back full-body view",
        "4. face close-up with neutral expression",
        "All panels must show the same person, same identity, same hairstyle, and same outfit.",
        "Use a clean studio reference look with no props, no shadows, no text labels, no watermark, and no environment.",
        "",
        f"Style direction: {style_text}",
        f"Character name: {display_name}",
        f"Story role: {_value(character, 'role')}",
        f"Age range: {_value(character, 'age_range')}",
        f"Gender presentation: {_value(character, 'gender_presentation')}",
        f"Face and hair: {_value(character, 'face_and_hair')}",
        f"Body type and posture: {_value(character, 'body_type_and_posture')}",
        f"Outfit: {_value(character, 'outfit')}",
        f"Personality cue: {_value(character, 'personality')}",
        f"Continuity notes: {_value(character, 'continuity_notes')}",
    ]
    return "\n".join(lines).strip() + "\n"


def build_shot_prompt(
    style_text: str,
    locked_characters: list[dict[str, Any]],
    scene: dict[str, Any],
    shot: dict[str, Any],
) -> str:
    character_lines = []
    for character in locked_characters:
        character_lines.append(
            "\n".join(
                [
                    f"- {_value(character, 'display_name')} ({_value(character, 'id')}):",
                    f"  Face and hair: {_value(character, 'face_and_hair')}",
                    f"  Body and posture: {_value(character, 'body_type_and_posture')}",
                    f"  Outfit: {_value(character, 'outfit')}",
                    f"  Continuity: {_value(character, 'continuity_notes')}",
                ]
            )
        )

    lines = [
        "Create one cinematic live-action storyboard frame.",
        "Do not redesign locked characters. Preserve their face, age, hairstyle, body type, outfit, and continuity notes from the locked character reference sheets.",
        "",
        f"Global style: {style_text}",
        "",
        "Locked characters:",
        *character_lines,
        "",
        "Scene:",
        f"Location: {_value(scene, 'location')}",
        f"Time of day: {_value(scene, 'time_of_day')}",
        f"Mood: {_value(scene, 'mood')}",
        f"Lighting notes: {_value(scene, 'lighting_notes', _value(shot, 'lighting'))}",
        "",
        "Shot:",
        f"Shot id: {_value(shot, 'id')}",
        f"Framing: {_value(shot, 'shot_size')}",
        f"Camera angle: {_value(shot, 'camera_angle')}",
        f"Action: {_value(shot, 'action')}",
        f"Emotion: {_value(shot, 'emotion')}",
        f"Visual intent: {_value(shot, 'visual_intent')}",
        f"Shot lighting: {_value(shot, 'lighting')}",
        "",
        "Avoid watermarks, subtitles, logos, text overlays, malformed hands, distorted faces, and extra characters.",
    ]
    return "\n".join(lines).strip() + "\n"


def write_character_prompts(project_root: Path) -> list[Path]:
    paths = project_paths(project_root)
    data = _expect_object(
        _read_json_or_workflow_error(paths.characters_index, "characters index"),
        "characters index",
    )
    characters = _expect_list(data.get("characters"), "characters")
    style_text = _read_text_or_workflow_error(paths.style_bible, "style bible")
    pending: list[tuple[Path, str, Path, str, Path, dict[str, Any]]] = []

    for character in characters:
        character = _expect_object(character, "character")
        character_id = safe_asset_id(character.get("id"), "character id")
        character_dir = project_root / "characters" / character_id
        prompt_path = character_dir / "prompt.md"
        spec_path = character_dir / "spec.md"
        status_path = character_dir / "status.json"
        prompt_text = build_character_reference_prompt(character, style_text)
        spec_text = "\n".join(
            [
                f"# {character.get('display_name', character_id)}",
                "",
                json_line(character),
            ]
        )
        status_data = {
            "id": character_id,
            "status": character.get("status", "draft"),
            "reference_sheet_path": f"characters/{character_id}/reference-sheet.png",
            "prompt_path": f"characters/{character_id}/prompt.md",
        }
        pending.append(
            (prompt_path, prompt_text, spec_path, spec_text, status_path, status_data)
        )

    written: list[Path] = []
    for prompt_path, prompt_text, spec_path, spec_text, status_path, status_data in pending:
        write_text(prompt_path, prompt_text)
        write_text(spec_path, spec_text)
        write_json(
            status_path,
            status_data,
        )
        written.append(prompt_path)

    return written


def json_line(data: dict[str, Any]) -> str:
    return "```json\n" + json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n```"


def write_shot_prompts(project_root: Path) -> list[Path]:
    validate_ready_for_storyboards(project_root)
    paths = project_paths(project_root)
    style_text = _read_text_or_workflow_error(paths.style_bible, "style bible")
    character_data = _expect_object(
        _read_json_or_workflow_error(paths.characters_index, "characters index"),
        "characters index",
    )
    scene_data = _expect_object(
        _read_json_or_workflow_error(paths.scenes_index, "scenes index"),
        "scenes index",
    )
    shot_data = _expect_object(
        _read_json_or_workflow_error(paths.shot_list, "shot list"),
        "shot list",
    )

    characters: list[dict[str, Any]] = []
    for character in _expect_list(character_data.get("characters"), "characters"):
        character = _expect_object(character, "character")
        safe_asset_id(character.get("id"), "character id")
        characters.append(character)

    scenes: dict[str, dict[str, Any]] = {}
    for scene in _expect_list(scene_data.get("scenes"), "scenes"):
        scene = _expect_object(scene, "scene")
        scene_id = scene.get("id")
        if not isinstance(scene_id, str) or not scene_id:
            raise WorkflowError("scene id must be a non-empty string")
        scenes[scene_id] = scene

    shots = _expect_list(shot_data.get("shots"), "shots")
    pending: list[tuple[Path, str, dict[str, Any], str]] = []
    for shot in shots:
        shot = _expect_object(shot, "shot")
        shot_id = safe_asset_id(shot.get("id"), "shot id")
        scene_id = shot.get("scene_id")
        if not isinstance(scene_id, str) or not scene_id.strip():
            raise WorkflowError(f"shot {shot_id} must reference a scene id")
        if scene_id not in scenes:
            raise WorkflowError(f"shot {shot_id} references unknown scene id {scene_id}")
        scene = scenes[scene_id]
        prompt = build_shot_prompt(style_text, characters, scene, shot)
        prompt_path = project_root / "shots" / "prompts" / f"{shot_id}.md"
        pending.append((prompt_path, prompt, shot, shot_id))

    written: list[Path] = []
    for prompt_path, prompt, shot, shot_id in pending:
        write_text(prompt_path, prompt)
        shot["prompt_path"] = f"shots/prompts/{shot_id}.md"
        shot.setdefault("image_path", f"shots/images/{shot_id}.png")
        shot.setdefault("status", "draft")
        shot.setdefault("retry_count", 0)
        written.append(prompt_path)

    write_json(paths.shot_list, shot_data)
    return written
