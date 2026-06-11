import json
import tempfile
import unittest
from pathlib import Path

from ai_image_flow.project import create_project, slugify_project_name


class ProjectScaffoldTests(unittest.TestCase):
    def test_slugify_project_name(self):
        self.assertEqual(slugify_project_name("都市 夜归人"), "du-shi-ye-gui-ren")
        self.assertEqual(slugify_project_name("Short Film 01"), "short-film-01")

    def test_create_project_writes_expected_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")

            self.assertEqual(paths.root, workspace / "projects" / "short-film-01")
            self.assertEqual(paths.raw_script.read_text(encoding="utf-8"), "INT. HALLWAY - NIGHT\n")
            self.assertTrue((paths.root / "script").is_dir())
            self.assertTrue((paths.root / "bible").is_dir())
            self.assertTrue((paths.root / "characters").is_dir())
            self.assertTrue((paths.root / "shots" / "prompts").is_dir())
            self.assertTrue((paths.root / "shots" / "images").is_dir())
            self.assertTrue((paths.root / "review").is_dir())

            parsed = json.loads(paths.parsed_script.read_text(encoding="utf-8"))
            self.assertEqual(parsed["status"], "draft")
            self.assertEqual(parsed["characters"], [])
            self.assertEqual(parsed["scenes"], [])
            self.assertEqual(parsed["shots"], [])


if __name__ == "__main__":
    unittest.main()
