from llm import extract_filters, generate_response, classify_intent, Intent
from search import search_properties, df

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

def chatbot(query):
    intent = classify_intent(query)
    print("Intent:", intent)

    if intent == Intent.GREETING:
        return GREETING_REPLY

    if intent == Intent.SMALL_TALK:
        return SMALL_TALK_REPLY

    if intent == Intent.SCHEDULE_VISIT:
        return SCHEDULE_REPLY

    if intent in (Intent.PROPERTY_SEARCH, Intent.FOLLOW_UP, Intent.UNKNOWN):
        filters = extract_filters(query)
        print(filters)

        # If truly no filters were extracted, don't just dump random top properties
        if not any(v is not None for v in filters.model_dump().values()):
            return GREETING_REPLY

        results = search_properties(df, filters)
        return generate_response(query, results)