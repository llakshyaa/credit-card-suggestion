import re

from recommendation.eligibility import check_eligibility


# Keywords used to identify spending categories
CATEGORY_KEYWORDS = {
    "shopping": [
        "shopping", "online", "flipkart", "myntra",
        "amazon", "apparel", "department store"
    ],
    "food": [
        "food", "dining", "restaurant", "zomato",
        "swiggy", "eats", "food delivery"
    ],
    "travel": [
        "travel", "flight", "hotel", "air miles",
        "indigo", "bluchips", "lounge", "forex"
    ],
    "fuel": [
        "fuel", "petrol", "indianoil"
    ],
    "groceries": [
        "grocery", "groceries", "blinkit"
    ],
    "utilities": [
        "utility", "electricity", "bill payment", "recharge"
    ],
    "entertainment": [
        "movie", "movies", "bookmyshow", "sony liv",
        "entertainment", "pvr"
    ]
}

# Words a user might type that should map to a category above
CATEGORY_ALIASES = {
    "grocery": "groceries",
    "dining": "food",
    "restaurant": "food",
    "petrol": "fuel",
    "movies": "entertainment",
    "bills": "utilities",
}

PRIORITY_KEYWORDS = {
    "cashback": ["cashback"],
    "rewards": ["reward points", "rewards", "bluchips", "air miles"],
    "travel": ["travel", "lounge", "miles", "flight", "hotel"],
    "low_fees": []
}

LOW_FEE_LIMIT = 500  # cards at or below this annual fee count as "low fee"


def to_number(value, default=None):
    """
    Convert 5000, '5000', '₹5,000' to a number.
    Anything without digits (None, '__skipped__', 'Nil') returns default.
    """
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return value
    match = re.search(r"\d+(\.\d+)?", str(value).replace(",", ""))
    return float(match.group()) if match else default


def parse_categories(value):
    """Turn 'shopping, food and travel' (or a list) into ['shopping', 'food', 'travel']."""
    if not value or value == "__skipped__":
        return []

    if isinstance(value, list):
        text = " ".join(str(v) for v in value).lower()
    else:
        text = str(value).lower()

    found = []
    for category in CATEGORY_KEYWORDS:
        if category in text:
            found.append(category)

    for alias, category in CATEGORY_ALIASES.items():
        if alias in text and category not in found:
            found.append(category)

    return found


def normalize_priority(value):
    """Map free-text answers to one of the PRIORITY_KEYWORDS keys."""
    text = str(value or "").lower()

    if "cashback" in text:
        return "cashback"
    if "reward" in text or "points" in text:
        return "rewards"
    if "travel" in text:
        return "travel"
    if "fee" in text or "free" in text or "low" in text:
        return "low_fees"
    return ""


def get_benefit_list(card):
    """Return the card's benefits as a list of strings."""
    benefits = card.get("benefits")

    if not benefits:
        return []

    if isinstance(benefits, list):
        return [str(item) for item in benefits]

    return [str(benefits)]


def get_benefit_text(card):
    """Convert available benefits into searchable text."""
    return " ".join(get_benefit_list(card)).lower()


def rank_cards(cards, user, top_n=5):
    """
    Rank cards using spending preferences, priority and known fees.
    Only cards passing known eligibility checks are considered.
    """

    ranked_cards = []

    user_categories = parse_categories(user.get("spending_categories"))
    priority = normalize_priority(user.get("primary_priority"))
    max_annual_fee = to_number(user.get("max_annual_fee"))  # None if skipped/missing

    for card in cards:

        eligibility = check_eligibility(card, user)

        if not eligibility["eligible"]:
            continue

        benefit_list = get_benefit_list(card)
        benefit_text = get_benefit_text(card)

        score = 0
        matched_categories = []
        matched_benefits = []

        # 1. Match spending categories
        for category in user_categories:

            keywords = CATEGORY_KEYWORDS.get(category, [])

            if any(keyword in benefit_text for keyword in keywords):
                score += 3
                matched_categories.append(category)

        # 2. Match the user's main priority
        priority_keywords = PRIORITY_KEYWORDS.get(priority, [])

        priority_matches = [
            keyword for keyword in priority_keywords
            if keyword in benefit_text
        ]

        if priority_matches:
            score += 4

        # 3. Match annual fee preference
        annual_fee = to_number(card.get("annual_fee"))  # None if unknown, e.g. 'Nil' text

        fee_status = "unknown"

        if annual_fee is not None:
            if max_annual_fee is not None:
                if annual_fee <= max_annual_fee:
                    score += 2
                    fee_status = "within_budget"
                else:
                    score -= 2
                    fee_status = "above_budget"
            else:
                fee_status = "known"

            # Users who care about low fees get a bonus for cheap cards
            if priority == "low_fees" and annual_fee <= LOW_FEE_LIMIT:
                score += 4

        # 4. Keep actual benefit descriptions for explanations
        category_keywords = [
            keyword
            for category in matched_categories
            for keyword in CATEGORY_KEYWORDS.get(category, [])
        ]

        for benefit in benefit_list:
            benefit_lower = benefit.lower()
            if (
                any(keyword in benefit_lower for keyword in category_keywords)
                or any(keyword in benefit_lower for keyword in priority_matches)
            ):
                matched_benefits.append(benefit)

        ranked_cards.append({
            "card_name": card["card_name"],
            "bank_name": card["bank_name"],
            "score": score,
            "annual_fee": annual_fee,
            "fee_status": fee_status,
            "matched_categories": matched_categories,
            "matched_benefits": matched_benefits,
            "eligibility_status": eligibility["status"],
            "verification_needed": (
                not bool(benefit_text) or
                bool(eligibility["unknowns"]) or
                fee_status == "unknown"
            ),
            "unknowns": eligibility["unknowns"]
        })

    ranked_cards.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return ranked_cards[:top_n]