#!/usr/bin/env python3
"""
Demo script showing the dynamic chatbot capabilities
"""

import requests
import json

def test_chatbot(message, port=8011):
    """Test the chatbot with a message"""
    url = f"http://localhost:{port}/chat"
    payload = {"message": message}
    
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            return response.json()["response"]
        else:
            return f"Error: {response.status_code}"
    except Exception as e:
        return f"Connection error: {e}"

def main():
    print("🛩️ Flight Data Assistant - Streamlined & Concise")
    print("=" * 50)
    print("Now showing only essential information, no unnecessary details!")
    print()
    
    # Test concise responses
    test_queries = [
        "Show me all flights",
        "Which flights are delayed?", 
        "What's the busiest route?",
        "Compare airline performance",
        "Show me terminal usage",
        "What's the average delay?",
        "Flight summary"
    ]
    
    print("Testing concise, essential responses:")
    print("-" * 50)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Query: {query}")
        response = test_chatbot(query)
        print(f"   Response: {response}")
        print()

if __name__ == "__main__":
    main()
