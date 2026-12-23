import re
from typing import Optional
from backend.database.connection import SessionLocal
from backend.database.models import Order, RefundRequest, Ticket, AuditLog


def extract_order_number(text: str) -> Optional[str]:
    """Extracts order numbers like ORD-1001 from free text."""
    match = re.search(r"\bORD-\d{3,6}\b", text.upper())
    return match.group(0) if match else None


def log_audit(thread_id: str, action: str, details: dict, actor: str = "ai_agent"):
    """Records every agent/human decision in PostgreSQL for full observability."""
    db = SessionLocal()
    try:
        entry = AuditLog(
            thread_id=thread_id,
            actor=actor,
            action=action,
            details=details,
        )
        db.add(entry)
        db.commit()
    finally:
        db.close()


def get_order_details(order_number: str) -> Optional[dict]:
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.order_number == order_number.upper()).first()
        if not order:
            return None
        return {
            "id": order.id,
            "order_number": order.order_number,
            "user_id": order.user_id,
            "status": order.status,
            "created_at": order.created_at,
            "total_amount": float(order.total_amount),
            "delivery_address": order.delivery_address,
        }
    finally:
        db.close()


def update_order_address(order_number: str, new_address: str, thread_id: str) -> tuple[bool, str]:
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.order_number == order_number.upper()).first()
        if not order:
            return False, f"Order {order_number} was not found."
        if order.status != "pending":
            return False, f"Order {order_number} is already '{order.status}'. Delivery address can only be changed while pending."

        old_address = order.delivery_address
        order.delivery_address = new_address
        db.commit()

        log_audit(
            thread_id=thread_id,
            action="update_address",
            details={"order_number": order_number, "old_address": old_address, "new_address": new_address},
        )
        return True, f"Updated delivery address for {order_number} to: {new_address}"
    finally:
        db.close()


def cancel_pending_order(order_number: str, thread_id: str) -> tuple[bool, str]:
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.order_number == order_number.upper()).first()
        if not order:
            return False, f"Order {order_number} was not found."
        if order.status != "pending":
            return False, f"Order {order_number} cannot be cancelled because its status is '{order.status}'."

        order.status = "cancelled"
        db.commit()

        log_audit(
            thread_id=thread_id,
            action="cancel_order",
            details={"order_number": order_number, "previous_status": "pending"},
        )
        return True, f"Order {order_number} has been cancelled successfully."
    finally:
        db.close()


def create_refund_record(order_id: int, thread_id: str, amount: float, reason: str, status: str) -> int:
    db = SessionLocal()
    try:
        req = RefundRequest(
            order_id=order_id,
            thread_id=thread_id,
            amount=amount,
            reason=reason,
            status=status,
        )
        db.add(req)
        db.commit()
        db.refresh(req)
        return req.id
    finally:
        db.close()


def finalize_refund(order_number: str, thread_id: str, decision: str, reviewer: str = "ai_agent"):
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.order_number == order_number.upper()).first()
        reqs = (
            db.query(RefundRequest)
            .filter(
                RefundRequest.thread_id == thread_id,
                RefundRequest.status == "pending_approval",
            )
            .all()
        )
        for req in reqs:
            req.status = "approved" if decision == "approved" else "rejected"
            req.reviewed_by = reviewer

        if order and decision == "approved":
            order.status = "refunded"
        db.commit()

        log_audit(
            thread_id=thread_id,
            actor="human_admin" if reviewer != "ai_agent" else "ai_agent",
            action=f"refund_{decision}",
            details={"order_number": order_number, "reviewer": reviewer},
        )
    finally:
        db.close()
        
def create_escalation_ticket(user_id: int, thread_id: str, summary: str, sentiment: str, order_id: Optional[int] = None):
    db = SessionLocal()
    try:
        ticket = Ticket(
            user_id=user_id,
            order_id=order_id,
            thread_id=thread_id,
            issue_summary=summary,
            sentiment=sentiment,
            priority="high",
            status="escalated",
        )
        db.add(ticket)
        db.commit()

        log_audit(
            thread_id=thread_id,
            action="escalation_ticket_created",
            details={"sentiment": sentiment, "priority": "high", "summary": summary},
        )
    finally:
        db.close()