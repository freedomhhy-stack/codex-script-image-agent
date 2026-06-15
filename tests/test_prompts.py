import json
import tempfile
import unittest
from pathlib import Path

from ai_image_flow.project import create_project
from ai_image_flow.prompts import (
    build_character_reference_prompt,
    build_prop_reference_prompt,
    build_scene_reference_prompt,
    build_shot_prompt,
    write_prop_prompts,
    write_scene_prompts,
)
from ai_image_flow.storage import read_json, write_json


class PromptTests(unittest.TestCase):
    def test_build_character_reference_prompt_requires_white_background_and_face_closeup(self):
        character = {
            "display_name": "Lin Wei",
            "role": "protagonist",
            "age_range": "28-32",
            "gender_presentation": "male",
            "face_and_hair": "short black hair, tired eyes, scar above left eyebrow",
            "body_type_and_posture": "lean build, slightly hunched posture",
            "outfit": "dark gray hoodie, black jeans, worn sneakers",
            "personality": "guarded but kind",
            "continuity_notes": "scar must stay above the left eyebrow",
        }

        prompt = build_character_reference_prompt(character, "cinematic live-action realism")

        self.assertIn("pure white background", prompt)
        self.assertIn("front full-body view", prompt)
        self.assertIn("side full-body view", prompt)
        self.assertIn("back full-body view", prompt)
        self.assertIn("face close-up", prompt)
        self.assertIn("same person", prompt)
        self.assertIn("scar must stay above the left eyebrow", prompt)

    def test_build_character_reference_prompt_omits_none_values(self):
        character = {
            "display_name": "Lin Wei",
            "role": None,
            "age_range": 31,
            "face_and_hair": ["short black hair", None, "tired eyes"],
            "outfit": ["dark gray hoodie", "black jeans", None],
            "continuity_notes": None,
        }

        prompt = build_character_reference_prompt(character, "cinematic live-action realism")

        self.assertNotIn("None", prompt)
        self.assertIn("Age range: 31", prompt)
        self.assertIn("Face and hair: short black hair, tired eyes", prompt)
        self.assertIn("Outfit: dark gray hoodie, black jeans", prompt)
        self.assertTrue(prompt.endswith("\n"))

    def test_build_shot_prompt_preserves_locked_character_identity(self):
        style = "Live-action short drama, cinematic realism, cold fluorescent lighting."
        characters = [
            {
                "id": "lead-a",
                "display_name": "Lin Wei",
                "face_and_hair": "short black hair, tired eyes, scar above left eyebrow",
                "body_type_and_posture": "lean build, slightly hunched posture",
                "outfit": "dark gray hoodie, black jeans, worn sneakers",
                "continuity_notes": "same scar and outfit as reference sheet",
            }
        ]
        scene = {"location": "old apartment hallway", "time_of_day": "night", "mood": "uneasy"}
        shot = {
            "id": "shot-001",
            "shot_size": "medium close-up",
            "camera_angle": "eye level",
            "action": "Lin Wei opens the apartment door and looks into the hallway",
            "emotion": "suspicious",
            "visual_intent": "introduce unease",
            "lighting": "cold fluorescent ceiling light",
        }

        prompt = build_shot_prompt(style, characters, scene, shot)

        self.assertIn("Do not redesign locked characters", prompt)
        self.assertIn("Lin Wei", prompt)
        self.assertIn("medium close-up", prompt)
        self.assertIn("old apartment hallway", prompt)
        self.assertIn("cold fluorescent ceiling light", prompt)

    def test_build_shot_prompt_falls_back_to_shot_lighting_when_scene_lighting_is_null(self):
        style = "Live-action short drama, cinematic realism."
        characters = [
            {
                "id": "lead-a",
                "display_name": "Lin Wei",
                "face_and_hair": "short black hair, tired eyes",
                "body_type_and_posture": "lean build",
                "outfit": "dark gray hoodie",
                "continuity_notes": "same outfit as reference sheet",
            }
        ]
        scene = {"location": "old apartment hallway", "lighting_notes": None}
        shot = {
            "id": "shot-001",
            "shot_size": "medium close-up",
            "camera_angle": "eye level",
            "action": "Lin Wei looks into the hallway",
            "emotion": "suspicious",
            "visual_intent": "introduce unease",
            "lighting": "cold fluorescent ceiling light",
        }

        prompt = build_shot_prompt(style, characters, scene, shot)

        self.assertIn("Lighting notes: cold fluorescent ceiling light", prompt)
        self.assertNotIn("None", prompt)

    def test_build_scene_reference_prompt_requires_overview_without_people(self):
        scene = {
            "id": "harbor-lighthouse",
            "set_name": "Harbor Lighthouse",
            "location": "stormy harbor lighthouse interior and cliff exterior",
            "time_of_day": "night",
            "mood": "isolated and tense",
            "visual_description": "salt-stained stone tower, iron stairs, lantern room",
            "spatial_layout": "spiral stairs connect entry, watch room, lantern room, and cliff path",
            "key_areas": ["cliff approach", "tower entry", "lantern room"],
            "continuity_constraints": "keep the red signal lantern visible from exterior angles",
        }

        prompt = build_scene_reference_prompt(scene, "cinematic realism", "overview")

        self.assertIn("wide establishing view or bird's-eye view", prompt)
        self.assertIn("No people", prompt)
        self.assertIn("spatial layout", prompt)
        self.assertIn("red signal lantern", prompt)

    def test_build_prop_reference_prompt_requires_white_background_four_views(self):
        prop = {
            "display_name": "Signal Lantern",
            "story_function": "recurring clue and lighting source",
            "visual_description": "old brass lantern with cracked red glass",
            "materials": "brass, red glass, blackened iron handle",
            "scale": "handheld",
            "continuity_notes": "cracked red glass must remain visible",
        }

        prompt = build_prop_reference_prompt(prop, "cinematic realism")

        self.assertIn("pure white background", prompt)
        self.assertIn("front view", prompt)
        self.assertIn("side view", prompt)
        self.assertIn("back view", prompt)
        self.assertIn("detail close-up", prompt)
        self.assertIn("cracked red glass", prompt)

    def test_write_scene_prompts_creates_four_view_prompts_and_updates_scene_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A lighthouse scene")
            write_json(
                paths.scenes_index,
                {
                    "status": "approved",
                    "scenes": [
                        {
                            "id": "harbor-lighthouse",
                            "set_name": "Harbor Lighthouse",
                            "location": "stormy harbor cliff",
                            "visual_description": "stone lighthouse and lantern room",
                            "spatial_layout": "cliff path leads to tower entry and upper lantern room",
                        }
                    ],
                },
            )

            written = write_scene_prompts(paths.root)

            self.assertEqual(len(written), 4)
            self.assertEqual(
                [path.name for path in written],
                ["overview.md", "angle-01.md", "angle-02.md", "angle-03.md"],
            )
            overview = (paths.root / "scenes" / "harbor-lighthouse" / "prompts" / "overview.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("wide establishing view or bird's-eye view", overview)
            scene_data = read_json(paths.scenes_index)
            views = scene_data["scenes"][0]["reference_views"]
            self.assertEqual(len(views), 4)
            self.assertEqual(views[0]["image_path"], "scenes/harbor-lighthouse/images/overview.png")

    def test_write_prop_prompts_creates_reference_prompt_and_updates_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A lighthouse scene")
            write_json(
                paths.props_index,
                {
                    "status": "approved",
                    "props": [
                        {
                            "id": "signal-lantern",
                            "display_name": "Signal Lantern",
                            "story_function": "recurring clue",
                            "visual_description": "brass lantern with cracked red glass",
                            "status": "approved",
                        }
                    ],
                },
            )

            written = write_prop_prompts(paths.root)

            self.assertEqual(written, [paths.root / "props" / "signal-lantern" / "prompt.md"])
            prompt = written[0].read_text(encoding="utf-8")
            self.assertIn("detail close-up", prompt)
            props = read_json(paths.props_index)
            self.assertEqual(props["props"][0]["image_path"], "props/signal-lantern/reference-sheet.png")


if __name__ == "__main__":
    unittest.main()
