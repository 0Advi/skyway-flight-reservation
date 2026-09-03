document.addEventListener('DOMContentLoaded', function() {
    // Initialize datatable for flights table if it exists
    const flightsTable = document.getElementById('flightsTable');
    if (flightsTable) {
        // Sort table by departure time
        sortTable(flightsTable, 3);
    }
    
    // Initialize datatable for bookings table if it exists
    const bookingsTable = document.getElementById('bookingsTable');
    if (bookingsTable) {
        // Sort table by booking date (newest first)
        sortTable(bookingsTable, 5, true);
    }
    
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

function sortTable(table, columnIndex, descending = false) {
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    rows.sort((a, b) => {
        const aValue = a.cells[columnIndex].textContent.trim();
        const bValue = b.cells[columnIndex].textContent.trim();
        
        if (descending) {
            return bValue.localeCompare(aValue);
        } else {
            return aValue.localeCompare(bValue);
        }
    });
    
    // Remove existing rows
    rows.forEach(row => tbody.removeChild(row));
    
    // Append sorted rows
    rows.forEach(row => tbody.appendChild(row));
}
