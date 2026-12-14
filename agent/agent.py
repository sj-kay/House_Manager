import streamlit as st
import google.generativeai as genai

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

# ── Tool definitions ──────────────────────────────────────────────────────────

def tool_get_inventory(location: str = None):
    """Get inventory items, optionally filtered by location/category."""
    items = get_inventory_items()
    if location:
        items = [i for i in items if i[2].lower() == location.lower()]
    if not items:
        return "No items found."
    lines = [f"- {i[1]} ({i[2]}): {i[3]} in stock (min {i[4]})" for i in items]
    return "\n".join(lines)


def tool_add_inventory(name: str, location: str, quantity: int, minimum_quantity: int = 1):
    """Add a new item to inventory or increase quantity if it already exists."""
    valid = ["Pantry", "Freezer", "Refrigerator", "Household Supplies", "Other"]
    if location not in valid:
        return f"Invalid location '{location}'. Choose from: {', '.join(valid)}"
    add_inventory_item(name, location, quantity, minimum_quantity)
    return f"Added {quantity} {name} to {location}."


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


# ── Tool registry for Gemini ──────────────────────────────────────────────────

_TOOLS = [
    {
        "name": "get_inventory",
        "description": "Get a list of inventory items. Can filter by location (Pantry, Freezer, Refrigerator, Household Supplies, Other).",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "Optional category to filter by."}
            }
        }
    },
    {
        "name": "add_inventory",
        "description": "Add a new item to inventory or increase its quantity.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Item name."},
                "location": {"type": "string", "description": "Category: Pantry, Freezer, Refrigerator, Household Supplies, or Other."},
                "quantity": {"type": "integer", "description": "How many to add."},
                "minimum_quantity": {"type": "integer", "description": "Minimum stock level before flagging as low. Defaults to 1."}
            },
            "required": ["name", "location", "quantity"]
        }
    },
    {
        "name": "update_quantity",
        "description": "Set the quantity of an existing inventory item.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Item name."},
                "quantity": {"type": "integer", "description": "New quantity."}
            },
            "required": ["name", "quantity"]
        }
    },
    {
        "name": "remove_inventory",
        "description": "Remove an item from inventory entirely.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Item name to remove."}
            },
            "required": ["name"]
        }
    },
    {
        "name": "get_low_stock",
        "description": "Get a list of items that are at or below their minimum quantity.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "get_grocery_list",
        "description": "Get the current grocery list.",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "add_to_grocery",
        "description": "Add an item to the grocery list.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Item name."},
                "quantity": {"type": "integer", "description": "How many to add. Defaults to 1."},
                "location": {"type": "string", "description": "Category: Produce, Pantry, Freezer, Refrigerator, Household Supplies, or Other."}
            },
            "required": ["name"]
        }
    },
    {
        "name": "remove_from_grocery",
        "description": "Remove an item from the grocery list.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Item name to remove."}
            },
            "required": ["name"]
        }
    },
]

_TOOL_FUNCTIONS = {
    "get_inventory": tool_get_inventory,
    "add_inventory": tool_add_inventory,
    "update_quantity": tool_update_quantity,
    "remove_inventory": tool_remove_inventory,
    "get_low_stock": tool_get_low_stock,
    "get_grocery_list": tool_get_grocery_list,
    "add_to_grocery": tool_add_to_grocery,
    "remove_from_grocery": tool_remove_from_grocery,
}

_SYSTEM_PROMPT = """You are a helpful home assistant for a house management app.
You help manage inventory and grocery lists. Be concise and friendly.
When the user asks you to do something, use the available tools to do it and confirm what you did.
For ambiguous requests, make a reasonable assumption and proceed.
Examples:
- "add pasta to pantry" → add_inventory(name="Pasta", location="Pantry", quantity=1)
- "how much butter do we have" → get_inventory(location="Refrigerator") or get_inventory()
- "we're out of milk" → update_quantity(name="Milk", quantity=0)
- "add eggs to the grocery list" → add_to_grocery(name="Eggs", location="Refrigerator")
- "what's low?" → get_low_stock()
"""


def _call_tool(name: str, args: dict) -> str:
    fn = _TOOL_FUNCTIONS.get(name)
    if not fn:
        return f"Unknown tool: {name}"
    try:
        return fn(**args)
    except Exception as e:
        return f"Error running {name}: {e}"


def _get_model():
    genai.configure(api_key=st.secrets["gemini_api_key"])
    tools = [{"function_declarations": _TOOLS}]
    return genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        tools=tools,
        system_instruction=_SYSTEM_PROMPT,
    )


def _run_agent(user_message: str, history: list) -> str:
    model = _get_model()
    chat = model.start_chat(history=history)

    response = chat.send_message(user_message)

    # Handle tool calls
    while response.candidates[0].content.parts[0].function_call.name if (
        response.candidates and
        response.candidates[0].content.parts and
        hasattr(response.candidates[0].content.parts[0], 'function_call') and
        response.candidates[0].content.parts[0].function_call.name
    ) else False:
        fc = response.candidates[0].content.parts[0].function_call
        result = _call_tool(fc.name, dict(fc.args))
        response = chat.send_message(
            genai.protos.Content(
                parts=[genai.protos.Part(
                    function_response=genai.protos.FunctionResponse(
                        name=fc.name,
                        response={"result": result}
                    )
                )]
            )
        )

    return response.text


def show_agent():
    st.title(":material/smart_toy: Assistant")

    if "agent_messages" not in st.session_state:
        st.session_state.agent_messages = []

    # Display chat history
    for msg in st.session_state.agent_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Suggested prompts on first load
    if not st.session_state.agent_messages:
        st.caption("Try asking:")
        cols = st.columns(2)
        suggestions = [
            "What's low on stock?",
            "Show me the grocery list",
            "What's in the freezer?",
            "Add milk to the grocery list",
        ]
        for i, suggestion in enumerate(suggestions):
            with cols[i % 2]:
                if st.button(suggestion, key=f"suggest_{i}", use_container_width=True):
                    st.session_state._agent_prefill = suggestion
                    st.rerun()

    # Handle prefilled suggestion
    prefill = st.session_state.pop("_agent_prefill", None)

    # Chat input
    user_input = st.chat_input("Ask me anything about your home...") or prefill

    if user_input:
        st.session_state.agent_messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                # Build history for Gemini (exclude last user message, already sent)
                history = []
                for msg in st.session_state.agent_messages[:-1]:
                    role = "user" if msg["role"] == "user" else "model"
                    history.append({"role": role, "parts": [msg["content"]]})

                try:
                    reply = _run_agent(user_input, history)
                except Exception as e:
                    reply = f"Sorry, I hit an error: {e}"

            st.markdown(reply)

        st.session_state.agent_messages.append({"role": "assistant", "content": reply})
        st.rerun()

    if st.session_state.agent_messages:
        if st.button(":material/delete_sweep: Clear conversation", type="tertiary"):
            st.session_state.agent_messages = []
            st.rerun()
