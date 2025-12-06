from __future__ import annotations

from typing import Dict, List, Optional
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class BlockedUrl(BaseModel):
    url: str
    block_count: int


class ClassificationSummary(BaseModel):
    total_classifications: int
    count_by_label: Dict[str, int] = Field(default_factory=dict)
    count_by_source: Dict[str, int] = Field(default_factory=dict)
    avg_model_ms: Optional[float] = None
    top_blocked_urls: List[BlockedUrl] = Field(default_factory=list)
    latency_percentiles: Optional[Dict[str, float]] = None


class MemorySummary(BaseModel):
    cleanup_samples: int
    max_process_memory_mb: Optional[float] = None
    avg_process_memory_mb: Optional[float] = None
    ever_exceeded_half_limit: bool

class ClassificationEvent(BaseModel):
    model_config = {"protected_namespaces": ()}

    ts: str
    label: str
    source: str
    model_ms: float
    url: Optional[str] = None


class Sensitivity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class DefaultAction(str, Enum):
    ALLOW = "ALLOW"
    WARN = "WARN"
    BLOCK = "BLOCK"


class GlobalConfig(BaseModel):
    sensitivity: Sensitivity = Sensitivity.MEDIUM
    default_action: DefaultAction = DefaultAction.WARN
    deep_scan_enabled: bool = True
    max_model_ms_warning: int = 250

    @classmethod
    def default(cls) -> "GlobalConfig":
        return cls()

    @field_validator("max_model_ms_warning")
    @classmethod
    def validate_ms(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("max_model_ms_warning must be positive")
        return v


class GlobalConfigUpdate(BaseModel):
    sensitivity: Optional[Sensitivity] = None
    default_action: Optional[DefaultAction] = None
    deep_scan_enabled: Optional[bool] = None
    max_model_ms_warning: Optional[int] = None

    @field_validator("max_model_ms_warning")
    @classmethod
    def validate_ms(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("max_model_ms_warning must be positive")
        return v