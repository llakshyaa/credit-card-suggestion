import html
import textwrap

import streamlit as st

from agent.conversation import create_conversation, submit_message
from recommendation.loader import load_cards
from recommendation.ranking import rank_cards


SKIPPED = "__skipped__"


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="CardWise | AI Credit Card Advisor",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ==================================================
# HTML HELPER
# Markdown ends an HTML block at a blank line and turns
# lines indented by 4+ spaces into a code block. This helper
# strips indentation and blank lines before rendering.
# ==================================================

def render_html(markup):
    lines = [line.strip() for line in textwrap.dedent(markup).splitlines()]
    st.markdown("\n".join(line for line in lines if line), unsafe_allow_html=True)


# ==================================================
# CUSTOM CSS
# ==================================================

render_html("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 10% 5%, #172554 0%, transparent 30%),
        radial-gradient(circle at 90% 20%, #172554 0%, transparent 25%),
        #080d1a;
    color: #f8fafc;
}

section[data-testid="stSidebar"] {
    display: none !important;
}

button[data-testid="collapsedControl"] {
    display: none !important;
}

.block-container {
    max-width: 1100px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

.hero {
    padding: 38px;
    border-radius: 22px;
    background: linear-gradient(120deg, #111d38, #172554);
    border: 1px solid rgba(148, 163, 184, 0.16);
    margin-bottom: 25px;
}

.hero-tag {
    display: inline-block;
    background: rgba(59, 130, 246, 0.15);
    color: #93c5fd;
    border: 1px solid rgba(96, 165, 250, 0.3);
    border-radius: 30px;
    padding: 7px 13px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.4px;
}

.hero h1 {
    color: #ffffff;
    font-size: 43px;
    font-weight: 800;
    margin-top: 18px;
    margin-bottom: 10px;
}

.hero p {
    color: #b8c5dc;
    font-size: 16px;
    line-height: 1.7;
    max-width: 650px;
}

.stats {
    display: flex;
    gap: 14px;
    margin: 20px 0 30px 0;
}

.stat-card {
    flex: 1;
    padding: 19px;
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid #26334d;
}

.stat-value {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
}

.stat-label {
    font-size: 12px;
    color: #94a3b8;
    margin-top: 5px;
}

.chat-heading {
    font-size: 23px;
    font-weight: 750;
    color: #f8fafc;
}

.chat-subheading {
    color: #94a3b8;
    font-size: 13px;
    margin-bottom: 20px;
}

[data-testid="stChatMessage"] {
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid #26334d;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 12px;
}

[data-testid="stChatInput"] {
    border: 1px solid #334155;
    border-radius: 14px;
}

.stButton > button {
    border-radius: 10px;
    border: 1px solid #334155;
    background: #172554;
    color: white;
    font-weight: 600;
    padding: 9px 18px;
}

.stButton > button:hover {
    border-color: #60a5fa;
    color: #93c5fd;
}

div[data-testid="stExpander"] {
    border: 1px solid #26334d;
    border-radius: 12px;
    background: rgba(15, 23, 42, 0.6);
}

.recommendation-card {
    background: linear-gradient(145deg, #111d38, #0f172a);
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 22px;
    margin: 14px 0;
}

.card-name {
    font-size: 20px;
    font-weight: 800;
    color: #ffffff;
}

.card-bank {
    color: #93c5fd;
    font-size: 13px;
    margin-top: 5px;
}

.card-reason {
    color: #cbd5e1;
    font-size: 14px;
    line-height: 1.6;
    margin-top: 13px;
}

.card-reason ul {
    margin: 6px 0 0 18px;
    padding: 0;
}

.section-title {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
    margin-top: 25px;
}

.footer {
    text-align: center;
    color: #64748b;
    font-size: 12px;
    line-height: 1.8;
}

</style>
""")


# ==================================================
# LOAD CREDIT CARD DATA
# ==================================================

@st.cache_data
def get_cards():
    return load_cards()


try:
    cards = get_cards()
except Exception as error:
    st.error(f"Unable to load credit card dataset: {error}")
    st.stop()


def get_bank(card):
    return card.get("bank_name") or card.get("bank") or card.get("issuer")


bank_count = len({get_bank(card) for card in cards if get_bank(card)})


# ==================================================
# SESSION STATE
# ==================================================

if "conversation" not in st.session_state:
    st.session_state.conversation = create_conversation("cardwise-session")

state = st.session_state.conversation


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def restart_conversation():
    st.session_state.conversation = create_conversation("cardwise-session")
    st.rerun()


def format_value(value):
    if value == SKIPPED:
        return "Skipped"

    if isinstance(value, list):
        return ", ".join(str(item) for item in value)

    if isinstance(value, bool):
        return "Yes" if value else "No"

    return str(value)


def display_recommendations(profile):

    try:
        recommendations = rank_cards(cards, profile, top_n=5)

        render_html('<div class="section-title">Your Recommended Credit Cards</div>')

        if not recommendations:
            st.warning(
                "No suitable cards were found in the current dataset. "
                "Consider reviewing your requirements."
            )
            return

        st.caption(
            "These recommendations are based on the available dataset. "
            "They do not guarantee bank approval."
        )

        for index, item in enumerate(recommendations, start=1):

            name = html.escape(str(item.get("card_name") or "Credit Card"))
            bank = html.escape(str(item.get("bank_name") or "Bank not specified"))

            fee = item.get("annual_fee")
            fee_text = (
                f"₹{fee:,.0f}" if isinstance(fee, (int, float)) else "Not available"
            )

            categories = item.get("matched_categories") or []
            benefits = item.get("matched_benefits") or []

            if benefits:
                items_html = "".join(
                    f"<li>{html.escape(str(b))}</li>" for b in benefits
                )
                reasons_block = f"<ul>{items_html}</ul>"
            else:
                reasons_block = "<br>Review the card's benefits and eligibility."

            category_line = (
                "<div class='card-reason'><b>Matches your spending on:</b> "
                f"{html.escape(', '.join(categories))}</div>"
                if categories else ""
            )

            status = (
                "Likely match"
                if item.get("eligibility_status") == "likely_match"
                else "Needs verification"
            )

            render_html(f"""
            <div class="recommendation-card">
                <div class="card-name">{index}. {name}</div>
                <div class="card-bank">{bank} · {status}</div>
                <div class="card-reason"><b>Annual fee:</b> {fee_text}</div>
                {category_line}
                <div class="card-reason"><b>Why this card may suit you:</b>{reasons_block}</div>
            </div>
            """)

            if item.get("unknowns"):
                with st.expander(f"What we couldn't check for {item.get('card_name')}"):
                    for note in item["unknowns"]:
                        st.markdown(f"- {note}")

    except Exception as error:
        st.error(f"Recommendation error: {error}")


# ==================================================
# HERO SECTION
# ==================================================

render_html("""
<div class="hero">
    <div class="hero-tag">SMART CREDIT CARD DISCOVERY</div>
    <h1>Find your perfect credit card.</h1>
    <p>Your spending habits are unique. Chat with CardWise and discover credit cards
    that align with your lifestyle and financial needs.</p>
</div>
""")


# ==================================================
# STATISTICS SECTION
# ==================================================

render_html(f"""
<div class="stats">
    <div class="stat-card">
        <div class="stat-value">{len(cards)}+</div>
        <div class="stat-label">Credit Cards</div>
    </div>
    <div class="stat-card">
        <div class="stat-value">{bank_count}+</div>
        <div class="stat-label">Banks / Issuers</div>
    </div>
    <div class="stat-card">
        <div class="stat-value">AI</div>
        <div class="stat-label">Conversational Advisor</div>
    </div>
</div>
""")


# ==================================================
# CHAT HEADER
# ==================================================

header_col, button_col = st.columns([5, 1])

with header_col:
    render_html('<div class="chat-heading">💬 Chat with CardWise</div>')
    render_html(
        '<div class="chat-subheading">Tell me about your financial needs. '
        'I will ask relevant questions and help you discover suitable cards.</div>'
    )

with button_col:
    if st.button("↻ Restart", use_container_width=True):
        restart_conversation()


# ==================================================
# USER PROFILE
# ==================================================

profile = state.get("profile", {})

with st.expander("👤 Your collected preferences"):

    if not profile:
        st.caption("Your preferences will appear here as we chat.")
    else:
        for field, value in profile.items():
            st.write(
                f"**{field.replace('_', ' ').title()}:** {format_value(value)}"
            )


# ==================================================
# CHAT HISTORY
# ==================================================

for message in state["messages"]:

    role = message["role"]
    avatar = "💳" if role == "assistant" else "👤"

    with st.chat_message(role, avatar=avatar):
        st.markdown(message["content"])


# ==================================================
# CHAT INPUT
# ==================================================

if not state["is_complete"]:

    user_message = st.chat_input(
        "Message CardWise... Tell me about your requirements."
    )

    if user_message:

        try:
            with st.spinner("CardWise is thinking..."):
                submit_message(state, user_message)

            st.rerun()

        except Exception as error:
            st.error(
                "CardWise couldn't process your message right now. "
                "This may be a temporary Gemini API issue."
            )

            with st.expander("Technical details"):
                st.code(str(error))


# ==================================================
# RECOMMENDATIONS
# ==================================================

if state["is_complete"]:

    st.success(
        "Your requirements have been collected! "
        "Here are your matching credit cards."
    )

    st.divider()

    display_recommendations(state["profile"])


# ==================================================
# FOOTER
# ==================================================

st.divider()

render_html("""
<div class="footer">
    <b>CardWise AI</b> · Credit Card Discovery Assistant<br>
    Recommendations are informational and do not guarantee approval.
    Verify fees, benefits and eligibility with the issuing bank.
</div>
""")