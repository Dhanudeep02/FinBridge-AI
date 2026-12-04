"""Configuration for the FinBridge AI synthetic transaction generator."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class GeneratorConfig:
    """Runtime settings controlling synthetic event rate, scope, and termination."""

    user_id: UUID
    organization_id: UUID | None = None
    api_base_url: str = "http://127.0.0.1:8081/api/v1"
    interval_seconds: float = 2.0
    max_events: int | None = None
    include_income: bool = True
    include_expenses: bool = True
    include_business: bool = True
    seed: int | None = None

