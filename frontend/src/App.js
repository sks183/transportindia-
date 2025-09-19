import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import Select from 'react-select';
import { io } from 'socket.io-client';
import { 
  MapPin, 
  Search, 
  Clock, 
  Users, 
  IndianRupee,
  Navigation,
  Ticket,
  TrendingUp,
  Train,
  Bus,
  Shield,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Eye,
  EyeOff,
  User,
  LogOut,
  Filter,
  Phone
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

// Authentication Context
const AuthContext = createContext();

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      fetchUserProfile();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchUserProfile = async () => {
    try {
      const response = await fetch(`${API}/me`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (response.ok) {
        const userData = await response.json();
        setUser(userData);
      } else {
        localStorage.removeItem('token');
        setToken(null);
      }
    } catch (error) {
      console.error('Error fetching user profile:', error);
      localStorage.removeItem('token');
      setToken(null);
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password) => {
    try {
      const response = await fetch(`${API}/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      });
      
      if (response.ok) {
        const data = await response.json();
        localStorage.setItem('token', data.access_token);
        setToken(data.access_token);
        return { success: true };
      } else {
        const error = await response.json();
        return { success: false, error: error.detail };
      }
    } catch (error) {
      return { success: false, error: 'Network error' };
    }
  };

  const register = async (userData) => {
    try {
      const response = await fetch(`${API}/register`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(userData),
      });
      
      if (response.ok) {
        return { success: true };
      } else {
        const error = await response.json();
        return { success: false, error: error.detail };
      }
    } catch (error) {
      return { success: false, error: 'Network error' };
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
  };

  const value = {
    user,
    token,
    login,
    register,
    logout,
    loading
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

// Custom icons for different vehicle types and statuses
const createVehicleIcon = (type, status, isActive) => {
  const getColor = () => {
    if (!isActive) return '#9CA3AF'; // Gray for inactive
    
    switch (status) {
      case 'running': return '#10B981'; // Green
      case 'stopped': return '#F59E0B'; // Yellow/Orange
      case 'delayed': return '#EF4444'; // Red
      default: return '#6B7280'; // Default gray
    }
  };

  const iconSvg = type === 'bus' ? `
    <svg width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="4" y="8" width="24" height="16" rx="4" fill="${getColor()}" opacity="${isActive ? '1' : '0.5'}"/>
      <rect x="6" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="10" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="14" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="18" y="10" width="4" height="3" rx="1" fill="white"/>
      <rect x="22" y="10" width="4" height="3" rx="1" fill="white"/>
      <circle cx="10" cy="26" r="2" fill="#1F2937"/>
      <circle cx="22" cy="26" r="2" fill="#1F2937"/>
    </svg>
  ` : type === 'metro' ? `
    <svg width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="2" y="6" width="28" height="20" rx="6" fill="${getColor()}" opacity="${isActive ? '1' : '0.5'}"/>
      <rect x="4" y="8" width="8" height="4" rx="1" fill="white"/>
      <rect x="12" y="8" width="8" height="4" rx="1" fill="white"/>
      <rect x="20" y="8" width="8" height="4" rx="1" fill="white"/>
      <rect x="4" y="14" width="24" height="8" rx="2" fill="white" opacity="0.3"/>
      <circle cx="8" cy="28" r="2" fill="#1F2937"/>
      <circle cx="24" cy="28" r="2" fill="#1F2937"/>
    </svg>
  ` : `
    <svg width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="6" y="10" width="20" height="12" rx="4" fill="${getColor()}" opacity="${isActive ? '1' : '0.5'}"/>
      <rect x="8" y="12" width="4" height="2" rx="1" fill="white"/>
      <rect x="12" y="12" width="4" height="2" rx="1" fill="white"/>
      <rect x="16" y="12" width="4" height="2" rx="1" fill="white"/>
      <rect x="20" y="12" width="4" height="2" rx="1" fill="white"/>
      <circle cx="12" cy="26" r="2" fill="#1F2937"/>
      <circle cx="20" cy="26" r="2" fill="#1F2937"/>
    </svg>
  `;

  return new L.Icon({
    iconUrl: 'data:image/svg+xml;base64,' + btoa(iconSvg),
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
};

// Status Badge Component
const StatusBadge = ({ status }) => {
  const getStatusConfig = (status) => {
    switch (status) {
      case 'running':
        return { icon: CheckCircle, color: 'text-green-600 bg-green-100', text: 'Running' };
      case 'stopped':
        return { icon: AlertTriangle, color: 'text-yellow-600 bg-yellow-100', text: 'Stopped' };
      case 'delayed':
        return { icon: XCircle, color: 'text-red-600 bg-red-100', text: 'Delayed' };
      default:
        return { icon: Clock, color: 'text-gray-600 bg-gray-100', text: 'Unknown' };
    }
  };

  const config = getStatusConfig(status);
  const IconComponent = config.icon;

  return (
    <span className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${config.color}`}>
      <IconComponent className="w-3 h-3" />
      {config.text}
    </span>
  );
};

// Login Component
const Login = () => {
  const [formData, setFormData] = useState({
    email: '',
    password: ''
  });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    const result = await login(formData.email, formData.password);
    if (result.success) {
      navigate('/dashboard');
    } else {
      setError(result.error);
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-100 to-slate-200 flex items-center justify-center px-4">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-xl p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Welcome Back</h1>
          <p className="text-gray-600">Sign in to track your transport</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Email</label>
            <input
              type="email"
              required
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              className="w-full px-4 py-3 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
              placeholder="Enter your email"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Password</label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                required
                value={formData.password}
                onChange={(e) => setFormData({...formData, password: e.target.value})}
                className="w-full px-4 py-3 pr-12 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
                placeholder="Enter your password"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-3 text-gray-500 hover:text-gray-700"
              >
                {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
              </button>
            </div>
          </div>

          {error && (
            <div className="text-red-600 text-sm bg-red-50 p-3 rounded-lg">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-slate-600 text-white py-3 px-4 rounded-lg font-semibold hover:bg-slate-700 transition-colors disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>

          <div className="text-center">
            <span className="text-gray-600">Don't have an account? </span>
            <button
              type="button"
              onClick={() => navigate('/register')}
              className="text-slate-600 font-semibold hover:text-slate-800"
            >
              Sign up
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Register Component
const Register = () => {
  const [formData, setFormData] = useState({
    email: '',
    phone: '',
    password: '',
    confirmPassword: '',
    full_name: ''
  });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (formData.password !== formData.confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    setLoading(true);

    const result = await register({
      email: formData.email,
      phone: formData.phone,
      password: formData.password,
      full_name: formData.full_name
    });

    if (result.success) {
      navigate('/login');
    } else {
      setError(result.error);
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-100 to-slate-200 flex items-center justify-center px-4">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-xl p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Create Account</h1>
          <p className="text-gray-600">Join the transport revolution</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Full Name</label>
            <input
              type="text"
              required
              value={formData.full_name}
              onChange={(e) => setFormData({...formData, full_name: e.target.value})}
              className="w-full px-4 py-3 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
              placeholder="Enter your full name"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Email</label>
            <input
              type="email"
              required
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              className="w-full px-4 py-3 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
              placeholder="Enter your email"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Phone (Optional)</label>
            <input
              type="tel"
              value={formData.phone}
              onChange={(e) => setFormData({...formData, phone: e.target.value})}
              className="w-full px-4 py-3 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
              placeholder="Enter your phone number"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Password</label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                required
                value={formData.password}
                onChange={(e) => setFormData({...formData, password: e.target.value})}
                className="w-full px-4 py-3 pr-12 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
                placeholder="Create a password"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-3 text-gray-500 hover:text-gray-700"
              >
                {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
              </button>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Confirm Password</label>
            <input
              type="password"
              required
              value={formData.confirmPassword}
              onChange={(e) => setFormData({...formData, confirmPassword: e.target.value})}
              className="w-full px-4 py-3 border-2 border-slate-300 rounded-lg focus:border-slate-500 focus:outline-none transition-colors"
              placeholder="Confirm your password"
            />
          </div>

          {error && (
            <div className="text-red-600 text-sm bg-red-50 p-3 rounded-lg">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-slate-600 text-white py-3 px-4 rounded-lg font-semibold hover:bg-slate-700 transition-colors disabled:opacity-50"
          >
            {loading ? 'Creating account...' : 'Create Account'}
          </button>

          <div className="text-center">
            <span className="text-gray-600">Already have an account? </span>
            <button
              type="button"
              onClick={() => navigate('/login')}
              className="text-slate-600 font-semibold hover:text-slate-800"
            >
              Sign in
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center">
        <div className="text-center">
          <div className="spinner mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" />;
  }

  return children;
};

// SOS Button Component
const SOSButton = ({ userLocation }) => {
  const [isPressed, setIsPressed] = useState(false);
  const [countdown, setCountdown] = useState(null);
  const { token } = useAuth();

  const handleSOSPress = () => {
    setIsPressed(true);
    setCountdown(5);

    const timer = setInterval(() => {
      setCountdown(prev => {
        if (prev <= 1) {
          clearInterval(timer);
          triggerSOS();
          return null;
        }
        return prev - 1;
      });
    }, 1000);
  };

  const cancelSOS = () => {
    setIsPressed(false);
    setCountdown(null);
  };

  const triggerSOS = async () => {
    try {
      await fetch(`${API}/sos-alert`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          location: userLocation,
          message: 'Emergency alert triggered from transport app'
        }),
      });
      
      alert('🚨 Emergency alert sent! Help is on the way.');
    } catch (error) {
      console.error('Error sending SOS alert:', error);
      alert('Failed to send emergency alert. Please call emergency services directly.');
    }
    
    setIsPressed(false);
  };

  if (isPressed) {
    return (
      <div className="fixed bottom-6 right-6 z-50">
        <div className="bg-red-600 text-white p-4 rounded-full shadow-2xl text-center min-w-24">
          <div className="text-2xl font-bold mb-2">{countdown}</div>
          <button
            onClick={cancelSOS}
            className="bg-white text-red-600 px-3 py-1 rounded text-sm font-semibold"
          >
            Cancel
          </button>
        </div>
      </div>
    );
  }

  return (
    <button
      onClick={handleSOSPress}
      className="fixed bottom-6 right-6 z-50 bg-red-600 hover:bg-red-700 text-white p-4 rounded-full shadow-2xl transition-all duration-200 hover:scale-110"
      title="Emergency SOS - Hold to activate"
    >
      <Shield className="w-8 h-8" />
    </button>
  );
};

// Main Dashboard Component
const Dashboard = () => {
  const [selectedCity, setSelectedCity] = useState(null);
  const [vehicles, setVehicles] = useState([]);
  const [cities, setCities] = useState({});
  const [stats, setStats] = useState(null);
  const [routes, setRoutes] = useState([]);
  const [transportFilter, setTransportFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [userLocation, setUserLocation] = useState(null);
  const { user, logout } = useAuth();

  // Get user location
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setUserLocation({
            lat: position.coords.latitude,
            lng: position.coords.longitude
          });
        },
        (error) => {
          console.log('Location access denied');
        }
      );
    }
  }, []);

  // Initialize WebSocket connection
  useEffect(() => {
    const wsUrl = BACKEND_URL.replace('http', 'ws');
    const socket = io(wsUrl);

    socket.on('connect', () => {
      console.log('Connected to WebSocket');
    });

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

  // Fetch vehicles and stats when city or filters change
  useEffect(() => {
    if (selectedCity) {
      fetchVehicles();
      fetchStats();
    }
  }, [selectedCity, transportFilter, statusFilter]);

  const fetchVehicles = async () => {
    try {
      const params = new URLSearchParams();
      if (transportFilter) params.append('transport_type', transportFilter);
      if (statusFilter) params.append('status', statusFilter);
      
      const response = await fetch(`${API}/vehicles/${selectedCity}?${params}`);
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
        body: JSON.stringify({
          ...searchData,
          transport_type: transportFilter
        }),
      });
      const data = await response.json();
      setRoutes(data.routes || []);
    } catch (error) {
      console.error('Error searching routes:', error);
    }
  };

  if (!selectedCity) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-100 to-slate-200">
        {/* Header */}
        <div className="bg-white shadow-sm border-b">
          <div className="container mx-auto px-4 py-4">
            <div className="flex items-center justify-between">
              <h1 className="text-2xl font-bold text-gray-900">
                🚍 India Transport Tracker
              </h1>
              <div className="flex items-center gap-4">
                <span className="text-sm text-gray-600">Welcome, {user?.full_name}</span>
                <button
                  onClick={logout}
                  className="flex items-center gap-2 text-slate-600 hover:text-slate-800 font-medium"
                >
                  <LogOut className="w-4 h-4" />
                  Logout
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="container mx-auto px-4 py-12">
          <div className="text-center mb-12">
            <h2 className="text-4xl font-bold text-gray-900 mb-4">
              Real-time tracking of buses and metros across India
            </h2>
            <p className="text-xl text-gray-600 mb-8">
              Select your city to start tracking
            </p>
            <div className="flex justify-center">
              <CitySelector onCitySelect={setSelectedCity} selectedCity={selectedCity} />
            </div>
          </div>
          
          <FeatureCards />
        </div>
      </div>
    );
  }

  const cityInfo = cities[selectedCity];
  const mapCenter = cityInfo ? [cityInfo.center.lat, cityInfo.center.lng] : [28.6139, 77.2090];

  return (
    <div className="min-h-screen bg-slate-50">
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
                className="text-slate-600 hover:text-slate-800 font-medium"
              >
                Change City
              </button>
            </div>
            <div className="flex items-center gap-4">
              <span className="text-sm text-gray-600">
                Live Updates • {new Date().toLocaleTimeString()}
              </span>
              <div className="flex items-center gap-2">
                <User className="w-4 h-4 text-gray-600" />
                <span className="text-sm text-gray-600">{user?.full_name}</span>
                <button
                  onClick={logout}
                  className="text-slate-600 hover:text-slate-800 ml-2"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-4 py-6">
        {/* Live Stats */}
        <LiveStats stats={stats} />

        {/* Filters */}
        <TransportFilters 
          transportFilter={transportFilter}
          statusFilter={statusFilter}
          onTransportChange={setTransportFilter}
          onStatusChange={setStatusFilter}
          city={selectedCity}
        />

        {/* Route Search */}
        <RouteSearch city={selectedCity} onSearch={handleRouteSearch} />

        {/* Route Results */}
        <RouteResults routes={routes} />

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
                  icon={createVehicleIcon(vehicle.type, vehicle.status, vehicle.is_active)}
                >
                  <Popup>
                    <VehiclePopup vehicle={vehicle} />
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        </div>
      </div>

      {/* SOS Button */}
      <SOSButton userLocation={userLocation} />
    </div>
  );
};

// Additional Components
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
      border: '2px solid #CBD5E1',
      minHeight: '48px',
      boxShadow: 'none',
      '&:hover': {
        border: '2px solid #64748B'
      }
    }),
    option: (provided, state) => ({
      ...provided,
      backgroundColor: state.isSelected ? '#64748B' : state.isFocused ? '#F1F5F9' : 'white',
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

const FeatureCards = () => (
  <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
    <div className="bg-white rounded-xl shadow-lg p-6 text-center">
      <div className="bg-slate-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
        <MapPin className="w-8 h-8 text-slate-600" />
      </div>
      <h3 className="text-xl font-bold mb-2">Live Tracking</h3>
      <p className="text-gray-600">Real-time location of buses and metros with live updates every 10-15 seconds</p>
    </div>
    
    <div className="bg-white rounded-xl shadow-lg p-6 text-center">
      <div className="bg-slate-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
        <Search className="w-8 h-8 text-slate-600" />
      </div>
      <h3 className="text-xl font-bold mb-2">Route Planning</h3>
      <p className="text-gray-600">Find the best routes between any two points with estimated times and fares</p>
    </div>
    
    <div className="bg-white rounded-xl shadow-lg p-6 text-center">
      <div className="bg-slate-100 w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-4">
        <Shield className="w-8 h-8 text-slate-600" />
      </div>
      <h3 className="text-xl font-bold mb-2">Safety First</h3>
      <p className="text-gray-600">Emergency SOS button for instant help and secure travel experience</p>
    </div>
  </div>
);

const TransportFilters = ({ transportFilter, statusFilter, onTransportChange, onStatusChange, city }) => {
  const getAvailableTransports = (city) => {
    const transports = {
      'government_bus': 'Government Bus',
      'private_bus': 'Private Bus', 
      'metro': 'Metro',
      'local_train': 'Local Train',
      'private_shuttle': 'Private Shuttle'
    };

    // Filter based on city capabilities
    if (city === 'mumbai') {
      return Object.entries(transports).filter(([key]) => 
        ['government_bus', 'metro', 'local_train', 'private_shuttle'].includes(key)
      );
    } else if (['delhi', 'bangalore'].includes(city)) {
      return Object.entries(transports).filter(([key]) => 
        ['government_bus', 'metro', 'private_shuttle'].includes(key)
      );
    }
    return Object.entries(transports).filter(([key]) => 
      ['government_bus', 'private_bus'].includes(key)
    );
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
      <div className="flex items-center gap-4 flex-wrap">
        <Filter className="w-5 h-5 text-slate-600" />
        <div className="flex-1 grid grid-cols-1 md:grid-cols-3 gap-4">
          <select
            value={transportFilter}
            onChange={(e) => onTransportChange(e.target.value)}
            className="px-4 py-2 border-2 border-slate-200 rounded-lg focus:border-slate-500 focus:outline-none"
          >
            <option value="">All Transport Types</option>
            {getAvailableTransports(city).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => onStatusChange(e.target.value)}
            className="px-4 py-2 border-2 border-slate-200 rounded-lg focus:border-slate-500 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="inactive">Inactive Only</option>
            <option value="running">Running</option>
            <option value="stopped">Stopped</option>
            <option value="delayed">Delayed</option>
          </select>

          <button
            onClick={() => {
              onTransportChange('');
              onStatusChange('');
            }}
            className="px-4 py-2 bg-slate-100 text-slate-700 rounded-lg hover:bg-slate-200 transition-colors"
          >
            Clear Filters
          </button>
        </div>
      </div>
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
        <Search className="w-5 h-5 text-slate-600" />
        Find Routes
      </h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <input
          type="text"
          placeholder="From (e.g., Central Station)"
          value={searchForm.start}
          onChange={(e) => setSearchForm({...searchForm, start: e.target.value})}
          className="px-4 py-3 border-2 border-slate-200 rounded-lg focus:border-slate-500 focus:outline-none"
        />
        <input
          type="text"
          placeholder="To (e.g., Airport)"
          value={searchForm.destination}
          onChange={(e) => setSearchForm({...searchForm, destination: e.target.value})}
          className="px-4 py-3 border-2 border-slate-200 rounded-lg focus:border-slate-500 focus:outline-none"
        />
        <button
          onClick={handleSearch}
          className="bg-slate-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-slate-700 transition-colors flex items-center justify-center gap-2"
        >
          <Search className="w-4 h-4" />
          Search Routes
        </button>
      </div>
    </div>
  );
};

const RouteResults = ({ routes }) => {
  if (!routes || routes.length === 0) return null;

  const getTransportIcon = (type) => {
    switch(type) {
      case 'bus': return <Bus className="w-6 h-6" />;
      case 'metro': return <Train className="w-6 h-6" />;
      case 'train': return <Train className="w-6 h-6" />;
      default: return <Bus className="w-6 h-6" />;
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
      <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
        <Navigation className="w-5 h-5 text-slate-600" />
        Available Routes
      </h3>
      <div className="space-y-4">
        {routes.map((route) => (
          <div key={route.id} className="border-2 border-slate-100 rounded-lg p-4 hover:border-slate-200 transition-colors">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="p-2 rounded-lg bg-slate-100">
                  {getTransportIcon(route.type)}
                </div>
                <div>
                  <div className="flex items-center gap-3 mb-2">
                    <h4 className="font-bold text-lg">{route.route_number}</h4>
                    <StatusBadge status={route.status} />
                  </div>
                  <div className="flex items-center gap-4 text-sm text-gray-600">
                    <span className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      {route.duration} min
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="w-4 h-4" />
                      {route.distance_km} km
                    </span>
                    <span className="flex items-center gap-1">
                      <IndianRupee className="w-4 h-4" />
                      ₹{route.total_fare}
                    </span>
                  </div>
                </div>
              </div>
              <div className="text-right">
                <div className="text-sm text-gray-600 mb-2">Next: {route.next_departure}</div>
                <span className="text-xs px-2 py-1 bg-slate-100 text-slate-700 rounded">
                  {route.transport_category?.replace('_', ' ').toUpperCase()}
                </span>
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
      <div className="bg-gradient-to-r from-slate-500 to-slate-600 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-slate-100 text-sm">Active Buses</p>
            <p className="text-2xl font-bold">{stats.active_buses}</p>
          </div>
          <Bus className="w-8 h-8 text-slate-200" />
        </div>
      </div>
      <div className="bg-gradient-to-r from-slate-600 to-slate-700 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-slate-100 text-sm">Active Metros</p>
            <p className="text-2xl font-bold">{stats.active_metros || 0}</p>
          </div>
          <Train className="w-8 h-8 text-slate-200" />
        </div>
      </div>
      <div className="bg-gradient-to-r from-slate-700 to-slate-800 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-slate-100 text-sm">Total Capacity</p>
            <p className="text-2xl font-bold">{stats.total_capacity}</p>
          </div>
          <Users className="w-8 h-8 text-slate-200" />
        </div>
      </div>
      <div className="bg-gradient-to-r from-slate-800 to-slate-900 text-white rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-slate-100 text-sm">Occupancy</p>
            <p className="text-2xl font-bold">{stats.occupancy_percentage}%</p>
          </div>
          <TrendingUp className="w-8 h-8 text-slate-200" />
        </div>
      </div>
    </div>
  );
};

const VehiclePopup = ({ vehicle }) => (
  <div className="text-center min-w-48">
    <div className="flex items-center justify-between mb-3">
      <h3 className="font-bold text-lg">
        {vehicle.type === 'bus' ? '🚌' : vehicle.type === 'metro' ? '🚇' : '🚐'} {vehicle.vehicle_number}
      </h3>
      <StatusBadge status={vehicle.status} />
    </div>
    <div className="space-y-2 text-sm">
      <div className="flex items-center justify-between">
        <span>Status:</span>
        <span className={`px-2 py-1 rounded text-xs font-medium ${
          vehicle.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
        }`}>
          {vehicle.is_active ? 'Active' : 'Inactive'}
        </span>
      </div>
      <div className="flex items-center justify-between">
        <span>Type:</span>
        <span className="text-xs px-2 py-1 bg-slate-100 text-slate-700 rounded">
          {vehicle.transport_category?.replace('_', ' ').toUpperCase()}
        </span>
      </div>
      <div className="flex items-center justify-between">
        <span>Occupancy:</span>
        <span>{vehicle.current_occupancy}/{vehicle.capacity}</span>
      </div>
      <div className="w-full bg-slate-200 rounded-full h-2 mt-2">
        <div
          className="bg-slate-600 h-2 rounded-full"
          style={{ width: `${(vehicle.current_occupancy / vehicle.capacity) * 100}%` }}
        ></div>
      </div>
    </div>
  </div>
);

// Main App Component
function App() {
  return (
    <AuthProvider>
      <div className="App">
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/dashboard" element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            } />
            <Route path="/" element={<Navigate to="/dashboard" />} />
          </Routes>
        </BrowserRouter>
      </div>
    </AuthProvider>
  );
}

export default App;