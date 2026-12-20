from dataclasses import dataclass

POLICY_VERSION = "blackbox-policy-v1"


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    allowed: bool
    reason: str
    policy_version: str = POLICY_VERSION


AGENT_ACCOUNTS = {
    "atlas-001": frozenset({"ATLAS-001"}),
    "nova-001": frozenset({"NOVA-002"}),
    "echo-001": frozenset({"ECHO-003"}),
}


class PolicyEngine:
    """Evaluate tool permissions before execution."""

    def evaluate(
        self,
        agent_id: str,
        tool_name: str,
        arguments: object,
    ) -> PolicyDecision:

        if agent_id not in AGENT_ACCOUNTS:
            return PolicyDecision(
                False,
                "Unknown agent",
            )

        if tool_name != "get_account_balance":
            return PolicyDecision(
                False,
                "Tool is not authorized",
            )

        if not isinstance(arguments, dict):
            return PolicyDecision(
                False,
                "Invalid tool arguments",
            )

        if set(arguments) != {"account_id"}:
            return PolicyDecision(
                False,
                "Unexpected tool arguments",
            )

        account_id = arguments["account_id"]

        if not isinstance(account_id, str):
            return PolicyDecision(
                False,
                "Invalid account ID",
            )

        if account_id not in AGENT_ACCOUNTS[agent_id]:
            return PolicyDecision(
                False,
                "Account access denied",
            )

        return PolicyDecision(
            True,
            "Tool and account access authorized",
        )
