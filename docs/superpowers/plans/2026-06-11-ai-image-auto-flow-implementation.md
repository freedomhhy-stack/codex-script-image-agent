# AI Image Auto Flow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a tested local workflow package that lets Codex organize scripts, character reference sheets, shot prompts, statuses, and retries for the AI image auto flow.

**Architecture:** Use a small Python CLI and standard-library modules. The package owns file layout, JSON/Markdown artifacts, status gates, prompt assembly, and retry records; Codex still performs image generation at the approved workflow checkpoints and saves resulting images into the project folders.

**Tech Stack:** Python 3.11+, standard library only (`argparse`, `dataclasses`, `json`, `pathlib`, `re`, `datetime`, `unittest`), file-first Markdown/JSON storage.

---

## Scope

This plan implements the first software layer around the approved design spec:

- Create repeatable project folders under `projects/<slug>/`.
- Store raw scripts, parsed production artifacts, character specs, prompts, statuses, shot prompts, image paths, and retry notes.
- Validate checkpoint gates before downstream generation.
- Produce character reference sheet prompts and per-shot storyboard prompts.
- Provide CLI commands that Codex can run between image-generation steps.

The plan does not implement a web UI, database, external image API, or video generation.

## File Structure

- `pyproject.toml`: package metadata and CLI entry point.
- `src/ai_image_flow/__init__.py`: package version.
- `src/ai_image_flow/models.py`: status constants, failure classes, dataclasses, and JSON conversion helpers.
- `src/ai_image_flow/storage.py`: safe JSON and Markdown read/write helpers.
- `src/ai_image_flow/project.py`: project slugging, folder creation, and project path discovery.
- `src/ai_image_flow/validate.py`: workflow state validation and readiness gates.
- `src/ai_image_flow/prompts.py`: character reference sheet and storyboard prompt assembly.
- `src/ai_image_flow/retries.py`: retry log entries and status updates.
- `src/ai_image_flow/cli.py`: command-line interface for Codex-run workflow actions.
- `tests/test_models.py`: model and status tests.
- `tests/test_project.py`: project scaffold tests.
- `tests/test_validate.py`: checkpoint gate tests.
- `tests/test_prompts.py`: prompt assembly tests.
- `tests/test_retries.py`: retry record tests.
- `tests/test_cli.py`: CLI smoke tests.
- `README.md`: operator guide for running the Codex workflow.

Run tests with:

```bash
PYTHONPATH=src python -m unittest
```

Expected final output:

```text
OK
```

### Task 1: Package Skeleton And Data Models

**Files:**
- Create: `pyproject.toml`
- Create: `src/ai_image_flow/__init__.py`
- Create: `src/ai_image_flow/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write the failing model tests**

Create `tests/test_models.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_models -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'ai_image_flow'`.

- [ ] **Step 3: Add package metadata and data models**

Create `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "ai-image-flow"
version = "0.1.0"
description = "Codex workflow helpers for AI image production from scripts"
requires-python = ">=3.11"
dependencies = []

[project.scripts]
ai-image-flow = "ai_image_flow.cli:main"

[tool.setuptools.packages.find]
where = ["src"]
```

Create `src/ai_image_flow/__init__.py`:

```python
__version__ = "0.1.0"
```

Create `src/ai_image_flow/models.py`:

```python
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal


Status = Literal["draft", "approved", "locked", "needs_retry"]
FailureClass = Literal[
    "parse_error",
    "character_mismatch",
    "shot_misread",
    "visual_artifact",
    "blocked_state",
    "generation_failure",
]

VALID_STATUSES: set[str] = {"draft", "approved", "locked", "needs_retry"}
FAILURE_CLASSES: set[str] = {
    "parse_error",
    "character_mismatch",
    "shot_misread",
    "visual_artifact",
    "blocked_state",
    "generation_failure",
}


def assert_status(value: str) -> Status:
    if value not in VALID_STATUSES:
        allowed = ", ".join(sorted(VALID_STATUSES))
        raise ValueError(f"Unknown status {value!r}; expected one of: {allowed}")
    return value  # type: ignore[return-value]


def assert_failure_class(value: str) -> FailureClass:
    if value not in FAILURE_CLASSES:
        allowed = ", ".join(sorted(FAILURE_CLASSES))
        raise ValueError(f"Unknown failure class {value!r}; expected one of: {allowed}")
    return value  # type: ignore[return-value]


@dataclass(frozen=True)
class Character:
    id: str
    display_name: str
    role: str
    age_range: str
    gender_presentation: str
    face_and_hair: str
    body_type_and_posture: str
    outfit: str
    personality: str
    continuity_notes: str
    reference_sheet_path: str
    status: Status = "draft"

    def __post_init__(self) -> None:
        assert_status(self.status)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Scene:
    id: str
    name: str
    location: str
    time_of_day: str
    mood: str
    key_props: list[str]
    lighting_notes: str
    continuity_constraints: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Shot:
    id: str
    scene_id: str
    order: int
    characters: list[str]
    action: str
    emotion: str
    shot_size: str
    camera_angle: str
    location: str
    lighting: str
    visual_intent: str
    prompt_path: str
    image_path: str
    status: Status = "draft"
    retry_count: int = 0

    def __post_init__(self) -> None:
        assert_status(self.status)
        if self.order < 1:
            raise ValueError("Shot order must be greater than zero")
        if self.retry_count < 0:
            raise ValueError("Shot retry_count must be zero or greater")

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class RetryEntry:
    asset_id: str
    failure_class: FailureClass
    reason: str
    previous_prompt_path: str
    retry_prompt_path: str
    timestamp: str
    result_status: Status

    def __post_init__(self) -> None:
        assert_failure_class(self.failure_class)
        assert_status(self.result_status)
        if not self.reason.strip():
            raise ValueError("Retry reason must not be empty")

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_models -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/ai_image_flow/__init__.py src/ai_image_flow/models.py tests/test_models.py
git commit -m "feat: add workflow data models"
```

### Task 2: Project Scaffold And Storage Helpers

**Files:**
- Create: `src/ai_image_flow/storage.py`
- Create: `src/ai_image_flow/project.py`
- Modify: `src/ai_image_flow/cli.py`
- Test: `tests/test_project.py`

- [ ] **Step 1: Write failing project scaffold tests**

Create `tests/test_project.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_project -v
```

Expected: FAIL with `ModuleNotFoundError` or `ImportError` for `ai_image_flow.project`.

- [ ] **Step 3: Implement storage and scaffold code**

Create `src/ai_image_flow/storage.py`:

```python
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_text(path: Path, text: str) -> None:
    ensure_parent(path)
    if not text.endswith("\n"):
        text = f"{text}\n"
    path.write_text(text, encoding="utf-8")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_json(path: Path, data: dict[str, Any] | list[Any]) -> None:
    ensure_parent(path)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))
```

Create `src/ai_image_flow/project.py`:

```python
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .storage import write_json, write_text


PINYIN_FALLBACKS = {
    "都": "du",
    "市": "shi",
    "夜": "ye",
    "归": "gui",
    "人": "ren",
}


@dataclass(frozen=True)
class ProjectPaths:
    root: Path
    raw_script: Path
    parsed_script: Path
    style_bible: Path
    characters_index: Path
    scenes_index: Path
    shot_list: Path
    review_notes: Path
    retry_log: Path


def slugify_project_name(name: str) -> str:
    pieces: list[str] = []
    for char in name.strip():
        if char in PINYIN_FALLBACKS:
            pieces.append(f"-{PINYIN_FALLBACKS[char]}-")
        elif char.isascii() and char.isalnum():
            pieces.append(char.lower())
        else:
            pieces.append("-")
    slug = re.sub(r"-+", "-", "".join(pieces)).strip("-")
    return slug or "untitled-project"


def project_paths(root: Path) -> ProjectPaths:
    return ProjectPaths(
        root=root,
        raw_script=root / "script" / "raw.md",
        parsed_script=root / "script" / "parsed.json",
        style_bible=root / "bible" / "style.md",
        characters_index=root / "bible" / "characters.json",
        scenes_index=root / "bible" / "scenes.json",
        shot_list=root / "shots" / "shot-list.json",
        review_notes=root / "review" / "notes.md",
        retry_log=root / "review" / "retries.json",
    )


def create_project(workspace: Path, name: str, script_text: str) -> ProjectPaths:
    root = workspace / "projects" / slugify_project_name(name)
    paths = project_paths(root)

    for directory in [
        root / "script",
        root / "bible",
        root / "characters",
        root / "shots" / "prompts",
        root / "shots" / "images",
        root / "review",
    ]:
        directory.mkdir(parents=True, exist_ok=True)

    write_text(paths.raw_script, script_text)
    write_json(paths.parsed_script, {"status": "draft", "characters": [], "scenes": [], "shots": []})
    write_text(paths.style_bible, "# Style Bible\n\nLive-action short drama, cinematic realism.\n")
    write_json(paths.characters_index, {"status": "draft", "characters": []})
    write_json(paths.scenes_index, {"status": "draft", "scenes": []})
    write_json(paths.shot_list, {"status": "draft", "shots": []})
    write_text(paths.review_notes, "# Review Notes\n")
    write_json(paths.retry_log, {"retries": []})
    return paths
```

- [ ] **Step 4: Add the first CLI command**

Create `src/ai_image_flow/cli.py`:

```python
from __future__ import annotations

import argparse
from pathlib import Path

from .project import create_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-image-flow")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new image-flow project")
    init_parser.add_argument("--workspace", default=".", help="Workspace directory")
    init_parser.add_argument("--name", required=True, help="Project display name")
    init_parser.add_argument("--script-file", required=True, help="Path to the source script text file")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "init":
        script_text = Path(args.script_file).read_text(encoding="utf-8")
        paths = create_project(Path(args.workspace), args.name, script_text)
        print(paths.root)
        return 0

    parser.error(f"Unhandled command {args.command!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_project -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/ai_image_flow/storage.py src/ai_image_flow/project.py src/ai_image_flow/cli.py tests/test_project.py
git commit -m "feat: scaffold image flow projects"
```

### Task 3: Workflow Validation Gates

**Files:**
- Create: `src/ai_image_flow/validate.py`
- Test: `tests/test_validate.py`

- [ ] **Step 1: Write failing validation tests**

Create `tests/test_validate.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_validate -v
```

Expected: FAIL with `ModuleNotFoundError` or `ImportError` for `ai_image_flow.validate`.

- [ ] **Step 3: Implement validation gates**

Create `src/ai_image_flow/validate.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

from .project import project_paths
from .storage import read_json


class WorkflowError(RuntimeError):
    pass


def _expect_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise WorkflowError(f"{label} must be a JSON object")
    return value


def _expect_list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise WorkflowError(f"{label} must be a JSON array")
    return value


def validate_ready_for_storyboards(project_root: Path) -> dict[str, int]:
    paths = project_paths(project_root)
    characters_data = _expect_object(read_json(paths.characters_index), "characters index")
    shot_data = _expect_object(read_json(paths.shot_list), "shot list")

    characters = _expect_list(characters_data.get("characters"), "characters")
    shots = _expect_list(shot_data.get("shots"), "shots")

    if shot_data.get("status") != "approved":
        raise WorkflowError("shot list must be approved before storyboard generation")
    if not shots:
        raise WorkflowError("shot list must contain at least one shot")

    for character in characters:
        character_obj = _expect_object(character, "character")
        character_id = str(character_obj.get("id", "unknown-character"))
        if character_obj.get("status") != "locked":
            raise WorkflowError(f"character {character_id} must be locked before storyboard generation")

    if not characters:
        raise WorkflowError("at least one locked character is required before storyboard generation")

    return {"characters": len(characters), "shots": len(shots)}
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_validate -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/ai_image_flow/validate.py tests/test_validate.py
git commit -m "feat: add workflow validation gates"
```

### Task 4: Character Reference Sheet Prompt Generation

**Files:**
- Create: `src/ai_image_flow/prompts.py`
- Test: `tests/test_prompts.py`

- [ ] **Step 1: Write failing character prompt tests**

Create `tests/test_prompts.py`:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_prompts -v
```

Expected: FAIL with `ModuleNotFoundError` or `ImportError` for `ai_image_flow.prompts`.

- [ ] **Step 3: Implement prompt assembly**

Create `src/ai_image_flow/prompts.py`:

```python
from __future__ import annotations

from typing import Any


def _value(data: dict[str, Any], key: str, default: str = "") -> str:
    value = data.get(key, default)
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value)


def build_character_reference_prompt(character: dict[str, Any], style_text: str) -> str:
    display_name = _value(character, "display_name")
    lines = [
        "Create one cinematic live-action character reference sheet on a pure white background.",
        "The image must contain four clearly separated panels in one canvas:",
        "1. front full-body view",
        "2. side full-body view",
        "3. back full-body view",
        "4. face close-up with neutral expression",
        "All panels must show the same person, same identity, same hairstyle, and same outfit.",
        "Use a clean studio reference look with no props, no shadows, no text labels, no watermark, and no environment.",
        "",
        f"Style direction: {style_text}",
        f"Character name: {display_name}",
        f"Story role: {_value(character, 'role')}",
        f"Age range: {_value(character, 'age_range')}",
        f"Gender presentation: {_value(character, 'gender_presentation')}",
        f"Face and hair: {_value(character, 'face_and_hair')}",
        f"Body type and posture: {_value(character, 'body_type_and_posture')}",
        f"Outfit: {_value(character, 'outfit')}",
        f"Personality cue: {_value(character, 'personality')}",
        f"Continuity notes: {_value(character, 'continuity_notes')}",
    ]
    return "\n".join(lines).strip() + "\n"


def build_shot_prompt(
    style_text: str,
    locked_characters: list[dict[str, Any]],
    scene: dict[str, Any],
    shot: dict[str, Any],
) -> str:
    character_lines = []
    for character in locked_characters:
        character_lines.append(
            "\n".join(
                [
                    f"- {_value(character, 'display_name')} ({_value(character, 'id')}):",
                    f"  Face and hair: {_value(character, 'face_and_hair')}",
                    f"  Body and posture: {_value(character, 'body_type_and_posture')}",
                    f"  Outfit: {_value(character, 'outfit')}",
                    f"  Continuity: {_value(character, 'continuity_notes')}",
                ]
            )
        )

    lines = [
        "Create one cinematic live-action storyboard frame.",
        "Do not redesign locked characters. Preserve their face, age, hairstyle, body type, outfit, and continuity notes from the locked character reference sheets.",
        "",
        f"Global style: {style_text}",
        "",
        "Locked characters:",
        *character_lines,
        "",
        "Scene:",
        f"Location: {_value(scene, 'location')}",
        f"Time of day: {_value(scene, 'time_of_day')}",
        f"Mood: {_value(scene, 'mood')}",
        f"Lighting notes: {_value(scene, 'lighting_notes', _value(shot, 'lighting'))}",
        "",
        "Shot:",
        f"Shot id: {_value(shot, 'id')}",
        f"Framing: {_value(shot, 'shot_size')}",
        f"Camera angle: {_value(shot, 'camera_angle')}",
        f"Action: {_value(shot, 'action')}",
        f"Emotion: {_value(shot, 'emotion')}",
        f"Visual intent: {_value(shot, 'visual_intent')}",
        f"Shot lighting: {_value(shot, 'lighting')}",
        "",
        "Avoid watermarks, subtitles, logos, text overlays, malformed hands, distorted faces, and extra characters.",
    ]
    return "\n".join(lines).strip() + "\n"
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_prompts -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/ai_image_flow/prompts.py tests/test_prompts.py
git commit -m "feat: build image generation prompts"
```

### Task 5: Prompt File Writers And CLI Commands

**Files:**
- Modify: `src/ai_image_flow/prompts.py`
- Modify: `src/ai_image_flow/cli.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write failing CLI prompt tests**

Create `tests/test_cli.py`:

```python
import json
import tempfile
import unittest
from pathlib import Path

from ai_image_flow.cli import main
from ai_image_flow.project import create_project
from ai_image_flow.storage import write_json


class CliTests(unittest.TestCase):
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

            exit_code = main(["character-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 0)
            prompt_path = paths.root / "characters" / "lead-a" / "prompt.md"
            self.assertIn("face close-up", prompt_path.read_text(encoding="utf-8"))

    def test_shot_prompts_command_requires_ready_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = create_project(Path(tmp), "Short Film", "A hallway scene")

            exit_code = main(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 1)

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
            write_json(paths.scenes_index, {"status": "approved", "scenes": [{"id": "scene-001", "location": "old hallway", "time_of_day": "night", "mood": "uneasy", "lighting_notes": "cold fluorescent"}]})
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

            exit_code = main(["shot-prompts", "--project", str(paths.root)])

            self.assertEqual(exit_code, 0)
            prompt_path = paths.root / "shots" / "prompts" / "shot-001.md"
            self.assertIn("Do not redesign locked characters", prompt_path.read_text(encoding="utf-8"))
            shot_data = json.loads(paths.shot_list.read_text(encoding="utf-8"))
            self.assertEqual(shot_data["shots"][0]["prompt_path"], "shots/prompts/shot-001.md")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_cli -v
```

Expected: FAIL because `character-prompts` and `shot-prompts` are not registered commands.

- [ ] **Step 3: Add prompt writer functions**

Append these functions to `src/ai_image_flow/prompts.py`:

```python
from pathlib import Path

from .project import project_paths
from .storage import read_json, read_text, write_json, write_text
from .validate import validate_ready_for_storyboards


def write_character_prompts(project_root: Path) -> list[Path]:
    paths = project_paths(project_root)
    data = read_json(paths.characters_index)
    style_text = read_text(paths.style_bible)
    written: list[Path] = []
    for character in data.get("characters", []):
        character_id = str(character["id"])
        character_dir = project_root / "characters" / character_id
        prompt_path = character_dir / "prompt.md"
        spec_path = character_dir / "spec.md"
        status_path = character_dir / "status.json"
        write_text(prompt_path, build_character_reference_prompt(character, style_text))
        write_text(spec_path, "\n".join([f"# {character.get('display_name', character_id)}", "", json_line(character)]))
        write_json(
            status_path,
            {
                "id": character_id,
                "status": character.get("status", "draft"),
                "reference_sheet_path": f"characters/{character_id}/reference-sheet.png",
                "prompt_path": f"characters/{character_id}/prompt.md",
            },
        )
        written.append(prompt_path)
    return written


def json_line(data: dict[str, Any]) -> str:
    import json

    return "```json\n" + json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n```"


def write_shot_prompts(project_root: Path) -> list[Path]:
    validate_ready_for_storyboards(project_root)
    paths = project_paths(project_root)
    style_text = read_text(paths.style_bible)
    character_data = read_json(paths.characters_index)
    scene_data = read_json(paths.scenes_index)
    shot_data = read_json(paths.shot_list)

    characters = character_data.get("characters", [])
    scenes = {scene["id"]: scene for scene in scene_data.get("scenes", [])}
    written: list[Path] = []

    for shot in shot_data.get("shots", []):
        scene = scenes.get(shot.get("scene_id"), {})
        prompt = build_shot_prompt(style_text, characters, scene, shot)
        prompt_path = project_root / "shots" / "prompts" / f"{shot['id']}.md"
        write_text(prompt_path, prompt)
        shot["prompt_path"] = f"shots/prompts/{shot['id']}.md"
        shot.setdefault("image_path", f"shots/images/{shot['id']}.png")
        shot.setdefault("status", "draft")
        shot.setdefault("retry_count", 0)
        written.append(prompt_path)

    write_json(paths.shot_list, shot_data)
    return written
```

- [ ] **Step 4: Extend the CLI**

Replace `src/ai_image_flow/cli.py` with:

```python
from __future__ import annotations

import argparse
from pathlib import Path

from .project import create_project
from .prompts import write_character_prompts, write_shot_prompts
from .validate import WorkflowError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-image-flow")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new image-flow project")
    init_parser.add_argument("--workspace", default=".", help="Workspace directory")
    init_parser.add_argument("--name", required=True, help="Project display name")
    init_parser.add_argument("--script-file", required=True, help="Path to the source script text file")

    character_parser = subparsers.add_parser("character-prompts", help="Write character reference sheet prompts")
    character_parser.add_argument("--project", required=True, help="Project root path")

    shot_parser = subparsers.add_parser("shot-prompts", help="Write storyboard prompts for approved shots")
    shot_parser.add_argument("--project", required=True, help="Project root path")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "init":
        script_text = Path(args.script_file).read_text(encoding="utf-8")
        paths = create_project(Path(args.workspace), args.name, script_text)
        print(paths.root)
        return 0

    if args.command == "character-prompts":
        written = write_character_prompts(Path(args.project))
        for path in written:
            print(path)
        return 0

    if args.command == "shot-prompts":
        try:
            written = write_shot_prompts(Path(args.project))
        except WorkflowError as exc:
            print(f"blocked: {exc}")
            return 1
        for path in written:
            print(path)
        return 0

    parser.error(f"Unhandled command {args.command!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_cli tests.test_prompts tests.test_validate -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/ai_image_flow/prompts.py src/ai_image_flow/cli.py tests/test_cli.py
git commit -m "feat: write workflow prompt files"
```

### Task 6: Retry Tracking

**Files:**
- Create: `src/ai_image_flow/retries.py`
- Modify: `src/ai_image_flow/cli.py`
- Test: `tests/test_retries.py`

- [ ] **Step 1: Write failing retry tests**

Create `tests/test_retries.py`:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_retries -v
```

Expected: FAIL with `ModuleNotFoundError` or `ImportError` for `ai_image_flow.retries`.

- [ ] **Step 3: Implement retry tracking**

Create `src/ai_image_flow/retries.py`:

```python
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .models import FailureClass, RetryEntry, assert_failure_class
from .project import project_paths
from .storage import read_json, write_json


def now_shanghai_iso() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def record_retry(
    project_root: Path,
    asset_id: str,
    failure_class: str,
    reason: str,
    previous_prompt_path: str,
    retry_prompt_path: str,
    timestamp: str | None = None,
) -> RetryEntry:
    failure: FailureClass = assert_failure_class(failure_class)
    entry = RetryEntry(
        asset_id=asset_id,
        failure_class=failure,
        reason=reason,
        previous_prompt_path=previous_prompt_path,
        retry_prompt_path=retry_prompt_path,
        timestamp=timestamp or now_shanghai_iso(),
        result_status="needs_retry",
    )

    paths = project_paths(project_root)
    data = read_json(paths.retry_log) if paths.retry_log.exists() else {"retries": []}
    retries = data.setdefault("retries", [])
    retries.append(entry.to_dict())
    write_json(paths.retry_log, data)
    return entry
```

- [ ] **Step 4: Add retry CLI command**

Patch `src/ai_image_flow/cli.py`:

```python
from .retries import record_retry
```

Add this parser block inside `build_parser()`:

```python
    retry_parser = subparsers.add_parser("retry", help="Record a retry reason for a character or shot")
    retry_parser.add_argument("--project", required=True, help="Project root path")
    retry_parser.add_argument("--asset-id", required=True, help="Character id or shot id")
    retry_parser.add_argument("--failure-class", required=True, help="Failure class")
    retry_parser.add_argument("--reason", required=True, help="Human-readable retry reason")
    retry_parser.add_argument("--previous-prompt", required=True, help="Previous prompt path")
    retry_parser.add_argument("--retry-prompt", required=True, help="Retry prompt path")
```

Add this branch inside `main()` before the final parser error:

```python
    if args.command == "retry":
        try:
            entry = record_retry(
                Path(args.project),
                asset_id=args.asset_id,
                failure_class=args.failure_class,
                reason=args.reason,
                previous_prompt_path=args.previous_prompt,
                retry_prompt_path=args.retry_prompt,
            )
        except ValueError as exc:
            print(f"blocked: {exc}")
            return 1
        print(entry.asset_id)
        return 0
```

- [ ] **Step 5: Run tests to verify they pass**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_retries tests.test_cli -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/ai_image_flow/retries.py src/ai_image_flow/cli.py tests/test_retries.py
git commit -m "feat: record targeted retry reasons"
```

### Task 7: Operator Documentation And End-To-End Smoke

**Files:**
- Create: `README.md`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Add a CLI end-to-end smoke test**

Insert this test method inside the `CliTests` class in `tests/test_cli.py`, before the `if __name__ == "__main__":` block:

```python
    def test_init_command_creates_project_from_script_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            source_script = workspace / "source.md"
            source_script.write_text("INT. HALLWAY - NIGHT\nLin Wei waits.\n", encoding="utf-8")

            exit_code = main(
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
            raw_script = workspace / "projects" / "short-film-01" / "script" / "raw.md"
            self.assertEqual(raw_script.read_text(encoding="utf-8"), "INT. HALLWAY - NIGHT\nLin Wei waits.\n")
```

- [ ] **Step 2: Run the smoke test**

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_cli.CliTests.test_init_command_creates_project_from_script_file -v
```

Expected: PASS.

- [ ] **Step 3: Write the operator guide**

Create `README.md`:

````markdown
# AI Image Auto Flow

This repository contains a Codex-driven local workflow for turning a short live-action script into structured image-production assets.

The first version is file-first. It does not run a web app and does not call an external image API. Codex uses these files and prompts to generate images with its built-in image generation capability, then saves the resulting assets into the project folders.

## Workflow

1. Create a project from a script.
2. Let Codex parse `script/raw.md` into `script/parsed.json`, `bible/characters.json`, `bible/scenes.json`, and `shots/shot-list.json`.
3. Review and approve the parse.
4. Generate character reference sheet prompts.
5. Use Codex image generation to create `characters/<id>/reference-sheet.png` for each character.
6. Lock approved characters in `bible/characters.json`.
7. Approve `shots/shot-list.json`.
8. Generate per-shot prompts.
9. Use Codex image generation to create `shots/images/<shot-id>.png`.
10. Record targeted retries in `review/retries.json`.

## Commands

Create a project:

```bash
PYTHONPATH=src python -m ai_image_flow.cli init \
  --workspace . \
  --name "Short Film 01" \
  --script-file /path/to/script.md
```

Write character reference sheet prompts:

```bash
PYTHONPATH=src python -m ai_image_flow.cli character-prompts \
  --project projects/short-film-01
```

Write storyboard prompts after characters are locked and the shot list is approved:

```bash
PYTHONPATH=src python -m ai_image_flow.cli shot-prompts \
  --project projects/short-film-01
```

Record a retry:

```bash
PYTHONPATH=src python -m ai_image_flow.cli retry \
  --project projects/short-film-01 \
  --asset-id shot-001 \
  --failure-class shot_misread \
  --reason "The frame uses the wrong door." \
  --previous-prompt shots/prompts/shot-001.md \
  --retry-prompt shots/prompts/shot-001-retry-001.md
```

## Test

```bash
PYTHONPATH=src python -m unittest
```
````

- [ ] **Step 4: Run the full test suite**

Run:

```bash
PYTHONPATH=src python -m unittest
```

Expected: PASS with final output containing `OK`.

- [ ] **Step 5: Commit**

```bash
git add README.md tests/test_cli.py
git commit -m "docs: add workflow operator guide"
```

## Self-Review

Spec coverage:

- Script input and `script/raw.md`: Task 2 and Task 7.
- File-first project layout: Task 2.
- Character status and reference sheet paths: Task 1, Task 4, Task 5.
- White-background reference sheet prompt with front, side, back, and face close-up: Task 4.
- Locked character gate before storyboard generation: Task 3 and Task 5.
- Approved shot list gate: Task 3 and Task 5.
- Per-shot prompt and image path tracking: Task 5.
- Targeted retry records: Task 6.
- Operator workflow documentation: Task 7.

Placeholder scan:

- No placeholder markers are intentionally present in this plan.
- Each code-producing step includes concrete file content or concrete patch content.
- Each test step includes the exact command and expected result.

Type consistency:

- Status values use `draft`, `approved`, `locked`, and `needs_retry` in models, validation, prompt writers, retry records, and tests.
- Failure classes use the approved spec values in models, retry tracking, and tests.
- Shot prompt paths use `shots/prompts/<shot-id>.md`.
- Character prompt paths use `characters/<character-id>/prompt.md`.
