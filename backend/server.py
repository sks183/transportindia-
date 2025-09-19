from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import json
import asyncio
import random
import math
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Public Transport Tracking API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# Enums
class TransportType(str, Enum):
    BUS = "bus"
    METRO = "metro"

class VehicleStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"

# Models
class Vehicle(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    vehicle_number: str
    type: TransportType
    route_id: str
    current_location: Dict[str, float]  # {"lat": float, "lng": float}
    status: VehicleStatus
    capacity: int
    current_occupancy: int
    city: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Route(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    route_number: str
    route_name: str
    start_point: str
    end_point: str
    stops: List[Dict[str, Any]]
    city: str
    type: TransportType
    estimated_duration: int  # minutes
    fare: float
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Stop(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    location: Dict[str, float]  # {"lat": float, "lng": float}
    city: str
    type: TransportType
    routes: List[str]  # route IDs
    amenities: List[str]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class BookingRequest(BaseModel):
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    route_id: str
    from_stop: str
    to_stop: str
    travel_date: str
    passenger_count: int
    total_fare: float

class Booking(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    route_id: str
    from_stop: str
    to_stop: str
    travel_date: str
    passenger_count: int
    total_fare: float
    booking_status: str = "confirmed"
    payment_status: str = "paid"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Mock data for cities
CITIES = {
    "delhi": {
        "name": "Delhi",
        "center": {"lat": 28.6139, "lng": 77.2090},
        "bounds": {"north": 28.8836, "south": 28.3894, "east": 77.5470, "west": 76.8385}
    },
    "mumbai": {
        "name": "Mumbai",
        "center": {"lat": 19.0760, "lng": 72.8777},
        "bounds": {"north": 19.2966, "south": 18.8820, "east": 73.0778, "west": 72.6702}
    },
    "bangalore": {
        "name": "Bangalore",
        "center": {"lat": 12.9716, "lng": 77.5946},
        "bounds": {"north": 13.1394, "south": 12.7804, "east": 77.8137, "west": 77.3754}
    },
    "punjab": {
        "name": "Punjab (Chandigarh)",
        "center": {"lat": 30.7333, "lng": 76.7794},
        "bounds": {"north": 30.8106, "south": 30.6547, "east": 76.8683, "west": 76.6905}
    },
    "pune": {
        "name": "Pune",
        "center": {"lat": 18.5204, "lng": 73.8567},
        "bounds": {"north": 18.6361, "south": 18.4088, "east": 73.9673, "west": 73.7460}
    }
}

# Mock vehicle data
vehicles_data = {}

def generate_mock_vehicles():
    """Generate mock vehicles for each city"""
    global vehicles_data
    vehicles_data = {}
    
    for city_key, city_info in CITIES.items():
        vehicles_data[city_key] = []
        bounds = city_info["bounds"]
        
        # Generate buses
        for i in range(15):
            vehicle = {
                "id": str(uuid.uuid4()),
                "vehicle_number": f"DL-{random.randint(1000, 9999)}" if city_key == "delhi" else f"{city_key.upper()[:2]}-{random.randint(1000, 9999)}",
                "type": "bus",
                "route_id": f"route_{city_key}_{i+1}",
                "current_location": {
                    "lat": random.uniform(bounds["south"], bounds["north"]),
                    "lng": random.uniform(bounds["west"], bounds["east"])
                },
                "status": "active",
                "capacity": random.randint(40, 60),
                "current_occupancy": random.randint(5, 45),
                "city": city_key,
                "speed": random.uniform(20, 50),  # km/h
                "direction": random.uniform(0, 360),  # degrees
                "route_path": generate_route_path(bounds)
            }
            vehicles_data[city_key].append(vehicle)
        
        # Generate metro (only for major cities)
        if city_key in ["delhi", "mumbai", "bangalore"]:
            for i in range(8):
                vehicle = {
                    "id": str(uuid.uuid4()),
                    "vehicle_number": f"M-{random.randint(100, 999)}",
                    "type": "metro",
                    "route_id": f"metro_{city_key}_{i+1}",
                    "current_location": {
                        "lat": random.uniform(bounds["south"], bounds["north"]),
                        "lng": random.uniform(bounds["west"], bounds["east"])
                    },
                    "status": "active",
                    "capacity": random.randint(300, 500),
                    "current_occupancy": random.randint(50, 400),
                    "city": city_key,
                    "speed": random.uniform(40, 80),  # km/h
                    "direction": random.uniform(0, 360),  # degrees
                    "route_path": generate_route_path(bounds)
                }
                vehicles_data[city_key].append(vehicle)

def generate_route_path(bounds):
    """Generate a simple route path within city bounds"""
    path = []
    num_points = random.randint(5, 12)
    for _ in range(num_points):
        path.append({
            "lat": random.uniform(bounds["south"], bounds["north"]),
            "lng": random.uniform(bounds["west"], bounds["east"])
        })
    return path

def move_vehicle(vehicle):
    """Simulate vehicle movement along route"""
    if not vehicle.get("route_path") or len(vehicle["route_path"]) < 2:
        return
    
    current_loc = vehicle["current_location"]
    route_path = vehicle["route_path"]
    
    # Find closest point on route
    closest_index = 0
    min_distance = float('inf')
    
    for i, point in enumerate(route_path):
        distance = math.sqrt((current_loc["lat"] - point["lat"])**2 + (current_loc["lng"] - point["lng"])**2)
        if distance < min_distance:
            min_distance = distance
            closest_index = i
    
    # Move towards next point on route
    next_index = (closest_index + 1) % len(route_path)
    next_point = route_path[next_index]
    
    # Calculate movement
    speed_factor = 0.0001  # Adjust for realistic movement
    lat_diff = (next_point["lat"] - current_loc["lat"]) * speed_factor
    lng_diff = (next_point["lng"] - current_loc["lng"]) * speed_factor
    
    vehicle["current_location"]["lat"] += lat_diff
    vehicle["current_location"]["lng"] += lng_diff
    
    # Update occupancy randomly
    if random.random() < 0.1:  # 10% chance to change occupancy
        change = random.randint(-5, 8)
        new_occupancy = max(0, min(vehicle["capacity"], vehicle["current_occupancy"] + change))
        vehicle["current_occupancy"] = new_occupancy

async def broadcast_vehicle_updates():
    """Broadcast vehicle updates every 10-15 seconds"""
    while True:
        try:
            # Update vehicle positions
            for city_vehicles in vehicles_data.values():
                for vehicle in city_vehicles:
                    if vehicle["status"] == "active":
                        move_vehicle(vehicle)
            
            # Broadcast updates
            update_message = {
                "type": "vehicle_update",
                "data": vehicles_data,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await manager.broadcast(update_message)
            
            # Wait 12 seconds (within 10-15 second range)
            await asyncio.sleep(12)
        except Exception as e:
            print(f"Error in broadcast_vehicle_updates: {e}")
            await asyncio.sleep(5)

# Initialize mock data
generate_mock_vehicles()

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Public Transport Tracking API", "version": "1.0.0"}

@api_router.get("/cities")
async def get_cities():
    return {"cities": CITIES}

@api_router.get("/vehicles/{city}")
async def get_vehicles_by_city(city: str):
    if city not in vehicles_data:
        return {"error": "City not found", "vehicles": []}
    return {"vehicles": vehicles_data[city]}

@api_router.get("/vehicles")
async def get_all_vehicles():
    return {"vehicles": vehicles_data}

@api_router.get("/stats/{city}")
async def get_city_stats(city: str):
    if city not in vehicles_data:
        return {"error": "City not found"}
    
    vehicles = vehicles_data[city]
    active_buses = len([v for v in vehicles if v["type"] == "bus" and v["status"] == "active"])
    active_metros = len([v for v in vehicles if v["type"] == "metro" and v["status"] == "active"])
    total_capacity = sum(v["capacity"] for v in vehicles if v["status"] == "active")
    total_occupancy = sum(v["current_occupancy"] for v in vehicles if v["status"] == "active")
    
    return {
        "city": city,
        "active_buses": active_buses,
        "active_metros": active_metros,
        "total_vehicles": len(vehicles),
        "total_capacity": total_capacity,
        "total_occupancy": total_occupancy,
        "occupancy_percentage": round((total_occupancy / total_capacity * 100) if total_capacity > 0 else 0, 1)
    }

@api_router.post("/search-routes")
async def search_routes(request: dict):
    """Search for routes between two points"""
    start = request.get("start")
    destination = request.get("destination")
    city = request.get("city")
    
    if not all([start, destination, city]):
        return {"error": "Missing required parameters"}
    
    # Mock route search results
    mock_routes = [
        {
            "id": f"route_{city}_1",
            "route_number": "B-101",
            "type": "bus",
            "duration": random.randint(25, 45),
            "fare": round(random.uniform(10, 50), 2),
            "stops": random.randint(8, 15),
            "next_departure": "5 min",
            "frequency": "Every 10-15 min"
        },
        {
            "id": f"route_{city}_2",
            "route_number": "M-Red",
            "type": "metro",
            "duration": random.randint(15, 30),
            "fare": round(random.uniform(15, 60), 2),
            "stops": random.randint(5, 12),
            "next_departure": "3 min",
            "frequency": "Every 5-8 min"
        },
        {
            "id": f"route_{city}_3",
            "route_number": "B-205",
            "type": "bus",
            "duration": random.randint(30, 50),
            "fare": round(random.uniform(8, 35), 2),
            "stops": random.randint(10, 20),
            "next_departure": "12 min",
            "frequency": "Every 15-20 min"
        }
    ]
    
    return {
        "routes": mock_routes,
        "from": start,
        "to": destination,
        "city": city
    }

@api_router.post("/book-ticket", response_model=Booking)
async def book_ticket(booking: BookingRequest):
    """Book a ticket (mock implementation)"""
    new_booking = Booking(**booking.dict())
    
    # Store in database
    booking_dict = new_booking.dict()
    booking_dict["created_at"] = booking_dict["created_at"].isoformat()
    await db.bookings.insert_one(booking_dict)
    
    return new_booking

@api_router.get("/bookings/{user_id}")
async def get_user_bookings(user_id: str):
    """Get user's booking history"""
    bookings = await db.bookings.find({"user_id": user_id}).to_list(100)
    # Convert ObjectId to string for JSON serialization
    for booking in bookings:
        if "_id" in booking:
            booking["_id"] = str(booking["_id"])
    return {"bookings": bookings}

# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    """Start background tasks"""
    asyncio.create_task(broadcast_vehicle_updates())

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()