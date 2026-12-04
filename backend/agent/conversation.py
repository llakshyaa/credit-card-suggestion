
import json

from agent.questions import get_next_question
from agent.llm import extract_user_profile, ask_gemini


def generate_agent_reply(state, extracted_data, question_data):
    """
    Ask Gemini to generate a natural conversational response.

    Python determines which information is still missing.
    Gemini decides how to communicate the next question.
    """

    profile = state["profile"]

    if question_data["is_complete"]:

        next_step = """
        All required profile information has been collected.
        Congratulate the user and tell them you are ready to
        find suitable credit cards.
        Do not ask another question.
        """

    else:

        next_step = f"""
        The next information we need is: {question_data['field']}.

        The suggested question is:
        {question_data['question']}

        Ask the user for this information naturally.
        You may rephrase the question to fit the conversation.
        Ask only ONE question.
        """

    # Keep recent conversation context
    recent_messages = state["messages"][-8:]

    prompt = f"""
You are CardWise, a friendly and intelligent AI credit card advisor
for users in India.

Your job is to have a natural conversation with users and understand
their credit card requirements.

IMPORTANT CONVERSATION RULES:

1. Speak naturally, like a real conversational AI assistant.
2. Acknowledge relevant information the user has shared.
3. Avoid sounding like a form or questionnaire.
4. Do not repeat questions whose answers are already available.
5. Ask only one relevant follow-up question at a time.
6. If the user has skipped something, respect that.
7. Never invent user information.
8. Never guarantee credit card approval.
9. Never ask for CVV, PIN, OTP or passwords.
10. Keep replies friendly, concise and professional.
11. Do not mention internal profile fields, Python or JSON.
12. Do not make up card benefits, fees or eligibility rules.

CURRENT USER PROFILE:
{json.dumps(profile, ensure_ascii=False)}

INFORMATION EXTRACTED FROM THE LATEST MESSAGE:
{json.dumps(extracted_data, ensure_ascii=False)}

RECENT CONVERSATION:
{json.dumps(recent_messages, ensure_ascii=False)}

NEXT STEP:
{next_step}

Write ONLY the message that CardWise should send to the user.
"""

    try:
        reply = ask_gemini(prompt)
        return reply.strip()

    except Exception as error:
        print("Gemini conversational reply error:", error)

        if question_data["is_complete"]:
            return (
                "Thanks! I have collected your requirements. "
                "Let me find suitable credit cards for you."
            )

        return question_data["question"]


def create_conversation(session_id):

    state = {
        "session_id": session_id,
        "messages": [],
        "profile": {},
        "current_question": None,
        "is_complete": False
    }

    question_data = get_next_question(state["profile"])

    state["current_question"] = question_data["field"]

    # Generate the opening message using Gemini
    reply = generate_agent_reply(
        state,
        {},
        question_data
    )

    state["messages"].append({
        "role": "assistant",
        "content": reply
    })

    return state

def submit_message(state, message):

    extracted_data = extract_user_profile(
        message,
        state["profile"],
        state["current_question"]
    )

    # Only update conversation after extraction succeeds
    state["messages"].append({
        "role": "user",
        "content": message
    })

    state["profile"].update(extracted_data)

    question_data = get_next_question(state["profile"])

    state["current_question"] = question_data["field"]
    state["is_complete"] = question_data["is_complete"]

    reply = generate_agent_reply(
        state,
        extracted_data,
        question_data
    )

    state["messages"].append({
        "role": "assistant",
        "content": reply
    })

    return {
        "reply": reply,
        "is_complete": state["is_complete"],
        "profile": state["profile"],
        "extracted_data": extracted_data
    }