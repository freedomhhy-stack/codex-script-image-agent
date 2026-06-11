import unittest

from ai_image_flow.models import (
    Character,
    RetryEntry,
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


if __name__ == "__main__":
    unittest.main()
