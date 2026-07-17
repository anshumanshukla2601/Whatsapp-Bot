from database import cursor, commit

def customer_exists(chat_id):
    cursor.execute(
        """
        SELECT customer_id 
        FROM customers 
        WHERE chat_id = %s""",
        (chat_id,)
    )

    return cursor.fetchone()

def add_customer(chat_id, sender, sender_name=None, contact_name=None):
    """
    Add a new customer if not already present.
    """

    if customer_exists(chat_id):
        return

    cursor.execute(
        """
        INSERT INTO customers
        (
            chat_id,
            whatsapp_number,
            whatsapp_wid,
            sender_name,
            contact_name,
            created_at,
            last_seen
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            NOW(),
            NOW()
        )
        """,
        (
            chat_id,
            sender.replace("@c.us", ""),
            sender,
            sender_name,
            contact_name
        )
    )

    commit()


def update_last_seen(chat_id):
    """
    Update last interaction time.
    """

    cursor.execute(
        """
        UPDATE customers
        SET last_seen = NOW()
        WHERE chat_id = %s
        """,
        (chat_id,)
    )

    commit()


def update_preferences(
    chat_id,
    city=None,
    locality=None,
    property_type=None,
    bhk=None,
    budget=None,
):
    """
    Store latest customer preferences.
    """

    cursor.execute(
        """
        UPDATE customers
        SET
            city_preference = COALESCE(%s, city_preference),
            locality_preference = COALESCE(%s, locality_preference),
            preferred_property_type = COALESCE(%s, preferred_property_type),
            preferred_bhk = COALESCE(%s, preferred_bhk),
            budget = COALESCE(%s, budget)
        WHERE chat_id = %s
        """,
        (
            city,
            locality,
            property_type,
            bhk,
            budget,
            chat_id,
        )
    )

    commit()


def get_customer(chat_id):
    """
    Return customer details.
    """

    cursor.execute(
        """
        SELECT *
        FROM customers
        WHERE chat_id = %s
        """,
        (chat_id,)
    )

    return cursor.fetchone()