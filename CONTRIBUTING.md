# Contributing to AutomateHub

This document outlines how we work together on the AutomateHub codebase.

---

## Development Setup

### 1. Fork & Clone

```bash
# Clone the repo
git clone https://github.com/[username]/automatehub.git
cd automatehub

# Add upstream remote
git remote add upstream https://github.com/[main-repo]/automatehub.git
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Create Your .env File

```bash
cp marketplace/.env.example marketplace/.env
# Edit .env with your local settings
```

---

## Making Changes

### Step 1: Sync with Main

```bash
git checkout main
git pull upstream main
```

### Step 2: Create a Branch

```bash
git checkout -b feature/your-feature-name
```

**Branch naming:**
- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation
- `refactor/` - Code improvements

### Step 3: Make Your Changes

- Keep commits small and focused
- Test your changes locally
- Follow the code style

### Step 4: Commit

```bash
git add .
git commit -m "feat: Add new email template"
```

### Step 5: Push & Create PR

```bash
git push origin feature/your-feature-name
```

Then open a Pull Request on GitHub.

---

## Code Style

### Python

- Follow PEP 8
- Use meaningful variable names
- Add docstrings to functions
- Keep functions under 50 lines

```python
# Good
def calculate_order_total(items: list, discount: float = 0) -> float:
    """Calculate the total price for an order.

    Args:
        items: List of order items with 'price' and 'quantity'
        discount: Optional discount percentage (0-100)

    Returns:
        Total price after discount
    """
    subtotal = sum(item['price'] * item['quantity'] for item in items)
    return subtotal * (1 - discount / 100)

# Bad
def calc(i, d=0):
    t = 0
    for x in i:
        t += x['price'] * x['quantity']
    return t * (1 - d / 100)
```

### HTML Templates

- Use Tailwind CSS classes
- Keep templates readable
- Use Jinja2 template inheritance

### Commit Messages

Format: `type: description`

Types:
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation only
- `style` - Formatting, no code change
- `refactor` - Code restructuring
- `test` - Adding tests
- `chore` - Maintenance tasks

Examples:
```
feat: Add volume pricing calculator to web app
fix: Correct tax calculation for international orders
docs: Update API documentation for order endpoints
refactor: Extract email templates to separate module
```

---

## Pull Request Guidelines

### Before Submitting

- [ ] Code runs without errors
- [ ] Tested locally
- [ ] No sensitive data committed
- [ ] Branch is up to date with main
- [ ] Commit messages are clear

### PR Description Template

```markdown
## What does this PR do?
Brief description of the changes.

## Why is this needed?
Context and motivation.

## How to test
1. Step one
2. Step two
3. Expected result

## Screenshots (if UI changes)
[Add screenshots here]

## Checklist
- [ ] Tested locally
- [ ] Documentation updated
- [ ] No breaking changes
```

### Review Process

1. Open PR with clear description
2. Request review from a partner
3. Address feedback
4. Merge when approved

---

## Project Structure

### Where to Put Things

| Type | Location |
|------|----------|
| New product tool | `/{product-name}/` |
| Product definition | `marketplace/product_catalog.py` |
| Web templates | `marketplace/templates/` |
| Email templates | `marketplace/automation/email_automation.py` |
| Marketing copy | `marketplace/marketing/` |
| Business logic | `marketplace/automation/` |
| Documentation | Root or project folder |

### Adding a New Product

1. **Create product folder** (if it's a buildable tool):
   ```
   new-product/
   ├── README.md
   ├── requirements.txt
   ├── main.py
   └── ...
   ```

2. **Add to catalog** in `marketplace/product_catalog.py`:
   ```python
   "new-product-id": Product(
       id="new-product-id",
       name="New Product Name",
       tagline="Short description",
       ...
   )
   ```

3. **Add marketing copy** in `marketplace/marketing/product_copy.md`

4. **Test** by running the marketplace

---

## Testing

### Run the Marketplace

```bash
cd marketplace
python app.py
# Visit http://localhost:5000
```

### Run Business CLI

```bash
cd marketplace
python -m automation.business_cli
```

### Generate Test Data

```bash
cd marketplace
python -c "from automation.analytics import AnalyticsEngine; AnalyticsEngine().generate_sample_data(30)"
```

---

## Common Tasks

### Add a New Email Template

1. Open `marketplace/automation/email_automation.py`
2. Add template to `TEMPLATES` dict
3. Add to sequence in `SEQUENCES` if needed
4. Test with CLI: `python -m automation.email_automation`

### Add a New Product

1. Open `marketplace/product_catalog.py`
2. Add product to `PRODUCTS` dict
3. Add volume pricing if needed to `VOLUME_LICENSES`
4. Test with `python product_catalog.py`

### Update Pricing

1. Edit `marketplace/product_catalog.py`
2. Find the product in `PRODUCTS`
3. Update the `pricing` list
4. Test checkout flow locally

---

## Questions?

- Check existing documentation first
- Search GitHub Issues
- Ask in team chat
- Create a new Issue if needed

---

*Happy coding!*
