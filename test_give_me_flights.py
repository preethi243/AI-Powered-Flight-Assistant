#!/usr/bin/env python3
"""Quick test to verify 'give me the flights' functionality"""

import requests
import json

def test_give_me_flights():
    """Test specifically 'give me the flights' query"""
    base_url = "http://127.0.0.1:8001"
    
    test_query = "give me the flights"
    
    print("🧪 Testing 'give me the flights' functionality")
    print("=" * 50)
    print(f"Query: '{test_query}'")
    print("-" * 30)
    
    try:
        response = requests.post(
            f"{base_url}/chat",
            json={"message": test_query},
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            
            # Check if it shows all flights
            if "All Flights" in response_text and "total)" in response_text:
                # Count numbered flight entries
                flight_count = len([line for line in response_text.split('\n') 
                                  if line.strip() and any(line.strip().startswith(f"{i}.") 
                                  for i in range(1, 30))])
                
                print("✅ SUCCESS: Shows complete flight list")
                print(f"📊 Number of flights displayed: {flight_count}")
                print(f"📄 Total response lines: {len(response_text.split('\n'))}")
                
                # Show first few lines
                print("\n📋 Response preview:")
                lines = response_text.split('\n')
                for i, line in enumerate(lines[:8]):
                    if line.strip():
                        print(f"   {line}")
                if len(lines) > 8:
                    print(f"   ... (and {len(lines) - 8} more lines)")
                    
                return True
            else:
                print("❌ FAIL: Does not show complete flight list")
                print(f"Response: {response_text[:200]}...")
                return False
                
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Request failed: {e}")
        return False

if __name__ == "__main__":
    success = test_give_me_flights()
    if success:
        print("\n🎉 'give me the flights' is working correctly!")
    else:
        print("\n⚠️ 'give me the flights' needs attention")
