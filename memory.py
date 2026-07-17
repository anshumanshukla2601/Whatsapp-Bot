from database import cursor, commit
from llm import PropertyFilters


def get_customer_id(chat_id):
    """
    Get customer_id using chat_id.
    """

    cursor.execute(
        """
        SELECT customer_id
        FROM customers
        WHERE chat_id = %s
        """,
        (chat_id,)
    )

    row = cursor.fetchone()

    if row is None:
        return None

    return row["customer_id"]


def load_memory(chat_id):
    """
    Load previous search filters.
    """

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        return None

    cursor.execute(
        """
        SELECT *
        FROM conversation_memory
        WHERE customer_id=%s
        """,
        (customer_id,)
    )

    row = cursor.fetchone()
    if row is None:
        return None
    return PropertyFilters(
        city=row["city"],
        locality=row["locality"],
        property_type=row["property_type"],
        listing_type=row["listing_type"],
        min_bhk=row["min_bhk"],
        max_bhk=row["max_bhk"],
        min_price=row["min_price"],
        max_price=row["max_price"],
        furnishing=row["furnishing"],
        builder=row["builder"],
        society=row["society"],
        gym=row["gym"],
        pool=row["pool"],
        clubhouse=row["clubhouse"],
        garden=row["garden"],
        lift=row["lift"],
        power_backup=row["power_backup"],
        pet_friendly=row["pet_friendly"],
        air_conditioning=row["air_conditioning"],
    )


def save_memory(chat_id, filters):
    """
    Save latest filters.
    """

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        return

    cursor.execute(
        """
        INSERT INTO conversation_memory
        (
            customer_id,
            city,
            locality,
            property_type,
            listing_type,
            min_bhk,
            max_bhk,
            min_price,
            max_price,
            furnishing,
            builder,
            society,
            gym,
            pool,
            clubhouse,
            garden,
            lift,
            power_backup,
            pet_friendly,
            air_conditioning,
            updated_at
        )

        VALUES
        (
            %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
            %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
            NOW()
        )

        ON CONFLICT(customer_id)

        DO UPDATE SET

            city = EXCLUDED.city,
            locality = EXCLUDED.locality,
            property_type = EXCLUDED.property_type,
            listing_type = EXCLUDED.listing_type,
            min_bhk = EXCLUDED.min_bhk,
            max_bhk = EXCLUDED.max_bhk,
            min_price = EXCLUDED.min_price,
            max_price = EXCLUDED.max_price,
            furnishing = EXCLUDED.furnishing,
            builder = EXCLUDED.builder,
            society = EXCLUDED.society,
            gym = EXCLUDED.gym,
            pool = EXCLUDED.pool,
            clubhouse = EXCLUDED.clubhouse,
            garden = EXCLUDED.garden,
            lift = EXCLUDED.lift,
            power_backup = EXCLUDED.power_backup,
            pet_friendly = EXCLUDED.pet_friendly,
            air_conditioning = EXCLUDED.air_conditioning,
            updated_at = NOW()
        """,
        (
            customer_id,
            filters.city,
            filters.locality,
            filters.property_type,
            filters.listing_type,
            filters.min_bhk,
            filters.max_bhk,
            filters.min_price,
            filters.max_price,
            filters.furnishing,
            filters.builder,
            filters.society,
            filters.gym,
            filters.pool,
            getattr(filters, "clubhouse", None),
            getattr(filters, "garden", None),
            getattr(filters, "lift", None),
            getattr(filters, "power_backup", None),
            getattr(filters, "pet_friendly", None),
            getattr(filters, "air_conditioning", None),
        )
    )

    commit()


def merge_filters(previous, current):
    """
    Merge previous conversation memory with current filters.

    Current filters always take priority.
    """

    if previous is None:
        return current

    merged = previous.model_copy()

    for field, value in current.model_dump().items():

        if value is not None:
            setattr(merged, field, value)

    return merged


def clear_memory(chat_id):
    """
    Reset conversation memory.
    """

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        return

    cursor.execute(
        """
        DELETE FROM conversation_memory
        WHERE customer_id=%s
        """,
        (customer_id,)
    )

    cursor.execute(
        """
        UPDATE customers
        SET
            city_preference = NULL,
            locality_preference = NULL,
            preferred_property_type = NULL,
            preferred_bhk = NULL,
            budget = NULL
        WHERE customer_id = %s
        """,
        (customer_id,)
    )

    commit()