#!/usr/bin/env python3
"""Test the FastAPI chatbot with 'show all flights' request"""

import requests
import json

def test_chatbot_api():
    """Test the chatbot API with different queries"""
    base_url = "http://127.0.0.1:8001"
    
    # Test queries
    test_queries = [
        "show all flights",
        "list all flights", 
        "show flights summary",
        "what flights do you have?"
    ]
    
    print("Testing FastAPI Chatbot - Show All Flights")
    print("=" * 50)
    
    for query in test_queries:
        print(f"\n🔍 Testing: '{query}'")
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
                
                # Check if it's showing all flights vs summary
                if "All Flights" in response_text and "total)" in response_text:
                    print("✅ Shows ALL flights (complete list)")
                    # Show first few lines
                    lines = response_text.split('\n')
                    for line in lines[:6]:
                        print(f"   {line}")
                    if len(lines) > 6:
                        print(f"   ... (and {len(lines) - 6} more lines)")
                        
                elif "Flight Summary" in response_text:
                    print("✅ Shows summary")
                    print(f"   {response_text}")
                    
                else:
                    print("📝 Other response:")
                    print(f"   {response_text[:200]}...")
                    
            else:
                print(f"❌ Error: {response.status_code}")
                print(f"   {response.text}")
                
        except Exception as e:
            print(f"❌ Request failed: {e}")

if __name__ == "__main__":
    test_chatbot_api()
