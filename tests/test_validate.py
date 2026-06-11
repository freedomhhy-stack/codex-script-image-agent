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
