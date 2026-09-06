import random
import string
from datetime import datetime, timedelta
from models import Airport, Airline, Flight, db, User, utcnow
import logging
from werkzeug.security import generate_password_hash
from currency import format_price as _format_price

def generate_booking_reference():
    """Generate a unique 8-character booking reference"""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=8))

def format_price(price, currency='USD'):
    """Format a price for display. Rates live in currency.py."""
    return _format_price(price, currency)


def calculate_flight_duration(departure, arrival):
    """Calculate flight duration between two datetime objects"""
    duration = arrival - departure
    hours, remainder = divmod(duration.total_seconds(), 3600)
    minutes, _ = divmod(remainder, 60)
    return f"{int(hours)}h {int(minutes)}m"

def seed_sample_data():
    """Create sample data for the flight reservation system"""
    try:
        # Check if we already have data
        if Airport.query.count() > 0:
            logging.info("Database already contains data, skipping seed")
            return
            
        # Create airports
        airports = [
            Airport(code='JFK', name='John F. Kennedy International Airport', city='New York', country='USA'),
            Airport(code='LAX', name='Los Angeles International Airport', city='Los Angeles', country='USA'),
            Airport(code='ORD', name='O\'Hare International Airport', city='Chicago', country='USA'),
            Airport(code='LHR', name='London Heathrow Airport', city='London', country='UK'),
            Airport(code='CDG', name='Charles de Gaulle Airport', city='Paris', country='France'),
            Airport(code='SYD', name='Sydney Airport', city='Sydney', country='Australia'),
            Airport(code='HND', name='Tokyo Haneda Airport', city='Tokyo', country='Japan'),
            Airport(code='DXB', name='Dubai International Airport', city='Dubai', country='UAE')
        ]
        
        # Create airlines
        airlines = [
            Airline(name='American Airlines', logo='aa_logo'),
            Airline(name='Delta Air Lines', logo='delta_logo'),
            Airline(name='United Airlines', logo='united_logo'),
            Airline(name='British Airways', logo='ba_logo'),
            Airline(name='Air France', logo='airfrance_logo'),
            Airline(name='Qantas', logo='qantas_logo')
        ]
        
        # Add to database
        db.session.add_all(airports)
        db.session.add_all(airlines)
        db.session.commit()
        
        # Create flights. Flight numbers are handed out from a per-airline
        # counter rather than picked at random, so the uniqueness constraint
        # on (airline, number, departure) cannot be tripped by a collision.
        flights = []
        next_number = {a.id: 100 for a in airlines}

        def flight_number_for(airline):
            next_number[airline.id] += 1
            return airline.name[:2].upper() + str(next_number[airline.id])
        
        # Current date for reference
        today = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Generate flights for the next 30 days
        for i in range(30):
            flight_date = today + timedelta(days=i)
            
            # Create several flights for each day between different city pairs
            for airline in airlines:
                # Different flight routes
                routes = [
                    (0, 1),  # JFK to LAX
                    (1, 0),  # LAX to JFK
                    (0, 3),  # JFK to LHR
                    (3, 0),  # LHR to JFK
                    (3, 4),  # LHR to CDG
                    (4, 3),  # CDG to LHR
                    (5, 6),  # SYD to HND
                    (6, 7),  # HND to DXB
                    (7, 5)   # DXB to SYD
                ]
                
                for origin_idx, dest_idx in routes:
                    # Morning flight
                    dep_time = flight_date.replace(hour=8+random.randint(0, 3), minute=random.choice([0, 15, 30, 45]))
                    flight_duration = timedelta(hours=2 + random.randint(1, 8), minutes=random.randint(0, 59))
                    arr_time = dep_time + flight_duration
                    
                    flight_num = flight_number_for(airline)
                    capacity = random.choice([120, 150, 180, 200, 220, 250])
                    available = capacity - random.randint(0, capacity // 2)
                    price = round(200 + (flight_duration.total_seconds() / 3600) * 50 + random.uniform(0, 100), 2)
                    
                    flight = Flight(
                        flight_number=flight_num,
                        airline_id=airline.id,
                        origin_id=airports[origin_idx].id,
                        destination_id=airports[dest_idx].id,
                        departure_time=dep_time,
                        arrival_time=arr_time,
                        price=price,
                        capacity=capacity,
                        available_seats=available
                    )
                    flights.append(flight)
                    
                    # Evening flight
                    dep_time = flight_date.replace(hour=16+random.randint(0, 6), minute=random.choice([0, 15, 30, 45]))
                    arr_time = dep_time + flight_duration
                    
                    flight_num = flight_number_for(airline)
                    capacity = random.choice([120, 150, 180, 200, 220, 250])
                    available = capacity - random.randint(0, capacity // 2)
                    price = round(200 + (flight_duration.total_seconds() / 3600) * 50 + random.uniform(0, 100), 2)
                    
                    flight = Flight(
                        flight_number=flight_num,
                        airline_id=airline.id,
                        origin_id=airports[origin_idx].id,
                        destination_id=airports[dest_idx].id,
                        departure_time=dep_time,
                        arrival_time=arr_time,
                        price=price,
                        capacity=capacity,
                        available_seats=available
                    )
                    flights.append(flight)
        
        # Add all flights to the database
        db.session.add_all(flights)
        
        # Create admin user
        admin_user = User(
            username='admin',
            email='admin@skyway.com',
            password_hash=generate_password_hash('dreamer@01'),
            is_admin=True
        )
        db.session.add(admin_user)
        
        db.session.commit()
        
        logging.info(f"Sample data created: {len(airports)} airports, {len(airlines)} airlines, {len(flights)} flights, 1 admin user")
    
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error seeding database: {str(e)}")
