import pandas as pd
import os
import json
from google import genai
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import Optional


load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
df = pd.read_excel('rich_real_estate_dataset_1000.xlsx')
for col in df.select_dtypes(include="object"):
    df[col] = (
        df[col]
        .astype(str)
        .str.strip()
    )
# print(df.head())

class PropertyFilters(BaseModel):
    city: Optional[str] = None
    locality: Optional[str] = None
    property_type: Optional[str] = None
    listing_type: Optional[str] = None

    min_bhk: Optional[int] = None
    max_bhk: Optional[int] = None

    min_price: Optional[int] = None
    max_price: Optional[int] = None

    furnishing: Optional[str] = None

    builder: Optional[str] = None
    society: Optional[str] = None

    gym: Optional[bool] = None
    pool: Optional[bool] = None

    sort_by: Optional[str] = None
    sort_order: Optional[str] = None





def extract_filters(query):
    prompt = f"""
            You are a real estate search assistant.

            Extract the filters from the user's query.

            Return ONLY valid JSON matching schema.

            Rules:

            - If user says "3 BHK", set both min_bhk and max_bhk to 3.
            - Convert crore/lakh into rupees.
            Example:
            2 crore = 20000000
            75 lakh = 7500000

            - If a field isn't mentioned, keep it null.

            JSON Schema:

            {PropertyFilters.model_json_schema()}

            User Query:
            {query}
            """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    text = response.text.strip()

    if text.startswith("```json"):
        text = text.replace("```json","").replace("```","").strip()

    filters = PropertyFilters.model_validate_json(text)
    return filters

def search_properties(df,filters):
    result = df.copy()
    print("Initial:",len(result))

    if filters.city:
        result = result[result["city"].str.contains(filters.city.lower())]
        print("After city:",len(result))
    
    if filters.locality:
        result = result[result["locality"].str.contains(filters.locality.lower(),case=False,na=False)]
        print("After locality:",len(result))

    if filters.property_type:
        result = result[result["property_type"].str.contains(filters.property_type.lower(),case=False,na=False)]
        print("After property_type",len(result))

    if filters.min_bhk is not None:
        result = result[result["bhk"] >= filters.min_bhk]
        print("After min_bhk",len(result))

    if filters.max_bhk is not None:
        result = result[result["bhk"] <= filters.max_bhk]
        print("After max_bhk",len(result))

    if filters.min_price is not None:
        result = result[result["price_inr"] >= filters.min_price]
        print("After min_price",len(result))

    if filters.max_price is not None:
        result = result[result["price_inr"] <= filters.max_price]
        print("After max_price",len(result))

    if filters.furnishing:
        result = result[result["furnishing"].str.contains(filters.furnishing.lower(),case=False,na=False)]

    if filters.builder:
        result = result[result["builder"].str.contains(filters.builder.lower(),case=False,na=False)]

    if filters.gym is not None:

        value = "yes" if filters.gym else "no"

        result = result[result["gym"] == value]

    if filters.pool is not None:

        value = "yes" if filters.pool else "no"

        result = result[result["pool"] == value]

    return result

def generate_response(user_query, results):
    if results.empty:
        return("Sorry I couldn't find any properties matching your requirements."
               "Would you like to increase you budget or explore nearby localities ?"
               )
    top_results = results.head(5)

    properties = []

    for _,row in top_results.iterrows():
        properties.append({
            "Property ID": row["property_id"],
            "Type": row["property_type"],
            "BHK": int(row["bhk"]),
            "Builder": row["builder"],
            "Society": row["society"],
            "City": row["city"],
            "Locality": row["locality"],
            "Area": int(row["area_sqft"]),
            "Price": int(row["price_inr"]),
            "Bathrooms": int(row["bathrooms"]),
            "Parking": int(row["parking"]),
            "Furnishing": row["furnishing"],
            "Gym": row["gym"],
            "Pool": row["pool"],
            "Rating": row["rating"]
        })

    prompt = f"""
You are an experienced real estate consultant.
The user asked:
{user_query}

Here are matching properties:
{json.dumps(properties,indent=2)}

Instructions:
- Recommend the best matching properies.
- Mention price, locality, builder, area and major amenities.
- Keep the response friendly and conversational.
- Don't invent any information.
- Mention only the top 3 properties.
- End with a question asking whether the user would like more options or schedule a visit.

Guidelines:
- Use emojis naturally (🏡 ₹ 📍 ⭐).
- Never say "Based on the data provided".
- Speak like a professional property consultant.
- Highlight why the property is a good fit for the user's requirements.
- Keep the response under 180 words.
"""
    response = client.models.generate_content(model="gemini-2.5-flash",contents=prompt)
    return response.text

# print(df["locality"].unique())
# print(df["property_type"].unique())
# print(df["bhk"].dtype)
# print(df["price_inr"].dtype)

query = """
I need a 3BHK apartment in Whitefield
under 3 crore.
"""

filters = extract_filters(query)

print(filters)

result = search_properties(df,filters)
result = result.sort_values(
    by=["rating", "price_inr"],
    ascending=[False, True]
)
reply = generate_response(query,result)
print(reply)
# print(result.head())