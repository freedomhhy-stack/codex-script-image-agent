from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from .models import FailureClass, RetryEntry, assert_failure_class
from .project import project_paths
from .storage import read_json, write_json


def now_shanghai_iso() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def _read_retry_log(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"retries": []}

    try:
        data = read_json(path)
    except OSError as exc:
        raise ValueError(f"Retry log is missing or unreadable: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid retry log JSON: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise ValueError("Retry log must be a JSON object")

    retries = data.get("retries", [])
    if not isinstance(retries, list):
        raise ValueError("Retry log 'retries' must be a list")

    data["retries"] = retries
    return data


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
    data = _read_retry_log(paths.retry_log)
    retries = data["retries"]
    retries.append(entry.to_dict())
    write_json(paths.retry_log, data)
    return entry
