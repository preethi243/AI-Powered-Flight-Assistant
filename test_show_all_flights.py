#!/usr/bin/env python3
"""Test script to verify 'show all flights' functionality"""

import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import load_passenger_data_from_excel, analyze_flight_data_for_query

def test_show_all_flights():
    """Test the 'show all flights' functionality"""
    print("Testing 'show all flights' functionality...")
    print("=" * 50)
    
    # Load data first
    data = load_passenger_data_from_excel()
    if not data:
        print("❌ No flight data loaded!")
        return
    
    print(f"✅ Loaded {len(data)} flight records")
    print()
    
    # Test different variations of "show all flights"
    test_queries = [
        "show all flights",
        "list all flights",
        "all flights",
        "show all the flights",
        "can you show me all flights?",
        "I want to see all flights"
    ]
    
    for query in test_queries:
        print(f"🔍 Testing query: '{query}'")
        print("-" * 30)
        
        response = analyze_flight_data_for_query(query)
        
        # Check if response contains "All Flights" (indicating full list)
        if "All Flights" in response and "total)" in response:
            print("✅ PASS: Shows full flight list")
            # Show first few lines of response
            lines = response.split('\n')
            for line in lines[:8]:  # Show first 8 lines
                print(f"   {line}")
            if len(lines) > 8:
                print(f"   ... (and {len(lines) - 8} more lines)")
        else:
            print("❌ FAIL: Does not show full flight list")
            print(f"   Response: {response[:100]}...")
        
        print()
    
    # Test a query that should NOT show all flights (should show summary)
    print("🔍 Testing summary query: 'show flights'")
    print("-" * 30)
    response = analyze_flight_data_for_query("show flights")
    
    if "Flight Summary" in response and "All Flights" not in response:
        print("✅ PASS: Shows summary, not full list")
        print(f"   Response: {response}")
    else:
        print("❌ FAIL: Should show summary, not full list")
        print(f"   Response: {response}")

if __name__ == "__main__":
    test_show_all_flights()
