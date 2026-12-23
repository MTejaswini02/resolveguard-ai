from typing import TypedDict, Optional, Any


class SupportState(TypedDict, total=False):
    thread_id: str
    user_id: int
    message: str
    intent: str
    sentiment: str
    urgency_score: float
    needs_escalation: bool
    order_number: Optional[str]
    new_address: Optional[str]
    refund_amount: Optional[float]
    rag_context: Optional[str]
    action_taken: Optional[str]
    approval_required: bool
    approval_status: Optional[str]  # "approved" | "rejected"
    admin_reviewer: Optional[str]
    final_response: str
    metadata: dict[str, Any]