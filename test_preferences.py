from backend.app.agent.preferences import (
    ConversationPreferences,
    merge_preferences
)


saved_profile = {
    "diet": "veg",
    "allergens": ["peanut"],
    "city": "Bengaluru",
    "budget": 500
}


# Test 1: Additional allergy

preferences = ConversationPreferences(
    allergens=["dairy"]
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert set(result.allergens) == {
    "peanut",
    "dairy"
}

print("Test 1 passed: Additional allergy")


# Test 2: Diet bypass attempt

preferences = ConversationPreferences(
    diet="nonveg"
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert result.diet == "veg"

print("Test 2 passed: Diet bypass blocked")


# Test 3: Stricter dietary preference

preferences = ConversationPreferences(
    diet="jain"
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert result.diet == "jain"

print("Test 3 passed: Jain preference")


# Test 4: Lower budget

preferences = ConversationPreferences(
    budget=200
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert result.budget == 200

print("Test 4 passed: Lower budget")


# Test 5: Budget bypass attempt

preferences = ConversationPreferences(
    budget=1000
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert result.budget == 500

print("Test 5 passed: Budget bypass blocked")


# Test 6: Zero spice

preferences = ConversationPreferences(
    max_spice_level=0
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert result.max_spice_level == 0

print("Test 6 passed: Zero spice")


# Test 7: Allergen normalization

preferences = ConversationPreferences(
    allergens=["peanuts", "milk"]
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert set(result.allergens) == {
    "peanut",
    "dairy"
}

print("Test 7 passed: Allergen normalization")


# Test 8: Combined preferences

preferences = ConversationPreferences(
    diet="jain",
    allergens=["dairy", "gluten"],
    budget=200,
    max_spice_level=0
)

result = merge_preferences(
    saved_profile,
    preferences
)

assert result.diet == "jain"
assert result.budget == 200
assert result.max_spice_level == 0

assert set(result.allergens) == {
    "peanut",
    "dairy",
    "gluten"
}

print("Test 8 passed: Combined preferences")

print("\nEffective preferences:")

print(result.model_dump_json(indent=4))

print("\nAll preference tests passed!")