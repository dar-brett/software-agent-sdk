from datetime import datetime

from pydantic import BaseModel, Field


class ProviderUsageAllocation(BaseModel):
    """A provider-defined allocation normalized for generic clients."""

    id: str
    label: str
    used_percent: float | None = Field(default=None, ge=0, le=100)
    remaining_percent: float | None = Field(default=None, ge=0, le=100)
    resets_at: datetime | None = None
    window_duration_minutes: int | None = Field(default=None, ge=0)
    used: str | None = None
    limit: str | None = None
    remaining: str | None = None
    unit: str | None = None
    unlimited: bool = False


class ProviderUsage(BaseModel):
    """Latest allocation snapshot reported by an agent harness or provider."""

    provider_id: str
    provider_name: str
    plan: str | None = None
    allocations: list[ProviderUsageAllocation] = Field(default_factory=list)
