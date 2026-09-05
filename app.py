import os
import logging

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_login import LoginManager
from flask_migrate import Migrate

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Base directory of the project, so the SQLite file always lands in the same
# place no matter which directory the app is started from.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key")

# Configure database
# Defaults to a local SQLite file; set DATABASE_URL to use PostgreSQL instead.
database_url = os.environ.get(
    "DATABASE_URL",
    "sqlite:///" + os.path.join(BASE_DIR, "instance", "flight_reservation.db"),
)

# If PostgreSQL URL, ensure it uses the correct dialect format
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Make sure the folder holding the SQLite file exists
os.makedirs(os.path.join(BASE_DIR, "instance"), exist_ok=True)

# Initialize database with app
db.init_app(app)

# Initialize flask-migrate
migrate = Migrate(app, db)

# Make currency conversion available to templates, so pages and the API all
# format prices from the same rate table.
from currency import format_price, rates_for_client
app.jinja_env.globals['format_price'] = format_price
app.jinja_env.globals['currency_rates'] = rates_for_client

# Configure login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

with app.app_context():
    # Import models here to avoid circular imports
    import models
    from models import User

@login_manager.user_loader
def load_user(user_id):
    from models import User
    return db.session.get(User, int(user_id))
