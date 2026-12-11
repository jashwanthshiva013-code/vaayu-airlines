# ✈️ VAAYU AIRLINES – AI-Powered Airline Reservation System

<p align="center">
  <strong>Your Journey, Our Priority</strong>
</p>

<p align="center">
  An intelligent airline reservation platform built with React, Python Flask, SQLite, Google Gemini AI, and n8n automation.
</p>

---

## 📌 About the Project

**VAAYU AIRLINES** is an AI-powered airline reservation and management system designed to simplify the flight booking experience.

The platform combines a modern airline booking interface with an AI-powered virtual assistant. Users can search for flights, select their preferred journey, book tickets, view reservations, manage bookings, and interact with an AI chatbot for booking assistance.

The project also integrates automated email notifications and PDF ticket generation to provide a more complete airline booking experience.

The AI assistant helps users through the booking process by collecting passenger information and guiding them through the reservation workflow.

---

## 🚀 Key Features

### 1. Flight Search
- Search flights using origin and destination.
- Select a preferred travel date.
- View available flight information.
- Display flight numbers, departure times, and arrival times.
- Support for airport and city-based search.
- Flight search integration with external aviation data services where configured.
- Demo flight data for development and testing.

### 2. Flight Booking
- Select a flight from the available results.
- Continue directly to the booking process.
- Collect passenger information.
- Store booking information in the database.
- Generate a unique booking reference (PNR).
- Maintain booking status.

### 3. AI-Powered Virtual Assistant
- Integrated Google Gemini AI.
- Conversational flight booking assistance.
- Understands natural-language user requests.
- Helps users find and book flights.
- Collects passenger details during booking.
- Supports booking-related questions.
- Uses Retrieval-Augmented Generation (RAG) for knowledge-based responses.

**AI booking workflow:**

1. User selects a flight.
2. User clicks **Continue to Booking**.
3. The AI assistant receives the selected flight details.
4. The chatbot confirms the selected flight.
5. The assistant asks for the passenger's name.
6. It continues collecting the required passenger details.
7. Booking information is processed by the backend.

### 4. My Tickets
- Retrieve reservations using booking email and phone number.
- Display passenger and flight information.
- View PNR details.
- Check booking status.
- Access ticket information.

### 5. Booking History
- View previous reservations.
- Review booking details and status.
- Track reservation records.

### 6. Destinations
- Explore available travel destinations.
- View destination information through the airline interface.

### 7. PDF Ticket Generation
- Generate downloadable PDF airline tickets.
- Boarding-pass-style layout.
- Display passenger and flight information.
- Include PNR and booking details.
- VAAYU AIRLINES branding.

### 8. Automated Email Notifications
Integrated with **n8n** for workflow automation.

Supported automation workflows include:
- Booking confirmation emails.
- Ticket PDF attachment.
- Booking cancellation emails.

### 9. Booking Management
- Create flight reservations.
- Generate unique PNR references.
- Maintain booking records.
- Cancel bookings.
- Calculate cancellation refunds according to the configured booking logic.

### 10. Chat History
- Store chatbot conversation history.
- MongoDB Atlas integration.
- Maintain session-based chat records.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| React.js | Frontend development |
| JavaScript | Frontend functionality |
| CSS3 | UI styling and responsive design |
| Python | Backend programming |
| Flask | REST API development |
| SQLite | Booking and flight database |
| MongoDB Atlas | Chat history storage |
| Google Gemini AI | AI-powered chatbot |
| RAG | Knowledge retrieval |
| n8n | Workflow automation |
| ReportLab | PDF ticket generation |
| Aviation API integration | External flight data, where configured |
| Git & GitHub | Version control |

---

## 🏗️ Project Architecture

```text
VAAYU AIRLINES
│
├── frontend/
│   ├── public/
│   │   └── vaayu-logo.png
│   │
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── ...
│   │
│   └── package.json
│
├── agent/
│   ├── agent.py
│   └── tools.py
│
├── app.py
├── airline.db
├── ticket_service.py
├── flight_api/
│   └── flight_service.py
│
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

*Note: This is a representative project structure. Some folders and files may differ depending on your current local project organization.*

---

## 🧠 AI Assistant Architecture

The AI assistant uses Google Gemini to understand user messages and generate conversational responses.

The backend connects the assistant to booking-related functions and airline information.

**Main components:**

- Google Gemini API – Natural-language understanding and response generation.
- Agent module – Coordinates the AI assistant.
- Tools module – Provides booking and flight-related operations.
- RAG module – Retrieves relevant knowledge for responses.
- Flask API – Connects the frontend with the AI backend.
- MongoDB Atlas – Stores conversation history.

### AI Booking Flow

```text
          USER
            |
            v
      VAAYU WEBSITE
            |
            v
       SELECT FLIGHT
            |
            v
     CONTINUE TO BOOKING
            |
            v
       AI ASSISTANT
            |
            v
    CONFIRM SELECTED FLIGHT
            |
            v
    COLLECT PASSENGER DETAILS
            |
            v
       CREATE BOOKING
            |
            v
       GENERATE PNR
            |
            v
      GENERATE PDF TICKET
            |
            v
       SEND EMAIL
```

---

## 🗄️ Database Design

The project uses SQLite for core airline reservation data.

### Main Tables

**1. Customers**

Stores passenger/customer information.

| Column | Description |
|---|---|
| customer_id | Unique customer ID |
| name | Customer name |
| email | Customer email |
| phone | Customer phone number |

**2. Flights**

Stores flight information.

| Column | Description |
|---|---|
| flight_id | Unique flight ID |
| flight_number | Airline flight number |
| origin | Departure location |
| destination | Arrival location |
| departure_time | Departure date and time |
| arrival_time | Arrival date and time |

**3. Bookings**

Stores reservation information.

| Column | Description |
|---|---|
| booking_id | Unique booking ID |
| customer_id | Associated customer |
| flight_id | Selected flight |
| booking_status | Booking status |
| pnr | Unique booking reference |
| booking_date | Booking creation date |
| passenger_name | Passenger name |

**4. Payments**

Stores payment-related information.

| Column | Description |
|---|---|
| payment_id | Unique payment ID |
| booking_id | Associated booking |
| amount | Payment amount |
| status | Payment status |

MongoDB Atlas is used separately for chatbot conversation history.

---

## 🔌 Backend API Endpoints

The Flask backend exposes API endpoints for frontend and booking operations.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/airports` | Retrieve airport information |
| GET | `/api/cities` | Retrieve city information |
| GET | `/search-flights` | Search available flights |
| POST | `/chat` | Communicate with the AI assistant |
| GET | `/booking/<pnr>` | Retrieve booking information |
| POST | `/cancel-booking/<pnr>` | Cancel a booking |
| GET | `/api/my-tickets` | Retrieve passenger tickets |
| GET | `/api/flight-monitor` | Access flight monitoring information |
| POST | `/create-booking` | Create a flight reservation |

*The methods and routes listed should be checked against the current `app.py` before publishing if the backend has changed.*

---

## ⚙️ Installation and Setup

Follow these steps to run VAAYU AIRLINES locally.

### Prerequisites

Install the following:

- Python 3.12 or another compatible Python version.
- Node.js and npm.
- Git.
- MongoDB Atlas account (if using cloud chat history).
- Google Gemini API key.
- n8n instance (if using email automation).

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/VAAYU-AIRLINES.git
```

Navigate into the project:

```bash
cd VAAYU-AIRLINES
```

### 2. Set Up the Python Backend

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root.

Example configuration:

```env
GEMINI_API_KEY=your_gemini_api_key

MONGO_URI=your_mongodb_connection_string

N8N_CHAT_WEBHOOK_URL=your_n8n_chat_webhook_url

N8N_BOOKING_WEBHOOK_URL=your_booking_email_webhook_url

N8N_CANCELLATION_WEBHOOK_URL=your_cancellation_webhook_url

AVIATIONSTACK_API_KEY=your_aviation_api_key
```

Add only the environment variables actually supported by your current code.

**Important:** Never upload API keys, database credentials, or private connection strings to GitHub.

### 4. Start the Flask Backend

From the project root:

```bash
python app.py
```

The backend should be available at:

```text
http://127.0.0.1:5000
```

### 5. Set Up the React Frontend

Open another terminal:

```powershell
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the frontend:

```bash
npm start
```

If your frontend uses Vite, use the script configured in `package.json` instead.

The frontend and backend should now be running locally.

---

## 📧 Email Automation with n8n

VAAYU AIRLINES integrates with n8n to automate email notifications.

### Booking Confirmation Workflow

```text
Booking Created
      |
      v
Flask Backend
      |
      v
n8n Webhook
      |
      v
Generate / Attach PDF
      |
      v
Send Confirmation Email
```

### Cancellation Workflow

```text
Booking Cancelled
      |
      v
Flask Backend
      |
      v
n8n Webhook
      |
      v
Cancellation Email
```

The email templates use VAAYU AIRLINES branding and the slogan:

**Your Journey, Our Priority**

---

## 🔐 Security Considerations

- Store API keys in environment variables.
- Do not commit `.env` files.
- Do not upload database credentials.
- Validate user inputs on the backend.
- Use secure database access practices.
- Avoid exposing private passenger information.
- Configure appropriate CORS restrictions for production.

---

## 📸 Application Modules

The application includes the following main navigation sections:

1. Home
2. Search Flights
3. Book Flight
4. My Tickets
5. Booking History
6. Destinations
7. AI Assistant

---

## 🎯 Project Objectives

- Simplify airline reservation workflows.
- Integrate conversational AI into flight booking.
- Automate passenger booking assistance.
- Provide digital ticket generation.
- Reduce manual booking-related communication.
- Demonstrate full-stack application development.
- Explore practical applications of Generative AI and AI agents.

---

## 🔮 Future Enhancements

- Live flight availability and schedule synchronization.
- Secure online payment gateway integration.
- Real-time flight status notifications.
- Seat selection and seat availability.
- Web-based boarding pass.
- Passenger check-in functionality.
- Enhanced admin dashboard.
- Booking analytics and reporting.
- Improved authentication and role-based access.
- Deployment to a cloud hosting platform.

---

## 👨‍💻 Developer

**Jashwanth Lakkaram**

AI/ML Developer | Generative AI | AI Agents | Python Developer

B.Tech – Computer Science and Engineering (AI & ML)

Hyderabad, India

---

## ⭐ Acknowledgements

This project explores the integration of modern web technologies, Generative AI, database management, and workflow automation to build an intelligent airline reservation experience.

If you find this project interesting, consider giving the repository a ⭐ on GitHub.

---

<p align="center">
  <strong>VAAYU AIRLINES</strong><br/>
  Your Journey, Our Priority ✈️
</p>
