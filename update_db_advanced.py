from app import app, db
from models import *

with app.app_context():
    # Drop all tables and recreate them with new schema
    db.drop_all()
    db.create_all()
    print("✅ Database updated with ALL new features!")
    print("\nNew models added:")
    print("- Address (Multi-address management)")
    print("- ProductQuestion (Q&A section)")
    print("- ProductAnswer (Q&A answers)")
    print("- Referral (Referral program)")
    print("- InventoryAlert (Low stock alerts)")
    print("\nUpdated models:")
    print("- User: Added referral_code, referred_by")
    print("- Product: Added bulk_discount_qty, bulk_discount_percent, low_stock_threshold")
    print("- Order: Added scheduled_delivery, delivery_address_id")
    print("\n🎉 Database is ready for advanced features!")
