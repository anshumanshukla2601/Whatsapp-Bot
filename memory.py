from database import connection, cursor
from llm2 import PropertyFilters

# Fields that exist on both PropertyFilters and the conversation_memory table.
# min_area/max_area/sort_by/sort_order are NOT persisted — they only apply
# to the current query, not the customer's remembered preferences.
MEMORY_FIELDS = [
    "city", "locality", "property_type", "listing_type",
    "min_bhk", "max_bhk", "min_price", "max_price",
    "furnishing", "builder", "society",
    "gym", "pool", "clubhouse", "garden", "lift",
    "power_backup", "pet_friendly", "air_conditioning",
]


def get_or_create_customer(chat_id, whatsapp_number=None, whatsapp_wid=None, sender_name=None):
    cursor.execute(
        "SELECT customer_id FROM customers WHERE chat_id = %s",
        (chat_id,)
    )
    row = cursor.fetchone()

    if row:
        cursor.execute(
            "UPDATE customers SET last_seen = NOW() WHERE customer_id = %s",
            (row["customer_id"],)
        )
        connection.commit()
        return row["customer_id"]

    cursor.execute(
        """
        INSERT INTO customers (chat_id, whatsapp_number, whatsapp_wid, sender_name, created_at, last_seen)
        VALUES (%s, %s, %s, %s, NOW(), NOW())
        RETURNING customer_id
        """,
        (chat_id, whatsapp_number, whatsapp_wid, sender_name)
    )
    customer_id = cursor.fetchone()["customer_id"]
    connection.commit()
    return customer_id


def save_chat_message(customer_id, message_id, message, sender_type,
                       webhook_type=None, message_type=None, status=None, timestamp=None):
    # message_id is expected to be unique per message (Green API's idMessage,
    # or a derived id for outbound bot messages).
    cursor.execute(
        "SELECT 1 FROM chat_history WHERE message_id = %s",
        (message_id,)
    )
    if cursor.fetchone():
        return False  # Message already exists, skip insertion

    cursor.execute(
        """
        INSERT INTO chat_history
            (message_id, customer_id, webhook_type, sender_type, message_type, message, status, timestamp, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
        """,
        (message_id, customer_id, webhook_type, sender_type, message_type, message, status, timestamp)
    )
    connection.commit()
    return True


def get_conversation_memory(customer_id) -> PropertyFilters:
    cursor.execute(
        "SELECT * FROM conversation_memory WHERE customer_id = %s",
        (customer_id,)
    )
    row = cursor.fetchone()

    if not row:
        return PropertyFilters()

    data = {field: row.get(field) for field in MEMORY_FIELDS}
    return PropertyFilters(**data)


def merge_filters(remembered: PropertyFilters, new: PropertyFilters) -> PropertyFilters:
    """New, explicitly-mentioned values override what's remembered.
    Anything the user didn't mention this turn falls back to memory."""
    merged = remembered.model_dump()

    for field in MEMORY_FIELDS:
        new_value = getattr(new, field)
        if new_value is not None:
            merged[field] = new_value

    # Per-query only, never remembered
    merged["min_area"] = new.min_area
    merged["max_area"] = new.max_area
    merged["sort_by"] = new.sort_by
    merged["sort_order"] = new.sort_order

    return PropertyFilters(**merged)


def save_conversation_memory(customer_id, filters: PropertyFilters):
    values = {field: getattr(filters, field) for field in MEMORY_FIELDS}

    cursor.execute(
        "SELECT 1 FROM conversation_memory WHERE customer_id = %s",
        (customer_id,)
    )
    exists = cursor.fetchone()

    if exists:
        set_clause = ", ".join([f"{col} = %s" for col in values.keys()])
        cursor.execute(
            f"UPDATE conversation_memory SET {set_clause}, updated_at = NOW() WHERE customer_id = %s",
            list(values.values()) + [customer_id]
        )
    else:
        columns = ", ".join(values.keys())
        placeholders = ", ".join(["%s"] * len(values))
        cursor.execute(
            f"""
            INSERT INTO conversation_memory (customer_id, {columns}, updated_at)
            VALUES (%s, {placeholders}, NOW())
            """,
            [customer_id] + list(values.values())
        )

    connection.commit()

def check_user_status(customer_id):
    cursor.execute(
        "SELECT COUNT(*) as cnt FROM chat_history WHERE customer_id = %s AND sender_type = 'customer'",
        (customer_id,)
    )
    total_count = cursor.fetchone()["cnt"]
    if total_count <= 1:
        return total_count, 0

    cursor.execute(
        """
        SELECT timestamp
        FROM chat_history
        WHERE customer_id = %s AND sender_type = 'customer'
        ORDER BY timestamp DESC
        LIMIT 2
        """,
        (customer_id,)
    )
    rows = cursor.fetchall()
    if len(rows) == 2:
        try:
            time_diff = int(rows[0]["timestamp"]) - int(rows[1]["timestamp"])
            return total_count, time_diff
        except (ValueError, TypeError):
            return total_count, 0
    return total_count, 0

def clear_user_data(customer_id):
    cursor.execute(
        "DELETE FROM conversation_memory WHERE customer_id = %s",(customer_id,)
    )
    cursor.execute(
        "DELETE FROM chat_history WHERE customer_id = %s",(customer_id,)
    )
    connection.commit()

def get_last_bot_message(customer_id):
    cursor.execute(
        """
        SELECT message FROM chat_history
        WHERE customer_id = %s AND sender_type = 'bot'
        ORDER BY timestamp DESC
        LIMIT 1
        """,
        (customer_id,)
    )
    row = cursor.fetchone()
    return row["message"] if row else ""

def get_recent_chat_history(customer_id, limit=6):
    cursor.execute(
        "SELECT sender_type, message FROM chat_history WHERE customer_id = %s ORDER BY timestamp DESC LIMIT %s",
        (customer_id, limit)
    )
    rows = cursor.fetchall()
    rows.reverse()
    
    history = ""
    for row in rows:
        sender = "👤 *Customer*" if row["sender_type"] == "customer" else "🤖 *Bot*"
        history += f"{sender}: {row['message']}\n\n"
        
    return history.strip()