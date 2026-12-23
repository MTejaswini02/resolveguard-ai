from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from backend.ai.llm import get_llm

IntentType = Literal[
    "policy_question",
    "order_status",
    "update_address",
    "cancel_order",
    "refund_request",
    "general_chat",
]


class IntentResult(BaseModel):
    intent: IntentType = Field(description="The primary intent of the customer message.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1.")
    reasoning: str = Field(description="Brief one-line reason for choosing this intent.")


INTENT_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an intent classifier for ResolveGuard AI, an e-commerce customer support system.
Classify the user's message into EXACTLY ONE of these intents:
- policy_question: Asking about return window, refund rules, delivery timelines, or warranty.
- order_status: Asking where an order is or checking order details.
- update_address: Requesting to change the delivery address for an order.
- cancel_order: Requesting to cancel a pending/unshipped order.
- refund_request: Asking for a refund or returning an item for money back.
- general_chat: Greetings, thanks, or anything outside the categories above."""
    ),
    ("human", "{message}"),
])


def classify_intent(message: str) -> IntentResult:
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(IntentResult)
    chain = INTENT_PROMPT | structured_llm
    return chain.invoke({"message": message})