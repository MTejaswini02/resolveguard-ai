from backend.database.connection import engine, SessionLocal, Base
from backend.database.models import User, Product, Order, OrderItem


def seed(reset: bool = False):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if reset:
        from backend.database.models import RefundRequest, Ticket, ChatHistory, AuditLog
        db.query(AuditLog).delete()
        db.query(ChatHistory).delete()
        db.query(Ticket).delete()
        db.query(RefundRequest).delete()
        db.query(OrderItem).delete()
        db.query(Order).delete()
        db.query(Product).delete()
        db.query(User).delete()
        db.commit()

    if db.query(User).count() >= 5:
        print("Database already seeded with expanded dataset. Skipping.")
        db.close()
        return

    # 1. Users (4 Customers + 1 Admin)
    u1 = User(name="Aarav Sharma", email="aarav@example.com", role="customer")
    u2 = User(name="Priya Reddy", email="priya@example.com", role="customer")
    u3 = User(name="Rohan Verma", email="rohan@example.com", role="customer")
    u4 = User(name="Sneha Nair", email="sneha@example.com", role="customer")
    admin = User(name="Jesly Admin", email="admin@resolveguard.ai", role="admin")
    db.add_all([u1, u2, u3, u4, admin])
    db.flush()

    # 2. Products (10 realistic e-commerce items)
    products = [
        Product(name="PulsePro Wireless Earbuds", category="Audio", price=1499.0, warranty_months=12),
        Product(name="StudioBass Over-Ear Headphones", category="Audio", price=3299.0, warranty_months=12),
        Product(name="MechKeys 75% Keyboard", category="Peripherals", price=4500.0, warranty_months=24),
        Product(name="GlidePro Ergonomic Mouse", category="Peripherals", price=1850.0, warranty_months=12),
        Product(name="Braided USB-C Cable (2m)", category="Accessories", price=599.0, warranty_months=6),
        Product(name="65W GaN Fast Charger", category="Accessories", price=1799.0, warranty_months=12),
        Product(name="Aluminum Laptop Stand", category="Home Office", price=2499.0, warranty_months=12),
        Product(name="LED Monitor Light Bar", category="Home Office", price=2899.0, warranty_months=12),
        Product(name="HD Webcam 1080p", category="Peripherals", price=2199.0, warranty_months=12),
        Product(name="Desk Mat XL (Microfiber)", category="Accessories", price=899.0, warranty_months=6),
    ]
    db.add_all(products)
    db.flush()

    # 3. Orders (16 orders across all statuses & price tiers)
    order_specs = [
        # Aarav Sharma (u1)
        (u1, "ORD-1001", "pending",   products[4], 1, "42 MG Road, Hyderabad, Telangana"),
        (u1, "ORD-1002", "delivered", products[0], 1, "42 MG Road, Hyderabad, Telangana"),
        (u1, "ORD-1003", "delivered", products[2], 1, "42 MG Road, Hyderabad, Telangana"),
        (u1, "ORD-1004", "shipped",   products[6], 1, "42 MG Road, Hyderabad, Telangana"),
        # Priya Reddy (u2)
        (u2, "ORD-1005", "pending",   products[5], 1, "18 Jubilee Hills, Hyderabad, Telangana"),
        (u2, "ORD-1006", "delivered", products[1], 1, "18 Jubilee Hills, Hyderabad, Telangana"),
        (u2, "ORD-1007", "shipped",   products[3], 1, "18 Jubilee Hills, Hyderabad, Telangana"),
        (u2, "ORD-1008", "cancelled", products[9], 2, "18 Jubilee Hills, Hyderabad, Telangana"),
        # Rohan Verma (u3)
        (u3, "ORD-1009", "pending",   products[7], 1, "74 Indiranagar, Bengaluru, Karnataka"),
        (u3, "ORD-1010", "delivered", products[8], 1, "74 Indiranagar, Bengaluru, Karnataka"),
        (u3, "ORD-1011", "refunded",  products[4], 2, "74 Indiranagar, Bengaluru, Karnataka"),
        (u3, "ORD-1012", "shipped",   products[0], 1, "74 Indiranagar, Bengaluru, Karnataka"),
        # Sneha Nair (u4)
        (u4, "ORD-1013", "pending",   products[9], 1, "9 Marine Drive, Mumbai, Maharashtra"),
        (u4, "ORD-1014", "delivered", products[2], 1, "9 Marine Drive, Mumbai, Maharashtra"),
        (u4, "ORD-1015", "delivered", products[5], 1, "9 Marine Drive, Mumbai, Maharashtra"),
        (u4, "ORD-1016", "cancelled", products[6], 1, "9 Marine Drive, Mumbai, Maharashtra"),
    ]

    for user, ord_no, status, prod, qty, addr in order_specs:
        total = prod.price * qty
        order = Order(
            user_id=user.id,
            order_number=ord_no,
            status=status,
            total_amount=total,
            delivery_address=addr,
        )
        db.add(order)
        db.flush()
        db.add(OrderItem(order_id=order.id, product_id=prod.id, quantity=qty, unit_price=prod.price))

    db.commit()
    db.close()
    print(f"Seeded {len(order_specs)} orders, {len(products)} products, and 5 users successfully!")


if __name__ == "__main__":
    seed(reset=True)