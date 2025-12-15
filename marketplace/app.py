# app.py - Marketplace Web Application
# Flask-based e-commerce site with Stripe integration

import os
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, flash
from functools import wraps
import stripe

from product_catalog import (
    get_all_products, get_featured_products, get_products_by_category,
    get_product_by_id, get_categories_with_counts, get_catalog_stats,
    get_volume_pricing, get_available_volume_tiers, VOLUME_LICENSES,
    Category, ProductType
)

# =============================================================================
# APP CONFIGURATION
# =============================================================================

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Stripe configuration
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', '')
STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY', '')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')

# Site configuration
SITE_NAME = "AutomateHub"
SITE_TAGLINE = "Python Automation Tools & Services"
CONTACT_EMAIL = "hello@automatehub.com"

# =============================================================================
# TEMPLATE FILTERS
# =============================================================================

@app.template_filter('currency')
def currency_filter(value):
    """Format number as currency."""
    return f"${value:.2f}"

@app.context_processor
def inject_globals():
    """Inject global variables into all templates."""
    return {
        'site_name': SITE_NAME,
        'site_tagline': SITE_TAGLINE,
        'contact_email': CONTACT_EMAIL,
        'categories': get_categories_with_counts(),
        'cart_count': len(session.get('cart', [])),
        'stripe_key': STRIPE_PUBLISHABLE_KEY,
    }

# =============================================================================
# ROUTES - PAGES
# =============================================================================

@app.route('/')
def home():
    """Homepage with featured products."""
    featured = get_featured_products()
    stats = get_catalog_stats()
    return render_template('home.html',
                          featured_products=featured,
                          stats=stats)

@app.route('/products')
def products():
    """All products page with filtering."""
    category_filter = request.args.get('category')

    if category_filter:
        try:
            cat = Category(category_filter)
            product_list = get_products_by_category(cat)
            current_category = cat.value
        except ValueError:
            product_list = get_all_products()
            current_category = None
    else:
        product_list = get_all_products()
        current_category = None

    return render_template('products.html',
                          products=product_list,
                          current_category=current_category)

@app.route('/product/<product_id>')
def product_detail(product_id):
    """Individual product page."""
    product = get_product_by_id(product_id)
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('products'))

    # Get related products from same category
    related = [p for p in get_products_by_category(product.category)
               if p.id != product_id][:3]

    return render_template('product_detail.html',
                          product=product,
                          related_products=related)

@app.route('/about')
def about():
    """About page."""
    return render_template('about.html')

@app.route('/contact')
def contact():
    """Contact page."""
    return render_template('contact.html')

@app.route('/volume-pricing')
def volume_pricing():
    """Volume pricing page for teams and institutions."""
    # Get products that have volume licensing
    volume_product_ids = set(lic.product_id for lic in VOLUME_LICENSES)
    volume_products = [get_product_by_id(pid) for pid in volume_product_ids]
    volume_products = [p for p in volume_products if p]  # Filter None

    # Group by category
    products_by_category = {}
    for product in volume_products:
        cat = product.category.value
        if cat not in products_by_category:
            products_by_category[cat] = []
        products_by_category[cat].append({
            'product': product,
            'tiers': get_available_volume_tiers(product.id)
        })

    return render_template('volume_pricing.html',
                          products_by_category=products_by_category)

@app.route('/volume-quote', methods=['GET', 'POST'])
def volume_quote():
    """Volume quote request page."""
    if request.method == 'POST':
        # Handle quote request
        product_id = request.form.get('product_id')
        seats = int(request.form.get('seats', 10))
        company = request.form.get('company', '')
        email = request.form.get('email', '')
        message = request.form.get('message', '')

        product = get_product_by_id(product_id)
        pricing = get_volume_pricing(product_id, seats)

        if product and pricing:
            # In production, this would send an email or save to database
            flash(f'Quote request received for {seats} seats of {product.name}. We\'ll contact you at {email} within 24 hours.', 'success')
            return redirect(url_for('volume_pricing'))
        else:
            flash('Could not generate quote. Please contact us directly.', 'error')

    # GET request - show form
    product_id = request.args.get('product_id', '')
    product = get_product_by_id(product_id) if product_id else None
    tiers = get_available_volume_tiers(product_id) if product_id else []

    # Get all products that have volume pricing
    volume_product_ids = set(lic.product_id for lic in VOLUME_LICENSES)
    volume_products = [get_product_by_id(pid) for pid in volume_product_ids]
    volume_products = [p for p in volume_products if p]

    return render_template('volume_quote.html',
                          product=product,
                          tiers=tiers,
                          volume_products=volume_products)

# =============================================================================
# ROUTES - CART & CHECKOUT
# =============================================================================

@app.route('/cart')
def cart():
    """Shopping cart page."""
    cart_items = session.get('cart', [])
    products_in_cart = []
    total = 0

    for item in cart_items:
        product = get_product_by_id(item['product_id'])
        if product:
            # Find the selected pricing tier
            tier = None
            for t in product.pricing:
                if t.name == item.get('tier'):
                    tier = t
                    break
            if not tier:
                tier = product.pricing[0]

            products_in_cart.append({
                'product': product,
                'tier': tier,
                'quantity': item.get('quantity', 1)
            })
            total += tier.price * item.get('quantity', 1)

    return render_template('cart.html',
                          cart_items=products_in_cart,
                          total=total)

@app.route('/cart/add', methods=['POST'])
def add_to_cart():
    """Add item to cart."""
    product_id = request.form.get('product_id')
    tier_name = request.form.get('tier', '')
    quantity = int(request.form.get('quantity', 1))

    product = get_product_by_id(product_id)
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('products'))

    # Initialize cart if needed
    if 'cart' not in session:
        session['cart'] = []

    # Check if already in cart
    for item in session['cart']:
        if item['product_id'] == product_id and item.get('tier') == tier_name:
            item['quantity'] = item.get('quantity', 1) + quantity
            session.modified = True
            flash(f'Updated {product.name} quantity in cart', 'success')
            return redirect(url_for('cart'))

    # Add new item
    session['cart'].append({
        'product_id': product_id,
        'tier': tier_name or product.pricing[0].name,
        'quantity': quantity
    })
    session.modified = True

    flash(f'Added {product.name} to cart', 'success')
    return redirect(url_for('cart'))

@app.route('/cart/remove/<product_id>')
def remove_from_cart(product_id):
    """Remove item from cart."""
    if 'cart' in session:
        session['cart'] = [item for item in session['cart']
                          if item['product_id'] != product_id]
        session.modified = True
    flash('Item removed from cart', 'success')
    return redirect(url_for('cart'))

@app.route('/cart/clear')
def clear_cart():
    """Clear entire cart."""
    session['cart'] = []
    session.modified = True
    flash('Cart cleared', 'success')
    return redirect(url_for('cart'))

# =============================================================================
# ROUTES - STRIPE CHECKOUT
# =============================================================================

@app.route('/checkout')
def checkout():
    """Checkout page."""
    cart_items = session.get('cart', [])
    if not cart_items:
        flash('Your cart is empty', 'warning')
        return redirect(url_for('products'))

    return render_template('checkout.html')

@app.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    """Create Stripe checkout session."""
    if not stripe.api_key:
        flash('Payment system not configured', 'error')
        return redirect(url_for('cart'))

    cart_items = session.get('cart', [])
    if not cart_items:
        return jsonify({'error': 'Cart is empty'}), 400

    line_items = []
    for item in cart_items:
        product = get_product_by_id(item['product_id'])
        if not product:
            continue

        # Find pricing tier
        tier = None
        for t in product.pricing:
            if t.name == item.get('tier'):
                tier = t
                break
        if not tier:
            tier = product.pricing[0]

        # Build line item
        line_item = {
            'price_data': {
                'currency': 'usd',
                'unit_amount': int(tier.price * 100),  # Stripe uses cents
                'product_data': {
                    'name': f"{product.name} - {tier.name}",
                    'description': product.tagline,
                },
            },
            'quantity': item.get('quantity', 1),
        }

        # Add recurring for subscriptions
        if tier.interval:
            line_item['price_data']['recurring'] = {
                'interval': tier.interval
            }

        line_items.append(line_item)

    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='subscription' if any(
                get_product_by_id(item['product_id']).product_type == ProductType.SUBSCRIPTION
                for item in cart_items
            ) else 'payment',
            success_url=url_for('checkout_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=url_for('cart', _external=True),
        )
        return redirect(checkout_session.url, code=303)
    except Exception as e:
        flash(f'Payment error: {str(e)}', 'error')
        return redirect(url_for('cart'))

@app.route('/checkout/success')
def checkout_success():
    """Successful checkout page."""
    session_id = request.args.get('session_id')

    # Clear cart after successful purchase
    session['cart'] = []
    session.modified = True

    return render_template('checkout_success.html', session_id=session_id)

@app.route('/webhook', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhooks."""
    payload = request.get_data()
    sig_header = request.headers.get('Stripe-Signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        return 'Invalid payload', 400
    except stripe.error.SignatureVerificationError:
        return 'Invalid signature', 400

    # Handle events
    if event['type'] == 'checkout.session.completed':
        session_data = event['data']['object']
        # TODO: Fulfill order, send download links, etc.
        print(f"Payment completed: {session_data['id']}")

    elif event['type'] == 'customer.subscription.created':
        subscription = event['data']['object']
        # TODO: Activate subscription features
        print(f"Subscription created: {subscription['id']}")

    return '', 200

# =============================================================================
# API ROUTES
# =============================================================================

@app.route('/api/products')
def api_products():
    """JSON API for products."""
    products = get_all_products()
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'tagline': p.tagline,
        'category': p.category.value,
        'type': p.product_type.value,
        'pricing': [{'name': t.name, 'price': t.price, 'interval': t.interval}
                   for t in p.pricing],
        'is_featured': p.is_featured,
    } for p in products])

@app.route('/api/product/<product_id>')
def api_product(product_id):
    """JSON API for single product."""
    product = get_product_by_id(product_id)
    if not product:
        return jsonify({'error': 'Not found'}), 404

    return jsonify({
        'id': product.id,
        'name': product.name,
        'tagline': product.tagline,
        'description': product.description,
        'category': product.category.value,
        'type': product.product_type.value,
        'features': product.features,
        'pricing': [{'name': t.name, 'price': t.price, 'interval': t.interval,
                    'features': t.features} for t in product.pricing],
    })

@app.route('/api/volume-pricing/<product_id>')
def api_volume_pricing(product_id):
    """JSON API for volume pricing calculation."""
    seats = request.args.get('seats', type=int, default=10)

    product = get_product_by_id(product_id)
    if not product:
        return jsonify({'error': 'Product not found'}), 404

    pricing = get_volume_pricing(product_id, seats)
    if not pricing:
        return jsonify({
            'error': 'No volume pricing available for this quantity',
            'available_tiers': get_available_volume_tiers(product_id)
        }), 400

    return jsonify({
        'product': {
            'id': product.id,
            'name': product.name,
        },
        'pricing': pricing
    })

@app.route('/api/volume-tiers/<product_id>')
def api_volume_tiers(product_id):
    """JSON API for available volume tiers."""
    product = get_product_by_id(product_id)
    if not product:
        return jsonify({'error': 'Product not found'}), 404

    tiers = get_available_volume_tiers(product_id)
    return jsonify({
        'product': {
            'id': product.id,
            'name': product.name,
            'base_price': product.pricing[0].price if product.pricing else 0
        },
        'tiers': tiers
    })

# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500

# =============================================================================
# MAIN
# =============================================================================

if __name__ == '__main__':
    print("=" * 50)
    print(f"  {SITE_NAME} - {SITE_TAGLINE}")
    print("=" * 50)
    print(f"Products: {get_catalog_stats()['total_products']}")
    print(f"Stripe configured: {'Yes' if stripe.api_key else 'No'}")
    print()
    print("Starting server...")
    app.run(debug=True, port=5000)
