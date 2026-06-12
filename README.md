# Codex Script Image Agent

> 中文说明在前，English follows.

Codex Script Image Agent is a file-first workflow agent for turning scripts into
structured AI image-production assets. It uses Codex as the operator/agent,
keeps project state on disk, and helps produce character reference sheets,
storyboard prompts, image paths, statuses, and retry records.

![Human character reference example](docs/assets/example-character-human-reference.png)

## 这是什么

这不是单个 prompt，也不只是一个普通 skill。它是一套 Codex 驱动的本地工作流：

1. 输入剧本。
2. Codex 将剧本整理成角色、场景和镜头清单。
3. CLI 生成角色参考图 prompt。
4. Codex 调用图片生成，把角色图保存到项目目录。
5. 人工确认并锁定角色。
6. CLI 生成镜头图 prompt。
7. Codex 继续生成镜头图，并记录需要重试的资产。

角色参考图 prompt 默认要求一张白底图中包含正面全身、侧面全身、背面全身和面部特写四个分栏。

## 和普通 Skill 的区别

普通 skill 更像是“教 Codex 怎么做某类任务”的说明包。这个项目可以被封装成 skill，但它本身多了一层生产流水线：

- 固定目录结构
- JSON 状态文件
- `draft`、`approved`、`locked`、`needs_retry` 状态门槛
- prompt 生成命令
- 图片保存路径约定
- retry 记录
- 单元测试

也就是说，skill 主要描述能力；这个项目把能力组织成可检查、可复用、可交接的工作流。

## 和直接使用语言模型/图片模型的区别

直接使用语言模型和图片模型时，项目容易变成一串临时对话：角色设定散落、prompt 不可追踪、图片文件没有固定位置、失败原因没有记录。

这个工作流把模型输出变成可管理的项目资产：

- 角色先出参考图，再被锁定。
- 镜头图必须复用锁定角色，不能随意重设人物。
- 每个 prompt 和每张图片都有稳定路径。
- 失败可以记录成 retry 条目。
- 本地文件可以进入版本管理或被明确排除。

语言模型负责理解和结构化，图片模型负责生成视觉内容；这个 agent 负责让两者形成可持续的制作流程。

## 安装

需要 Python 3.11+。当前版本没有第三方运行依赖。

```bash
git clone https://github.com/freedomhhy-stack/codex-script-image-agent.git
cd codex-script-image-agent
PYTHONPATH=src python3 -m unittest
```

也可以本地安装 CLI：

```bash
python3 -m pip install -e .
ai-image-flow --help
```

## 快速开始

创建本地项目：

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli init \
  --workspace . \
  --name "Lighthouse Demo" \
  --script-file examples/minimal-script.md
```

让 Codex 读取 `projects/lighthouse-demo/script/raw.md`，整理并审核：

- `bible/characters.json`
- `bible/scenes.json`
- `shots/shot-list.json`

生成角色参考图 prompt：

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli character-prompts \
  --project projects/lighthouse-demo
```

用 Codex 图片生成读取每个 `characters/<id>/prompt.md`，并把图片保存到：

```text
characters/<id>/reference-sheet.png
```

角色确认后，将角色状态设为 `locked`，将镜头清单和每个镜头设为 `approved`，再生成镜头 prompt：

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli shot-prompts \
  --project projects/lighthouse-demo
```

镜头图保存到：

```text
shots/images/<shot-id>.png
```

记录重试：

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli retry \
  --project projects/lighthouse-demo \
  --asset-id shot-001 \
  --failure-class shot_misread \
  --reason "The frame shows the wrong lighthouse door." \
  --previous-prompt shots/prompts/shot-001.md \
  --retry-prompt shots/prompts/shot-001-retry-001.md
```

## 示例图片

这些图片只展示输出形态，不包含完整测试项目、剧本文本、prompt 或状态文件。

![Creature reference example](docs/assets/example-character-creature-reference.png)

![Monster reference example](docs/assets/example-character-monster-reference.png)

## 当前边界

- 这是 file-first 工作流，不是 Web 应用。
- CLI 负责目录、prompt、状态和 retry 元数据。
- Codex 负责理解剧本、补充结构化 JSON、调用图片生成并落盘。
- 本仓库不要求本地 `OPENAI_API_KEY`；如果你要改成纯 API/CLI 批量生图，需要另行接入图片模型 API。
- `projects/` 默认被 `.gitignore` 排除，因为它通常包含私有剧本和生成资产。

## English

Codex Script Image Agent is a local, file-first workflow for turning scripts into
AI image-production assets. It is designed for Codex-assisted production: Codex
structures the script, the CLI writes prompts and state files, and Codex image
generation creates and saves visual assets.

## What It Does

1. Create a project from a script.
2. Structure the script into characters, scenes, and shots.
3. Generate character reference-sheet prompts.
4. Generate images with Codex and save them into the project.
5. Lock approved characters.
6. Generate storyboard-frame prompts.
7. Record targeted retry metadata when an output needs another pass.

Character prompts ask for one pure white-background reference sheet with four
panels: front full-body, side full-body, back full-body, and face close-up.

## Agent vs. Skill

A skill usually teaches Codex how to perform a class of tasks. This repository
can be wrapped as a skill later, but it already provides a production workflow:
directory conventions, JSON state, approval gates, prompt generation, image
paths, retries, and tests.

In short: a skill describes capability; this project organizes that capability
into a repeatable production pipeline.

## Why Not Just Use a Language Model and an Image Model?

Direct model use works for one-off images, but larger script projects need
continuity and traceability. This workflow keeps character designs, prompt files,
review states, generated image paths, and retry reasons in predictable places.

The language model handles script understanding and structure. The image model
handles visual generation. This agent keeps the whole process auditable and
repeatable.

## Install

```bash
git clone https://github.com/freedomhhy-stack/codex-script-image-agent.git
cd codex-script-image-agent
PYTHONPATH=src python3 -m unittest
```

Optional editable install:

```bash
python3 -m pip install -e .
ai-image-flow --help
```

## Quick Start

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli init \
  --workspace . \
  --name "Lighthouse Demo" \
  --script-file examples/minimal-script.md
```

Ask Codex to fill and review the project JSON files under
`projects/lighthouse-demo/`, then generate character prompts:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli character-prompts \
  --project projects/lighthouse-demo
```

Use Codex image generation from each character prompt and save the PNG to:

```text
characters/<id>/reference-sheet.png
```

After characters are locked and shots are approved:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli shot-prompts \
  --project projects/lighthouse-demo
```

Save generated storyboard frames to:

```text
shots/images/<shot-id>.png
```

Record targeted retries with:

```bash
PYTHONPATH=src python3 -m ai_image_flow.cli retry \
  --project projects/lighthouse-demo \
  --asset-id shot-001 \
  --failure-class shot_misread \
  --reason "The frame shows the wrong lighthouse door." \
  --previous-prompt shots/prompts/shot-001.md \
  --retry-prompt shots/prompts/shot-001-retry-001.md
```

## Development

```bash
PYTHONPATH=src python3 -m unittest
```

`projects/` is ignored by default because it is expected to contain private
scripts, generated prompts, and image assets.
