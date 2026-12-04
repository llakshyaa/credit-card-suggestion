import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from database.connections import engine
from database.model import Base, CreditCard

DATA_FILE = Path(__file__).with_name("credit_cards_100.json")


def to_decimal(value):
    return Decimal(str(value)) if value is not None else None


def main():
    # Creates the credit_cards table if it does not already exist.
    Base.metadata.create_all(bind=engine)

    with DATA_FILE.open("r", encoding="utf-8") as file:
        cards = json.load(file)

    inserted = 0
    updated = 0

    with engine.begin() as connection:
        for item in cards:
            values = dict(item)
            values["joining_fee"] = to_decimal(values.get("joining_fee"))
            values["annual_fee"] = to_decimal(values.get("annual_fee"))
            values["min_monthly_income"] = to_decimal(values.get("min_monthly_income"))
            values["forex_markup_percent"] = to_decimal(values.get("forex_markup_percent"))
            verified = values.get("last_verified")
            values["last_verified"] = date.fromisoformat(verified) if verified else None

            existing_id = connection.execute(
                select(CreditCard.id).where(
                    CreditCard.bank_name == values["bank_name"],
                    CreditCard.card_name == values["card_name"],
                )
            ).scalar_one_or_none()

            if existing_id is None:
                connection.execute(CreditCard.__table__.insert().values(**values))
                inserted += 1
            else:
                connection.execute(
                    CreditCard.__table__.update()
                    .where(CreditCard.id == existing_id)
                    .values(**values)
                )
                updated += 1

    print(f"Seed completed. Inserted: {inserted}; updated: {updated}; total in file: {len(cards)}")


if __name__ == "__main__":
    main()
