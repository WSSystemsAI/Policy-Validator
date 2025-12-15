"""
AutomateHub Business Automation Suite

Modules:
- order_fulfillment: Automated order processing and delivery
- email_automation: Email marketing sequences and campaigns
- analytics: Business metrics and reporting
- business_cli: Unified command center
"""

from .order_fulfillment import FulfillmentEngine, Order, Customer, OrderStatus
from .email_automation import EmailAutomation, Subscriber, EmailStatus
from .analytics import AnalyticsEngine

__all__ = [
    'FulfillmentEngine',
    'EmailAutomation',
    'AnalyticsEngine',
    'Order',
    'Customer',
    'Subscriber',
    'OrderStatus',
    'EmailStatus'
]
