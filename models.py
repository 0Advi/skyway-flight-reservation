from datetime import datetime, timezone
from app import db
from flask_login import UserMixin
from currency import format_price


def utcnow():
    """Current UTC time, as a naive datetime.

    Everything in this app stores and compares UTC. Values are kept naive
    because SQLite has no native timezone type -- the discipline is that a
    datetime column is always UTC, and local time appears only at display.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    date_registered = db.Column(db.DateTime, default=utcnow)
    
    # Profile fields that will be added through migration
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone_number = db.Column(db.String(20))
    address = db.Column(db.String(200))
    profile_picture = db.Column(db.String(200))
    
    # Authentication/verification fields
    email_verified = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(100))
    token_expiration = db.Column(db.DateTime)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    bookings = db.relationship('Booking', backref='passenger', lazy=True)
    
    def get_full_name(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username

class Airline(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    logo = db.Column(db.String(200))
    flights = db.relationship('Flight', backref='airline', lazy=True)

class Airport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(3), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(50), nullable=False)
    country = db.Column(db.String(50), nullable=False)
    
    # Relationships for origin and destination airports
    departures = db.relationship('Flight', foreign_keys='Flight.origin_id', backref='origin_airport', lazy=True)
    arrivals = db.relationship('Flight', foreign_keys='Flight.destination_id', backref='destination_airport', lazy=True)

class Flight(db.Model):
    # An airline cannot run the same flight number twice at the same moment.
    __table_args__ = (
        db.UniqueConstraint('airline_id', 'flight_number', 'departure_time',
                            name='uq_flight_airline_number_departure'),
    )

    id = db.Column(db.Integer, primary_key=True)
    flight_number = db.Column(db.String(10), nullable=False)
    airline_id = db.Column(db.Integer, db.ForeignKey('airline.id'), nullable=False)
    origin_id = db.Column(db.Integer, db.ForeignKey('airport.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('airport.id'), nullable=False)
    departure_time = db.Column(db.DateTime, nullable=False)
    arrival_time = db.Column(db.DateTime, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)
    bookings = db.relationship('Booking', backref='flight', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'flight_number': self.flight_number,
            'airline': self.airline.name,
            'origin': {
                'code': self.origin_airport.code,
                'name': self.origin_airport.name,
                'city': self.origin_airport.city
            },
            'destination': {
                'code': self.destination_airport.code,
                'name': self.destination_airport.name,
                'city': self.destination_airport.city
            },
            'departure_time': self.departure_time.strftime('%Y-%m-%d %H:%M'),
            'arrival_time': self.arrival_time.strftime('%Y-%m-%d %H:%M'),
            'price': format_price(self.price, 'INR'),
            'price_usd': float(self.price),
            'available_seats': self.available_seats
        }

class Booking(db.Model):
    """A reservation for one or more travellers on a single flight."""

    id = db.Column(db.Integer, primary_key=True)
    booking_reference = db.Column(db.String(8), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    flight_id = db.Column(db.Integer, db.ForeignKey('flight.id'), nullable=False)
    booking_date = db.Column(db.DateTime, default=utcnow)
    # A booking covers one or more travellers on the same flight, and holds
    # that many seats. Existing rows predate this column and are single-seat.
    passenger_count = db.Column(db.Integer, nullable=False, default=1, server_default='1')
    seat_number = db.Column(db.String(4))
    passenger_name = db.Column(db.String(100), nullable=False)
    passenger_email = db.Column(db.String(120), nullable=False)
    passenger_phone = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='confirmed')
