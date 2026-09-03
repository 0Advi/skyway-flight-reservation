
from app import app, db
from models import User
from werkzeug.security import generate_password_hash

def reset_admin():
    with app.app_context():
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@skyway.com',
                password_hash=generate_password_hash('dreamer@01'),
                is_admin=True
            )
            db.session.add(admin)
        else:
            admin.password_hash = generate_password_hash('dreamer@01')
        db.session.commit()
        print("Admin password has been reset to: dreamer@01")

if __name__ == "__main__":
    reset_admin()
