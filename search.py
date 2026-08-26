from database import cursor
from llm import PropertyFilters


def search_properties(filters: PropertyFilters):
    query = """
    SELECT *
    FROM properties
    WHERE TRUE
    """

    values = []

    # ---------------- Location ----------------

    if filters.city and filters.city.lower() != "any":
        query += " AND LOWER(city) = LOWER(%s)"
        values.append(filters.city)

    if filters.locality and filters.locality.lower() != "any":
        query += " AND LOWER(locality) = LOWER(%s)"
        values.append(filters.locality)

    # ---------------- Property ----------------

    if filters.property_type and filters.property_type.lower() != "any":
        query += " AND LOWER(property_type) = LOWER(%s)"
        values.append(filters.property_type)

    if filters.listing_type and filters.listing_type.lower() != "any":
        query += " AND LOWER(listing_type) = LOWER(%s)"
        values.append(filters.listing_type)

    # ---------------- BHK ----------------

    if filters.min_bhk is not None and filters.min_bhk != 0:
        query += " AND bhk >= %s"
        values.append(filters.min_bhk)

    if filters.max_bhk is not None and filters.max_bhk != 0:
        query += " AND bhk <= %s"
        values.append(filters.max_bhk)

    # ---------------- Price ----------------

    if filters.min_price is not None and filters.min_price != 0:
        query += " AND price_inr >= %s"
        values.append(filters.min_price)

    if filters.max_price is not None and filters.max_price != 0:
        query += " AND price_inr <= %s"
        values.append(filters.max_price)

    # ---------------- Furnishing ----------------

    if filters.furnishing and filters.furnishing.lower() != "any":
        query += " AND LOWER(furnishing)=LOWER(%s)"
        values.append(filters.furnishing)

    # ---------------- Builder ----------------

    if filters.builder and filters.builder.lower() != "any":
        query += " AND LOWER(builder)=LOWER(%s)"
        values.append(filters.builder)

    # ---------------- Society ----------------

    if filters.society and filters.society.lower() != "any":
        query += " AND LOWER(society)=LOWER(%s)"
        values.append(filters.society)

    # ---------------- Amenities ----------------

    if filters.gym is not None:
        query += " AND LOWER(gym)=%s"
        values.append("yes" if filters.gym else "no")

    if filters.pool is not None:
        query += " AND LOWER(pool)=%s"
        values.append("yes" if filters.pool else "no")

    # ---------------- Sorting ----------------

    allowed_columns = {
        "price": "price_inr",
        "rating": "rating",
        "area": "area_sqft",
        "bhk": "bhk"
    }

    if filters.sort_by:
        column = allowed_columns.get(filters.sort_by.lower())

        if column:
            order = "ASC"

            if filters.sort_order and filters.sort_order.lower() == "desc":
                order = "DESC"

            query += f" ORDER BY {column} {order}"

    # Default ordering
    else:
        query += " ORDER BY rating DESC"

    print("\nGenerated SQL:")
    print(query)
    print("Values:", values)

    cursor.execute(query, values)

    return cursor.fetchall()