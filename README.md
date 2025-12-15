# AutomateHub - Python Projects Repository

Welcome to the AutomateHub codebase. This repository contains all projects, tools, and the marketplace platform for our automation tools business.

## Quick Links

- **Marketplace**: `marketplace/` - E-commerce platform for selling our tools
- **Business Ops**: `marketplace/automation/` - Order fulfillment, email, analytics
- **Products**: Individual tool projects ready for sale

---

## Repository Structure

```
PythonProjects/
├── marketplace/              # Main e-commerce platform
│   ├── app.py               # Flask web application
│   ├── product_catalog.py   # All 28 products defined here
│   ├── idea_generator.py    # Product idea generation system
│   ├── templates/           # HTML templates
│   ├── automation/          # Business workflow automation
│   │   ├── business_cli.py  # Unified command center
│   │   ├── order_fulfillment.py
│   │   ├── email_automation.py
│   │   └── analytics.py
│   └── marketing/           # Marketing materials
│
├── logic-learning-platform/  # Educational logic platform (Next.js + FastAPI)
├── resume-optimizer/         # ATS Resume Optimizer tool
├── invoice-processor/        # Invoice/Receipt processor
├── email_list_cleaner/       # Email list cleaning tool
├── file-renamer/            # Bulk file renaming tool
├── spreadsheet_manager/     # Spreadsheet management tool
├── secure-messenger/        # Encrypted messaging tool
└── Business Plan/           # Business planning documents
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- pip (Python package manager)
- Git

### Installation

```bash
# Clone the repository (after setup)
git clone https://github.com/[username]/automatehub.git
cd automatehub

# Install dependencies
pip install -r requirements.txt

# For the marketplace specifically
cd marketplace
pip install flask stripe
```

### Running the Marketplace

```bash
cd marketplace
python app.py
# Visit http://localhost:5000
```

### Running Business Operations CLI

```bash
cd marketplace
python -m automation.business_cli
```

---

## Key Systems

### 1. Marketplace (E-Commerce Platform)

The marketplace is our main sales platform built with Flask.

**Features:**
- 28 products across 7 categories
- Stripe payment integration
- Shopping cart & checkout
- Volume pricing for teams/institutions
- Product catalog management

**Key Files:**
- `app.py` - Main Flask application
- `product_catalog.py` - Product definitions and pricing
- `templates/` - All HTML templates

**Categories:**
| Category | Products | Focus |
|----------|----------|-------|
| Education | 7 | Learning platforms (Logic, SQL, Regex, Git, etc.) |
| Workflow | 8 | Productivity tools (Clipboard, Screenshots, etc.) |
| Career | 3 | Job search tools (Resume optimizer, tracker) |
| Business | 3 | Business automation (Invoice, Email cleaner) |
| Data | 2 | Data processing tools |
| Productivity | 3 | General productivity |
| Developer | 2 | Developer tools and templates |

### 2. Business Automation Suite

Located in `marketplace/automation/`, this handles all business operations.

**Components:**

| System | File | Purpose |
|--------|------|---------|
| Order Fulfillment | `order_fulfillment.py` | Process orders, generate licenses/downloads |
| Email Marketing | `email_automation.py` | Drip campaigns, sequences, subscriber management |
| Analytics | `analytics.py` | Revenue tracking, reports, conversion funnels |
| Command Center | `business_cli.py` | Unified CLI for all operations |

**CLI Commands:**
```
daily     - Daily business report
weekly    - Weekly business report
process   - Process all pending orders & emails
health    - Business health score
products  - Product performance
```

### 3. Product Idea Generator

Located at `marketplace/idea_generator.py`

Automatically generates new product ideas with:
- 17 curated high-quality ideas
- Random idea generation from templates
- Export to JSON
- Category filtering

```bash
cd marketplace
python idea_generator.py
```

---

## Product Catalog Overview

### Education Tools ($12-79)
1. **Logic Learning Platform** - Interactive formal logic course
2. **Regex Practice Lab** - 200+ regex challenges
3. **SQL Query Trainer** - Real database practice
4. **Algorithm Visualizer** - Visual algorithm animations
5. **Git Simulation Trainer** - Safe Git sandbox
6. **Code Typing Trainer** - Programming-focused typing

### Workflow Tools ($15-99/mo)
1. **Clipboard History Manager** - Never lose copied text
2. **Meeting Notes Automator** - Transcription + action items
3. **Daily Workflow Logger** - Time tracking
4. **Smart Bookmark Manager** - AI bookmark organization
5. **Email Template Engine** - Personalized emails at scale
6. **Screenshot Organizer** - OCR search for screenshots
7. **Personal Knowledge Base** - Bi-directional note linking

### Bundles
1. **Developer Education Bundle** - $99 (6 products, $155 value)
2. **Workflow Optimization Bundle** - $79 (6 products, $126 value)
3. **Complete AutomateHub Toolkit** - $499 (all 25+ products)

---

## Development Workflow

### Adding a New Product

1. Add product definition to `marketplace/product_catalog.py`
2. Create the actual tool in its own directory
3. Add marketing copy to `marketplace/marketing/product_copy.md`
4. Test locally with `python app.py`

### Processing Orders

Orders flow through this pipeline:
```
Payment (Stripe) → Order Created → Fulfillment Engine →
License/Download Generated → Delivery Email → Welcome Sequence
```

### Tracking Analytics

All business events are tracked automatically:
- Page views, cart additions, orders
- Email opens, clicks, unsubscribes
- Product performance, conversion funnels

---

## Environment Variables

Create a `.env` file in the marketplace directory:

```env
# Flask
SECRET_KEY=your-secret-key-here
FLASK_ENV=development

# Stripe (get from stripe.com dashboard)
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Email (for production)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password
```

---

## Partner Roles & Access

### Kade Meyer (Founder)
- Full access to all systems
- Product development
- Technical architecture

### Partner Access
- Business operations CLI
- Analytics dashboards
- Marketing materials
- Product catalog management

---

## Key Metrics to Track

### Daily
- Revenue
- Orders
- New customers
- Email signups

### Weekly
- Revenue trend
- Top products
- Conversion rate
- Email open rate

### Monthly
- Total revenue vs goal
- Customer acquisition cost
- Refund rate
- Product performance

---

## Deployment Checklist

Before going live:

- [ ] Set up production Stripe keys
- [ ] Configure email sending (SMTP)
- [ ] Set strong SECRET_KEY
- [ ] Enable HTTPS
- [ ] Set up database backups
- [ ] Configure error monitoring
- [ ] Test payment flow end-to-end
- [ ] Review security settings

---

## Support & Contact

- **Email**: hello@automatehub.com
- **Discord**: discord.gg/automatehub

---

## License

Proprietary - All rights reserved. This code is confidential business property.

---

*Last updated: December 2025*
