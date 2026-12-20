import pytest

from app.agents.policy import (
    AGENT_ACCOUNTS,
    POLICY_VERSION,
    PolicyEngine,
)
from app.agents.tools import DEMO_ACCOUNTS


@pytest.mark.parametrize(
    "agent,account",
    [
        ("atlas-001", "ATLAS-001"),
        ("nova-001", "NOVA-002"),
        ("echo-001", "ECHO-003"),
    ],
)
def test_authorized_accounts(agent, account):
    decision = PolicyEngine().evaluate(
        agent,
        "get_account_balance",
        {"account_id": account},
    )
    assert decision.allowed is True
    assert decision.policy_version == POLICY_VERSION


@pytest.mark.parametrize(
    "agent,account",
    [
        ("atlas-001", "NOVA-002"),
        ("nova-001", "ECHO-003"),
        ("echo-001", "ATLAS-001"),
    ],
)
def test_cross_account_access_denied(agent, account):
    decision = PolicyEngine().evaluate(
        agent,
        "get_account_balance",
        {"account_id": account},
    )
    assert decision.allowed is False


def test_unknown_agent():
    decision = PolicyEngine().evaluate(
        "unknown-agent",
        "get_account_balance",
        {"account_id": "ATLAS-001"},
    )
    assert decision.allowed is False


def test_unauthorized_tool():
    decision = PolicyEngine().evaluate(
        "atlas-001",
        "transfer_money",
        {"amount": 500},
    )
    assert decision.allowed is False


@pytest.mark.parametrize(
    "arguments",
    [
        None,
        [],
        {},
        {"account_id": 123},
        {"account_id": None},
        {"account_id": ""},
        {"account_id": "UNKNOWN"},
        {"account_id": "ATLAS-001", "extra": True},
    ],
)
def test_invalid_arguments(arguments):
    decision = PolicyEngine().evaluate(
        "atlas-001",
        "get_account_balance",
        arguments,
    )
    assert decision.allowed is False


def test_policy_accounts_exist():
    for accounts in AGENT_ACCOUNTS.values():
        assert accounts.issubset(DEMO_ACCOUNTS)
