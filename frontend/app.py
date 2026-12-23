import os
import requests
import streamlit as st

API_BASE_URL = st.secrets.get("API_BASE_URL", os.getenv("API_BASE_URL", "http://127.0.0.1:8000"))

st.set_page_config(
    page_title="ResolveGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CUSTOM SAAS STYLING
# ============================================================
st.markdown("""
<style>
    /* Global background & spacing */
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    /* Hero banner */
    .hero-card {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0f766e 100%);
        color: #f8fafc;
        padding: 1.6rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.12);
    }
    .hero-card h1 {
        margin: 0;
        font-size: 1.9rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .hero-card p {
        margin: 0.45rem 0 0 0;
        font-size: 0.95rem;
        color: #cbd5e1;
    }
    .pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.22);
        color: #e2e8f0;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.76rem;
        margin-right: 0.4rem;
        margin-top: 0.8rem;
    }

    /* KPI metric cards */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.1rem 1.25rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .kpi-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        font-weight: 600;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #0f172a;
        margin-top: 0.2rem;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #0f766e;
        margin-top: 0.15rem;
    }

    /* Order cards */
    .order-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.6rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.03);
    }
    .badge {
        display: inline-block;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    .badge-pending { background: #fef3c7; color: #92400e; }
    .badge-shipped { background: #ede9fe; color: #5b21b6; }
    .badge-delivered { background: #dbeafe; color: #1e40af; }
    .badge-refunded { background: #dcfce7; color: #166534; }
    .badge-cancelled { background: #fee2e2; color: #991b1b; }

    /* Sidebar polish */
    section[data-testid="stSidebar"] {
        background-color: #f8fafc;
        border-right: 1px solid #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# SIDEBAR NAVIGATION
# ============================================================
with st.sidebar:
    st.markdown("### 🛡️ ResolveGuard AI")
    st.caption("Operations Control Center")
    st.markdown("---")

    view = st.radio(
        "Workspace",
        ["Customer Support", "Admin Operations"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    try:
        health = requests.get(f"{API_BASE_URL}/", timeout=3).json()
        st.success(f"● Backend Online\n\nProvider: `{health.get('provider', 'groq')}`")
    except Exception:
        st.error("● Backend Offline\n\nStart FastAPI with:\n`uvicorn backend.main:app --reload`")
        st.stop()

    st.markdown("---")

    # Active Customer Switcher (used in Customer Support view)
    users = requests.get(f"{API_BASE_URL}/users").json()
    customers = [u for u in users if u["role"] == "customer"]
    selected_customer = st.selectbox(
        "Active Customer",
        customers,
        format_func=lambda u: f"{u['name']} ({u['email']})",
    )
    active_user_id = selected_customer["id"]

    st.markdown("---")
    if view == "Customer Support" and st.button("🧹 Clear Chat History", use_container_width=True):
        try:
            res = requests.delete(f"{API_BASE_URL}/chat/{selected_customer["id"]}", timeout=15)
            res.raise_for_status()
            st.session_state.messages = []
            st.rerun()
        except Exception as e:
            st.error(f"Could not clear history: {e}")

# ============================================================
# HERO HEADER
# ============================================================
st.markdown("""
<div class="hero-card">
    <h1>ResolveGuard AI — Autonomous Support Operations</h1>
    <p>Real-time policy grounding, intent &amp; sentiment triage, PostgreSQL tool execution, and Human-in-the-Loop approvals.</p>
    <span class="pill">ChromaDB RAG</span>
    <span class="pill">LangGraph interrupt()</span>
    <span class="pill">PostgreSQL 18</span>
    <span class="pill">FastAPI</span>
</div>
""", unsafe_allow_html=True)

# Shared helper for status badge
def status_badge(status: str) -> str:
    s = status.lower()
    css_class = {
        "pending": "badge-pending",
        "shipped": "badge-shipped",
        "delivered": "badge-delivered",
        "refunded": "badge-refunded",
        "cancelled": "badge-cancelled",
    }.get(s, "badge-delivered")
    return f'<span class="badge {css_class}">{status}</span>'


# ============================================================
# CUSTOMER SUPPORT VIEW
# ============================================================
if view == "Customer Support":
    tab_support, tab_shop = st.tabs(["Support & Orders", "Shop / Place New Order"])

    with tab_support:
        orders = requests.get(f"{API_BASE_URL}/orders", params={"user_id": active_user_id}).json()
        pending_count = sum(1 for o in orders if o["status"] == "pending")
        delivered_count = sum(1 for o in orders if o["status"] == "delivered")
        refunded_count = sum(1 for o in orders if o["status"] == "refunded")

        # KPI Row
        k1, k2, k3 = st.columns(3)
        with k1:
            st.markdown(f'<div class="kpi-card"><div class="kpi-label">Active / Pending</div><div class="kpi-value">{pending_count}</div><div class="kpi-sub">Eligible for cancel or address edit</div></div>', unsafe_allow_html=True)
        with k2:
            st.markdown(f'<div class="kpi-card"><div class="kpi-label">Delivered</div><div class="kpi-value">{delivered_count}</div><div class="kpi-sub">Eligible for return/refund</div></div>', unsafe_allow_html=True)
        with k3:
            st.markdown(f'<div class="kpi-card"><div class="kpi-label">Refunded</div><div class="kpi-value">{refunded_count}</div><div class="kpi-sub">Processed via AI or Admin</div></div>', unsafe_allow_html=True)

        st.markdown("")
        col_orders, col_chat = st.columns([1.05, 1.55], gap="large")

        # Left column: Order Cards
        with col_orders:
            st.markdown(f"#### {selected_customer['name']}'s Orders")
            if not orders:
                st.info("No orders yet for this customer. Place one in the **Shop / Place New Order** tab!")
            for o in orders:
                st.markdown(f"""
                <div class="order-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong style="font-size:1rem; color:#0f172a;">{o['order_number']}</strong>
                        {status_badge(o['status'])}
                    </div>
                    <div style="font-size:0.95rem; font-weight:600; color:#0f766e; margin-top:0.35rem;">₹{o['total_amount']:.2f}</div>
                    <div style="font-size:0.82rem; color:#64748b; margin-top:0.2rem;">📍 {o['delivery_address']}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("#### Quick Prompts")
            first_ord = orders[0]["order_number"] if orders else "ORD-1001"
            quick_prompts = [
                "What is your refund policy for orders over ₹2,000?",
                f"Where is {first_ord}?",
                "I want a refund for ORD-1002",
                "I want a refund for ORD-1003, it arrived damaged",
            ]
            selected_quick = None
            for qp in quick_prompts:
                if st.button(qp, use_container_width=True):
                    selected_quick = qp

        # Right column: Live AI Chat
        with col_chat:
            st.markdown("#### Live AI Support Agent")
            if "messages" not in st.session_state:
                st.session_state.messages = []

           # Load real persisted chat history (including admin approve/reject updates)
            db_messages = requests.get(f"{API_BASE_URL}/chat/{active_user_id}").json()

            chat_container = st.container(height=420, border=True)
            with chat_container:
                if not db_messages:
                    st.info("Ask a policy question, check an order, update a pending address, or request a refund.")
                for msg in db_messages:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])
                        meta_parts = []
                        if msg.get("intent"):
                            meta_parts.append(f"Intent: `{msg['intent']}`")
                        if msg.get("sentiment"):
                            meta_parts.append(f"Sentiment: `{msg['sentiment']}`")
                        if meta_parts:
                            st.caption(" • ".join(meta_parts))

            user_input = st.chat_input("Ask ResolveGuard AI anything...") or selected_quick
            if user_input:
                with st.spinner("Analyzing intent, sentiment & running LangGraph workflow..."):
                    requests.post(
                        f"{API_BASE_URL}/chat",
                        json={"user_id": active_user_id, "message": user_input},
                    )
                st.rerun()

    with tab_shop:
        st.markdown("#### Place a Test Order (Creates a Real PostgreSQL Row)")
        products = requests.get(f"{API_BASE_URL}/products").json()
        with st.form("new_order_form"):
            prod = st.selectbox(
                "Select Product",
                products,
                format_func=lambda p: f"{p['name']} — ₹{p['price']:.2f} ({p['category']})",
            )
            qty = st.number_input("Quantity", min_value=1, max_value=5, value=1)
            address = st.text_input("Delivery Address", value="42 MG Road, Hyderabad, Telangana")
            submitted = st.form_submit_button("Place Order", type="primary")
            if submitted:
                new_ord = requests.post(
                    f"{API_BASE_URL}/orders",
                    json={
                        "user_id": active_user_id,
                        "product_id": prod["id"],
                        "quantity": qty,
                        "delivery_address": address,
                    },
                ).json()
                st.success(
                    f"Placed **{new_ord['order_number']}** (₹{new_ord['total_amount']:.2f})! "
                    "Switch to **Support & Orders** to track, edit, cancel, or refund it."
                )


# ============================================================
# ADMIN OPERATIONS VIEW
# ============================================================
else:
    pending = requests.get(f"{API_BASE_URL}/approvals/pending").json()
    tickets = requests.get(f"{API_BASE_URL}/tickets").json()
    logs = requests.get(f"{API_BASE_URL}/audit-logs", params={"limit": 50}).json()

    # KPI Row
    a1, a2, a3 = st.columns(3)
    with a1:
        st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pending Approvals</div><div class="kpi-value">{len(pending)}</div><div class="kpi-sub">Paused refunds &gt; ₹2,000</div></div>', unsafe_allow_html=True)
    with a2:
        st.markdown(f'<div class="kpi-card"><div class="kpi-label">Escalated Tickets</div><div class="kpi-value">{len(tickets)}</div><div class="kpi-sub">High-urgency sentiment alerts</div></div>', unsafe_allow_html=True)
    with a3:
        st.markdown(f'<div class="kpi-card"><div class="kpi-label">Audit Events</div><div class="kpi-value">{len(logs)}</div><div class="kpi-sub">Logged tool calls &amp; decisions</div></div>', unsafe_allow_html=True)

    st.markdown("")
    tab_approvals, tab_tickets, tab_audit = st.tabs([
        f"Pending Approvals ({len(pending)})",
        f"Escalated Tickets ({len(tickets)})",
        f"Audit Logs ({len(logs)})",
    ])

    with tab_approvals:
        if not pending:
            st.success("All caught up! No refund requests are waiting for manager review.")
        else:
            for req in pending:
                with st.container(border=True):
                    c1, c2 = st.columns([3.2, 1])
                    with c1:
                        st.markdown(f"#### Refund Request • `₹{req['amount']:.2f}`")
                        st.caption(f"Thread ID: `{req['thread_id']}`  •  Order ID: `{req['order_id']}`")
                        st.write(f"**Customer Reason:** {req['reason']}")
                    with c2:
                        if st.button("✅ Approve", key=f"app_{req['thread_id']}", type="primary", use_container_width=True):
                            resp = requests.post(
                                f"{API_BASE_URL}/approvals/{req['thread_id']}/decision",
                                json={"decision": "approved", "reviewer": "Jesly Admin"},
                            ).json()
                            st.success(resp["response"])
                            st.rerun()
                        if st.button("❌ Reject", key=f"rej_{req['thread_id']}", use_container_width=True):
                            resp = requests.post(
                                f"{API_BASE_URL}/approvals/{req['thread_id']}/decision",
                                json={"decision": "rejected", "reviewer": "Jesly Admin"},
                            ).json()
                            st.warning(resp["response"])
                            st.rerun()

    with tab_tickets:
        if not tickets:
            st.info("No escalated tickets yet.")
        else:
            st.dataframe(tickets, use_container_width=True, hide_index=True)

    with tab_audit:
        if not logs:
            st.info("No audit logs yet.")
        else:
            st.dataframe(logs, use_container_width=True, hide_index=True)