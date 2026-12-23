from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: int = 1
    thread_id: Optional[str] = None
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    thread_id: str
    paused_for_approval: bool
    intent: Optional[str] = None
    sentiment: Optional[str] = None
    response: str


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    reviewer: str = "Jesly Admin"


class ApprovalDecisionResponse(BaseModel):
    thread_id: str
    decision: str
    response: str


class OrderOut(BaseModel):
    id: int
    user_id: int
    order_number: str
    status: str
    total_amount: float
    delivery_address: str
    created_at: datetime

    class Config:
        from_attributes = True


class PendingApprovalOut(BaseModel):
    id: int
    order_id: int
    thread_id: str
    amount: float
    reason: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class TicketOut(BaseModel):
    id: int
    user_id: int
    order_id: Optional[int]
    thread_id: str
    issue_summary: str
    sentiment: str
    priority: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class AuditLogOut(BaseModel):
    id: int
    thread_id: str
    actor: str
    action: str
    details: Optional[dict[str, Any]]
    created_at: datetime

class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    price: float
    warranty_months: int

    class Config:
        from_attributes = True


class CreateOrderRequest(BaseModel):
    user_id: int
    product_id: int
    quantity: int = Field(1, ge=1, le=10)
    delivery_address: str = Field(..., min_length=5)

    class Config:
        from_attributes = True