# AI Image Auto Flow Design

## Summary

Build a Codex-driven image production workflow for short-form live-action scripts. The user provides a script, Codex parses it into structured production assets, generates one white-background character reference sheet per character, asks for approval at checkpoints, and then generates storyboard images for confirmed shots.

This first version is a workflow run inside Codex and the local project directory. It is not an independent web app, SaaS product, or external image-generation backend integration.

## Goals

- Accept either free-form pasted scripts or a structured script template.
- Support short-video scale scripts: 1-3 minutes, roughly 10-30 shots.
- Target live-action short drama / cinematic storyboard imagery.
- Extract characters, scenes, style direction, and a draft shot list from the script.
- Generate a character reference sheet for each character.
- Let the user approve parsed structure, character assets, and shot list before batch image generation.
- Generate one storyboard image per confirmed shot using Codex image generation.
- Save all intermediate files, prompts, images, statuses, and retry notes in the project directory.
- Allow retrying one character or one shot without restarting the whole workflow.

## Non-Goals

- No independent web app in the first version.
- No database-backed multi-user asset manager.
- No ComfyUI, Stable Diffusion, LoRA, ControlNet, or external image API integration in the first version.
- No video editing, lip sync, voiceover, subtitles, or final video assembly.
- No promise of film-grade face consistency across all generated shots.
- No complex automated image scoring or best-image selection model.

## Recommended Approach

Use a checkpoint workflow rather than a one-click black box.

The workflow has these stages:

1. Script input
2. Script parse and user confirmation
3. Character reference sheet generation
4. Character approval and locking
5. Shot list confirmation
6. Per-shot prompt assembly
7. Batch storyboard image generation
8. Review and targeted retries

This approach keeps Codex fast while limiting costly mistakes. If the script is misread or a character is wrong, the user catches it before the error propagates into dozens of generated images.

## Workflow

### 1. Script Input

The user can provide:

- Free-form pasted script text.
- A structured template with sections for characters, scenes, script body, and style requirements.

Codex stores the original input as `script/raw.md`.

### 2. Parse Confirmation

Codex parses the script into:

- Character list
- Scene list
- Style summary
- Draft shot list
- Potential continuity constraints

Codex presents this structure to the user before generating assets. The user can correct missing characters, wrong relationships, scene details, mood, or shot assumptions.

### 3. Character Reference Sheets

After parse approval, Codex generates one reference sheet per character.

Each reference sheet must be a single image on a pure white background containing:

- Full-body front view
- Full-body side view
- Full-body back view
- Face close-up

The sheet should show the same person, same hairstyle, same outfit, and same identity across all panels. The face close-up should use a neutral expression and clearly show stable facial features.

The saved asset should be named `reference-sheet.png`.

### 4. Character Locking

Each character starts as `draft`.

The user can:

- Approve and lock the character.
- Mark the character as needing retry.
- Provide retry notes such as "older", "less fashionable", "same outfit but shorter hair", or "face too different from description".

Only `locked` characters can be used in batch storyboard generation.

### 5. Shot List Confirmation

Codex creates a shot list for 10-30 shots. Each shot should include:

- Shot id
- Scene id
- Characters present
- Location
- Time of day
- Shot size / framing
- Camera angle or movement when useful
- Action
- Emotion
- Visual intent
- Continuity notes

The user confirms or edits this shot list before image generation.

### 6. Prompt Assembly

Each storyboard prompt is assembled from:

- The global style bible
- Locked character descriptions
- Scene description
- The individual shot intent

The prompt must not redesign locked characters. It should vary only the shot-specific details: expression, pose, action, framing, lighting, and environment.

### 7. Storyboard Image Generation

Codex generates one image per confirmed shot using the built-in image-generation capability.

Each shot stores:

- The prompt used
- The generated image
- The generation status
- Retry notes, if any

### 8. Review and Retry

The user reviews generated images. Failed items are marked `needs_retry` with a reason.

Retry rules:

- Retry one character without modifying other characters.
- Retry one shot without regenerating the whole shot list.
- Keep previous prompt and retry reason for traceability.
- Only patch the specific failure unless the user asks for broader changes.

## File Layout

Use a file-first asset library so Codex can resume, inspect, and selectively retry work.

```text
projects/
  short-film-name/
    script/
      raw.md
      parsed.json
    bible/
      style.md
      characters.json
      scenes.json
    characters/
      lead-a/
        spec.md
        reference-sheet.png
        prompt.md
        status.json
      supporting-b/
        spec.md
        reference-sheet.png
        prompt.md
        status.json
    shots/
      shot-list.json
      prompts/
        shot-001.md
        shot-002.md
      images/
        shot-001.png
        shot-002.png
      status.json
    review/
      notes.md
      retries.json
```

## Status Model

Use a small explicit status model:

- `draft`: created by Codex, waiting for user review.
- `approved`: accepted by the user, but not necessarily final.
- `locked`: finalized and safe for downstream use.
- `needs_retry`: rejected or incomplete; requires notes before retrying.

The workflow should block downstream generation when required upstream assets are not locked.

## Data Contracts

### Character

Each character should include:

- Stable id
- Display name
- Role in story
- Age range
- Gender presentation, if relevant to the script
- Face and hair description
- Body type and posture
- Outfit
- Personality and performance notes
- Continuity notes
- Reference sheet path
- Status

### Scene

Each scene should include:

- Stable id
- Name
- Location
- Time of day
- Mood
- Key props
- Lighting notes
- Continuity constraints

### Shot

Each shot should include:

- Stable id
- Scene id
- Order
- Characters
- Action
- Emotion
- Shot size
- Camera angle
- Location
- Lighting
- Prompt path
- Image path
- Status
- Retry count

## Error Handling

Common failure classes:

- `parse_error`: missing or incorrect character, scene, or shot interpretation.
- `character_mismatch`: face, age, hair, body, or outfit does not match the character spec.
- `shot_misread`: action, emotion, framing, or character relationship is wrong.
- `visual_artifact`: distorted body, unusable composition, watermark, unwanted text, or style drift.
- `blocked_state`: a required upstream asset is not in the required state; characters must be `locked`, and the shot list must be `approved`.
- `generation_failure`: image generation fails or does not return a usable asset.

For each failure, record:

- Asset id
- Failure class
- Human-readable reason
- Previous prompt path
- Retry prompt path, if created
- Timestamp
- Result status

## Acceptance Criteria

The first version is successful when:

- A 1-3 minute live-action script can be saved as `script/raw.md`.
- Codex can produce a user-reviewable parse with characters, scenes, style, and 10-30 draft shots.
- Each approved character has a white-background `reference-sheet.png` containing front, side, back, and face close-up views.
- The workflow blocks storyboard generation until required characters are locked.
- A confirmed shot list can be saved as `shots/shot-list.json`.
- Each confirmed shot can produce a saved prompt and storyboard image.
- Failed characters or shots can be marked `needs_retry` and regenerated independently.
- All key outputs are saved in the project directory so a later Codex session can continue from existing files.

## Open Implementation Notes

- The first implementation should favor clear Markdown and JSON files over custom databases.
- The image-generation adapter should be narrow even though the first version uses Codex built-in generation. This keeps future API or ComfyUI integration possible without changing the asset workflow.
- Prompt templates should be explicit about not redesigning locked characters.
- Character reference sheets should use a plain white background so they are easy to inspect and reuse as references.
