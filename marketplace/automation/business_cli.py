#!/usr/bin/env python3
"""
AutomateHub Business Operations CLI
Unified command center for all business workflows
"""

import os
import sys
import json
from datetime import datetime, timedelta
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automation.order_fulfillment import FulfillmentEngine, OrderStatus
from automation.email_automation import EmailAutomation, EmailStatus
from automation.analytics import AnalyticsEngine

# =============================================================================
# BUSINESS OPERATIONS CENTER
# =============================================================================

class BusinessOperations:
    """Unified business operations manager"""

    def __init__(self):
        self.fulfillment = FulfillmentEngine()
        self.email = EmailAutomation()
        self.analytics = AnalyticsEngine()

    def get_business_health(self) -> dict:
        """Get overall business health metrics"""
        # Fulfillment stats
        fulfillment_stats = self.fulfillment.get_stats()

        # Email stats
        email_stats = self.email.get_stats()

        # Analytics summary
        analytics_summary = self.analytics.get_dashboard_summary()

        # Calculate health score (0-100)
        health_factors = []

        # Factor 1: Order fulfillment speed (all orders processed = 100)
        pending = fulfillment_stats.get("pending_fulfillment", 0)
        total = fulfillment_stats.get("total_orders", 1)
        fulfillment_score = 100 if pending == 0 else max(0, 100 - (pending / total * 100))
        health_factors.append(("Fulfillment", fulfillment_score))

        # Factor 2: Email engagement
        open_rate_str = email_stats.get("open_rate", "0%")
        try:
            open_rate = float(open_rate_str.replace("%", ""))
            email_score = min(100, open_rate * 2)  # 50% open rate = 100 score
        except:
            email_score = 50
        health_factors.append(("Email Engagement", email_score))

        # Factor 3: Revenue trend (week over week)
        weekly = self.analytics.get_weekly_report()
        monthly = self.analytics.get_monthly_report()
        if monthly["total_revenue"] > 0:
            weekly_pct = (weekly["total_revenue"] / (monthly["total_revenue"] / 4)) * 100
            revenue_score = min(100, weekly_pct)
        else:
            revenue_score = 50
        health_factors.append(("Revenue Trend", revenue_score))

        overall_health = sum(f[1] for f in health_factors) / len(health_factors)

        return {
            "overall_health_score": round(overall_health, 1),
            "health_factors": health_factors,
            "today": analytics_summary.get("today", {}),
            "this_week": analytics_summary.get("this_week", {}),
            "this_month": analytics_summary.get("this_month", {}),
            "pending_orders": pending,
            "active_subscribers": email_stats.get("active_subscribers", 0),
            "emails_pending": email_stats.get("emails_scheduled", 0)
        }

    def process_all_pending(self) -> dict:
        """Process all pending business tasks"""
        results = {
            "orders_processed": 0,
            "emails_sent": 0,
            "errors": []
        }

        # Process pending orders
        pending_orders = self.fulfillment.get_pending_orders()
        for order in pending_orders:
            try:
                result = self.fulfillment.process_order(order.order_id)
                if "error" not in result:
                    results["orders_processed"] += 1

                    # Track in analytics
                    self.analytics.track_order(
                        order_id=order.order_id,
                        customer_email=order.customer.email,
                        items=[{
                            "product_id": item.product_id,
                            "product_name": item.product_name,
                            "price": item.price,
                            "quantity": item.quantity
                        } for item in order.items],
                        total=order.total,
                        is_new_customer=True  # Simplified for now
                    )

                    # Record purchase for email automation
                    self.email.record_purchase(
                        email=order.customer.email,
                        product_ids=[item.product_id for item in order.items],
                        order_data={
                            "name": order.customer.name,
                            "order_id": order.order_id,
                            "order_items": "\n".join([f"- {i.product_name}: ${i.price:.2f}" for i in order.items]),
                            "total": f"{order.total:.2f}",
                            "delivery_info": json.dumps(order.delivery_data, indent=2),
                            "guide_url": "https://automatehub.com/getting-started",
                            "product_name": order.items[0].product_name if order.items else "your product",
                            "product_id": order.items[0].product_id if order.items else "",
                            "first_use_case": "the first exercise",
                            "hidden_feature": "keyboard shortcuts"
                        }
                    )
                else:
                    results["errors"].append(f"Order {order.order_id}: {result['error']}")
            except Exception as e:
                results["errors"].append(f"Order {order.order_id}: {str(e)}")

        # Process pending emails
        pending_emails = self.email.get_emails_to_send()
        for email in pending_emails:
            try:
                self.email.mark_sent(email.email_id)
                results["emails_sent"] += 1
            except Exception as e:
                results["errors"].append(f"Email {email.email_id}: {str(e)}")

        return results

    def daily_report(self) -> str:
        """Generate daily business report"""
        health = self.get_business_health()
        daily = self.analytics.get_daily_report()
        funnel = self.analytics.get_conversion_funnel()

        report = f"""
================================================================================
                    AUTOMATEHUB DAILY BUSINESS REPORT
                    {datetime.now().strftime("%A, %B %d, %Y")}
================================================================================

BUSINESS HEALTH SCORE: {health['overall_health_score']}/100
{'-'*40}
"""
        for factor, score in health['health_factors']:
            bar = '█' * int(score / 10) + '░' * (10 - int(score / 10))
            report += f"  {factor:20} [{bar}] {score:.0f}%\n"

        report += f"""
TODAY'S METRICS
{'-'*40}
  Revenue:          ${daily['revenue']:.2f}
  Net Revenue:      ${daily['net_revenue']:.2f}
  Orders:           {daily['orders']}
  Avg Order Value:  ${daily['avg_order_value']:.2f}
  New Customers:    {daily['new_customers']}
  Email Signups:    {daily['email_signups']}

CONVERSION FUNNEL
{'-'*40}
  Visitors → Cart:     {funnel['visitor_to_cart']}
  Cart → Checkout:     {funnel['cart_to_checkout']}
  Checkout → Order:    {funnel['checkout_to_order']}
  Overall Conversion:  {funnel['overall_conversion']}

PENDING TASKS
{'-'*40}
  Orders to Fulfill:   {health['pending_orders']}
  Emails to Send:      {health['emails_pending']}

QUICK ACTIONS
{'-'*40}
  • Run 'process' to fulfill pending orders and send emails
  • Run 'weekly' for weekly performance report
  • Run 'products' for product performance breakdown
================================================================================
"""
        return report

    def weekly_report(self) -> str:
        """Generate weekly business report"""
        weekly = self.analytics.get_weekly_report()
        products = self.analytics.get_product_report()[:5]

        report = f"""
================================================================================
                    AUTOMATEHUB WEEKLY BUSINESS REPORT
                    {weekly['period']}
================================================================================

REVENUE SUMMARY
{'-'*40}
  Total Revenue:     ${weekly['total_revenue']:.2f}
  Net Revenue:       ${weekly['net_revenue']:.2f}
  Total Orders:      {weekly['total_orders']}
  Avg Daily Revenue: ${weekly['avg_daily_revenue']:.2f}
  New Customers:     {weekly['new_customers']}
  Email Signups:     {weekly['email_signups']}

DAILY REVENUE TREND
{'-'*40}
"""
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        max_rev = max(weekly['daily_revenue_trend']) if weekly['daily_revenue_trend'] else 1
        for i, (day, rev) in enumerate(zip(days, weekly['daily_revenue_trend'])):
            bar_len = int(rev / max_rev * 30) if max_rev > 0 else 0
            bar = '█' * bar_len
            report += f"  {day}: ${rev:7.2f} {bar}\n"

        report += f"""
TOP PRODUCTS
{'-'*40}
"""
        for i, p in enumerate(products, 1):
            report += f"  {i}. {p['product_name'][:30]:30} ${p['revenue']:.2f} ({p['units_sold']} units)\n"

        report += """
================================================================================
"""
        return report


# =============================================================================
# CLI INTERFACE
# =============================================================================

def print_header():
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║     █████╗ ██╗   ██╗████████╗ ██████╗ ███╗   ███╗ █████╗ ████████╗███████╗   ║
║    ██╔══██╗██║   ██║╚══██╔══╝██╔═══██╗████╗ ████║██╔══██╗╚══██╔══╝██╔════╝   ║
║    ███████║██║   ██║   ██║   ██║   ██║██╔████╔██║███████║   ██║   █████╗     ║
║    ██╔══██║██║   ██║   ██║   ██║   ██║██║╚██╔╝██║██╔══██║   ██║   ██╔══╝     ║
║    ██║  ██║╚██████╔╝   ██║   ╚██████╔╝██║ ╚═╝ ██║██║  ██║   ██║   ███████╗   ║
║    ╚═╝  ╚═╝ ╚═════╝    ╚═╝    ╚═════╝ ╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝   ╚══════╝   ║
║                                                                              ║
║                    H U B   B U S I N E S S   O P S                           ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")

def main():
    ops = BusinessOperations()

    print_header()

    # Show quick health check
    health = ops.get_business_health()
    print(f"  Business Health Score: {health['overall_health_score']}/100")
    print(f"  Today: ${health['today'].get('revenue', 0):.2f} revenue | {health['today'].get('orders', 0)} orders")
    print(f"  Pending: {health['pending_orders']} orders | {health['emails_pending']} emails")
    print()

    while True:
        print("\nCommands:")
        print("  daily     - Daily business report")
        print("  weekly    - Weekly business report")
        print("  monthly   - Monthly business report")
        print("  health    - Business health check")
        print("  process   - Process all pending tasks")
        print("  products  - Product performance")
        print("  orders    - Order management")
        print("  email     - Email marketing")
        print("  analytics - Analytics deep dive")
        print("  simulate  - Generate test data")
        print("  exit      - Exit")

        cmd = input("\n> ").strip().lower()

        if cmd == "daily":
            print(ops.daily_report())

        elif cmd == "weekly":
            print(ops.weekly_report())

        elif cmd == "monthly":
            report = ops.analytics.get_monthly_report()
            print(f"\n{'='*60}")
            print("MONTHLY REPORT")
            print(f"{'='*60}")
            print(f"Period: {report['period']}")
            print(f"Total Revenue: ${report['total_revenue']:.2f}")
            print(f"Net Revenue: ${report['net_revenue']:.2f}")
            print(f"Total Orders: {report['total_orders']}")
            print(f"Avg Order Value: ${report['avg_order_value']:.2f}")
            print(f"New Customers: {report['new_customers']}")
            print(f"Refund Rate: {report['refund_rate']}")

        elif cmd == "health":
            health = ops.get_business_health()
            print(f"\n{'='*60}")
            print("BUSINESS HEALTH CHECK")
            print(f"{'='*60}")
            print(f"\nOverall Score: {health['overall_health_score']}/100")
            print("\nHealth Factors:")
            for factor, score in health['health_factors']:
                status = "✓" if score >= 70 else "⚠" if score >= 40 else "✗"
                print(f"  {status} {factor}: {score:.0f}%")
            print(f"\nPending Orders: {health['pending_orders']}")
            print(f"Active Subscribers: {health['active_subscribers']}")
            print(f"Pending Emails: {health['emails_pending']}")

        elif cmd == "process":
            print("\nProcessing all pending tasks...")
            results = ops.process_all_pending()
            print(f"\nResults:")
            print(f"  Orders Processed: {results['orders_processed']}")
            print(f"  Emails Sent: {results['emails_sent']}")
            if results['errors']:
                print(f"  Errors: {len(results['errors'])}")
                for err in results['errors'][:5]:
                    print(f"    - {err}")

        elif cmd == "products":
            products = ops.analytics.get_product_report()
            print(f"\n{'='*60}")
            print("PRODUCT PERFORMANCE")
            print(f"{'='*60}")
            if products:
                for p in products:
                    print(f"\n{p['product_name']}")
                    print(f"  Revenue: ${p['revenue']:.2f} | Units: {p['units_sold']}")
                    print(f"  Rating: {p['avg_rating']:.1f}/5 ({p['review_count']} reviews)")
                    print(f"  Refund Rate: {p['refund_rate']}")
            else:
                print("No product data yet.")

        elif cmd == "orders":
            stats = ops.fulfillment.get_stats()
            print(f"\n{'='*60}")
            print("ORDER MANAGEMENT")
            print(f"{'='*60}")
            print(f"Total Orders: {stats['total_orders']}")
            print(f"Orders Today: {stats['orders_today']}")
            print(f"Revenue Today: ${stats['revenue_today']:.2f}")
            print(f"Revenue This Month: ${stats['revenue_this_month']:.2f}")
            print(f"Unique Customers: {stats['unique_customers']}")
            print(f"\nBy Status:")
            for status, count in stats['by_status'].items():
                if count > 0:
                    print(f"  {status}: {count}")

        elif cmd == "email":
            stats = ops.email.get_stats()
            print(f"\n{'='*60}")
            print("EMAIL MARKETING")
            print(f"{'='*60}")
            print(f"Total Subscribers: {stats['total_subscribers']}")
            print(f"Active Subscribers: {stats['active_subscribers']}")
            print(f"Customers: {stats['customers']}")
            print(f"Emails Sent: {stats['emails_sent']}")
            print(f"Open Rate: {stats['open_rate']}")
            print(f"Pending Emails: {stats['emails_scheduled']}")

        elif cmd == "analytics":
            funnel = ops.analytics.get_conversion_funnel()
            print(f"\n{'='*60}")
            print("CONVERSION FUNNEL")
            print(f"{'='*60}")
            print(f"Visitors:        {funnel['visitors']}")
            print(f"  ↓ {funnel['visitor_to_cart']}")
            print(f"Cart Additions:  {funnel['cart_additions']}")
            print(f"  ↓ {funnel['cart_to_checkout']}")
            print(f"Checkouts:       {funnel['checkouts_started']}")
            print(f"  ↓ {funnel['checkout_to_order']}")
            print(f"Orders:          {funnel['orders_completed']}")
            print(f"\nOverall: {funnel['overall_conversion']}")

        elif cmd == "simulate":
            print("\nGenerating sample data...")
            ops.analytics.generate_sample_data(30)
            # Also add some test subscribers
            for i in range(10):
                ops.email.add_subscriber(f"test{i}@example.com", f"Test User {i}")
            # And a test order
            order = ops.fulfillment.create_order(
                customer_email="customer@example.com",
                customer_name="Test Customer",
                items=[{
                    "product_id": "regex-practice-lab",
                    "product_name": "Regex Practice Lab",
                    "price": 29.00,
                    "delivery_type": "download"
                }],
                payment_id="pi_test_123"
            )
            print(f"Created test order: {order.order_id}")
            print("Sample data generated!")

        elif cmd == "exit":
            print("\nGoodbye! Keep automating! 🚀")
            break

        else:
            print("Unknown command. Type 'help' for available commands.")


if __name__ == "__main__":
    main()
