import unittest

from ai_image_flow.prompts import build_character_reference_prompt, build_shot_prompt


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


if __name__ == "__main__":
    unittest.main()
