document.addEventListener('DOMContentLoaded', function() {
    const searchForm = document.getElementById('search-form');
    const searchResults = document.getElementById('search-results');
    const flightsContainer = document.getElementById('flights-container');
    const noFlights = document.getElementById('no-flights');
    const originCityElem = document.getElementById('origin-city');
    const destinationCityElem = document.getElementById('destination-city');
    const departureDateElem = document.getElementById('departure-date');
    
    if (searchForm) {
        searchForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const originSelect = document.getElementById('origin');
            const destinationSelect = document.getElementById('destination');
            const departureDateInput = document.getElementById('departure_date');
            
            const originId = originSelect.value;
            const destinationId = destinationSelect.value;
            const departureDate = departureDateInput.value;
            
            if (originId === destinationId) {
                alert('Origin and destination cannot be the same.');
                return;
            }
            
            const originText = originSelect.options[originSelect.selectedIndex].text;
            const destinationText = destinationSelect.options[destinationSelect.selectedIndex].text;
            
            // Display the search parameters
            originCityElem.textContent = originText;
            destinationCityElem.textContent = destinationText;
            departureDateElem.textContent = formatDate(departureDate);
            
            // Show loading state
            flightsContainer.innerHTML = '<div class="text-center p-5"><div class="spinner-border text-accent" role="status"></div><p class="mt-3 text-primary">Searching for flights...</p><div class="mt-3"><i class="fas fa-plane text-accent2" style="animation: fly 2s infinite ease-in-out;"></i></div></div>';
            searchResults.classList.remove('d-none');
            noFlights.classList.add('d-none');
            
            // Search for flights through API
            fetch('/api/flights/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    origin_id: originId,
                    destination_id: destinationId,
                    departure_date: departureDate
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success && data.flights.length > 0) {
                    displayFlights(data.flights);
                } else {
                    flightsContainer.innerHTML = '';
                    noFlights.classList.remove('d-none');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                flightsContainer.innerHTML = '<div class="alert alert-danger m-3 border-accent2" style="border-left: 4px solid var(--sky-accent2);"><i class="fas fa-exclamation-triangle text-accent2 me-2"></i> An error occurred while searching for flights. Please try again later.</div>';
            });
        });
    }
    
    function displayFlights(flights) {
        flightsContainer.innerHTML = '';
        
        // Sort flights by price for better comparison
        flights.sort((a, b) => a.price - b.price);
        
        // Find the cheapest flight for highlighting
        const cheapestFlight = flights[0];
        
        flights.forEach(flight => {
            const duration = calculateDuration(flight.departure_time, flight.arrival_time);
            const isCheapest = flight.id === cheapestFlight.id;
            
            const flightElement = document.createElement('div');
            flightElement.className = 'list-group-item bg-white-content' + (isCheapest ? ' border-accent2' : '');
            flightElement.style.borderLeft = isCheapest ? '4px solid var(--sky-accent2)' : '';
            flightElement.innerHTML = `
                <div class="row align-items-center">
                    <div class="col-md-2 text-center mb-3 mb-md-0">
                        <h5 class="mb-1 text-primary">${flight.airline}</h5>
                        <p class="text-muted mb-0">${flight.flight_number}</p>
                    </div>
                    <div class="col-md-5 mb-3 mb-md-0">
                        <div class="d-flex justify-content-between align-items-center">
                            <div class="text-center">
                                <h5 class="mb-0 text-primary">${formatTime(flight.departure_time)}</h5>
                                <p class="mb-0 badge bg-primary">${flight.origin.code}</p>
                            </div>
                            <div class="flex-grow-1 px-3">
                                <div class="d-flex flex-column align-items-center">
                                    <div class="text-accent small fw-bold">${duration}</div>
                                    <div class="progress w-100" style="height: 2px;">
                                        <div class="progress-bar bg-accent" style="width: 100%"></div>
                                    </div>
                                    <div class="text-primary small">Direct <i class="fas fa-plane text-accent2 ms-1" style="font-size: 12px;"></i></div>
                                </div>
                            </div>
                            <div class="text-center">
                                <h5 class="mb-0 text-primary">${formatTime(flight.arrival_time)}</h5>
                                <p class="mb-0 badge bg-primary">${flight.destination.code}</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-3 text-center mb-3 mb-md-0">
                        <div class="price-container">
                            <h4 class="text-${isCheapest ? 'accent2' : 'accent'} mb-0 fw-bold">${formatPrice(flight.price)}</h4>
                            ${isCheapest ? '<span class="badge bg-accent2 mb-2">Best Price</span>' : ''}
                            <div class="text-primary small fw-bold">${flight.available_seats} seats available</div>
                        </div>
                    </div>
                    <div class="col-md-2 text-center">
                        <a href="/booking/${flight.id}" class="btn btn-${isCheapest ? 'accent2' : 'accent'} w-100 text-white">
                            ${isCheapest ? '<i class="fas fa-check me-1"></i>' : ''} Book Now
                        </a>
                    </div>
                </div>
            `;
            
            flightsContainer.appendChild(flightElement);
        });
    }
    
    function formatPrice(price) {
        return '$' + parseFloat(price).toFixed(2);
    }
    
    function formatTime(dateTimeStr) {
        const date = new Date(dateTimeStr);
        return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    }
    
    function formatDate(dateStr) {
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
    }
    
    function calculateDuration(departureTime, arrivalTime) {
        const departure = new Date(departureTime);
        const arrival = new Date(arrivalTime);
        const durationMs = arrival - departure;
        
        const hours = Math.floor(durationMs / (1000 * 60 * 60));
        const minutes = Math.floor((durationMs % (1000 * 60 * 60)) / (1000 * 60));
        
        return `${hours}h ${minutes}m`;
    }
});
