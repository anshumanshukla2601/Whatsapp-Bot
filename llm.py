import os
import json
from typing import Optional
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, ValidationError
from enum import Enum

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))



class Intent(str, Enum):
    GREETING = "greeting"
    SMALL_TALK = "small_talk"
    PROPERTY_SEARCH = "property_search"
    FOLLOW_UP = "follow_up"          # "show more", "any cheaper options"
    SCHEDULE_VISIT = "schedule_visit"
    UNKNOWN = "unknown"

def classify_intent(user_query: str) -> Intent:
    prompt = f"""
Classify the user's WhatsApp message into exactly ONE category.

Categories:
- greeting: hi, hello, hey, good morning, etc. with no property details
- small_talk: thanks, ok, bye, how are you, general chit-chat
- property_search: user is describing what property they want (city, locality, BHK, budget, amenities, property type, etc.)
- follow_up: asking for more options, refining a previous search ("show cheaper ones", "any with pool")
- schedule_visit: wants to book/schedule a site visit or call
- unknown: anything else / unclear

Return ONLY the category name, nothing else.

Message: "{user_query}"
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    label = response.text.strip().lower()

    try:
        return Intent(label)
    except ValueError:
        return Intent.UNKNOWN
    
class PropertyFilters(BaseModel):

    city: Optional[str] = None
    locality: Optional[str] = None

    property_type: Optional[str] = None
    listing_type: Optional[str] = None

    min_bhk: Optional[int] = None
    max_bhk: Optional[int] = None

    min_price: Optional[int] = None
    max_price: Optional[int] = None

    min_area: Optional[int] = None
    max_area: Optional[int] = None

    furnishing: Optional[str] = None

    builder: Optional[str] = None
    society: Optional[str] = None

    gym: Optional[bool] = None
    pool: Optional[bool] = None
    clubhouse: Optional[bool] = None
    garden: Optional[bool] = None
    lift: Optional[bool] = None
    power_backup: Optional[bool] = None
    pet_friendly: Optional[bool] = None
    air_conditioning: Optional[bool] = None

    sort_by: Optional[str] = None
    sort_order: Optional[str] = None

def extract_filters(user_query: str) -> PropertyFilters:

    prompt = f"""
You are an expert real estate assistant.

Your task is to extract search filters from the user's query.

Return ONLY valid JSON.

Rules:

1. If user says "3 BHK"
min_bhk = 3
max_bhk = 3

2. Convert prices

1 lakh = 100000

1 crore = 10000000

Examples

2 crore = 20000000

75 lakh = 7500000

3. Whitefield, Hebbal, Baner, Wakad etc are LOCALITIES.

Do NOT put them in city.

4. If city is not mentioned,
keep city null.

5. If a value isn't mentioned,
return null.

Schema:

{PropertyFilters.model_json_schema()}

User Query:

{user_query}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    text = response.text.strip()

    if text.startswith("```"):
        text = (
            text
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

    try:

        filters = PropertyFilters.model_validate_json(text)

        return filters

    except ValidationError as e:

        print(e)

        return PropertyFilters()
    

def dataframe_to_json(results):

    properties = []

    for row in results:

        properties.append({

            "property_id": row["property_id"],
            "property_type": row["property_type"],
            "listing_type": row["listing_type"],
            "city": row["city"],
            "locality": row["locality"],
            "builder": row["builder"],
            "society": row["society"],
            "bhk": row["bhk"],
            "area_sqft": row["area_sqft"],
            "price_inr": row["price_inr"],
            "bathrooms": row["bathrooms"],
            "parking": row["parking"],
            "furnishing": row["furnishing"],
            "gym": row["gym"],
            "pool": row["pool"],
            "clubhouse": row["clubhouse"],
            "garden": row["garden"],
            "power_backup": row["power_backup"],
            "lift": row["lift"],
            "rating": float(row["rating"])

        })

    return properties


def generate_response(user_query,filters,results):

    if not results:

        return (
            "Sorry, I couldn't find any property matching your requirements.\n\n"
            "You can try:\n"
            "• Increasing your budget\n"
            "• Choosing another locality\n"
            "• Reducing filters\n\n"
            "I'll be happy to help you find another property."
        )

    properties = dataframe_to_json(results[:5])
    context = []

    if filters.city:
        context.append(f"City: {filters.city}")

    if filters.locality:
        context.append(f"Locality: {filters.locality}")

    if filters.property_type:
        context.append(f"Property Type: {filters.property_type}")

    if filters.min_bhk:
        context.append(f"BHK: {filters.min_bhk}")

    if filters.max_price:
        context.append(f"Maximum Budget: ₹{filters.max_price:,}")

    if filters.furnishing:
        context.append(f"Furnishing: {filters.furnishing}")

    if filters.gym:
        context.append("Gym Required")

    if filters.pool:
        context.append("Pool Required")

    conversation_context = (
    "\n".join(context)
    if context
    else "No previous search preferences."
)

    prompt = f"""
You are Homeseek, an intelligent real estate assistant.

The customer is having an ongoing conversation.

Current remembered search preferences:

{conversation_context}

Latest customer message:

"{user_query}"

The latest message may be a follow-up.
Always interpret it using the remembered preferences above unless the user clearly changes them.

Matching properties:

{json.dumps(properties, indent=2)}

Instructions:

- The customer may be continuing a previous conversation.
- Always use the remembered search preferences unless the user explicitly changes them.
- Never ignore previous filters.
- If the user adds a new filter, combine it with the remembered preferences.
- If the user says "cheaper", "larger", "show more", "with gym", etc., treat it as a refinement of the previous search.
- Recommend only the first 3 matching properties.
- Never invent information.
- Keep the response under 200 words.
- End by asking whether the customer wants more options or wants to schedule a site visit.
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text


if __name__ == "__main__":

    query = "I need a fully furnished 3 BHK apartment in Whitefield under 3 crore with gym."

    filters = extract_filters(query)

    print(filters)