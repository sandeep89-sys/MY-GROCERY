from flask import Flask, render_template, redirect, url_for, request, jsonify, flash, abort, session
from functools import wraps
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func
import threading
import webbrowser
from datetime import datetime
import os

from models import db, User, Product, Cart, CartItem, Order, OrderItem, Review, Wishlist, Coupon, RecentlyViewed, \
    ReviewVote, LoyaltyTransaction, ProductQuestion, ProductAnswer, Address, Recipe, RecipeItem, Notification, SpinHistory

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///grocery.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "secret_key"

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.context_processor
def inject_notifications():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return dict(unread_notifications_count=unread_count)
    return dict(unread_notifications_count=0)


# ---------------------------------------
# ROUTES
# ---------------------------------------
`
@app.route("/")
def index():
    search_query = request.args.get("q")
    category_filter = request.args.get("category")
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)
    sort_by = request.args.get("sort")

    query = Product.query

    if search_query:
        query = query.filter(Product.name.contains(search_query))

    if category_filter:
        query = query.filter(Product.category == category_filter)

    if min_price is not None:
        query = query.filter(Product.price >= min_price)

    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())

    products = query.all()

    flash_sales = Product.query.filter(
        Product.is_flash_sale == True,
        Product.flash_sale_end > datetime.utcnow()
    ).limit(4).all()

    recently_viewed_products = []
    if current_user.is_authenticated:
        recent_views = RecentlyViewed.query.filter_by(user_id=current_user.id).order_by(
            RecentlyViewed.viewed_at.desc()).limit(6).all()
        recently_viewed_products = [view.product for view in recent_views]

    return render_template("index.html", products=products, flash_sales=flash_sales,
                           recently_viewed=recently_viewed_products)


@app.route("/search_suggestions")
def search_suggestions():
    query = request.args.get("q", "")
    if len(query) < 2:
        return jsonify([])
        
    products = Product.query.filter(Product.name.contains(query)).limit(5).all()
    results = [{"id": p.id, "name": p.name, "image": p.image_url, "price": p.price} for p in products]
    return jsonify(results)


@app.route("/voice_command")
def voice_command():
    text = request.args.get("text", "").lower().strip()
    
    # Simple NLP Parser
    action = "search"
    target = text
    
    # 1. Check for "Add to cart" intent
    if "add" in text or "buy" in text or "get" in text:
        # Remove trigger words
        for word in ["add", "buy", "get", "product", "to", "cart", "basket", "my"]:
            target = target.replace(word, "")
        target = target.strip()
        
        if len(target) > 1:
            # Find closest product
            product = Product.query.filter(Product.name.ilike(f"%{target}%")).first()
            if product:
                if current_user.is_authenticated:
                    # Reuse Logic
                    cart = Cart.query.filter_by(user_id=current_user.id).first()
                    if not cart:
                        cart = Cart(user_id=current_user.id)
                        db.session.add(cart)
                        db.session.commit()
                    
                    cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).first()
                    if cart_item:
                        cart_item.quantity += 1
                    else:
                        db.session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=1))
                    db.session.commit()
                    return jsonify({"action": "add_to_cart", "status": "success", "message": f"Added {product.name} to cart"})
                else:
                     return jsonify({"action": "add_to_cart", "status": "error", "message": "Please login to use voice shopping"})
            
    # Default to search
    return jsonify({"action": "search", "query": target})


# ---------------------------------------
# AUTH
# ---------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        if User.query.filter_by(email=email).first():
            flash("Email already exists", "danger")
            return redirect(url_for("register"))

        hashed = generate_password_hash(password, method="scrypt")
        new_user = User(username=username, email=email, password=hashed)

        db.session.add(new_user)
        db.session.commit()

        flash("Registered successfully!", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("index"))

        flash("Invalid login!", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("index"))


# ---------------------------------------
# PRODUCT + REVIEWS
# ---------------------------------------

@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)

    related_products = Product.query.filter(
        Product.category == product.category,
        Product.id != product.id
    ).limit(4).all()

    reviews = Review.query.filter_by(product_id=product.id).all()
    avg_rating = db.session.query(func.avg(Review.rating)).filter_by(product_id=product.id).scalar()
    
    questions = ProductQuestion.query.filter_by(product_id=product.id).order_by(ProductQuestion.created_at.desc()).all()

    return render_template("product_detail.html",
                           product=product,
                           related_products=related_products,
                           reviews=reviews,
                           avg_rating=avg_rating,
                           questions=questions)


@app.route("/product/<int:product_id>/review", methods=["POST"])
@login_required
def add_review(product_id):
    review = Review(
        user_id=current_user.id,
        product_id=product_id,
        rating=request.form.get("rating"),
        comment=request.form.get("comment")
    )

    db.session.add(review)
    db.session.commit()
    return redirect(url_for("product_detail", product_id=product_id))


@app.route("/review/<int:review_id>/vote", methods=["POST"])
@login_required
def vote_review(review_id):
    review = Review.query.get_or_404(review_id)
    
    # Check if already voted
    existing_vote = ReviewVote.query.filter_by(
        user_id=current_user.id, 
        review_id=review_id
    ).first()
    
    if existing_vote:
        # If already voted, toggle or remove? For simplicity, we'll just ignore or unvote
        # Let's say we prevent double voting
        return jsonify({"status": "error", "message": "Already voted"})
        
    new_vote = ReviewVote(user_id=current_user.id, review_id=review_id, is_helpful=True)
    db.session.add(new_vote)
    
    review.helpful_count += 1
    db.session.commit()
    

    
    # If AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
         return jsonify({"status": "ok", "helpful_count": review.helpful_count})
         
    return redirect(request.referrer or url_for('index'))


@app.route("/product/<int:product_id>/ask", methods=["POST"])
@login_required
def ask_question(product_id):
    question_text = request.form.get("question")
    if question_text:
        question = ProductQuestion(
            product_id=product_id,
            user_id=current_user.id,
            question=question_text
        )
        db.session.add(question)
        db.session.commit()
        flash("Question posted!", "success")
    return redirect(url_for("product_detail", product_id=product_id))


@app.route("/question/<int:question_id>/answer", methods=["POST"])
@login_required
def answer_question(question_id):
    answer_text = request.form.get("answer")
    if answer_text:
        question = ProductQuestion.query.get_or_404(question_id)
        answer = ProductAnswer(
            question_id=question_id,
            user_id=current_user.id,
            answer=answer_text
        )
        db.session.add(answer)
        db.session.commit()
        flash("Answer posted!", "success")
        return redirect(url_for("product_detail", product_id=question.product_id))
    return redirect(request.referrer or url_for('index'))


# ---------------------------------------
# CART
# ---------------------------------------

@app.route("/cart")
@login_required
def cart():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    cart_items = cart.items if cart else []
    subtotal = sum(item.product.price * item.quantity for item in cart_items)

    discount = 0
    coupon_code = session.get('coupon_code')
    if coupon_code:
        coupon = Coupon.query.filter_by(code=coupon_code, active=True).first()
        if coupon:
            discount = subtotal * coupon.discount
        else:
            session.pop('coupon_code', None)

    total = subtotal - discount

    total = subtotal - discount

    # SMART CART RECOMMENDATIONS
    recommendations = []
    if cart_items:
        # Get categories of items in cart
        cart_categories = {item.product.category for item in cart_items}
        cart_product_ids = {item.product.id for item in cart_items}
        
        # Find other products in these categories
        recommendations = Product.query.filter(
            Product.category.in_(cart_categories),
            ~Product.id.in_(cart_product_ids)
        ).limit(4).all()

    return render_template("cart.html", cart_items=cart_items, subtotal=subtotal, discount=discount, total=total,
                           coupon_code=coupon_code, recommendations=recommendations)


@app.route("/cart/apply_coupon", methods=["POST"])
@login_required
def apply_coupon():
    code = request.form.get("code")
    coupon = Coupon.query.filter_by(code=code, active=True).first()
    if coupon:
        session['coupon_code'] = code
        flash(f"Coupon {code} applied! {int(coupon.discount * 100)}% off.", "success")
    else:
        flash("Invalid or expired coupon.", "danger")
    return redirect(url_for('cart'))


@app.route("/cart/remove_coupon")
@login_required
def remove_coupon():
    session.pop('coupon_code', None)
    flash("Coupon removed.", "info")
    return redirect(url_for('cart'))


@app.route("/add_to_cart/<int:product_id>")
@login_required
def add_to_cart(product_id):
    cart = Cart.query.filter_by(user_id=current_user.id).first()

    if not cart:
        cart = Cart(user_id=current_user.id)
        db.session.add(cart)
        db.session.commit()

    cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()

    if cart_item:
        cart_item.quantity += 1
    else:
        db.session.add(CartItem(cart_id=cart.id, product_id=product_id, quantity=1))

    db.session.commit()
    return jsonify({"status": "ok"})





# ---------------------------------------
# ADMIN DASHBOARD
# ---------------------------------------

@app.route("/admin")
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        abort(403)
        
    products_count = Product.query.count()
    orders_count = Order.query.count()
    users_count = User.query.count()
    
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    
    # Data for charts
    # 1. Sales by Category
    categories = db.session.query(Product.category, func.count(Product.id)).group_by(Product.category).all()
    category_labels = [c[0] for c in categories]
    category_data = [c[1] for c in categories]
    

    return render_template("admin/dashboard.html", 
                           products_count=products_count,
                           orders_count=orders_count,
                           users_count=users_count,
                           recent_orders=recent_orders,
                           category_labels=category_labels,
                           category_data=category_data)


@app.route("/admin/products")
@login_required
def admin_products():
    if not current_user.is_admin:
        abort(403)
    products = Product.query.all()
    return render_template("admin/products.html", products=products)


@app.route("/admin/product/new", methods=["GET", "POST"])
@login_required
def new_product():
    if not current_user.is_admin:
        abort(403)
        
    if request.method == "POST":
        name = request.form.get("name")
        price = float(request.form.get("price"))
        category = request.form.get("category")
        image_url = request.form.get("image_url")
        description = request.form.get("description")
        stock = int(request.form.get("stock", 0))
        
        product = Product(name=name, price=price, category=category, image_url=image_url, 
                          description=description, stock=stock)
        db.session.add(product)
        db.session.commit()
        flash("Product created!", "success")
        return redirect(url_for("admin_products"))
        
    return render_template("admin/product_form.html", title="New Product")


@app.route("/admin/product/edit/<int:product_id>", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    if not current_user.is_admin:
        abort(403)
        
    product = Product.query.get_or_404(product_id)
    
    if request.method == "POST":
        product.name = request.form.get("name")
        product.price = float(request.form.get("price"))
        product.category = request.form.get("category")
        product.image_url = request.form.get("image_url")
        product.description = request.form.get("description")
        product.stock = int(request.form.get("stock", 0))
        
        db.session.commit()
        flash("Product updated!", "success")
        return redirect(url_for("admin_products"))
        
    return render_template("admin/product_form.html", title="Edit Product", product=product)


@app.route("/admin/product/delete/<int:product_id>")
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        abort(403)
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "info")
    return redirect(url_for("admin_products"))


@app.route("/order_summary/<int:order_id>")
@login_required
def order_summary(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    return render_template("order_summary.html", order=order)


# ---------------------------------------
# CHECKOUT
# ---------------------------------------

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart or not cart.items:
        return redirect(url_for("cart"))

    subtotal = sum(item.product.price * item.quantity for item in cart.items)
    discount = 0
    coupon_code = session.get('coupon_code')
    if coupon_code:
        coupon = Coupon.query.filter_by(code=coupon_code, active=True).first()
        if coupon:
            discount = subtotal * coupon.discount
    total = subtotal - discount

    if request.method == "GET":
        return render_template("checkout_form.html", cart_items=cart.items, subtotal=subtotal, discount=discount,
                               total=total)

    for item in cart.items:
        if item.quantity > item.product.stock:
            flash(f"Only {item.product.stock} left for {item.product.name}", "danger")
            return redirect(url_for("cart"))

    # Save Address
    first_name = request.form.get("first_name")
    last_name = request.form.get("last_name")
    address_line1 = request.form.get("address")
    city = request.form.get("city")
    state = request.form.get("state")
    zip_code = request.form.get("zip")
    
    new_address = Address(
        user_id=current_user.id,
        full_name=f"{first_name} {last_name}",
        address_line1=address_line1,
        city=city,
        state=state,
        pincode=zip_code,
        is_default=True
    )
    db.session.add(new_address)
    db.session.flush()

    # FIX 2 — Guarantee order.id exists before OrderItem
    order = Order(user_id=current_user.id, total=total, delivery_address_id=new_address.id)
    db.session.add(order)
    db.session.flush()  # <-- FIXED (added)

    session.pop('coupon_code', None)

    for item in cart.items:
        db.session.add(OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            quantity=item.quantity,
            price=item.product.price
        ))
        item.product.stock -= item.quantity
        db.session.delete(item)

    points_earned = int(total / 10)
    current_user.loyalty_points += points_earned

    if points_earned > 0:
        transaction = LoyaltyTransaction(
            user_id=current_user.id,
            points=points_earned,
            description=f"Earned from order #{order.id}"
        )
        db.session.add(transaction)

    db.session.commit()

    if points_earned > 0:
        flash(f"Order placed! You earned {points_earned} loyalty points!", "success")

    return render_template("checkout.html")


# ---------------------------------------
# TRACK VIEW
# ---------------------------------------

@app.route("/track_view/<int:product_id>")
@login_required
def track_view(product_id):
    old_views = RecentlyViewed.query.filter_by(user_id=current_user.id).order_by(
        RecentlyViewed.viewed_at.desc()).offset(10).all()
    for view in old_views:
        db.session.delete(view)

    existing = RecentlyViewed.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing:
        existing.viewed_at = datetime.utcnow()
    else:
        new_view = RecentlyViewed(user_id=current_user.id, product_id=product_id)
        db.session.add(new_view)

    db.session.commit()
    db.session.commit()
    return jsonify({"status": "ok"})


@app.route("/recently_viewed")
@login_required
def recently_viewed():
    recent_views = RecentlyViewed.query.filter_by(user_id=current_user.id).order_by(
        RecentlyViewed.viewed_at.desc()).all()
    products = [view.product for view in recent_views]
    return render_template("recently_viewed.html", products=products)


# ---------------------------------------
# FLASH SALES
# ---------------------------------------

@app.route("/flash_sales")
def flash_sales():
    flash_products = Product.query.filter(
        Product.is_flash_sale == True,
        Product.flash_sale_end > datetime.utcnow()
    ).all()
    return render_template("flash_sales.html", products=flash_products)


# ---------------------------------------
# LOYALTY SYSTEM
# ---------------------------------------

@app.route("/loyalty")
@login_required
def loyalty():
    transactions = LoyaltyTransaction.query.filter_by(user_id=current_user.id).order_by(LoyaltyTransaction.created_at.desc()).all()
    
    # Calculate Tier
    points = current_user.loyalty_points
    if points >= 5000:
        tier = "Gold"
    elif points >= 1000:
        tier = "Silver"
    else:
        tier = "Bronze"
        
    return render_template("loyalty.html", transactions=transactions, tier=tier)


@app.route("/redeem_points", methods=["POST"])
@login_required
def redeem_points():
    points_to_redeem = int(request.form.get("points"))
    
    if current_user.loyalty_points < points_to_redeem:
        flash("Not enough points!", "danger")
        return redirect(url_for("loyalty"))
        
    # Determine Discount
    discount_map = {
        100: 0.05,
        500: 0.10,
        1000: 0.20
    }
    
    discount_amount = discount_map.get(points_to_redeem)
    if not discount_amount:
        flash("Invalid redemption amount.", "danger")
        return redirect(url_for("loyalty"))
        
    # Generate Coupon
    import secrets
    code = f"REWARD-{secrets.token_hex(4).upper()}"
    coupon = Coupon(code=code, discount=discount_amount)
    db.session.add(coupon)
    
    # Deduct Points
    current_user.loyalty_points -= points_to_redeem
    
    # Log Transaction
    trans = LoyaltyTransaction(
        user_id=current_user.id,
        points=-points_to_redeem,
        description=f"Redeemed for {int(discount_amount*100)}% Off Coupon: {code}"
    )
    db.session.add(trans)
    
    db.session.commit()
    
    flash(f"Success! Your coupon code is: {code}", "success")
    return redirect(url_for("loyalty"))







# ---------------------------------------
# WISHLIST (New Feature)
# ---------------------------------------

@app.route("/wishlist")
@login_required
def wishlist():
    wishlist_items = Wishlist.query.filter_by(user_id=current_user.id).all()
    products = [item.product for item in wishlist_items]
    return render_template("wishlist.html", products=products)

@app.route("/wishlist/add/<int:product_id>")
@login_required
def add_to_wishlist(product_id):
    existing = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing:
        return jsonify({"status": "exists", "message": "Already in wishlist"})
    
    new_item = Wishlist(user_id=current_user.id, product_id=product_id)
    db.session.add(new_item)
    db.session.commit()
    return jsonify({"status": "ok", "message": "Added to wishlist"})

@app.route("/wishlist/remove/<int:product_id>")
@login_required
def remove_from_wishlist(product_id):
    item = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()
        return jsonify({"status": "ok", "message": "Removed from wishlist"})
    return jsonify({"status": "error", "message": "Item not found"})


# ---------------------------------------
# ORDER TRACKING (New Feature)
# ---------------------------------------

@app.route("/my_orders")
@login_required
def my_orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("my_orders.html", orders=orders)

@app.route("/track_order/<int:order_id>")
@login_required
def track_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.is_admin:
        abort(403)
        
    # Define tracking stages
    stages = [
        {"status": "Pending", "label": "Order Placed", "icon": "📝"},
        {"status": "Processing", "label": "Processing", "icon": "⚙️"},
        {"status": "Shipped", "label": "Out for Delivery", "icon": "🚚"},
        {"status": "Delivered", "label": "Delivered", "icon": "✅"}
    ]
    
    current_step_index = 0
    for i, stage in enumerate(stages):
        if stage["status"] == order.status:
            current_step_index = i
            break
            
    # Fallback if status not found (e.g. Canceled)
    if order.status == "Canceled":
        current_step_index = -1
            
    return render_template("track_order.html", order=order, stages=stages, current_step_index=current_step_index)



# ---------------------------------------
# AI CHEF - SHOP THE RECIPE
# ---------------------------------------

@app.route("/recipes")
def recipes():
    all_recipes = Recipe.query.order_by(Recipe.created_at.desc()).all()
    # Seed if empty for demo
    if not all_recipes:
        seed_recipes()
        all_recipes = Recipe.query.all()
    return render_template("recipes.html", recipes=all_recipes)

@app.route("/recipe/<int:recipe_id>")
def recipe_detail(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)
    # Check cart for items
    cart_product_ids = []
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            cart_product_ids = [item.product_id for item in cart.items]
            
    return render_template("recipe_detail.html", recipe=recipe, cart_product_ids=cart_product_ids)

@app.route("/recipe/<int:recipe_id>/shop", methods=["POST"])
@login_required
def shop_recipe(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        cart = Cart(user_id=current_user.id)
        db.session.add(cart)
        db.session.commit()
    
    added_count = 0
    for item in recipe.items:
        # Check if already in cart
        cart_item = CartItem.query.filter_by(cart_id=cart.id, product_id=item.product_id).first()
        if not cart_item:
            new_item = CartItem(cart_id=cart.id, product_id=item.product_id, quantity=item.quantity)
            db.session.add(new_item)
            added_count += 1
    
    db.session.commit()
    
    if added_count > 0:
        flash(f"Added {added_count} ingredients to your cart!", "success")
    else:
        flash("You already have all the ingredients in your cart.", "info")
        
    return redirect(url_for('cart'))


# ---------------------------------------
# PRODUCT COMPARISON
# ---------------------------------------

@app.route("/compare/add/<int:product_id>")
def add_to_compare(product_id):
    if 'compare_list' not in session:
        session['compare_list'] = []
    
    compare_list = session['compare_list']
    
    if product_id not in compare_list:
        if len(compare_list) >= 4:
            return jsonify({"status": "error", "message": "You can only compare up to 4 products."})
        compare_list.append(product_id)
        session['compare_list'] = compare_list
        return jsonify({"status": "success", "message": "Added to comparison tray.", "count": len(compare_list)})
    
    return jsonify({"status": "info", "message": "Already in comparison tray.", "count": len(compare_list)})

@app.route("/compare/remove/<int:product_id>")
def remove_from_compare(product_id):
    if 'compare_list' in session:
        compare_list = session['compare_list']
        if product_id in compare_list:
            compare_list.remove(product_id)
            session['compare_list'] = compare_list
            return jsonify({"status": "success", "message": "Removed from comparison.", "count": len(compare_list)})
            
    return jsonify({"status": "error", "message": "Product not found in comparison."})

@app.route("/compare/clear")
def clear_compare():
    session.pop('compare_list', None)
    return jsonify({"status": "success", "message": "Comparison tray cleared."})

@app.route("/compare")
def compare_page():
    compare_ids = session.get('compare_list', [])
    products = Product.query.filter(Product.id.in_(compare_ids)).all() if compare_ids else []
    
    # Ensure order matches session addition order
    products_map = {p.id: p for p in products}
    sorted_products = [products_map[pid] for pid in compare_ids if pid in products_map]
    
    return render_template("compare.html", products=sorted_products)

    return render_template("compare.html", products=sorted_products)


# ---------------------------------------
# NOTIFICATIONS
# ---------------------------------------

@app.route("/notifications")
@login_required
def notifications():
    user_notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    # Auto-mark all as read logic could be here, but maybe better to let user click?
    # Let's auto-mark read on view for simplicity in this MVP
    for n in user_notifs:
        if not n.is_read:
            n.is_read = True
    db.session.commit()
    
    return render_template("notifications.html", notifications=user_notifs)

@app.route("/notifications/clear")
@login_required
def clear_notifications():
    Notification.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash("Notifications cleared.", "success")
    return redirect(url_for('notifications'))

# ---------------------------------------
# DAILY SPIN
# ---------------------------------------

@app.route("/daily_spin")
@login_required
def daily_spin():
    # Check if user already spun today
    today = datetime.utcnow().date()
    # Check if a SpinHistory exists for this user where spun_at is today
    # Simplest way: check all spins and filter in python or better query
    # Doing robust query:
    start_of_day = datetime(today.year, today.month, today.day)
    
    last_spin = SpinHistory.query.filter_by(user_id=current_user.id).filter(SpinHistory.spun_at >= start_of_day).first()
    
    already_spun = last_spin is not None
    return render_template("spin.html", already_spun=already_spun)

@app.route("/api/spin_wheel", methods=["POST"])
@login_required
def spin_wheel_api():
    today = datetime.utcnow().date()
    start_of_day = datetime(today.year, today.month, today.day)
    last_spin = SpinHistory.query.filter_by(user_id=current_user.id).filter(SpinHistory.spun_at >= start_of_day).first()
    
    if last_spin:
        return jsonify({"status": "error", "message": "You have already spun today!"})
    
    # Define Prizes
    # Format: {'label': 'Text', 'value': 'code', 'probability': 0-1}
    prizes = [
        {"label": "10 Points", "type": "points", "amount": 10, "weight": 40},
        {"label": "5% Off", "type": "coupon", "code": "SPIN5", "weight": 30},
        {"label": "50 Points", "type": "points", "amount": 50, "weight": 15},
        {"label": "Free Delivery", "type": "coupon", "code": "FREESHIP", "weight": 10},
        {"label": "JACKPOT: 50% Off", "type": "coupon", "code": "JACKPOT50", "weight": 5}
    ]
    
    # Select Prize
    total_weight = sum(p['weight'] for p in prizes)
    rand_val = random.uniform(0, total_weight)
    cumulative = 0
    selected_prize = None
    
    for p in prizes:
        cumulative += p['weight']
        if rand_val <= cumulative:
            selected_prize = p
            break
            
    if not selected_prize:
        selected_prize = prizes[0] # Fallback
        
    # Apply Reward
    message = ""
    if selected_prize['type'] == 'points':
        current_user.loyalty_points += selected_prize['amount']
        # Log transaction
        trans = LoyaltyTransaction(user_id=current_user.id, points=selected_prize['amount'], description="Daily Spin Reward")
        db.session.add(trans)
        message = f"You won {selected_prize['amount']} Loyalty Points!"
        
    elif selected_prize['type'] == 'coupon':
        # Check if coupon exists
        existing = Coupon.query.filter_by(code=selected_prize['code']).first()
        if not existing:
            # Create it if not exists (Generic for this demo)
            discount = 50 if "50" in selected_prize['code'] else 5
            if "FREESHIP" in selected_prize['code']: discount = 0 # Handle separately nicely usually
            
            new_coupon = Coupon(code=selected_prize['code'], discount_percent=discount, expiration_date=datetime.utcnow() + timedelta(days=1), usage_limit=1000)
            db.session.add(new_coupon)
        
        # In a real app we might assign a unique code per user, here we just show the code
        message = f"You won a coupon: {selected_prize['code']}!"

    # Record Spin
    spin_rec = SpinHistory(user_id=current_user.id, prize=selected_prize['label'])
    db.session.add(spin_rec)
    db.session.commit()
    
    # Return index of prize for frontend animation
    prize_index = prizes.index(selected_prize)
    
    return jsonify({
        "status": "success", 
        "prize_index": prize_index, 
        "prize_label": selected_prize['label'],
        "message": message
    })

def seed_recipes():
    """Helper to create dummy recipes if none exist"""
    # 1. Pasta
    # Find ingredients
    pasta = Product.query.filter(Product.name.ilike('%rice%')).first() # Fallback
    tomato = Product.query.filter(Product.name.ilike('%tomato%')).first()
    cheese = Product.query.filter(Product.name.ilike('%cheese%')).first()
    
    if not (tomato and cheese):
        return # Cannot seed without products
        
    r1 = Recipe(
        title="Creamy Tomato & Cheese Pasta",
        image_url="https://images.unsplash.com/photo-1626844131082-256783844137?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80",
        description="A rich, creamy 20-minute dinner that feels gourmet but is incredibly simple to make.",
        instructions="1. Boil pasta.\n2. Sauté tomatoes until soft.\n3. Add cheese and stir until creamy.\n4. Mix with pasta and serve hot.",
        cooking_time=20,
        calories=650,
        difficulty="Easy"
    )
    db.session.add(r1)
    db.session.flush()
    
    if tomato: db.session.add(RecipeItem(recipe_id=r1.id, product_id=tomato.id, quantity=5, note="Base sauce"))
    if cheese: db.session.add(RecipeItem(recipe_id=r1.id, product_id=cheese.id, quantity=1, note="For creaminess"))
    
    # 2. Fruit Salad
    apple = Product.query.filter(Product.name.ilike('%apple%')).first()
    banana = Product.query.filter(Product.name.ilike('%banana%')).first()
    
    if apple and banana:
        r2 = Recipe(
            title="Energizing Morning Bowl",
            image_url="https://images.unsplash.com/photo-1511690656952-34342d5c2899?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80",
            description="Start your day with a burst of vitamins and natural sugars.",
            instructions="1. Chop all fruits into bite-sized pieces.\n2. Drizzle with honey if desired.\n3. Mix gently and serve immediately.",
            cooking_time=10,
            calories=320,
            difficulty="Easy"
        )
        db.session.add(r2)
        db.session.flush()
        db.session.add(RecipeItem(recipe_id=r2.id, product_id=apple.id, quantity=2))
        db.session.add(RecipeItem(recipe_id=r2.id, product_id=banana.id, quantity=3))

    db.session.commit()


def open_browser():
    webbrowser.open("http://127.0.0.1:5000/")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Timer(1.5, open_browser).start()
    app.run(debug=True)
