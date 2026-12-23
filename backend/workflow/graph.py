import datetime
import psycopg
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import interrupt, Command
from langchain_core.prompts import ChatPromptTemplate

from backend.config import settings
from backend.ai.llm import get_llm
from backend.ai.intent import classify_intent
from backend.ai.sentiment import analyze_sentiment
from backend.rag.vector_store import get_retriever
from backend.workflow.state import SupportState
from backend.workflow.tools import (
    extract_order_number,
    log_audit,
    get_order_details,
    update_order_address,
    cancel_pending_order,
    create_refund_record,
    finalize_refund,
    create_escalation_ticket,
)

METRO_CITIES = {
    "hyderabad",
    "bengaluru",
    "bangalore",
    "mumbai",
    "delhi",
    "chennai",
    "kolkata",
}


def estimate_delivery_window(order: dict) -> str:
    """Calculates an estimated delivery window from delivery_policy.pdf rules."""
    status = order["status"].lower()
    if status == "delivered":
        return "Already delivered."
    if status == "cancelled":
        return "Order was cancelled — no delivery scheduled."
    if status == "refunded":
        return "Order was refunded — no delivery scheduled."

    addr_lower = order["delivery_address"].lower()
    is_metro = any(city in addr_lower for city in METRO_CITIES)
    min_days, max_days = (2, 4) if is_metro else (4, 7)

    created = order.get("created_at") or datetime.datetime.utcnow()
    eta_start = (created + datetime.timedelta(days=min_days)).strftime("%b %d")
    eta_end = (created + datetime.timedelta(days=max_days)).strftime("%b %d")
    tier = "Metro city" if is_metro else "Standard city"
    return f"{eta_start} – {eta_end} ({min_days}–{max_days} business days, {tier} rate)"


def analyze_message_node(state: SupportState) -> dict:
    message = state["message"]
    intent_res = classify_intent(message)
    sentiment_res = analyze_sentiment(message)
    order_number = extract_order_number(message)

    log_audit(
        thread_id=state["thread_id"],
        action="message_analyzed",
        details={
            "intent": intent_res.intent,
            "confidence": intent_res.confidence,
            "sentiment": sentiment_res.sentiment,
            "urgency_score": sentiment_res.urgency_score,
            "needs_escalation": sentiment_res.needs_escalation,
            "order_number": order_number,
        },
    )

    # Auto-escalate angry/urgent messages to the tickets queue
    if sentiment_res.needs_escalation:
        order = get_order_details(order_number) if order_number else None
        create_escalation_ticket(
            user_id=state["user_id"],
            thread_id=state["thread_id"],
            summary=message[:200],
            sentiment=sentiment_res.sentiment,
            order_id=order["id"] if order else None,
        )

    return {
        "intent": intent_res.intent,
        "sentiment": sentiment_res.sentiment,
        "urgency_score": sentiment_res.urgency_score,
        "needs_escalation": sentiment_res.needs_escalation,
        "order_number": order_number,
    }


def policy_rag_node(state: SupportState) -> dict:
    retriever = get_retriever(k=3)
    docs = retriever.invoke(state["message"])
    context = "\n\n".join(
        [f"[{d.metadata.get('source_file', 'policy')}] {d.page_content}" for d in docs]
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are ResolveGuard AI support. Answer concisely using ONLY the provided policy context. "
            "If the context does not contain the answer, say you will check with a specialist.\n\nContext:\n{context}",
        ),
        ("human", "{question}"),
    ])
    llm = get_llm(temperature=0.0)
    reply = (prompt | llm).invoke({"context": context, "question": state["message"]}).content

    log_audit(
        thread_id=state["thread_id"],
        action="rag_policy_answered",
        details={"sources": list({d.metadata.get("source_file") for d in docs})},
    )
    return {"rag_context": context, "final_response": reply}


def order_status_node(state: SupportState) -> dict:
    order_number = state.get("order_number")
    if not order_number:
        return {
            "final_response": (
                "Please share your order number (for example, ORD-1001) "
                "so I can check its status and estimated delivery date."
            )
        }

    order = get_order_details(order_number)
    if not order:
        return {"final_response": f"I couldn't find an order with number {order_number}."}

    eta_text = estimate_delivery_window(order)

    log_audit(
        thread_id=state["thread_id"],
        action="check_order_status",
        details={
            "order_number": order_number,
            "status": order["status"],
            "estimated_delivery": eta_text,
        },
    )
    return {
        "action_taken": "checked_order_status",
        "final_response": (
            f"Order **{order['order_number']}** is currently **{order['status']}**.\n"
            f"- **Estimated Delivery:** {eta_text}\n"
            f"- **Total:** ₹{order['total_amount']:.2f}\n"
            f"- **Delivery Address:** {order['delivery_address']}"
        ),
    }


def update_address_node(state: SupportState) -> dict:
    order_number = state.get("order_number")
    if not order_number:
        return {"final_response": "Please include your order number (e.g., ORD-1001) along with the new delivery address."}

    # Extract clean address using LLM
    llm = get_llm(temperature=0.0)
    extract_prompt = ChatPromptTemplate.from_messages([
        ("system", "Extract only the new delivery address from this message. Return just the address string."),
        ("human", "{message}"),
    ])
    new_address = (extract_prompt | llm).invoke({"message": state["message"]}).content.strip()

    ok, msg = update_order_address(order_number, new_address, state["thread_id"])
    return {"action_taken": "update_address" if ok else "update_address_failed", "final_response": msg}


def cancel_order_node(state: SupportState) -> dict:
    order_number = state.get("order_number")
    if not order_number:
        return {"final_response": "Please provide your order number (e.g., ORD-1001) so I can cancel it."}

    ok, msg = cancel_pending_order(order_number, state["thread_id"])
    return {"action_taken": "cancel_order" if ok else "cancel_order_failed", "final_response": msg}


def refund_node(state: SupportState) -> dict:
    order_number = state.get("order_number")
    if not order_number:
        return {"final_response": "Please share your order number (e.g., ORD-1002 or ORD-1003) so I can process your refund."}

    order = get_order_details(order_number)
    if not order:
        return {"final_response": f"Order {order_number} was not found."}

    amount = order["total_amount"]

    # Path A: Safe Auto-Refund (<= ₹2,000)
    if amount <= settings.auto_refund_limit_inr:
        create_refund_record(
            order_id=order["id"],
            thread_id=state["thread_id"],
            amount=amount,
            reason=state["message"],
            status="auto_approved",
        )
        finalize_refund(order_number, state["thread_id"], decision="approved", reviewer="ai_agent")
        return {
            "refund_amount": amount,
            "approval_required": False,
            "action_taken": "auto_refund_approved",
            "final_response": (
                f"Your refund of **₹{amount:.2f}** for **{order_number}** is within our automated limit "
                f"(≤ ₹{settings.auto_refund_limit_inr:.0f}) and has been **auto-approved**! "
                "The amount will be initiated to your original payment method within 24 hours."
            ),
        }

    # Path B: Risky Refund (> ₹2,000) -> Human-in-the-Loop interrupt()
    create_refund_record(
        order_id=order["id"],
        thread_id=state["thread_id"],
        amount=amount,
        reason=state["message"],
        status="pending_approval",
    )
    log_audit(
        thread_id=state["thread_id"],
        action="refund_paused_for_human_approval",
        details={"order_number": order_number, "amount": amount},
    )

    # Graph pauses here and persists state to PostgreSQL until admin resumes
    admin_decision = interrupt({
        "type": "refund_approval",
        "thread_id": state["thread_id"],
        "order_number": order_number,
        "amount": amount,
        "reason": state["message"],
    })

    decision = admin_decision.get("decision", "rejected")
    reviewer = admin_decision.get("reviewer", "admin")
    finalize_refund(order_number, state["thread_id"], decision=decision, reviewer=reviewer)

    if decision == "approved":
        reply = (
            f"Good news! Your refund of **₹{amount:.2f}** for **{order_number}** has been "
            f"**approved** by {reviewer}. It will be initiated within 24 hours."
        )
    else:
        reply = (
            f"Your refund request of **₹{amount:.2f}** for **{order_number}** was **rejected** "
            f"by {reviewer}. Our support team can follow up with details."
        )

    return {
        "refund_amount": amount,
        "approval_required": True,
        "approval_status": decision,
        "admin_reviewer": reviewer,
        "action_taken": f"human_refund_{decision}",
        "final_response": reply,
    }


def general_chat_node(state: SupportState) -> dict:
    llm = get_llm(temperature=0.3)
    reply = llm.invoke(
        f"You are ResolveGuard AI, a helpful e-commerce support agent. Respond briefly and politely to: {state['message']}"
    ).content
    return {"final_response": reply}


def route_by_intent(state: SupportState) -> str:
    intent = state.get("intent", "general_chat")
    mapping = {
        "policy_question": "policy_rag",
        "order_status": "order_status",
        "update_address": "update_address",
        "cancel_order": "cancel_order",
        "refund_request": "refund",
    }
    return mapping.get(intent, "general_chat")


def build_graph(checkpointer):
    builder = StateGraph(SupportState)

    builder.add_node("analyze", analyze_message_node)
    builder.add_node("policy_rag", policy_rag_node)
    builder.add_node("order_status", order_status_node)
    builder.add_node("update_address", update_address_node)
    builder.add_node("cancel_order", cancel_order_node)
    builder.add_node("refund", refund_node)
    builder.add_node("general_chat", general_chat_node)

    builder.add_edge(START, "analyze")
    builder.add_conditional_edges("analyze", route_by_intent)

    for node in ["policy_rag", "order_status", "update_address", "cancel_order", "refund", "general_chat"]:
        builder.add_edge(node, END)

    return builder.compile(checkpointer=checkpointer)


def run_support_agent(thread_id: str, user_id: int, message: str) -> dict:
    """Starts or runs a turn of the LangGraph support workflow with PostgreSQL checkpointing."""
    with psycopg.connect(settings.langgraph_db_url, autocommit=True) as conn:
        checkpointer = PostgresSaver(conn)
        checkpointer.setup()
        graph = build_graph(checkpointer)

        config = {"configurable": {"thread_id": thread_id}}
        result = graph.invoke(
            {"thread_id": thread_id, "user_id": user_id, "message": message},
            config=config,
        )
        state_snapshot = graph.get_state(config)
        is_paused = bool(state_snapshot.next)

        return {
            "thread_id": thread_id,
            "paused_for_approval": is_paused,
            "intent": result.get("intent"),
            "sentiment": result.get("sentiment"),
            "response": (
                "Your refund request exceeds ₹2,000 and has been **paused for manager approval**. "
                "You'll receive an update as soon as an admin reviews it."
                if is_paused
                else result.get("final_response", "")
            ),
        }


def resume_approval(thread_id: str, decision: str, reviewer: str = "admin") -> dict:
    """Resumes a paused LangGraph thread after an admin clicks Approve or Reject."""
    with psycopg.connect(settings.langgraph_db_url, autocommit=True) as conn:
        checkpointer = PostgresSaver(conn)
        graph = build_graph(checkpointer)

        config = {"configurable": {"thread_id": thread_id}}
        result = graph.invoke(
            Command(resume={"decision": decision, "reviewer": reviewer}),
            config=config,
        )
        return {
            "thread_id": thread_id,
            "decision": decision,
            "response": result.get("final_response", ""),
        }