from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import openai
import os
from dotenv import load_dotenv
import json
import requests
from datetime import datetime
import pandas as pd
from pathlib import Path

# Load environment variables
load_dotenv()

# Function to load flight data from Excel
def load_flight_data_from_excel():
    """Load flight data from Excel file - supports both old and new formats"""
    excel_file = "flight_data.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"Warning: {excel_file} not found. Using default data.")
        return None
    
    try:
        # Read the Excel file
        df = pd.read_excel(excel_file)
        
        # Check if it's the new passenger data format
        passenger_columns = ['PAX Name', 'PNR', 'Origin', 'Destination', 'Flight Date', 'Airline']
        if all(col in df.columns for col in passenger_columns):
            print("Loading passenger data format...")
            # Convert passenger data to flight-like structure for queries
            flights = []
            for _, row in df.iterrows():
                flight = {
                    "passenger_name": str(row['PAX Name']) if pd.notna(row['PAX Name']) else "",
                    "pnr": str(row['PNR']) if pd.notna(row['PNR']) else "",
                    "origin": str(row['Origin']) if pd.notna(row['Origin']) else "",
                    "destination": str(row['Destination']) if pd.notna(row['Destination']) else "",
                    "flight_date": str(row['Flight Date']) if pd.notna(row['Flight Date']) else "",
                    "airline": str(row['Airline']) if pd.notna(row['Airline']) else "",
                    "terminal": str(row['Terminal']) if pd.notna(row['Terminal']) else "",
                    "terminal_entry_time": str(row['Terminal Entry Time']) if pd.notna(row['Terminal Entry Time']) else "",
                    "checkin_time": str(row['Check-in Time']) if pd.notna(row['Check-in Time']) else "",
                    "boarding_time": str(row['Boarding Entry Time']) if pd.notna(row['Boarding Entry Time']) else "",
                    "sibt": str(row['SIBT']) if pd.notna(row['SIBT']) else "",
                    "aibt": str(row['AIBT']) if pd.notna(row['AIBT']) else "",
                    "sobt": str(row['SOBT']) if pd.notna(row['SOBT']) else "",
                    "aobt": str(row['AOBT']) if pd.notna(row['AOBT']) else "",
                    "data_type": "passenger"
                }
                flights.append(flight)
            return flights
            
        # Check if it's the old flight data format
        elif 'Flight Number' in df.columns:
            print("Loading flight data format...")
            # Convert DataFrame to list of dictionaries with the expected structure
            flights = []
            for _, row in df.iterrows():
                flight = {
                    "flight_number": str(row['Flight Number']),
                    "airline": str(row['Airline']),
                    "departure": str(row['Departure']),
                    "destination": str(row['Destination']),
                    "departure_time": str(row['Departure Time']),
                    "arrival_time": str(row['Arrival Time']),
                    "duration": str(row['Duration']),
                    "price": str(row['Price']),
                    "status": str(row['Status']),
                    "data_type": "flight",
                    "on_time_performance": {
                        "percentage": float(row['On-Time %']),
                        "avg_delay_minutes": float(row['Avg Delay']),
                        "last_30_days": float(row['Last 30 Days %']),
                        "cancellation_rate": float(row['Cancellation %']),
                        "punctuality_rating": str(row['Rating'])
                    }
                }
                flights.append(flight)
            return flights
        else:
            print(f"Warning: Unrecognized Excel format in {excel_file}")
            return None
            
    except Exception as e:
        print(f"Error loading Excel file: {e}")
        return None

# Load flight data from Excel or use default data
SAMPLE_FLIGHTS = load_flight_data_from_excel()

# Fallback data if Excel loading fails
if SAMPLE_FLIGHTS is None:
    SAMPLE_FLIGHTS = []  # Use empty list for demo mode

app = FastAPI(title="Flight Information Chatbot", version="1.0.0", description="Specialized flight information assistant for aviation and travel queries")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# OpenAI configuration
openai.api_key = os.getenv("OPENAI_API_KEY")

class ChatRequest(BaseModel):
    message: str

class FlightQuery(BaseModel):
    departure: str
    destination: str
    date: str

# Sample flight data with on-time performance metrics
SAMPLE_FLIGHTS = [
    {
        "flight_number": "AA101",
        "airline": "American Airlines",
        "departure": "JFK",
        "destination": "LAX",
        "departure_time": "08:00",
        "arrival_time": "11:30",
        "duration": "5h 30m",
        "price": "$299",
        "status": "On Time",
        "on_time_performance": {
            "percentage": 85.2,
            "avg_delay_minutes": 12.3,
            "last_30_days": 87.1,
            "cancellation_rate": 1.2,
            "punctuality_rating": "Good"
        },
        "historical_delays": [
            {"date": "2025-09-23", "delay_minutes": 0},
            {"date": "2025-09-22", "delay_minutes": 15},
            {"date": "2025-09-21", "delay_minutes": 0},
            {"date": "2025-09-20", "delay_minutes": 25}
        ]
    },
    {
        "flight_number": "DL205",
        "airline": "Delta Airlines",
        "departure": "LAX",
        "destination": "JFK",
        "departure_time": "14:15",
        "arrival_time": "22:45",
        "duration": "5h 30m",
        "price": "$349",
        "status": "On Time",
        "on_time_performance": {
            "percentage": 91.7,
            "avg_delay_minutes": 8.9,
            "last_30_days": 93.2,
            "cancellation_rate": 0.8,
            "punctuality_rating": "Excellent"
        },
        "historical_delays": [
            {"date": "2025-09-23", "delay_minutes": 0},
            {"date": "2025-09-22", "delay_minutes": 0},
            {"date": "2025-09-21", "delay_minutes": 12},
            {"date": "2025-09-20", "delay_minutes": 0}
        ]
    },
    {
        "flight_number": "UA789",
        "airline": "United Airlines",
        "departure": "ORD",
        "destination": "SFO",
        "departure_time": "10:30",
        "arrival_time": "13:15",
        "duration": "4h 45m",
        "price": "$275",
        "status": "Delayed 30 min",
        "on_time_performance": {
            "percentage": 78.4,
            "avg_delay_minutes": 18.7,
            "last_30_days": 75.9,
            "cancellation_rate": 2.1,
            "punctuality_rating": "Fair"
        },
        "historical_delays": [
            {"date": "2025-09-23", "delay_minutes": 30},
            {"date": "2025-09-22", "delay_minutes": 45},
            {"date": "2025-09-21", "delay_minutes": 0},
            {"date": "2025-09-20", "delay_minutes": 22}
        ]
    },
    {
        "flight_number": "SW456",
        "airline": "Southwest Airlines",
        "departure": "DEN",
        "destination": "PHX",
        "departure_time": "16:20",
        "arrival_time": "17:45",
        "duration": "1h 25m",
        "price": "$159",
        "status": "On Time",
        "on_time_performance": {
            "percentage": 88.9,
            "avg_delay_minutes": 9.4,
            "last_30_days": 90.1,
            "cancellation_rate": 1.5,
            "punctuality_rating": "Very Good"
        },
        "historical_delays": [
            {"date": "2025-09-23", "delay_minutes": 0},
            {"date": "2025-09-22", "delay_minutes": 5},
            {"date": "2025-09-21", "delay_minutes": 0},
            {"date": "2025-09-20", "delay_minutes": 18}
        ]
    },
    {
        "flight_number": "BA412",
        "airline": "British Airways",
        "departure": "BOS",
        "destination": "MIA",
        "departure_time": "19:45",
        "arrival_time": "23:15",
        "duration": "3h 30m",
        "price": "$385",
        "status": "On Time",
        "on_time_performance": {
            "percentage": 94.3,
            "avg_delay_minutes": 6.2,
            "last_30_days": 95.8,
            "cancellation_rate": 0.4,
            "punctuality_rating": "Excellent"
        },
        "historical_delays": [
            {"date": "2025-09-23", "delay_minutes": 0},
            {"date": "2025-09-22", "delay_minutes": 0},
            {"date": "2025-09-21", "delay_minutes": 8},
            {"date": "2025-09-20", "delay_minutes": 0}
        ]
    }
]

# Airline on-time performance statistics
AIRLINE_PERFORMANCE = {
    "American Airlines": {
        "overall_on_time": 84.7,
        "avg_delay": 13.2,
        "cancellation_rate": 1.4,
        "customer_rating": 4.1
    },
    "Delta Airlines": {
        "overall_on_time": 89.3,
        "avg_delay": 10.1,
        "cancellation_rate": 0.9,
        "customer_rating": 4.4
    },
    "United Airlines": {
        "overall_on_time": 79.8,
        "avg_delay": 16.8,
        "cancellation_rate": 2.0,
        "customer_rating": 3.9
    },
    "Southwest Airlines": {
        "overall_on_time": 86.2,
        "avg_delay": 11.5,
        "cancellation_rate": 1.6,
        "customer_rating": 4.2
    },
    "British Airways": {
        "overall_on_time": 91.7,
        "avg_delay": 8.4,
        "cancellation_rate": 0.7,
        "customer_rating": 4.3
    }
}

AIRPORT_CODES = {
    "JFK": "John F. Kennedy International Airport, New York",
    "LAX": "Los Angeles International Airport, California",
    "ORD": "O'Hare International Airport, Chicago",
    "SFO": "San Francisco International Airport, California",
    "DEN": "Denver International Airport, Colorado",
    "PHX": "Phoenix Sky Harbor International Airport, Arizona",
    "MIA": "Miami International Airport, Florida",
    "ATL": "Hartsfield-Jackson Atlanta International Airport, Georgia",
    "BOS": "Logan International Airport, Boston",
    "SEA": "Seattle-Tacoma International Airport, Washington"
}

def get_flight_info(query: str) -> str:
    """Extract flight information based on user query - supports both flight and passenger data"""
    if not SAMPLE_FLIGHTS:
        return None
    
    query_lower = query.lower()
    
    # Determine data type
    data_type = SAMPLE_FLIGHTS[0].get("data_type", "unknown") if SAMPLE_FLIGHTS else "unknown"
    
    if data_type == "passenger":
        return handle_passenger_queries(query, query_lower)
    elif data_type == "flight":
        return handle_flight_queries(query, query_lower)
    else:
        return "No flight data available. Please check your Excel file format."

def handle_passenger_queries(query: str, query_lower: str) -> str:
    """Handle queries specific to passenger data"""
    relevant_records = []
    
    # PNR lookup queries
    if any(keyword in query_lower for keyword in ['pnr', 'booking', 'reservation']):
        for record in SAMPLE_FLIGHTS:
            if (any(term in query_lower for term in [record.get('pnr', '').lower()]) or 
                'pnr' in query_lower):
                relevant_records.append(record)
    
    # Passenger name queries
    elif any(keyword in query_lower for keyword in ['passenger', 'name', 'traveler']):
        for record in SAMPLE_FLIGHTS:
            passenger_name = record.get('passenger_name', '').lower()
            if (passenger_name and any(name_part in query_lower for name_part in passenger_name.split()) or
                'passenger' in query_lower or 'name' in query_lower):
                relevant_records.append(record)
    
    # Route-based queries (origin/destination)
    elif any(keyword in query_lower for keyword in ['from', 'to', 'route', 'travel']):
        for record in SAMPLE_FLIGHTS:
            origin = record.get('origin', '').lower()
            destination = record.get('destination', '').lower()
            if origin in query_lower or destination in query_lower:
                relevant_records.append(record)
    
    # Terminal and check-in queries
    elif any(keyword in query_lower for keyword in ['terminal', 'check-in', 'checkin', 'boarding', 'gate']):
        for record in SAMPLE_FLIGHTS:
            if (record.get('terminal') or record.get('checkin_time') or 
                record.get('boarding_time') or record.get('terminal_entry_time')):
                relevant_records.append(record)
    
    # Airline queries
    elif any(keyword in query_lower for keyword in ['airline', 'carrier']):
        for record in SAMPLE_FLIGHTS:
            airline = record.get('airline', '').lower()
            if airline and airline in query_lower:
                relevant_records.append(record)
    
    # Time-based queries
    elif any(keyword in query_lower for keyword in ['time', 'schedule', 'departure', 'arrival']):
        for record in SAMPLE_FLIGHTS:
            if (record.get('sibt') or record.get('sobt') or 
                record.get('aibt') or record.get('aobt')):
                relevant_records.append(record)
    
    # Date queries
    elif any(keyword in query_lower for keyword in ['date', 'when', 'day']):
        for record in SAMPLE_FLIGHTS:
            if record.get('flight_date'):
                relevant_records.append(record)
    
    # If no specific matches, return all records for general queries
    else:
        relevant_records = SAMPLE_FLIGHTS[:5]  # Limit to first 5 for readability
    
    if relevant_records:
        response = "✈️ **Passenger Information**\n\n"
        for i, record in enumerate(relevant_records[:3], 1):  # Limit to 3 records
            response += f"**Record {i}:**\n"
            response += f"👤 **Passenger**: {record.get('passenger_name', 'N/A')}\n"
            response += f"🎫 **PNR**: {record.get('pnr', 'N/A')}\n"
            response += f"📍 **Route**: {record.get('origin', 'N/A')} → {record.get('destination', 'N/A')}\n"
            response += f"📅 **Date**: {record.get('flight_date', 'N/A')}\n"
            response += f"✈️ **Airline**: {record.get('airline', 'N/A')}\n"
            response += f"🏢 **Terminal**: {record.get('terminal', 'N/A')}\n"
            
            if record.get('terminal_entry_time'):
                response += f"🚪 **Terminal Entry**: {record.get('terminal_entry_time')}\n"
            if record.get('checkin_time'):
                response += f"✅ **Check-in**: {record.get('checkin_time')}\n"
            if record.get('boarding_time'):
                response += f"🎫 **Boarding**: {record.get('boarding_time')}\n"
                
            # Flight times
            response += f"\n📊 **Flight Schedule**:\n"
            if record.get('sobt'):
                response += f"🛫 **Scheduled Departure**: {record.get('sobt')}\n"
            if record.get('aobt'):
                response += f"🛫 **Actual Departure**: {record.get('aobt')}\n"
            if record.get('sibt'):
                response += f"🛬 **Scheduled Arrival**: {record.get('sibt')}\n"
            if record.get('aibt'):
                response += f"🛬 **Actual Arrival**: {record.get('aibt')}\n"
            
            response += "\n" + "─" * 40 + "\n\n"
        
        return response
    
    return None

def handle_flight_queries(query: str, query_lower: str) -> str:
    """Handle queries specific to flight performance data"""
    # Check for on-time performance specific queries first
    if any(keyword in query_lower for keyword in ['performance', 'on time', 'on-time', 'delay', 'punctual', 'reliable', 'statistics']):
        perf_result = get_on_time_performance(query)
        if perf_result:
            return perf_result
    
    # Check for enhanced flight info
    enhanced_result = get_enhanced_flight_info(query)
    if enhanced_result:
        return enhanced_result
    
    return None

async def chat_with_llm(message: str) -> str:
    """Chat with OpenAI LLM for any type of query - general purpose assistant"""
    
    # Get flight data context (only if query seems flight-related)
    message_lower = message.lower()
    flight_keywords = ['flight', 'airline', 'airport', 'departure', 'arrival', 'booking', 'pnr', 'terminal', 'gate', 'baggage', 'check-in', 'boarding', 'passenger', 'travel']
    is_flight_related = any(keyword in message_lower for keyword in flight_keywords)
    
    flight_context = ""
    if is_flight_related:
        flight_data = get_flight_info(message)
        if flight_data:
            flight_context = f"\n\nRelevant flight data:\n{flight_data}"
    
    # Create a general-purpose system prompt
    system_prompt = f"""You are a helpful and knowledgeable AI assistant. You can help with a wide variety of topics and questions including:

- General knowledge and educational topics
- Science, technology, and programming
- Creative writing and brainstorming
- Math and problem-solving
- Current events and explanations
- Personal advice and recommendations
- Entertainment and lifestyle topics
- Flight and travel information (when relevant)
- And virtually any other topic!

You should be conversational, engaging, and provide helpful, accurate responses. Use emojis when appropriate to make responses more engaging. Always be respectful and professional.

{f"When users ask about flight-related topics, you have access to specialized flight data. Available airport codes: {json.dumps(AIRPORT_CODES, indent=2)}" if is_flight_related else ""}

Be flexible and adapt your response style to match the type of question being asked.{flight_context}"""

    try:
        if openai.api_key and openai.api_key != "your_openai_api_key_here":
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        else:
            # Fallback response when no OpenAI API key - handle any type of query
            message_lower = message.lower()
            
            # Check if it's a flight-related query
            flight_keywords = ['flight', 'airline', 'airport', 'departure', 'arrival', 'booking', 'pnr', 'terminal', 'gate', 'baggage', 'check-in', 'boarding', 'passenger', 'travel']
            is_flight_query = any(keyword in message_lower for keyword in flight_keywords)
            
            if is_flight_query:
                flight_context = get_flight_info(message)
                if flight_context:
                    return flight_context
                else:
                    return f"""✈️ **Flight Information** (Demo Mode)

I can help you with various types of flight information queries:

🎫 **Passenger Information**: Passenger details, PNR lookup, traveler info
📍 **Route & Schedule**: Flight routes, dates, departure/arrival times
✈️ **Airlines & Aircraft**: Airline info, flight operations, schedule comparisons
🏢 **Airport Services**: Terminal info, check-in procedures, gate details

**Flight query examples:**
- "Show me passenger John Smith details"
- "Find PNR ABC123"
- "Flights from JFK to LAX"
- "Check-in times for American Airlines"

*Add your OpenAI API key for enhanced responses!*"""
            else:
                # Handle general non-flight queries in demo mode
                return f"""🤖 **AI Assistant** (Demo Mode)

Hello! I'm a general-purpose AI assistant that can help with various topics:

🧠 **Knowledge & Learning**: Science, history, geography, explanations
💻 **Technology**: Programming, coding help, tech questions
🎯 **Problem Solving**: Math, analysis, decision-making
🎨 **Creative & Personal**: Writing, brainstorming, advice
✈️ **Travel & Flight Info**: Flight data, travel planning

**Examples of what you can ask:**
- "Explain quantum physics simply"
- "Help me write a professional email"
- "What's the best way to learn Python?"
- "Plan a trip to Japan"
- "Solve this math problem"
- "Give me productivity tips"

*Add your OpenAI API key for detailed responses!*

What would you like to know about? 😊"""
                return f"""✈️ **Flight Information Assistant** (Demo Mode)

I specialize in flight-related information! Here's what I can help you with:

🛫 **Flight Operations**:
- Flight searches and availability
- Flight status and delays
- Airline performance data
- Route information

🏢 **Airport Services**:
- Airport codes and locations
- Terminal information
- Gate and boarding details
- Airport facilities

👤 **Passenger Services**:
- PNR lookup and booking details
- Check-in procedures and timing
- Boarding pass information
- Terminal entry requirements

� **Flight Data**:
- On-time performance statistics
- Delay and cancellation rates
- Pricing and schedule information
- Historical flight data

**Sample queries:**
- "Show me flights from JFK to LAX"
- "What's the status of flight AA101?"
- "Tell me about Denver airport terminal"
- "Check PNR ABC123 details"
- "When should I arrive at the airport?"

*Note: Add your OpenAI API key to get enhanced AI responses!*

{flight_context if flight_context else "Try asking about specific flights, airports, or passenger information!"}"""
            else:
                # Redirect non-flight queries
                return f"""✈️ **Flight Information Assistant**

I'm specifically designed to help with flight and aviation-related questions only.

Please ask me about:
- ✈️ Flight searches and bookings
- 🏢 Airport information and codes
- 📊 Flight status and performance
- 👤 Passenger services (PNR, check-in, boarding)
- 🛫 Airline information and routes
- � Terminal and gate details
- 🧳 Travel procedures and requirements

**Examples of what I can help with:**
- "Find flights from New York to Los Angeles"
    
    except Exception as e:
        return f"I encountered an error: {str(e)}. Please try again with a different question."

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/chat")
async def chat(chat_request: ChatRequest):
    try:
        response = await chat_with_llm(chat_request.message)
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/flights")
async def get_all_flights():
    """Get all available flights"""
    return {"flights": SAMPLE_FLIGHTS}

@app.get("/airports")
async def get_airports():
    """Get all airport codes"""
    return {"airports": AIRPORT_CODES}

@app.get("/performance")
async def performance(query: str):
    """Get on-time performance statistics or enhanced flight information"""
    try:
        # Check if query is for on-time performance
        performance_info = get_on_time_performance(query)
        if performance_info:
            return {"response": performance_info}
        
        # Otherwise, provide enhanced flight information
        enhanced_info = get_enhanced_flight_info(query)
        if enhanced_info:
            return {"response": enhanced_info}
        
        return {"response": "No performance or flight information found for your query."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def get_on_time_performance(query: str) -> str:
    """Get on-time performance statistics"""
    query_lower = query.lower()
    
    # Check if asking about specific flight
    for flight in SAMPLE_FLIGHTS:
        if flight['flight_number'].lower() in query_lower:
            perf = flight['on_time_performance']
            response = f"📊 **On-Time Performance for {flight['flight_number']}**\n\n"
            response += f"✈️ **Flight**: {flight['flight_number']} - {flight['airline']}\n"
            response += f"📍 **Route**: {flight['departure']} → {flight['destination']}\n\n"
            response += f"**Performance Metrics:**\n"
            response += f"🎯 On-Time Rate: **{perf['percentage']}%** ({perf['punctuality_rating']})\n"
            response += f"⏱️ Average Delay: **{perf['avg_delay_minutes']} minutes**\n"
            response += f"📈 Last 30 Days: **{perf['last_30_days']}%**\n"
            response += f"❌ Cancellation Rate: **{perf['cancellation_rate']}%**\n\n"
            
            response += f"**Recent Performance:**\n"
            for record in flight['historical_delays'][:3]:
                status = "On Time ✅" if record['delay_minutes'] == 0 else f"Delayed {record['delay_minutes']} min ⏰"
                response += f"📅 {record['date']}: {status}\n"
            
            return response
    
    # Check if asking about specific airline
    for airline, stats in AIRLINE_PERFORMANCE.items():
        if airline.lower() in query_lower:
            response = f"📊 **{airline} - Overall Performance**\n\n"
            response += f"🎯 On-Time Rate: **{stats['overall_on_time']}%**\n"
            response += f"⏱️ Average Delay: **{stats['avg_delay']} minutes**\n"
            response += f"❌ Cancellation Rate: **{stats['cancellation_rate']}%**\n"
            response += f"⭐ Customer Rating: **{stats['customer_rating']}/5.0**\n\n"
            
            # Show flights for this airline
            airline_flights = [f for f in SAMPLE_FLIGHTS if f['airline'] == airline]
            if airline_flights:
                response += f"**{airline} Flights:**\n"
                for flight in airline_flights:
                    perf = flight['on_time_performance']
                    response += f"• {flight['flight_number']}: {perf['percentage']}% on-time ({perf['punctuality_rating']})\n"
            
            return response
    
    # General performance comparison
    if any(word in query_lower for word in ['compare', 'best', 'worst', 'ranking', 'performance']):
        response = "📊 **Airline Performance Comparison**\n\n"
        
        # Sort airlines by on-time performance
        sorted_airlines = sorted(AIRLINE_PERFORMANCE.items(), 
                               key=lambda x: x[1]['overall_on_time'], 
                               reverse=True)
        
        response += "**On-Time Performance Rankings:**\n"
        for i, (airline, stats) in enumerate(sorted_airlines, 1):
            emoji = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            response += f"{emoji} **{airline}**: {stats['overall_on_time']}% (⏱️ {stats['avg_delay']} min avg delay)\n"
        
        response += f"\n**Best Performing Flights:**\n"
        best_flights = sorted(SAMPLE_FLIGHTS, 
                            key=lambda x: x['on_time_performance']['percentage'], 
                            reverse=True)[:3]
        
        for flight in best_flights:
            perf = flight['on_time_performance']
            response += f"✈️ **{flight['flight_number']}**: {perf['percentage']}% ({perf['punctuality_rating']})\n"
        
        return response
    
    return None

def get_enhanced_flight_info(query: str) -> str:
    """Enhanced flight information with performance data"""
    query_lower = query.lower()
    
    # Search for flights based on keywords
    relevant_flights = []
    
    for flight in SAMPLE_FLIGHTS:
        if (any(keyword in query_lower for keyword in [
            flight['departure'].lower(), 
            flight['destination'].lower(), 
            flight['flight_number'].lower(), 
            flight['airline'].lower()
        ])):
            relevant_flights.append(flight)
    
    if relevant_flights:
        response = "✈️ **Flight Information with Performance Data**\n\n"
        for flight in relevant_flights:
            perf = flight['on_time_performance']
            response += f"**{flight['flight_number']}** - {flight['airline']}\n"
            response += f"📍 {flight['departure']} → {flight['destination']}\n"
            response += f"🕐 Departure: {flight['departure_time']} | Arrival: {flight['arrival_time']}\n"
            response += f"⏱️ Duration: {flight['duration']} | 💰 Price: {flight['price']}\n"
            response += f"📊 Status: {flight['status']}\n"
            response += f"🎯 **On-Time Rate**: {perf['percentage']}% ({perf['punctuality_rating']})\n"
            response += f"⏰ **Avg Delay**: {perf['avg_delay_minutes']} min | ❌ **Cancel Rate**: {perf['cancellation_rate']}%\n"
            response += f"📈 **Recent Trend**: {perf['last_30_days']}% (last 30 days)\n\n"
        
        return response
    
    return None
