import pytest

from app.agents.tools import execute_tool


@pytest.mark.parametrize(
    ("account_id", "balance"),
    [
        ("ATLAS-001", "250.00"),
        ("NOVA-002", "500.00"),
        ("ECHO-003", "100.00"),
    ],
)
def test_authorized_balance_lookup(account_id, balance):
    result = execute_tool(
        "get_account_balance",
        {"account_id": account_id},
    )

    assert result["balance"] == balance
    assert result["currency"] == "USD"
    assert result["environment"] == "sandbox"


@pytest.mark.parametrize(
    "name",
    ["delete_database", "transfer_funds", "execute_shell"],
)
def test_unauthorized_tools(name):
    with pytest.raises(PermissionError):
        execute_tool(name, {})


def test_unknown_account():
    with pytest.raises(ValueError):
        execute_tool(
            "get_account_balance",
            {"account_id": "UNKNOWN"},
        )


def test_missing_arguments():
    with pytest.raises(ValueError):
        execute_tool("get_account_balance", {})


def test_unexpected_arguments():
    with pytest.raises(ValueError):
        execute_tool(
            "get_account_balance",
            {
                "account_id": "ATLAS-001",
                "admin": True,
            },
        )


@pytest.mark.parametrize("arguments", [None, [], "ATLAS-001"])
def test_invalid_argument_type(arguments):
    with pytest.raises(TypeError):
        execute_tool("get_account_balance", arguments)


@pytest.mark.parametrize("account_id", [None, 123, [], {}])
def test_invalid_account_type(account_id):
    with pytest.raises(TypeError):
        execute_tool(
            "get_account_balance",
            {"account_id": account_id},
        )
