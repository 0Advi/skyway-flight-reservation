document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Close alert messages automatically after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

function formatPrice(price) {
    return '$' + parseFloat(price).toFixed(2);
}

function formatDateTime(dateTimeStr) {
    const options = { 
        weekday: 'short', 
        month: 'short', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return new Date(dateTimeStr).toLocaleString('en-US', options);
}

function formatDate(dateStr) {
    const options = { 
        weekday: 'short', 
        month: 'short', 
        day: 'numeric'
    };
    return new Date(dateStr).toLocaleString('en-US', options);
}

function formatTime(dateTimeStr) {
    const options = { 
        hour: '2-digit',
        minute: '2-digit'
    };
    return new Date(dateTimeStr).toLocaleString('en-US', options);
}

function calculateDuration(departureTime, arrivalTime) {
    const departure = new Date(departureTime);
    const arrival = new Date(arrivalTime);
    const durationMs = arrival - departure;
    
    const hours = Math.floor(durationMs / (1000 * 60 * 60));
    const minutes = Math.floor((durationMs % (1000 * 60 * 60)) / (1000 * 60));
    
    return `${hours}h ${minutes}m`;
}
function updatePrice(selector, basePrice) {
    // Rates are supplied by the server (see currency.py) rather than
    // duplicated here, so client and server can never drift apart.
    const rates = window.SKYWAY_RATES || {};
    const symbols = {
        'USD': '$', 'EUR': '\u20ac', 'GBP': '\u00a3',
        'INR': '\u20b9', 'AUD': 'A$', 'CAD': 'C$'
    };
    const noDecimals = ['INR'];

    const currency = selector.value;
    const convertedPrice = basePrice * (rates[currency] ?? 1);
    const digits = noDecimals.includes(currency) ? 0 : 2;

    const priceElement = selector.parentElement.querySelector('.price-value')
                      || selector.nextElementSibling;
    priceElement.textContent = symbols[currency] + convertedPrice.toLocaleString('en-US', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits
    });
}
