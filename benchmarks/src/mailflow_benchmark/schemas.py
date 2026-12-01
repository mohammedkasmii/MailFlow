from __future__ import annotations

from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, create_model, model_validator
from .catalog import Catalog


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str = Field(pattern="^(subject|body|quoted_history|attachment_name|sender)$")
    text: str = Field(min_length=1, max_length=300)


class Reference(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: str = Field(pattern="^(claim_reference|registration|judicial_reference|broker_reference|other)$")
    value: str = Field(min_length=1, max_length=100)
    source: str = Field(pattern="^(subject|body|quoted_history|attachment_name)$")


def make_classification_model(catalog: Catalog) -> type[BaseModel]:
    categories = Enum("CategoryID", {x: x for x in catalog.category_ids}, type=str)
    intents = Enum("IntentID", {x: x for x in catalog.intent_ids}, type=str)
    flags = Enum("FlagID", {x: x for x in catalog.flag_ids}, type=str)
    priorities = Enum("PriorityID", {x: x for x in catalog.priority_ids}, type=str)

    class Checks(BaseModel):
        model_config = ConfigDict(extra="forbid")

        @model_validator(mode="after")
        def consistent(self) -> Any:
            if self.primary_category_id not in self.category_ids:
                raise ValueError("primary category must appear in category_ids")
            if len(set(self.category_ids)) != len(self.category_ids):
                raise ValueError("duplicate category")
            return self

    return create_model(
        "Classification", __base__=Checks,
        primary_category_id=(categories, ...),
        category_ids=(list[categories], Field(min_length=1)),
        intent_ids=(list[intents], ...),
        priority=(priorities, ...),
        business_action_required=(bool | None, ...),
        requires_review=(bool, ...),
        flags=(list[flags], ...),
        reason_fr=(str, Field(min_length=3, max_length=400)),
        evidence=(list[Evidence], Field(min_length=1)),
        extracted_references=(list[Reference], ...),
    )


def validate_grounding(prediction: BaseModel, email: dict[str, Any]) -> list[str]:
    errors = []
    for item in prediction.evidence:
        source = email.get(item.source, "")
        if item.text.casefold() not in source.casefold():
            errors.append(f"unsupported evidence in {item.source}: {item.text}")
    for ref in prediction.extracted_references:
        source = email.get(ref.source, "")
        if ref.value.casefold() not in source.casefold():
            errors.append(f"unsupported reference in {ref.source}: {ref.value}")
    return errors
