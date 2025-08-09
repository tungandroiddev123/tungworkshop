# Streamlit Itinerary App

## Overview
The Streamlit Itinerary App is a web application that allows users to generate travel itineraries for various destinations using the Azure OpenAI API. Users can input their desired destination and the number of days for their trip, and the app will provide a detailed itinerary.

## Project Structure
```
streamlit-itinerary-app
├── src
│   ├── app.py                # Main entry point for the Streamlit application
│   └── TungVV3_Assignment_05.py  # Contains functions for interacting with the Azure OpenAI API
├── requirements.txt          # Lists the dependencies required for the project
└── README.md                 # Documentation for the project
```

## Setup Instructions
1. **Clone the repository**:
   ```
   git clone <repository-url>
   cd streamlit-itinerary-app
   ```

2. **Create a virtual environment** (optional but recommended):
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install the required dependencies**:
   ```
   pip install -r requirements.txt
   ```

## Usage
1. **Run the Streamlit application**:
   ```
   streamlit run src/app.py
   ```

2. **Interact with the application**:
   - Enter your desired travel destination and the number of days for your trip.
   - Click the button to generate your itinerary.
   - The app will display the generated itinerary based on your input.

## Dependencies
- Streamlit
- OpenAI Python client
- Tenacity

## License
This project is licensed under the MIT License. See the LICENSE file for more details.