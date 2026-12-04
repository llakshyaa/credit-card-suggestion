from typing import Optional, List, TypedDict, Union


class UserProfile(TypedDict, total=False):
    card_scope: str
    age: int
    employment_type: str
    monthly_income: float
    monthly_spend: float

    credit_score: Union[int, str]
    has_fd: Union[bool, str]
    existing_cards: Union[List[str], str]

    spending_categories: List[str]
    primary_priority: str
    max_annual_fee: Union[float, str]


class ConversationState(TypedDict):
    session_id: str
    messages: List[dict]
    profile: UserProfile
    current_question: Optional[str]
    is_complete: bool