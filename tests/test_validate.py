import tempfile
import unittest
from pathlib import Path

from ai_image_flow.project import create_project
from ai_image_flow.storage import write_json
from ai_image_flow.validate import WorkflowError, validate_ready_for_storyboards


class ValidateTests(unittest.TestCase):
    def test_storyboards_block_when_character_not_locked(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "approved"}
                    ],
                },
            )
            write_json(paths.shot_list, {"status": "approved", "shots": [{"id": "shot-001"}]})

            with self.assertRaisesRegex(WorkflowError, "lead-a must be locked"):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_shot_list_not_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}
                    ],
                },
            )
            write_json(paths.shot_list, {"status": "draft", "shots": [{"id": "shot-001"}]})

            with self.assertRaisesRegex(WorkflowError, "shot list must be approved"):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_shot_status_is_not_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}
                    ],
                },
            )
            write_json(
                paths.shot_list,
                {"status": "approved", "shots": [{"id": "shot-001", "status": "draft"}]},
            )

            with self.assertRaisesRegex(WorkflowError, "shot shot-001 must be approved"):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_shot_list_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}
                    ],
                },
            )
            write_json(paths.shot_list, {"status": "approved", "shots": []})

            with self.assertRaisesRegex(WorkflowError, "shot list must contain at least one shot"):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_characters_are_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(paths.characters_index, {"status": "approved", "characters": []})
            write_json(paths.shot_list, {"status": "approved", "shots": [{"id": "shot-001"}]})

            with self.assertRaisesRegex(
                WorkflowError, "at least one locked character is required"
            ):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_characters_index_contains_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            paths.characters_index.write_text("{", encoding="utf-8")
            write_json(paths.shot_list, {"status": "approved", "shots": [{"id": "shot-001"}]})

            with self.assertRaisesRegex(
                WorkflowError, "characters index file contains invalid JSON"
            ):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_shot_list_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}
                    ],
                },
            )
            paths.shot_list.unlink()

            with self.assertRaisesRegex(
                WorkflowError, "shot list file is missing or unreadable"
            ):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_block_when_shots_value_is_not_an_array(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}
                    ],
                },
            )
            write_json(paths.shot_list, {"status": "approved", "shots": "shot-001"})

            with self.assertRaisesRegex(WorkflowError, "shots must be a JSON array"):
                validate_ready_for_storyboards(paths.root)

    def test_storyboards_use_unknown_character_for_missing_blank_or_non_string_id(self):
        invalid_ids = [None, "", 7]
        for invalid_id in invalid_ids:
            with self.subTest(character_id=invalid_id), tempfile.TemporaryDirectory() as tmp:
                paths = create_project(Path(tmp), "Short Film", "A hallway scene")
                character = {"display_name": "Lin Wei", "status": "approved"}
                if invalid_id is not None:
                    character["id"] = invalid_id
                write_json(
                    paths.characters_index,
                    {"status": "approved", "characters": [character]},
                )
                write_json(
                    paths.shot_list,
                    {"status": "approved", "shots": [{"id": "shot-001"}]},
                )

                with self.assertRaisesRegex(WorkflowError, "unknown-character must be locked"):
                    validate_ready_for_storyboards(paths.root)

    def test_storyboards_ready_with_locked_characters_and_approved_shots(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}
                    ],
                },
            )
            write_json(paths.shot_list, {"status": "approved", "shots": [{"id": "shot-001"}]})

            result = validate_ready_for_storyboards(paths.root)

            self.assertEqual(result["characters"], 1)
            self.assertEqual(result["shots"], 1)


if __name__ == "__main__":
    unittest.main()
