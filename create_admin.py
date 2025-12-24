from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    # Check if admin user already exists
    admin_user = User.query.filter_by(email="admin@grocery.com").first()
    
    if admin_user:
        print("Admin user already exists!")
        # Ensure is_admin is True
        if not admin_user.is_admin:
            admin_user.is_admin = True
            db.session.commit()
            print("Updated existing user to admin.")
    else:
        # Create an admin user
        admin_user = User(
            username="admin",
            email="admin@grocery.com",
            password=generate_password_hash("admin123", method='scrypt'),
            is_admin=True
        )
        db.session.add(admin_user)
        db.session.commit()
        print("Admin user created successfully!")

    print("\n=== ADMIN CREDENTIALS ===")
    print("Email: admin@grocery.com")
    print("Password: admin123")
    print("========================\n")
