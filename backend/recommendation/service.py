
from recommendation.loader import load_cards
from recommendation.ranking import rank_cards


def get_recommendations(user_profile, top_n=5):
    """
    Load the credit card dataset and return ranked recommendations.
    """

    cards = load_cards()

    recommendations = rank_cards(
        cards=cards,
        user=user_profile,
        top_n=top_n
    )

    return recommendations
