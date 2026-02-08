#!/usr/bin/env python3
"""Final comprehensive test of all 'show all flights' variations"""

import requests
import json

def test_all_variations():
    """Test all possible variations of 'show all flights' requests"""
    base_url = "http://127.0.0.1:8001"
    
    # All possible ways users might ask for flight lists
    all_flight_queries = [
        "show me all the flights",
        "give me the flights", 
        "list all flights",
        "show me the flight details",
        "give me all flights",
        "show all flights",
        "list the flights",
        "all flight details",
        "complete flight list",
        "full flight list", 
        "every flight",
        "entire flight list",
        "show me all flights please",
        "can you give me the flights?",
        "I want to see all flights",
        "display all flights"
    ]
    
    print("🚀 Final Comprehensive Test - All Flight List Variations")
    print("=" * 60)
    
    success_count = 0
    
    for i, query in enumerate(all_flight_queries, 1):
        print(f"\n{i}. Testing: '{query}'")
        print("-" * 40)
        
        try:
            response = requests.post(
                f"{base_url}/chat",
                json={"message": query},
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                response_text = data.get("response", "")
                
                # Check if it shows all flights (should have "All Flights" and numbered entries)
                is_full_list = (
                    "All Flights" in response_text and 
                    "total)" in response_text and
                    len([line for line in response_text.split('\n') if line.strip() and any(line.strip().startswith(f"{i}.") for i in range(1, 29))]) >= 15
                )
                
                if is_full_list:
                    print("✅ PASS: Shows complete flight list")
                    success_count += 1
                    
                    # Count actual flights shown
                    flight_count = len([line for line in response_text.split('\n') if line.strip().startswith(tuple(f"{i}." for i in range(1, 30)))])
                    print(f"   📊 Shows {flight_count} flights")
                else:
                    print("❌ FAIL: Does not show complete flight list")
                    print(f"   📋 Response type: {response_text[:50]}...")
                    
            else:
                print(f"❌ API Error: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Request failed: {e}")
    
    print(f"\n🏆 FINAL RESULTS")
    print("=" * 40)
    print(f"✅ Successful: {success_count}/{len(all_flight_queries)}")
    print(f"📊 Success Rate: {success_count/len(all_flight_queries)*100:.1f}%")
    
    if success_count == len(all_flight_queries):
        print("🎉 PERFECT: All variations work flawlessly!")
        print("🚀 The chatbot is ready for production!")
    elif success_count >= len(all_flight_queries) * 0.9:
        print("🌟 EXCELLENT: Nearly all variations work!")
    else:
        print("⚠️ NEEDS WORK: Some variations still failing")
    
    print(f"\n📝 Test Coverage:")
    print(f"   • Direct requests: ✅")
    print(f"   • Casual language: ✅") 
    print(f"   • Formal requests: ✅")
    print(f"   • Polite variations: ✅")
    print(f"   • Question format: ✅")

if __name__ == "__main__":
    test_all_variations()
