import json
import tempfile
import unittest
from pathlib import Path

from ai_image_flow.cli import main
from ai_image_flow.project import create_project, ensure_project_layout, slugify_project_name


class ProjectScaffoldTests(unittest.TestCase):
    def test_slugify_project_name(self):
        self.assertEqual(slugify_project_name("都市 夜归人"), "du-shi-ye-gui-ren")
        self.assertEqual(slugify_project_name("Short Film 01"), "short-film-01")

    def test_slugify_unknown_non_ascii_uses_digest_suffix(self):
        self.assertRegex(slugify_project_name("猫"), r"^project-[0-9a-f]{8}$")

    def test_create_project_writes_expected_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")

            self.assertEqual(paths.root, workspace / "projects" / "short-film-01")
            self.assertEqual(paths.raw_script.read_text(encoding="utf-8"), "INT. HALLWAY - NIGHT\n")
            self.assertTrue((paths.root / "script").is_dir())
            self.assertTrue((paths.root / "bible").is_dir())
            self.assertTrue((paths.root / "characters").is_dir())
            self.assertTrue((paths.root / "scenes").is_dir())
            self.assertTrue((paths.root / "props").is_dir())
            self.assertTrue((paths.root / "shots" / "prompts").is_dir())
            self.assertTrue((paths.root / "shots" / "images").is_dir())
            self.assertTrue((paths.root / "review").is_dir())

            parsed = json.loads(paths.parsed_script.read_text(encoding="utf-8"))
            self.assertEqual(parsed["status"], "draft")
            self.assertEqual(parsed["characters"], [])
            self.assertEqual(parsed["scenes"], [])
            self.assertEqual(parsed["shots"], [])

            style_bible = paths.style_bible.read_text(encoding="utf-8")
            self.assertIn("# Style Bible", style_bible)
            self.assertIn("Live-action short drama", style_bible)

            characters = json.loads(paths.characters_index.read_text(encoding="utf-8"))
            self.assertEqual(characters["status"], "draft")
            self.assertEqual(characters["characters"], [])

            scenes = json.loads(paths.scenes_index.read_text(encoding="utf-8"))
            self.assertEqual(scenes["status"], "draft")
            self.assertEqual(scenes["scenes"], [])

            props = json.loads(paths.props_index.read_text(encoding="utf-8"))
            self.assertEqual(props["status"], "draft")
            self.assertEqual(props["props"], [])

            shot_list = json.loads(paths.shot_list.read_text(encoding="utf-8"))
            self.assertEqual(shot_list["status"], "draft")
            self.assertEqual(shot_list["shots"], [])

            self.assertTrue(paths.review_notes.read_text(encoding="utf-8").startswith("# Review Notes"))

            retries = json.loads(paths.retry_log.read_text(encoding="utf-8"))
            self.assertEqual(retries["retries"], [])

    def test_ensure_project_layout_adds_new_asset_files_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            project_root = Path(tmp) / "projects" / "legacy"
            (project_root / "bible").mkdir(parents=True)
            existing_props = project_root / "bible" / "props.json"
            existing_props.write_text('{"status":"approved","props":[{"id":"key"}]}\n', encoding="utf-8")

            paths = ensure_project_layout(project_root)

            self.assertTrue((project_root / "scenes").is_dir())
            self.assertTrue((project_root / "props").is_dir())
            self.assertEqual(
                existing_props.read_text(encoding="utf-8"),
                '{"status":"approved","props":[{"id":"key"}]}\n',
            )

    def test_create_project_rejects_existing_project_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "ORIGINAL SCRIPT")

            with self.assertRaises(FileExistsError):
                create_project(workspace, "Short Film 01", "NEW SCRIPT")

            self.assertEqual(paths.raw_script.read_text(encoding="utf-8"), "ORIGINAL SCRIPT\n")

    def test_init_command_creates_project_from_script_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            script_path = workspace / "input.md"
            script_path.write_text("INT. HALLWAY - NIGHT", encoding="utf-8")

            exit_code = main(
                [
                    "init",
                    "--workspace",
                    str(workspace),
                    "--name",
                    "Short Film 01",
                    "--script-file",
                    str(script_path),
                ]
            )

            raw_script = workspace / "projects" / "short-film-01" / "script" / "raw.md"
            self.assertEqual(exit_code, 0)
            self.assertEqual(raw_script.read_text(encoding="utf-8"), "INT. HALLWAY - NIGHT\n")


if __name__ == "__main__":
    unittest.main()
