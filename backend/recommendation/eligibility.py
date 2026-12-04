
import re


def to_number(value, default=None):
    """Convert numeric values and numeric strings into numbers."""
    if isinstance(value, bool):
        return default

    if isinstance(value, (int, float)):
        return value

    if value is None or value == "__skipped__":
        return default

    match = re.search(r"\d+(\.\d+)?", str(value).replace(",", ""))

    return float(match.group()) if match else default


def check_eligibility(card, user):
    """
    Exclude cards that violate known requirements.
    Missing requirements are flagged for verification.

    eligible=True means the card has not failed any known check.
    It does NOT mean bank approval is guaranteed.
    """

    unknowns = []

    # 1. Personal / Business scope
    user_scope = user.get("card_scope")
    card_scope = card.get("card_scope")

    if user_scope and user_scope != "__skipped__":

        if not card_scope:
            unknowns.append("Card scope is not available.")

        elif str(card_scope).strip().lower() != str(user_scope).strip().lower():
            return {
                "eligible": False,
                "status": "not_match",
                "reasons": ["Card scope does not match."],
                "unknowns": []
            }

    # 2. Age
    age = to_number(user.get("age"))
    min_age = to_number(card.get("min_age"))
    max_age = to_number(card.get("max_age"))

    if min_age is None:
        unknowns.append("Minimum age requirement is not listed.")
    elif age is None:
        unknowns.append("User age is not available.")
    elif age < min_age:
        return {
            "eligible": False,
            "status": "not_match",
            "reasons": ["User is below the minimum age."],
            "unknowns": unknowns
        }

    if max_age is None:
        unknowns.append("Maximum age requirement is not listed.")
    elif age is None:
        unknowns.append("User age is not available.")
    elif age > max_age:
        return {
            "eligible": False,
            "status": "not_match",
            "reasons": ["User exceeds the maximum age."],
            "unknowns": unknowns
        }

    # 3. Monthly income
    income = to_number(user.get("monthly_income"))
    min_income = to_number(card.get("min_monthly_income"))

    if min_income is None:
        unknowns.append("Minimum income requirement is not listed.")
    elif income is None:
        unknowns.append("User income is not available.")
    elif income < min_income:
        return {
            "eligible": False,
            "status": "not_match",
            "reasons": ["Monthly income is below the listed requirement."],
            "unknowns": unknowns
        }

    # 4. Credit score
    credit_score = to_number(user.get("credit_score"))
    min_score = to_number(card.get("min_credit_score"))

    if min_score is None:
        unknowns.append("Minimum credit score requirement is not listed.")
    elif credit_score is None:
        unknowns.append("User credit score is not available.")
    elif credit_score < min_score:
        return {
            "eligible": False,
            "status": "not_match",
            "reasons": ["Credit score is below the listed requirement."],
            "unknowns": unknowns
        }

    return {
        "eligible": True,
        "status": "needs_verification" if unknowns else "likely_match",
        "reasons": [],
        "unknowns": unknowns
    }
