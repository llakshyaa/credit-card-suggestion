import os
import json
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from agent.questions import QUESTIONS, SKIPPED

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.7-flash-lite")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing. Check your .env file.")

client = genai.Client(api_key=API_KEY)


def ask_gemini(prompt: str) -> str:

    for attempt in range(3):

        try:

            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")

            return response.text

        except Exception as error:

            error_message = str(error)

            is_temporary = (
                "503" in error_message
                or "UNAVAILABLE" in error_message
                or "429" in error_message
                or "RESOURCE_EXHAUSTED" in error_message
            )

            if is_temporary and attempt < 2:

                wait_time = 2 ** (attempt + 1)

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

            else:
                raise

def extract_user_profile(
    message: str,
    existing_profile: dict,
    current_question: str = None
) -> dict:
    """
    Extract credit-card requirements from a natural-language message.
    Only return details provided in the new message.
    """

    question_details = QUESTIONS.get(current_question, {})
    current_question_required = question_details.get("required", True)

    prompt = f"""
You are an information extraction assistant for an Indian credit card advisor.

Extract information from the NEW MESSAGE only.

Existing user profile:
{json.dumps(existing_profile, ensure_ascii=False)}

Current question field:
{current_question}

Is the current question required?
{current_question_required}

New message:
{message}

Extract these fields when explicitly stated or clearly implied:

1. card_scope: "personal" or "business"
2. age: integer
3. employment_type: "salaried", "self-employed", "student", or "other"
4. monthly_income: numeric monthly income in INR
5. monthly_spend: numeric planned monthly credit card spending in INR
6. credit_score: integer, if explicitly provided
7. has_fd: true or false, if the user says whether they have a fixed deposit
8. existing_cards: list of existing credit card names
9. spending_categories: list containing relevant values from:
   ["shopping", "food", "travel", "fuel", "groceries",
    "utilities", "entertainment"]
10. primary_priority: "cashback", "rewards", "travel", or "low_fees"
11. max_annual_fee: numeric annual fee budget in INR

Rules:

- Extract information from the new message only.
- Do not invent missing information.
- Do not treat monthly spending as monthly income.
- Do not treat a desired credit score as the user's actual score.
- Normalize category names to the allowed values.
- If the user says they have no existing credit cards, return:
  "existing_cards": []
- If the user names existing cards, return their names as a list.
- For has_fd, use true for yes and false for no.
- Return only fields that the user has provided.

Optional question handling:
- The special skip value is "{SKIPPED}".
- If the user skips or says they do not know the CURRENT question,
  return that current field with the value "{SKIPPED}" only if it is optional.
- Never skip a required field.
- Do not mark unrelated fields as skipped.
- If the user says they do not know their CIBIL score, do not invent a score.
- If they also provide other information in the same message, extract it.

Return valid JSON only, without Markdown or explanations.
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty extraction response.")

    extracted = json.loads(response.text)

    allowed_fields = {
        "card_scope",
        "age",
        "employment_type",
        "monthly_income",
        "monthly_spend",
        "credit_score",
        "has_fd",
        "existing_cards",
        "spending_categories",
        "primary_priority",
        "max_annual_fee"
    }

    cleaned_data = {}

    for key, value in extracted.items():

        if key not in allowed_fields:
            continue

        # Only allow the skip marker for the current optional question.
        if value == SKIPPED:
            if key == current_question and not current_question_required:
                cleaned_data[key] = SKIPPED
            continue

        cleaned_data[key] = value

    return cleaned_data