document.addEventListener('DOMContentLoaded', function() {
    const bookingForm = document.getElementById('booking-form');
    
    if (bookingForm) {
        bookingForm.addEventListener('submit', function(e) {
            // Client-side validation
            const passengerName = document.getElementById('passenger_name').value.trim();
            const passengerEmail = document.getElementById('passenger_email').value.trim();
            const passengerPhone = document.getElementById('passenger_phone').value.trim();
            
            let isValid = true;
            let errorMessage = '';
            
            if (!passengerName) {
                isValid = false;
                errorMessage += 'Passenger name is required.\n';
                document.getElementById('passenger_name').classList.add('is-invalid');
            } else {
                document.getElementById('passenger_name').classList.remove('is-invalid');
            }
            
            if (!passengerEmail) {
                isValid = false;
                errorMessage += 'Email address is required.\n';
                document.getElementById('passenger_email').classList.add('is-invalid');
            } else if (!validateEmail(passengerEmail)) {
                isValid = false;
                errorMessage += 'Please enter a valid email address.\n';
                document.getElementById('passenger_email').classList.add('is-invalid');
            } else {
                document.getElementById('passenger_email').classList.remove('is-invalid');
            }
            
            if (!passengerPhone) {
                isValid = false;
                errorMessage += 'Phone number is required.\n';
                document.getElementById('passenger_phone').classList.add('is-invalid');
            } else if (!validatePhone(passengerPhone)) {
                isValid = false;
                errorMessage += 'Please enter a valid phone number.\n';
                document.getElementById('passenger_phone').classList.add('is-invalid');
            } else {
                document.getElementById('passenger_phone').classList.remove('is-invalid');
            }
            
            if (!isValid) {
                e.preventDefault();
                alert('Please fix the following errors:\n' + errorMessage);
            }
        });
    }
    
    function validateEmail(email) {
        const re = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
        return re.test(String(email).toLowerCase());
    }
    
    function validatePhone(phone) {
        // Simple phone validation - allows various formats
        const re = /^[+]?[(]?[0-9]{3}[)]?[-\s.]?[0-9]{3}[-\s.]?[0-9]{4,6}$/;
        return re.test(String(phone));
    }
});

// Keep the fare summary in step with the passenger selector.
document.addEventListener('DOMContentLoaded', function () {
    const select = document.getElementById('passenger_count');
    const total = document.getElementById('summaryTotal');
    const count = document.getElementById('summaryCount');
    if (!select || !total) return;

    const fare = parseFloat(total.dataset.fare);
    select.addEventListener('change', function () {
        const n = parseInt(select.value, 10) || 1;
        if (count) count.textContent = n;
        total.textContent = '$' + (fare * n).toLocaleString('en-US', {
            minimumFractionDigits: 2, maximumFractionDigits: 2
        });
    });
});
