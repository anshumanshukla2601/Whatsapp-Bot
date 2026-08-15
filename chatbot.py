from warnings import filters
from whatsapp import whatsapp
from llm2 import extract_filters, generate_response, classify_intent, Intent, ask_for_missing_details, extract_property_id
from search import search_properties
from memory import get_conversation_memory, merge_filters, save_conversation_memory, check_user_status, clear_user_data, get_last_bot_message, get_recent_chat_history

GREETING_REPLY = (
    "Hi there! 👋 I'm your property search assistant.\n\n"
    "Tell me what you're looking for — e.g. city/locality, BHK, budget, "
    "and any amenities (gym, pool, etc.) — and I'll find matching properties for you."
)

SMALL_TALK_REPLY = "You're welcome! 😊 Let me know if you'd like to search for more properties."

SCHEDULE_REPLY = (
    "Great! I'll note that you'd like to schedule a site visit. "
    "Our team will reach out shortly to confirm the date and time."
)

def chatbot(customer_id, query):
    if query.strip().lower() in ["reset", "restart", "clear"]:
        clear_user_data(customer_id)
        return "Memory cleared! 🧹 Let's start fresh.\n\n" + GREETING_REPLY

    total_count, time_diff = check_user_status(customer_id)
    if total_count == 1:
        return "Hi there! 👋 Welcome to Homeseek. Before we start, may I please know your name ? "
    if total_count == 2:
        name = query.strip()
        return f"Nice to meet you, {name}! 😊 \n\n {GREETING_REPLY}"

    last_bot_reply = get_last_bot_message(customer_id)
    if "Are you still looking for" in last_bot_reply:
        if any(word in query.lower().split() for word in ['no','nope','not','start','clear','new']):
            clear_user_data(customer_id)
            return "Got it! Previous search cleared. 🧹 Let's start fresh.\n\n" + GREETING_REPLY

    remembered = get_conversation_memory(customer_id)
    has_filters = any(v is not None for v in remembered.model_dump().values())
    if time_diff > 7200 and has_filters and "Are you still looking for" not in last_bot_reply:
        loc = remembered.city or remembered.locality or "a property"
        bhk = f"{remembered.min_bhk} BHK" if remembered.min_bhk else ""
        desc = f"{bhk} in {loc}".strip()
        return f"Welcome back! 👋 Are you still looking for {desc}?\n (Reply with Yes or No)"
        
    intent = classify_intent(query)
    print("Intent:", intent)

    if intent == Intent.GREETING:
        return GREETING_REPLY

    if intent == Intent.SMALL_TALK:
        return SMALL_TALK_REPLY

    if intent == Intent.SCHEDULE_VISIT:
        last_bot = get_last_bot_message(customer_id)
        property_id = extract_property_id(query,last_bot)

        if property_id == "Not Specified":
            return "I'd be happy to help you schedule a site visit!🏡 Could you please tell me which property you are interested in? (e.g., 'the first one' or 'PROP000769') "

        history = get_recent_chat_history(customer_id)
        agent_number = "917906000252@c.us"
        customer_phone = customer_id.replace("@c.us", "")
        agent_alert = (
            f"🚨 *NEW SITE VISIT REQUEST* 🚨\n\n"
            f"*Customer Phone:* wa.me/{customer_phone}\n"
            f"*Property ID:* {property_id}\n\n"
            f"*Recent Chat History:*\n{history}"
        )
        print("Sending alert to agent...")
        whatsapp.send_message(agent_number, agent_alert)
        
        # 6. Reply to the customer
        return f"Great! I've notified our team that you'd like to schedule a visit for **{property_id}**. An agent will reach out to you on this number shortly to confirm the exact date and time. 📅"


    if intent in (Intent.PROPERTY_SEARCH, Intent.FOLLOW_UP, Intent.UNKNOWN):
        new_filters = extract_filters(query,remembered)
        filters = merge_filters(remembered, new_filters)
        print("Remembered:", remembered)
        print("Merged:", filters)

        # If truly nothing has ever been mentioned (this turn or before), don't
        # dump random top properties
        if not any(v is not None for v in filters.model_dump().values()):
            return GREETING_REPLY

        save_conversation_memory(customer_id, filters)

        missing_prompt = ask_for_missing_details(filters)
        if missing_prompt:
            return missing_prompt

        results = search_properties(filters)
        return generate_response(user_query=query,filters=filters,results=results, last_bot_reply=last_bot_reply)