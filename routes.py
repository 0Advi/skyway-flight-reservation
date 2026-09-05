import logging
import time
from datetime import datetime
from flask import render_template, redirect, url_for, request, flash, jsonify, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import text
from sqlalchemy.orm import joinedload

from app import app, db, limiter
from models import User, Flight, Booking, Airport, Airline, utcnow
from forms import LoginForm, RegisterForm, FlightSearchForm, BookingForm, FlightForm, SQLQueryForm, ProfileForm
from utils import generate_booking_reference, seed_sample_data

# Rows per page on the admin lists. Without this the flight list rendered
# all 3,240 rows into a single 4.3 MB response.
PER_PAGE = 25


def claim_seat(flight_id):
    """Take one seat off a flight, atomically.

    The check and the decrement happen in a single UPDATE, so two requests
    competing for the last seat cannot both succeed. Returns True if a seat
    was taken, False if the flight was already full.
    """
    rows = db.session.query(Flight).filter(
        Flight.id == flight_id,
        Flight.available_seats > 0
    ).update(
        {Flight.available_seats: Flight.available_seats - 1},
        synchronize_session=False
    )
    return rows == 1


def release_seat(flight_id):
    """Give one seat back to a flight, atomically.

    Capped at the aircraft's capacity so that a stray extra call can never
    inflate inventory past the number of seats that physically exist.
    Returns True if a seat was returned.
    """
    rows = db.session.query(Flight).filter(
        Flight.id == flight_id,
        Flight.available_seats < Flight.capacity
    ).update(
        {Flight.available_seats: Flight.available_seats + 1},
        synchronize_session=False
    )
    return rows == 1


# Initialize the database with sample data
def initialize_db():
    seed_sample_data()
    
# Create a function to initialize the database with the app context
def init_app(app):
    with app.app_context():
        initialize_db()

# Home page
@app.route('/')
def index():
    form = FlightSearchForm()
    # Populate airports dropdown
    airports = Airport.query.order_by(Airport.city).all()
    form.origin.choices = [(a.id, f"{a.city} ({a.code})") for a in airports]
    form.destination.choices = [(a.id, f"{a.city} ({a.code})") for a in airports]
    
    # Get some featured flights for the homepage
    featured_flights = Flight.query.filter(
        Flight.departure_time > utcnow()
    ).order_by(Flight.departure_time).limit(6).all()
    
    # Vacation categories with Indian destinations
    vacation_categories = [
        {
            'id': 'beaches',
            'name': 'Beaches',
            'image': 'beaches.svg',
            'description': 'Relax on beautiful sandy beaches',
            'destinations': [
                {'city': 'Goa', 'description': 'Famous beaches and nightlife', 'airport_code': 'GOI'},
                {'city': 'Kochi', 'description': 'Kerala backwaters and beaches', 'airport_code': 'COK'},
                {'city': 'Port Blair', 'description': 'Pristine beaches and coral reefs in Andaman Islands', 'airport_code': 'IXZ'},
                {'city': 'Mumbai', 'description': 'Iconic city with beaches', 'airport_code': 'BOM'}
            ]
        },
        {
            'id': 'mountains',
            'name': 'Mountains',
            'image': 'mountains.svg',
            'description': 'Explore majestic mountain ranges',
            'destinations': [
                {'city': 'Delhi', 'description': 'Gateway to Himalayan adventures', 'airport_code': 'DEL'},
                {'city': 'Bangalore', 'description': 'Nearby hill stations and trekking', 'airport_code': 'BLR'},
                {'city': 'Kolkata', 'description': 'Base for Darjeeling and Eastern Himalayas', 'airport_code': 'CCU'},
                {'city': 'Delhi', 'description': 'Access to Shimla and Manali', 'airport_code': 'DEL'}
            ]
        },
        {
            'id': 'heritage',
            'name': 'Heritage',
            'image': 'heritage.svg',
            'description': 'Discover historical and cultural sites',
            'destinations': [
                {'city': 'Delhi', 'description': 'Historic monuments and architecture', 'airport_code': 'DEL'},
                {'city': 'Jaipur', 'description': 'Pink City with majestic forts', 'airport_code': 'JAI'},
                {'city': 'Ahmedabad', 'description': 'UNESCO heritage city', 'airport_code': 'AMD'},
                {'city': 'Amritsar', 'description': 'Home to the Golden Temple', 'airport_code': 'ATQ'}
            ]
        },
        {
            'id': 'wildlife',
            'name': 'Wildlife',
            'image': 'wildlife.svg',
            'description': 'Experience India\'s diverse wildlife',
            'destinations': [
                {'city': 'Delhi', 'description': 'Base for Ranthambore tiger reserve', 'airport_code': 'DEL'},
                {'city': 'Kolkata', 'description': 'Gateway to Sundarbans', 'airport_code': 'CCU'},
                {'city': 'Jaipur', 'description': 'Close to Sariska wildlife sanctuary', 'airport_code': 'JAI'},
                {'city': 'Mumbai', 'description': 'Day trips to nearby wildlife parks', 'airport_code': 'BOM'}
            ]
        }
    ]
    
    return render_template('index.html', form=form, featured_flights=featured_flights, vacation_categories=vacation_categories)

# Vacation destination route
@app.route('/destinations/<category>')
def destinations(category):
    # Define vacation categories
    vacation_categories = {
        'beaches': {
            'name': 'Beach Destinations',
            'image': 'beaches.svg',
            'description': 'Relax on beautiful sandy beaches',
            'destinations': [
                {'city': 'Goa', 'description': 'Famous beaches and nightlife', 'airport_code': 'GOI'},
                {'city': 'Kochi', 'description': 'Kerala backwaters and beaches', 'airport_code': 'COK'},
                {'city': 'Port Blair', 'description': 'Pristine beaches and coral reefs in Andaman Islands', 'airport_code': 'IXZ'},
                {'city': 'Mumbai', 'description': 'Iconic city with beaches', 'airport_code': 'BOM'}
            ]
        },
        'mountains': {
            'name': 'Mountain Destinations',
            'image': 'mountains.svg',
            'description': 'Explore majestic mountain ranges',
            'destinations': [
                {'city': 'Delhi', 'description': 'Gateway to Himalayan adventures', 'airport_code': 'DEL'},
                {'city': 'Bangalore', 'description': 'Nearby hill stations and trekking', 'airport_code': 'BLR'},
                {'city': 'Kolkata', 'description': 'Base for Darjeeling and Eastern Himalayas', 'airport_code': 'CCU'},
                {'city': 'Delhi', 'description': 'Access to Shimla and Manali', 'airport_code': 'DEL'}
            ]
        },
        'heritage': {
            'name': 'Heritage Destinations',
            'image': 'heritage.svg',
            'description': 'Discover historical and cultural sites',
            'destinations': [
                {'city': 'Delhi', 'description': 'Historic monuments and architecture', 'airport_code': 'DEL'},
                {'city': 'Jaipur', 'description': 'Pink City with majestic forts', 'airport_code': 'JAI'},
                {'city': 'Ahmedabad', 'description': 'UNESCO heritage city', 'airport_code': 'AMD'},
                {'city': 'Amritsar', 'description': 'Home to the Golden Temple', 'airport_code': 'ATQ'}
            ]
        },
        'wildlife': {
            'name': 'Wildlife Destinations',
            'image': 'wildlife.svg',
            'description': 'Experience India\'s diverse wildlife',
            'destinations': [
                {'city': 'Delhi', 'description': 'Base for Ranthambore tiger reserve', 'airport_code': 'DEL'},
                {'city': 'Kolkata', 'description': 'Gateway to Sundarbans', 'airport_code': 'CCU'},
                {'city': 'Jaipur', 'description': 'Close to Sariska wildlife sanctuary', 'airport_code': 'JAI'},
                {'city': 'Mumbai', 'description': 'Day trips to nearby wildlife parks', 'airport_code': 'BOM'}
            ]
        }
    }
    
    if category not in vacation_categories:
        flash('Category not found', 'danger')
        return redirect(url_for('index'))
    
    # Get all airports for the origin dropdown
    airports = Airport.query.order_by(Airport.city).all()
    
    # Get airports for each destination to prepare flight searches
    destinations = vacation_categories[category]['destinations']
    for destination in destinations:
        airport = Airport.query.filter_by(code=destination['airport_code']).first()
        if airport:
            destination['airport_id'] = airport.id
    
    # Get today's date for the date input min attribute
    today = utcnow().strftime('%Y-%m-%d')
    
    return render_template(
        'destinations.html',
        category=vacation_categories[category],
        category_id=category,
        airports=airports,
        today=today
    )

# Authentication routes
@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute; 40 per hour", methods=["POST"],
               error_message="Too many login attempts. Please wait a minute and try again.")
def login():
    if current_user.is_authenticated:
        # Check if there's a stored booking redirect
        if 'booking_redirect' in session:
            flight_id = session.pop('booking_redirect')
            return redirect(url_for('booking', flight_id=flight_id))
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            
            # Check if there's a stored booking redirect
            if 'booking_redirect' in session:
                flight_id = session.pop('booking_redirect')
                return redirect(url_for('booking', flight_id=flight_id))
                
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('auth/login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per hour", methods=["POST"],
               error_message="Too many accounts created from this address. Please try again later.")
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_password,
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            phone_number=form.phone_number.data,
            address=form.address.data,
            email_verified=False
        )
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You can now log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('auth/register.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# User dashboard
@app.route('/dashboard')
@login_required
def dashboard():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    return render_template('dashboard.html', bookings=bookings)

@app.route('/profile')
@login_required
def profile():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    return render_template('profile.html', bookings=bookings)

@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = ProfileForm()
    
    # Pre-fill the form with current user data
    if request.method == 'GET':
        form.first_name.data = current_user.first_name
        form.last_name.data = current_user.last_name
        form.phone_number.data = current_user.phone_number
        form.address.data = current_user.address
    
    if form.validate_on_submit():
        # Update profile information
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.phone_number = form.phone_number.data
        current_user.address = form.address.data
        
        # Update password if provided
        if form.current_password.data and form.new_password.data:
            if check_password_hash(current_user.password_hash, form.current_password.data):
                current_user.password_hash = generate_password_hash(form.new_password.data)
                flash('Your password has been updated.', 'success')
            else:
                flash('Current password is incorrect.', 'danger')
                return render_template('edit_profile.html', form=form)
        
        db.session.commit()
        flash('Your profile has been updated successfully.', 'success')
        return redirect(url_for('profile'))
    
    return render_template('edit_profile.html', form=form)

@app.route('/booking/<int:booking_id>/cancel', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)

    # Check if the booking belongs to the current user
    if booking.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Unauthorized access'}), 403

    # Only a confirmed booking releases a seat. Without this check, repeated
    # calls would return a seat to inventory every time.
    if booking.status != 'confirmed':
        return jsonify({
            'success': False,
            'message': f'This booking is already {booking.status}.'
        }), 409

    try:
        booking.status = 'cancelled'

        # Return the seat to available inventory
        release_seat(booking.flight_id)

        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error cancelling booking: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

# Flight search and booking
@app.route('/search', methods=['GET', 'POST'])
def search():
    form = FlightSearchForm()
    airports = Airport.query.order_by(Airport.city).all()
    form.origin.choices = [(a.id, f"{a.city} ({a.code})") for a in airports]
    form.destination.choices = [(a.id, f"{a.city} ({a.code})") for a in airports]
    
    if form.validate_on_submit():
        # Store search parameters in session
        session['search'] = {
            'origin_id': form.origin.data,
            'destination_id': form.destination.data,
            'departure_date': form.departure_date.data.strftime('%Y-%m-%d')
        }
        return redirect(url_for('flight_results'))
    
    return render_template('search.html', form=form)

@app.route('/flights')
def flight_results():
    # Check if this is a direct GET request from the destinations page
    if request.args.get('origin_id') and request.args.get('destination_id') and request.args.get('departure_date'):
        origin_id = request.args.get('origin_id')
        destination_id = request.args.get('destination_id')
        departure_date_str = request.args.get('departure_date')
        
        # Store search parameters in session
        session['search'] = {
            'origin_id': origin_id,
            'destination_id': destination_id,
            'departure_date': departure_date_str
        }
    # Or get search parameters from session (if coming from the search form)    
    elif 'search' not in session:
        flash('Please enter search criteria first', 'warning')
        return redirect(url_for('search'))
    
    search_params = session['search']
    try:
        departure_date = datetime.strptime(search_params['departure_date'], '%Y-%m-%d')
    except ValueError:
        # Handle invalid date format
        flash('Invalid date format. Please try searching again.', 'danger')
        return redirect(url_for('search'))
    
    # Query flights based on search parameters
    flights = Flight.query.filter(
        Flight.origin_id == search_params['origin_id'],
        Flight.destination_id == search_params['destination_id'],
        Flight.departure_time >= departure_date,
        Flight.departure_time < departure_date.replace(hour=23, minute=59, second=59),
        Flight.available_seats > 0
    ).order_by(Flight.price).all()  # Sort by price to help users compare
    
    # Get airport information
    origin = Airport.query.get(search_params['origin_id'])
    destination = Airport.query.get(search_params['destination_id'])
    
    return render_template(
        'flight_results.html', 
        flights=flights, 
        origin=origin, 
        destination=destination, 
        departure_date=departure_date
    )

@app.route('/booking/<int:flight_id>', methods=['GET', 'POST'])
def booking(flight_id):
    # Check if user is logged in, if not redirect to login with a message
    if not current_user.is_authenticated:
        flash('Please log in to book a flight.', 'warning')
        # Store the flight ID in session to redirect after login
        session['booking_redirect'] = flight_id
        return redirect(url_for('login', next=url_for('booking', flight_id=flight_id)))
    
    flight = Flight.query.get_or_404(flight_id)
    
    if flight.available_seats <= 0:
        flash('Sorry, this flight is fully booked.', 'danger')
        return redirect(url_for('search'))
    
    form = BookingForm()
    if form.validate_on_submit():
        # Take the seat first. This is the point where two people competing
        # for the last seat are separated -- only one claim can succeed.
        if not claim_seat(flight.id):
            db.session.rollback()
            flash('Sorry, the last seat on this flight was just taken.', 'danger')
            return redirect(url_for('search'))

        booking_ref = generate_booking_reference()
        booking = Booking(
            booking_reference=booking_ref,
            user_id=current_user.id,
            flight_id=flight.id,
            passenger_name=form.passenger_name.data,
            passenger_email=form.passenger_email.data,
            passenger_phone=form.passenger_phone.data,
            status='confirmed'
        )

        try:
            db.session.add(booking)
            db.session.commit()
        except Exception as e:
            # The seat claim is part of this transaction, so rolling back
            # returns it to inventory automatically.
            db.session.rollback()
            logging.error(f"Error creating booking: {str(e)}")
            flash('Something went wrong while confirming your booking. Please try again.', 'danger')
            return redirect(url_for('search'))

        # Store booking reference for confirmation page
        session['last_booking'] = booking_ref
        flash('Your booking has been confirmed!', 'success')
        return redirect(url_for('confirmation'))
    
    # Pre-fill form with user info if available
    if not form.passenger_name.data:
        if current_user.first_name and current_user.last_name:
            form.passenger_name.data = f"{current_user.first_name} {current_user.last_name}"
        else:
            form.passenger_name.data = current_user.username
            
    if not form.passenger_email.data and current_user.email:
        form.passenger_email.data = current_user.email
        
    if not form.passenger_phone.data and current_user.phone_number:
        form.passenger_phone.data = current_user.phone_number
    
    return render_template('booking.html', form=form, flight=flight)

@app.route('/confirmation')
@login_required
def confirmation():
    if 'last_booking' not in session:
        return redirect(url_for('dashboard'))
    
    booking_ref = session['last_booking']
    booking = Booking.query.filter_by(booking_reference=booking_ref).first_or_404()
    
    return render_template('confirmation.html', booking=booking)

# Admin routes
@app.route('/admin', methods=['GET', 'POST'])
@limiter.limit("5 per minute; 20 per hour", methods=["POST"],
               error_message="Too many login attempts. Please wait a minute and try again.")
def admin_login():
    # If user is already logged in and is admin, redirect to dashboard
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        # For debugging
        app.logger.debug(f"Admin login attempt: {form.username.data}")
        if user:
            app.logger.debug(f"User found, is_admin: {user.is_admin}")
            app.logger.debug(f"Password verification: {check_password_hash(user.password_hash, form.password.data)}")
            
        if user and check_password_hash(user.password_hash, form.password.data) and user.is_admin:
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials or not an admin user', 'danger')
    
    return render_template('admin/login.html', form=form)

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    flight_count = Flight.query.count()
    booking_count = Booking.query.count()
    user_count = User.query.count()
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(5).all()
    
    return render_template(
        'admin/dashboard.html',
        flight_count=flight_count,
        booking_count=booking_count,
        user_count=user_count,
        recent_bookings=recent_bookings
    )

@app.route('/admin/flights')
@login_required
def admin_flights():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    # joinedload avoids three extra queries per row for the airline and the
    # two airports, which the table renders for every flight.
    pagination = (Flight.query
                  .options(joinedload(Flight.airline),
                           joinedload(Flight.origin_airport),
                           joinedload(Flight.destination_airport))
                  .order_by(Flight.departure_time)
                  .paginate(page=request.args.get('page', 1, type=int),
                            per_page=PER_PAGE, error_out=False))
    return render_template('admin/flights.html',
                           flights=pagination.items, pagination=pagination)

@app.route('/admin/flight/<int:flight_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_flight(flight_id):
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    flight = Flight.query.get_or_404(flight_id) if flight_id else None
    
    form = FlightForm()
    airlines = Airline.query.all()
    airports = Airport.query.all()
    
    form.airline.choices = [(a.id, a.name) for a in airlines]
    form.origin.choices = [(a.id, f"{a.city} ({a.code})") for a in airports]
    form.destination.choices = [(a.id, f"{a.city} ({a.code})") for a in airports]
    
    if request.method == 'GET' and flight:
        form.flight_number.data = flight.flight_number
        form.airline.data = flight.airline_id
        form.origin.data = flight.origin_id
        form.destination.data = flight.destination_id
        form.departure_time.data = flight.departure_time
        form.arrival_time.data = flight.arrival_time
        form.price.data = flight.price
        form.capacity.data = flight.capacity
        form.available_seats.data = flight.available_seats
    
    if form.validate_on_submit():
        if not flight:
            flight = Flight()
        
        flight.flight_number = form.flight_number.data
        flight.airline_id = form.airline.data
        flight.origin_id = form.origin.data
        flight.destination_id = form.destination.data
        flight.departure_time = form.departure_time.data
        flight.arrival_time = form.arrival_time.data
        flight.price = form.price.data
        flight.capacity = form.capacity.data
        flight.available_seats = form.available_seats.data
        
        if not flight_id:
            db.session.add(flight)
        
        db.session.commit()
        flash('Flight has been saved!', 'success')
        return redirect(url_for('admin_flights'))
    
    return render_template('admin/edit_flight.html', form=form, flight=flight)

@app.route('/admin/flight/new', methods=['GET', 'POST'])
@login_required
def admin_new_flight():
    return admin_edit_flight(None)

@app.route('/admin/flight/<int:flight_id>/delete', methods=['POST'])
@login_required
def admin_delete_flight(flight_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized access'}), 403
    
    flight = Flight.query.get_or_404(flight_id)

    # Passenger records must outlive the flight, so a booked flight cannot be
    # removed. Without this the delete fails on a foreign key and the admin
    # sees a raw database error instead of an explanation.
    active = Booking.query.filter_by(flight_id=flight.id, status='confirmed').count()
    if active:
        return jsonify({
            'success': False,
            'message': (
                f'Cannot delete flight {flight.flight_number}: '
                f'{active} passenger{"s are" if active > 1 else " is"} still booked. '
                'Cancel those bookings first.'
            )
        }), 409

    # Cancelled bookings still reference the flight, so they block the delete
    # at the database level too.
    historical = Booking.query.filter_by(flight_id=flight.id).count()
    if historical:
        return jsonify({
            'success': False,
            'message': (
                f'Cannot delete flight {flight.flight_number}: it has '
                f'{historical} cancelled booking{"s" if historical > 1 else ""} '
                'in its history.'
            )
        }), 409

    try:
        db.session.delete(flight)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error deleting flight: {str(e)}")
        return jsonify({'success': False, 'message': 'Could not delete this flight.'}), 500

@app.route('/admin/bookings')
@login_required
def admin_bookings():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    pagination = (Booking.query
                  .options(joinedload(Booking.passenger),
                           joinedload(Booking.flight))
                  .order_by(Booking.booking_date.desc())
                  .paginate(page=request.args.get('page', 1, type=int),
                            per_page=PER_PAGE, error_out=False))
    return render_template('admin/bookings.html',
                           bookings=pagination.items, pagination=pagination)

@app.route('/admin/booking/<int:booking_id>/cancel', methods=['POST'])
@login_required
def admin_cancel_booking(booking_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Unauthorized access'}), 403
    
    booking = Booking.query.get_or_404(booking_id)

    # Same guard as the passenger-facing route: cancelling an already-cancelled
    # booking must not hand back a second seat.
    if booking.status != 'confirmed':
        return jsonify({
            'success': False,
            'message': f'This booking is already {booking.status}.'
        }), 409

    try:
        booking.status = 'cancelled'

        # Return the seat to available inventory
        release_seat(booking.flight_id)

        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error cancelling booking: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

# API endpoints for AJAX
@app.route('/api/flights/search', methods=['POST'])
def api_search_flights():
    data = request.json
    
    try:
        origin_id = data.get('origin_id')
        destination_id = data.get('destination_id')
        departure_date = datetime.strptime(data.get('departure_date'), '%Y-%m-%d')
        
        flights = Flight.query.filter(
            Flight.origin_id == origin_id,
            Flight.destination_id == destination_id,
            Flight.departure_time >= departure_date,
            Flight.departure_time < departure_date.replace(hour=23, minute=59, second=59),
            Flight.available_seats > 0
        ).order_by(Flight.price).all()  # Sort by price for better comparison
        
        return jsonify({
            'success': True,
            'flights': [flight.to_dict() for flight in flights]
        })
    except Exception as e:
        logging.error(f"Error in flight search API: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/airports', methods=['GET'])
def api_get_airports():
    try:
        airports = Airport.query.order_by(Airport.city).all()
        return jsonify({
            'success': True,
            'airports': [{'id': a.id, 'code': a.code, 'name': a.name, 'city': a.city} for a in airports]
        })
    except Exception as e:
        logging.error(f"Error in airports API: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

# Admin database schema routes
@app.route('/admin/database_schema')
@login_required
def admin_database_schema():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    return render_template('admin/database_schema.html')

@app.route('/admin/sql_editor', methods=['GET', 'POST'])
@login_required
def admin_sql_editor():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    form = SQLQueryForm()
    result = None
    columns = []
    error = None
    is_select = False
    execution_time = 0
    row_count = 0
    query_history = session.get('query_history', [])
    
    if form.validate_on_submit():
        query = form.sql_query.data.strip()

        # Add to history if not already there
        if query not in query_history:
            query_history.insert(0, query)
            query_history = query_history[:10]  # Keep only the last 10 queries
            session['query_history'] = query_history

        is_select = query.lower().strip().startswith('select')

        # Anything that writes needs the confirmation box ticked. A mistyped
        # DELETE without a WHERE clause is otherwise one keystroke away and
        # cannot be undone.
        if not is_select and not form.confirm_write.data:
            error = ('This statement modifies data. Tick "I understand this '
                     'modifies data" to run it.')
            return render_template(
                'admin/sql_editor.html', form=form, result=None, columns=[],
                error=error, is_select=False, execution_time=0, row_count=0,
                query_history=query_history)
        
        try:
            start_time = time.time()
            
            if is_select:
                # For SELECT queries, use fetchall
                result_proxy = db.session.execute(text(query))
                columns = result_proxy.keys()
                result = result_proxy.fetchall()
                row_count = len(result)
            else:
                # For other queries (INSERT, UPDATE, DELETE, etc.)
                result_proxy = db.session.execute(text(query))
                db.session.commit()
                row_count = result_proxy.rowcount
            
            execution_time = round(time.time() - start_time, 4)
            
        except Exception as e:
            db.session.rollback()
            error = str(e)
            logging.error(f"SQL Error: {str(e)}")
    
    return render_template(
        'admin/sql_editor.html',
        form=form,
        result=result,
        columns=columns,
        error=error,
        is_select=is_select,
        execution_time=execution_time,
        row_count=row_count,
        query_history=query_history
    )

@app.route('/admin/table/<string:table_name>')
@login_required
def admin_view_table_data(table_name):
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('index'))
    
    # Map table name to model class and columns
    table_models = {
        'user': User,
        'flight': Flight,
        'booking': Booking,
        'airport': Airport,
        'airline': Airline
    }
    
    if table_name not in table_models:
        flash(f'Table {table_name} does not exist.', 'danger')
        return redirect(url_for('admin_database_schema'))
    
    model_class = table_models[table_name]
    pagination = model_class.query.paginate(
        page=request.args.get('page', 1, type=int),
        per_page=PER_PAGE, error_out=False)

    # Get column names
    column_names = [column.name for column in model_class.__table__.columns]

    # Convert records to dictionaries for easier handling in template
    records_dicts = []
    for record in pagination.items:
        record_dict = {}
        for column in column_names:
            record_dict[column] = getattr(record, column)
        records_dicts.append(record_dict)

    return render_template(
        'admin/table_data.html',
        table_name=table_name,
        columns=column_names,
        records=records_dicts,
        pagination=pagination
    )

# Custom error handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html', error_code=404, message="Page not found"), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', error_code=500, message="Server error"), 500
