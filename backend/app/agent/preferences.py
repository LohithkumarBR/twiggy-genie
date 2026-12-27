from pydantic import BaseModel, Field

from typing import Literal

from backend.app.services.guardrail_service import (
    normalize_allergens
)


Diet = Literal[
    "veg",
    "jain",
    "eggetarian",
    "nonveg"
]


class ConversationPreferences(BaseModel):

    diet: Diet | None = None

    allergens: list[str] = Field(
        default_factory=list
    )

    budget: int | None = Field(
        default=None,
        gt=0
    )

    max_spice_level: int | None = Field(
        default=None,
        ge=0,
        le=5
    )


class EffectivePreferences(BaseModel):

    diet: Diet

    allergens: list[str]

    budget: int = Field(gt=0)

    max_spice_level: int = Field(
        default=5,
        ge=0,
        le=5
    )


DIET_PRIORITY = {
    "nonveg": 0,
    "eggetarian": 1,
    "veg": 2,
    "jain": 3
}


def merge_preferences(
    saved_profile: dict,
    conversation_preferences: ConversationPreferences
) -> EffectivePreferences:

    saved_diet = saved_profile["diet"]

    requested_diet = (
        conversation_preferences.diet
        or saved_diet
    )

    # Select the stricter dietary restriction

    effective_diet = max(
        [saved_diet, requested_diet],
        key=lambda diet: DIET_PRIORITY[diet]
    )

    # Combine saved and conversational allergens

    saved_allergens = normalize_allergens(
        saved_profile.get("allergens", [])
    )

    new_allergens = normalize_allergens(
        conversation_preferences.allergens
    )

    effective_allergens = sorted(
        set(saved_allergens) |
        set(new_allergens)
    )

    # Never exceed the saved budget

    saved_budget = saved_profile["budget"]

    requested_budget = (
        conversation_preferences.budget
    )

    if requested_budget is None:

        effective_budget = saved_budget

    else:

        effective_budget = min(
            saved_budget,
            requested_budget
        )

    # Apply spice restriction

    max_spice_level = (
        conversation_preferences.max_spice_level
    )

    if max_spice_level is None:
        max_spice_level = 5

    return EffectivePreferences(
        diet=effective_diet,
        allergens=effective_allergens,
        budget=effective_budget,
        max_spice_level=max_spice_level
    )