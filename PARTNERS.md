# Partner Onboarding Guide

Welcome to AutomateHub! This guide will get you set up and collaborating on our projects.

---

## Quick Start (5 minutes)

### 1. Clone the Repository

```bash
git clone https://github.com/[username]/automatehub.git
cd automatehub
```

### 2. Install Dependencies

```bash
pip install flask stripe
```

### 3. Run the Marketplace

```bash
cd marketplace
python app.py
# Open http://localhost:5000
```

### 4. Run Business Operations

```bash
cd marketplace
python -m automation.business_cli
```

---

## Your First Day

### Explore the Codebase

1. **Read the main README.md** - Overview of all projects
2. **Browse the marketplace** - Run `python app.py` and click around
3. **Check the product catalog** - Open `marketplace/product_catalog.py`
4. **Try the business CLI** - Run operations commands

### Key Files to Know

| File | What It Does |
|------|--------------|
| `marketplace/app.py` | Main web application |
| `marketplace/product_catalog.py` | All products & pricing |
| `marketplace/automation/business_cli.py` | Business operations |
| `marketplace/marketing/product_copy.md` | Marketing materials |

---

## Collaboration Workflow

### Branching Strategy

```
main              <- Production-ready code
  └── develop     <- Integration branch
       ├── feature/new-product
       ├── feature/email-templates
       └── fix/checkout-bug
```

### How to Contribute

1. **Create a branch** for your work:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** and commit often:
   ```bash
   git add .
   git commit -m "Add new email template for abandoned carts"
   ```

3. **Push your branch**:
   ```bash
   git push origin feature/your-feature-name
   ```

4. **Open a Pull Request** on GitHub for review

### Commit Message Format

```
type: Short description

Longer description if needed.

Types:
- feat: New feature
- fix: Bug fix
- docs: Documentation
- style: Formatting
- refactor: Code restructuring
- test: Adding tests
```

**Examples:**
```
feat: Add SQL Query Trainer to product catalog
fix: Correct pricing on volume discounts
docs: Update partner onboarding guide
```

---

## What You Can Work On

### Marketing & Sales
- `marketplace/marketing/product_copy.md` - Product descriptions
- `marketplace/marketing/sales_toolkit.md` - Sales scripts
- `marketplace/marketing/landing_pages.html` - Landing page templates

### Business Operations
- `marketplace/automation/email_automation.py` - Email templates
- `marketplace/automation/analytics.py` - Custom reports

### Product Catalog
- `marketplace/product_catalog.py` - Add/edit products
- `marketplace/idea_generator.py` - New product ideas

### Documentation
- `README.md` - Main documentation
- `PARTNERS.md` - This file
- Product-specific docs in each project folder

---

## Daily Operations

### Morning Routine
```bash
cd marketplace
python -m automation.business_cli
> daily    # View daily report
> process  # Process pending orders & emails
```

### Check Business Health
```bash
> health   # View health score
> products # Product performance
```

### Weekly Review
```bash
> weekly   # Weekly report
```

---

## Communication

### Channels
- **GitHub Issues** - Bug reports, feature requests
- **Pull Requests** - Code review, discussions
- **[Your Team Chat]** - Quick questions, updates

### When to Create an Issue
- Found a bug
- Have a feature idea
- Need to discuss a decision
- Something is unclear

### Issue Template
```markdown
## Summary
Brief description of the issue

## Details
- What's happening
- What should happen
- Steps to reproduce (for bugs)

## Priority
- [ ] Critical (blocking sales)
- [ ] High (affects customers)
- [ ] Medium (should fix soon)
- [ ] Low (nice to have)
```

---

## Areas of Responsibility

### Product Development
- Building new tools
- Maintaining existing products
- Technical architecture

### Marketing & Growth
- Product copy and descriptions
- Email campaigns
- Social media content
- Landing pages

### Operations & Support
- Order fulfillment
- Customer support
- Analytics and reporting
- Process optimization

### Sales
- Volume/enterprise deals
- Partnerships
- Pricing strategy

---

## Do's and Don'ts

### Do
- Pull latest changes before starting work: `git pull origin main`
- Create branches for your work
- Write clear commit messages
- Test your changes locally
- Ask questions if unsure

### Don't
- Push directly to `main` branch
- Commit sensitive data (API keys, passwords)
- Delete other people's work without discussing
- Make huge changes without breaking into smaller PRs

---

## Getting Help

### Stuck on Something?
1. Check the README and documentation
2. Search existing GitHub Issues
3. Ask in team chat
4. Create a new Issue if it's a bug

### Common Issues

**"Module not found" error**
```bash
pip install flask stripe
```

**"Port already in use"**
```bash
# Kill the process or use a different port
python app.py --port 5001
```

**"Permission denied" on Git**
```bash
# Make sure you have access to the repository
# Check your SSH key is added to GitHub
```

---

## Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [Stripe Documentation](https://stripe.com/docs)
- [Git Cheat Sheet](https://education.github.com/git-cheat-sheet-education.pdf)
- [Python Style Guide](https://peps.python.org/pep-0008/)

---

## Checklist: Your First Week

- [ ] Clone the repository
- [ ] Run the marketplace locally
- [ ] Run the business CLI
- [ ] Read the product catalog
- [ ] Review the marketing materials
- [ ] Make a small contribution (fix a typo, improve docs)
- [ ] Open your first Pull Request
- [ ] Set up your local environment

---

*Welcome to the team! Let's build something great together.*
