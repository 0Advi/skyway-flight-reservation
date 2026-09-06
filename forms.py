from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, DateField, DecimalField, IntegerField, DateTimeField, TextAreaField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional
from datetime import datetime
from models import User, utcnow

# Passwords people actually pick. Short list on purpose -- it catches the
# worst choices without pretending to be a full breach corpus.
COMMON_PASSWORDS = {
    'password', 'password1', 'password123', '12345678', '123456789',
    '1234567890', 'qwerty123', 'qwertyuiop', 'letmein123', 'welcome123',
    'admin12345', 'iloveyou1', 'sunshine1', 'princess1', 'football1',
    'passw0rd', 'p@ssw0rd', 'abc12345', 'trustno1', 'dragon123',
}


def validate_password_strength(password):
    """Raise if the password is one of the obvious ones.

    Length is enforced by the field's own validator; this only rejects
    passwords that are common enough to be guessed early in an attack.
    """
    if password and password.strip().lower() in COMMON_PASSWORDS:
        raise ValidationError('That password is too common. Please choose another.')

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=10, max=128)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    first_name = StringField('First Name', validators=[Length(max=50)])
    last_name = StringField('Last Name', validators=[Length(max=50)])
    phone_number = StringField('Phone Number', validators=[Length(max=20)])
    address = StringField('Address', validators=[Length(max=200)])
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already exists. Please choose a different one.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different one.')

    def validate_password(self, password):
        validate_password_strength(password.data)

MAX_PARTY_SIZE = 9


class FlightSearchForm(FlaskForm):
    origin = SelectField('Origin', validators=[DataRequired()])
    destination = SelectField('Destination', validators=[DataRequired()])
    departure_date = DateField('Departure Date', validators=[DataRequired()], format='%Y-%m-%d')
    passenger_count = SelectField(
        'Passengers',
        choices=[(str(n), f"{n} passenger" if n == 1 else f"{n} passengers")
                 for n in range(1, MAX_PARTY_SIZE + 1)],
        default='1')
    submit = SubmitField('Search Flights')

    def validate_departure_date(self, departure_date):
        if departure_date.data < utcnow().date():
            raise ValidationError('Departure date cannot be in the past.')

    def validate_destination(self, destination):
        if self.origin.data == destination.data:
            raise ValidationError('Origin and destination cannot be the same.')

class BookingForm(FlaskForm):
    passenger_name = StringField('Lead Passenger', validators=[DataRequired(), Length(max=100)])
    passenger_email = StringField('Email', validators=[DataRequired(), Email()])
    passenger_phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    passenger_count = IntegerField('Passengers', default=1)
    submit = SubmitField('Confirm Booking')

    def validate_passenger_count(self, passenger_count):
        if passenger_count.data is None:
            raise ValidationError('Choose how many passengers are travelling.')
        if not 1 <= passenger_count.data <= MAX_PARTY_SIZE:
            raise ValidationError(
                f'A single booking can cover between 1 and {MAX_PARTY_SIZE} passengers.')

class FlightForm(FlaskForm):
    flight_number = StringField('Flight Number', validators=[DataRequired(), Length(max=10)])
    airline = SelectField('Airline', validators=[DataRequired()])
    origin = SelectField('Origin Airport', validators=[DataRequired()])
    destination = SelectField('Destination Airport', validators=[DataRequired()])
    departure_time = DateTimeField('Departure Time', validators=[DataRequired()], format='%Y-%m-%d %H:%M')
    arrival_time = DateTimeField('Arrival Time', validators=[DataRequired()], format='%Y-%m-%d %H:%M')
    price = DecimalField('Price', validators=[DataRequired()])
    capacity = IntegerField('Capacity', validators=[DataRequired()])
    available_seats = IntegerField('Available Seats', validators=[DataRequired()])
    submit = SubmitField('Submit')
    
    def validate_arrival_time(self, arrival_time):
        if arrival_time.data <= self.departure_time.data:
            raise ValidationError('Arrival time must be after departure time.')
            
    def validate_destination(self, destination):
        if self.origin.data == destination.data:
            raise ValidationError('Origin and destination cannot be the same.')

    def validate_capacity(self, capacity):
        if capacity.data is not None and capacity.data < 1:
            raise ValidationError('Capacity must be at least 1.')

    def validate_available_seats(self, available_seats):
        if available_seats.data is None:
            return
        if available_seats.data < 0:
            raise ValidationError('Available seats cannot be negative.')
        if self.capacity.data is not None and available_seats.data > self.capacity.data:
            raise ValidationError(
                f'Available seats cannot exceed capacity ({self.capacity.data}).'
            )

class SQLQueryForm(FlaskForm):
    sql_query = TextAreaField('SQL Query', validators=[DataRequired()])
    confirm_write = BooleanField('I understand this modifies data')
    submit = SubmitField('Execute Query')

class ProfileForm(FlaskForm):
    first_name = StringField('First Name', validators=[Length(max=50)])
    last_name = StringField('Last Name', validators=[Length(max=50)])
    phone_number = StringField('Phone Number', validators=[Length(max=20)])
    address = StringField('Address', validators=[Length(max=200)])
    current_password = PasswordField('Current Password')
    new_password = PasswordField('New Password', validators=[Optional(), Length(min=10, max=128)])
    confirm_new_password = PasswordField('Confirm New Password', validators=[EqualTo('new_password')])
    submit = SubmitField('Update Profile')

    def validate_new_password(self, new_password):
        validate_password_strength(new_password.data)
