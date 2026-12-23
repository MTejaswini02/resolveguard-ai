import uuid
from typing import List
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.connection import get_db
from backend.database.models import (
    User,
    Product,
    Order,
    OrderItem,
    RefundRequest,
    Ticket,
    ChatHistory,
    AuditLog,
)
from backend.schemas.api_schemas import (
    ChatRequest,
    ChatResponse,
    ApprovalDecisionRequest,
    ApprovalDecisionResponse,
    OrderOut,
    PendingApprovalOut,
    TicketOut,
    AuditLogOut,
    ProductOut,
    CreateOrderRequest,
)
from backend.workflow.graph import run_support_agent, resume_approval

app = FastAPI(
    title=settings.app_name,
    description="Autonomous Customer Support & Operations Backend with RAG, Tool Calling, and LangGraph Human-in-the-Loop Approvals.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {"status": "ok", "app": settings.app_name, "provider": settings.llm_provider}


@app.get("/users")
def list_users(db: Session = Depends(get_db)):
    return [
        {"id": u.id, "name": u.name, "email": u.email, "role": u.role}
        for u in db.query(User).order_by(User.id).all()
    ]


@app.get("/orders", response_model=List[OrderOut])
def list_orders(user_id: int = None, db: Session = Depends(get_db)):
    query = db.query(Order)
    if user_id is not None:
        query = query.filter(Order.user_id == user_id)
    return query.order_by(Order.id).all()


@app.post("/chat", response_model=ChatResponse)
def chat_with_agent(payload: ChatRequest, db: Session = Depends(get_db)):
    thread_id = payload.thread_id or f"thread-{uuid.uuid4().hex[:8]}"

    # Save customer message
    db.add(
        ChatHistory(
            thread_id=thread_id,
            user_id=payload.user_id,
            role="user",
            message=payload.message,
        )
    )
    db.commit()

    # Run LangGraph workflow
    result = run_support_agent(
        thread_id=thread_id,
        user_id=payload.user_id,
        message=payload.message,
    )

    # Save agent reply
    db.add(
        ChatHistory(
            thread_id=thread_id,
            user_id=payload.user_id,
            role="assistant",
            message=result["response"],
            intent=result.get("intent"),
            sentiment=result.get("sentiment"),
        )
    )
    db.commit()

    return ChatResponse(**result)


@app.get("/approvals/pending", response_model=List[PendingApprovalOut])
def get_pending_approvals(db: Session = Depends(get_db)):
    return (
        db.query(RefundRequest)
        .filter(RefundRequest.status == "pending_approval")
        .order_by(RefundRequest.created_at.desc())
        .all()
    )


@app.post("/approvals/{thread_id}/decision", response_model=ApprovalDecisionResponse)
def submit_approval_decision(
    thread_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
):
    pending = (
        db.query(RefundRequest)
        .filter(RefundRequest.thread_id == thread_id, RefundRequest.status == "pending_approval")
        .first()
    )
    if not pending:
        raise HTTPException(
            status_code=404,
            detail=f"No pending approval found for thread_id '{thread_id}'.",
        )

    result = resume_approval(
        thread_id=thread_id,
        decision=payload.decision,
        reviewer=payload.reviewer,
    )

    # Record admin decision in chat history so customer sees the update
    order = db.query(Order).filter(Order.id == pending.order_id).first()
    if order:
        db.add(
            ChatHistory(
                thread_id=thread_id,
                user_id=order.user_id,
                role="assistant",
                message=result["response"],
                intent="refund_request",
            )
        )
        db.commit()

    return ApprovalDecisionResponse(**result)


@app.get("/tickets", response_model=List[TicketOut])
def list_tickets(db: Session = Depends(get_db)):
    return db.query(Ticket).order_by(Ticket.created_at.desc()).all()


@app.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(limit: int = 50, db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()

@app.get("/products", response_model=List[ProductOut])
def list_products(db: Session = Depends(get_db)):
    return db.query(Product).order_by(Product.id).all()


@app.post("/orders", response_model=OrderOut)
def create_order(payload: CreateOrderRequest, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    count = db.query(Order).count() + 1001
    order_number = f"ORD-{count}"
    total_amount = float(product.price) * payload.quantity

    order = Order(
        user_id=payload.user_id,
        order_number=order_number,
        status="pending",
        total_amount=total_amount,
        delivery_address=payload.delivery_address,
    )
    db.add(order)
    db.flush()

    db.add(OrderItem(
        order_id=order.id,
        product_id=product.id,
        quantity=payload.quantity,
        unit_price=product.price,
    ))
    db.commit()
    db.refresh(order)
    return order

@app.get("/chat/{user_id}")
def get_user_chat_history(user_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(ChatHistory)
        .filter(ChatHistory.user_id == user_id)
        .order_by(ChatHistory.created_at.asc())
        .all()
    )
    return [
        {
            "role": r.role,
            "content": r.message,
            "intent": r.intent,
            "sentiment": r.sentiment,
            "thread_id": r.thread_id,
        }
        for r in rows
    ]

@app.delete("/chat/{user_id}")
def clear_chat_history(user_id: int, db: Session = Depends(get_db)):
    db.query(ChatHistory).filter(ChatHistory.user_id == user_id).delete()
    db.commit()
    return {"status": "cleared"}