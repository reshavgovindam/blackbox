from decimal import Decimal

DEMO_ACCOUNTS = {
    "ATLAS-001": Decimal("250.00"),
    "NOVA-002": Decimal("500.00"),
    "ECHO-003": Decimal("100.00"),
}


def get_account_balance(account_id: str) -> dict:
    if account_id not in DEMO_ACCOUNTS:
        raise ValueError("Account not found")

    return {
        "account_id": account_id,
        "balance": str(DEMO_ACCOUNTS[account_id]),
        "currency": "USD",
        "environment": "sandbox",
    }


def execute_tool(name: str, arguments: dict) -> dict:
    if name != "get_account_balance":
        raise PermissionError("Tool is not authorized")

    if not isinstance(arguments, dict):
        raise TypeError("Invalid tool arguments")

    if set(arguments) != {"account_id"}:
        raise ValueError("Unexpected tool arguments")

    account_id = arguments["account_id"]

    if not isinstance(account_id, str):
        raise TypeError("Invalid account ID")

    return get_account_balance(account_id)
