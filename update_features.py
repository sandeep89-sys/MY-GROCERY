from app import app, db
from models import Notification, User

with app.app_context():
    db.create_all()
    print("Database tables created (if missing).")
    
    # Create a test notification for the first user
    user = User.query.first()
    if user:
        if not Notification.query.filter_by(user_id=user.id).first():
            n1 = Notification(
                user_id=user.id,
                message="Welcome to the new Advanced Features update! Check out the Product Comparison tool.",
                type="success",
                link="/compare"
            )
            n2 = Notification(
                user_id=user.id,
                message="Your loyalty tier is Bronze. Shop more to upgrade!",
                type="info",
                link="/loyalty"
            )
            db.session.add(n1)
            db.session.add(n2)
            db.session.commit()
            print("Seeded test notifications.")
    else:
        print("No user found to seed notifications. Register a user first.")
