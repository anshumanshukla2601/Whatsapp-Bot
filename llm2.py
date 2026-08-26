import json
import requests
from typing import Optional
from pydantic import BaseModel, ValidationError
from enum import Enum

# We use a helper function to communicate with our local Ollama server
def ask_ollama(prompt: str, require_json: bool = False) -> str:
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "llama3.1",
        "prompt": prompt,
        "stream": False
    }
    
    # Ollama has a built-in strict JSON mode which is perfect for our filters
    if require_json:
        payload["format"] = "json"

    try:
        # Timeout set to 120s as local generation might take a few seconds
        response = requests.post(url, json=payload, timeout=120)
        response.raise_for_status()
        return response.json().get("response", "").strip()
    except requests.exceptions.RequestException as e:
        print(f"Ollama Error: {e}")
        return ""

class Intent(str, Enum):
    GREETING = "greeting"
    SMALL_TALK = "small_talk"
    PROPERTY_SEARCH = "property_search"
    FOLLOW_UP = "follow_up"          
    SCHEDULE_VISIT = "schedule_visit"
    UNKNOWN = "unknown"

def classify_intent(user_query: str) -> Intent:
    prompt = f"""
Classify the user's WhatsApp message into exactly ONE category.

Categories:
- greeting: hi, hello, hey, good morning, etc. with no property details
- small_talk: thanks, ok, bye, how are you, general chit-chat
- property_search: user is describing what property they want (city, locality, BHK, budget, amenities, property type, etc.). **CRITICAL: Single-word answers to bot questions (e.g., "Any", "Apartment", "Villa", "None") and raw numbers (e.g., "3", "5Cr") MUST be classified as property_search.**
- follow_up: asking for more options, refining a previous search ("show cheaper ones", "any with pool")
- schedule_visit: wants to book/schedule a site visit or call
- unknown: anything else / unclear

Return ONLY the category name, nothing else.

Message: "{user_query}"
"""
    label = ask_ollama(prompt).lower()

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

def extract_filters(user_query: str, remembered: Optional[PropertyFilters] = None) -> PropertyFilters:
    context_hint = ""
    if remembered:
        if not remembered.locality:
            context_hint = "The bot just asked for their preferred LOCALITY. Map their response to 'locality'."
        elif remembered.min_bhk is None and remembered.max_bhk is None:
            context_hint = "The bot just asked for their BHK requirement. Map it to 'min_bhk' and 'max_bhk'.If they say 'any', set them to 0."
        elif remembered.max_price is None:
            context_hint = "The bot just asked for their BUDGET. Map it to 'max_price'.If they say 'any', set it to 0."
        elif not remembered.property_type and not remembered.listing_type:
            context_hint = "The bot just asked for their PROPERTY TYPE. You MUST set the 'property_type' key in your JSON to their answer (e.g., 'Villa', 'Apartment', or 'Any')."

    prompt = f"""
You are an expert real estate assistant extracting search filters.
Return ONLY valid JSON.

{f'CONTEXT ABOUT CURRENT CONVERSATION: {context_hint}' if context_hint else ''}

Rules:
1. If user says "3 BHK", min_bhk = 3, max_bhk = 3.
2. Convert prices strictly to numbers:
   - 1 lakh = 100000
   - 1 crore (or 1cr, 1 cr) = 10000000
   - EXAMPLES: "5Cr" = 50000000, "2 crore" = 20000000, "3Cr" = 30000000, "75 lakh" = 7500000.
3. Do NOT put localities (like Whitefield) into city.
4. If a value isn't mentioned, explicitly set it to null.
5. **CRITICAL: If the user explicitly states they have NO PREFERENCE ("any", "don't mind") for a TEXT field (locality, property_type), set it to "Any".**
6. **CRITICAL: If the user explicitly states they have NO PREFERENCE for a NUMERIC field (BHK, budget/price), set it to 0. NEVER use the string "Any" for numbers.**

OUTPUT FORMAT MUST BE A FLAT JSON OBJECT WITH EXACTLY THESE KEYS:
["city", "locality", "property_type", "listing_type", "min_bhk", "max_bhk", "min_price", "max_price", "min_area", "max_area", "furnishing", "builder", "society", "gym", "pool", "clubhouse", "garden", "lift", "power_backup", "pet_friendly", "air_conditioning", "sort_by", "sort_order"]

Example Output Template:
{{
    "city": null,
    "locality": null,
    "property_type": "Villa",
    "listing_type": null,
    "min_bhk": null,
    "max_bhk": null,
    "min_price": null,
    "max_price": null,
    "min_area": null,
    "max_area": null,
    "furnishing": null,
    "builder": null,
    "society": null,
    "gym": null,
    "pool": null,
    "clubhouse": null,
    "garden": null,
    "lift": null,
    "power_backup": null,
    "pet_friendly": null,
    "air_conditioning": null,
    "sort_by": null,
    "sort_order": null
}}

User Query: "{user_query}"
"""
    
    text = ask_ollama(prompt, require_json=True)
    
    # Debugging output to see what the local model is actually generating
    print(f"\n--- OLLAMA JSON OUTPUT ---\n{text}\n--------------------------\n")
    
    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()

    try:
        filters = PropertyFilters.model_validate_json(text)
        return filters
    except ValidationError as e:
        print("Validation Error from Pydantic:", e)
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

def generate_response(user_query,filters,results, last_bot_reply=""):

    if not results:

        return (
            "Sorry, I couldn't find any property matching your requirements.\n\n"
            "You can try:\n"
            "• Increasing your budget\n"
            "• Choosing another locality\n"
            "• Reducing filters\n\n"
            "I'll be happy to help you find another property."
        )
    top_results = results[:3]
    properties = dataframe_to_json(top_results)
    total_found = len(results)
    displayed_count = len(properties)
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

Previous Message You Sent:
"{last_bot_reply}"

The latest message may be a follow-up.
Always interpret it using the remembered preferences above unless the user clearly changes them.

Total properties found in database matching criteria: {total_found}
Top properties data to recommend from:
{json.dumps(properties, indent=2)}
Instructions:

- The customer may be continuing a previous conversation.
- Always use the remembered search preferences unless the user explicitly changes them.
- Never ignore previous filters.
- If the user adds a new filter, combine it with the remembered preferences.
- If the user asks for "more" options, check the "Previous Message You Sent" and the "Total properties found".
- If the user says "cheaper", "larger", "show more", "with gym", etc., treat it as a refinement of the previous search.
- CRITICAL: If you have already shown all the available properties in your previous message, do not repeat them. Politely inform them that those are the only options currently available for their exact filters and suggest they change their criteria.
- CRITICAL: You have been provided with exactly {displayed_count} propert(ies) in the JSON above. You MUST state that you found {displayed_count} propert(ies) and list ONLY the ones provided. Do not invent, hallucinate, or add placeholder properties.
- Never invent information.
- Keep the response under 200 words.
- End by asking whether the customer wants to refine their search or schedule a site visit.
"""
    return ask_ollama(prompt)

def ask_for_missing_details(filters: PropertyFilters) -> str:
    location_str = f" in **{filters.city.title()}**" if filters.city and filters.city.lower() != "any" else ""

    if not filters.locality:
        return f"Got it! I can definitely help you find properties{location_str}. 🏡\n\nWhat is your preferred locality/area (e.g., Whitefield, Indiranagar)? You can also just say 'Any'."
        
    if filters.min_bhk is None and filters.max_bhk is None:
        return "Great! How many bedrooms are you looking for? (e.g., 2 BHK, 3 BHK, or 'Any')"
        
    if filters.max_price is None:
        return "Noted. What is your budget or maximum price limit? (e.g., under 1.5 Cr, 3 Cr, or 'Any')"
        
    if not filters.property_type and not filters.listing_type:
        return "Almost done! What type of property do you prefer? (e.g., Apartment, Villa, or 'Any')"

    return ""

def extract_property_id(user_query: str, last_bot_reply: str) -> str:
    prompt = f"""
You are an assistant helping a real estate agent. Your job is to extract the Property ID a user wants to visit.

Previous Bot Message (Contains the property options): 
"{last_bot_reply}"

User Message: 
"{user_query}"

Rules:
1. Identify the exact Property ID (e.g., PROP000769) the user is referring to.
2. If the user says "the first one", "number 1", etc., look at the Bot Message and extract the ID of the first property listed.
3. If you cannot determine the ID, output exactly "Not specified".
4. Output ONLY the Property ID or "Not specified". Do not add any conversational text.
"""
    return ask_ollama(prompt)