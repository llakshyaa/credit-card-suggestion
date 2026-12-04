
import json
from pathlib import Path

# Locate the JSON file in the backend directory
DATA_FILE = Path(__file__).resolve().parents[1] / "credit_cards_100.json"


def load_cards():
    """Load all credit cards from the JSON dataset."""

    with DATA_FILE.open("r", encoding="utf-8") as file:
        cards = json.load(file)

    if not isinstance(cards, list):
        raise ValueError("Credit card dataset must contain a list.")

    return cards
