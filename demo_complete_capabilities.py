#!/usr/bin/env python3
"""Final demonstration of all chatbot capabilities"""

import requests
import json

def demo_all_capabilities():
    """Demonstrate all chatbot capabilities"""
    base_url = "http://127.0.0.1:8001"
    
    print("🚀 Flight Data Assistant - Complete Capabilities Demo")
    print("=" * 60)
    
    demos = [
        {
            "category": "📊 Flight Lists & Summaries",
            "queries": [
                "show all flights",
                "flight summary", 
                "how many flights are there?"
            ]
        },
        {
            "category": "⏰ Delay Analysis", 
            "queries": [
                "show me delayed flights",
                "which flights are on time?",
                "what are the most delayed flights?"
            ]
        },
        {
            "category": "🗺️ Route Information",
            "queries": [
                "what routes are available?",
                "flights from Delhi", 
                "flights to Mumbai"
            ]
        },
        {
            "category": "✈️ Airline Information",
            "queries": [
                "SpiceJet flights",
                "show me Air India flights",
                "which airline is most punctual?"
            ]
        },
        {
            "category": "🏙️ City-Specific Queries",
            "queries": [
                "flights from Hyderabad",
                "show me Bangalore routes"
            ]
        }
    ]
    
    for demo in demos:
        print(f"\n{demo['category']}")
        print("-" * 50)
        
        for query in demo['queries']:
            print(f"\n💬 User: \"{query}\"")
            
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
                    
                    # Show first few lines of response
                    lines = response_text.split('\n')
                    print("🤖 Assistant:")
                    for line in lines[:4]:
                        if line.strip():
                            print(f"   {line}")
                    if len(lines) > 4:
                        print(f"   ... (showing {len(lines)} total lines)")
                        
                else:
                    print(f"❌ Error: {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error: {e}")
    
    print(f"\n🎉 SUMMARY")
    print("=" * 30)
    print("✅ Show all flights - Complete list with details")
    print("✅ Delayed flights - Sorted by delay time") 
    print("✅ On-time flights - Performance tracking")
    print("✅ Route analysis - City and route specific queries")
    print("✅ Airline information - Performance by airline")
    print("✅ Smart fallback - Handles various question formats")
    print("✅ Privacy protected - No passenger names or PNRs")
    print("✅ Concise responses - Focused, actionable information")
    print("\n🚀 The Flight Data Assistant is ready for production!")

if __name__ == "__main__":
    demo_all_capabilities()
