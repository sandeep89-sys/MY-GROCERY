from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    # Check if user already exists
    existing_user = User.query.filter_by(email="test@example.com").first()
    
    if existing_user:
        print("Test user already exists!")
    else:
        # Create a test user
        test_user = User(
            username="testuser",
            email="test@example.com",
            password=generate_password_hash("password123", method='scrypt')
        )
        db.session.add(test_user)
        db.session.commit()
        print("Test user created successfully!")

    print("\n=== LOGIN CREDENTIALS ===")
    print("Email: test@example.com")
    print("Password: password123")
    print("========================\n")
