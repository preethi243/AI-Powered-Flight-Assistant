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
from datetime import datetime, timedelta
import openpyxl
from pathlib import Path
import uuid

# Conversation memory storage
conversation_memory = {}

class ConversationContext:
    """Class to manage conversation context and memory"""
    def __init__(self):
        self.messages = []
        self.last_query = ""
        self.last_response = ""
        self.mentioned_passengers = []
        self.mentioned_pnrs = []
        self.mentioned_routes = []
        self.mentioned_dates = []
        self.current_context = ""
        
    def add_interaction(self, user_query: str, bot_response: str):
        """Add a user-bot interaction to memory"""
        self.messages.append({
            "timestamp": datetime.now().isoformat(),
            "user": user_query,
            "bot": bot_response
        })
        self.last_query = user_query
        self.last_response = bot_response
        
        # Extract context from the query
        self._extract_context(user_query, bot_response)
        
        # Keep only last 10 interactions to avoid memory bloat
        if len(self.messages) > 10:
            self.messages = self.messages[-10:]
    
    def _extract_context(self, query: str, response: str):
        """Extract mentioned entities for context (excluding personal data)"""
        query_lower = query.lower()
        
        # Extract flight operational data only, no personal information
        if PASSENGER_DATA:
            for passenger in PASSENGER_DATA:
                # Extract routes
                origin = passenger.get('Origin', '')
                destination = passenger.get('Destination', '')
                route = f"{origin} → {destination}"
                
                if origin.lower() in query_lower or destination.lower() in query_lower:
                    if route not in self.mentioned_routes:
                        self.mentioned_routes.append(route)
                
                # Extract dates
                flight_date = passenger.get('Flight Date', '')
                if flight_date and flight_date in query_lower:
                    if flight_date not in self.mentioned_dates:
                        self.mentioned_dates.append(flight_date)
    
    def get_conversation_context(self) -> str:
        """Get conversation context for the LLM (no personal data)"""
        context = "Previous conversation context:\n"
        
        if self.messages:
            context += f"Last {len(self.messages)} interactions:\n"
            for msg in self.messages[-3:]:  # Show last 3 interactions
                context += f"User: {msg['user']}\nBot: {msg['bot'][:200]}...\n\n"
            
        if self.mentioned_routes:
            context += f"Previously discussed routes: {', '.join(self.mentioned_routes[-5:])}\n"
            
        if self.mentioned_dates:
            context += f"Previously mentioned dates: {', '.join(self.mentioned_dates[-3:])}\n"
        
        return context
    
    def handle_followup_question(self, query: str) -> str:
        """Handle follow-up questions based on conversation context"""
        query_lower = query.lower()
        
        # Check for follow-up question indicators
        followup_indicators = [
            'what about', 'how about', 'and', 'also', 'tell me more', 'more details',
            'what else', 'other', 'another', 'same', 'similar', 'compare',
            'difference', 'versus', 'vs', 'them', 'their', 'his', 'her',
            'that passenger', 'this flight', 'those', 'these'
        ]
        
        is_followup = any(indicator in query_lower for indicator in followup_indicators)
        
        if is_followup and (self.mentioned_routes or self.mentioned_dates):
            # Handle flight-related follow-ups (no personal data)
            if any(word in query_lower for word in ['flight', 'timing', 'delay', 'time']):
                if self.mentioned_routes:
                    return f"Looking up flight timing details for route {', '.join(self.mentioned_routes[-2:])}..."
            
            if any(word in query_lower for word in ['analytics', 'patterns', 'insights']):
                if self.mentioned_routes:
                    return f"Generating analytics for the mentioned routes..."
            
            if any(word in query_lower for word in ['other', 'more', 'another']):
                if 'flight' in query_lower and self.mentioned_routes:
                    return f"Searching for other flights on route {self.mentioned_routes[-1]}..."
            
            if any(word in query_lower for word in ['compare', 'difference', 'versus']):
                if len(self.mentioned_routes) >= 2:
                    return f"Comparing routes: {' vs '.join(self.mentioned_routes[-2:])}..."
        
        return None

def get_session_id(request: Request) -> str:
    """Get or create session ID for conversation memory"""
    # Try to get session ID from headers or create new one
    session_id = request.headers.get('X-Session-ID')
    if not session_id:
        session_id = str(uuid.uuid4())
    
    # Initialize conversation context if not exists
    if session_id not in conversation_memory:
        conversation_memory[session_id] = ConversationContext()
    
    return session_id

# Load environment variables
load_dotenv()

# Function to load passenger data from Excel/CSV
def load_passenger_data_from_excel():
    """Load passenger data from Excel file (or text file with .xlsx extension)"""
    excel_file = "flight_data.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"Warning: {excel_file} not found. Using default data.")
        return None
    
    try:
        # First try to read as Excel
        try:
            workbook = openpyxl.load_workbook(excel_file)
            sheet = workbook.active
            
            # Get headers
            headers = []
            for cell in sheet[1]:
                headers.append(cell.value)
            
            # Convert data to list of dictionaries
            passengers = []
            for row in sheet.iter_rows(min_row=2, values_only=True):
                if row[0] is not None:  # Skip empty rows
                    passenger = {}
                    for i, value in enumerate(row):
                        if i < len(headers):
                            passenger[headers[i]] = str(value) if value is not None else ""
                    passengers.append(passenger)
                    
        except Exception as excel_error:
            # If Excel reading fails, try as tab-delimited text file
            print(f"Excel reading failed: {excel_error}, trying as text file...")
            passengers = []
            with open(excel_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                if lines:
                    # Parse headers
                    headers = lines[0].strip().split('\t')
                    
                    # Parse data rows
                    for line in lines[1:]:
                        if line.strip():
                            values = line.strip().split('\t')
                            passenger = {}
                            for i, value in enumerate(values):
                                if i < len(headers):
                                    passenger[headers[i]] = value.strip()
                            if passenger.get(headers[0]):  # Check if first column (passenger name) exists
                                passengers.append(passenger)
        
        print(f"✅ Loaded {len(passengers)} passenger records from {excel_file}")
        return passengers
        
    except Exception as e:
        print(f"Error loading file: {e}")
        return None

# Load passenger data from Excel
PASSENGER_DATA = load_passenger_data_from_excel()

# Function to extract unique flights from passenger data
def extract_flights_from_passengers():
    """Extract unique flight information from passenger data"""
    if not PASSENGER_DATA:
        return []
    
    flights = {}
    airline_codes = {
        'SG': 'SpiceJet', 'AI': 'Air India', 'UK': 'Vistara', 
        '6E': 'IndiGo', 'G8': 'GoAir'
    }
    
    for passenger in PASSENGER_DATA:
        origin = passenger.get('Origin', '')
        destination = passenger.get('Destination', '')
        airline_code = passenger.get('Airline', '')
        flight_date = passenger.get('Flight Date', '')
        
        # Create a unique flight key
        flight_key = f"{airline_code}_{origin}_{destination}_{flight_date}"
        
        if flight_key not in flights:
            airline_name = airline_codes.get(airline_code, airline_code)
            flights[flight_key] = {
                'flight_number': f"{airline_code}{''.join([c for c in flight_key if c.isdigit()][:3]).zfill(3)}",
                'airline': airline_name,
                'departure': origin,
                'destination': destination,
                'date': flight_date,
                'passengers': 0
            }
        
        flights[flight_key]['passengers'] += 1
    
    return list(flights.values())

# Extract flights from passenger data or use fallback
SAMPLE_FLIGHTS = extract_flights_from_passengers()

# Fallback data if no passenger data is available
if not SAMPLE_FLIGHTS:
    SAMPLE_FLIGHTS = [
        {
            "flight_number": "AA101",
            "airline": "American Airlines",
            "departure": "JFK", 
            "destination": "LAX",
            "date": "2025-09-24",
            "passengers": 145
        },
        {
            "flight_number": "DL205", 
            "airline": "Delta Airlines",
            "departure": "LAX",
            "destination": "JFK", 
            "date": "2025-09-24",
            "passengers": 132,
            "pnrs": ["GHI789", "JKL012"]
        }
    ]
    print("✅ Using default flight data (2 sample flights)")

app = FastAPI(title="Flight Information Chatbot", version="1.0.0")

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
    "DEL": "Indira Gandhi International Airport, New Delhi",
    "BOM": "Chhatrapati Shivaji International Airport, Mumbai", 
    "BLR": "Kempegowda International Airport, Bangalore",
    "MAA": "Chennai International Airport, Chennai",
    "CCU": "Netaji Subhas Chandra Bose International Airport, Kolkata",
    "HYD": "Rajiv Gandhi International Airport, Hyderabad",
    "AMD": "Sardar Vallabhbhai Patel International Airport, Ahmedabad",
    "COK": "Cochin International Airport, Kochi",
    "GOI": "Goa International Airport, Goa",
    "JAI": "Jaipur International Airport, Jaipur"
}

def get_airport_info(query: str) -> str:
    """Simple airport code lookup"""
    query_lower = query.lower()
    
    if any(keyword in query_lower for keyword in ['airport', 'code', 'location']):
        response = "🏢 **Major Airport Codes:**\n\n"
        for code, name in list(AIRPORT_CODES.items())[:5]:
            response += f"**{code}**: {name}\n"
        return response
    
    return None

async def chat_with_llm(message: str, conversation_ctx: ConversationContext = None) -> str:
    """Dynamic chat with OpenAI LLM using flight data context"""
    
    # Prepare flight data in a clean, structured format
    flight_data_summary = prepare_flight_data_for_prompt()
    
    # Get conversation context if available
    conversation_history = ""
    if conversation_ctx:
        conversation_history = conversation_ctx.get_conversation_context()
    
    # Enhanced system prompt with clear intent-based instructions
    system_prompt = f"""You are a Flight Data Assistant. Your role is to provide flight information based on user queries and intent.

CRITICAL BEHAVIOR RULES:
1. FULL FLIGHT LIST: If the user asks for "all flights", "show me all the flights", "give me the flights", "list all flights", "show me the flight details", or similar requests for complete flight data, you MUST respond with the COMPLETE list of ALL flight records including:
   - Flight number
   - Airline 
   - Route (Origin → Destination)
   - Date
   - Terminal
   - Delay status in minutes

2. SUMMARY/ANALYTICS: If the user asks for "summary", "overview", "analytics", "how many flights", or general questions, provide a concise summary.

3. SPECIFIC QUERIES: For targeted questions about delays, routes, airlines, or cities, provide relevant filtered data.

Available Flight Data:
{flight_data_summary}
Conversation History:
{conversation_history}
User Query: "{message}"

IMPORTANT GUIDELINES:
- Never reveal passenger names or PNR numbers
- Focus on operational data only
- For "all flights" requests: Show EVERY flight record with full details
- For summaries: Keep it concise with key metrics
- For specific queries: Filter and show relevant flights only
- Use clear formatting with numbered lists for flight records
- Be accurate and helpful"""
    try:
        if openai.api_key and openai.api_key != "your_openai_api_key_here":
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            return response.choices[0].message.content
        else:
            # Fallback with basic flight data analysis
            return analyze_flight_data_for_query(message)
    except Exception as e:
        return f"I encountered an error: {str(e)}. Please try again with a different question."
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/chat")
async def chat(request: Request, chat_request: ChatRequest):
    try:
        user_message = chat_request.message
        
        # Get session ID and conversation context
        session_id = get_session_id(request)
        conversation_ctx = conversation_memory[session_id]
        
        # Use dynamic LLM approach - let the AI handle any query with flight data context
        response_text = await chat_with_llm(user_message, conversation_ctx)
        
        # Add this interaction to conversation memory
        conversation_ctx.add_interaction(user_message, response_text)
        
        return {
            "response": response_text,
            "session_id": session_id
        }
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

# All flight analysis is now handled dynamically by the LLM
# The following functions have been replaced by the dynamic prompt strategy

# New helper functions for dynamic flight data analysis

def prepare_flight_data_for_prompt() -> str:
    """Prepare flight data for the LLM prompt with complete data and summary"""
    if not PASSENGER_DATA:
        return "No flight data available."
    
    # Essential stats for summary
    airline_stats = {}
    route_stats = {}
    delay_data = []
    
    # Complete flight list for "show all" requests
    complete_flight_list = []
    
    for i, passenger in enumerate(PASSENGER_DATA, 1):
        airline = passenger.get('Airline', 'Unknown')
        origin = passenger.get('Origin', '')
        destination = passenger.get('Destination', '')
        route = f"{origin} → {destination}"
        flight_num = passenger.get('Flight Number', 'N/A')
        date = passenger.get('Flight Date', 'N/A')
        terminal = passenger.get('Terminal', 'N/A')
        delay = passenger.get('Delay Minutes', 'N/A')
        
        # Add to complete flight list
        complete_flight_list.append(f"{i}. Flight {flight_num} ({airline}) - Route: {route} - Date: {date} - Terminal: {terminal} - Delay: {delay} minutes")
        
        # Count for stats
        airline_stats[airline] = airline_stats.get(airline, 0) + 1
        route_stats[route] = route_stats.get(route, 0) + 1
        
        try:
            delay_val = float(delay) if delay != 'N/A' else 0
            delay_data.append(delay_val)
        except:
            pass
    
    # Create comprehensive data summary
    summary = f"FLIGHT DATABASE ({len(PASSENGER_DATA)} total flights):\n\n"
    
    # Include complete flight list for LLM reference
    summary += "COMPLETE FLIGHT LIST (use this when user requests 'all flights'):\n"
    summary += "\n".join(complete_flight_list[:10])  # Show first 10 as example
    if len(complete_flight_list) > 10:
        summary += f"\n... and {len(complete_flight_list) - 10} more flights (total: {len(complete_flight_list)})\n"
    summary += "\n\n"
    
    # Summary statistics
    summary += "SUMMARY STATISTICS (use for summary/overview requests):\n"
    
    # Top 3 airlines
    top_airlines = sorted(airline_stats.items(), key=lambda x: x[1], reverse=True)[:3]
    summary += f"Airlines: {', '.join([f'{airline} ({count})' for airline, count in top_airlines])}\n"
    
    # Top 3 routes
    top_routes = sorted(route_stats.items(), key=lambda x: x[1], reverse=True)[:3]
    summary += f"Top Routes: {', '.join([f'{route} ({count})' for route, count in top_routes])}\n"
    
    # Performance metrics
    if delay_data:
        avg_delay = sum(delay_data) / len(delay_data)
        on_time_count = len([d for d in delay_data if abs(d) <= 5])
        delayed_count = len([d for d in delay_data if d > 5])
        
        summary += f"Performance: {on_time_count}/{len(delay_data)} on-time ({on_time_count/len(delay_data)*100:.0f}%), "
        summary += f"{delayed_count} delayed, avg delay {avg_delay:.1f} min\n"
    
    return summary

def analyze_flight_data_for_query(query: str) -> str:
    """Enhanced fallback function with comprehensive flight data analysis"""
    if not PASSENGER_DATA:
        return "No flight data available."
    
    query_lower = query.lower()
    
    # Primary check for "show all flights" requests with broad detection
    show_all_keywords = [
        'give me the flights', 'give me all flights', 'show me the flights', 
        'show me all flights', 'show all the flights', 'list the flights',
        'flight details', 'all flight details', 'complete flight list',
        'full flight list', 'every flight', 'entire flight list',
        'i want to see all flights', 'want to see all flights', 'display all flights'
    ]
    
    if any(keyword in query_lower for keyword in show_all_keywords):
        response = f"All Flights ({len(PASSENGER_DATA)} total):\n\n"
        
        for i, passenger in enumerate(PASSENGER_DATA, 1):
            flight_num = passenger.get('Flight Number', 'N/A')
            airline = passenger.get('Airline', 'N/A')
            origin = passenger.get('Origin', 'N/A')
            destination = passenger.get('Destination', 'N/A')
            date = passenger.get('Flight Date', 'N/A')
            delay = passenger.get('Delay Minutes', 'N/A')
            terminal = passenger.get('Terminal', 'N/A')
            
            response += f"{i}. Flight {flight_num} ({airline})\n"
            response += f"   Route: {origin} → {destination}\n"
            response += f"   Date: {date} | Terminal: {terminal}\n"
            response += f"   Delay: {delay} minutes\n\n"
        
        return response
    
    # Handle delayed flights queries
    if any(word in query_lower for word in ['delayed', 'delay', 'late']):
        delayed_flights = []
        for passenger in PASSENGER_DATA:
            try:
                delay = float(passenger.get('Delay Minutes', 0))
                if delay > 5:  # Consider > 5 minutes as delayed
                    delayed_flights.append({
                        'flight': passenger.get('Flight Number', 'N/A'),
                        'airline': passenger.get('Airline', 'N/A'),
                        'route': f"{passenger.get('Origin', '')} → {passenger.get('Destination', '')}",
                        'delay': delay,
                        'date': passenger.get('Flight Date', 'N/A')
                    })
            except:
                continue
        
        if delayed_flights:
            # Sort by delay time (longest first)
            delayed_flights.sort(key=lambda x: x['delay'], reverse=True)
            response = f"Delayed Flights (>{5} min delay) - {len(delayed_flights)} total:\n\n"
            for i, flight in enumerate(delayed_flights[:10], 1):  # Show top 10
                response += f"{i}. Flight {flight['flight']} ({flight['airline']})\n"
                response += f"   Route: {flight['route']}\n"
                response += f"   Delay: {flight['delay']:.0f} minutes | Date: {flight['date']}\n\n"
            if len(delayed_flights) > 10:
                response += f"... and {len(delayed_flights) - 10} more delayed flights\n"
            return response
        else:
            return "No significantly delayed flights found (all delays ≤ 5 minutes)."
    
    # Handle on-time flights queries
    if any(phrase in query_lower for phrase in ['on time', 'on-time', 'punctual', 'not delayed']):
        ontime_flights = []
        for passenger in PASSENGER_DATA:
            try:
                delay = float(passenger.get('Delay Minutes', 0))
                if abs(delay) <= 5:  # Consider ≤ 5 minutes as on-time
                    ontime_flights.append({
                        'flight': passenger.get('Flight Number', 'N/A'),
                        'airline': passenger.get('Airline', 'N/A'),
                        'route': f"{passenger.get('Origin', '')} → {passenger.get('Destination', '')}",
                        'delay': delay,
                        'date': passenger.get('Flight Date', 'N/A')
                    })
            except:
                continue
        
        response = f"On-Time Flights (≤5 min delay) - {len(ontime_flights)} total:\n\n"
        for i, flight in enumerate(ontime_flights[:10], 1):  # Show first 10
            status = "Early" if flight['delay'] < 0 else "On-time"
            response += f"{i}. Flight {flight['flight']} ({flight['airline']}) - {status}\n"
            response += f"   Route: {flight['route']}\n"
            response += f"   Timing: {flight['delay']:+.0f} minutes | Date: {flight['date']}\n\n"
        if len(ontime_flights) > 10:
            response += f"... and {len(ontime_flights) - 10} more on-time flights\n"
        return response
    
    # Handle route queries
    if any(word in query_lower for word in ['route', 'routes', 'destination', 'from', 'to']):
        route_stats = {}
        for passenger in PASSENGER_DATA:
            origin = passenger.get('Origin', '')
            destination = passenger.get('Destination', '')
            route = f"{origin} → {destination}"
            if route not in route_stats:
                route_stats[route] = {'count': 0, 'flights': []}
            route_stats[route]['count'] += 1
            route_stats[route]['flights'].append({
                'flight': passenger.get('Flight Number', 'N/A'),
                'airline': passenger.get('Airline', 'N/A'),
                'date': passenger.get('Flight Date', 'N/A')
            })
        
        # Check for specific city queries
        for city in ['delhi', 'mumbai', 'bangalore', 'chennai', 'kolkata', 'hyderabad']:
            if city in query_lower:
                city_codes = {'delhi': 'DEL', 'mumbai': 'BOM', 'bangalore': 'BLR', 
                             'chennai': 'MAA', 'kolkata': 'CCU', 'hyderabad': 'HYD'}
                city_code = city_codes.get(city, city.upper())
                
                relevant_routes = []
                for route, data in route_stats.items():
                    if city_code in route or city.title() in route:
                        relevant_routes.append((route, data))
                
                if relevant_routes:
                    response = f"Routes involving {city.title()} ({city_code}):\n\n"
                    for route, data in sorted(relevant_routes, key=lambda x: x[1]['count'], reverse=True):
                        response += f"• {route} - {data['count']} flights\n"
                        for flight in data['flights'][:2]:  # Show first 2 flights
                            response += f"  - {flight['flight']} ({flight['airline']}) on {flight['date']}\n"
                        if len(data['flights']) > 2:
                            response += f"  - ... and {len(data['flights']) - 2} more\n"
                        response += "\n"
                    return response
        
        # General routes listing
        response = f"Available Routes ({len(route_stats)} unique routes):\n\n"
        sorted_routes = sorted(route_stats.items(), key=lambda x: x[1]['count'], reverse=True)
        for route, data in sorted_routes[:10]:  # Show top 10 routes
            response += f"• {route} - {data['count']} flights\n"
        if len(sorted_routes) > 10:
            response += f"... and {len(sorted_routes) - 10} more routes\n"
        return response
    
    # Handle airline queries
    if any(word in query_lower for word in ['airline', 'spicejet', 'air india', 'vistara', 'indigo', 'goair']):
        airline_stats = {}
        airline_names = {'SG': 'SpiceJet', 'AI': 'Air India', 'UK': 'Vistara', '6E': 'IndiGo', 'G8': 'GoAir'}
        
        for passenger in PASSENGER_DATA:
            airline_code = passenger.get('Airline', 'Unknown')
            airline_name = airline_names.get(airline_code, airline_code)
            
            if airline_name not in airline_stats:
                airline_stats[airline_name] = {'flights': [], 'on_time': 0, 'delayed': 0}
            
            airline_stats[airline_name]['flights'].append({
                'flight': passenger.get('Flight Number', 'N/A'),
                'route': f"{passenger.get('Origin', '')} → {passenger.get('Destination', '')}",
                'delay': passenger.get('Delay Minutes', 0)
            })
            
            try:
                delay = float(passenger.get('Delay Minutes', 0))
                if abs(delay) <= 5:
                    airline_stats[airline_name]['on_time'] += 1
                else:
                    airline_stats[airline_name]['delayed'] += 1
            except:
                pass
        
        # Check for specific airline query
        for airline_key in ['spicejet', 'air india', 'vistara', 'indigo', 'goair']:
            if airline_key in query_lower:
                for airline_name, data in airline_stats.items():
                    if airline_key.replace(' ', '').lower() in airline_name.replace(' ', '').lower():
                        total_flights = len(data['flights'])
                        on_time_pct = (data['on_time'] / total_flights * 100) if total_flights > 0 else 0
                        
                        response = f"{airline_name} Flights ({total_flights} total):\n\n"
                        response += f"Performance: {data['on_time']} on-time, {data['delayed']} delayed ({on_time_pct:.1f}% on-time)\n\n"
                        response += "Flights:\n"
                        for i, flight in enumerate(data['flights'][:10], 1):
                            delay_info = f" (Delay: {flight['delay']} min)" if float(flight['delay']) > 5 else " (On-time)"
                            response += f"{i}. {flight['flight']} - {flight['route']}{delay_info}\n"
                        if len(data['flights']) > 10:
                            response += f"... and {len(data['flights']) - 10} more flights\n"
                        return response
        
        # General airline comparison
        response = "Airlines Overview:\n\n"
        for airline_name, data in sorted(airline_stats.items(), key=lambda x: len(x[1]['flights']), reverse=True):
            total = len(data['flights'])
            on_time_pct = (data['on_time'] / total * 100) if total > 0 else 0
            response += f"• {airline_name}: {total} flights ({on_time_pct:.1f}% on-time)\n"
        return response
    
    # Show all flights when requested - enhanced detection
    if any(phrase in query_lower for phrase in [
        'all flights', 'show all', 'list all', 'all the flights', 
        'give me the flights', 'show me the flights', 'flight details',
        'complete flight list', 'full flight list', 'every flight'
    ]):
        response = f"All Flights ({len(PASSENGER_DATA)} total):\n\n"
        
        for i, passenger in enumerate(PASSENGER_DATA, 1):
            flight_num = passenger.get('Flight Number', 'N/A')
            airline = passenger.get('Airline', 'N/A')
            origin = passenger.get('Origin', 'N/A')
            destination = passenger.get('Destination', 'N/A')
            date = passenger.get('Flight Date', 'N/A')
            delay = passenger.get('Delay Minutes', 'N/A')
            terminal = passenger.get('Terminal', 'N/A')
            
            response += f"{i}. Flight {flight_num} ({airline})\n"
            response += f"   Route: {origin} → {destination}\n"
            response += f"   Date: {date} | Terminal: {terminal}\n"
            response += f"   Delay: {delay} minutes\n\n"
        
        return response
    
    # General flight summary for other queries
    if any(word in query_lower for word in ['flights', 'summary', 'overview', 'how many']):
        route_stats = {}
        delay_data = []
        for passenger in PASSENGER_DATA:
            route = f"{passenger.get('Origin', '')} → {passenger.get('Destination', '')}"
            route_stats[route] = route_stats.get(route, 0) + 1
            try:
                delay = float(passenger.get('Delay Minutes', 0))
                delay_data.append(delay)
            except:
                pass
        
        # Essential summary
        on_time = len([d for d in delay_data if abs(d) <= 5])
        delayed = len([d for d in delay_data if d > 5])
        response = f"Flight Summary ({len(PASSENGER_DATA)} flights):\n"
        response += f"• On-time: {on_time}, Delayed: {delayed}\n"
        response += f"• Top routes: "
        top_routes = sorted(route_stats.items(), key=lambda x: x[1], reverse=True)[:3]
        response += ", ".join([f"{route} ({count})" for route, count in top_routes])
        return response
    # Basic response for unmatched queries
    return f"Flight data: {len(PASSENGER_DATA)} flights available. Ask about delays, routes, airlines, or specific cities."

# Server startup
if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Flight Data Assistant server...")
    print("📊 Flight data loaded successfully")
    print("🔗 Access the web interface at: http://127.0.0.1:8001")
    print("📱 API docs available at: http://127.0.0.1:8001/docs")
    uvicorn.run(app, host="127.0.0.1", port=8001)