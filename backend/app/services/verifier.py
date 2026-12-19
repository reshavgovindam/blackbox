from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crypto.chain import (
    CHAIN_VERSION,
    GENESIS_HASH,
    compute_chain_hash,
)
from app.crypto.hashing import hash_event, is_valid_hash
from app.crypto.merkle import MerkleTree
from app.models.event import ExecutionEvent
from app.models.integrity import EventIntegrity
from app.schemas.integrity import (
    ExecutionIntegrityReport,
    IntegrityIssue,
    IntegrityIssueCode,
    IntegrityStatus,
)
from app.services.recorder import EventRecorder


class IntegrityVerifier:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def verify(
        self,
        execution_id: UUID,
    ) -> ExecutionIntegrityReport:
        target = str(execution_id)

        statement = (
            select(ExecutionEvent, EventIntegrity)
            .outerjoin(
                EventIntegrity,
                ExecutionEvent.event_id
                == EventIntegrity.event_id,
                full=True,
            )
            .where(
                or_(
                    ExecutionEvent.execution_id == target,
                    EventIntegrity.execution_id == target,
                )
            )
            .order_by(ExecutionEvent.sequence)
        )

        result = await self.session.execute(statement)
        rows = result.all()

        issues: list[IntegrityIssue] = []
        event_hashes: list[str] = []

        total = 0
        protected = 0
        unprotected = 0
        position = 0
        previous_hash = GENESIS_HASH

        for event, evidence in rows:

            if event is None:
                issues.append(
                    IntegrityIssue(
                        code=IntegrityIssueCode.MISSING_EVENT,
                        message="Integrity record has no event",
                        position=evidence.position,
                    )
                )
                continue

            if event.execution_id == target:
                total += 1

            if evidence is None:
                unprotected += 1

                issues.append(
                    IntegrityIssue(
                        code=IntegrityIssueCode.MISSING_INTEGRITY,
                        message="Event has no integrity evidence",
                    )
                )
                continue

            if event.execution_id == target:
                protected += 1

            position += 1

            def add_issue(code, message, current=evidence):
                issues.append(
                    IntegrityIssue(
                        code=code,
                        message=message,
                        position=current.position,
                    )
                )

            if (
                event.execution_id != target
                or evidence.execution_id != target
            ):
                add_issue(
                    IntegrityIssueCode.EXECUTION_MISMATCH,
                    "Event and evidence execution IDs disagree",
                )

            if evidence.position != position:
                add_issue(
                    IntegrityIssueCode.INVALID_POSITION,
                    "Unexpected chain position",
                )

            if evidence.chain_version != CHAIN_VERSION:
                add_issue(
                    IntegrityIssueCode.UNSUPPORTED_VERSION,
                    "Unsupported chain protocol version",
                )

            try:
                record = EventRecorder.to_record(event)
                actual_hash = hash_event(record)
            except (ValueError, TypeError, OverflowError):
                add_issue(
                    IntegrityIssueCode.INVALID_EVENT,
                    "Event cannot be serialized safely",
                )
                continue

            if actual_hash != evidence.event_hash:
                add_issue(
                    IntegrityIssueCode.EVENT_HASH_MISMATCH,
                    "Event fingerprint has changed",
                )

            if evidence.previous_hash != previous_hash:
                add_issue(
                    IntegrityIssueCode.PREVIOUS_HASH_MISMATCH,
                    "Previous chain fingerprint does not match",
                )

            if not all(
                isinstance(value, str) and is_valid_hash(value)
                for value in (
                    evidence.event_hash,
                    evidence.previous_hash,
                    evidence.chain_hash,
                )
            ):
                add_issue(
                    IntegrityIssueCode.INVALID_HASH,
                    "Malformed cryptographic fingerprint",
                )
                continue

            expected_chain_hash = compute_chain_hash(
                position,
                actual_hash,
                previous_hash,
            )

            if expected_chain_hash != evidence.chain_hash:
                add_issue(
                    IntegrityIssueCode.CHAIN_HASH_MISMATCH,
                    "Chain fingerprint does not match",
                )

            previous_hash = expected_chain_hash
            event_hashes.append(actual_hash)

        serious_issues = [
            issue
            for issue in issues
            if issue.code != IntegrityIssueCode.MISSING_INTEGRITY
        ]

        if serious_issues:
            status = IntegrityStatus.INCONSISTENT
        elif not rows:
            status = IntegrityStatus.NOT_FOUND
        elif protected == 0:
            status = IntegrityStatus.UNPROTECTED
        elif unprotected:
            status = IntegrityStatus.PARTIAL
        else:
            status = IntegrityStatus.CONSISTENT

        chain_head = None
        merkle_root = None

        if protected and not serious_issues:
            chain_head = previous_hash
            merkle_root = MerkleTree(event_hashes).root

        return ExecutionIntegrityReport(
            execution_id=execution_id,
            status=status,
            total_events=total,
            protected_events=protected,
            unprotected_events=unprotected,
            chain_head=chain_head,
            merkle_root=merkle_root,
            chain_version=CHAIN_VERSION if protected else None,
            issues=issues,
        )
