#!/usr/bin/env python3
"""
Email Marketing Automation System
Handles drip campaigns, sequences, and automated email workflows
"""

import os
import json
import hashlib
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable
from enum import Enum
import re

# =============================================================================
# EMAIL CAMPAIGN MODELS
# =============================================================================

class EmailStatus(Enum):
    SCHEDULED = "scheduled"
    SENT = "sent"
    OPENED = "opened"
    CLICKED = "clicked"
    BOUNCED = "bounced"
    UNSUBSCRIBED = "unsubscribed"

class TriggerType(Enum):
    PURCHASE = "purchase"           # After purchase
    SIGNUP = "signup"              # After email signup
    ABANDONED_CART = "abandoned"   # Cart abandonment
    INACTIVITY = "inactivity"      # No activity for X days
    MANUAL = "manual"              # Manually triggered
    DATE = "date"                  # Specific date

@dataclass
class EmailTemplate:
    template_id: str
    name: str
    subject: str
    body: str
    variables: List[str] = field(default_factory=list)

    def render(self, data: dict) -> dict:
        """Render template with variable substitution"""
        subject = self.subject
        body = self.body

        for var in self.variables:
            placeholder = "{" + var + "}"
            value = str(data.get(var, ""))
            subject = subject.replace(placeholder, value)
            body = body.replace(placeholder, value)

        return {"subject": subject, "body": body}

@dataclass
class ScheduledEmail:
    email_id: str
    to_email: str
    template_id: str
    data: dict
    send_at: datetime
    status: EmailStatus = EmailStatus.SCHEDULED
    sent_at: Optional[datetime] = None
    opened_at: Optional[datetime] = None
    campaign_id: str = ""

@dataclass
class EmailSequence:
    sequence_id: str
    name: str
    trigger: TriggerType
    emails: List[dict]  # [{template_id, delay_days, delay_hours}]
    is_active: bool = True

@dataclass
class Subscriber:
    email: str
    name: str = ""
    tags: List[str] = field(default_factory=list)
    subscribed_at: str = ""
    products_purchased: List[str] = field(default_factory=list)
    sequences_active: List[str] = field(default_factory=list)
    sequences_completed: List[str] = field(default_factory=list)
    is_active: bool = True
    custom_fields: Dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.subscribed_at:
            self.subscribed_at = datetime.now().isoformat()

# =============================================================================
# EMAIL TEMPLATES LIBRARY
# =============================================================================

TEMPLATES = {
    # Welcome Sequence
    "welcome_1": EmailTemplate(
        template_id="welcome_1",
        name="Welcome Email",
        subject="Welcome to AutomateHub, {name}!",
        body="""
Hi {name},

Welcome to AutomateHub! I'm Kade, the founder, and I'm excited to have you here.

You're now part of a community of developers, entrepreneurs, and professionals who are serious about automating their workflows.

Here's what you can expect from me:
- Weekly tips on automation and productivity
- First access to new tools and features
- Exclusive discounts (subscribers get 20% off everything)

To get started, here are our most popular tools:
- Logic Learning Platform: Master formal logic
- Regex Practice Lab: Finally understand regex
- SQL Query Trainer: Level up your database skills

Reply to this email and tell me: what's the #1 thing you want to automate?

Talk soon,
Kade

P.S. - You can unsubscribe anytime, but I hope you'll stick around. I only send valuable stuff.
""",
        variables=["name"]
    ),

    "welcome_2": EmailTemplate(
        template_id="welcome_2",
        name="Welcome Day 3 - Value",
        subject="The automation mistake everyone makes",
        body="""
Hi {name},

Quick question: have you ever automated something, only to realize you made the process more complicated?

It happens all the time. Here's the mistake:

**Automating bad processes instead of fixing them first.**

Before you automate anything, ask:
1. Should this task exist at all?
2. Can I simplify it before automating?
3. What's the actual time savings?

The best automation often starts with elimination.

What task are you thinking about automating? Reply and I'll give you my honest take on whether it's worth it.

- Kade
""",
        variables=["name"]
    ),

    "welcome_3": EmailTemplate(
        template_id="welcome_3",
        name="Welcome Day 7 - Offer",
        subject="20% off for new subscribers (48 hours)",
        body="""
Hi {name},

As promised when you signed up, here's your subscriber discount:

**20% off any AutomateHub product**

Use code: WELCOME20
Expires: 48 hours from now

Some recommendations based on what other subscribers love:

1. **Developer Education Bundle** ($99 → $79)
   SQL, Regex, Git, Algorithms - everything in one package

2. **Workflow Optimization Bundle** ($79 → $63)
   Clipboard manager, screenshot organizer, knowledge base

3. **Any individual tool** - 20% off

Shop now: https://automatehub.com/products?code=WELCOME20

No pressure if nothing fits right now. The discount will be here when you're ready.

- Kade
""",
        variables=["name"]
    ),

    # Post-Purchase Sequence
    "purchase_delivery": EmailTemplate(
        template_id="purchase_delivery",
        name="Order Delivery",
        subject="Your AutomateHub order is ready!",
        body="""
Hi {name},

Great news! Your order is ready.

ORDER: {order_id}
-----------------
{order_items}

Total: ${total}

{delivery_info}

GETTING STARTED
---------------
1. Download/activate your products above
2. Check out the quick start guide: {guide_url}
3. Join our Discord community: https://discord.gg/automatehub

Questions? Just reply to this email.

Thanks for your purchase!

- Kade
""",
        variables=["name", "order_id", "order_items", "total", "delivery_info", "guide_url"]
    ),

    "purchase_day1": EmailTemplate(
        template_id="purchase_day1",
        name="Post-Purchase Day 1",
        subject="Quick tip for {product_name}",
        body="""
Hi {name},

How's it going with {product_name}?

Here's my #1 tip for getting results fast:

**Start with ONE specific use case.**

Don't try to learn everything at once. Pick the single most important thing you want to accomplish, and focus on that first.

For {product_name}, I'd suggest starting with: {first_use_case}

Once you nail that, everything else builds on it.

What are you working on? Reply and let me know - I love hearing how people use the tools.

- Kade
""",
        variables=["name", "product_name", "first_use_case"]
    ),

    "purchase_day3": EmailTemplate(
        template_id="purchase_day3",
        name="Post-Purchase Day 3",
        subject="Hidden feature you might have missed",
        body="""
Hi {name},

Most people who buy {product_name} miss this feature:

{hidden_feature}

It's not obvious, but it can save you a ton of time once you know about it.

Give it a try and let me know what you think.

- Kade
""",
        variables=["name", "product_name", "hidden_feature"]
    ),

    "purchase_day7": EmailTemplate(
        template_id="purchase_day7",
        name="Post-Purchase Day 7 - Review",
        subject="Quick question about {product_name}",
        body="""
Hi {name},

You've had {product_name} for a week now. I have a quick question:

**Is it solving the problem you bought it for?**

If YES:
Would you mind leaving a quick review? It really helps others discover the tool.
→ Leave a review: https://automatehub.com/review/{product_id}

If NO:
Reply and tell me what's not working. I personally read every response and want to help.

If it's truly not a fit, remember we have a 30-day refund policy. No hard feelings.

Thanks for giving us a shot.

- Kade
""",
        variables=["name", "product_name", "product_id"]
    ),

    # Re-engagement
    "reengagement_30day": EmailTemplate(
        template_id="reengagement_30day",
        name="30-Day Re-engagement",
        subject="Still there, {name}?",
        body="""
Hi {name},

I noticed you haven't been back to AutomateHub in a while.

Just wanted to check in - is everything okay?

Common reasons people disappear:
1. **Got too busy** - Totally get it. We'll be here when you're ready.
2. **Got stuck** - Reply and tell me. I'll help personally.
3. **Wasn't what you needed** - That's okay too. Let me know and maybe I can suggest something better.

No pressure either way. Just want to make sure you're getting value.

- Kade
""",
        variables=["name"]
    ),

    # Abandoned Cart
    "abandoned_cart_1h": EmailTemplate(
        template_id="abandoned_cart_1h",
        name="Abandoned Cart - 1 Hour",
        subject="Did something go wrong?",
        body="""
Hi {name},

I noticed you started checking out but didn't complete your order.

Did something go wrong? Common issues:
- Payment didn't go through
- Had a question about the product
- Just got distracted (happens to all of us)

Your cart is still saved:
{cart_items}

Complete your order: {checkout_url}

If you have questions, just reply to this email.

- Kade
""",
        variables=["name", "cart_items", "checkout_url"]
    ),

    "abandoned_cart_24h": EmailTemplate(
        template_id="abandoned_cart_24h",
        name="Abandoned Cart - 24 Hours",
        subject="Your cart is expiring soon",
        body="""
Hi {name},

Quick reminder - you left some items in your cart:

{cart_items}

Your cart will expire in 24 hours.

If you're on the fence, here's what other customers say:

"{testimonial}"

Complete your order: {checkout_url}

Questions? Just reply.

- Kade
""",
        variables=["name", "cart_items", "checkout_url", "testimonial"]
    ),

    # Upsell
    "upsell_bundle": EmailTemplate(
        template_id="upsell_bundle",
        name="Bundle Upsell",
        subject="Upgrade to the full bundle? (special offer)",
        body="""
Hi {name},

Since you already have {current_product}, I wanted to offer you something:

The **{bundle_name}** includes everything you have, plus:
{additional_products}

Normally ${bundle_price}, but as an existing customer:
**${discounted_price}** (save ${savings})

Use code: UPGRADE{discount_percent}

This offer expires in 48 hours.

Upgrade now: {upgrade_url}

- Kade
""",
        variables=["name", "current_product", "bundle_name", "additional_products",
                   "bundle_price", "discounted_price", "savings", "discount_percent", "upgrade_url"]
    ),
}

# =============================================================================
# EMAIL SEQUENCES
# =============================================================================

SEQUENCES = {
    "welcome": EmailSequence(
        sequence_id="welcome",
        name="Welcome Sequence",
        trigger=TriggerType.SIGNUP,
        emails=[
            {"template_id": "welcome_1", "delay_days": 0, "delay_hours": 0},
            {"template_id": "welcome_2", "delay_days": 3, "delay_hours": 0},
            {"template_id": "welcome_3", "delay_days": 7, "delay_hours": 0},
        ]
    ),

    "post_purchase": EmailSequence(
        sequence_id="post_purchase",
        name="Post-Purchase Onboarding",
        trigger=TriggerType.PURCHASE,
        emails=[
            {"template_id": "purchase_delivery", "delay_days": 0, "delay_hours": 0},
            {"template_id": "purchase_day1", "delay_days": 1, "delay_hours": 0},
            {"template_id": "purchase_day3", "delay_days": 3, "delay_hours": 0},
            {"template_id": "purchase_day7", "delay_days": 7, "delay_hours": 0},
        ]
    ),

    "abandoned_cart": EmailSequence(
        sequence_id="abandoned_cart",
        name="Abandoned Cart Recovery",
        trigger=TriggerType.ABANDONED_CART,
        emails=[
            {"template_id": "abandoned_cart_1h", "delay_days": 0, "delay_hours": 1},
            {"template_id": "abandoned_cart_24h", "delay_days": 1, "delay_hours": 0},
        ]
    ),

    "reengagement": EmailSequence(
        sequence_id="reengagement",
        name="Re-engagement",
        trigger=TriggerType.INACTIVITY,
        emails=[
            {"template_id": "reengagement_30day", "delay_days": 30, "delay_hours": 0},
        ]
    ),
}

# =============================================================================
# EMAIL AUTOMATION ENGINE
# =============================================================================

class EmailAutomation:
    """Email marketing automation engine"""

    def __init__(self, data_dir: str = "data/email"):
        self.data_dir = data_dir
        self.templates = TEMPLATES
        self.sequences = SEQUENCES
        self.subscribers: Dict[str, Subscriber] = {}
        self.scheduled_emails: List[ScheduledEmail] = []

        os.makedirs(data_dir, exist_ok=True)
        self._load_data()

    def _load_data(self):
        """Load subscriber and email data"""
        subs_file = f"{self.data_dir}/subscribers.json"
        if os.path.exists(subs_file):
            with open(subs_file, 'r') as f:
                data = json.load(f)
                for email, sub_data in data.items():
                    self.subscribers[email] = Subscriber(**sub_data)

        emails_file = f"{self.data_dir}/scheduled_emails.json"
        if os.path.exists(emails_file):
            with open(emails_file, 'r') as f:
                data = json.load(f)
                for email_data in data:
                    email_data["send_at"] = datetime.fromisoformat(email_data["send_at"])
                    email_data["status"] = EmailStatus(email_data["status"])
                    if email_data.get("sent_at"):
                        email_data["sent_at"] = datetime.fromisoformat(email_data["sent_at"])
                    if email_data.get("opened_at"):
                        email_data["opened_at"] = datetime.fromisoformat(email_data["opened_at"])
                    self.scheduled_emails.append(ScheduledEmail(**email_data))

    def _save_data(self):
        """Save all data"""
        subs_file = f"{self.data_dir}/subscribers.json"
        with open(subs_file, 'w') as f:
            json.dump({
                email: {
                    "email": sub.email,
                    "name": sub.name,
                    "tags": sub.tags,
                    "subscribed_at": sub.subscribed_at,
                    "products_purchased": sub.products_purchased,
                    "sequences_active": sub.sequences_active,
                    "sequences_completed": sub.sequences_completed,
                    "is_active": sub.is_active,
                    "custom_fields": sub.custom_fields
                }
                for email, sub in self.subscribers.items()
            }, f, indent=2)

        emails_file = f"{self.data_dir}/scheduled_emails.json"
        with open(emails_file, 'w') as f:
            json.dump([
                {
                    "email_id": e.email_id,
                    "to_email": e.to_email,
                    "template_id": e.template_id,
                    "data": e.data,
                    "send_at": e.send_at.isoformat(),
                    "status": e.status.value,
                    "sent_at": e.sent_at.isoformat() if e.sent_at else None,
                    "opened_at": e.opened_at.isoformat() if e.opened_at else None,
                    "campaign_id": e.campaign_id
                }
                for e in self.scheduled_emails
            ], f, indent=2)

    def add_subscriber(self, email: str, name: str = "", tags: List[str] = None,
                       source: str = "website") -> Subscriber:
        """Add a new subscriber"""
        if email in self.subscribers:
            # Update existing
            sub = self.subscribers[email]
            if name:
                sub.name = name
            if tags:
                sub.tags = list(set(sub.tags + tags))
            return sub

        sub = Subscriber(
            email=email,
            name=name,
            tags=tags or [source]
        )
        self.subscribers[email] = sub
        self._save_data()

        # Trigger welcome sequence
        self.trigger_sequence(email, "welcome")

        return sub

    def trigger_sequence(self, email: str, sequence_id: str, data: dict = None):
        """Trigger an email sequence for a subscriber"""
        sub = self.subscribers.get(email)
        if not sub or not sub.is_active:
            return

        sequence = self.sequences.get(sequence_id)
        if not sequence or not sequence.is_active:
            return

        if sequence_id in sub.sequences_active or sequence_id in sub.sequences_completed:
            return  # Already in this sequence

        sub.sequences_active.append(sequence_id)

        # Schedule all emails in the sequence
        base_time = datetime.now()
        for email_config in sequence.emails:
            template = self.templates.get(email_config["template_id"])
            if not template:
                continue

            send_at = base_time + timedelta(
                days=email_config.get("delay_days", 0),
                hours=email_config.get("delay_hours", 0)
            )

            email_data = data or {}
            email_data["name"] = sub.name or "there"

            scheduled = ScheduledEmail(
                email_id=f"em_{hashlib.md5(f'{email}{send_at}'.encode()).hexdigest()[:12]}",
                to_email=email,
                template_id=email_config["template_id"],
                data=email_data,
                send_at=send_at,
                campaign_id=sequence_id
            )
            self.scheduled_emails.append(scheduled)

        self._save_data()

    def get_emails_to_send(self) -> List[ScheduledEmail]:
        """Get all emails that should be sent now"""
        now = datetime.now()
        return [
            e for e in self.scheduled_emails
            if e.status == EmailStatus.SCHEDULED and e.send_at <= now
        ]

    def mark_sent(self, email_id: str):
        """Mark an email as sent"""
        for email in self.scheduled_emails:
            if email.email_id == email_id:
                email.status = EmailStatus.SENT
                email.sent_at = datetime.now()
                break
        self._save_data()

    def mark_opened(self, email_id: str):
        """Mark an email as opened"""
        for email in self.scheduled_emails:
            if email.email_id == email_id:
                email.status = EmailStatus.OPENED
                email.opened_at = datetime.now()
                break
        self._save_data()

    def unsubscribe(self, email: str):
        """Unsubscribe an email"""
        if email in self.subscribers:
            self.subscribers[email].is_active = False
            # Cancel pending emails
            for scheduled in self.scheduled_emails:
                if scheduled.to_email == email and scheduled.status == EmailStatus.SCHEDULED:
                    scheduled.status = EmailStatus.UNSUBSCRIBED
            self._save_data()

    def record_purchase(self, email: str, product_ids: List[str], order_data: dict):
        """Record a purchase and trigger post-purchase sequence"""
        sub = self.subscribers.get(email)
        if not sub:
            sub = self.add_subscriber(email, tags=["customer"])

        sub.products_purchased.extend(product_ids)
        sub.tags = list(set(sub.tags + ["customer"]))

        # Trigger post-purchase sequence
        self.trigger_sequence(email, "post_purchase", order_data)
        self._save_data()

    def record_cart_abandonment(self, email: str, cart_data: dict):
        """Record cart abandonment and trigger recovery sequence"""
        sub = self.subscribers.get(email)
        if not sub:
            sub = self.add_subscriber(email, tags=["abandoned_cart"])

        self.trigger_sequence(email, "abandoned_cart", cart_data)

    def get_stats(self) -> dict:
        """Get email marketing statistics"""
        all_emails = self.scheduled_emails
        all_subs = list(self.subscribers.values())

        sent = [e for e in all_emails if e.status in [EmailStatus.SENT, EmailStatus.OPENED, EmailStatus.CLICKED]]
        opened = [e for e in all_emails if e.status in [EmailStatus.OPENED, EmailStatus.CLICKED]]

        return {
            "total_subscribers": len(all_subs),
            "active_subscribers": len([s for s in all_subs if s.is_active]),
            "customers": len([s for s in all_subs if s.products_purchased]),
            "emails_scheduled": len([e for e in all_emails if e.status == EmailStatus.SCHEDULED]),
            "emails_sent": len(sent),
            "emails_opened": len(opened),
            "open_rate": f"{len(opened) / len(sent) * 100:.1f}%" if sent else "N/A",
            "unsubscribed": len([s for s in all_subs if not s.is_active]),
            "by_sequence": {
                seq_id: len([e for e in all_emails if e.campaign_id == seq_id])
                for seq_id in self.sequences.keys()
            }
        }

    def render_email(self, email_id: str) -> Optional[dict]:
        """Render a scheduled email for preview/sending"""
        for scheduled in self.scheduled_emails:
            if scheduled.email_id == email_id:
                template = self.templates.get(scheduled.template_id)
                if template:
                    return {
                        "to": scheduled.to_email,
                        **template.render(scheduled.data)
                    }
        return None


# =============================================================================
# CLI INTERFACE
# =============================================================================

def main():
    automation = EmailAutomation()

    print("\n" + "=" * 60)
    print("  EMAIL MARKETING AUTOMATION")
    print("=" * 60)

    while True:
        print("\nOptions:")
        print("  1. Add subscriber")
        print("  2. View subscribers")
        print("  3. View pending emails")
        print("  4. Process pending emails (simulate send)")
        print("  5. Record test purchase")
        print("  6. View statistics")
        print("  7. Preview email template")
        print("  8. Exit")

        choice = input("\nChoice: ").strip()

        if choice == "1":
            email = input("Email: ").strip()
            name = input("Name (optional): ").strip()
            sub = automation.add_subscriber(email, name)
            print(f"\nAdded subscriber: {sub.email}")
            print(f"Welcome sequence triggered!")

        elif choice == "2":
            subs = list(automation.subscribers.values())
            print(f"\nTotal subscribers: {len(subs)}")
            for sub in subs[:20]:
                status = "active" if sub.is_active else "unsubscribed"
                tags = ", ".join(sub.tags) if sub.tags else "none"
                print(f"  {sub.email} ({sub.name or 'no name'}) - {status} - tags: {tags}")

        elif choice == "3":
            pending = [e for e in automation.scheduled_emails if e.status == EmailStatus.SCHEDULED]
            print(f"\nPending emails: {len(pending)}")
            for email in pending[:10]:
                template = automation.templates.get(email.template_id)
                template_name = template.name if template else email.template_id
                print(f"  [{email.email_id}] {email.to_email} - {template_name} - {email.send_at}")

        elif choice == "4":
            to_send = automation.get_emails_to_send()
            print(f"\nEmails to send: {len(to_send)}")
            for email in to_send:
                rendered = automation.render_email(email.email_id)
                if rendered:
                    print(f"\n--- Sending to: {rendered['to']} ---")
                    print(f"Subject: {rendered['subject']}")
                    print(f"[Body preview: {rendered['body'][:100]}...]")
                    automation.mark_sent(email.email_id)
                    print("✓ Marked as sent")

        elif choice == "5":
            email = input("Customer email: ").strip()
            automation.record_purchase(
                email,
                product_ids=["regex-practice-lab"],
                order_data={
                    "order_id": "ORD-TEST-001",
                    "order_items": "Regex Practice Lab - $29.00",
                    "total": "29.00",
                    "delivery_info": "Download link: https://...",
                    "guide_url": "https://automatehub.com/guide",
                    "product_name": "Regex Practice Lab",
                    "product_id": "regex-practice-lab",
                    "first_use_case": "email validation patterns",
                    "hidden_feature": "the visual regex breakdown mode"
                }
            )
            print(f"\nPurchase recorded for {email}")
            print("Post-purchase sequence triggered!")

        elif choice == "6":
            stats = automation.get_stats()
            print(f"\n{'='*40}")
            print("EMAIL MARKETING STATS")
            print(f"{'='*40}")
            print(f"Total Subscribers: {stats['total_subscribers']}")
            print(f"Active Subscribers: {stats['active_subscribers']}")
            print(f"Customers: {stats['customers']}")
            print(f"Emails Scheduled: {stats['emails_scheduled']}")
            print(f"Emails Sent: {stats['emails_sent']}")
            print(f"Emails Opened: {stats['emails_opened']}")
            print(f"Open Rate: {stats['open_rate']}")
            print(f"Unsubscribed: {stats['unsubscribed']}")
            print("\nBy Sequence:")
            for seq, count in stats['by_sequence'].items():
                print(f"  {seq}: {count} emails")

        elif choice == "7":
            print("\nAvailable templates:")
            for tid, template in automation.templates.items():
                print(f"  {tid}: {template.name}")
            tid = input("\nTemplate ID: ").strip()
            if tid in automation.templates:
                template = automation.templates[tid]
                test_data = {var: f"[{var}]" for var in template.variables}
                rendered = template.render(test_data)
                print(f"\n{'='*40}")
                print(f"Subject: {rendered['subject']}")
                print(f"{'='*40}")
                print(rendered['body'])
            else:
                print("Template not found.")

        elif choice == "8":
            print("\nGoodbye!")
            break

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
