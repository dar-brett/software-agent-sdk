from datetime import UTC, datetime

from openhands.sdk.agent.acp_provider_usage import normalize_acp_provider_usage


def test_normalizes_codex_rate_limits_to_provider_usage() -> None:
    usage = normalize_acp_provider_usage(
        "@agentclientprotocol/codex-acp",
        {
            "_codex/rateLimits": [
                {
                    "limitId": "standard",
                    "limitName": "Standard",
                    "primary": {
                        "usedPercent": 30,
                        "resetsAt": 1_800_000_000,
                        "windowDurationMins": 300,
                    },
                    "secondary": {
                        "usedPercent": 60,
                        "resetsAt": 1_800_500_000,
                        "windowDurationMins": 10_080,
                    },
                    "credits": {
                        "unlimited": False,
                        "balance": "12.50",
                    },
                    "individualLimit": {
                        "limit": "100.00",
                        "used": "25.00",
                        "remainingPercent": 75,
                        "resetsAt": 1_801_000_000,
                    },
                    "planType": "plus",
                }
            ]
        },
    )

    assert usage is not None
    assert usage.provider_id == "codex"
    assert usage.provider_name == "Codex"
    assert usage.plan == "plus"
    assert [allocation.id for allocation in usage.allocations] == [
        "standard:primary",
        "standard:secondary",
        "standard:credits",
        "standard:individual",
    ]
    assert usage.allocations[0].remaining_percent == 70
    assert usage.allocations[0].resets_at == datetime.fromtimestamp(
        1_800_000_000, tz=UTC
    )
    assert usage.allocations[2].remaining == "12.50"
    assert usage.allocations[2].unit == "USD"
    assert usage.allocations[3].used_percent == 25


def test_ignores_codex_metadata_from_other_acp_providers() -> None:
    usage = normalize_acp_provider_usage(
        "claude-agent-acp",
        {"_codex/rateLimits": [{"limitId": "standard"}]},
    )

    assert usage is None
