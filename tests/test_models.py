import unittest

from ai_image_flow.models import (
    Character,
    RetryEntry,
    Scene,
    Shot,
    assert_failure_class,
    assert_status,
)


class ModelTests(unittest.TestCase):
    def test_assert_status_accepts_known_statuses(self):
        self.assertEqual(assert_status("draft"), "draft")
        self.assertEqual(assert_status("approved"), "approved")
        self.assertEqual(assert_status("locked"), "locked")
        self.assertEqual(assert_status("needs_retry"), "needs_retry")

    def test_assert_status_rejects_unknown_status(self):
        with self.assertRaisesRegex(ValueError, "Unknown status"):
            assert_status("done")

    def test_assert_failure_class_rejects_unknown_class(self):
        with self.assertRaisesRegex(ValueError, "Unknown failure class"):
            assert_failure_class("bad_picture")

    def test_character_to_dict_uses_reference_sheet_path(self):
        character = Character(
            id="lead-a",
            display_name="Lin Wei",
            role="protagonist",
            age_range="28-32",
            gender_presentation="male",
            face_and_hair="short black hair, tired eyes",
            body_type_and_posture="lean, slightly hunched",
            outfit="dark gray hoodie and black jeans",
            personality="guarded but kind",
            continuity_notes="scar above left eyebrow",
            reference_sheet_path="characters/lead-a/reference-sheet.png",
            status="locked",
        )

        self.assertEqual(character.to_dict()["reference_sheet_path"], "characters/lead-a/reference-sheet.png")
        self.assertEqual(character.to_dict()["status"], "locked")

    def test_character_rejects_unknown_status(self):
        with self.assertRaisesRegex(ValueError, "Unknown status"):
            Character(
                id="lead-a",
                display_name="Lin Wei",
                role="protagonist",
                age_range="28-32",
                gender_presentation="male",
                face_and_hair="short black hair, tired eyes",
                body_type_and_posture="lean, slightly hunched",
                outfit="dark gray hoodie and black jeans",
                personality="guarded but kind",
                continuity_notes="scar above left eyebrow",
                reference_sheet_path="characters/lead-a/reference-sheet.png",
                status="done",
            )

    def test_scene_to_dict_returns_key_props_as_json_like_list(self):
        scene = Scene(
            id="scene-001",
            name="Apartment Hallway",
            location="old apartment hallway",
            time_of_day="night",
            mood="uneasy",
            key_props=["flickering light", "steel door"],
            lighting_notes="cold fluorescent light",
            continuity_constraints="Keep the hallway narrow and worn.",
        )

        self.assertEqual(scene.key_props, ("flickering light", "steel door"))
        self.assertEqual(scene.to_dict()["key_props"], ["flickering light", "steel door"])

    def test_scene_rejects_string_key_props(self):
        with self.assertRaisesRegex(ValueError, "Scene key_props must be a list or tuple of strings"):
            Scene(
                id="scene-001",
                name="Apartment Hallway",
                location="old apartment hallway",
                time_of_day="night",
                mood="uneasy",
                key_props="door",
                lighting_notes="cold fluorescent light",
                continuity_constraints="Keep the hallway narrow and worn.",
            )

    def test_scene_rejects_non_string_key_props_items(self):
        with self.assertRaisesRegex(ValueError, "Scene key_props must be a list or tuple of strings"):
            Scene(
                id="scene-001",
                name="Apartment Hallway",
                location="old apartment hallway",
                time_of_day="night",
                mood="uneasy",
                key_props=["door", 3],
                lighting_notes="cold fluorescent light",
                continuity_constraints="Keep the hallway narrow and worn.",
            )

    def test_scene_rejects_mapping_key_props(self):
        with self.assertRaisesRegex(ValueError, "Scene key_props must be a list or tuple of strings"):
            Scene(
                id="scene-001",
                name="Apartment Hallway",
                location="old apartment hallway",
                time_of_day="night",
                mood="uneasy",
                key_props={"door": "red"},
                lighting_notes="cold fluorescent light",
                continuity_constraints="Keep the hallway narrow and worn.",
            )

    def test_shot_to_dict_tracks_retry_count(self):
        shot = Shot(
            id="shot-001",
            scene_id="scene-001",
            order=1,
            characters=["lead-a"],
            action="Lin Wei opens the apartment door",
            emotion="suspicious",
            shot_size="medium close-up",
            camera_angle="eye level",
            location="old apartment hallway",
            lighting="cold fluorescent light",
            visual_intent="introduce unease",
            prompt_path="shots/prompts/shot-001.md",
            image_path="shots/images/shot-001.png",
            status="draft",
            retry_count=0,
        )

        data = shot.to_dict()
        self.assertEqual(data["id"], "shot-001")
        self.assertEqual(data["retry_count"], 0)
        self.assertEqual(data["characters"], ["lead-a"])

    def test_shot_rejects_string_characters(self):
        with self.assertRaisesRegex(ValueError, "Shot characters must be a list or tuple of strings"):
            Shot(
                id="shot-001",
                scene_id="scene-001",
                order=1,
                characters="lead-a",
                action="Lin Wei opens the apartment door",
                emotion="suspicious",
                shot_size="medium close-up",
                camera_angle="eye level",
                location="old apartment hallway",
                lighting="cold fluorescent light",
                visual_intent="introduce unease",
                prompt_path="shots/prompts/shot-001.md",
                image_path="shots/images/shot-001.png",
            )

    def test_shot_rejects_non_string_characters_items(self):
        with self.assertRaisesRegex(ValueError, "Shot characters must be a list or tuple of strings"):
            Shot(
                id="shot-001",
                scene_id="scene-001",
                order=1,
                characters=["lead-a", 7],
                action="Lin Wei opens the apartment door",
                emotion="suspicious",
                shot_size="medium close-up",
                camera_angle="eye level",
                location="old apartment hallway",
                lighting="cold fluorescent light",
                visual_intent="introduce unease",
                prompt_path="shots/prompts/shot-001.md",
                image_path="shots/images/shot-001.png",
            )

    def test_shot_rejects_mapping_characters(self):
        with self.assertRaisesRegex(ValueError, "Shot characters must be a list or tuple of strings"):
            Shot(
                id="shot-001",
                scene_id="scene-001",
                order=1,
                characters={"lead-a": "Lin"},
                action="Lin Wei opens the apartment door",
                emotion="suspicious",
                shot_size="medium close-up",
                camera_angle="eye level",
                location="old apartment hallway",
                lighting="cold fluorescent light",
                visual_intent="introduce unease",
                prompt_path="shots/prompts/shot-001.md",
                image_path="shots/images/shot-001.png",
            )

    def test_shot_rejects_non_positive_order(self):
        with self.assertRaisesRegex(ValueError, "Shot order must be greater than zero"):
            Shot(
                id="shot-001",
                scene_id="scene-001",
                order=0,
                characters=["lead-a"],
                action="Lin Wei opens the apartment door",
                emotion="suspicious",
                shot_size="medium close-up",
                camera_angle="eye level",
                location="old apartment hallway",
                lighting="cold fluorescent light",
                visual_intent="introduce unease",
                prompt_path="shots/prompts/shot-001.md",
                image_path="shots/images/shot-001.png",
            )

    def test_shot_rejects_negative_retry_count(self):
        with self.assertRaisesRegex(ValueError, "Shot retry_count must be zero or greater"):
            Shot(
                id="shot-001",
                scene_id="scene-001",
                order=1,
                characters=["lead-a"],
                action="Lin Wei opens the apartment door",
                emotion="suspicious",
                shot_size="medium close-up",
                camera_angle="eye level",
                location="old apartment hallway",
                lighting="cold fluorescent light",
                visual_intent="introduce unease",
                prompt_path="shots/prompts/shot-001.md",
                image_path="shots/images/shot-001.png",
                retry_count=-1,
            )

    def test_retry_entry_validates_failure_class_and_status(self):
        entry = RetryEntry(
            asset_id="shot-001",
            failure_class="shot_misread",
            reason="The image shows the wrong character opening the door.",
            previous_prompt_path="shots/prompts/shot-001.md",
            retry_prompt_path="shots/prompts/shot-001-retry-001.md",
            timestamp="2026-06-11T12:00:00+08:00",
            result_status="needs_retry",
        )

        self.assertEqual(entry.to_dict()["failure_class"], "shot_misread")
        self.assertEqual(entry.to_dict()["result_status"], "needs_retry")

    def test_retry_entry_rejects_blank_reason(self):
        with self.assertRaisesRegex(ValueError, "Retry reason must not be empty"):
            RetryEntry(
                asset_id="shot-001",
                failure_class="shot_misread",
                reason="   ",
                previous_prompt_path="shots/prompts/shot-001.md",
                retry_prompt_path="shots/prompts/shot-001-retry-001.md",
                timestamp="2026-06-11T12:00:00+08:00",
                result_status="needs_retry",
            )

    def test_collection_fields_are_not_mutable_after_construction(self):
        key_props = ["flickering light"]
        characters = ["lead-a"]

        scene = Scene(
            id="scene-001",
            name="Apartment Hallway",
            location="old apartment hallway",
            time_of_day="night",
            mood="uneasy",
            key_props=key_props,
            lighting_notes="cold fluorescent light",
            continuity_constraints="Keep the hallway narrow and worn.",
        )
        shot = Shot(
            id="shot-001",
            scene_id="scene-001",
            order=1,
            characters=characters,
            action="Lin Wei opens the apartment door",
            emotion="suspicious",
            shot_size="medium close-up",
            camera_angle="eye level",
            location="old apartment hallway",
            lighting="cold fluorescent light",
            visual_intent="introduce unease",
            prompt_path="shots/prompts/shot-001.md",
            image_path="shots/images/shot-001.png",
        )

        key_props.append("steel door")
        characters.append("extra")

        self.assertEqual(scene.key_props, ("flickering light",))
        self.assertEqual(shot.characters, ("lead-a",))

    def test_cli_main_is_importable_and_callable(self):
        from ai_image_flow.cli import main

        self.assertTrue(callable(main))
        self.assertEqual(main([]), 0)


if __name__ == "__main__":
    unittest.main()
