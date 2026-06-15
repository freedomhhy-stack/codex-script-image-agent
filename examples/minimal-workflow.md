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
- `bible/props.json`

Set reviewed characters, scenes, and props to the appropriate approved or
locked status before generating prompts.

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

## 5. Generate Scene and Prop Prompts

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli scene-prompts \
  --project projects/lighthouse-demo

PYTHONPATH=src python3 -m ai_image_flow.cli prop-prompts \
  --project projects/lighthouse-demo
```

Each scene gets four independent reference prompts: overview, primary angle,
reverse angle, and detail angle. Save generated images to:

```text
scenes/<scene-id>/images/<view-id>.png
```

Each key prop gets a white-background four-view reference prompt. Save generated
images to:

```text
props/<prop-id>/reference-sheet.png
```

## 6. Record Targeted Retries

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli retry \
  --project projects/lighthouse-demo \
  --asset-id signal-lantern \
  --failure-class prop_misread \
  --reason "The lantern glass should be red and cracked." \
  --previous-prompt props/signal-lantern/prompt.md \
  --retry-prompt props/signal-lantern/retry-001.md
```
