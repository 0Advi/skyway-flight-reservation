document.addEventListener('DOMContentLoaded', function() {
    // Ordering is done by the server (and the lists are paginated), so there
    // is no client-side sort here -- re-sorting a single page would contradict
    // the order the rows were selected in.

    // Handle flight form validation
    const flightForm = document.querySelector('form');
    if (flightForm && (window.location.href.includes('edit_flight') || window.location.href.includes('new_flight'))) {
        flightForm.addEventListener('submit', function(e) {
            const departureTime = new Date(document.getElementById('departure_time').value);
            const arrivalTime = new Date(document.getElementById('arrival_time').value);
            const capacity = parseInt(document.getElementById('capacity').value);
            const availableSeats = parseInt(document.getElementById('available_seats').value);
            
            let isValid = true;
            let errorMessage = '';
            
            if (arrivalTime <= departureTime) {
                isValid = false;
                errorMessage += 'Arrival time must be after departure time.\n';
                document.getElementById('arrival_time').classList.add('is-invalid');
            } else {
                document.getElementById('arrival_time').classList.remove('is-invalid');
            }
            
            if (availableSeats > capacity) {
                isValid = false;
                errorMessage += 'Available seats cannot exceed total capacity.\n';
                document.getElementById('available_seats').classList.add('is-invalid');
            } else {
                document.getElementById('available_seats').classList.remove('is-invalid');
            }
            
            if (!isValid) {
                e.preventDefault();
                alert('Please fix the following errors:\n' + errorMessage);
            }
        });
    }
});
