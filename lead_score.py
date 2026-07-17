from database import cursor, commit


def get_customer_id(chat_id):
    """
    Get customer_id using chat_id.
    """

    cursor.execute(
        """
        SELECT customer_id
        FROM customers
        WHERE chat_id=%s
        """,
        (chat_id,)
    )

    row = cursor.fetchone()

    if row is None:
        return None

    return row["customer_id"]


def calculate_lead_score(intent, filters):
    """
    Calculate lead score and return the reasons.
    """

    score = 0
    reasons = []

    if filters.city:
        score += 10
        reasons.append("City selected")

    if filters.locality:
        score += 10
        reasons.append("Locality selected")

    if filters.property_type:
        score += 5
        reasons.append("Property type specified")

    if filters.min_bhk:
        score += 10
        reasons.append("BHK specified")

    if filters.max_price:
        score += 15
        reasons.append("Budget specified")

    amenities = {
        "Gym": filters.gym,
        "Pool": filters.pool,
        "Clubhouse": getattr(filters, "clubhouse", None),
        "Garden": getattr(filters, "garden", None),
        "Lift": getattr(filters, "lift", None),
        "Power Backup": getattr(filters, "power_backup", None),
        "Pet Friendly": getattr(filters, "pet_friendly", None),
        "Air Conditioning": getattr(filters, "air_conditioning", None),
    }

    for name, value in amenities.items():
        if value:
            score += 5
            reasons.append(name)

    if intent.name == "BUY_PROPERTY":
        score += 20
        reasons.append("Buying intent")

    elif intent.name == "BOOK_VISIT":
        score += 40
        reasons.append("Requested site visit")

    elif intent.name == "CONTACT_AGENT":
        score += 50
        reasons.append("Requested agent contact")

    elif intent.name == "GREETING":
        score += 5
        reasons.append("Started conversation")

    score = min(score, 100)

    return score, ", ".join(reasons)


def get_stage(score):

    if score >= 80:
        return "Very Hot"

    elif score >= 60:
        return "Hot"

    elif score >= 40:
        return "Warm"

    elif score >= 20:
        return "Cold"

    return "New"


def save_lead_score(chat_id, score, reason):

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        return

    stage = get_stage(score)

    cursor.execute(
        """
        INSERT INTO lead_scores
        (
            customer_id,
            lead_score,
            stage,
            score_reason,
            last_updated
        )

        VALUES
        (
            %s,%s,%s,%s,NOW()
        )

        ON CONFLICT(customer_id)

        DO UPDATE SET

            lead_score = EXCLUDED.lead_score,
            stage = EXCLUDED.stage,
            score_reason = EXCLUDED.score_reason,
            last_updated = NOW()
        """,
        (
            customer_id,
            score,
            stage,
            reason
        )
    )

    commit()


def get_lead(chat_id):

    customer_id = get_customer_id(chat_id)

    if customer_id is None:
        return None

    cursor.execute(
        """
        SELECT *
        FROM lead_scores
        WHERE customer_id=%s
        """,
        (customer_id,)
    )

    return cursor.fetchone()