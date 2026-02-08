# Flight Information Chatbot 🛩️

A modern, AI-powered chatbot for flight information queries built with FastAPI, OpenAI, and beautiful responsive UI.

## Features

✈️ **Flight Search**: Search for flights between airports  
🏢 **Airport Information**: Get details about airport codes and locations  
📊 **Flight Status**: Check real-time flight status  
💰 **Price Comparison**: Compare flight prices  
🤖 **AI-Powered**: Enhanced responses using OpenAI GPT  
📱 **Responsive Design**: Works perfectly on desktop and mobile  

## Quick Start

1. **Clone or download** this project
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

4. **Run the application**:
   ```bash
   python main.py
   ```

5. **Open your browser** and go to: `http://localhost:8000`

## Environment Setup

Create a `.env` file with the following variables:

```env
OPENAI_API_KEY=your_openai_api_key_here
RAPIDAPI_KEY=your_rapidapi_key_here  # Optional for real flight data
HOST=0.0.0.0
PORT=8000
DEBUG=True
```

### Getting API Keys

- **OpenAI API Key**: Get from [OpenAI Platform](https://platform.openai.com/api-keys)
- **RapidAPI Key**: Get from [RapidAPI](https://rapidapi.com/) for real flight data (optional)

## Sample Queries

Try these example queries with the chatbot:

- "Show me flights from JFK to LAX"
- "What's the status of flight AA101?"
- "Tell me about Denver airport"
- "Cheapest flights to Phoenix"
- "Airport codes for major cities"
- "Flight delays today"

## Project Structure

```
flight_chatbot/
├── main.py              # FastAPI backend server
├── requirements.txt     # Python dependencies
├── .env.example        # Environment variables template
├── templates/
│   └── index.html      # Frontend HTML template
├── static/             # Static files (CSS, JS, images)
└── README.md           # This file
```

## Technology Stack

- **Backend**: FastAPI, Python 3.8+
- **AI/LLM**: OpenAI GPT-3.5-turbo
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Styling**: Modern CSS with gradients and animations
- **Icons**: Font Awesome 6

## Features in Detail

### 🤖 AI-Powered Responses
- Uses OpenAI GPT for intelligent conversation
- Fallback responses when API key is not configured
- Context-aware flight information

### 📊 Flight Data
- Sample flight database included
- Real-time status updates
- Price comparison
- Duration and route information

### 🎨 Beautiful UI
- Modern gradient design
- Responsive layout for all devices
- Smooth animations and transitions
- Typing indicators and loading states

### 💡 Smart Suggestions
- Quick-access suggestion chips
- Common query examples
- User-friendly interface

## Extending the Project

### Adding Real Flight APIs

Replace the sample data in `main.py` with real API calls:

```python
# Example: Amadeus Flight API integration
import requests

def get_real_flight_data(departure, destination, date):
    # Implement real API calls here
    pass
```

### Adding More Features

- Flight booking integration
- Weather information
- Hotel recommendations
- Travel alerts and notifications
- Multi-language support

## Deployment

### Local Development
```bash
python main.py
```

### Production Deployment
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker Deployment
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Contributing

1. Fork the project
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source and available under the [MIT License](LICENSE).

## Support

If you encounter any issues or have questions:

1. Check the console for error messages
2. Ensure all environment variables are set correctly
3. Verify your API keys are valid
4. Check that all dependencies are installed

## Screenshots

The chatbot features a modern, airline-themed interface with:
- Gradient backgrounds inspired by sky and clouds
- Smooth animations and hover effects
- Mobile-responsive design
- Professional typography and spacing

---

**Happy Flying!** ✈️🌟
