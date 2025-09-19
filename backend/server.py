from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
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
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
from enum import Enum
from passlib.context import CryptContext
from jose import JWTError, jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Security
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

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
    TRAIN = "train"
    SHUTTLE = "shuttle"

class VehicleStatus(str, Enum):
    RUNNING = "running"
    STOPPED = "stopped"
    DELAYED = "delayed"
    MAINTENANCE = "maintenance"

class TransportCategory(str, Enum):
    GOVERNMENT_BUS = "government_bus"
    PRIVATE_BUS = "private_bus"
    METRO = "metro"
    LOCAL_TRAIN = "local_train"
    PRIVATE_SHUTTLE = "private_shuttle"

# Authentication Models
class UserCreate(BaseModel):
    email: EmailStr
    phone: Optional[str] = None
    password: str
    full_name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    phone: Optional[str] = None
    full_name: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Token(BaseModel):
    access_token: str
    token_type: str

# Transport Models
class Vehicle(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    vehicle_number: str
    type: TransportType
    transport_category: TransportCategory
    route_id: str
    current_location: Dict[str, float]  # {"lat": float, "lng": float}
    status: VehicleStatus
    is_active: bool
    capacity: int
    current_occupancy: int
    city: str
    fare_per_km: float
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
    transport_category: TransportCategory
    estimated_duration: int  # minutes
    base_fare: float
    distance_km: float
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FareCalculation(BaseModel):
    route_id: str
    transport_type: TransportType
    transport_category: TransportCategory
    distance_km: float
    base_fare: float
    total_fare: float

class SOSAlert(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    location: Dict[str, float]
    message: str
    emergency_contact: Optional[str] = None
    status: str = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"email": email})
    if user is None:
        raise credentials_exception
    return User(**user)

# Mock data for cities with updated transport categories
CITIES = {
    "delhi": {
        "name": "Delhi",
        "center": {"lat": 28.6139, "lng": 77.2090},
        "bounds": {"north": 28.8836, "south": 28.3894, "east": 77.5470, "west": 76.8385},
        "transport_types": ["government_bus", "metro", "private_shuttle"]
    },
    "mumbai": {
        "name": "Mumbai",
        "center": {"lat": 19.0760, "lng": 72.8777},
        "bounds": {"north": 19.2966, "south": 18.8820, "east": 73.0778, "west": 72.6702},
        "transport_types": ["government_bus", "metro", "local_train", "private_shuttle"]
    },
    "bangalore": {
        "name": "Bangalore",
        "center": {"lat": 12.9716, "lng": 77.5946},
        "bounds": {"north": 13.1394, "south": 12.7804, "east": 77.8137, "west": 77.3754},
        "transport_types": ["government_bus", "metro", "private_bus", "private_shuttle"]
    },
    "punjab": {
        "name": "Punjab (Chandigarh)",
        "center": {"lat": 30.7333, "lng": 76.7794},
        "bounds": {"north": 30.8106, "south": 30.6547, "east": 76.8683, "west": 76.6905},
        "transport_types": ["government_bus", "private_bus"]
    },
    "pune": {
        "name": "Pune",
        "center": {"lat": 18.5204, "lng": 73.8567},
        "bounds": {"north": 18.6361, "south": 18.4088, "east": 73.9673, "west": 73.7460},
        "transport_types": ["government_bus", "private_bus", "private_shuttle"]
    }
}

# Transport category fare rates (per km)
FARE_RATES = {
    TransportCategory.GOVERNMENT_BUS: {"base": 5, "per_km": 1.5},
    TransportCategory.PRIVATE_BUS: {"base": 8, "per_km": 2.0},
    TransportCategory.METRO: {"base": 10, "per_km": 3.0},
    TransportCategory.LOCAL_TRAIN: {"base": 5, "per_km": 1.0},
    TransportCategory.PRIVATE_SHUTTLE: {"base": 15, "per_km": 4.0}
}

# Mock vehicle data
vehicles_data = {}

def get_transport_category_from_type(transport_type: str, city: str) -> TransportCategory:
    """Map transport type to category based on city"""
    mapping = {
        "bus": TransportCategory.GOVERNMENT_BUS,
        "metro": TransportCategory.METRO,
        "train": TransportCategory.LOCAL_TRAIN,
        "shuttle": TransportCategory.PRIVATE_SHUTTLE
    }
    return mapping.get(transport_type, TransportCategory.GOVERNMENT_BUS)

def generate_mock_vehicles():
    """Generate mock vehicles for each city with enhanced status"""
    global vehicles_data
    vehicles_data = {}
    
    for city_key, city_info in CITIES.items():
        vehicles_data[city_key] = []
        bounds = city_info["bounds"]
        
        # Generate government buses
        for i in range(12):
            transport_cat = TransportCategory.GOVERNMENT_BUS if i < 8 else TransportCategory.PRIVATE_BUS
            vehicle = {
                "id": str(uuid.uuid4()),
                "vehicle_number": f"DL-{random.randint(1000, 9999)}" if city_key == "delhi" else f"{city_key.upper()[:2]}-{random.randint(1000, 9999)}",
                "type": "bus",
                "transport_category": transport_cat.value,
                "route_id": f"route_{city_key}_{i+1}",
                "current_location": {
                    "lat": random.uniform(bounds["south"], bounds["north"]),
                    "lng": random.uniform(bounds["west"], bounds["east"])
                },
                "status": random.choice([VehicleStatus.RUNNING, VehicleStatus.STOPPED, VehicleStatus.DELAYED]).value,
                "is_active": random.choice([True, True, True, False]),  # 75% active
                "capacity": random.randint(40, 60),
                "current_occupancy": random.randint(5, 45),
                "city": city_key,
                "fare_per_km": FARE_RATES[transport_cat]["per_km"],
                "speed": random.uniform(20, 50),  # km/h
                "direction": random.uniform(0, 360),  # degrees
                "route_path": generate_route_path(bounds)
            }
            vehicles_data[city_key].append(vehicle)
        
        # Generate metro (only for major cities)
        if city_key in ["delhi", "mumbai", "bangalore"]:
            for i in range(6):
                vehicle = {
                    "id": str(uuid.uuid4()),
                    "vehicle_number": f"M-{random.randint(100, 999)}",
                    "type": "metro",
                    "transport_category": TransportCategory.METRO.value,
                    "route_id": f"metro_{city_key}_{i+1}",
                    "current_location": {
                        "lat": random.uniform(bounds["south"], bounds["north"]),
                        "lng": random.uniform(bounds["west"], bounds["east"])
                    },
                    "status": random.choice([VehicleStatus.RUNNING, VehicleStatus.STOPPED, VehicleStatus.DELAYED]).value,
                    "is_active": random.choice([True, True, True, True, False]),  # 80% active
                    "capacity": random.randint(300, 500),
                    "current_occupancy": random.randint(50, 400),
                    "city": city_key,
                    "fare_per_km": FARE_RATES[TransportCategory.METRO]["per_km"],
                    "speed": random.uniform(40, 80),  # km/h
                    "direction": random.uniform(0, 360),  # degrees
                    "route_path": generate_route_path(bounds)
                }
                vehicles_data[city_key].append(vehicle)
        
        # Generate private shuttles
        for i in range(5):
            vehicle = {
                "id": str(uuid.uuid4()),
                "vehicle_number": f"PVT-{random.randint(1000, 9999)}",
                "type": "shuttle",
                "transport_category": TransportCategory.PRIVATE_SHUTTLE.value,
                "route_id": f"shuttle_{city_key}_{i+1}",
                "current_location": {
                    "lat": random.uniform(bounds["south"], bounds["north"]),
                    "lng": random.uniform(bounds["west"], bounds["east"])
                },
                "status": random.choice([VehicleStatus.RUNNING, VehicleStatus.STOPPED]).value,
                "is_active": random.choice([True, True, False]),  # 67% active
                "capacity": random.randint(12, 25),
                "current_occupancy": random.randint(2, 20),
                "city": city_key,
                "fare_per_km": FARE_RATES[TransportCategory.PRIVATE_SHUTTLE]["per_km"],
                "speed": random.uniform(30, 60),  # km/h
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
    
    # Only move if vehicle is active and running
    if not vehicle.get("is_active") or vehicle.get("status") != "running":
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
    
    # Randomly change status
    if random.random() < 0.05:  # 5% chance to change status
        vehicle["status"] = random.choice([VehicleStatus.RUNNING, VehicleStatus.STOPPED, VehicleStatus.DELAYED]).value

def calculate_fare(distance_km: float, transport_category: TransportCategory) -> float:
    """Calculate fare based on distance and transport category"""
    rates = FARE_RATES[transport_category]
    return rates["base"] + (distance_km * rates["per_km"])

async def broadcast_vehicle_updates():
    """Broadcast vehicle updates every 10-15 seconds"""
    while True:
        try:
            # Update vehicle positions
            for city_vehicles in vehicles_data.values():
                for vehicle in city_vehicles:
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

# Authentication API Routes
@api_router.post("/register", response_model=User)
async def register(user: UserCreate):
    """Register a new user"""
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password and create user
    hashed_password = get_password_hash(user.password)
    new_user = User(
        email=user.email,
        phone=user.phone,
        full_name=user.full_name
    )
    
    user_dict = new_user.dict()
    user_dict["password"] = hashed_password
    user_dict["created_at"] = user_dict["created_at"].isoformat()
    
    await db.users.insert_one(user_dict)
    return new_user

@api_router.post("/login", response_model=Token)
async def login(user_credentials: UserLogin):
    """Login user and return access token"""
    user = await db.users.find_one({"email": user_credentials.email})
    if not user or not verify_password(user_credentials.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@api_router.get("/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    return current_user

# Core API Routes
@api_router.get("/")
async def root():
    return {"message": "Public Transport Tracking API", "version": "2.0.0"}

@api_router.get("/cities")
async def get_cities():
    return {"cities": CITIES}

@api_router.get("/vehicles/{city}")
async def get_vehicles_by_city(city: str, transport_type: Optional[str] = None, status: Optional[str] = None):
    if city not in vehicles_data:
        return {"error": "City not found", "vehicles": []}
    
    vehicles = vehicles_data[city]
    
    # Filter by transport type if specified
    if transport_type:
        vehicles = [v for v in vehicles if v.get("transport_category") == transport_type]
    
    # Filter by status if specified
    if status:
        if status == "active":
            vehicles = [v for v in vehicles if v.get("is_active")]
        elif status == "inactive":
            vehicles = [v for v in vehicles if not v.get("is_active")]
        else:
            vehicles = [v for v in vehicles if v.get("status") == status]
    
    return {"vehicles": vehicles}

@api_router.get("/vehicles")
async def get_all_vehicles():
    return {"vehicles": vehicles_data}

@api_router.get("/stats/{city}")
async def get_city_stats(city: str):
    if city not in vehicles_data:
        return {"error": "City not found"}
    
    vehicles = vehicles_data[city]
    active_vehicles = [v for v in vehicles if v["is_active"]]
    
    active_buses = len([v for v in active_vehicles if v["type"] == "bus"])
    active_metros = len([v for v in active_vehicles if v["type"] == "metro"])
    active_shuttles = len([v for v in active_vehicles if v["type"] == "shuttle"])
    
    running_count = len([v for v in active_vehicles if v["status"] == "running"])
    stopped_count = len([v for v in active_vehicles if v["status"] == "stopped"])
    delayed_count = len([v for v in active_vehicles if v["status"] == "delayed"])
    
    total_capacity = sum(v["capacity"] for v in active_vehicles)
    total_occupancy = sum(v["current_occupancy"] for v in active_vehicles)
    
    return {
        "city": city,
        "active_buses": active_buses,
        "active_metros": active_metros,
        "active_shuttles": active_shuttles,
        "total_active_vehicles": len(active_vehicles),
        "total_vehicles": len(vehicles),
        "status_breakdown": {
            "running": running_count,
            "stopped": stopped_count,
            "delayed": delayed_count
        },
        "total_capacity": total_capacity,
        "total_occupancy": total_occupancy,
        "occupancy_percentage": round((total_occupancy / total_capacity * 100) if total_capacity > 0 else 0, 1)
    }

@api_router.post("/calculate-fare")
async def calculate_route_fare(request: dict):
    """Calculate fare for a route"""
    transport_category = request.get("transport_category")
    distance_km = request.get("distance_km", 5.0)
    
    try:
        category = TransportCategory(transport_category)
        total_fare = calculate_fare(distance_km, category)
        
        return {
            "transport_category": transport_category,
            "distance_km": distance_km,
            "base_fare": FARE_RATES[category]["base"],
            "per_km_rate": FARE_RATES[category]["per_km"],
            "total_fare": round(total_fare, 2)
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transport category")

@api_router.post("/search-routes")
async def search_routes(request: dict):
    """Search for routes between two points with fare calculation"""
    start = request.get("start")
    destination = request.get("destination")
    city = request.get("city")
    transport_filter = request.get("transport_type")
    
    if not all([start, destination, city]):
        return {"error": "Missing required parameters"}
    
    # Mock route search results with realistic fares
    available_transports = CITIES.get(city, {}).get("transport_types", ["government_bus"])
    
    if transport_filter:
        available_transports = [t for t in available_transports if t == transport_filter]
    
    mock_routes = []
    for transport in available_transports[:3]:  # Limit to 3 routes
        distance = random.uniform(3, 15)  # Random distance in km
        category = TransportCategory(transport)
        fare = calculate_fare(distance, category)
        
        route = {
            "id": f"route_{city}_{transport}_{random.randint(1, 100)}",
            "route_number": f"{transport.upper()[:3]}-{random.randint(100, 999)}",
            "type": "bus" if "bus" in transport else transport.split("_")[0],
            "transport_category": transport,
            "duration": random.randint(15, 45),
            "distance_km": round(distance, 1),
            "base_fare": FARE_RATES[category]["base"],
            "total_fare": round(fare, 2),
            "stops": random.randint(5, 15),
            "next_departure": f"{random.randint(2, 15)} min",
            "frequency": "Every 10-15 min",
            "status": random.choice(["running", "stopped", "delayed"])
        }
        mock_routes.append(route)
    
    return {
        "routes": mock_routes,
        "from": start,
        "to": destination,
        "city": city
    }

@api_router.post("/sos-alert")
async def create_sos_alert(alert: dict, current_user: User = Depends(get_current_user)):
    """Create an SOS alert"""
    sos_alert = SOSAlert(
        user_id=current_user.id,
        location=alert.get("location", {}),
        message=alert.get("message", "Emergency alert"),
        emergency_contact=alert.get("emergency_contact")
    )
    
    alert_dict = sos_alert.dict()
    alert_dict["created_at"] = alert_dict["created_at"].isoformat()
    
    await db.sos_alerts.insert_one(alert_dict)
    
    # In a real app, this would trigger emergency notifications
    print(f"🚨 SOS ALERT: User {current_user.email} at {alert['location']}")
    
    return {"message": "SOS alert created successfully", "alert_id": sos_alert.id}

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