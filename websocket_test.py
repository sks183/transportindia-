#!/usr/bin/env python3
import asyncio
import websockets
import json

WS_URL = "wss://transportmap.preview.emergentagent.com/ws"

async def test_websocket_extended():
    """Test WebSocket with extended wait for vehicle updates"""
    try:
        async with websockets.connect(WS_URL) as websocket:
            print("🔌 WebSocket connected, waiting for vehicle updates...")
            
            message_count = 0
            vehicle_update_received = False
            
            # Wait for up to 30 seconds and check multiple messages
            while message_count < 5:  # Check up to 5 messages
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=15)
                    message_count += 1
                    
                    print(f"Message {message_count}: {message[:100]}...")
                    
                    try:
                        data = json.loads(message)
                        message_type = data.get('type', 'unknown')
                        print(f"  Type: {message_type}")
                        
                        if message_type == "vehicle_update":
                            print("  ✅ Vehicle update message received!")
                            if "data" in data and "timestamp" in data:
                                vehicle_data = data["data"]
                                if isinstance(vehicle_data, dict) and len(vehicle_data) > 0:
                                    total_vehicles = sum(len(city_vehicles) for city_vehicles in vehicle_data.values())
                                    print(f"  📊 Vehicle data contains {total_vehicles} vehicles")
                                    vehicle_update_received = True
                                    break
                                else:
                                    print("  ❌ Empty or invalid vehicle data")
                            else:
                                print("  ❌ Missing data or timestamp")
                        elif message_type == "hot":
                            print("  🔥 Hot reload message (development server)")
                        else:
                            print(f"  ❓ Unknown message type: {message_type}")
                            
                    except json.JSONDecodeError:
                        print(f"  📝 Non-JSON message: {message}")
                        
                except asyncio.TimeoutError:
                    print(f"  ⏰ Timeout waiting for message {message_count + 1}")
                    break
            
            if vehicle_update_received:
                print("\n✅ WebSocket vehicle updates are working correctly!")
                return True
            else:
                print(f"\n❌ No vehicle update messages received in {message_count} messages")
                return False
                
    except Exception as e:
        print(f"❌ WebSocket connection error: {e}")
        return False

async def main():
    print("Testing WebSocket for vehicle updates...")
    success = await test_websocket_extended()
    print(f"\nResult: {'✅ PASS' if success else '❌ FAIL'}")
    return success

if __name__ == "__main__":
    asyncio.run(main())