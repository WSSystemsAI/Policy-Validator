#!/usr/bin/env python3
"""
Order Fulfillment Automation System
Handles automatic order processing, delivery, and follow-up
"""

import os
import json
import hashlib
import secrets
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict
from enum import Enum
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# =============================================================================
# ORDER DATA MODELS
# =============================================================================

class OrderStatus(Enum):
    PENDING = "pending"
    PAID = "paid"
    PROCESSING = "processing"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    REFUNDED = "refunded"
    FAILED = "failed"

class ProductDeliveryType(Enum):
    DOWNLOAD = "download"          # Direct file download
    LICENSE_KEY = "license_key"    # Software license
    ACCOUNT_ACCESS = "account"     # Platform account creation
    API_KEY = "api_key"           # API access
    SUBSCRIPTION = "subscription"  # Recurring access

@dataclass
class OrderItem:
    product_id: str
    product_name: str
    tier_name: str
    price: float
    quantity: int
    delivery_type: ProductDeliveryType

@dataclass
class Customer:
    email: str
    name: str = ""
    company: str = ""
    customer_id: str = ""
    created_at: str = ""

    def __post_init__(self):
        if not self.customer_id:
            self.customer_id = f"cust_{hashlib.md5(self.email.encode()).hexdigest()[:12]}"
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

@dataclass
class Order:
    order_id: str
    customer: Customer
    items: List[OrderItem]
    total: float
    status: OrderStatus = OrderStatus.PENDING
    payment_id: str = ""
    created_at: str = ""
    delivered_at: str = ""
    delivery_data: Dict = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

# =============================================================================
# LICENSE & DOWNLOAD GENERATION
# =============================================================================

class LicenseGenerator:
    """Generate software license keys"""

    @staticmethod
    def generate_license_key(product_id: str, customer_email: str, tier: str = "standard") -> str:
        """Generate a unique license key"""
        timestamp = datetime.now().strftime("%Y%m%d")
        random_part = secrets.token_hex(8).upper()

        # Format: XXXX-XXXX-XXXX-XXXX
        key_data = f"{product_id[:4].upper()}{timestamp}{random_part}"
        key_hash = hashlib.sha256(f"{key_data}{customer_email}".encode()).hexdigest()[:16].upper()

        formatted_key = "-".join([key_hash[i:i+4] for i in range(0, 16, 4)])
        return formatted_key

    @staticmethod
    def generate_download_link(product_id: str, customer_email: str, expires_hours: int = 72) -> dict:
        """Generate a secure, expiring download link"""
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(hours=expires_hours)

        return {
            "token": token,
            "url": f"https://automatehub.com/download/{product_id}/{token}",
            "expires_at": expires_at.isoformat(),
            "expires_hours": expires_hours
        }

    @staticmethod
    def generate_api_key(customer_email: str, product_id: str) -> str:
        """Generate an API key for developer tools"""
        prefix = "ah_live_"
        key_data = f"{customer_email}{product_id}{datetime.now().isoformat()}"
        key_hash = hashlib.sha256(key_data.encode()).hexdigest()[:32]
        return f"{prefix}{key_hash}"

# =============================================================================
# EMAIL TEMPLATES
# =============================================================================

class EmailTemplates:
    """Email templates for order lifecycle"""

    @staticmethod
    def order_confirmation(order: Order) -> dict:
        items_list = "\n".join([
            f"  - {item.product_name} ({item.tier_name}): ${item.price:.2f}"
            for item in order.items
        ])

        return {
            "subject": f"Order Confirmed - {order.order_id}",
            "body": f"""
Hi {order.customer.name or 'there'},

Thank you for your order! We're processing it now.

ORDER DETAILS
-------------
Order ID: {order.order_id}
Date: {order.created_at[:10]}

Items:
{items_list}

Total: ${order.total:.2f}

Your download links and license keys will be sent in a separate email within the next few minutes.

Questions? Just reply to this email.

Thanks for choosing AutomateHub!

- The AutomateHub Team
"""
        }

    @staticmethod
    def delivery_email(order: Order, delivery_data: dict) -> dict:
        """Generate delivery email with download links/license keys"""

        delivery_sections = []
        for product_id, data in delivery_data.items():
            product_name = data.get("product_name", product_id)
            section = f"\n{product_name}\n" + "-" * len(product_name)

            if "license_key" in data:
                section += f"\nLicense Key: {data['license_key']}"

            if "download_url" in data:
                section += f"\nDownload: {data['download_url']}"
                section += f"\n(Link expires: {data.get('expires_at', 'in 72 hours')})"

            if "api_key" in data:
                section += f"\nAPI Key: {data['api_key']}"

            if "account_url" in data:
                section += f"\nAccess your account: {data['account_url']}"

            delivery_sections.append(section)

        return {
            "subject": f"Your AutomateHub Products Are Ready! - {order.order_id}",
            "body": f"""
Hi {order.customer.name or 'there'},

Great news! Your order is ready. Here's everything you need to get started:

{''.join(delivery_sections)}

GETTING STARTED
---------------
1. Download your products using the links above
2. Check your inbox for our "Getting Started" guide (coming in 5 minutes)
3. Join our community Discord: https://discord.gg/automatehub

Need help? Just reply to this email - I read every message.

Happy automating!

- Kade
  Founder, AutomateHub
"""
        }

    @staticmethod
    def welcome_sequence_day1(customer: Customer, products: List[str]) -> dict:
        return {
            "subject": "Quick tip to get the most from your purchase",
            "body": f"""
Hi {customer.name or 'there'},

Thanks again for purchasing {', '.join(products)}!

Here's my #1 tip for getting results fast:

**Start with ONE specific use case.**

Don't try to learn everything at once. Pick the one thing you want to accomplish first, and focus on that.

For example:
- If you bought the Regex Practice Lab, start with email validation
- If you bought the SQL Trainer, start with basic SELECT queries
- If you bought the Logic Platform, start with truth tables

Once you nail that first use case, everything else builds on it.

What's your first use case going to be? Hit reply and let me know - I'd love to hear.

- Kade
"""
        }

    @staticmethod
    def welcome_sequence_day3(customer: Customer) -> dict:
        return {
            "subject": "Are you using this feature?",
            "body": f"""
Hi {customer.name or 'there'},

Quick check-in: How's it going with your new tools?

One feature most people miss at first: **Progress Tracking**

It's not just for motivation - it actually helps you learn faster by showing you:
- Which topics you've mastered
- Where you need more practice
- How far you've come

Take 2 minutes to check your progress dashboard. You might be further along than you think!

Questions? Just reply.

- Kade
"""
        }

    @staticmethod
    def welcome_sequence_day7(customer: Customer, order: Order) -> dict:
        return {
            "subject": "Quick question about your purchase",
            "body": f"""
Hi {customer.name or 'there'},

You've had your AutomateHub tools for a week now. Quick question:

**Is it solving the problem you bought it for?**

If YES:
- Awesome! Would you mind leaving a quick review? It really helps.
- Review link: https://automatehub.com/review/{order.order_id}

If NO:
- I want to fix that. Reply and tell me what's not working.
- If it's truly not a fit, we have a 30-day refund policy.

Either way, I appreciate you giving us a shot.

- Kade
"""
        }

    @staticmethod
    def upsell_bundle(customer: Customer, current_product: str, bundle_name: str, discount: int) -> dict:
        return {
            "subject": f"Exclusive: {discount}% off {bundle_name} (48 hours only)",
            "body": f"""
Hi {customer.name or 'there'},

Since you're already using {current_product}, I wanted to offer you something special.

The {bundle_name} includes everything in {current_product}, plus:
- [Additional products list]
- [Key benefits]

Normally this would cost [full price], but as an existing customer, you can get it for {discount}% off.

Use code UPGRADE{discount} at checkout: https://automatehub.com/bundles

This offer expires in 48 hours.

- Kade

P.S. - If you already have everything you need, just ignore this. I only send these when I think it'd genuinely help.
"""
        }

# =============================================================================
# ORDER FULFILLMENT ENGINE
# =============================================================================

class FulfillmentEngine:
    """Automated order fulfillment system"""

    def __init__(self, data_dir: str = "data/orders"):
        self.data_dir = data_dir
        self.license_gen = LicenseGenerator()
        self.orders: Dict[str, Order] = {}
        self.customers: Dict[str, Customer] = {}

        os.makedirs(data_dir, exist_ok=True)
        os.makedirs(f"{data_dir}/delivered", exist_ok=True)
        self._load_orders()

    def _load_orders(self):
        """Load existing orders from disk"""
        orders_file = f"{self.data_dir}/orders.json"
        if os.path.exists(orders_file):
            with open(orders_file, 'r') as f:
                data = json.load(f)
                # Reconstruct orders from JSON
                for order_id, order_data in data.get("orders", {}).items():
                    self.orders[order_id] = self._dict_to_order(order_data)

    def _save_orders(self):
        """Save orders to disk"""
        orders_file = f"{self.data_dir}/orders.json"
        data = {
            "orders": {oid: self._order_to_dict(o) for oid, o in self.orders.items()},
            "updated_at": datetime.now().isoformat()
        }
        with open(orders_file, 'w') as f:
            json.dump(data, f, indent=2)

    def _order_to_dict(self, order: Order) -> dict:
        """Convert order to dictionary for JSON storage"""
        return {
            "order_id": order.order_id,
            "customer": asdict(order.customer),
            "items": [asdict(item) | {"delivery_type": item.delivery_type.value} for item in order.items],
            "total": order.total,
            "status": order.status.value,
            "payment_id": order.payment_id,
            "created_at": order.created_at,
            "delivered_at": order.delivered_at,
            "delivery_data": order.delivery_data,
            "notes": order.notes
        }

    def _dict_to_order(self, data: dict) -> Order:
        """Convert dictionary back to Order object"""
        customer = Customer(**data["customer"])
        items = [
            OrderItem(
                product_id=item["product_id"],
                product_name=item["product_name"],
                tier_name=item["tier_name"],
                price=item["price"],
                quantity=item["quantity"],
                delivery_type=ProductDeliveryType(item["delivery_type"])
            )
            for item in data["items"]
        ]
        return Order(
            order_id=data["order_id"],
            customer=customer,
            items=items,
            total=data["total"],
            status=OrderStatus(data["status"]),
            payment_id=data.get("payment_id", ""),
            created_at=data["created_at"],
            delivered_at=data.get("delivered_at", ""),
            delivery_data=data.get("delivery_data", {}),
            notes=data.get("notes", [])
        )

    def create_order(self, customer_email: str, customer_name: str,
                     items: List[dict], payment_id: str = "") -> Order:
        """Create a new order"""
        order_id = f"ORD-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"

        customer = Customer(email=customer_email, name=customer_name)
        if customer.customer_id not in self.customers:
            self.customers[customer.customer_id] = customer

        order_items = [
            OrderItem(
                product_id=item["product_id"],
                product_name=item["product_name"],
                tier_name=item.get("tier_name", "Standard"),
                price=item["price"],
                quantity=item.get("quantity", 1),
                delivery_type=ProductDeliveryType(item.get("delivery_type", "download"))
            )
            for item in items
        ]

        total = sum(item.price * item.quantity for item in order_items)

        order = Order(
            order_id=order_id,
            customer=customer,
            items=order_items,
            total=total,
            status=OrderStatus.PAID if payment_id else OrderStatus.PENDING,
            payment_id=payment_id
        )

        self.orders[order_id] = order
        self._save_orders()

        return order

    def process_order(self, order_id: str) -> dict:
        """Process an order and generate delivery data"""
        order = self.orders.get(order_id)
        if not order:
            return {"error": "Order not found"}

        if order.status not in [OrderStatus.PAID, OrderStatus.PENDING]:
            return {"error": f"Order cannot be processed (status: {order.status.value})"}

        order.status = OrderStatus.PROCESSING
        order.notes.append(f"Processing started: {datetime.now().isoformat()}")

        delivery_data = {}

        for item in order.items:
            product_delivery = {"product_name": item.product_name}

            if item.delivery_type == ProductDeliveryType.LICENSE_KEY:
                product_delivery["license_key"] = self.license_gen.generate_license_key(
                    item.product_id, order.customer.email, item.tier_name
                )

            if item.delivery_type == ProductDeliveryType.DOWNLOAD:
                download = self.license_gen.generate_download_link(
                    item.product_id, order.customer.email
                )
                product_delivery.update(download)
                product_delivery["download_url"] = download["url"]

            if item.delivery_type == ProductDeliveryType.API_KEY:
                product_delivery["api_key"] = self.license_gen.generate_api_key(
                    order.customer.email, item.product_id
                )

            if item.delivery_type == ProductDeliveryType.ACCOUNT_ACCESS:
                product_delivery["account_url"] = f"https://app.automatehub.com/activate/{item.product_id}"
                product_delivery["temp_password"] = secrets.token_urlsafe(12)

            if item.delivery_type == ProductDeliveryType.SUBSCRIPTION:
                product_delivery["subscription_id"] = f"sub_{secrets.token_hex(8)}"
                product_delivery["next_billing"] = (datetime.now() + timedelta(days=30)).isoformat()

            delivery_data[item.product_id] = product_delivery

        order.delivery_data = delivery_data
        order.status = OrderStatus.DELIVERED
        order.delivered_at = datetime.now().isoformat()
        order.notes.append(f"Delivered: {order.delivered_at}")

        self._save_orders()

        return {
            "order_id": order_id,
            "status": "delivered",
            "delivery_data": delivery_data,
            "emails_to_send": self._get_emails_to_send(order)
        }

    def _get_emails_to_send(self, order: Order) -> List[dict]:
        """Generate list of emails to send for this order"""
        emails = []

        # Immediate emails
        emails.append({
            "type": "delivery",
            "send_at": "immediate",
            **EmailTemplates.delivery_email(order, order.delivery_data)
        })

        # Welcome sequence
        product_names = [item.product_name for item in order.items]

        emails.append({
            "type": "welcome_day1",
            "send_at": (datetime.now() + timedelta(days=1)).isoformat(),
            **EmailTemplates.welcome_sequence_day1(order.customer, product_names)
        })

        emails.append({
            "type": "welcome_day3",
            "send_at": (datetime.now() + timedelta(days=3)).isoformat(),
            **EmailTemplates.welcome_sequence_day3(order.customer)
        })

        emails.append({
            "type": "welcome_day7",
            "send_at": (datetime.now() + timedelta(days=7)).isoformat(),
            **EmailTemplates.welcome_sequence_day7(order.customer, order)
        })

        return emails

    def get_order(self, order_id: str) -> Optional[Order]:
        return self.orders.get(order_id)

    def get_customer_orders(self, customer_email: str) -> List[Order]:
        return [o for o in self.orders.values() if o.customer.email == customer_email]

    def get_orders_by_status(self, status: OrderStatus) -> List[Order]:
        return [o for o in self.orders.values() if o.status == status]

    def get_pending_orders(self) -> List[Order]:
        return self.get_orders_by_status(OrderStatus.PAID)

    def process_all_pending(self) -> List[dict]:
        """Process all pending paid orders"""
        results = []
        for order in self.get_pending_orders():
            result = self.process_order(order.order_id)
            results.append(result)
        return results

    def get_stats(self) -> dict:
        """Get fulfillment statistics"""
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        this_month = now.strftime("%Y-%m")

        all_orders = list(self.orders.values())

        return {
            "total_orders": len(all_orders),
            "orders_today": len([o for o in all_orders if o.created_at.startswith(today)]),
            "orders_this_month": len([o for o in all_orders if o.created_at.startswith(this_month)]),
            "revenue_today": sum(o.total for o in all_orders if o.created_at.startswith(today)),
            "revenue_this_month": sum(o.total for o in all_orders if o.created_at.startswith(this_month)),
            "by_status": {
                status.value: len([o for o in all_orders if o.status == status])
                for status in OrderStatus
            },
            "pending_fulfillment": len(self.get_pending_orders()),
            "unique_customers": len(set(o.customer.email for o in all_orders))
        }


# =============================================================================
# CLI INTERFACE
# =============================================================================

def main():
    engine = FulfillmentEngine()

    print("\n" + "=" * 60)
    print("  ORDER FULFILLMENT SYSTEM")
    print("=" * 60)

    while True:
        print("\nOptions:")
        print("  1. Create test order")
        print("  2. Process pending orders")
        print("  3. View order by ID")
        print("  4. View all orders")
        print("  5. View statistics")
        print("  6. Exit")

        choice = input("\nChoice: ").strip()

        if choice == "1":
            # Create a test order
            order = engine.create_order(
                customer_email="test@example.com",
                customer_name="Test Customer",
                items=[
                    {
                        "product_id": "regex-practice-lab",
                        "product_name": "Regex Practice Lab",
                        "price": 29.00,
                        "delivery_type": "download"
                    },
                    {
                        "product_id": "sql-query-trainer",
                        "product_name": "SQL Query Trainer",
                        "price": 39.00,
                        "delivery_type": "license_key"
                    }
                ],
                payment_id="pi_test_123"
            )
            print(f"\nCreated order: {order.order_id}")
            print(f"Status: {order.status.value}")
            print(f"Total: ${order.total:.2f}")

        elif choice == "2":
            results = engine.process_all_pending()
            if results:
                for result in results:
                    print(f"\nProcessed: {result.get('order_id', 'unknown')}")
                    if "error" in result:
                        print(f"  Error: {result['error']}")
                    else:
                        print(f"  Status: {result['status']}")
                        print(f"  Emails queued: {len(result.get('emails_to_send', []))}")
            else:
                print("\nNo pending orders to process.")

        elif choice == "3":
            order_id = input("Order ID: ").strip()
            order = engine.get_order(order_id)
            if order:
                print(f"\nOrder: {order.order_id}")
                print(f"Customer: {order.customer.name} ({order.customer.email})")
                print(f"Status: {order.status.value}")
                print(f"Total: ${order.total:.2f}")
                print(f"Created: {order.created_at}")
                if order.delivery_data:
                    print("Delivery data:")
                    for pid, data in order.delivery_data.items():
                        print(f"  {pid}: {data}")
            else:
                print("Order not found.")

        elif choice == "4":
            orders = list(engine.orders.values())
            if orders:
                print(f"\nTotal orders: {len(orders)}")
                for order in orders[-10:]:  # Last 10
                    print(f"  [{order.order_id}] {order.customer.email} - ${order.total:.2f} ({order.status.value})")
            else:
                print("No orders yet.")

        elif choice == "5":
            stats = engine.get_stats()
            print(f"\n{'='*40}")
            print("FULFILLMENT STATISTICS")
            print(f"{'='*40}")
            print(f"Total Orders: {stats['total_orders']}")
            print(f"Orders Today: {stats['orders_today']}")
            print(f"Orders This Month: {stats['orders_this_month']}")
            print(f"Revenue Today: ${stats['revenue_today']:.2f}")
            print(f"Revenue This Month: ${stats['revenue_this_month']:.2f}")
            print(f"Unique Customers: {stats['unique_customers']}")
            print(f"Pending Fulfillment: {stats['pending_fulfillment']}")
            print("\nBy Status:")
            for status, count in stats['by_status'].items():
                if count > 0:
                    print(f"  {status}: {count}")

        elif choice == "6":
            print("\nGoodbye!")
            break

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
