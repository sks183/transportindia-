#!/usr/bin/env python3
import requests
import json
import asyncio
import websockets
import uuid

BASE_URL = "https://transportmap.preview.emergentagent.com/api"
WS_URL = "wss://transportmap.preview.emergentagent.com/ws"

def test_booking_flow():
    """Test the booking flow that was failing"""
    print("Testing booking flow...")
    
    # Create a booking
    test_booking = {
        "user_id": str(uuid.uuid4()),
        "route_id": "route_delhi_1",
        "from_stop": "Connaught Place",
        "to_stop": "India Gate",
        "travel_date": "2024-01-15",
        "passenger_count": 2,
        "total_fare": 25.50
    }
    
    response = requests.post(f"{BASE_URL}/book-ticket", json=test_booking)
    print(f"Book ticket response: {response.status_code}")
    if response.status_code == 200:
        booking_data = response.json()
        user_id = booking_data["user_id"]
        print(f"Booking created for user: {user_id}")
        
        # Test getting bookings
        response = requests.get(f"{BASE_URL}/bookings/{user_id}")
        print(f"Get bookings response: {response.status_code}")
        if response.status_code == 200:
            bookings = response.json()
            print(f"Bookings retrieved: {len(bookings.get('bookings', []))}")
            return True
        else:
            print(f"Error getting bookings: {response.text}")
            return False
    else:
        print(f"Error creating booking: {response.text}")
        return False

async def test_websocket():
    """Test WebSocket connection"""
    print("Testing WebSocket...")
    try:
        async with websockets.connect(WS_URL) as websocket:
            print("WebSocket connected, waiting for message...")
            
            # Send a ping to keep connection alive
            await websocket.send("ping")
            
            # Wait for response
            message = await asyncio.wait_for(websocket.recv(), timeout=20)
            print(f"Received message: {message[:100]}...")
            
            try:
                data = json.loads(message)
                print(f"Message type: {data.get('type', 'unknown')}")
                return True
            except json.JSONDecodeError:
                print(f"Non-JSON message received: {message}")
                return False
                
    except Exception as e:
        print(f"WebSocket error: {e}")
        return False

def main():
    print("Running quick tests for failing endpoints...")
    
    # Test booking
    booking_success = test_booking_flow()
    
    # Test WebSocket
    ws_success = asyncio.run(test_websocket())
    
    print(f"\nResults:")
    print(f"Booking flow: {'✅ PASS' if booking_success else '❌ FAIL'}")
    print(f"WebSocket: {'✅ PASS' if ws_success else '❌ FAIL'}")

if __name__ == "__main__":
    main()