from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import ExecutionEvent
from app.models.identity import ExecutionOwnership
from app.schemas.queries import (
    ExecutionPage,
    ExecutionSummary,
    TimelinePage,
)
from app.services.recorder import EventRecorder


class Investigator:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def timeline(
        self,
        execution_id: UUID,
        limit: int = 100,
        after_sequence: int = 0,
    ) -> TimelinePage:
        statement = (
            select(ExecutionEvent)
            .where(
                ExecutionEvent.execution_id == str(execution_id),
                ExecutionEvent.sequence > after_sequence,
            )
            .order_by(ExecutionEvent.sequence.asc())
            .limit(limit + 1)
        )

        result = await self.session.execute(statement)
        rows = list(result.scalars().all())

        has_more = len(rows) > limit
        rows = rows[:limit]

        return TimelinePage(
            execution_id=execution_id,
            events=[
                EventRecorder.to_record(row)
                for row in rows
            ],
            count=len(rows),
            has_more=has_more,
            next_cursor=(
                rows[-1].sequence
                if has_more and rows
                else None
            ),
        )

    async def list_executions(
        self,
        limit: int = 20,
        before_sequence: int | None = None,
        workspace_id: str | None = None,
    ) -> ExecutionPage:
        first_sequence = func.min(
            ExecutionEvent.sequence
        )

        statement = (
            select(
                ExecutionEvent.execution_id,
                first_sequence.label("first_sequence"),
                func.count().label("event_count"),
                func.sum(
                    case(
                        (ExecutionEvent.status == "blocked", 1),
                        else_=0,
                    )
                ).label("blocked_count"),
                func.sum(
                    case(
                        (ExecutionEvent.status == "failed", 1),
                        else_=0,
                    )
                ).label("failed_count"),
                func.min(
                    ExecutionEvent.recorded_at
                ).label("first_recorded_at"),
                func.max(
                    ExecutionEvent.recorded_at
                ).label("last_recorded_at"),
            )
            .group_by(ExecutionEvent.execution_id)
            .order_by(first_sequence.desc())
            .limit(limit + 1)
        )

        owner = select(ExecutionOwnership.execution_id).where(
            ExecutionOwnership.execution_id == ExecutionEvent.execution_id
        )
        if workspace_id is None:
            statement = statement.where(~owner.exists())
        else:
            statement = statement.where(
                owner.where(ExecutionOwnership.workspace_id == workspace_id).exists()
            )

        if before_sequence is not None:
            statement = statement.having(
                first_sequence < before_sequence
            )

        result = await self.session.execute(statement)
        rows = list(result.all())

        has_more = len(rows) > limit
        rows = rows[:limit]

        summaries = []

        if rows:
            execution_ids = [
                row.execution_id for row in rows
            ]

            agent_statement = (
                select(
                    ExecutionEvent.execution_id,
                    ExecutionEvent.agent_id,
                )
                .where(
                    ExecutionEvent.execution_id.in_(
                        execution_ids
                    )
                )
                .distinct()
            )

            agent_result = await self.session.execute(
                agent_statement
            )

            agent_map: dict[str, list[str]] = {}

            for execution_id, agent_id in agent_result.all():
                agent_map.setdefault(
                    execution_id, []
                ).append(agent_id)

            for row in rows:
                summaries.append(
                    ExecutionSummary(
                        execution_id=row.execution_id,
                        agent_ids=sorted(
                            agent_map.get(row.execution_id, [])
                        ),
                        event_count=row.event_count,
                        blocked_count=row.blocked_count,
                        failed_count=row.failed_count,
                        first_recorded_at=row.first_recorded_at,
                        last_recorded_at=row.last_recorded_at,
                    )
                )

        return ExecutionPage(
            executions=summaries,
            count=len(summaries),
            has_more=has_more,
            next_cursor=(
                rows[-1].first_sequence
                if has_more and rows
                else None
            ),
        )
