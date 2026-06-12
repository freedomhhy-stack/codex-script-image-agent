import tempfile
import unittest
from pathlib import Path

from ai_image_flow.project import create_project
from ai_image_flow.retries import record_retry
from ai_image_flow.storage import read_json


class RetryTests(unittest.TestCase):
    def test_record_retry_appends_retry_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            entry = record_retry(
                paths.root,
                asset_id="shot-001",
                failure_class="shot_misread",
                reason="The frame shows the wrong door.",
                previous_prompt_path="shots/prompts/shot-001.md",
                retry_prompt_path="shots/prompts/shot-001-retry-001.md",
                timestamp="2026-06-11T12:00:00+08:00",
            )

            data = read_json(paths.retry_log)
            self.assertEqual(entry.asset_id, "shot-001")
            self.assertEqual(len(data["retries"]), 1)
            self.assertEqual(data["retries"][0]["result_status"], "needs_retry")

    def test_record_retry_appends_second_retry_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            record_retry(
                paths.root,
                asset_id="shot-001",
                failure_class="shot_misread",
                reason="The frame shows the wrong door.",
                previous_prompt_path="shots/prompts/shot-001.md",
                retry_prompt_path="shots/prompts/shot-001-retry-001.md",
                timestamp="2026-06-11T12:00:00+08:00",
            )
            record_retry(
                paths.root,
                asset_id="shot-002",
                failure_class="visual_artifact",
                reason="The hand has extra fingers.",
                previous_prompt_path="shots/prompts/shot-002.md",
                retry_prompt_path="shots/prompts/shot-002-retry-001.md",
                timestamp="2026-06-11T12:05:00+08:00",
            )

            data = read_json(paths.retry_log)
            self.assertEqual(len(data["retries"]), 2)
            self.assertEqual(data["retries"][0]["asset_id"], "shot-001")
            self.assertEqual(data["retries"][1]["asset_id"], "shot-002")

    def test_record_retry_creates_missing_retry_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            paths.retry_log.unlink()

            record_retry(
                paths.root,
                asset_id="shot-001",
                failure_class="shot_misread",
                reason="The frame shows the wrong door.",
                previous_prompt_path="shots/prompts/shot-001.md",
                retry_prompt_path="shots/prompts/shot-001-retry-001.md",
                timestamp="2026-06-11T12:00:00+08:00",
            )

            data = read_json(paths.retry_log)
            self.assertEqual(len(data["retries"]), 1)
            self.assertEqual(data["retries"][0]["asset_id"], "shot-001")


if __name__ == "__main__":
    unittest.main()
