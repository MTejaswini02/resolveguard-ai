from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from backend.ai.llm import get_llm

SentimentLabel = Literal["positive", "neutral", "frustrated", "angry"]


class SentimentResult(BaseModel):
    sentiment: SentimentLabel = Field(description="Emotional tone of the customer.")
    urgency_score: float = Field(
        ge=0.0, le=1.0, description="0.0 = calm/routine, 1.0 = highly urgent/angry."
    )
    needs_escalation: bool = Field(
        description="True if the customer is angry or threatens churn/chargeback."
    )


SENTIMENT_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """Analyze the emotional tone and urgency of this e-commerce customer support message.
Set needs_escalation=True only when the customer is clearly angry, abusive, or threatening chargebacks/legal action."""
    ),
    ("human", "{message}"),
])


def analyze_sentiment(message: str) -> SentimentResult:
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(SentimentResult)
    chain = SENTIMENT_PROMPT | structured_llm
    return chain.invoke({"message": message})