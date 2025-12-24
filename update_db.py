from app import app, db
from models import User, Product, RecentlyViewed, ReviewVote, LoyaltyTransaction

with app.app_context():
    # Drop all tables and recreate them with new schema
    db.drop_all()
    db.create_all()
    print("Database updated with new features!")
    print("New models added:")
    print("- RecentlyViewed")
    print("- ReviewVote")
    print("- LoyaltyTransaction")
    print("- Flash Sales fields in Product")
    print("- Loyalty Points in User")
    print("- Review image and helpful count")
