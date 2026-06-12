# Minimal Workflow Example

This example shows the expected operator flow without including generated images
or private project data.

## 1. Initialize a Project

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli init \
  --workspace . \
  --name "Lighthouse Demo" \
  --script-file examples/minimal-script.md
```

This creates `projects/lighthouse-demo/` locally. The `projects/` directory is
ignored by git because it contains working scripts, generated prompts, status
files, and image outputs.

## 2. Structure the Script

Use Codex to read `projects/lighthouse-demo/script/raw.md` and fill:

- `bible/characters.json`
- `bible/scenes.json`
- `shots/shot-list.json`

Set reviewed characters to `locked` before storyboard generation. Set the shot
list and individual shots to `approved` when they are ready.

## 3. Generate Character Prompts

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli character-prompts \
  --project projects/lighthouse-demo
```

Each character gets a prompt under `characters/<id>/prompt.md`. The prompt asks
for one white-background reference sheet containing front full-body, side
full-body, back full-body, and face close-up panels.

## 4. Generate Images with Codex

Ask Codex to read each generated prompt, call image generation, and copy the
result to:

```text
characters/<id>/reference-sheet.png
```

## 5. Generate Shot Prompts

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli shot-prompts \
  --project projects/lighthouse-demo
```

Storyboard prompts are written under `shots/prompts/`. Save generated frames to:

```text
shots/images/<shot-id>.png
```

## 6. Record Targeted Retries

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli retry \
  --project projects/lighthouse-demo \
  --asset-id shot-001 \
  --failure-class shot_misread \
  --reason "The frame shows the wrong lighthouse door." \
  --previous-prompt shots/prompts/shot-001.md \
  --retry-prompt shots/prompts/shot-001-retry-001.md
```
