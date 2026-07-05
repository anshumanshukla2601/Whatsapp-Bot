from llm import extract_filters
from llm import generate_response

from search import search_properties
from search import df

def chatbot(query):
    filters = extract_filters(query)
    print(filters)
    results = search_properties(df, filters)
    reply = generate_response(query, results)
    return reply