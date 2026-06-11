from __future__ import annotations

from collections.abc import Iterable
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


def _normalize_string_tuple(value: object, error_message: str) -> tuple[str, ...]:
    if isinstance(value, str) or not isinstance(value, Iterable):
        raise ValueError(error_message)

    normalized = tuple(value)
    if any(not isinstance(item, str) for item in normalized):
        raise ValueError(error_message)
    return normalized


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
    key_props: tuple[str, ...]
    lighting_notes: str
    continuity_constraints: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "key_props",
            _normalize_string_tuple(self.key_props, "Scene key_props must be a list or tuple of strings"),
        )

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["key_props"] = list(self.key_props)
        return data


@dataclass(frozen=True)
class Shot:
    id: str
    scene_id: str
    order: int
    characters: tuple[str, ...]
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
        object.__setattr__(
            self,
            "characters",
            _normalize_string_tuple(self.characters, "Shot characters must be a list or tuple of strings"),
        )
        assert_status(self.status)
        if self.order < 1:
            raise ValueError("Shot order must be greater than zero")
        if self.retry_count < 0:
            raise ValueError("Shot retry_count must be zero or greater")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["characters"] = list(self.characters)
        return data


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
