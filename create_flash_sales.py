from app import app, db
from models import Product
from datetime import datetime, timedelta

with app.app_context():
    # Get first 3 products and make them flash sales
    products = Product.query.limit(3).all()
    
    for product in products:
        product.is_flash_sale = True
        product.flash_sale_price = round(product.price * 0.7, 2)  # 30% off
        product.flash_sale_end = datetime.utcnow() + timedelta(hours=24)
    
    db.session.commit()
    print(f"✅ Created {len(products)} flash sale products!")
    print("Flash sales will end in 24 hours")
    
    for p in products:
        print(f"  - {p.name}: ₹{p.price} → ₹{p.flash_sale_price} (30% OFF)")
