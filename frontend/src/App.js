import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet';
import Select from 'react-select';
import { io } from 'socket.io-client';
import { 
  Bus, 
  MapPin, 
  Search, 
  Clock, 
  Users, 
  IndianRupee,
  Navigation,
  Calendar,
  Ticket,
  TrendingUp,
  Train
} from 'lucide-react';
import L from 'leaflet';
import './App.css';
import 'leaflet/dist/leaflet.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Fix for default markers in react-leaflet
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require('leaflet/dist/images/marker-icon-2x.png'),
  iconUrl: require('leaflet/dist/images/marker-icon.png'),
  shadowUrl: require('leaflet/dist/images/marker-shadow.png'),
});

// Custom icons for different vehicle types
const busIcon = new L.Icon({
  iconUrl: 'data:image/svg+xml;base64,' + btoa(`
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="8" width="24" height="16" rx="4" fill="#3B82F6"/>
      <rect x="6" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="10" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="14" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="18" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="22" y="10" width="4" height="3" rx="1" fill="white"/>
      <circle cx="10" cy="26" r="2" fill="#1F2937"/>
      <circle cx="22" cy="26" r="2" fill="#1F2937"/>
    </svg>
  `),
  iconSize: [32, 32],
  iconAnchor: [16, 16],
});

const metroIcon = new L.Icon({
  iconUrl: 'data:image/svg+xml;base64,' + btoa(`
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="2" y="6" width="28" height="20" rx="6" fill="#10B981"/>
      <rect x="4" y="8" width="8" height="4" rx="1" fill="white"/>
      <rect x="12" y="8" width="8" height="4" rx="1" fill="white"/>
      <rect x="20" y="8" width="8" height="4" rx="1" fill="white"/>
      <rect x="4" y="14" width="24" height="8" rx="2" fill="white" opacity="0.3"/>
      <circle cx="8" cy="28" r="2" fill="#1F2937"/>
      <circle cx="24" cy="28" r="2" fill="#1F2937"/>
    </svg>
  `),
  iconSize: [32, 32],
  iconAnchor: [16, 16],
});

const CitySelector = ({ onCitySelect, selectedCity }) => {
  const cities = [
    { value: 'delhi', label: 'Delhi', icon: '🏛️' },
    { value: 'mumbai', label: 'Mumbai', icon: '🌊' },
    { value: 'bangalore', label: 'Bangalore', icon: '🌳' },
    { value: 'punjab', label: 'Punjab (Chandigarh)', icon: '🌾' },
    { value: 'pune', label: 'Pune', icon: '🎓' }
  ];

  const customStyles = {
    control: (provided) => ({
      ...provided,
      borderRadius: '12px',
      border: '2px solid #E5E7EB',
      minHeight: '48px',
      boxShadow: 'none',
      '&:hover': {
        border: '2px solid #3B82F6'
      }
    }),
    option: (provided, state) => ({
      ...provided,
      backgroundColor: state.isSelected ? '#3B82F6' : state.isFocused ? '#EBF4FF' : 'white',
      color: state.isSelected ? 'white' : '#1F2937',
      padding: '12px 16px',
      display: 'flex',
      alignItems: 'center'
    })
  };

  return (
    <div className="w-full max-w-md">
      <Select
        options={cities}
        value={cities.find(city => city.value === selectedCity)}
        onChange={(selected) => onCitySelect(selected.value)}
        placeholder="Select a city..."
        styles={customStyles}
        formatOptionLabel={(option) => (
          <div className="flex items-center gap-3">
            <span className="text-xl">{option.icon}</span>
            <span className="font-medium">{option.label}</span>
          </div>
        )}
      />
    </div>
  );
};

const RouteSearch = ({ city, onSearch }) => {
  const [searchForm, setSearchForm] = useState({
    start: '',
    destination: ''
  });

  const handleSearch = () => {
    if (searchForm.start && searchForm.destination && city) {
      onSearch({ ...searchForm, city });
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
      <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
        <Search className="w-5 h-5 text-blue-600" />
        Find Routes
      </h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <input
          type="text"
          placeholder="From (e.g., Central Station)"
          value={searchForm.start}
          onChange={(e) => setSearchForm({...searchForm, start: e.target.value})}
          className="px-4 py-3 border-2 border-gray-200 rounded-lg focus:border-blue-500 focus:outline-none"
        />
        <input
          type="text"
          placeholder="To (e.g., Airport)"
          value={searchForm.destination}
          onChange={(e) => setSearchForm({...searchForm, destination: e.target.value})}
          className="px-4 py-3 border-2 border-gray-200 rounded-lg focus:border-blue-500 focus:outline-none"
        />
        <button
          onClick={handleSearch}
          className="bg-blue-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center justify-center gap-2"
        >
          <Search className="w-4 h-4" />
          Search Routes
        </button>
      </div>
    </div>
  );
};

const RouteResults = ({ routes, onBookTicket }) => {
  if (!routes || routes.length === 0) return null;

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
      <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
        <Navigation className="w-5 h-5 text-green-600" />
        Available Routes
      </h3>
      <div className="space-y-4">
        {routes.map((route) => (
          <div key={route.id} className="border-2 border-gray-100 rounded-lg p-4 hover:border-blue-200 transition-colors">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className={`p-2 rounded-lg ${route.type === 'bus' ? 'bg-blue-100' : 'bg-green-100'}`}>
                  {route.type === 'bus' ? 
                    <Bus className={`w-6 h-6 ${route.type === 'bus' ? 'text-blue-600' : 'text-green-600'}`} /> :
                    <Train className={`w-6 h-6 ${route.type === 'bus' ? 'text-blue-600' : 'text-green-600'}`} />
                  }
                </div>
                <div>
                  <h4 className="font-bold text-lg">{route.route_number}</h4>
                  <div className="flex items-center gap-4 text-sm text-gray-600">
                    <span className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      {route.duration} min
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="w-4 h-4" />
                      {route.stops} stops
                    </span>
                    <span className="flex items-center gap-1">
                      <IndianRupee className="w-4 h-4" />
                      ₹{route.fare}
                    </span>
                  </div>
                </div>
              </div>
              <div className="text-right">
                <div className="text-sm text-gray-600 mb-2">Next: {route.next_departure}</div>
                <button
                  onClick={() => onBookTicket(route)}
                  className="bg-green-600 text-white px-4 py-2 rounded-lg font-medium hover:bg-green-700 transition-colors"
                >
                  Book Ticket
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

const LiveStats = ({ stats }) => {
  if (!stats) return null;

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
      <div className="bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-blue-100 text-sm">Active Buses</p>
            <p className="text-2xl font-bold">{stats.active_buses}</p>
          </div>
          <Bus className="w-8 h-8 text-blue-200" />
        </div>
      </div>
      <div className="bg-gradient-to-r from-green-500 to-green-600 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-green-100 text-sm">Active Metros</p>
            <p className="text-2xl font-bold">{stats.active_metros}</p>
          </div>
          <Train className="w-8 h-8 text-green-200" />
        </div>
      </div>
      <div className="bg-gradient-to-r from-purple-500 to-purple-600 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-purple-100 text-sm">Total Capacity</p>
            <p className="text-2xl font-bold">{stats.total_capacity}</p>
          </div>
          <Users className="w-8 h-8 text-purple-200" />
        </div>
      </div>
      <div className="bg-gradient-to-r from-orange-500 to-orange-600 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-orange-100 text-sm">Occupancy</p>
            <p className="text-2xl font-bold">{stats.occupancy_percentage}%</p>
          </div>
          <TrendingUp className="w-8 h-8 text-orange-200" />
        </div>
      </div>
    </div>
  );
};

const BookingModal = ({ route, onClose, onConfirm }) => {
  const [bookingData, setBookingData] = useState({
    passengers: 1,
    travelDate: new Date().toISOString().split('T')[0]
  });

  const handleBooking = () => {
    const booking = {
      route_id: route.id,
      from_stop: "Central Station", // Mock data
      to_stop: "Airport", // Mock data
      travel_date: bookingData.travelDate,
      passenger_count: bookingData.passengers,
      total_fare: route.fare * bookingData.passengers
    };
    onConfirm(booking);
  };

  if (!route) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-xl p-6 max-w-md w-full mx-4">
        <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
          <Ticket className="w-5 h-5 text-blue-600" />
          Book Ticket - {route.route_number}
        </h3>
        
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Number of Passengers
            </label>
            <select
              value={bookingData.passengers}
              onChange={(e) => setBookingData({...bookingData, passengers: parseInt(e.target.value)})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500"
            >
              {[1,2,3,4,5,6].map(num => (
                <option key={num} value={num}>{num} Passenger{num > 1 ? 's' : ''}</option>
              ))}
            </select>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Travel Date
            </label>
            <input
              type="date"
              value={bookingData.travelDate}
              onChange={(e) => setBookingData({...bookingData, travelDate: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500"
            />
          </div>
          
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="flex justify-between items-center mb-2">
              <span>Base Fare:</span>
              <span>₹{route.fare}</span>
            </div>
            <div className="flex justify-between items-center mb-2">
              <span>Passengers:</span>
              <span>{bookingData.passengers}</span>
            </div>
            <div className="flex justify-between items-center font-bold text-lg border-t pt-2">
              <span>Total:</span>
              <span>₹{(route.fare * bookingData.passengers).toFixed(2)}</span>
            </div>
          </div>
        </div>
        
        <div className="flex gap-4 mt-6">
          <button
            onClick={onClose}
            className="flex-1 bg-gray-200 text-gray-800 py-2 px-4 rounded-lg font-medium hover:bg-gray-300 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleBooking}
            className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-blue-700 transition-colors"
          >
            Book Now
          </button>
        </div>
      </div>
    </div>
  );
};

function App() {
  const [selectedCity, setSelectedCity] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [cities, setCities] = useState({});
  const [stats, setStats] = useState(null);
  const [routes, setRoutes] = useState([]);
  const [showBookingModal, setShowBookingModal] = useState(false);
  const [selectedRoute, setSelectedRoute] = useState(null);
  const [bookingSuccess, setBookingSuccess] = useState(false);

  // Initialize WebSocket connection
  useEffect(() => {
    const wsUrl = BACKEND_URL.replace('http', 'ws');
    const socket = io(wsUrl);

    socket.on('connect', () => {
      console.log('Connected to WebSocket');
    });

    // Listen for vehicle updates
    socket.on('vehicle_update', (data) => {
      if (selectedCity && data.data[selectedCity]) {
        setVehicles(data.data[selectedCity]);
      }
    });

    return () => socket.disconnect();
  }, [selectedCity]);

  // Fetch cities on component mount
  useEffect(() => {
    const fetchCities = async () => {
      try {
        const response = await fetch(`${API}/cities`);
        const data = await response.json();
        setCities(data.cities);
      } catch (error) {
        console.error('Error fetching cities:', error);
      }
    };
    fetchCities();
  }, []);

  // Fetch vehicles and stats when city changes
  useEffect(() => {
    if (selectedCity) {
      fetchVehicles();
      fetchStats();
    }
  }, [selectedCity]);

  const fetchVehicles = async () => {
    try {
      const response = await fetch(`${API}/vehicles/${selectedCity}`);
      const data = await response.json();
      setVehicles(data.vehicles || []);
    } catch (error) {
      console.error('Error fetching vehicles:', error);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await fetch(`${API}/stats/${selectedCity}`);
      const data = await response.json();
      setStats(data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const handleRouteSearch = async (searchData) => {
    try {
      const response = await fetch(`${API}/search-routes`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(searchData),
      });
      const data = await response.json();
      setRoutes(data.routes || []);
    } catch (error) {
      console.error('Error searching routes:', error);
    }
  };

  const handleBookTicket = (route) => {
    setSelectedRoute(route);
    setShowBookingModal(true);
  };

  const handleConfirmBooking = async (bookingData) => {
    try {
      const response = await fetch(`${API}/book-ticket`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(bookingData),
      });
      
      if (response.ok) {
        setShowBookingModal(false);
        setBookingSuccess(true);
        setTimeout(() => setBookingSuccess(false), 3000);
      }
    } catch (error) {
      console.error('Error booking ticket:', error);
    }
  };

  if (!selectedCity) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="container mx-auto px-4 py-12">
          <div className="text-center mb-12">
            <h1 className="text-5xl font-bold text-gray-900 mb-4">
              🚍 India Transport Tracker
            </h1>
            <p className="text-xl text-gray-600 mb-8">
              Real-time tracking of buses and metros across India
            </p>
            <div className="flex justify-center">
              <CitySelector onCitySelect={setSelectedCity} selectedCity={selectedCity} />
            </div>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
            <div className="bg-white rounded-xl shadow-lg p-6 text-center">
              <div className="bg-blue-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
                <MapPin className="w-8 h-8 text-blue-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Live Tracking</h3>
              <p className="text-gray-600">Real-time location of buses and metros with live updates every 10-15 seconds</p>
            </div>
            
            <div className="bg-white rounded-xl shadow-lg p-6 text-center">
              <div className="bg-green-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
                <Search className="w-8 h-8 text-green-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Route Planning</h3>
              <p className="text-gray-600">Find the best routes between any two points with estimated times and fares</p>
            </div>
            
            <div className="bg-white rounded-xl shadow-lg p-6 text-center">
              <div className="bg-purple-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
                <Ticket className="w-8 h-8 text-purple-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Easy Booking</h3>
              <p className="text-gray-600">Book tickets instantly with secure payment options and digital receipts</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const cityInfo = cities[selectedCity];
  const mapCenter = cityInfo ? [cityInfo.center.lat, cityInfo.center.lng] : [28.6139, 77.2090];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <h1 className="text-2xl font-bold text-gray-900">
                🚍 {cityInfo?.name} Transport
              </h1>
              <button
                onClick={() => setSelectedCity(null)}
                className="text-blue-600 hover:text-blue-800 font-medium"
              >
                Change City
              </button>
            </div>
            <div className="text-sm text-gray-600">
              Live Updates • {new Date().toLocaleTimeString()}
            </div>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-4 py-6">
        {/* Success Message */}
        {bookingSuccess && (
          <div className="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded-lg mb-6">
            <div className="flex items-center gap-2">
              <Ticket className="w-5 h-5" />
              <span className="font-medium">Ticket booked successfully! Check your email for details.</span>
            </div>
          </div>
        )}

        {/* Live Stats */}
        <LiveStats stats={stats} />

        {/* Route Search */}
        <RouteSearch city={selectedCity} onSearch={handleRouteSearch} />

        {/* Route Results */}
        <RouteResults routes={routes} onBookTicket={handleBookTicket} />

        {/* Map */}
        <div className="bg-white rounded-xl shadow-lg overflow-hidden">
          <div className="h-96 md:h-[500px]">
            <MapContainer
              center={mapCenter}
              zoom={12}
              style={{ height: '100%', width: '100%' }}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              
              {vehicles.map((vehicle) => (
                <Marker
                  key={vehicle.id}
                  position={[vehicle.current_location.lat, vehicle.current_location.lng]}
                  icon={vehicle.type === 'bus' ? busIcon : metroIcon}
                >
                  <Popup>
                    <div className="text-center">
                      <h3 className="font-bold text-lg mb-2">
                        {vehicle.type === 'bus' ? '🚌' : '🚇'} {vehicle.vehicle_number}
                      </h3>
                      <div className="space-y-1 text-sm">
                        <div className="flex items-center justify-between">
                          <span>Status:</span>
                          <span className={`px-2 py-1 rounded text-xs font-medium ${
                            vehicle.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                          }`}>
                            {vehicle.status}
                          </span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span>Occupancy:</span>
                          <span>{vehicle.current_occupancy}/{vehicle.capacity}</span>
                        </div>
                        <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{ width: `${(vehicle.current_occupancy / vehicle.capacity) * 100}%` }}
                          ></div>
                        </div>
                      </div>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        </div>
      </div>

      {/* Booking Modal */}
      {showBookingModal && (
        <BookingModal
          route={selectedRoute}
          onClose={() => setShowBookingModal(false)}
          onConfirm={handleConfirmBooking}
        />
      )}
    </div>
  );
}

export default App;