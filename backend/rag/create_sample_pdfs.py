import os
from fpdf import FPDF

KNOWLEDGE_BASE_DIR = "knowledge_base"
os.makedirs(KNOWLEDGE_BASE_DIR, exist_ok=True)

POLICIES = {
    "return_policy.pdf": """ResolveGuard E-Commerce - Return Policy

1. Standard Return Window
Customers may return eligible items within 14 calendar days of delivery for a full refund or replacement. Items must be unused, in original packaging, and include all accessories and manuals.

2. Non-Returnable Items
Opened in-ear audio accessories (unless defective), customized products, and clearance items marked as Final Sale cannot be returned.

3. Return Shipping
Return pickup is free for defective, damaged, or wrong items delivered. For change-of-mind returns, a Rs. 99 reverse pickup fee may be deducted from the refund.

4. Order Cancellation Before Shipment
Orders in 'pending' status can be cancelled free of charge at any time before they are marked 'shipped'. Once shipped, the order must follow the standard return process after delivery.""",

    "refund_policy.pdf": """ResolveGuard E-Commerce - Refund Policy

1. Automated vs. Manual Approval Threshold
- Refunds up to Rs. 2,000 for eligible cancelled or returned orders are eligible for instant automated approval by our AI Support Operations Agent.
- Refunds exceeding Rs. 2,000 require mandatory human manager approval (Human-in-the-Loop review) before processing. Customers will be notified once an administrator approves or rejects the request.

2. Refund Processing Time
Once approved, refunds are initiated within 24 hours to the original payment method:
- UPI / Wallets: 1-2 business days
- Credit / Debit Cards & Net Banking: 3-5 business days

3. Partial Refunds
If a returned item shows signs of physical damage caused by the customer or is missing original accessories, a partial refund (50%-80% of item value) may be issued after inspection.""",

    "delivery_policy.pdf": """ResolveGuard E-Commerce - Delivery Policy

1. Standard Delivery Timelines
- Metro cities (Hyderabad, Bengaluru, Mumbai, Delhi NCR, Chennai, Kolkata): 2-4 business days.
- Tier-2 and Tier-3 cities: 4-7 business days.

2. Delivery Address Changes
Customers may update the delivery address for free only while the order status is 'pending'. Once an order is 'shipped', the delivery address cannot be modified.

3. Delayed or Lost Shipments
If a shipment is delayed beyond 3 business days past the estimated delivery date, customers are entitled to escalate the ticket for priority tracking and a Rs. 150 store credit apology voucher.""",

    "product_warranty.pdf": """ResolveGuard E-Commerce - Product Warranty Policy

1. Standard Warranty Coverage
- Audio (Earbuds, Headphones): 12 months manufacturer warranty against manufacturing defects.
- Peripherals (Keyboards, Mice): 24 months manufacturer warranty.
- Accessories (Cables, Adapters): 6 months replacement warranty.

2. What Is Covered
Internal hardware failure, battery defects (failing to hold charge within warranty period), and dead-on-arrival components.

3. What Is Not Covered
Liquid damage, accidental drops, unauthorized third-party repairs, and normal cosmetic wear and tear.

4. Warranty Claims
Customers must provide their Order Number (e.g., ORD-1002) and a brief description of the defect to initiate a warranty ticket."""
}


def create_pdfs():
    for filename, content in POLICIES.items():
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_font("Helvetica", size=11)
        for line in content.strip().split("\n"):
            if line.strip() == "":
                pdf.ln(5)  # clean blank line spacing
            else:
                pdf.multi_cell(
                    pdf.epw, 7, text=line, new_x="LMARGIN", new_y="NEXT"
                )
        filepath = os.path.join(KNOWLEDGE_BASE_DIR, filename)
        pdf.output(filepath)
        print(f"Created: {filepath}")


if __name__ == "__main__":
    create_pdfs()