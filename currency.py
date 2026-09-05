"""Currency conversion and formatting.

Prices are stored in the base currency (USD) and converted only when they are
displayed. Keeping the rates here means the API, the templates and the
client-side currency selector all agree -- previously each had its own
hardcoded rate and they disagreed with one another.

This module deliberately has no imports from the rest of the app, so both
models.py and utils.py can use it without a circular import.
"""
from decimal import Decimal, ROUND_HALF_UP

BASE_CURRENCY = 'USD'

# Units of each currency per 1 USD. Hardcoded rather than fetched live; if
# real rates ever matter, this is the single place to replace.
EXCHANGE_RATES = {
    'USD': Decimal('1.00'),
    'EUR': Decimal('0.92'),
    'GBP': Decimal('0.79'),
    'INR': Decimal('83.24'),
    'AUD': Decimal('1.53'),
    'CAD': Decimal('1.36'),
}

CURRENCY_SYMBOLS = {
    'USD': '$',
    'EUR': '€',
    'GBP': '£',
    'INR': '₹',
    'AUD': 'A$',
    'CAD': 'C$',
}

# Currencies shown with no decimal places, because the minor unit is not
# used in everyday prices.
WHOLE_UNIT_CURRENCIES = {'INR'}


def convert_price(amount, currency=BASE_CURRENCY):
    """Convert an amount from the base currency, returning a Decimal."""
    if amount is None:
        return Decimal('0.00')
    rate = EXCHANGE_RATES.get(currency, Decimal('1.00'))
    converted = Decimal(str(amount)) * rate
    places = Decimal('1') if currency in WHOLE_UNIT_CURRENCIES else Decimal('0.01')
    return converted.quantize(places, rounding=ROUND_HALF_UP)


def format_price(amount, currency=BASE_CURRENCY):
    """Convert and format an amount for display, e.g. '$299.99' or '₹24,971'."""
    value = convert_price(amount, currency)
    symbol = CURRENCY_SYMBOLS.get(currency, '$')
    decimals = 0 if currency in WHOLE_UNIT_CURRENCIES else 2
    return f"{symbol}{value:,.{decimals}f}"


def rates_for_client():
    """The rate table as plain floats, for embedding in a page's JavaScript."""
    return {code: float(rate) for code, rate in EXCHANGE_RATES.items()}
