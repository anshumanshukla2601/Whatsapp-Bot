from database import cursor, commit


def get_customer_id(chat_id):
    """
    Get customer_id from chat_id.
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


def save_message(
    message_id,
    chat_id,
    webhook_type,
    sender_type,
    message_type,
    message,
    status=None,
    timestamp=None,
):
    """
    Save incoming or outgoing message.
    """

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        print("Customer not found.")
        return

    cursor.execute(
        """
        INSERT INTO chat_history
        (
            message_id,
            customer_id,
            webhook_type,
            sender_type,
            message_type,
            message,
            status,
            timestamp
        )
        VALUES
        (
            %s,%s,%s,%s,%s,%s,%s,%s
        )
        ON CONFLICT(message_id)
        DO NOTHING
        """,
        (
            message_id,
            customer_id,
            webhook_type,
            sender_type,
            message_type,
            message,
            status,
            timestamp,
        )
    )

    commit()


def get_recent_messages(chat_id, limit=10):
    """
    Return recent conversation.
    """

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        return []

    cursor.execute(
        """
        SELECT *
        FROM chat_history
        WHERE customer_id=%s
        ORDER BY created_at DESC
        LIMIT %s
        """,
        (
            customer_id,
            limit,
        )
    )

    return cursor.fetchall()