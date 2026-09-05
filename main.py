import os

from flask_migrate import upgrade

from app import app
# Importing routes registers every view function on the app.
from routes import init_app

with app.app_context():
    # Bring the schema up to date. On a fresh database this creates every
    # table; on an existing one it applies any migrations added since.
    # Living here rather than in app.py means "flask db ..." commands can
    # import the app without triggering an upgrade.
    upgrade()

# Load the starting data (airports, airlines, flights, admin user) the first
# time the app runs against an empty database.
init_app(app)

if __name__ == "__main__":
    # Defaults to 5001 because macOS runs AirPlay Receiver on port 5000.
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=True)
