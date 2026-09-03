import os

from app import app
# Importing routes registers every view function on the app.
from routes import init_app

# Create the tables' starting data (airports, airlines, flights, admin user)
# the first time the app boots against an empty database.
init_app(app)

if __name__ == "__main__":
    # Defaults to 5001 because macOS runs AirPlay Receiver on port 5000.
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=True)
