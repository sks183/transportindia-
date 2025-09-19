#!/usr/bin/env python3
"""
Enhanced Backend API Testing for India Public Transport Tracking Platform
Tests all API endpoints including authentication, enhanced filtering, fare calculation, SOS alerts
"""

import requests
import json
import asyncio
import websockets
import time
from datetime import datetime
import uuid

# Configuration
BASE_URL = "https://transportmap.preview.emergentagent.com/api"
WS_URL = "wss://transportmap.preview.emergentagent.com/ws"

# Test cities
TEST_CITIES = ["delhi", "mumbai", "bangalore", "punjab", "pune"]

# Test transport categories
TRANSPORT_CATEGORIES = ["government_bus", "private_bus", "metro", "local_train", "private_shuttle"]

class BackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = []
        self.auth_token = None
        self.test_user_email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"
        
    def log_test(self, test_name, success, details="", error=""):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "error": error,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   Details: {details}")
        if error:
            print(f"   Error: {error}")
        print()

    def test_user_registration(self):
        """Test POST /api/register endpoint"""
        try:
            test_user = {
                "email": self.test_user_email,
                "phone": "+91-9876543210",
                "password": "SecurePass123!",
                "full_name": "Test User"
            }
            
            response = self.session.post(f"{BASE_URL}/register", json=test_user)
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "email", "full_name", "is_active", "created_at"]
                
                if all(field in data for field in required_fields):
                    if (data["email"] == test_user["email"] and 
                        data["full_name"] == test_user["full_name"] and
                        data["is_active"] == True):
                        self.log_test("User Registration", True, f"User registered with ID: {data['id']}")
                        return True
                    else:
                        self.log_test("User Registration", False, "", "User data mismatch")
                        return False
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_test("User Registration", False, "", f"Missing fields: {missing_fields}")
                    return False
            else:
                self.log_test("User Registration", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("User Registration", False, "", str(e))
            return False

    def test_user_login(self):
        """Test POST /api/login endpoint"""
        try:
            login_data = {
                "email": self.test_user_email,
                "password": "SecurePass123!"
            }
            
            response = self.session.post(f"{BASE_URL}/login", json=login_data)
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "token_type" in data:
                    if data["token_type"] == "bearer" and data["access_token"]:
                        self.auth_token = data["access_token"]
                        # Set authorization header for future requests
                        self.session.headers.update({"Authorization": f"Bearer {self.auth_token}"})
                        self.log_test("User Login", True, "JWT token received and set")
                        return True
                    else:
                        self.log_test("User Login", False, "", "Invalid token type or empty token")
                        return False
                else:
                    self.log_test("User Login", False, "", "Missing access_token or token_type")
                    return False
            else:
                self.log_test("User Login", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("User Login", False, "", str(e))
            return False

    def test_get_current_user(self):
        """Test GET /api/me endpoint (requires authentication)"""
        if not self.auth_token:
            self.log_test("Get Current User", False, "", "No auth token available")
            return False
            
        try:
            response = self.session.get(f"{BASE_URL}/me")
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "email", "full_name", "is_active"]
                
                if all(field in data for field in required_fields):
                    if data["email"] == self.test_user_email:
                        self.log_test("Get Current User", True, f"Retrieved user profile for {data['email']}")
                        return True
                    else:
                        self.log_test("Get Current User", False, "", "Email mismatch in profile")
                        return False
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_test("Get Current User", False, "", f"Missing fields: {missing_fields}")
                    return False
            else:
                self.log_test("Get Current User", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get Current User", False, "", str(e))
            return False

    def test_enhanced_vehicle_filtering(self):
        """Test GET /api/vehicles/{city} with transport_type and status filtering"""
        all_passed = True
        
        # Test transport_type filtering
        for city in ["delhi", "mumbai", "bangalore"]:  # Cities with multiple transport types
            try:
                # Test filtering by government_bus
                response = self.session.get(f"{BASE_URL}/vehicles/{city}?transport_type=government_bus")
                if response.status_code == 200:
                    data = response.json()
                    if "vehicles" in data:
                        vehicles = data["vehicles"]
                        if all(v.get("transport_category") == "government_bus" for v in vehicles):
                            self.log_test(f"Filter {city.title()} by Government Bus", True, 
                                        f"Found {len(vehicles)} government buses")
                        else:
                            self.log_test(f"Filter {city.title()} by Government Bus", False, 
                                        "", "Some vehicles don't match filter")
                            all_passed = False
                    else:
                        self.log_test(f"Filter {city.title()} by Government Bus", False, 
                                    "", "Missing vehicles field")
                        all_passed = False
                else:
                    self.log_test(f"Filter {city.title()} by Government Bus", False, 
                                "", f"HTTP {response.status_code}")
                    all_passed = False
                    
                # Test filtering by metro (for major cities)
                response = self.session.get(f"{BASE_URL}/vehicles/{city}?transport_type=metro")
                if response.status_code == 200:
                    data = response.json()
                    if "vehicles" in data:
                        vehicles = data["vehicles"]
                        if all(v.get("transport_category") == "metro" for v in vehicles):
                            self.log_test(f"Filter {city.title()} by Metro", True, 
                                        f"Found {len(vehicles)} metro vehicles")
                        else:
                            self.log_test(f"Filter {city.title()} by Metro", False, 
                                        "", "Some vehicles don't match filter")
                            all_passed = False
                    else:
                        self.log_test(f"Filter {city.title()} by Metro", False, 
                                    "", "Missing vehicles field")
                        all_passed = False
                        
            except Exception as e:
                self.log_test(f"Filter {city.title()} Transport Types", False, "", str(e))
                all_passed = False
        
        # Test status filtering
        try:
            response = self.session.get(f"{BASE_URL}/vehicles/delhi?status=active")
            if response.status_code == 200:
                data = response.json()
                if "vehicles" in data:
                    vehicles = data["vehicles"]
                    if all(v.get("is_active") == True for v in vehicles):
                        self.log_test("Filter by Active Status", True, 
                                    f"Found {len(vehicles)} active vehicles")
                    else:
                        self.log_test("Filter by Active Status", False, 
                                    "", "Some vehicles are not active")
                        all_passed = False
                else:
                    self.log_test("Filter by Active Status", False, "", "Missing vehicles field")
                    all_passed = False
            else:
                self.log_test("Filter by Active Status", False, "", f"HTTP {response.status_code}")
                all_passed = False
                
            # Test running status filter
            response = self.session.get(f"{BASE_URL}/vehicles/delhi?status=running")
            if response.status_code == 200:
                data = response.json()
                if "vehicles" in data:
                    vehicles = data["vehicles"]
                    if all(v.get("status") == "running" for v in vehicles):
                        self.log_test("Filter by Running Status", True, 
                                    f"Found {len(vehicles)} running vehicles")
                    else:
                        self.log_test("Filter by Running Status", False, 
                                    "", "Some vehicles are not running")
                        all_passed = False
                else:
                    self.log_test("Filter by Running Status", False, "", "Missing vehicles field")
                    all_passed = False
            else:
                self.log_test("Filter by Running Status", False, "", f"HTTP {response.status_code}")
                all_passed = False
                
        except Exception as e:
            self.log_test("Status Filtering", False, "", str(e))
            all_passed = False
        
        return all_passed

    def test_fare_calculation(self):
        """Test POST /api/calculate-fare endpoint"""
        try:
            # Test different transport categories
            test_cases = [
                {"transport_category": "government_bus", "distance_km": 5.0, "expected_min": 10, "expected_max": 15},
                {"transport_category": "private_bus", "distance_km": 3.0, "expected_min": 12, "expected_max": 18},
                {"transport_category": "metro", "distance_km": 8.0, "expected_min": 30, "expected_max": 40},
                {"transport_category": "local_train", "distance_km": 10.0, "expected_min": 12, "expected_max": 18},
                {"transport_category": "private_shuttle", "distance_km": 2.0, "expected_min": 20, "expected_max": 25}
            ]
            
            all_passed = True
            for test_case in test_cases:
                response = self.session.post(f"{BASE_URL}/calculate-fare", json=test_case)
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["transport_category", "distance_km", "base_fare", "per_km_rate", "total_fare"]
                    
                    if all(field in data for field in required_fields):
                        total_fare = data["total_fare"]
                        if test_case["expected_min"] <= total_fare <= test_case["expected_max"]:
                            self.log_test(f"Fare Calculation - {test_case['transport_category']}", True, 
                                        f"Distance: {test_case['distance_km']}km, Fare: ₹{total_fare}")
                        else:
                            self.log_test(f"Fare Calculation - {test_case['transport_category']}", False, 
                                        "", f"Fare ₹{total_fare} outside expected range ₹{test_case['expected_min']}-{test_case['expected_max']}")
                            all_passed = False
                    else:
                        missing_fields = [field for field in required_fields if field not in data]
                        self.log_test(f"Fare Calculation - {test_case['transport_category']}", False, 
                                    "", f"Missing fields: {missing_fields}")
                        all_passed = False
                else:
                    self.log_test(f"Fare Calculation - {test_case['transport_category']}", False, 
                                "", f"HTTP {response.status_code}: {response.text}")
                    all_passed = False
            
            # Test invalid transport category
            invalid_request = {"transport_category": "invalid_type", "distance_km": 5.0}
            response = self.session.post(f"{BASE_URL}/calculate-fare", json=invalid_request)
            if response.status_code == 400:
                self.log_test("Fare Calculation - Invalid Category", True, "Properly rejects invalid transport category")
            else:
                self.log_test("Fare Calculation - Invalid Category", False, 
                            "", f"Should return 400 for invalid category, got {response.status_code}")
                all_passed = False
            
            return all_passed
            
        except Exception as e:
            self.log_test("Fare Calculation", False, "", str(e))
            return False
    def test_health_check(self):
        """Test GET /api/ endpoint"""
        try:
            response = self.session.get(f"{BASE_URL}/")
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "version" in data:
                    self.log_test("Health Check API", True, f"Response: {data}")
                    return True
                else:
                    self.log_test("Health Check API", False, "", "Missing required fields in response")
                    return False
            else:
                self.log_test("Health Check API", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Health Check API", False, "", str(e))
            return False

    def test_get_cities(self):
        """Test GET /api/cities endpoint"""
        try:
            response = self.session.get(f"{BASE_URL}/cities")
            if response.status_code == 200:
                data = response.json()
                if "cities" in data:
                    cities = data["cities"]
                    expected_cities = set(TEST_CITIES)
                    actual_cities = set(cities.keys())
                    
                    if expected_cities.issubset(actual_cities):
                        # Validate city structure
                        valid_structure = True
                        for city_key, city_data in cities.items():
                            required_fields = ["name", "center", "bounds"]
                            if not all(field in city_data for field in required_fields):
                                valid_structure = False
                                break
                        
                        if valid_structure:
                            self.log_test("Get Cities API", True, f"Found {len(cities)} cities with valid structure")
                            return True
                        else:
                            self.log_test("Get Cities API", False, "", "Invalid city data structure")
                            return False
                    else:
                        missing = expected_cities - actual_cities
                        self.log_test("Get Cities API", False, "", f"Missing cities: {missing}")
                        return False
                else:
                    self.log_test("Get Cities API", False, "", "Missing 'cities' field in response")
                    return False
            else:
                self.log_test("Get Cities API", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get Cities API", False, "", str(e))
            return False

    def test_get_all_vehicles(self):
        """Test GET /api/vehicles endpoint"""
        try:
            response = self.session.get(f"{BASE_URL}/vehicles")
            if response.status_code == 200:
                data = response.json()
                if "vehicles" in data:
                    vehicles = data["vehicles"]
                    if isinstance(vehicles, dict):
                        total_vehicles = sum(len(city_vehicles) for city_vehicles in vehicles.values())
                        if total_vehicles > 0:
                            # Validate vehicle structure
                            sample_vehicle = None
                            for city_vehicles in vehicles.values():
                                if city_vehicles:
                                    sample_vehicle = city_vehicles[0]
                                    break
                            
                            if sample_vehicle:
                                required_fields = ["id", "vehicle_number", "type", "current_location", "status", "capacity", "current_occupancy", "city"]
                                if all(field in sample_vehicle for field in required_fields):
                                    self.log_test("Get All Vehicles API", True, f"Found {total_vehicles} vehicles across {len(vehicles)} cities")
                                    return True
                                else:
                                    missing_fields = [field for field in required_fields if field not in sample_vehicle]
                                    self.log_test("Get All Vehicles API", False, "", f"Missing vehicle fields: {missing_fields}")
                                    return False
                            else:
                                self.log_test("Get All Vehicles API", False, "", "No vehicles found in any city")
                                return False
                        else:
                            self.log_test("Get All Vehicles API", False, "", "No vehicles found")
                            return False
                    else:
                        self.log_test("Get All Vehicles API", False, "", "Vehicles data is not in expected format")
                        return False
                else:
                    self.log_test("Get All Vehicles API", False, "", "Missing 'vehicles' field in response")
                    return False
            else:
                self.log_test("Get All Vehicles API", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get All Vehicles API", False, "", str(e))
            return False

    def test_get_vehicles_by_city(self):
        """Test GET /api/vehicles/{city} endpoint for each city"""
        all_passed = True
        
        for city in TEST_CITIES:
            try:
                response = self.session.get(f"{BASE_URL}/vehicles/{city}")
                if response.status_code == 200:
                    data = response.json()
                    if "vehicles" in data:
                        vehicles = data["vehicles"]
                        if isinstance(vehicles, list):
                            if len(vehicles) > 0:
                                # Check vehicle types
                                bus_count = len([v for v in vehicles if v.get("type") == "bus"])
                                metro_count = len([v for v in vehicles if v.get("type") == "metro"])
                                
                                # Major cities should have both buses and metros
                                if city in ["delhi", "mumbai", "bangalore"]:
                                    if bus_count > 0 and metro_count > 0:
                                        self.log_test(f"Get Vehicles for {city.title()}", True, f"Found {bus_count} buses and {metro_count} metros")
                                    else:
                                        self.log_test(f"Get Vehicles for {city.title()}", False, "", f"Expected both buses and metros, got {bus_count} buses and {metro_count} metros")
                                        all_passed = False
                                else:
                                    # Other cities should have at least buses
                                    if bus_count > 0:
                                        self.log_test(f"Get Vehicles for {city.title()}", True, f"Found {bus_count} buses")
                                    else:
                                        self.log_test(f"Get Vehicles for {city.title()}", False, "", "No buses found")
                                        all_passed = False
                            else:
                                self.log_test(f"Get Vehicles for {city.title()}", False, "", "No vehicles found")
                                all_passed = False
                        else:
                            self.log_test(f"Get Vehicles for {city.title()}", False, "", "Vehicles data is not a list")
                            all_passed = False
                    else:
                        self.log_test(f"Get Vehicles for {city.title()}", False, "", "Missing 'vehicles' field in response")
                        all_passed = False
                else:
                    self.log_test(f"Get Vehicles for {city.title()}", False, "", f"HTTP {response.status_code}: {response.text}")
                    all_passed = False
            except Exception as e:
                self.log_test(f"Get Vehicles for {city.title()}", False, "", str(e))
                all_passed = False
        
        return all_passed

    def test_get_city_stats(self):
        """Test GET /api/stats/{city} endpoint for each city"""
        all_passed = True
        
        for city in TEST_CITIES:
            try:
                response = self.session.get(f"{BASE_URL}/stats/{city}")
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["city", "active_buses", "active_metros", "total_vehicles", "total_capacity", "total_occupancy", "occupancy_percentage"]
                    
                    if all(field in data for field in required_fields):
                        # Validate data types and ranges
                        if (isinstance(data["active_buses"], int) and data["active_buses"] >= 0 and
                            isinstance(data["active_metros"], int) and data["active_metros"] >= 0 and
                            isinstance(data["total_vehicles"], int) and data["total_vehicles"] > 0 and
                            isinstance(data["occupancy_percentage"], (int, float)) and 0 <= data["occupancy_percentage"] <= 100):
                            
                            self.log_test(f"Get Stats for {city.title()}", True, 
                                        f"Buses: {data['active_buses']}, Metros: {data['active_metros']}, "
                                        f"Total: {data['total_vehicles']}, Occupancy: {data['occupancy_percentage']}%")
                        else:
                            self.log_test(f"Get Stats for {city.title()}", False, "", "Invalid data types or ranges in stats")
                            all_passed = False
                    else:
                        missing_fields = [field for field in required_fields if field not in data]
                        self.log_test(f"Get Stats for {city.title()}", False, "", f"Missing fields: {missing_fields}")
                        all_passed = False
                else:
                    self.log_test(f"Get Stats for {city.title()}", False, "", f"HTTP {response.status_code}: {response.text}")
                    all_passed = False
            except Exception as e:
                self.log_test(f"Get Stats for {city.title()}", False, "", str(e))
                all_passed = False
        
        return all_passed

    def test_enhanced_route_search(self):
        """Test POST /api/search-routes with enhanced features"""
        try:
            # Test basic route search
            test_data = {
                "start": "Connaught Place",
                "destination": "India Gate", 
                "city": "delhi"
            }
            
            response = self.session.post(f"{BASE_URL}/search-routes", json=test_data)
            if response.status_code == 200:
                data = response.json()
                if "routes" in data and "from" in data and "to" in data and "city" in data:
                    routes = data["routes"]
                    if isinstance(routes, list) and len(routes) > 0:
                        # Validate enhanced route structure with fare calculation
                        sample_route = routes[0]
                        required_fields = ["id", "route_number", "type", "transport_category", 
                                         "duration", "distance_km", "base_fare", "total_fare", 
                                         "stops", "next_departure", "frequency", "status"]
                        
                        if all(field in sample_route for field in required_fields):
                            # Verify fare calculation is realistic
                            total_fare = sample_route["total_fare"]
                            base_fare = sample_route["base_fare"]
                            if total_fare >= base_fare and total_fare > 0:
                                self.log_test("Enhanced Route Search", True, 
                                            f"Found {len(routes)} routes with fare calculation")
                                
                                # Test transport type filtering
                                filtered_data = {**test_data, "transport_type": "government_bus"}
                                filtered_response = self.session.post(f"{BASE_URL}/search-routes", json=filtered_data)
                                if filtered_response.status_code == 200:
                                    filtered_routes = filtered_response.json().get("routes", [])
                                    if all(r.get("transport_category") == "government_bus" for r in filtered_routes):
                                        self.log_test("Route Search with Transport Filter", True, 
                                                    f"Found {len(filtered_routes)} government bus routes")
                                        return True
                                    else:
                                        self.log_test("Route Search with Transport Filter", False, 
                                                    "", "Filter not working properly")
                                        return False
                                else:
                                    self.log_test("Route Search with Transport Filter", False, 
                                                "", f"HTTP {filtered_response.status_code}")
                                    return False
                            else:
                                self.log_test("Enhanced Route Search", False, 
                                            "", f"Invalid fare calculation: total={total_fare}, base={base_fare}")
                                return False
                        else:
                            missing_fields = [field for field in required_fields if field not in sample_route]
                            self.log_test("Enhanced Route Search", False, 
                                        "", f"Missing route fields: {missing_fields}")
                            return False
                    else:
                        self.log_test("Enhanced Route Search", False, "", "No routes found or invalid format")
                        return False
                else:
                    self.log_test("Enhanced Route Search", False, "", "Missing required fields in response")
                    return False
            else:
                self.log_test("Enhanced Route Search", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Enhanced Route Search", False, "", str(e))
            return False

    def test_sos_alert_system(self):
        """Test POST /api/sos-alert endpoint (requires authentication)"""
        if not self.auth_token:
            self.log_test("SOS Alert System", False, "", "No auth token available")
            return False
            
        try:
            sos_data = {
                "location": {"lat": 28.6139, "lng": 77.2090},
                "message": "Emergency situation - need immediate help",
                "emergency_contact": "+91-9876543210"
            }
            
            response = self.session.post(f"{BASE_URL}/sos-alert", json=sos_data)
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "alert_id" in data:
                    if "successfully" in data["message"].lower():
                        self.log_test("SOS Alert System", True, 
                                    f"SOS alert created with ID: {data['alert_id']}")
                        return True
                    else:
                        self.log_test("SOS Alert System", False, "", "Unexpected success message")
                        return False
                else:
                    self.log_test("SOS Alert System", False, "", "Missing message or alert_id in response")
                    return False
            else:
                self.log_test("SOS Alert System", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("SOS Alert System", False, "", str(e))
            return False

    def test_enhanced_statistics(self):
        """Test GET /api/stats/{city} with enhanced status breakdown"""
        all_passed = True
        
        for city in TEST_CITIES:
            try:
                response = self.session.get(f"{BASE_URL}/stats/{city}")
                if response.status_code == 200:
                    data = response.json()
                    required_fields = ["city", "active_buses", "active_metros", "active_shuttles", 
                                     "total_active_vehicles", "total_vehicles", "status_breakdown",
                                     "total_capacity", "total_occupancy", "occupancy_percentage"]
                    
                    if all(field in data for field in required_fields):
                        # Validate status breakdown structure
                        status_breakdown = data["status_breakdown"]
                        if isinstance(status_breakdown, dict):
                            status_fields = ["running", "stopped", "delayed"]
                            if all(field in status_breakdown for field in status_fields):
                                # Validate data consistency
                                total_status = sum(status_breakdown.values())
                                active_vehicles = data["total_active_vehicles"]
                                
                                if total_status <= active_vehicles:  # Status breakdown should not exceed active vehicles
                                    self.log_test(f"Enhanced Stats for {city.title()}", True, 
                                                f"Active: {active_vehicles}, Running: {status_breakdown['running']}, "
                                                f"Stopped: {status_breakdown['stopped']}, Delayed: {status_breakdown['delayed']}")
                                else:
                                    self.log_test(f"Enhanced Stats for {city.title()}", False, 
                                                "", f"Status breakdown total ({total_status}) exceeds active vehicles ({active_vehicles})")
                                    all_passed = False
                            else:
                                missing_status = [field for field in status_fields if field not in status_breakdown]
                                self.log_test(f"Enhanced Stats for {city.title()}", False, 
                                            "", f"Missing status fields: {missing_status}")
                                all_passed = False
                        else:
                            self.log_test(f"Enhanced Stats for {city.title()}", False, 
                                        "", "status_breakdown is not a dictionary")
                            all_passed = False
                    else:
                        missing_fields = [field for field in required_fields if field not in data]
                        self.log_test(f"Enhanced Stats for {city.title()}", False, 
                                    "", f"Missing fields: {missing_fields}")
                        all_passed = False
                else:
                    self.log_test(f"Enhanced Stats for {city.title()}", False, 
                                "", f"HTTP {response.status_code}: {response.text}")
                    all_passed = False
            except Exception as e:
                self.log_test(f"Enhanced Stats for {city.title()}", False, "", str(e))
                all_passed = False
        
        return all_passed

    def test_book_ticket(self):
        """Test POST /api/book-ticket endpoint"""
        try:
            test_booking = {
                "user_id": str(uuid.uuid4()),
                "route_id": "route_delhi_1",
                "from_stop": "Connaught Place",
                "to_stop": "India Gate",
                "travel_date": "2024-01-15",
                "passenger_count": 2,
                "total_fare": 25.50
            }
            
            response = self.session.post(f"{BASE_URL}/book-ticket", json=test_booking)
            if response.status_code == 200:
                data = response.json()
                required_fields = ["id", "user_id", "route_id", "from_stop", "to_stop", "travel_date", 
                                 "passenger_count", "total_fare", "booking_status", "payment_status", "created_at"]
                
                if all(field in data for field in required_fields):
                    if (data["booking_status"] == "confirmed" and 
                        data["payment_status"] == "paid" and
                        data["user_id"] == test_booking["user_id"]):
                        
                        self.log_test("Book Ticket API", True, f"Booking created with ID: {data['id']}")
                        return data["id"], data["user_id"]  # Return for booking history test
                    else:
                        self.log_test("Book Ticket API", False, "", "Invalid booking or payment status")
                        return None, None
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_test("Book Ticket API", False, "", f"Missing booking fields: {missing_fields}")
                    return None, None
            else:
                self.log_test("Book Ticket API", False, "", f"HTTP {response.status_code}: {response.text}")
                return None, None
        except Exception as e:
            self.log_test("Book Ticket API", False, "", str(e))
            return None, None

    def test_get_bookings(self, user_id):
        """Test GET /api/bookings/{user_id} endpoint"""
        if not user_id:
            self.log_test("Get Bookings API", False, "", "No user_id provided from booking test")
            return False
            
        try:
            response = self.session.get(f"{BASE_URL}/bookings/{user_id}")
            if response.status_code == 200:
                data = response.json()
                if "bookings" in data:
                    bookings = data["bookings"]
                    if isinstance(bookings, list):
                        if len(bookings) > 0:
                            # Validate booking structure
                            sample_booking = bookings[0]
                            if "id" in sample_booking and "user_id" in sample_booking:
                                self.log_test("Get Bookings API", True, f"Found {len(bookings)} booking(s) for user")
                                return True
                            else:
                                self.log_test("Get Bookings API", False, "", "Invalid booking structure")
                                return False
                        else:
                            self.log_test("Get Bookings API", True, "No bookings found for user (valid response)")
                            return True
                    else:
                        self.log_test("Get Bookings API", False, "", "Bookings data is not a list")
                        return False
                else:
                    self.log_test("Get Bookings API", False, "", "Missing 'bookings' field in response")
                    return False
            else:
                self.log_test("Get Bookings API", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get Bookings API", False, "", str(e))
            return False

    async def test_websocket(self):
        """Test WebSocket /ws endpoint for real-time updates"""
        try:
            async with websockets.connect(WS_URL) as websocket:
                print("🔌 WebSocket connected, waiting for vehicle updates...")
                
                # Wait for first message (should come within 15 seconds)
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=20)
                    data = json.loads(message)
                    
                    if "type" in data and data["type"] == "vehicle_update":
                        if "data" in data and "timestamp" in data:
                            vehicle_data = data["data"]
                            if isinstance(vehicle_data, dict) and len(vehicle_data) > 0:
                                total_vehicles = sum(len(city_vehicles) for city_vehicles in vehicle_data.values())
                                self.log_test("WebSocket Real-time Updates", True, 
                                            f"Received vehicle update with {total_vehicles} vehicles at {data['timestamp']}")
                                return True
                            else:
                                self.log_test("WebSocket Real-time Updates", False, "", "Empty or invalid vehicle data")
                                return False
                        else:
                            self.log_test("WebSocket Real-time Updates", False, "", "Missing data or timestamp in message")
                            return False
                    else:
                        self.log_test("WebSocket Real-time Updates", False, "", f"Unexpected message type: {data.get('type', 'unknown')}")
                        return False
                        
                except asyncio.TimeoutError:
                    self.log_test("WebSocket Real-time Updates", False, "", "No message received within 20 seconds")
                    return False
                    
        except Exception as e:
            self.log_test("WebSocket Real-time Updates", False, "", str(e))
            return False

    def test_invalid_city(self):
        """Test API behavior with invalid city names"""
        try:
            # Test invalid city for vehicles endpoint
            response = self.session.get(f"{BASE_URL}/vehicles/invalid_city")
            if response.status_code == 200:
                data = response.json()
                if "error" in data and "vehicles" in data:
                    if data["vehicles"] == []:
                        self.log_test("Invalid City Handling", True, "Properly handles invalid city with empty vehicles list")
                        return True
                    else:
                        self.log_test("Invalid City Handling", False, "", "Should return empty vehicles list for invalid city")
                        return False
                else:
                    self.log_test("Invalid City Handling", False, "", "Missing error or vehicles field in response")
                    return False
            else:
                self.log_test("Invalid City Handling", False, "", f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Invalid City Handling", False, "", str(e))
            return False

    async def run_all_tests(self):
        """Run all enhanced backend tests"""
        print("🚀 Starting Enhanced India Public Transport Tracking Platform Backend Tests")
        print("=" * 80)
        print()
        
        # Test basic API endpoints first
        print("📡 Testing Basic API Endpoints...")
        print("-" * 40)
        
        self.test_health_check()
        self.test_get_cities()
        self.test_get_all_vehicles()
        self.test_get_vehicles_by_city()
        
        # Test Authentication System
        print("🔐 Testing Authentication System...")
        print("-" * 40)
        
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        
        # Test Enhanced Vehicle APIs
        print("🚌 Testing Enhanced Vehicle APIs...")
        print("-" * 40)
        
        self.test_enhanced_vehicle_filtering()
        
        # Test Fare Calculation System
        print("💰 Testing Fare Calculation System...")
        print("-" * 40)
        
        self.test_fare_calculation()
        
        # Test Enhanced Route Search
        print("🗺️ Testing Enhanced Route Search...")
        print("-" * 40)
        
        self.test_enhanced_route_search()
        
        # Test SOS Alert System
        print("🚨 Testing SOS Alert System...")
        print("-" * 40)
        
        self.test_sos_alert_system()
        
        # Test Enhanced Statistics
        print("📊 Testing Enhanced Statistics...")
        print("-" * 40)
        
        self.test_enhanced_statistics()
        
        # Test error handling
        print("⚠️ Testing Error Handling...")
        print("-" * 40)
        
        self.test_invalid_city()
        
        # Test WebSocket (if available)
        print("🔌 Testing WebSocket Real-time Updates...")
        print("-" * 40)
        await self.test_websocket()
        
        # Summary
        print("\n" + "=" * 80)
        print("📊 ENHANCED TEST SUMMARY")
        print("=" * 80)
        
        passed = len([r for r in self.test_results if r["success"]])
        total = len(self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total*100):.1f}%")
        
        if total - passed > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  • {result['test']}: {result['error']}")
        else:
            print("\n🎉 ALL TESTS PASSED!")
        
        print("\n" + "=" * 80)
        return passed == total

def main():
    """Main test execution"""
    tester = BackendTester()
    
    # Run tests
    success = asyncio.run(tester.run_all_tests())
    
    if success:
        print("🎉 All backend tests passed!")
        exit(0)
    else:
        print("💥 Some backend tests failed!")
        exit(1)

if __name__ == "__main__":
    main()