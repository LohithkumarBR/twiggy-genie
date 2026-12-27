import json

from langchain_core.messages import ToolMessage

from backend.app.database.connection import SessionLocal

from backend.app.models import Dish, CartItem

from backend.app.agent.state import GenieState

from backend.app.agent.preferences import (
    EffectivePreferences
)

from backend.app.agent.confirmation import (
    parse_tool_result
)

from backend.app.services.guardrail_service import (
    normalize_allergens
)

def validate_dish_preferences(
    dish,
    preferences: EffectivePreferences
):

    # Diet validation

    if preferences.diet == "veg":

        if dish.veg_type != "veg":
            raise ValueError(
                "Only vegetarian dishes are allowed"
            )

    elif preferences.diet == "jain":

        if (
            dish.veg_type != "veg"
            or not dish.jain_friendly
        ):
            raise ValueError(
                "Dish is not Jain-friendly"
            )

    elif preferences.diet == "eggetarian":

        if dish.veg_type not in {"veg", "egg"}:
            raise ValueError(
                "Non-vegetarian dishes are not allowed"
            )

    # Allergen validation

    blocked_allergens = set(
        normalize_allergens(
            preferences.allergens
        )
    )

    dish_allergens = set(
        normalize_allergens(
            dish.allergens or []
        )
    )

    conflicts = (
        blocked_allergens & dish_allergens
    )

    if conflicts:

        raise ValueError(
            "Dish contains restricted allergens: "
            + ", ".join(sorted(conflicts))
        )

    # Spice validation

    if dish.spice_level > preferences.max_spice_level:

        raise ValueError(
            f"Dish spice level {dish.spice_level} "
            f"exceeds the allowed level "
            f"{preferences.max_spice_level}"
        )

    # Restaurant availability

    if not dish.restaurant.is_open:

        raise ValueError(
            "Restaurant is currently closed"
        )

def validate_cart_preferences(
    user_id: str,
    preferences: EffectivePreferences,
    dish_id: str | None = None,
    quantity: int | None = None,
    operation: str | None = None
):

    with SessionLocal() as db:

        cart_items = (
            db.query(CartItem)
            .filter(CartItem.user_id == user_id)
            .all()
        )

        quantities = {
            item.dish_id: item.quantity
            for item in cart_items
        }

        if operation == "add_to_cart":

            if type(quantity) is not int or quantity <= 0:
                raise ValueError("Invalid quantity")

            quantities[dish_id] = (
                quantities.get(dish_id, 0)
                + quantity
            )

        elif operation == "update_cart":

            if type(quantity) is not int or quantity <= 0:
                raise ValueError("Invalid quantity")

            if dish_id not in quantities:
                raise ValueError("Dish is not in cart")

            quantities[dish_id] = quantity

        total_amount = 0

        for current_dish_id, current_quantity in (
            quantities.items()
        ):

            dish = db.get(
                Dish,
                current_dish_id
            )

            if dish is None:

                raise ValueError(
                    f"Dish {current_dish_id} not found"
                )

            validate_dish_preferences(
                dish,
                preferences
            )

            total_amount += (
                dish.price * current_quantity
            )

        if total_amount > preferences.budget:

            raise ValueError(
                f"Cart total Rs.{total_amount} exceeds "
                f"your effective budget "
                f"Rs.{preferences.budget}"
            )

        return total_amount

def apply_menu_restrictions(
    arguments: dict,
    preferences: EffectivePreferences
):

    arguments = arguments.copy()

    requested_price = arguments.get("max_price")

    arguments["max_price"] = min(
        requested_price
        if requested_price is not None
        else preferences.budget,
        preferences.budget
    )

    requested_spice = arguments.get(
        "max_spice_level"
    )

    arguments["max_spice_level"] = min(
        requested_spice
        if requested_spice is not None
        else 5,
        preferences.max_spice_level
    )

    requested_allergens = (
        arguments.get("exclude_allergens") or []
    )

    arguments["exclude_allergens"] = sorted(
        set(normalize_allergens(requested_allergens))
        |
        set(preferences.allergens)
    )

    if preferences.diet in {"veg", "jain"}:

        arguments["veg_type"] = "veg"

    if preferences.diet == "jain":

        arguments["jain_friendly"] = True

    if (
        preferences.diet == "eggetarian"
        and arguments.get("veg_type") == "nonveg"
    ):

        raise ValueError(
            "Non-vegetarian dishes are not allowed"
        )

    return arguments

def filter_menu_results(
    result,
    preferences: EffectivePreferences
):

    data = parse_tool_result(result)

    dishes = data.get("dishes", [])

    allowed_dishes = []

    blocked = set(preferences.allergens)

    for dish in dishes:

        veg_type = dish["veg_type"]

        if (
            preferences.diet == "veg"
            and veg_type != "veg"
        ):
            continue

        if preferences.diet == "jain":

            if (
                veg_type != "veg"
                or not dish["jain_friendly"]
            ):
                continue

        if (
            preferences.diet == "eggetarian"
            and veg_type not in {"veg", "egg"}
        ):
            continue

        allergens = set(
            normalize_allergens(
                dish.get("allergens", [])
            )
        )

        if blocked & allergens:
            continue

        if (
            dish["spice_level"]
            > preferences.max_spice_level
        ):
            continue

        if dish["price"] > preferences.budget:
            continue

        allowed_dishes.append(dish)

    data["dishes"] = allowed_dishes

    data["count"] = len(allowed_dishes)

    return data

MAX_TOOL_ROUNDS = 6

MAX_TOOL_CALLS_PER_ROUND = 5

CACHEABLE_TOOLS = {
    "search_restaurants",
    "get_menu"
}

def create_guarded_tool_node(tools):

    tools_by_name = {
        tool.name: tool
        for tool in tools
    }

    async def guarded_tool_node(state: GenieState):

        last_message = state["messages"][-1]

        preferences = EffectivePreferences(
            **state["effective_preferences"]
        )

        user_id = state["saved_profile"]["user_id"]

        tool_rounds = state.get("tool_rounds", 0) + 1

        cache = dict(
            state.get("tool_call_cache", {})
        )

        tool_messages = []

        new_executions = 0

        for index, call in enumerate(
            last_message.tool_calls
        ):

            tool_name = call["name"]

            arguments = call["args"].copy()

            try:

                if index >= MAX_TOOL_CALLS_PER_ROUND:

                    raise ValueError(
                        "Maximum tool calls per round reached."
                    )

                if tool_name not in tools_by_name:

                    raise ValueError(
                        "Tool is not allowed"
                    )

                # Apply restrictions before checking duplicates

                if tool_name == "get_menu":

                    arguments = apply_menu_restrictions(
                        arguments,
                        preferences
                    )

                cache_key = json.dumps(
                    {
                        "tool": tool_name,
                        "arguments": arguments
                    },
                    sort_keys=True
                )

                # Reuse identical read-only results

                if (
                    tool_name in CACHEABLE_TOOLS
                    and cache_key in cache
                ):

                    print(
                        f"\n[Duplicate Tool Skipped] "
                        f"{tool_name}"
                    )

                    tool_messages.append(
                        ToolMessage(
                            content=cache[cache_key],
                            name=tool_name,
                            tool_call_id=call["id"]
                        )
                    )

                    continue

                # Validate projected cart

                if tool_name in {
                    "add_to_cart",
                    "update_cart"
                }:

                    validate_cart_preferences(
                        user_id=user_id,
                        preferences=preferences,
                        dish_id=arguments["dish_id"],
                        quantity=arguments.get(
                            "quantity", 1
                        ),
                        operation=tool_name
                    )

                # Validate cart before preview

                if tool_name == "preview_order":

                    validate_cart_preferences(
                        user_id=user_id,
                        preferences=preferences
                    )

                print(
                    f"\n[Executing Tool] {tool_name}"
                )

                new_executions += 1

                result = await tools_by_name[
                    tool_name
                ].ainvoke(arguments)

                if tool_name == "get_menu":

                    result = filter_menu_results(
                        result,
                        preferences
                    )

                # Include authoritative budget information

                if tool_name == "view_cart":

                    result = parse_tool_result(result)

                    result["effective_budget"] = (
                        preferences.budget
                    )

                    result["remaining_budget"] = (
                        preferences.budget
                        - result["total_amount"]
                    )

                if isinstance(result, dict):

                    result = json.dumps(result)

                elif not isinstance(
                    result, (str, list)
                ):

                    result = str(result)

                # Cache only read-only search tools

                if tool_name in CACHEABLE_TOOLS:

                    cache[cache_key] = result

                tool_messages.append(
                    ToolMessage(
                        content=result,
                        name=tool_name,
                        tool_call_id=call["id"]
                    )
                )

            except Exception as exc:

                print(
                    f"[Guardrail/Tool Error] {exc}"
                )

                error_message = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "Tool execution failed"
                )

                tool_messages.append(
                    ToolMessage(
                        content=json.dumps({
                            "success": False,
                            "error": error_message
                        }),
                        name=tool_name,
                        tool_call_id=call["id"],
                        status="error"
                    )
                )

        force_final = (
            tool_rounds >= MAX_TOOL_ROUNDS
            or new_executions == 0
        )

        return {
            "messages": tool_messages,

            "tool_rounds": tool_rounds,

            "tool_call_cache": cache,

            "force_final_response": force_final
        }

    return guarded_tool_node