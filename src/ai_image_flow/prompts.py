from __future__ import annotations

from typing import Any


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
