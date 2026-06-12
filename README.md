# AI Image Auto Flow

This repository contains a Codex-driven local workflow for turning a short live-action script into structured image-production assets.

The first version is file-first. It does not run a web app and does not call an external image API. The CLI writes project files, prompts, statuses, and retry metadata only.

Image generation itself is a manual Codex/operator step. The operator uses Codex image generation from the generated prompt files, then saves PNG outputs to the documented `characters/<id>/reference-sheet.png` and `shots/images/<shot-id>.png` paths.

## Workflow

1. Create a project from a script.
2. Let Codex parse `script/raw.md` into `script/parsed.json`, `bible/characters.json`, `bible/scenes.json`, and `shots/shot-list.json`.
3. Review and approve the parse.
4. Generate character reference sheet prompts.
5. Manually use Codex image generation from each character prompt, then save the PNG as `characters/<id>/reference-sheet.png`.
6. Lock approved characters in `bible/characters.json`.
7. Approve `shots/shot-list.json`.
8. Generate per-shot prompts.
9. Manually use Codex image generation from each shot prompt, then save the PNG as `shots/images/<shot-id>.png`.
10. Record targeted retries in `review/retries.json`.

## Commands

Create a project:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli init \
  --workspace . \
  --name "Short Film 01" \
  --script-file /path/to/script.md
```

Write character reference sheet prompts:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli character-prompts \
  --project projects/short-film-01
```

Write storyboard prompts after characters are locked and the shot list is approved:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli shot-prompts \
  --project projects/short-film-01
```

Record a retry:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli retry \
  --project projects/short-film-01 \
  --asset-id shot-001 \
  --failure-class shot_misread \
  --reason "The frame uses the wrong door." \
  --previous-prompt shots/prompts/shot-001.md \
  --retry-prompt shots/prompts/shot-001-retry-001.md
```

## Test

```bash
PYTHONPATH=src python3 -m unittest
```
