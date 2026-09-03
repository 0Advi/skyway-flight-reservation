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
    const conversionRates = {
        'USD': 1.0,
        'EUR': 0.92,
        'GBP': 0.79,
        'INR': 83.24,
        'AUD': 1.53,
        'CAD': 1.36
    };
    
    const symbols = {
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'INR': '₹',
        'AUD': 'A$',
        'CAD': 'C$'
    };
    
    const currency = selector.value;
    const convertedPrice = basePrice * conversionRates[currency];
    const priceElement = selector.nextElementSibling;
    priceElement.textContent = `${symbols[currency]}${convertedPrice.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
}
