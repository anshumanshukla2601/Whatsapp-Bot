import pandas as pd
from llm import PropertyFilters

df = pd.read_excel('rich_real_estate_dataset_1000.xlsx')

for col in df.select_dtypes(include="object"):
    df[col] = (df[col].astype(str).str.strip())


numeric_columns = ['price_inr', 'bhk', 'area_sqft','bathrooms', 'parking']

for col in numeric_columns:
    df[col] = pd.to_numeric(df[col], errors='coerce')

def apply_boolean_filter(result, column, value):
    if value is None:
        return result
    expected = "yes" if value else "no"

    return result[result[column].str.lower().eq(expected)]


def search_properties(df, filters: PropertyFilters):

    result = df.copy()

    # --------------------------
    # City
    # --------------------------

    if filters.city:

        result = result[
            result["city"]
            .str.contains(
                filters.city,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # Locality
    # --------------------------

    if filters.locality:

        result = result[
            result["locality"]
            .str.contains(
                filters.locality,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # Property Type
    # --------------------------

    if filters.property_type:

        result = result[
            result["property_type"]
            .str.contains(
                filters.property_type,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # Listing Type
    # --------------------------

    if filters.listing_type:

        result = result[
            result["listing_type"]
            .str.contains(
                filters.listing_type,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # Builder
    # --------------------------

    if filters.builder:

        result = result[
            result["builder"]
            .str.contains(
                filters.builder,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # Society
    # --------------------------

    if filters.society:

        result = result[
            result["society"]
            .str.contains(
                filters.society,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # Furnishing
    # --------------------------

    if filters.furnishing:

        result = result[
            result["furnishing"]
            .str.contains(
                filters.furnishing,
                case=False,
                na=False
            )
        ]

    # --------------------------
    # BHK
    # --------------------------

    if filters.min_bhk is not None:

        result = result[
            result["bhk"] >= filters.min_bhk
        ]

    if filters.max_bhk is not None:

        result = result[
            result["bhk"] <= filters.max_bhk
        ]

    # --------------------------
    # Price
    # --------------------------

    if filters.min_price is not None:

        result = result[
            result["price_inr"] >= filters.min_price
        ]

    if filters.max_price is not None:

        result = result[
            result["price_inr"] <= filters.max_price
        ]

    # --------------------------
    # Area
    # --------------------------

    if filters.min_area is not None:

        result = result[
            result["area_sqft"] >= filters.min_area
        ]

    if filters.max_area is not None:

        result = result[
            result["area_sqft"] <= filters.max_area
        ]

    # --------------------------
    # Amenities
    # --------------------------

    result = apply_boolean_filter(result, "gym", filters.gym)
    result = apply_boolean_filter(result, "pool", filters.pool)
    result = apply_boolean_filter(result, "clubhouse", filters.clubhouse)
    result = apply_boolean_filter(result, "garden", filters.garden)
    result = apply_boolean_filter(result, "lift", filters.lift)
    result = apply_boolean_filter(result, "power_backup", filters.power_backup)
    result = apply_boolean_filter(result, "pet_friendly", filters.pet_friendly)
    result = apply_boolean_filter(result, "air_conditioning", filters.air_conditioning)

    # --------------------------
    # Sorting
    # --------------------------

    if filters.sort_by:

        column_map = {

            "price": "price_inr",
            "area": "area_sqft",
            "rating": "rating",
            "bhk": "bhk"

        }

        column = column_map.get(
            filters.sort_by.lower()
        )

        if column:

            ascending = (
                filters.sort_order == "asc"
            )

            result = result.sort_values(
                by=column,
                ascending=ascending
            )

    else:

        # Default sorting:
        # Highest rated first
        # Lowest price second

        result = result.sort_values(
            by=["rating", "price_inr"],
            ascending=[False, True]
        )

    return result.reset_index(drop=True)



if __name__ == "__main__":

    filters = PropertyFilters(

        locality="Whitefield",

        property_type="Apartment",

        min_bhk=3,

        max_bhk=3,

        max_price=30000000,

        gym=True

    )

    results = search_properties(df, filters)

    print(results[
        [
            "property_id",
            "locality",
            "property_type",
            "bhk",
            "price_inr",
            "builder",
            "gym",
            "rating"
        ]
    ])