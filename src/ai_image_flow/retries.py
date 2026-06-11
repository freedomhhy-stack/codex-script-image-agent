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
