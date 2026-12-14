import streamlit as st
from google import genai
from google.genai import types

from database import (
    get_inventory_items,
    add_inventory_item,
    update_inventory_quantity,
    delete_inventory_item,
    get_grocery_items,
    add_grocery_item,
    delete_grocery_item,
    get_low_inventory_items,
)

# ── Tool functions ────────────────────────────────────────────────────────────

def tool_get_inventory(location: str = None):
    """Get inventory items, optionally filtered by location/category."""
    items = get_inventory_items()
    if location:
        items = [i for i in items if i[2].lower() == location.lower()]
    if not items:
        return "No items found."
    lines = [f"- {i[1]} ({i[2]}): {i[3]} in stock (min {i[4]}){' [track only]' if not i[5] else ''}" for i in items]
    return "\n".join(lines)


def tool_prepare_add(name: str):
    """Call this FIRST before adding any inventory item. Returns what information is still needed."""
    items = get_inventory_items()
    existing = [i for i in items if i[1].lower() == name.lower()]
    if existing:
        i = existing[0]
        return (f"'{name}' already exists: {i[2]}, qty {i[3]}, min {i[4]}, "
                f"{'grocery tracked' if i[5] else 'track only'}. "
                f"To update quantity, use update_quantity instead. "
                f"To add more stock, confirm: location, how many to add.")
    return (f"'{name}' is not in inventory yet. "
            f"To add it, you need to ask the user for: "
            f"1) location (Pantry/Freezer/Refrigerator/Household Supplies/Other), "
            f"2) current quantity, "
            f"3) minimum quantity before restock alert, "
            f"4) track only or add to grocery list when low.")


def tool_add_inventory(name: str, location: str, quantity: int, minimum_quantity: int, auto_grocery: bool = None):
    """Add a new item to inventory. Only call AFTER prepare_add and AFTER the user has answered all questions."""
    valid = ["Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]
    if location not in valid:
        return f"Invalid location '{location}'. Choose from: {', '.join(valid)}"
    # Default auto_grocery based on location if not specified
    if auto_grocery is None:
        auto_grocery = location != "Freezer"
    add_inventory_item(name, location, quantity, minimum_quantity)
    tracking = "will be added to grocery list when low" if auto_grocery else "is tracked only (won't trigger grocery list)"
    return f"Added {quantity} {name} to {location} (min {minimum_quantity}). This item {tracking}."


def tool_update_quantity(name: str, quantity: int):
    """Set the quantity of an inventory item by name."""
    items = get_inventory_items()
    matches = [i for i in items if i[1].lower() == name.lower()]
    if not matches:
        return f"Could not find '{name}' in inventory."
    for item in matches:
        update_inventory_quantity(item[0], quantity)
    return f"Updated {name} quantity to {quantity}."


def tool_remove_inventory(name: str):
    """Remove an inventory item by name."""
    items = get_inventory_items()
    matches = [i for i in items if i[1].lower() == name.lower()]
    if not matches:
        return f"Could not find '{name}' in inventory."
    for item in matches:
        delete_inventory_item(item[0])
    return f"Removed {name} from inventory."


def tool_get_low_stock():
    """Get items that are at or below their minimum quantity."""
    items = get_low_inventory_items()
    if not items:
        return "Nothing is low on stock right now."
    lines = [f"- {i[1]} ({i[4]}): {i[2]} left (min {i[3]})" for i in items]
    return "Low stock items:\n" + "\n".join(lines)


def tool_get_grocery_list():
    """Get the current grocery list."""
    items = get_grocery_items()
    unpurchased = [i for i in items if not i[5]]
    if not unpurchased:
        return "The grocery list is empty."
    lines = [f"- {i[1]} x{i[2]} ({i[3]})" for i in unpurchased]
    return "Grocery list:\n" + "\n".join(lines)


def tool_add_to_grocery(name: str, quantity: int = 1, location: str = "Other"):
    """Add an item to the grocery list."""
    valid = ["Produce", "Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]
    if location not in valid:
        location = "Other"
    add_grocery_item(name, quantity, location)
    return f"Added {name} (x{quantity}) to the grocery list under {location}."


def tool_remove_from_grocery(name: str):
    """Remove an item from the grocery list by name."""
    items = get_grocery_items()
    matches = [i for i in items if i[1].lower() == name.lower() and not i[5]]
    if not matches:
        return f"Could not find '{name}' on the grocery list."
    for item in matches:
        delete_grocery_item(item[0])
    return f"Removed {name} from the grocery list."


_TOOL_FUNCTIONS = {
    "prepare_add": tool_prepare_add,
    "get_inventory": tool_get_inventory,
    "add_inventory": tool_add_inventory,
    "update_quantity": tool_update_quantity,
    "remove_inventory": tool_remove_inventory,
    "get_low_stock": tool_get_low_stock,
    "get_grocery_list": tool_get_grocery_list,
    "add_to_grocery": tool_add_to_grocery,
    "remove_from_grocery": tool_remove_from_grocery,
}

_FUNCTION_DECLARATIONS = [
    types.FunctionDeclaration(
        name="prepare_add",
        description="ALWAYS call this first when the user wants to add an item to inventory. Returns what info is needed.",
        parameters=types.Schema(
            type="OBJECT",
            properties={"name": types.Schema(type="STRING", description="Item name.")},
            required=["name"]
        )
    ),
    types.FunctionDeclaration(
        name="get_inventory",
        description="Get a list of inventory items. Can filter by location.",
        parameters=types.Schema(
            type="OBJECT",
            properties={"location": types.Schema(type="STRING", description="Optional: Pantry, Freezer, Refrigerator, Household Supplies, or Other.")}
        )
    ),
    types.FunctionDeclaration(
        name="add_inventory",
        description="Add a new item to inventory. Only call this once you have confirmed all required details with the user.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "name": types.Schema(type="STRING", description="Item name."),
                "location": types.Schema(type="STRING", description="Pantry, Freezer, Refrigerator, Household Supplies, or Other."),
                "quantity": types.Schema(type="INTEGER", description="How many currently in stock."),
                "minimum_quantity": types.Schema(type="INTEGER", description="Minimum stock level before flagging as low."),
                "auto_grocery": types.Schema(type="BOOLEAN", description="True = add to grocery list when low. False = track only. Defaults based on location."),
            },
            required=["name", "location", "quantity", "minimum_quantity"]
        )
    ),
    types.FunctionDeclaration(
        name="update_quantity",
        description="Set the quantity of an existing inventory item.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "name": types.Schema(type="STRING", description="Item name."),
                "quantity": types.Schema(type="INTEGER", description="New quantity."),
            },
            required=["name", "quantity"]
        )
    ),
    types.FunctionDeclaration(
        name="remove_inventory",
        description="Remove an item from inventory entirely.",
        parameters=types.Schema(
            type="OBJECT",
            properties={"name": types.Schema(type="STRING", description="Item name.")},
            required=["name"]
        )
    ),
    types.FunctionDeclaration(
        name="get_low_stock",
        description="Get items that are at or below their minimum quantity.",
        parameters=types.Schema(type="OBJECT", properties={})
    ),
    types.FunctionDeclaration(
        name="get_grocery_list",
        description="Get the current grocery list.",
        parameters=types.Schema(type="OBJECT", properties={})
    ),
    types.FunctionDeclaration(
        name="add_to_grocery",
        description="Add an item to the grocery list.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "name": types.Schema(type="STRING", description="Item name."),
                "quantity": types.Schema(type="INTEGER", description="How many. Defaults to 1."),
                "location": types.Schema(type="STRING", description="Produce, Pantry, Freezer, Refrigerator, Household Supplies, or Other."),
            },
            required=["name"]
        )
    ),
    types.FunctionDeclaration(
        name="remove_from_grocery",
        description="Remove an item from the grocery list.",
        parameters=types.Schema(
            type="OBJECT",
            properties={"name": types.Schema(type="STRING", description="Item name.")},
            required=["name"]
        )
    ),
]

_SYSTEM_PROMPT = """You are a helpful home assistant managing a household inventory and grocery list.

ADDING INVENTORY — follow this exact sequence every time:
Step 1: Call prepare_add(name) — always, no exceptions.
Step 2: Read what prepare_add returns and ask the user for EVERY missing piece of information in ONE message.
Step 3: Wait for the user to answer ALL questions.
Step 4: Only then call add_inventory with the confirmed values.

Never skip Step 2. Never assume a location, quantity, or minimum. Never call add_inventory before the user has answered your questions.

For everything else (checking stock, updating quantities, grocery list), act immediately.
"""


def _run_agent(user_message: str, history: list) -> str:
    client = genai.Client(
        api_key=st.secrets["gemini_api_key"],
        http_options={"api_version": "v1beta"},
    )
    tool = types.Tool(function_declarations=_FUNCTION_DECLARATIONS)
    config = types.GenerateContentConfig(
        tools=[tool],
        system_instruction=_SYSTEM_PROMPT,
    )

    # Build contents from history + new message
    contents = []
    for msg in history:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))
    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

    # Agentic loop — keep going until no more function calls
    for _ in range(5):
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents,
            config=config,
        )

        candidate = response.candidates[0]
        contents.append(candidate.content)

        # Check for function calls
        fn_calls = [p for p in candidate.content.parts if p.function_call and p.function_call.name]
        if not fn_calls:
            break

        # Execute all function calls and collect responses
        fn_responses = []
        for part in fn_calls:
            fc = part.function_call
            fn = _TOOL_FUNCTIONS.get(fc.name)
            result = fn(**dict(fc.args)) if fn else f"Unknown tool: {fc.name}"
            fn_responses.append(types.Part(
                function_response=types.FunctionResponse(
                    name=fc.name,
                    response={"result": result}
                )
            ))
        contents.append(types.Content(role="user", parts=fn_responses))

    # Extract final text response
    for part in response.candidates[0].content.parts:
        if hasattr(part, "text") and part.text:
            return part.text

    return "Done."


def show_agent():
    st.title(":material/smart_toy: Assistant")

    if "agent_messages" not in st.session_state:
        st.session_state.agent_messages = []

    for msg in st.session_state.agent_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if not st.session_state.agent_messages:
        st.caption("Try asking:")
        cols = st.columns(2)
        suggestions = [
            "What's low on stock?",
            "Show me the grocery list",
            "What's in the freezer?",
            "Add milk to the grocery list",
        ]
        for i, s in enumerate(suggestions):
            with cols[i % 2]:
                if st.button(s, key=f"suggest_{i}", use_container_width=True):
                    st.session_state._agent_prefill = s
                    st.rerun()

    prefill = st.session_state.pop("_agent_prefill", None)
    user_input = st.chat_input("Ask me anything about your home...") or prefill

    if user_input:
        st.session_state.agent_messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    reply = _run_agent(user_input, st.session_state.agent_messages[:-1])
                except Exception as e:
                    reply = f"Sorry, I hit an error: {e}"
            st.markdown(reply)

        st.session_state.agent_messages.append({"role": "assistant", "content": reply})
        st.rerun()

    if st.session_state.agent_messages:
        if st.button(":material/delete_sweep: Clear conversation", type="tertiary"):
            st.session_state.agent_messages = []
            st.rerun()
