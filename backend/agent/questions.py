import re

SKIPPED = "__skipped__"

NUMERIC_FIELDS = {"age", "monthly_income", "monthly_spend", "max_annual_fee", "credit_score"}

QUESTIONS = {
    "card_scope": {
        "question": "Are you looking for a credit card for personal use or business use?",
        "required": True,
    },
    "age": {
        "question": "What is your age?",
        "required": True,
    },
    "employment_type": {
        "question": "Are you salaried, self-employed, or a student?",
        "required": True,
    },
    # "monthly_income": {
    #     "question": "What is your approximate monthly income in INR?",
    #     "required": True,
    #     "condition": lambda p: p.get("employment_type") != "student",
    # },
    "credit_score": {
        "question": "Do you know your CIBIL or credit score? You can skip this if you don't know.",
        "required": False,
    },
    "has_fd": {
        "question": "Do you have a fixed deposit you could use as security for a card? (yes/no)",
        "required": False,
        "condition": lambda p: p.get("employment_type") == "student"
                               or p.get("credit_score") == SKIPPED,
    },
    # "existing_cards": {
    #     "question": "Do you already have any credit cards? If yes, which ones? You can skip this.",
    #     "required": False,
    # },
    "spending_categories": {
        "question": "Which categories do you spend most on? For example, shopping, food, travel, fuel or groceries.",
        "required": True,
    },
    "monthly_spend": {
        "question": "Roughly how much do you plan to spend on the card each month in INR?",
        "required": True,
    },
    "primary_priority": {
        "question": "What matters most to you: cashback, reward points, travel benefits, or low fees?",
        "required": True,
    },
    "max_annual_fee": {
        "question": "What is the maximum annual fee you are comfortable paying in INR? Enter 0 for a free card, or skip.",
        "required": False,
    },
}


def parse_number(value):
    """Turn '50k', '₹5,000', 'around 1.5 lakh' into a number. Returns None if it can't."""
    text = str(value).lower().replace(",", "").replace("₹", "").strip()
    match = re.search(r"\d+(\.\d+)?", text)
    if not match:
        return None
    number = float(match.group())
    if "lakh" in text or re.search(r"\d\s*l\b", text):
        number *= 100_000
    elif re.search(r"\d\s*k\b", text):
        number *= 1_000
    return int(number)


def get_next_question(profile):
    """Find the next unanswered question, required ones and optional ones alike."""
    for field, details in QUESTIONS.items():
        condition = details.get("condition")
        if condition and not condition(profile):
            continue

        if profile.get(field) is not None:
            continue

        return {
            "field": field,
            "question": details["question"],
            "required": details["required"],
            "is_complete": False,
        }

    return {
        "field": None,
        "question": "I have collected your basic requirements. Let me find suitable credit cards for you.",
        "required": False,
        "is_complete": True,
    }


def record_answer(profile, field, answer):
    """Save an answer. Skips are allowed only on optional questions."""
    if answer is None or str(answer).strip().lower() in ("", "skip", "don't know", "dont know"):
        if QUESTIONS[field]["required"]:
            return False  # re-ask
        profile[field] = SKIPPED
        return True

    if field in NUMERIC_FIELDS:
        number = parse_number(answer)
        if number is None:
            return False  # not a number, re-ask
        profile[field] = number
    else:
        profile[field] = answer
    return True