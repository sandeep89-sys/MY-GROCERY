from app import app, db, Product, Coupon

with app.app_context():

    db.drop_all()
    db.create_all()

    products = [
        # Dairy
        ("Milk 1L", 60, "Dairy", 50, "/static/milk.jpg", "Fresh full cream milk, pasteurized and homogenized."),
        ("Curd 500g", 45, "Dairy", 40, "/static/curd.jpg", "Thick and creamy curd, perfect for digestion."),
        ("Butter 100g", 55, "Dairy", 30, "/static/butter.jpg", "Salted butter, great for toast and cooking."),
        ("Cheese Slices", 85, "Dairy", 25, "/static/cheese.jpg", "Processed cheese slices for sandwiches and burgers."),
        ("Ghee 500ml", 280, "Dairy", 20, "/static/ghee.jpg", "Pure cow ghee, aromatic and healthy."),

        # Groceries
        ("Rice 1kg", 55, "Groceries", 100, "/static/rice.jpg", "Premium basmati rice, long grain and aromatic."),
        ("Wheat Flour 1kg", 45, "Groceries", 90, "/static/flour.jpg", "Whole wheat flour (Atta) for soft rotis."),
        ("Sugar 1kg", 42, "Groceries", 120, "/static/sugar.jpg","Refined white sugar."),
        ("Toor Dal 1kg", 130, "Groceries", 50, "/static/dal.jpg", "High protein toor dal (pigeon peas)."),
        ("Sunflower Oil 1L", 180, "Groceries", 60, "/static/SUNFLOWER OIL.jpg", "Refined sunflower oil for healthy cooking."),
        ("Mixed Spices", 250, "Groceries", 40, "/static/spices.jpg", "Aromatic blend of whole spices."),

        # Fruits
        ("Apple (1kg)", 120, "Fruits", 40, "/static/apple.jpg", "Fresh red apples, sweet and crunchy."),
        ("Banana (Dozen)", 60, "Fruits", 60, "/static/banana.jpg", "Ripe yellow bananas, rich in potassium."),
        ("Orange (1kg)", 80, "Fruits", 45, "/static/orange.jpg", "Juicy Nagpur oranges, full of Vitamin C."),
        ("Mango (1kg)", 150, "Fruits", 30, "/static/mango.jpg", "Sweet and juicy Alphonso mangoes."),
        ("Grapes (500g)", 70, "Fruits", 50, "/static/grapes.jpg", "Fresh green seedless grapes."),

        # Vegetables
        ("Potato (1kg)", 30, "Vegetables", 100, "/static/potato.jpg", "Fresh potatoes, versatile for any dish."),
        ("Onion (1kg)", 35, "Vegetables", 90, "/static/onion.jpg", "Red onions, essential for cooking."),
        ("Tomato (1kg)", 40, "Vegetables", 80, "/static/tomato.jpg", "Fresh red tomatoes, ripe and tangy."),
        ("Carrot (500g)", 40, "Vegetables", 60, "/static/carrot.jpg", "Fresh orange carrots, crunchy and sweet."),
        ("Spinach (Bunch)", 25, "Vegetables", 40, "/static/spinach.jpg", "Fresh green spinach leaves.")
    ]

    for name, price, category, stock, image, desc in products:
        db.session.add(Product(
            name=name,
            price=price,
            category=category,
            stock=stock,
            image_url=image,
            description=desc
        ))

    db.session.add(Coupon(code="SAVE10", discount=0.10))
    db.session.add(Coupon(code="WELCOME20", discount=0.20))

    db.session.commit()

    print("Dataset added successfully!")
