from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from .project import project_paths
from .storage import read_json, read_text


_SAFE_PROJECT_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def create_app(workspace: Path) -> FastAPI:
    workspace = workspace.resolve()
    app = FastAPI(title="AI Image Flow Dashboard")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return _index_html()

    @app.get("/projects/{project}", response_class=HTMLResponse)
    def project_page(project: str) -> str:
        project_root = resolve_project_root(workspace, project)
        return _project_html(project_root.name)

    @app.get("/api/projects")
    def list_projects() -> dict[str, list[dict[str, Any]]]:
        projects_root = workspace / "projects"
        projects = []
        if projects_root.exists():
            for project_root in sorted(path for path in projects_root.iterdir() if path.is_dir()):
                if not _SAFE_PROJECT_RE.fullmatch(project_root.name):
                    continue
                detail = build_project_detail(workspace, project_root)
                projects.append(
                    {
                        "id": project_root.name,
                        "name": project_root.name,
                        "url": f"/projects/{quote(project_root.name)}",
                        "characters": len(detail["characters"]),
                        "scenes": len(detail["scenes"]),
                        "props": len(detail["props"]),
                        "retries": len(detail["retries"]),
                    }
                )
        return {"projects": projects}

    @app.get("/api/projects/{project}")
    def project_detail(project: str) -> dict[str, Any]:
        project_root = resolve_project_root(workspace, project)
        return build_project_detail(workspace, project_root)

    @app.get("/media/{project}/{asset_path:path}")
    def media(project: str, asset_path: str) -> FileResponse:
        project_root = resolve_project_root(workspace, project)
        try:
            file_path = resolve_project_file(workspace, project_root, asset_path)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="File not found") from exc
        if not file_path.is_file() or file_path.suffix.lower() not in _IMAGE_EXTENSIONS:
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(file_path)

    return app


def resolve_project_root(workspace: Path, project: str) -> Path:
    if not _SAFE_PROJECT_RE.fullmatch(project):
        raise HTTPException(status_code=404, detail="Project not found")

    projects_root = (workspace / "projects").resolve()
    project_root = (projects_root / project).resolve()
    if not _is_relative_to(project_root, projects_root) or not project_root.is_dir():
        raise HTTPException(status_code=404, detail="Project not found")
    return project_root


def resolve_project_file(workspace: Path, project_root: Path, relative_path: str) -> Path:
    workspace_projects = (workspace / "projects").resolve()
    project_root = project_root.resolve()
    if not _is_relative_to(project_root, workspace_projects):
        raise ValueError("Project root must be inside projects/")

    raw_path = Path(relative_path)
    if raw_path.is_absolute():
        raise ValueError("Project file path must be relative")

    file_path = (project_root / raw_path).resolve()
    if not _is_relative_to(file_path, project_root):
        raise ValueError("Project file path escapes project root")
    return file_path


def build_project_detail(workspace: Path, project_root: Path) -> dict[str, Any]:
    paths = project_paths(project_root)
    characters_index = _read_object(paths.characters_index)
    scenes_index = _read_object(paths.scenes_index)
    props_index = _read_object(paths.props_index)
    retry_log = _read_object(paths.retry_log)

    return {
        "id": project_root.name,
        "name": project_root.name,
        "url": f"/projects/{quote(project_root.name)}",
        "characters": [
            _character_summary(workspace, project_root, character)
            for character in _object_list(characters_index.get("characters"))
        ],
        "scenes": [
            _scene_summary(workspace, project_root, scene)
            for scene in _object_list(scenes_index.get("scenes"))
        ],
        "props": [
            _prop_summary(workspace, project_root, prop)
            for prop in _object_list(props_index.get("props"))
        ],
        "retries": _object_list(retry_log.get("retries")),
        "notes": _read_text_or_empty(paths.review_notes),
    }


def _scene_summary(workspace: Path, project_root: Path, scene: dict[str, Any]) -> dict[str, Any]:
    scene_id = _string_value(scene.get("id"))
    views = []
    for view in _object_list(scene.get("reference_views")):
        prompt_path = _string_value(view.get("prompt_path"))
        image_path = _string_value(view.get("image_path"))
        image_exists = _project_file_exists(workspace, project_root, image_path)
        views.append(
            {
                "id": _string_value(view.get("id")),
                "title": _string_value(view.get("title")),
                "status": _string_value(view.get("status"), "draft"),
                "prompt_path": prompt_path,
                "prompt_text": _project_text_or_empty(workspace, project_root, prompt_path),
                "image_path": image_path,
                "image_exists": image_exists,
                "image_url": _media_url(project_root.name, image_path) if image_exists else None,
            }
        )
    return {
        "id": scene_id,
        "display_name": _string_value(scene.get("set_name") or scene.get("name"), scene_id),
        "location": _string_value(scene.get("location")),
        "status": _string_value(scene.get("status"), "draft"),
        "summary": _scene_description(scene),
        "views": views,
    }


def _prop_summary(workspace: Path, project_root: Path, prop: dict[str, Any]) -> dict[str, Any]:
    prop_id = _string_value(prop.get("id"))
    prompt_path = _string_value(prop.get("prompt_path") or f"props/{prop_id}/prompt.md")
    image_path = _string_value(prop.get("image_path") or f"props/{prop_id}/reference-sheet.png")
    image_exists = _project_file_exists(workspace, project_root, image_path)
    return {
        "id": prop_id,
        "display_name": _string_value(prop.get("display_name"), prop_id),
        "story_function": _string_value(prop.get("story_function")),
        "status": _string_value(prop.get("status"), "draft"),
        "summary": _prop_description(prop),
        "prompt_path": prompt_path,
        "prompt_text": _project_text_or_empty(workspace, project_root, prompt_path),
        "image_path": image_path,
        "image_exists": image_exists,
        "image_url": _media_url(project_root.name, image_path) if image_exists else None,
    }


def _character_summary(
    workspace: Path, project_root: Path, character: dict[str, Any]
) -> dict[str, Any]:
    character_id = _string_value(character.get("id"))
    status_data = _read_object(project_root / "characters" / character_id / "status.json")
    prompt_path = _string_value(
        status_data.get("prompt_path")
        or character.get("prompt_path")
        or f"characters/{character_id}/prompt.md"
    )
    image_path = _string_value(
        status_data.get("reference_sheet_path")
        or character.get("reference_sheet_path")
        or f"characters/{character_id}/reference-sheet.png"
    )
    image_exists = _project_file_exists(workspace, project_root, image_path)

    return {
        "id": character_id,
        "display_name": _string_value(character.get("display_name"), character_id),
        "role": _string_value(character.get("role")),
        "status": _string_value(character.get("status") or status_data.get("status"), "draft"),
        "summary": _character_description(character),
        "prompt_path": prompt_path,
        "prompt_text": _project_text_or_empty(workspace, project_root, prompt_path),
        "image_path": image_path,
        "image_exists": image_exists,
        "image_url": _media_url(project_root.name, image_path) if image_exists else None,
    }


def _read_object(path: Path) -> dict[str, Any]:
    try:
        value = read_json(path)
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _object_list(value: object) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _project_text_or_empty(workspace: Path, project_root: Path, relative_path: str) -> str:
    try:
        path = resolve_project_file(workspace, project_root, relative_path)
    except ValueError:
        return ""
    return _read_text_or_empty(path)


def _read_text_or_empty(path: Path) -> str:
    try:
        return read_text(path)
    except OSError:
        return ""


def _project_file_exists(workspace: Path, project_root: Path, relative_path: str) -> bool:
    try:
        path = resolve_project_file(workspace, project_root, relative_path)
    except ValueError:
        return False
    return path.is_file()


def _character_description(character: dict[str, Any]) -> str:
    fields = [
        character.get("role"),
        character.get("age_range"),
        character.get("face_and_hair"),
        character.get("outfit"),
        character.get("continuity_notes"),
    ]
    return " / ".join(_string_value(value) for value in fields if _string_value(value))


def _scene_description(scene: dict[str, Any]) -> str:
    fields = [
        scene.get("location"),
        scene.get("time_of_day"),
        scene.get("visual_description"),
        scene.get("spatial_layout"),
        scene.get("continuity_constraints"),
    ]
    return " / ".join(_string_value(value) for value in fields if _string_value(value))


def _prop_description(prop: dict[str, Any]) -> str:
    fields = [
        prop.get("story_function"),
        prop.get("visual_description"),
        prop.get("materials"),
        prop.get("scale"),
        prop.get("continuity_notes"),
    ]
    return " / ".join(_string_value(value) for value in fields if _string_value(value))


def _media_url(project: str, relative_path: str) -> str:
    return f"/media/{quote(project)}/{quote(relative_path, safe='/')}"


def _string_value(value: object, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, list):
        return ", ".join(str(item) for item in value if item is not None)
    text = str(value)
    return text if text else default


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _index_html() -> str:
    return _page(
        "AI Image Flow",
        """
        <main class="shell">
          <header class="topbar">
            <div>
              <p class="eyebrow">Codex Script Image Agent</p>
              <h1>项目看板</h1>
            </div>
            <button class="icon-button" type="button" data-refresh title="刷新">↻</button>
          </header>
          <section class="panel">
            <div class="section-heading">
              <h2>本地项目</h2>
              <span id="project-count" class="muted"></span>
            </div>
            <div id="projects" class="project-list"></div>
          </section>
        </main>
        <script>
          async function loadProjects() {
            const response = await fetch('/api/projects');
            const data = await response.json();
            const count = document.getElementById('project-count');
            const list = document.getElementById('projects');
            count.textContent = `${data.projects.length} 个项目`;
            if (!data.projects.length) {
              list.innerHTML = '<p class="empty">projects/ 下还没有可展示项目。</p>';
              return;
            }
            list.innerHTML = data.projects.map(project => `
              <a class="project-row" href="${project.url}">
                <strong>${escapeHtml(project.name)}</strong>
                <span>${project.characters} 角色</span>
                <span>${project.scenes} 场景</span>
                <span>${project.props} 道具</span>
                <span>${project.retries} 重试</span>
              </a>
            `).join('');
          }
          document.querySelector('[data-refresh]').addEventListener('click', loadProjects);
          loadProjects();
        </script>
        """,
    )


def _project_html(project: str) -> str:
    safe_project = html.escape(project)
    api_path = f"/api/projects/{quote(project)}"
    return _page(
        f"{safe_project} - AI Image Flow",
        f"""
        <main class="shell">
          <header class="topbar">
            <div>
              <p class="eyebrow">项目看板</p>
              <h1>{safe_project}</h1>
            </div>
            <div class="toolbar">
              <a class="text-button" href="/">项目列表</a>
              <button class="icon-button" type="button" data-refresh title="刷新">↻</button>
            </div>
          </header>
          <nav class="tabs" aria-label="项目内容">
            <button class="tab active" data-tab="characters" type="button">角色</button>
            <button class="tab" data-tab="scenes" type="button">场景</button>
            <button class="tab" data-tab="props" type="button">道具</button>
            <button class="tab" data-tab="review" type="button">重试/记录</button>
          </nav>
          <section id="content" class="panel"></section>
        </main>
        <script>
          const apiPath = {json.dumps(api_path)};
          let currentTab = 'characters';
          let projectData = null;

          async function loadProject() {{
            const response = await fetch(apiPath);
            projectData = await response.json();
            render();
          }}

          function render() {{
            document.querySelectorAll('.tab').forEach(button => {{
              button.classList.toggle('active', button.dataset.tab === currentTab);
            }});
            if (!projectData) return;
            if (currentTab === 'characters') renderCharacters();
            if (currentTab === 'scenes') renderScenes();
            if (currentTab === 'props') renderProps();
            if (currentTab === 'review') renderReview();
          }}

          function renderCharacters() {{
            const rows = projectData.characters.map(character => card(`
              <div class="asset-grid">
                ${{imageBlock(character)}}
                <div class="asset-body">
                  <div class="asset-heading">
                    <h2>${{escapeHtml(character.display_name || character.id)}}</h2>
                    <span class="status">${{escapeHtml(character.status)}}</span>
                  </div>
                  <p class="muted">${{escapeHtml(character.summary || character.role || '暂无角色摘要')}}</p>
                  ${{pathLine('图片', character.image_path, character.image_exists)}}
                  ${{promptBlock(character.prompt_text, character.prompt_path)}}
                </div>
              </div>
            `)).join('');
            content(rows || '<p class="empty">暂无角色数据。</p>');
          }}

          function renderScenes() {{
            const rows = projectData.scenes.map(scene => card(`
              <div class="asset-heading">
                <h2>${{escapeHtml(scene.display_name || scene.id)}}</h2>
                <span class="status">${{escapeHtml(scene.status)}}</span>
              </div>
              <p class="muted">${{escapeHtml(scene.summary || scene.location || '暂无场景摘要')}}</p>
              <div class="view-grid">
                ${{scene.views.map(view => `
                  <div class="mini-asset">
                    ${{imageBlock(view)}}
                    <h3>${{escapeHtml(view.title || view.id)}}</h3>
                    ${{pathLine('图片', view.image_path, view.image_exists)}}
                    ${{promptBlock(view.prompt_text, view.prompt_path)}}
                  </div>
                `).join('') || '<p class="empty">暂无场景视角 prompt。</p>'}}
              </div>
            `)).join('');
            content(rows || '<p class="empty">暂无场景数据。</p>');
          }}

          function renderProps() {{
            const rows = projectData.props.map(prop => card(`
              <div class="asset-grid">
                ${{imageBlock(prop)}}
                <div class="asset-body">
                  <div class="asset-heading">
                    <h2>${{escapeHtml(prop.display_name || prop.id)}}</h2>
                    <span class="status">${{escapeHtml(prop.status)}}</span>
                  </div>
                  <p class="muted">${{escapeHtml(prop.summary || prop.story_function || '暂无道具摘要')}}</p>
                  ${{pathLine('图片', prop.image_path, prop.image_exists)}}
                  ${{promptBlock(prop.prompt_text, prop.prompt_path)}}
                </div>
              </div>
            `)).join('');
            content(rows || '<p class="empty">暂无道具数据。</p>');
          }}

          function renderReview() {{
            const retries = projectData.retries.map(retry => card(`
              <div class="asset-heading">
                <h2>${{escapeHtml(retry.asset_id || '未命名资产')}}</h2>
                <span class="status">${{escapeHtml(retry.failure_class || '')}}</span>
              </div>
              <p>${{escapeHtml(retry.reason || '无原因记录')}}</p>
              <p class="muted">previous: ${{escapeHtml(retry.previous_prompt_path || '')}}</p>
              <p class="muted">retry: ${{escapeHtml(retry.retry_prompt_path || '')}}</p>
            `)).join('');
            content(`
              <section class="notes">
                <h2>Notes</h2>
                <pre>${{escapeHtml(projectData.notes || '暂无备注。')}}</pre>
              </section>
              <div class="stack">${{retries || '<p class="empty">暂无重试记录。</p>'}}</div>
            `);
          }}

          function card(inner) {{
            return `<article class="card">${{inner}}</article>`;
          }}

          function content(inner) {{
            document.getElementById('content').innerHTML = inner;
          }}

          function imageBlock(asset) {{
            if (!asset.image_exists) return '<div class="image-empty">未落盘</div>';
            return `<a class="image-frame" href="${{asset.image_url}}" target="_blank" rel="noreferrer">
              <img src="${{asset.image_url}}" alt="">
            </a>`;
          }}

          function promptBlock(promptText, promptPath) {{
            const text = promptText || '';
            return `<div class="prompt">
              <div class="prompt-head">
                <span>${{escapeHtml(promptPath || 'prompt')}}</span>
                <button type="button" class="copy-button" data-copy="${{escapeAttribute(text)}}">复制</button>
              </div>
              <pre>${{escapeHtml(text || '暂无 prompt 文件。')}}</pre>
            </div>`;
          }}

          function pathLine(label, path, exists) {{
            return `<p class="path-line"><strong>${{label}}</strong> <code>${{escapeHtml(path || '')}}</code> <span class="${{exists ? 'ok' : 'missing'}}">${{exists ? '已落盘' : '缺失'}}</span></p>`;
          }}

          document.querySelectorAll('.tab').forEach(button => {{
            button.addEventListener('click', () => {{
              currentTab = button.dataset.tab;
              render();
            }});
          }});
          document.querySelector('[data-refresh]').addEventListener('click', loadProject);
          document.addEventListener('click', event => {{
            const button = event.target.closest('[data-copy]');
            if (!button) return;
            navigator.clipboard.writeText(button.dataset.copy || '');
            button.textContent = '已复制';
            setTimeout(() => button.textContent = '复制', 900);
          }});
          loadProject();
        </script>
        """,
    )


def _page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --panel: #ffffff;
      --text: #18202a;
      --muted: #667085;
      --line: #d9dee7;
      --accent: #22577a;
      --accent-soft: #e8f1f5;
      --ok: #26734d;
      --warn: #a15c00;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: 0;
    }}
    button, a {{ font: inherit; }}
    .shell {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
      padding: 28px 0 40px;
    }}
    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 18px;
    }}
    .eyebrow {{
      margin: 0 0 4px;
      color: var(--muted);
      font-size: 13px;
      text-transform: uppercase;
    }}
    h1 {{ margin: 0; font-size: 30px; line-height: 1.15; }}
    h2 {{ margin: 0; font-size: 18px; line-height: 1.3; }}
    .toolbar {{ display: flex; align-items: center; gap: 10px; }}
    .icon-button, .text-button, .copy-button {{
      border: 1px solid var(--line);
      background: var(--panel);
      color: var(--text);
      border-radius: 8px;
      min-height: 36px;
      padding: 0 12px;
      cursor: pointer;
      text-decoration: none;
    }}
    .icon-button {{ width: 38px; padding: 0; font-size: 20px; }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
    }}
    .section-heading {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 14px;
    }}
    .tabs {{
      display: flex;
      gap: 8px;
      margin-bottom: 14px;
      overflow-x: auto;
    }}
    .tab {{
      border: 1px solid var(--line);
      background: var(--panel);
      color: var(--text);
      border-radius: 8px;
      min-height: 38px;
      padding: 0 16px;
      cursor: pointer;
      white-space: nowrap;
    }}
    .tab.active {{
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }}
    .project-list, .stack {{ display: grid; gap: 12px; }}
    .project-row {{
      display: grid;
      grid-template-columns: minmax(180px, 1fr) repeat(4, minmax(56px, max-content));
      align-items: center;
      gap: 12px;
      padding: 13px 14px;
      border: 1px solid var(--line);
      border-radius: 8px;
      color: inherit;
      text-decoration: none;
    }}
    .project-row:hover {{ border-color: var(--accent); }}
    .card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      margin-bottom: 14px;
    }}
    .asset-grid {{
      display: grid;
      grid-template-columns: minmax(170px, 240px) minmax(0, 1fr);
      gap: 16px;
    }}
    .view-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-top: 14px;
    }}
    .mini-asset h3 {{
      margin: 10px 0 6px;
      font-size: 15px;
      line-height: 1.25;
    }}
    .image-frame, .image-empty {{
      aspect-ratio: 4 / 3;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #f9fafb;
      display: grid;
      place-items: center;
      overflow: hidden;
      color: var(--muted);
      text-decoration: none;
    }}
    .image-frame img {{
      width: 100%;
      height: 100%;
      object-fit: contain;
      background: #fff;
    }}
    .asset-body {{ min-width: 0; }}
    .asset-heading {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 8px;
    }}
    .status {{
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 4px 9px;
      color: var(--muted);
      font-size: 13px;
      white-space: nowrap;
    }}
    .muted {{ color: var(--muted); }}
    .path-line code {{
      word-break: break-all;
      color: var(--accent);
    }}
    .ok {{ color: var(--ok); }}
    .missing {{ color: var(--warn); }}
    .prompt {{
      margin-top: 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
    }}
    .prompt-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 9px 10px;
      background: #f8fafc;
      color: var(--muted);
      font-size: 13px;
    }}
    pre {{
      margin: 0;
      padding: 12px;
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 13px;
      line-height: 1.45;
      overflow-wrap: anywhere;
    }}
    .notes {{
      border: 1px solid var(--line);
      border-radius: 8px;
      margin-bottom: 14px;
    }}
    .notes h2 {{ padding: 12px 12px 0; }}
    .empty {{
      margin: 0;
      color: var(--muted);
      padding: 10px 0;
    }}
    @media (max-width: 760px) {{
      .shell {{ width: min(100% - 20px, 1180px); padding-top: 18px; }}
      .topbar {{ align-items: flex-start; }}
      h1 {{ font-size: 24px; }}
      .asset-grid, .project-row {{ grid-template-columns: 1fr; }}
      .asset-heading {{ align-items: flex-start; flex-direction: column; }}
    }}
  </style>
</head>
<body>
  <script>
    function escapeHtml(value) {{
      return String(value ?? '').replace(/[&<>"']/g, char => ({{
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
      }}[char]));
    }}
    function escapeAttribute(value) {{
      return escapeHtml(value).replace(/`/g, '&#96;');
    }}
  </script>
  {body}
</body>
</html>
"""
