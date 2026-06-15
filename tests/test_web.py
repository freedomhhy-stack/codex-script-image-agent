import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from ai_image_flow.project import create_project
from ai_image_flow.storage import write_json
from ai_image_flow.web import create_app, resolve_project_file


PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04"
    b"\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"
)


class WebDashboardTests(unittest.TestCase):
    def test_projects_api_lists_repo_local_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")
            (workspace / "not-a-project").mkdir()

            client = TestClient(create_app(workspace))
            response = client.get("/api/projects")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.json(),
                {
                    "projects": [
                        {
                            "id": "short-film-01",
                            "name": "short-film-01",
                            "url": "/projects/short-film-01",
                            "characters": 0,
                            "scenes": 0,
                            "props": 0,
                            "retries": 0,
                        }
                    ]
                },
            )

    def test_html_pages_are_served(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")

            client = TestClient(create_app(workspace))
            index_response = client.get("/")
            project_response = client.get("/projects/short-film-01")

            self.assertEqual(index_response.status_code, 200)
            self.assertIn("项目看板", index_response.text)
            self.assertEqual(project_response.status_code, 200)
            self.assertIn("角色", project_response.text)
            self.assertIn("场景", project_response.text)
            self.assertIn("道具", project_response.text)
            self.assertIn("重试/记录", project_response.text)
            self.assertNotIn("分镜", project_response.text)
            self.assertNotIn("镜头", project_response.text)

    def test_project_api_collects_prompts_images_and_retry_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")
            write_json(
                paths.characters_index,
                {
                    "status": "approved",
                    "characters": [
                        {
                            "id": "lead-a",
                            "display_name": "Lin Wei",
                            "role": "lead investigator",
                            "face_and_hair": "short black hair, tired eyes",
                            "status": "locked",
                        }
                    ],
                },
            )
            character_dir = paths.root / "characters" / "lead-a"
            character_dir.mkdir(parents=True)
            (character_dir / "prompt.md").write_text("Character prompt", encoding="utf-8")
            (character_dir / "reference-sheet.png").write_bytes(PNG_BYTES)

            paths.review_notes.write_text("# Notes\nNeeds a cleaner silhouette.\n", encoding="utf-8")
            write_json(
                paths.retry_log,
                {
                    "retries": [
                        {
                            "asset_id": "shot-001",
                            "failure_class": "shot_misread",
                            "reason": "Wrong door.",
                            "previous_prompt_path": "shots/prompts/shot-001.md",
                            "retry_prompt_path": "shots/prompts/shot-001-retry-001.md",
                            "result_status": "needs_retry",
                        }
                    ]
                },
            )

            client = TestClient(create_app(workspace))
            response = client.get("/api/projects/short-film-01")

            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["id"], "short-film-01")
            self.assertEqual(data["notes"], "# Notes\nNeeds a cleaner silhouette.\n")
            self.assertEqual(data["characters"][0]["id"], "lead-a")
            self.assertEqual(data["characters"][0]["display_name"], "Lin Wei")
            self.assertEqual(data["characters"][0]["prompt_text"], "Character prompt")
            self.assertTrue(data["characters"][0]["image_exists"])
            self.assertEqual(
                data["characters"][0]["image_url"],
                "/media/short-film-01/characters/lead-a/reference-sheet.png",
            )
            self.assertNotIn("shots", data)
            self.assertNotIn("storyboards", data)
            self.assertEqual(data["retries"][0]["reason"], "Wrong door.")

    def test_project_api_collects_scene_and_prop_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")
            write_json(
                paths.scenes_index,
                {
                    "status": "approved",
                    "scenes": [
                        {
                            "id": "harbor-lighthouse",
                            "set_name": "Harbor Lighthouse",
                            "location": "stormy harbor cliff",
                            "reference_views": [
                                {
                                    "id": "overview",
                                    "prompt_path": "scenes/harbor-lighthouse/prompts/overview.md",
                                    "image_path": "scenes/harbor-lighthouse/images/overview.png",
                                    "status": "draft",
                                }
                            ],
                        }
                    ],
                },
            )
            scene_prompt = paths.root / "scenes" / "harbor-lighthouse" / "prompts" / "overview.md"
            scene_prompt.parent.mkdir(parents=True)
            scene_prompt.write_text("Scene overview prompt", encoding="utf-8")
            scene_image = paths.root / "scenes" / "harbor-lighthouse" / "images" / "overview.png"
            scene_image.parent.mkdir(parents=True)
            scene_image.write_bytes(PNG_BYTES)
            write_json(
                paths.props_index,
                {
                    "status": "approved",
                    "props": [
                        {
                            "id": "signal-lantern",
                            "display_name": "Signal Lantern",
                            "prompt_path": "props/signal-lantern/prompt.md",
                            "image_path": "props/signal-lantern/reference-sheet.png",
                        }
                    ],
                },
            )
            prop_prompt = paths.root / "props" / "signal-lantern" / "prompt.md"
            prop_prompt.parent.mkdir(parents=True)
            prop_prompt.write_text("Prop prompt", encoding="utf-8")
            prop_image = paths.root / "props" / "signal-lantern" / "reference-sheet.png"
            prop_image.write_bytes(PNG_BYTES)
            client = TestClient(create_app(workspace))
            response = client.get("/api/projects/short-film-01")

            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["scenes"][0]["id"], "harbor-lighthouse")
            self.assertEqual(data["scenes"][0]["views"][0]["prompt_text"], "Scene overview prompt")
            self.assertTrue(data["scenes"][0]["views"][0]["image_exists"])
            self.assertEqual(data["props"][0]["prompt_text"], "Prop prompt")
            self.assertTrue(data["props"][0]["image_exists"])
            self.assertNotIn("shots", data)
            self.assertNotIn("storyboards", data)

    def test_project_api_tolerates_missing_prompt_and_image_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")
            write_json(
                paths.characters_index,
                {
                    "status": "draft",
                    "characters": [{"id": "lead-a", "display_name": "Lin Wei"}],
                },
            )
            client = TestClient(create_app(workspace))
            response = client.get("/api/projects/short-film-01")

            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["characters"][0]["prompt_text"], "")
            self.assertFalse(data["characters"][0]["image_exists"])
            self.assertIsNone(data["characters"][0]["image_url"])
            self.assertNotIn("shots", data)
            self.assertNotIn("storyboards", data)

    def test_project_file_resolution_rejects_paths_outside_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            paths = create_project(workspace, "Short Film 01", "INT. HALLWAY - NIGHT")
            secret = workspace / "secret.txt"
            secret.write_text("do not serve", encoding="utf-8")

            with self.assertRaises(ValueError):
                resolve_project_file(workspace, paths.root, "../secret.txt")

    def test_unknown_project_returns_404(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)))

            response = client.get("/api/projects/missing")

            self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
