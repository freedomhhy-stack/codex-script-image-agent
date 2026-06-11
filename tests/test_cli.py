import json
import tempfile
import unittest
from pathlib import Path

from ai_image_flow.cli import main
from ai_image_flow.project import create_project
from ai_image_flow.storage import write_json


class CliTests(unittest.TestCase):
    def test_character_prompts_command_writes_prompt_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {
                            "id": "lead-a",
                            "display_name": "Lin Wei",
                            "role": "protagonist",
                            "age_range": "28-32",
                            "gender_presentation": "male",
                            "face_and_hair": "short black hair, tired eyes",
                            "body_type_and_posture": "lean build",
                            "outfit": "dark gray hoodie and black jeans",
                            "personality": "guarded but kind",
                            "continuity_notes": "scar above left eyebrow",
                            "status": "approved",
                        }
                    ],
                },
            )

            exit_code = main(["character-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 0)
            prompt_path = paths.root / "characters" / "lead-a" / "prompt.md"
            self.assertIn("face close-up", prompt_path.read_text(encoding="utf-8"))

    def test_shot_prompts_command_requires_ready_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            exit_code = main(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)

    def test_shot_prompts_command_writes_prompt_files_when_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {
                            "id": "lead-a",
                            "display_name": "Lin Wei",
                            "face_and_hair": "short black hair, tired eyes",
                            "body_type_and_posture": "lean build",
                            "outfit": "dark gray hoodie and black jeans",
                            "continuity_notes": "scar above left eyebrow",
                            "status": "locked",
                        }
                    ],
                },
            )
            write_json(
                paths.scenes_index,
                {
                    "status": "approved",
                    "scenes": [
                        {
                            "id": "scene-001",
                            "location": "old hallway",
                            "time_of_day": "night",
                            "mood": "uneasy",
                            "lighting_notes": "cold fluorescent",
                        }
                    ],
                },
            )
            write_json(
                paths.shot_list,
                {
                    "status": "approved",
                    "shots": [
                        {
                            "id": "shot-001",
                            "scene_id": "scene-001",
                            "shot_size": "medium close-up",
                            "camera_angle": "eye level",
                            "action": "Lin Wei opens the door",
                            "emotion": "suspicious",
                            "visual_intent": "introduce unease",
                            "lighting": "cold fluorescent light",
                        }
                    ],
                },
            )

            exit_code = main(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 0)
            prompt_path = paths.root / "shots" / "prompts" / "shot-001.md"
            self.assertIn(
                "Do not redesign locked characters", prompt_path.read_text(encoding="utf-8")
            )
            shot_data = json.loads(paths.shot_list.read_text(encoding="utf-8"))
            self.assertEqual(shot_data["shots"][0]["prompt_path"], "shots/prompts/shot-001.md")


if __name__ == "__main__":
    unittest.main()
