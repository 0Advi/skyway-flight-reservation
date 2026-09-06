
from app import app, db
from models import User, Flight, Airport, Airline, Booking, utcnow
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import random
import string
from utils import generate_booking_reference

def seed_comprehensive_data():
    with app.app_context():
        # Clear existing data
        Booking.query.delete()
        Flight.query.delete()
        Airline.query.delete()
        Airport.query.delete()
        User.query.delete()
        db.session.commit()

        # Create 20 airports
        airports = [
            Airport(code='JFK', name='John F. Kennedy International Airport', city='New York', country='USA'),
            Airport(code='LAX', name='Los Angeles International Airport', city='Los Angeles', country='USA'),
            Airport(code='ORD', name='O\'Hare International Airport', city='Chicago', country='USA'),
            Airport(code='LHR', name='London Heathrow Airport', city='London', country='UK'),
            Airport(code='CDG', name='Charles de Gaulle Airport', city='Paris', country='France'),
            Airport(code='DXB', name='Dubai International Airport', city='Dubai', country='UAE'),
            Airport(code='DEL', name='Indira Gandhi International Airport', city='Delhi', country='India'),
            Airport(code='BOM', name='Chhatrapati Shivaji International Airport', city='Mumbai', country='India'),
            Airport(code='SIN', name='Singapore Changi Airport', city='Singapore', country='Singapore'),
            Airport(code='HKG', name='Hong Kong International Airport', city='Hong Kong', country='China'),
            Airport(code='SYD', name='Sydney Airport', city='Sydney', country='Australia'),
            Airport(code='MEL', name='Melbourne Airport', city='Melbourne', country='Australia'),
            Airport(code='BCN', name='Barcelona-El Prat Airport', city='Barcelona', country='Spain'),
            Airport(code='MAD', name='Madrid Barajas Airport', city='Madrid', country='Spain'),
            Airport(code='FCO', name='Leonardo da Vinci Airport', city='Rome', country='Italy'),
            Airport(code='MXP', name='Milan Malpensa Airport', city='Milan', country='Italy'),
            Airport(code='FRA', name='Frankfurt Airport', city='Frankfurt', country='Germany'),
            Airport(code='MUC', name='Munich Airport', city='Munich', country='Germany'),
            Airport(code='AMS', name='Amsterdam Airport Schiphol', city='Amsterdam', country='Netherlands'),
            Airport(code='CPH', name='Copenhagen Airport', city='Copenhagen', country='Denmark')
        ]
        db.session.add_all(airports)

        # Create 10 airlines
        airlines = [
            Airline(name='American Airlines', logo='aa_logo'),
            Airline(name='Delta Air Lines', logo='delta_logo'),
            Airline(name='United Airlines', logo='united_logo'),
            Airline(name='British Airways', logo='ba_logo'),
            Airline(name='Air France', logo='airfrance_logo'),
            Airline(name='Emirates', logo='emirates_logo'),
            Airline(name='Singapore Airlines', logo='singapore_logo'),
            Airline(name='Lufthansa', logo='lufthansa_logo'),
            Airline(name='Qatar Airways', logo='qatar_logo'),
            Airline(name='Cathay Pacific', logo='cathay_logo')
        ]
        db.session.add_all(airlines)
        db.session.commit()

        # Create 50 users (including admin)
        users = [User(
            username='admin',
            email='admin@skyway.com',
            password_hash=generate_password_hash('admin123'),
            is_admin=True,
            first_name='Admin',
            last_name='User',
            phone_number='+1234567890',
            address='123 Admin Street',
            email_verified=True
        )]

        for i in range(49):
            users.append(User(
                username=f'user{i+1}',
                email=f'user{i+1}@example.com',
                password_hash=generate_password_hash(f'password{i+1}'),
                first_name=f'First{i+1}',
                last_name=f'Last{i+1}',
                phone_number=f'+1{str(i+1).zfill(10)}',
                address=f'{i+1} User Street',
                email_verified=random.choice([True, False])
            ))
        db.session.add_all(users)
        db.session.commit()

        # Create 200 flights over next 30 days
        flights = []
        base_date = utcnow()
        next_number = {a.id: 1000 for a in airlines}
        
        for day in range(30):
            current_date = base_date + timedelta(days=day)
            
            # Create multiple flights per day
            for _ in range(7):
                airline = random.choice(airlines)
                origin = random.choice(airports)
                destination = random.choice([a for a in airports if a != origin])
                
                # Random departure time between 6 AM and 10 PM
                hour = random.randint(6, 22)
                minute = random.choice([0, 15, 30, 45])
                departure_time = current_date.replace(hour=hour, minute=minute)
                
                # Flight duration between 1 and 15 hours
                duration = timedelta(hours=random.randint(1, 15), minutes=random.randint(0, 59))
                arrival_time = departure_time + duration
                
                # Random capacity between 100 and 400
                capacity = random.randint(100, 400)
                available = random.randint(0, capacity)
                
                # Price based on duration (longer flights cost more)
                base_price = 100 + (duration.total_seconds() / 3600) * 50
                price = round(base_price * random.uniform(0.8, 1.2), 2)
                
                next_number[airline.id] += 1
                flight = Flight(
                    flight_number=airline.name[:2].upper() + str(next_number[airline.id]),
                    airline_id=airline.id,
                    origin_id=origin.id,
                    destination_id=destination.id,
                    departure_time=departure_time,
                    arrival_time=arrival_time,
                    price=price,
                    capacity=capacity,
                    available_seats=available
                )
                flights.append(flight)
        
        db.session.add_all(flights)
        db.session.commit()

        # Create 100 bookings
        bookings = []
        for _ in range(100):
            user = random.choice(users)
            flight = random.choice(flights)
            
            if flight.available_seats > 0:
                party = random.randint(1, min(3, flight.available_seats))
                booking = Booking(
                    booking_reference=generate_booking_reference(),
                    user_id=user.id,
                    flight_id=flight.id,
                    passenger_count=party,
                    passenger_name=f"{user.first_name} {user.last_name}",
                    passenger_email=user.email,
                    passenger_phone=user.phone_number,
                    status=random.choice(['confirmed', 'cancelled']),
                    booking_date=utcnow() - timedelta(days=random.randint(0, 30))
                )
                bookings.append(booking)
                flight.available_seats -= party
        
        db.session.add_all(bookings)
        db.session.commit()

if __name__ == "__main__":
    seed_comprehensive_data()
