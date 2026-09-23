"""Persistence for the Phase 8 LLM layer.

Consolidated SQLAlchemy repositories for the LLM configuration, policy, prompt,
trace, usage, safety, pricing and budget models. Each model maps 1:1 to its
table; no API key is ever persisted here.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agent_model_policy import AgentModelPolicy
from app.models.llm_budget_policy import LLMBudgetPolicy
from app.models.llm_model_configuration import LLMModelConfiguration
from app.models.llm_pricing_configuration import LLMPricingConfiguration
from app.models.llm_provider_configuration import LLMProviderConfiguration
from app.models.llm_safety_event import LLMSafetyEvent
from app.models.llm_trace import LLMTrace
from app.models.llm_usage_record import LLMUsageRecord
from app.models.prompt_template import PromptTemplate


class LLMProviderConfigurationRepository:
    def list(self, db: Session) -> list[LLMProviderConfiguration]:
        return list(db.scalars(
            select(LLMProviderConfiguration)
            .where(LLMProviderConfiguration.deleted_at.is_(None))
            .order_by(LLMProviderConfiguration.priority.desc())
        ))

    def get_by_code(self, db: Session, provider_code: str) -> LLMProviderConfiguration | None:
        return db.scalar(
            select(LLMProviderConfiguration).where(
                LLMProviderConfiguration.provider_code == provider_code,
                LLMProviderConfiguration.deleted_at.is_(None),
            )
        )

    def upsert(self, db: Session, provider_code: str, **fields) -> LLMProviderConfiguration:
        row = self.get_by_code(db, provider_code)
        if row is None:
            row = LLMProviderConfiguration(provider_code=provider_code, **fields)
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row

    def update(self, db: Session, row: LLMProviderConfiguration) -> LLMProviderConfiguration:
        db.flush()
        return row


class LLMModelConfigurationRepository:
    def list(self, db: Session) -> list[LLMModelConfiguration]:
        return list(db.scalars(
            select(LLMModelConfiguration)
            .where(LLMModelConfiguration.deleted_at.is_(None))
            .order_by(LLMModelConfiguration.provider_code, LLMModelConfiguration.model_id)
        ))

    def list_by_provider(self, db: Session, provider_code: str) -> list[LLMModelConfiguration]:
        return list(db.scalars(
            select(LLMModelConfiguration).where(
                LLMModelConfiguration.provider_code == provider_code,
                LLMModelConfiguration.deleted_at.is_(None),
            )
        ))

    def get(self, db: Session, model_id_pk: int) -> LLMModelConfiguration | None:
        return db.scalar(
            select(LLMModelConfiguration).where(
                LLMModelConfiguration.id == model_id_pk,
                LLMModelConfiguration.deleted_at.is_(None),
            )
        )

    def get_by_provider_model(
        self, db: Session, provider_code: str, model_id: str
    ) -> LLMModelConfiguration | None:
        return db.scalar(
            select(LLMModelConfiguration).where(
                LLMModelConfiguration.provider_code == provider_code,
                LLMModelConfiguration.model_id == model_id,
                LLMModelConfiguration.deleted_at.is_(None),
            )
        )

    def upsert(
        self, db: Session, provider_code: str, model_id: str, **fields
    ) -> LLMModelConfiguration:
        row = self.get_by_provider_model(db, provider_code, model_id)
        if row is None:
            row = LLMModelConfiguration(
                provider_code=provider_code, model_id=model_id, **fields
            )
            db.add(row)
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        db.flush()
        return row

    def update(self, db: Session, row: LLMModelConfiguration) -> LLMModelConfiguration:
        db.flush()
        return row


class AgentModelPolicyRepository:
    def list(self, db: Session) -> list[AgentModelPolicy]:
        return list(db.scalars(
            select(AgentModelPolicy)
            .where(AgentModelPolicy.deleted_at.is_(None))
            .order_by(AgentModelPolicy.agent_id, AgentModelPolicy.task_type)
        ))

    def get(self, db: Session, policy_id: int) -> AgentModelPolicy | None:
        return db.scalar(
            select(AgentModelPolicy).where(
                AgentModelPolicy.id == policy_id,
                AgentModelPolicy.deleted_at.is_(None),
            )
        )

    def get_by_agent_task(
        self, db: Session, agent_id: int, task_type: str
    ) -> AgentModelPolicy | None:
        return db.scalar(
            select(AgentModelPolicy).where(
                AgentModelPolicy.agent_id == agent_id,
                AgentModelPolicy.task_type == task_type,
                AgentModelPolicy.deleted_at.is_(None),
            )
        )

    def create(self, db: Session, policy: AgentModelPolicy) -> AgentModelPolicy:
        db.add(policy)
        db.flush()
        return policy

    def update(self, db: Session, policy: AgentModelPolicy) -> AgentModelPolicy:
        db.flush()
        return policy


class PromptTemplateRepository:
    def list(self, db: Session) -> list[PromptTemplate]:
        return list(db.scalars(
            select(PromptTemplate)
            .where(PromptTemplate.deleted_at.is_(None))
            .order_by(PromptTemplate.template_code, PromptTemplate.template_version.desc())
        ))

    def get(self, db: Session, template_id: int) -> PromptTemplate | None:
        return db.scalar(
            select(PromptTemplate).where(
                PromptTemplate.id == template_id,
                PromptTemplate.deleted_at.is_(None),
            )
        )

    def get_approved_by_task(
        self, db: Session, task_type: str, *, language: str | None = None
    ) -> PromptTemplate | None:
        stmt = (
            select(PromptTemplate)
            .where(
                PromptTemplate.task_type == task_type,
                PromptTemplate.status == "APPROVED",
                PromptTemplate.deleted_at.is_(None),
            )
            .order_by(PromptTemplate.effective_at.desc().nullslast(),
                      PromptTemplate.template_version.desc())
            .limit(1)
        )
        return db.scalar(stmt)

    def create(self, db: Session, template: PromptTemplate) -> PromptTemplate:
        db.add(template)
        db.flush()
        return template

    def update(self, db: Session, template: PromptTemplate) -> PromptTemplate:
        db.flush()
        return template


class LLMTraceRepository:
    def create(self, db: Session, trace: LLMTrace) -> LLMTrace:
        db.add(trace)
        db.flush()
        return trace

    def get(self, db: Session, trace_id: int) -> LLMTrace | None:
        return db.scalar(
            select(LLMTrace).where(
                LLMTrace.id == trace_id,
                LLMTrace.deleted_at.is_(None),
            )
        )

    def get_by_trace_id(self, db: Session, trace_id: str) -> LLMTrace | None:
        return db.scalar(
            select(LLMTrace).where(LLMTrace.trace_id == trace_id).order_by(LLMTrace.id.desc())
        )

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[LLMTrace]:
        return list(db.scalars(
            select(LLMTrace)
            .where(LLMTrace.deleted_at.is_(None))
            .order_by(LLMTrace.id.desc())
            .offset(skip)
            .limit(limit)
        ))

    def update(self, db: Session, trace: LLMTrace) -> LLMTrace:
        db.flush()
        return trace


class LLMUsageRepository:
    def create(self, db: Session, usage: LLMUsageRecord) -> LLMUsageRecord:
        db.add(usage)
        db.flush()
        return usage

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[LLMUsageRecord]:
        return list(db.scalars(
            select(LLMUsageRecord)
            .where(LLMUsageRecord.deleted_at.is_(None))
            .order_by(LLMUsageRecord.id.desc())
            .offset(skip)
            .limit(limit)
        ))

    def aggregate(self, db: Session) -> dict:
        row = db.execute(
            select(
                func.count(LLMUsageRecord.id),
                func.coalesce(func.sum(LLMUsageRecord.input_tokens), 0),
                func.coalesce(func.sum(LLMUsageRecord.output_tokens), 0),
                func.coalesce(func.sum(LLMUsageRecord.estimated_cost), 0),
            ).where(LLMUsageRecord.deleted_at.is_(None))
        ).one()
        return {
            "requests": row[0],
            "input_tokens": row[1],
            "output_tokens": row[2],
            "estimated_cost": row[3],
        }


class LLMSafetyEventRepository:
    def create(self, db: Session, event: LLMSafetyEvent) -> LLMSafetyEvent:
        db.add(event)
        db.flush()
        return event

    def list(self, db: Session, *, skip: int = 0, limit: int = 50) -> list[LLMSafetyEvent]:
        return list(db.scalars(
            select(LLMSafetyEvent)
            .where(LLMSafetyEvent.deleted_at.is_(None))
            .order_by(LLMSafetyEvent.id.desc())
            .offset(skip)
            .limit(limit)
        ))


class LLMPricingRepository:
    def list(self, db: Session) -> list[LLMPricingConfiguration]:
        return list(db.scalars(
            select(LLMPricingConfiguration)
            .where(LLMPricingConfiguration.deleted_at.is_(None))
            .order_by(LLMPricingConfiguration.provider, LLMPricingConfiguration.model_id,
                      LLMPricingConfiguration.effective_from.desc())
        ))

    def get_active(
        self, db: Session, provider: str, model_id: str
    ) -> LLMPricingConfiguration | None:
        now = datetime.now(timezone.utc)
        return db.scalar(
            select(LLMPricingConfiguration)
            .where(
                LLMPricingConfiguration.provider == provider,
                LLMPricingConfiguration.model_id == model_id,
                LLMPricingConfiguration.effective_from <= now,
                (LLMPricingConfiguration.effective_to.is_(None))
                | (LLMPricingConfiguration.effective_to > now),
                LLMPricingConfiguration.deleted_at.is_(None),
            )
            .order_by(LLMPricingConfiguration.effective_from.desc())
            .limit(1)
        )

    def create(self, db: Session, pricing: LLMPricingConfiguration) -> LLMPricingConfiguration:
        db.add(pricing)
        db.flush()
        return pricing


class LLMBudgetRepository:
    def list(self, db: Session) -> list[LLMBudgetPolicy]:
        return list(db.scalars(
            select(LLMBudgetPolicy)
            .where(LLMBudgetPolicy.deleted_at.is_(None))
            .order_by(LLMBudgetPolicy.scope, LLMBudgetPolicy.provider)
        ))

    def list_approved(self, db: Session) -> list[LLMBudgetPolicy]:
        return list(db.scalars(
            select(LLMBudgetPolicy).where(
                LLMBudgetPolicy.status == "APPROVED",
                LLMBudgetPolicy.deleted_at.is_(None),
            )
        ))

    def create(self, db: Session, policy: LLMBudgetPolicy) -> LLMBudgetPolicy:
        db.add(policy)
        db.flush()
        return policy
