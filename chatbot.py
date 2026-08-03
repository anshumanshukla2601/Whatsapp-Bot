from warnings import filters

from llm import extract_filters, generate_response, classify_intent, Intent
from search import search_properties
from memory import get_conversation_memory, merge_filters, save_conversation_memory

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
    intent = classify_intent(query)
    print("Intent:", intent)

    if intent == Intent.GREETING:
        return GREETING_REPLY

    if intent == Intent.SMALL_TALK:
        return SMALL_TALK_REPLY

    if intent == Intent.SCHEDULE_VISIT:
        return SCHEDULE_REPLY

    if intent in (Intent.PROPERTY_SEARCH, Intent.FOLLOW_UP, Intent.UNKNOWN):
        new_filters = extract_filters(query)
        remembered = get_conversation_memory(customer_id)
        filters = merge_filters(remembered, new_filters)
        print("Remembered:", remembered)
        print("Merged:", filters)
        print("Merged filters:", filters)

        # If truly nothing has ever been mentioned (this turn or before), don't
        # dump random top properties
        if not any(v is not None for v in filters.model_dump().values()):
            return GREETING_REPLY

        save_conversation_memory(customer_id, filters)

        results = search_properties(filters)
        return generate_response(user_query=query,filters=filters,results=results)