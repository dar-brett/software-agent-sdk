from datetime import UTC, datetime
from typing import Any

from openhands.sdk.conversation.provider_usage import (
    ProviderUsage,
    ProviderUsageAllocation,
)
from openhands.sdk.settings.acp_providers import detect_acp_provider_by_agent_name


_CODEX_RATE_LIMITS_META_KEY = "_codex/rateLimits"


def normalize_acp_provider_usage(
    agent_name: str | None,
    field_meta: dict[str, Any] | None,
) -> ProviderUsage | None:
    provider = detect_acp_provider_by_agent_name(agent_name or "")
    if provider is None or provider.key != "codex" or not field_meta:
        return None
    raw_limits = field_meta.get(_CODEX_RATE_LIMITS_META_KEY)
    if not isinstance(raw_limits, list):
        return None
    return _normalize_codex_rate_limits(raw_limits)


def _normalize_codex_rate_limits(raw_limits: list[Any]) -> ProviderUsage | None:
    allocations: list[ProviderUsageAllocation] = []
    plan: str | None = None

    for index, raw_limit in enumerate(raw_limits):
        if not isinstance(raw_limit, dict):
            continue
        limit_id = _non_empty_string(raw_limit.get("limitId")) or f"limit-{index}"
        limit_name = _non_empty_string(raw_limit.get("limitName")) or "Usage limit"
        plan = plan or _non_empty_string(raw_limit.get("planType"))

        for window_name in ("primary", "secondary"):
            window = raw_limit.get(window_name)
            if isinstance(window, dict):
                allocation = _normalize_percentage_window(
                    f"{limit_id}:{window_name}", limit_name, window
                )
                if allocation is not None:
                    allocations.append(allocation)

        credits = raw_limit.get("credits")
        if isinstance(credits, dict):
            balance = _decimal_string(credits.get("balance"))
            unlimited = credits.get("unlimited") is True
            if balance is not None or unlimited:
                allocations.append(
                    ProviderUsageAllocation(
                        id=f"{limit_id}:credits",
                        label="Credits",
                        remaining=balance,
                        unit="USD",
                        unlimited=unlimited,
                    )
                )

        individual = raw_limit.get("individualLimit")
        if isinstance(individual, dict):
            remaining_percent = _percentage(individual.get("remainingPercent"))
            allocations.append(
                ProviderUsageAllocation(
                    id=f"{limit_id}:individual",
                    label="Individual limit",
                    used_percent=(
                        100 - remaining_percent
                        if remaining_percent is not None
                        else None
                    ),
                    remaining_percent=remaining_percent,
                    resets_at=_timestamp(individual.get("resetsAt")),
                    used=_decimal_string(individual.get("used")),
                    limit=_decimal_string(individual.get("limit")),
                    unit="USD",
                )
            )

    if not allocations:
        return None
    return ProviderUsage(
        provider_id="codex",
        provider_name="Codex",
        plan=plan,
        allocations=allocations,
    )


def _normalize_percentage_window(
    allocation_id: str,
    label: str,
    window: dict[str, Any],
) -> ProviderUsageAllocation | None:
    used_percent = _percentage(window.get("usedPercent"))
    if used_percent is None:
        return None
    duration = window.get("windowDurationMins")
    return ProviderUsageAllocation(
        id=allocation_id,
        label=label,
        used_percent=used_percent,
        remaining_percent=100 - used_percent,
        resets_at=_timestamp(window.get("resetsAt")),
        window_duration_minutes=(
            duration if isinstance(duration, int) and duration >= 0 else None
        ),
    )


def _non_empty_string(value: Any) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _decimal_string(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, int | float) and not isinstance(value, bool):
        return str(value)
    return None


def _percentage(value: Any) -> float | None:
    if not isinstance(value, int | float) or isinstance(value, bool):
        return None
    return min(100.0, max(0.0, float(value)))


def _timestamp(value: Any) -> datetime | None:
    if not isinstance(value, int | float) or isinstance(value, bool):
        return None
    try:
        return datetime.fromtimestamp(value, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None
