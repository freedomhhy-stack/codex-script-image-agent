import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from ai_image_flow.cli import main
from ai_image_flow.project import create_project
from ai_image_flow.storage import read_json, write_json


class CliTests(unittest.TestCase):
    def run_command(self, argv):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            try:
                exit_code = main(argv)
            except SystemExit as exc:
                exit_code = exc.code
        return exit_code, output.getvalue()

    def write_ready_storyboard_inputs(self, paths, shot_overrides=None):
        shot = {
            "id": "shot-001",
            "scene_id": "scene-001",
            "shot_size": "medium close-up",
            "camera_angle": "eye level",
            "action": "Lin Wei opens the door",
            "emotion": "suspicious",
            "visual_intent": "introduce unease",
            "lighting": "cold fluorescent light",
        }
        if shot_overrides:
            shot.update(shot_overrides)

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
        write_json(paths.shot_list, {"status": "approved", "shots": [shot]})

    def test_retry_command_records_retry_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            exit_code, output = self.run_command(
                [
                    "retry",
                    "--project",
                    str(paths.root),
                    "--asset-id",
                    "shot-001",
                    "--failure-class",
                    "shot_misread",
                    "--reason",
                    "The frame shows the wrong door.",
                    "--previous-prompt",
                    "shots/prompts/shot-001.md",
                    "--retry-prompt",
                    "shots/prompts/shot-001-retry-001.md",
                ]
            )

            data = read_json(paths.retry_log)
            self.assertEqual(exit_code, 0)
            self.assertEqual(output, "shot-001\n")
            self.assertEqual(len(data["retries"]), 1)
            self.assertEqual(data["retries"][0]["asset_id"], "shot-001")

    def test_retry_command_blocks_unknown_failure_class(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            exit_code, output = self.run_command(
                [
                    "retry",
                    "--project",
                    str(paths.root),
                    "--asset-id",
                    "shot-001",
                    "--failure-class",
                    "not-a-class",
                    "--reason",
                    "The frame shows the wrong door.",
                    "--previous-prompt",
                    "shots/prompts/shot-001.md",
                    "--retry-prompt",
                    "shots/prompts/shot-001-retry-001.md",
                ]
            )

            data = read_json(paths.retry_log)
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))
            self.assertEqual(data["retries"], [])

    def test_retry_command_blocks_blank_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            exit_code, output = self.run_command(
                [
                    "retry",
                    "--project",
                    str(paths.root),
                    "--asset-id",
                    "shot-001",
                    "--failure-class",
                    "shot_misread",
                    "--reason",
                    "   ",
                    "--previous-prompt",
                    "shots/prompts/shot-001.md",
                    "--retry-prompt",
                    "shots/prompts/shot-001-retry-001.md",
                ]
            )

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_retry_command_blocks_array_retry_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(paths.retry_log, [])

            exit_code, output = self.run_command(
                [
                    "retry",
                    "--project",
                    str(paths.root),
                    "--asset-id",
                    "shot-001",
                    "--failure-class",
                    "shot_misread",
                    "--reason",
                    "The frame shows the wrong door.",
                    "--previous-prompt",
                    "shots/prompts/shot-001.md",
                    "--retry-prompt",
                    "shots/prompts/shot-001-retry-001.md",
                ]
            )

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_retry_command_blocks_non_list_retries(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(paths.retry_log, {"retries": "oops"})

            exit_code, output = self.run_command(
                [
                    "retry",
                    "--project",
                    str(paths.root),
                    "--asset-id",
                    "shot-001",
                    "--failure-class",
                    "shot_misread",
                    "--reason",
                    "The frame shows the wrong door.",
                    "--previous-prompt",
                    "shots/prompts/shot-001.md",
                    "--retry-prompt",
                    "shots/prompts/shot-001-retry-001.md",
                ]
            )

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_retry_command_blocks_invalid_json_retry_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            paths.retry_log.write_text("{", encoding="utf-8")

            exit_code, output = self.run_command(
                [
                    "retry",
                    "--project",
                    str(paths.root),
                    "--asset-id",
                    "shot-001",
                    "--failure-class",
                    "shot_misread",
                    "--reason",
                    "The frame shows the wrong door.",
                    "--previous-prompt",
                    "shots/prompts/shot-001.md",
                    "--retry-prompt",
                    "shots/prompts/shot-001-retry-001.md",
                ]
            )

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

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

            exit_code, output = self.run_command(["character-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 0)
            prompt_path = paths.root / "characters" / "lead-a" / "prompt.md"
            self.assertIn(str(prompt_path), output)
            self.assertIn("face close-up", prompt_path.read_text(encoding="utf-8"))

    def test_shot_prompts_command_requires_ready_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_character_prompts_command_blocks_unsafe_character_id_without_writing_outside_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {
                            "id": "../evil",
                            "display_name": "Lin Wei",
                            "face_and_hair": "short black hair",
                        }
                    ],
                },
            )

            exit_code, output = self.run_command(["character-prompts", "--project", str(paths.root)])

            self.assertFalse((paths.root / "evil" / "prompt.md").exists())
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_character_prompts_command_blocks_non_dict_character_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(paths.characters_index, {"status": "approved", "characters": ["lead-a"]})

            exit_code, output = self.run_command(["character-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_character_prompts_command_blocks_invalid_characters_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            paths.characters_index.write_text("{", encoding="utf-8")

            exit_code, output = self.run_command(["character-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_character_prompts_command_blocks_missing_style_file(self):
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
                            "face_and_hair": "short black hair",
                        }
                    ],
                },
            )
            paths.style_bible.unlink()

            exit_code, output = self.run_command(["character-prompts", "--project", str(paths.root)])

            self.assertFalse((paths.root / "characters" / "lead-a" / "prompt.md").exists())
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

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

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 0)
            prompt_path = paths.root / "shots" / "prompts" / "shot-001.md"
            self.assertIn(str(prompt_path), output)
            self.assertIn(
                "Do not redesign locked characters", prompt_path.read_text(encoding="utf-8")
            )
            shot_data = json.loads(paths.shot_list.read_text(encoding="utf-8"))
            self.assertEqual(shot_data["shots"][0]["prompt_path"], "shots/prompts/shot-001.md")

    def test_shot_prompts_command_blocks_missing_style_file_after_ready_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            self.write_ready_storyboard_inputs(paths)
            paths.style_bible.unlink()

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertFalse((paths.root / "shots" / "prompts" / "shot-001.md").exists())
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_shot_prompts_command_blocks_unknown_scene_id_without_writing_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            self.write_ready_storyboard_inputs(paths, {"scene_id": "scene-missing"})

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertFalse((paths.root / "shots" / "prompts" / "shot-001.md").exists())
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_shot_prompts_command_blocks_draft_shot_status_without_writing_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            self.write_ready_storyboard_inputs(paths, {"status": "draft"})

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertFalse((paths.root / "shots" / "prompts" / "shot-001.md").exists())
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_shot_prompts_command_blocks_unsafe_shot_id_without_overwriting_style_bible(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            original_style = paths.style_bible.read_text(encoding="utf-8")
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
                            "id": "../../bible/style",
                            "scene_id": "scene-001",
                            "shot_size": "medium close-up",
                            "camera_angle": "eye level",
                            "action": "Lin Wei opens the door",
                        }
                    ],
                },
            )

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(paths.style_bible.read_text(encoding="utf-8"), original_style)
            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_shot_prompts_command_blocks_missing_shot_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [{"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}],
                },
            )
            write_json(paths.scenes_index, {"status": "approved", "scenes": []})
            write_json(paths.shot_list, {"status": "approved", "shots": [{"scene_id": "scene-001"}]})

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_shot_prompts_command_blocks_non_dict_shot_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [{"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}],
                },
            )
            write_json(paths.scenes_index, {"status": "approved", "scenes": []})
            write_json(paths.shot_list, {"status": "approved", "shots": ["shot-001"]})

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_shot_prompts_command_blocks_non_dict_scene_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [{"id": "lead-a", "display_name": "Lin Wei", "status": "locked"}],
                },
            )
            write_json(paths.scenes_index, {"status": "approved", "scenes": ["scene-001"]})
            write_json(paths.shot_list, {"status": "approved", "shots": [{"id": "shot-001"}]})

            exit_code, output = self.run_command(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))

    def test_init_command_creates_project_from_script_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source_script = workspace / "source.md"
            source_script.write_text("INT. HALLWAY - NIGHT\nLin Wei waits.\n", encoding="utf-8")

            exit_code, output = self.run_command(
                [
                    "init",
                    "--workspace",
                    str(workspace),
                    "--name",
                    "Short Film 01",
                    "--script-file",
                    str(source_script),
                ]
            )

            self.assertEqual(exit_code, 0)
            project_root = workspace / "projects" / "short-film-01"
            self.assertEqual(output, f"{project_root}\n")
            raw_script = project_root / "script" / "raw.md"
            self.assertEqual(raw_script.read_text(encoding="utf-8"), "INT. HALLWAY - NIGHT\nLin Wei waits.\n")
            self.assertTrue((project_root / "bible" / "characters.json").exists())
            self.assertTrue((project_root / "shots" / "shot-list.json").exists())

    def test_init_command_blocks_duplicate_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source_script = workspace / "source.md"
            source_script.write_text("INT. HALLWAY - NIGHT\nLin Wei waits.\n", encoding="utf-8")
            argv = [
                "init",
                "--workspace",
                str(workspace),
                "--name",
                "Short Film 01",
                "--script-file",
                str(source_script),
            ]

            self.assertEqual(self.run_command(argv)[0], 0)
            exit_code, output = self.run_command(argv)

            self.assertEqual(exit_code, 1)
            self.assertTrue(output.startswith("blocked:"))


if __name__ == "__main__":
    unittest.main()
