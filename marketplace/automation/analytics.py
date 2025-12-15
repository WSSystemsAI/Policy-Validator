#!/usr/bin/env python3
"""
Business Analytics Dashboard
Track revenue, customers, products, and key metrics
"""

import os
import json
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from collections import defaultdict
import statistics

# =============================================================================
# ANALYTICS MODELS
# =============================================================================

@dataclass
class DailyMetrics:
    date: str
    revenue: float = 0.0
    orders: int = 0
    new_customers: int = 0
    returning_customers: int = 0
    page_views: int = 0
    unique_visitors: int = 0
    cart_additions: int = 0
    abandoned_carts: int = 0
    email_signups: int = 0
    refunds: float = 0.0

@dataclass
class ProductMetrics:
    product_id: str
    product_name: str
    units_sold: int = 0
    revenue: float = 0.0
    refunds: int = 0
    avg_rating: float = 0.0
    review_count: int = 0

@dataclass
class CustomerMetrics:
    total_customers: int = 0
    new_today: int = 0
    new_this_week: int = 0
    new_this_month: int = 0
    repeat_customers: int = 0
    avg_order_value: float = 0.0
    customer_lifetime_value: float = 0.0

# =============================================================================
# ANALYTICS ENGINE
# =============================================================================

class AnalyticsEngine:
    """Business analytics and reporting engine"""

    def __init__(self, data_dir: str = "data/analytics"):
        self.data_dir = data_dir
        self.daily_metrics: Dict[str, DailyMetrics] = {}
        self.product_metrics: Dict[str, ProductMetrics] = {}
        self.events: List[dict] = []

        os.makedirs(data_dir, exist_ok=True)
        self._load_data()

    def _load_data(self):
        """Load analytics data from disk"""
        metrics_file = f"{self.data_dir}/daily_metrics.json"
        if os.path.exists(metrics_file):
            with open(metrics_file, 'r') as f:
                data = json.load(f)
                for date, metrics in data.items():
                    self.daily_metrics[date] = DailyMetrics(**metrics)

        products_file = f"{self.data_dir}/product_metrics.json"
        if os.path.exists(products_file):
            with open(products_file, 'r') as f:
                data = json.load(f)
                for pid, metrics in data.items():
                    self.product_metrics[pid] = ProductMetrics(**metrics)

        events_file = f"{self.data_dir}/events.json"
        if os.path.exists(events_file):
            with open(events_file, 'r') as f:
                self.events = json.load(f)

    def _save_data(self):
        """Save analytics data to disk"""
        metrics_file = f"{self.data_dir}/daily_metrics.json"
        with open(metrics_file, 'w') as f:
            json.dump({
                date: {
                    "date": m.date,
                    "revenue": m.revenue,
                    "orders": m.orders,
                    "new_customers": m.new_customers,
                    "returning_customers": m.returning_customers,
                    "page_views": m.page_views,
                    "unique_visitors": m.unique_visitors,
                    "cart_additions": m.cart_additions,
                    "abandoned_carts": m.abandoned_carts,
                    "email_signups": m.email_signups,
                    "refunds": m.refunds
                }
                for date, m in self.daily_metrics.items()
            }, f, indent=2)

        products_file = f"{self.data_dir}/product_metrics.json"
        with open(products_file, 'w') as f:
            json.dump({
                pid: {
                    "product_id": m.product_id,
                    "product_name": m.product_name,
                    "units_sold": m.units_sold,
                    "revenue": m.revenue,
                    "refunds": m.refunds,
                    "avg_rating": m.avg_rating,
                    "review_count": m.review_count
                }
                for pid, m in self.product_metrics.items()
            }, f, indent=2)

        events_file = f"{self.data_dir}/events.json"
        with open(events_file, 'w') as f:
            json.dump(self.events[-10000:], f)  # Keep last 10k events

    def _get_today(self) -> str:
        return datetime.now().strftime("%Y-%m-%d")

    def _ensure_daily_metrics(self, date: str = None):
        date = date or self._get_today()
        if date not in self.daily_metrics:
            self.daily_metrics[date] = DailyMetrics(date=date)
        return self.daily_metrics[date]

    # -------------------------------------------------------------------------
    # EVENT TRACKING
    # -------------------------------------------------------------------------

    def track_event(self, event_type: str, data: dict = None):
        """Track a generic event"""
        event = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data or {}
        }
        self.events.append(event)
        self._save_data()

    def track_page_view(self, page: str, visitor_id: str = None):
        """Track a page view"""
        metrics = self._ensure_daily_metrics()
        metrics.page_views += 1
        self.track_event("page_view", {"page": page, "visitor_id": visitor_id})
        self._save_data()

    def track_order(self, order_id: str, customer_email: str, items: List[dict],
                    total: float, is_new_customer: bool = False):
        """Track an order"""
        metrics = self._ensure_daily_metrics()
        metrics.revenue += total
        metrics.orders += 1

        if is_new_customer:
            metrics.new_customers += 1
        else:
            metrics.returning_customers += 1

        # Update product metrics
        for item in items:
            pid = item.get("product_id")
            if pid:
                if pid not in self.product_metrics:
                    self.product_metrics[pid] = ProductMetrics(
                        product_id=pid,
                        product_name=item.get("product_name", pid)
                    )
                pm = self.product_metrics[pid]
                pm.units_sold += item.get("quantity", 1)
                pm.revenue += item.get("price", 0) * item.get("quantity", 1)

        self.track_event("order", {
            "order_id": order_id,
            "customer": customer_email,
            "total": total,
            "items": len(items)
        })
        self._save_data()

    def track_refund(self, order_id: str, amount: float, product_id: str = None):
        """Track a refund"""
        metrics = self._ensure_daily_metrics()
        metrics.refunds += amount

        if product_id and product_id in self.product_metrics:
            self.product_metrics[product_id].refunds += 1

        self.track_event("refund", {"order_id": order_id, "amount": amount})
        self._save_data()

    def track_cart_addition(self, product_id: str):
        """Track adding to cart"""
        metrics = self._ensure_daily_metrics()
        metrics.cart_additions += 1
        self.track_event("cart_add", {"product_id": product_id})
        self._save_data()

    def track_abandoned_cart(self, email: str = None):
        """Track abandoned cart"""
        metrics = self._ensure_daily_metrics()
        metrics.abandoned_carts += 1
        self.track_event("cart_abandoned", {"email": email})
        self._save_data()

    def track_email_signup(self, email: str, source: str = "website"):
        """Track email signup"""
        metrics = self._ensure_daily_metrics()
        metrics.email_signups += 1
        self.track_event("email_signup", {"email": email, "source": source})
        self._save_data()

    def track_review(self, product_id: str, rating: int):
        """Track a product review"""
        if product_id in self.product_metrics:
            pm = self.product_metrics[product_id]
            # Update average rating
            total = pm.avg_rating * pm.review_count + rating
            pm.review_count += 1
            pm.avg_rating = total / pm.review_count
            self.track_event("review", {"product_id": product_id, "rating": rating})
            self._save_data()

    # -------------------------------------------------------------------------
    # REPORTING
    # -------------------------------------------------------------------------

    def get_daily_report(self, date: str = None) -> dict:
        """Get metrics for a specific day"""
        date = date or self._get_today()
        metrics = self.daily_metrics.get(date, DailyMetrics(date=date))

        conversion_rate = 0.0
        if metrics.unique_visitors > 0:
            conversion_rate = metrics.orders / metrics.unique_visitors * 100

        cart_abandonment_rate = 0.0
        total_carts = metrics.cart_additions
        if total_carts > 0:
            cart_abandonment_rate = metrics.abandoned_carts / total_carts * 100

        return {
            "date": date,
            "revenue": metrics.revenue,
            "net_revenue": metrics.revenue - metrics.refunds,
            "orders": metrics.orders,
            "avg_order_value": metrics.revenue / metrics.orders if metrics.orders > 0 else 0,
            "new_customers": metrics.new_customers,
            "returning_customers": metrics.returning_customers,
            "page_views": metrics.page_views,
            "unique_visitors": metrics.unique_visitors,
            "conversion_rate": f"{conversion_rate:.2f}%",
            "cart_additions": metrics.cart_additions,
            "abandoned_carts": metrics.abandoned_carts,
            "cart_abandonment_rate": f"{cart_abandonment_rate:.1f}%",
            "email_signups": metrics.email_signups,
            "refunds": metrics.refunds
        }

    def get_weekly_report(self) -> dict:
        """Get metrics for the past 7 days"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        totals = {
            "revenue": 0.0,
            "orders": 0,
            "new_customers": 0,
            "page_views": 0,
            "email_signups": 0,
            "refunds": 0.0
        }

        daily_revenue = []

        current = start_date
        while current <= end_date:
            date_str = current.strftime("%Y-%m-%d")
            if date_str in self.daily_metrics:
                m = self.daily_metrics[date_str]
                totals["revenue"] += m.revenue
                totals["orders"] += m.orders
                totals["new_customers"] += m.new_customers
                totals["page_views"] += m.page_views
                totals["email_signups"] += m.email_signups
                totals["refunds"] += m.refunds
                daily_revenue.append(m.revenue)
            else:
                daily_revenue.append(0)
            current += timedelta(days=1)

        return {
            "period": f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            "total_revenue": totals["revenue"],
            "net_revenue": totals["revenue"] - totals["refunds"],
            "total_orders": totals["orders"],
            "avg_daily_revenue": totals["revenue"] / 7,
            "avg_daily_orders": totals["orders"] / 7,
            "new_customers": totals["new_customers"],
            "page_views": totals["page_views"],
            "email_signups": totals["email_signups"],
            "daily_revenue_trend": daily_revenue
        }

    def get_monthly_report(self) -> dict:
        """Get metrics for the past 30 days"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)

        totals = {
            "revenue": 0.0,
            "orders": 0,
            "new_customers": 0,
            "page_views": 0,
            "email_signups": 0,
            "refunds": 0.0
        }

        weekly_revenue = [0, 0, 0, 0]

        current = start_date
        week = 0
        while current <= end_date:
            date_str = current.strftime("%Y-%m-%d")
            if date_str in self.daily_metrics:
                m = self.daily_metrics[date_str]
                totals["revenue"] += m.revenue
                totals["orders"] += m.orders
                totals["new_customers"] += m.new_customers
                totals["page_views"] += m.page_views
                totals["email_signups"] += m.email_signups
                totals["refunds"] += m.refunds
                weekly_revenue[min(week, 3)] += m.revenue

            if (current - start_date).days % 7 == 0 and current != start_date:
                week += 1
            current += timedelta(days=1)

        return {
            "period": f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            "total_revenue": totals["revenue"],
            "net_revenue": totals["revenue"] - totals["refunds"],
            "total_orders": totals["orders"],
            "avg_order_value": totals["revenue"] / totals["orders"] if totals["orders"] > 0 else 0,
            "new_customers": totals["new_customers"],
            "page_views": totals["page_views"],
            "email_signups": totals["email_signups"],
            "refund_rate": f"{(totals['refunds'] / totals['revenue'] * 100):.1f}%" if totals["revenue"] > 0 else "0%",
            "weekly_revenue_trend": weekly_revenue
        }

    def get_product_report(self) -> List[dict]:
        """Get product performance report"""
        products = []
        for pid, pm in self.product_metrics.items():
            products.append({
                "product_id": pm.product_id,
                "product_name": pm.product_name,
                "units_sold": pm.units_sold,
                "revenue": pm.revenue,
                "avg_order_value": pm.revenue / pm.units_sold if pm.units_sold > 0 else 0,
                "refunds": pm.refunds,
                "refund_rate": f"{pm.refunds / pm.units_sold * 100:.1f}%" if pm.units_sold > 0 else "0%",
                "avg_rating": pm.avg_rating,
                "review_count": pm.review_count
            })

        # Sort by revenue
        products.sort(key=lambda x: x["revenue"], reverse=True)
        return products

    def get_conversion_funnel(self) -> dict:
        """Get conversion funnel metrics"""
        today = self._get_today()
        m = self.daily_metrics.get(today, DailyMetrics(date=today))

        funnel = {
            "visitors": m.unique_visitors or m.page_views // 3,  # Estimate if no tracking
            "cart_additions": m.cart_additions,
            "checkouts_started": m.cart_additions - m.abandoned_carts,
            "orders_completed": m.orders,
        }

        # Calculate conversion rates
        funnel["visitor_to_cart"] = f"{(funnel['cart_additions'] / funnel['visitors'] * 100):.1f}%" if funnel["visitors"] > 0 else "0%"
        funnel["cart_to_checkout"] = f"{(funnel['checkouts_started'] / funnel['cart_additions'] * 100):.1f}%" if funnel["cart_additions"] > 0 else "0%"
        funnel["checkout_to_order"] = f"{(funnel['orders_completed'] / funnel['checkouts_started'] * 100):.1f}%" if funnel["checkouts_started"] > 0 else "0%"
        funnel["overall_conversion"] = f"{(funnel['orders_completed'] / funnel['visitors'] * 100):.2f}%" if funnel["visitors"] > 0 else "0%"

        return funnel

    def get_dashboard_summary(self) -> dict:
        """Get high-level dashboard summary"""
        today = self.get_daily_report()
        weekly = self.get_weekly_report()
        monthly = self.get_monthly_report()
        products = self.get_product_report()

        top_products = products[:5] if products else []

        return {
            "today": {
                "revenue": today["revenue"],
                "orders": today["orders"],
                "new_customers": today["new_customers"]
            },
            "this_week": {
                "revenue": weekly["total_revenue"],
                "orders": weekly["total_orders"],
                "new_customers": weekly["new_customers"]
            },
            "this_month": {
                "revenue": monthly["total_revenue"],
                "orders": monthly["total_orders"],
                "new_customers": monthly["new_customers"]
            },
            "top_products": [
                {"name": p["product_name"], "revenue": p["revenue"], "units": p["units_sold"]}
                for p in top_products
            ],
            "health_metrics": {
                "avg_order_value": monthly["avg_order_value"],
                "refund_rate": monthly["refund_rate"],
                "email_signups": monthly["email_signups"]
            }
        }

    def generate_sample_data(self, days: int = 30):
        """Generate sample analytics data for testing"""
        import random

        for i in range(days):
            date = (datetime.now() - timedelta(days=days-i-1)).strftime("%Y-%m-%d")

            # Simulate growth trend
            base_orders = 3 + i // 5
            orders = random.randint(max(1, base_orders - 2), base_orders + 3)

            self.daily_metrics[date] = DailyMetrics(
                date=date,
                revenue=orders * random.uniform(25, 80),
                orders=orders,
                new_customers=random.randint(1, max(1, orders)),
                returning_customers=random.randint(0, max(0, orders - 1)),
                page_views=random.randint(50, 200) + orders * 10,
                unique_visitors=random.randint(30, 100) + orders * 5,
                cart_additions=orders + random.randint(2, 8),
                abandoned_carts=random.randint(1, 4),
                email_signups=random.randint(0, 5),
                refunds=random.uniform(0, 20) if random.random() < 0.2 else 0
            )

        # Sample product metrics
        products = [
            ("regex-practice-lab", "Regex Practice Lab"),
            ("sql-query-trainer", "SQL Query Trainer"),
            ("logic-learning-platform", "Logic Learning Platform"),
            ("education-bundle", "Developer Education Bundle"),
            ("clipboard-history-manager", "Clipboard History Manager"),
        ]

        for pid, name in products:
            units = random.randint(10, 50)
            self.product_metrics[pid] = ProductMetrics(
                product_id=pid,
                product_name=name,
                units_sold=units,
                revenue=units * random.uniform(20, 60),
                refunds=random.randint(0, 2),
                avg_rating=random.uniform(4.2, 5.0),
                review_count=random.randint(3, 15)
            )

        self._save_data()
        print(f"Generated {days} days of sample data")


# =============================================================================
# CLI INTERFACE
# =============================================================================

def main():
    analytics = AnalyticsEngine()

    print("\n" + "=" * 60)
    print("  BUSINESS ANALYTICS DASHBOARD")
    print("=" * 60)

    while True:
        print("\nOptions:")
        print("  1. Dashboard summary")
        print("  2. Daily report")
        print("  3. Weekly report")
        print("  4. Monthly report")
        print("  5. Product performance")
        print("  6. Conversion funnel")
        print("  7. Track test order")
        print("  8. Generate sample data")
        print("  9. Exit")

        choice = input("\nChoice: ").strip()

        if choice == "1":
            summary = analytics.get_dashboard_summary()
            print(f"\n{'='*50}")
            print("DASHBOARD SUMMARY")
            print(f"{'='*50}")
            print("\nTODAY:")
            print(f"  Revenue: ${summary['today']['revenue']:.2f}")
            print(f"  Orders: {summary['today']['orders']}")
            print(f"  New Customers: {summary['today']['new_customers']}")
            print("\nTHIS WEEK:")
            print(f"  Revenue: ${summary['this_week']['revenue']:.2f}")
            print(f"  Orders: {summary['this_week']['orders']}")
            print("\nTHIS MONTH:")
            print(f"  Revenue: ${summary['this_month']['revenue']:.2f}")
            print(f"  Orders: {summary['this_month']['orders']}")
            print(f"  AOV: ${summary['health_metrics']['avg_order_value']:.2f}")
            print(f"  Refund Rate: {summary['health_metrics']['refund_rate']}")
            if summary['top_products']:
                print("\nTOP PRODUCTS:")
                for p in summary['top_products']:
                    print(f"  {p['name']}: ${p['revenue']:.2f} ({p['units']} units)")

        elif choice == "2":
            report = analytics.get_daily_report()
            print(f"\n{'='*50}")
            print(f"DAILY REPORT - {report['date']}")
            print(f"{'='*50}")
            print(f"Revenue: ${report['revenue']:.2f}")
            print(f"Net Revenue: ${report['net_revenue']:.2f}")
            print(f"Orders: {report['orders']}")
            print(f"Avg Order Value: ${report['avg_order_value']:.2f}")
            print(f"New Customers: {report['new_customers']}")
            print(f"Returning Customers: {report['returning_customers']}")
            print(f"Page Views: {report['page_views']}")
            print(f"Conversion Rate: {report['conversion_rate']}")
            print(f"Cart Abandonment: {report['cart_abandonment_rate']}")
            print(f"Email Signups: {report['email_signups']}")

        elif choice == "3":
            report = analytics.get_weekly_report()
            print(f"\n{'='*50}")
            print(f"WEEKLY REPORT")
            print(f"{'='*50}")
            print(f"Period: {report['period']}")
            print(f"Total Revenue: ${report['total_revenue']:.2f}")
            print(f"Net Revenue: ${report['net_revenue']:.2f}")
            print(f"Total Orders: {report['total_orders']}")
            print(f"Avg Daily Revenue: ${report['avg_daily_revenue']:.2f}")
            print(f"New Customers: {report['new_customers']}")
            print(f"Email Signups: {report['email_signups']}")
            print(f"\nDaily Revenue Trend: {['$'+str(int(x)) for x in report['daily_revenue_trend']]}")

        elif choice == "4":
            report = analytics.get_monthly_report()
            print(f"\n{'='*50}")
            print(f"MONTHLY REPORT")
            print(f"{'='*50}")
            print(f"Period: {report['period']}")
            print(f"Total Revenue: ${report['total_revenue']:.2f}")
            print(f"Net Revenue: ${report['net_revenue']:.2f}")
            print(f"Total Orders: {report['total_orders']}")
            print(f"Avg Order Value: ${report['avg_order_value']:.2f}")
            print(f"New Customers: {report['new_customers']}")
            print(f"Refund Rate: {report['refund_rate']}")
            print(f"\nWeekly Revenue Trend: {['$'+str(int(x)) for x in report['weekly_revenue_trend']]}")

        elif choice == "5":
            products = analytics.get_product_report()
            print(f"\n{'='*50}")
            print("PRODUCT PERFORMANCE")
            print(f"{'='*50}")
            if products:
                for p in products:
                    print(f"\n{p['product_name']}")
                    print(f"  Units Sold: {p['units_sold']}")
                    print(f"  Revenue: ${p['revenue']:.2f}")
                    print(f"  Avg Rating: {p['avg_rating']:.1f} ({p['review_count']} reviews)")
                    print(f"  Refund Rate: {p['refund_rate']}")
            else:
                print("No product data yet.")

        elif choice == "6":
            funnel = analytics.get_conversion_funnel()
            print(f"\n{'='*50}")
            print("CONVERSION FUNNEL (Today)")
            print(f"{'='*50}")
            print(f"Visitors:        {funnel['visitors']}")
            print(f"  ↓ {funnel['visitor_to_cart']}")
            print(f"Cart Additions:  {funnel['cart_additions']}")
            print(f"  ↓ {funnel['cart_to_checkout']}")
            print(f"Checkouts:       {funnel['checkouts_started']}")
            print(f"  ↓ {funnel['checkout_to_order']}")
            print(f"Orders:          {funnel['orders_completed']}")
            print(f"\nOverall Conversion: {funnel['overall_conversion']}")

        elif choice == "7":
            analytics.track_order(
                order_id="ORD-TEST-001",
                customer_email="test@example.com",
                items=[
                    {"product_id": "regex-practice-lab", "product_name": "Regex Practice Lab", "price": 29.00, "quantity": 1}
                ],
                total=29.00,
                is_new_customer=True
            )
            print("\nTest order tracked!")

        elif choice == "8":
            days = input("Days of data to generate (default 30): ").strip()
            days = int(days) if days else 30
            analytics.generate_sample_data(days)

        elif choice == "9":
            print("\nGoodbye!")
            break

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
