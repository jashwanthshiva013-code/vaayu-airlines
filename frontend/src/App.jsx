
import { useState } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:5000";

const navItems = [
  ["home", "Home"],
  ["search", "Search Flights"],
  ["booking", "Book Flight"],
  ["tickets", "My Tickets"],
  ["history", "Booking History"],
  ["destinations", "Destinations"],
  ["assistant", "AI Assistant"],
];

const destinations = [
  { name: "Hyderabad", detail: "City of Pearls", emoji: "🏛️" },
  { name: "Mumbai", detail: "The City of Dreams", emoji: "🌆" },
  { name: "Delhi", detail: "India's Capital", emoji: "🏙️" },
  { name: "Goa", detail: "Beaches and relaxation", emoji: "🏖️" },
];

const pageTitles = {
  search: ["Search Flights", "Find available flights for your journey."],
  booking: ["Book a Flight", "Start your reservation with VAAYU AIRLINES."],
  tickets: ["My Tickets", "View and manage your VAAYU AIRLINES tickets."],
  history: ["Booking History", "Find your reservation using your PNR."],
  destinations: [
    "Popular Destinations",
    "Explore destinations and plan your journey.",
  ],
  assistant: [
    "AI Travel Assistant",
    "Get help with flights, bookings and travel.",
  ],
};

export default function App() {
  const [page, setPage] = useState("home");

  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [date, setDate] = useState("");

  const [originSuggestions, setOriginSuggestions] = useState([]);
  const [destinationSuggestions, setDestinationSuggestions] = useState([]);

  const [flights, setFlights] = useState([]);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState("");

  const [pnr, setPnr] = useState("");
  const [booking, setBooking] = useState(null);
  const [bookingError, setBookingError] = useState("");
  const [checkingBooking, setCheckingBooking] = useState(false);

  const [ticketEmail, setTicketEmail] = useState("");
  const [ticketPhone, setTicketPhone] = useState("");
  const [tickets, setTickets] = useState([]);
  const [ticketsLoading, setTicketsLoading] = useState(false);
  const [ticketsError, setTicketsError] = useState("");
  const [ticketsSearched, setTicketsSearched] = useState(false);

  const [chatText, setChatText] = useState("");
  const [chatBusy, setChatBusy] = useState(false);

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hello! Welcome to VAAYU AIRLINES. How can I help you today?",
    },
  ]);

  // ==========================================
  // CITY AUTOCOMPLETE
  // ==========================================

  async function fetchCitySuggestions(query) {
    if (query.trim().length < 2) {
      return [];
    }

    try {
      const response = await fetch(
        `${API_BASE}/api/airports?q=${encodeURIComponent(query.trim())}`
      );

      if (!response.ok) {
        throw new Error("Unable to fetch cities");
      }

      const data = await response.json();

      if (!Array.isArray(data)) {
        return [];
      }

      const uniqueCities = [
        ...new Map(
          data
            .filter((item) => item.city)
            .map((item) => [item.city.toLowerCase(), item])
        ).values(),
      ];

      return uniqueCities;
    } catch (error) {
      console.error("City autocomplete error:", error);
      return [];
    }
  }

  async function handleOriginChange(value) {
    setOrigin(value);
    setFlights([]);
    setSearchError("");

    if (value.trim().length < 2) {
      setOriginSuggestions([]);
      return;
    }

    const suggestions = await fetchCitySuggestions(value);
    setOriginSuggestions(suggestions);
  }

  async function handleDestinationChange(value) {
    setDestination(value);
    setFlights([]);
    setSearchError("");

    if (value.trim().length < 2) {
      setDestinationSuggestions([]);
      return;
    }

    const suggestions = await fetchCitySuggestions(value);
    setDestinationSuggestions(suggestions);
  }

  function selectOriginCity(city) {
    setOrigin(city);
    setOriginSuggestions([]);
    setFlights([]);
    setSearchError("");
  }

  function selectDestinationCity(city) {
    setDestination(city);
    setDestinationSuggestions([]);
    setFlights([]);
    setSearchError("");
  }

  // ==========================================
  // NAVIGATION
  // ==========================================

  function goTo(nextPage) {
    setPage(nextPage);
    setOriginSuggestions([]);
    setDestinationSuggestions([]);

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  }

  // ==========================================
  // FLIGHT DETAILS HELPERS
  // ==========================================

  function getFlightNumber(flight) {
    return (
      flight.flight_number ||
      flight.flight_iata ||
      flight.flight?.iata ||
      flight.flight ||
      flight.number ||
      "Flight number unavailable"
    );
  }

  function getAirlineName(flight) {
    if (typeof flight.airline === "string") {
      return flight.airline;
    }

    return (
      flight.airline?.name ||
      flight.airline_name ||
      flight.airline?.iata ||
      "Airline unavailable"
    );
  }

  function getDepartureTime(flight) {
    return (
      flight.departure_time ||
      flight.departure?.scheduled ||
      flight.departure?.estimated ||
      flight.departure?.actual ||
      null
    );
  }

  function getArrivalTime(flight) {
    return (
      flight.arrival_time ||
      flight.arrival?.scheduled ||
      flight.arrival?.estimated ||
      flight.arrival?.actual ||
      null
    );
  }

  function getOriginCity(flight) {
    return (
      flight.origin_city ||
      flight.departure?.city ||
      flight.origin ||
      origin
    );
  }

  function getDestinationCity(flight) {
    return (
      flight.destination_city ||
      flight.arrival?.city ||
      flight.destination ||
      destination
    );
  }

  function getOriginAirport(flight) {
    return (
      flight.origin_airport ||
      flight.origin_airport_name ||
      flight.departure?.airport ||
      "Airport details unavailable"
    );
  }

  function getDestinationAirport(flight) {
    return (
      flight.destination_airport ||
      flight.destination_airport_name ||
      flight.arrival?.airport ||
      "Airport details unavailable"
    );
  }

  function getOriginCode(flight) {
    return (
      flight.origin_iata ||
      flight.origin_code ||
      flight.departure?.iata ||
      ""
    );
  }

  function getDestinationCode(flight) {
    return (
      flight.destination_iata ||
      flight.destination_code ||
      flight.arrival?.iata ||
      ""
    );
  }

  // ==========================================
  // FLIGHT STATUS
  // ==========================================

  function getFlightStatus(flight) {
    const status = String(
      flight.flight_status ||
      flight.status ||
      flight.status_name ||
      ""
    ).toLowerCase();

    const departureDelay = Number(
      flight.departure?.delay ??
      flight.departure_delay ??
      0
    );

    const arrivalDelay = Number(
      flight.arrival?.delay ??
      flight.arrival_delay ??
      0
    );

    if (status.includes("cancel")) {
      return "Cancelled";
    }

    if (status.includes("landed")) {
      return "Landed";
    }

    if (status.includes("divert")) {
      return "Diverted";
    }

    if (status.includes("incident")) {
      return "Incident";
    }

    if (
      status.includes("delay") ||
      departureDelay > 0 ||
      arrivalDelay > 0
    ) {
      return "Delayed";
    }

    if (
      status.includes("active") ||
      status.includes("en route") ||
      status.includes("in flight")
    ) {
      return "In Flight";
    }

    if (status.includes("scheduled")) {
      return "Scheduled";
    }

    if (
      status.includes("on time") ||
      status.includes("ontime")
    ) {
      return "On Time";
    }

    return "Status Unavailable";
  }

  function getStatusClass(status) {
    switch (status) {
      case "Landed":
      case "On Time":
        return "status-success";

      case "Delayed":
        return "status-warning";

      case "Cancelled":
      case "Diverted":
      case "Incident":
        return "status-danger";

      case "In Flight":
        return "status-info";

      case "Scheduled":
      default:
        return "status-neutral";
    }
  }

  // ==========================================
  // REMOVE EXACT DUPLICATE FLIGHTS
  // ==========================================

  function removeDuplicateFlights(flightList) {
    const uniqueFlights = new Map();

    flightList.forEach((flight, index) => {
      const flightNumber = getFlightNumber(flight);
      const airline = getAirlineName(flight);
      const departure = getDepartureTime(flight) || "";
      const arrival = getArrivalTime(flight) || "";

      const uniqueKey = [
        flightNumber,
        airline,
        departure,
        arrival,
        getOriginCity(flight),
        getDestinationCity(flight),
      ]
        .map((value) => String(value).trim().toLowerCase())
        .join("|");

      if (!uniqueFlights.has(uniqueKey)) {
        uniqueFlights.set(uniqueKey, {
          ...flight,
          _uniqueId: `${uniqueKey}-${index}`,
        });
      }
    });

    return Array.from(uniqueFlights.values());
  }

  // ==========================================
  // FLIGHT SEARCH
  // ==========================================

  async function handleSearch(event) {
    event.preventDefault();

    setSearchError("");
    setFlights([]);
    setOriginSuggestions([]);
    setDestinationSuggestions([]);

    const fromCity = origin.trim();
    const toCity = destination.trim();

    if (!fromCity || !toCity || !date) {
      setSearchError(
        "Please enter departure city, destination city and travel date."
      );
      return;
    }

    if (fromCity.toLowerCase() === toCity.toLowerCase()) {
      setSearchError(
        "Departure and destination cities cannot be the same."
      );
      return;
    }

    const selectedDate = new Date(`${date}T00:00:00`);
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    if (selectedDate < today) {
      setSearchError("Please select today or a future travel date.");
      return;
    }

    setSearching(true);

    try {
      const params = new URLSearchParams({
        origin: fromCity,
        destination: toCity,
        date: date,
      });

      const response = await fetch(
        `${API_BASE}/search-flights?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error ||
          data.message ||
          "Unable to search flights. Please try again."
        );
      }

      let flightList = [];

      if (Array.isArray(data)) {
        flightList = data;
      } else if (Array.isArray(data.flights)) {
        flightList = data.flights;
      } else if (Array.isArray(data.results)) {
        flightList = data.results;
      } else if (Array.isArray(data.data)) {
        flightList = data.data;
      }

      if (flightList.length === 0) {
        setFlights([]);
        setSearchError(
          `No flights found from ${fromCity} to ${toCity} for ${date}. Please try another date or route.`
        );
        return;
      }

      const uniqueFlights = removeDuplicateFlights(flightList);

      setFlights(uniqueFlights);

      if (uniqueFlights.length === 0) {
        setSearchError("No flights found for this route and date.");
      }
    } catch (error) {
      console.error("Flight search error:", error);

      setFlights([]);

      setSearchError(
        error.message ||
        "Could not connect to the airline server. Please check whether the backend is running."
      );
    } finally {
      setSearching(false);
    }
  }

  // ==========================================
  // TIME FORMATTING
  // ==========================================

  function formatTime(value) {
    if (!value) {
      return "Not available";
    }

    const parsed = new Date(value);

    if (Number.isNaN(parsed.getTime())) {
      return "Not available";
    }

    return parsed.toLocaleString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    });
  }

  // ==========================================
  // BOOKING LOOKUP
  // ==========================================

  async function lookupBooking(event) {
    event.preventDefault();

    setBooking(null);
    setBookingError("");

    if (!pnr.trim()) {
      setBookingError("Please enter your PNR.");
      return;
    }

    setCheckingBooking(true);

    try {
      const response = await fetch(
        `${API_BASE}/booking/${encodeURIComponent(
          pnr.trim().toUpperCase()
        )}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error ||
          data.message ||
          "Booking not found. Please check your PNR."
        );
      }

      setBooking(data);
    } catch (error) {
      setBookingError(
        error.message ||
        "Unable to retrieve booking details."
      );
    } finally {
      setCheckingBooking(false);
    }
  }

  // ==========================================
  // MY TICKETS
  // ==========================================

  async function loadMyTickets(emailValue = ticketEmail, phoneValue = ticketPhone) {
    const cleanEmail = String(emailValue || "").trim();
    const cleanPhone = String(phoneValue || "").trim();

    setTicketsError("");
    setTickets([]);
    setTicketsSearched(false);

    if (!cleanEmail || !cleanPhone) {
      setTicketsError("Please enter the email address and phone number used for booking.");
      return;
    }

    setTicketsLoading(true);

    try {
      const params = new URLSearchParams({
        email: cleanEmail,
        phone: cleanPhone,
      });

      const response = await fetch(`${API_BASE}/api/my-tickets?${params.toString()}`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Unable to retrieve your tickets.");
      }

      const ticketList = Array.isArray(data)
        ? data
        : Array.isArray(data.tickets)
          ? data.tickets
          : [];

      setTickets(ticketList);
      setTicketsSearched(true);

      if (ticketList.length === 0) {
        setTicketsError("No confirmed or cancelled tickets were found for these details.");
      }
    } catch (error) {
      setTicketsError(error.message || "Could not connect to the booking server.");
    } finally {
      setTicketsLoading(false);
    }
  }

  function printTicket(ticketId) {
    const ticketElement = document.getElementById(`ticket-${ticketId}`);
    if (!ticketElement) return;

    const printWindow = window.open("", "_blank", "width=900,height=700");
    if (!printWindow) {
      setTicketsError("Please allow pop-ups to print your ticket.");
      return;
    }

    printWindow.document.write(`
      <!doctype html>
      <html>
        <head>
          <title>VAAYU AIRLINES Ticket</title>
          <style>
            body { font-family: Arial, sans-serif; padding: 24px; color: #172033; }
            .ticket-card { border: 1px solid #cbd5e1; border-radius: 16px; padding: 24px; max-width: 760px; margin: auto; }
            .ticket-header, .ticket-route, .ticket-grid { display: flex; justify-content: space-between; gap: 20px; }
            .ticket-grid { flex-wrap: wrap; margin: 24px 0; }
            .ticket-field { min-width: 40%; margin: 10px 0; }
            .ticket-label { display: block; color: #64748b; font-size: 12px; margin-bottom: 5px; }
            .ticket-value { font-weight: 700; }
            .ticket-route { align-items: center; margin: 25px 0; font-size: 22px; font-weight: 800; }
            .ticket-status { font-weight: 700; }
            @media print { body { padding: 0; } }
          </style>
        </head>
        <body>${ticketElement.outerHTML}</body>
      </html>
    `);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
    printWindow.close();
  }

  // ==========================================
  // AI CHAT
  // ==========================================

  async function sendChat(message = chatText) {
    const cleanMessage = String(message || "").trim();

    if (!cleanMessage || chatBusy) return;

    setMessages((old) => [
      ...old,
      { role: "user", text: cleanMessage },
    ]);

    setChatText("");
    setChatBusy(true);

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: cleanMessage,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.error || "Assistant request failed."
        );
      }

      const assistantReply = data.reply || data.response || "I couldn't find an answer.";

      setMessages((old) => [
        ...old,
        {
          role: "assistant",
          text: assistantReply,
        },
      ]);

      if (/booking created successfully/i.test(assistantReply)) {
        const emailMatch = assistantReply.match(/Email:\s*([^\s]+)/i);
        const phoneMatch = assistantReply.match(/Phone:\s*([^\s]+)/i);

        if (emailMatch && phoneMatch) {
          const completedEmail = emailMatch[1].trim();
          const completedPhone = phoneMatch[1].trim();

          setTicketEmail(completedEmail);
          setTicketPhone(completedPhone);
          setPage("tickets");
          await loadMyTickets(completedEmail, completedPhone);
        }
      }
    } catch {
      setMessages((old) => [
        ...old,
        {
          role: "assistant",
          text:
            "I couldn't connect to VAAYU AI. Please make sure the Flask backend is running.",
        },
      ]);
    } finally {
      setChatBusy(false);
    }
  }

  // ==========================================
  // DESTINATION SELECTION
  // ==========================================

  function chooseDestination(city) {
    setOrigin("");
    setDestination(city);
    setDate("");
    setOriginSuggestions([]);
    setDestinationSuggestions([]);
    setFlights([]);
    setSearchError("");

    goTo("search");
  }

  // ==========================================
  // MAIN UI
  // ==========================================

  return (
    <div className="app">

      {/* HEADER */}

      <header className="topbar">

        <button
          className="brand"
          onClick={() => goTo("home")}
          aria-label="Go to home"
          type="button"
        >
          <img
            src="/vaayu-logo.png"
            alt="VAAYU Logo"
            className="brand-logo"
          />

          <span className="brand-name">
            VAAYU <b>AIRLINES</b>
          </span>
        </button>

        <nav className="navigation" aria-label="Main navigation">
          {navItems.map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={
                page === key
                  ? "nav-link active"
                  : "nav-link"
              }
              onClick={() => goTo(key)}
            >
              {label}
            </button>
          ))}
        </nav>

      </header>

      {/* MAIN CONTENT */}

      <main className="main">

        {/* HOME PAGE */}

        {page === "home" && (
          <>

            <section className="welcome">

              <span className="eyebrow">
                WELCOME TO VAAYU AIRLINES
              </span>

              <h1>Your journey starts here.</h1>

              <p>
                Search flights, book tickets and manage your
                travel in one simple place.
              </p>

              <div className="welcome-actions">

                <button
                  className="button primary"
                  onClick={() => goTo("search")}
                >
                  Search Flights
                </button>

                <button
                  className="button secondary"
                  onClick={() => goTo("booking")}
                >
                  Book a Flight
                </button>

              </div>

            </section>

            <section className="quick-links">

              <button
                className="quick-card"
                onClick={() => goTo("search")}
              >
                <span>✈️</span>
                <strong>Search Flights</strong>
                <small>Find flights for your route</small>
              </button>

              <button
                className="quick-card"
                onClick={() => goTo("booking")}
              >
                <span>🎫</span>
                <strong>Book Flight</strong>
                <small>Start a new reservation</small>
              </button>

              <button
                className="quick-card"
                onClick={() => goTo("history")}
              >
                <span>🧳</span>
                <strong>Booking History</strong>
                <small>Check your reservation</small>
              </button>

              <button
                className="quick-card"
                onClick={() => goTo("assistant")}
              >
                <span>🤖</span>
                <strong>AI Assistant</strong>
                <small>Get travel assistance</small>
              </button>

            </section>

            <section className="section-block">

              <div className="section-heading">

                <div>
                  <span className="eyebrow">
                    EXPLORE INDIA
                  </span>

                  <h2>Popular destinations</h2>
                </div>

                <button
                  className="text-button"
                  onClick={() => goTo("destinations")}
                >
                  View all →
                </button>

              </div>

              <div className="destination-grid">

                {destinations.slice(0, 3).map((place) => (
                  <button
                    className="destination-card"
                    key={place.name}
                    onClick={() =>
                      chooseDestination(place.name)
                    }
                  >
                    <span className="destination-emoji">
                      {place.emoji}
                    </span>

                    <strong>{place.name}</strong>

                    <small>{place.detail}</small>
                  </button>
                ))}

              </div>

            </section>

          </>
        )}

        {/* OTHER PAGES */}

        {page !== "home" && (
          <section className="page">

            <div className="page-heading">

              <span className="eyebrow">
                VAAYU AIRLINES
              </span>

              <h1>{pageTitles[page][0]}</h1>

              <p>{pageTitles[page][1]}</p>

            </div>

            {/* FLIGHT SEARCH PAGE */}

            {page === "search" && (
              <>

                <section className="panel">

                  <form
                    className="search-form"
                    onSubmit={handleSearch}
                  >

                    <div className="field autocomplete-field">

                      <label htmlFor="origin">FROM</label>

                      <input
                        id="origin"
                        type="text"
                        value={origin}
                        onChange={(e) =>
                          handleOriginChange(e.target.value)
                        }
                        onFocus={() => {
                          if (origin.length >= 2) {
                            fetchCitySuggestions(origin).then(
                              setOriginSuggestions
                            );
                          }
                        }}
                        onBlur={() => {
                          setTimeout(
                            () => setOriginSuggestions([]),
                            150
                          );
                        }}
                        placeholder="Departure city"
                        autoComplete="off"
                        required
                      />

                      {originSuggestions.length > 0 && (
                        <div className="city-suggestions">

                          {originSuggestions.map((item) => (
                            <button
                              type="button"
                              className="city-suggestion"
                              key={item.city}
                              onMouseDown={(e) =>
                                e.preventDefault()
                              }
                              onClick={() =>
                                selectOriginCity(item.city)
                              }
                            >
                              <span className="city-suggestion-icon">
                                📍
                              </span>

                              <span>{item.city}</span>
                            </button>
                          ))}

                        </div>
                      )}

                    </div>

                    <div className="field autocomplete-field">

                      <label htmlFor="destination">TO</label>

                      <input
                        id="destination"
                        type="text"
                        value={destination}
                        onChange={(e) =>
                          handleDestinationChange(e.target.value)
                        }
                        onFocus={() => {
                          if (destination.length >= 2) {
                            fetchCitySuggestions(destination).then(
                              setDestinationSuggestions
                            );
                          }
                        }}
                        onBlur={() => {
                          setTimeout(
                            () => setDestinationSuggestions([]),
                            150
                          );
                        }}
                        placeholder="Destination city"
                        autoComplete="off"
                        required
                      />

                      {destinationSuggestions.length > 0 && (
                        <div className="city-suggestions">

                          {destinationSuggestions.map((item) => (
                            <button
                              type="button"
                              className="city-suggestion"
                              key={item.city}
                              onMouseDown={(e) =>
                                e.preventDefault()
                              }
                              onClick={() =>
                                selectDestinationCity(item.city)
                              }
                            >
                              <span className="city-suggestion-icon">
                                📍
                              </span>

                              <span>{item.city}</span>
                            </button>
                          ))}

                        </div>
                      )}

                    </div>

                    <div className="field">

                      <label htmlFor="travel-date">
                        TRAVEL DATE
                      </label>

                      <input
                        id="travel-date"
                        type="date"
                        value={date}
                        min={new Date().toISOString().slice(0, 10)}
                        onChange={(e) => {
                          setDate(e.target.value);
                          setFlights([]);
                          setSearchError("");
                        }}
                        required
                      />

                    </div>

                    <button
                      className="button primary search-button"
                      type="submit"
                      disabled={searching}
                    >
                      {searching
                        ? "Searching..."
                        : "Search Flights"}
                    </button>

                  </form>

                  {searchError && (
                    <p className="error" role="alert">
                      {searchError}
                    </p>
                  )}

                </section>

                {/* FLIGHT RESULTS */}

                {searching && (
                  <div className="empty-state">
                    <span>✈️</span>
                    <h3>Searching for available flights...</h3>
                    <p>Please wait while we find flights for your journey.</p>
                  </div>
                )}

                {!searching && flights.length > 0 && (
                  <section className="results">

                    <div className="results-heading">
                      <div>
                        <span className="eyebrow">
                          SEARCH RESULTS
                        </span>

                        <h2>
                          Flights from {origin} to {destination}
                        </h2>

                        <p>
                          Travel date: {date}
                        </p>
                      </div>

                      <span className="flight-count">
                        {flights.length} flights found
                      </span>
                    </div>

                    {flights.map((flight, index) => {
                      const flightNumber = getFlightNumber(flight);
                      const airline = getAirlineName(flight);
                      const departure = getDepartureTime(flight);
                      const arrival = getArrivalTime(flight);

                      const originCity = getOriginCity(flight);
                      const destinationCity = getDestinationCity(flight);

                      const flightStatus = getFlightStatus(flight);

                      return (
                        <article
                          className="flight-card"
                          key={flight._uniqueId || `${flightNumber}-${index}`}
                        >

                          <div className="flight-top">

                            <strong>
                              ✈ VAAYU AIRLINES
                            </strong>

                            <span>
                              {flightNumber}
                            </span>

                          </div>

                          <div className="flight-details">
                            <span className="airline-name">
                              {airline}
                            </span>
                          </div>

                          {/* FLIGHT STATUS */}

                          <div className="flight-status-row">

                            <span>Flight Status</span>

                            <span
                              className={`flight-status ${getStatusClass(
                                flightStatus
                              )}`}
                            >
                              {flightStatus}
                            </span>

                          </div>

                          {/* FLIGHT ROUTE */}

                          <div className="flight-route">

                            <div className="route-location route-from">

                              <span className="route-label">
                                FROM
                              </span>

                              <h3>
                                {originCity}
                              </h3>

                              <p>
                                {getOriginAirport(flight)}
                              </p>

                              {getOriginCode(flight) && (
                                <span className="airport-code">
                                  {getOriginCode(flight)}
                                </span>
                              )}

                              <span className="route-time">
                                {formatTime(departure)}
                              </span>

                            </div>

                            <div className="route-icon">

                              <span>✈</span>

                              <div className="route-line"></div>

                              <span>→</span>

                            </div>

                            <div className="route-location route-to">

                              <span className="route-label">
                                TO
                              </span>

                              <h3>
                                {destinationCity}
                              </h3>

                              <p>
                                {getDestinationAirport(flight)}
                              </p>

                              {getDestinationCode(flight) && (
                                <span className="airport-code">
                                  {getDestinationCode(flight)}
                                </span>
                              )}

                              <span className="route-time">
                                {formatTime(arrival)}
                              </span>

                            </div>

                          </div>

                          <button
                            className="button primary"
                            type="button"
                            onClick={() => {
                              const flightMessage =
                                `I want to book flight ${flightNumber} from ${originCity} to ${destinationCity}. Airline: ${airline}.`;

                              goTo("booking");
                              sendChat(flightMessage);
                            }}
                          >
                            Continue to booking
                          </button>

                        </article>
                      );
                    })}

                  </section>
                )}

              </>
            )}

            {/* BOOKING PAGE */}

            {page === "booking" && (
              <div className="two-column">

                <section className="panel">

                  <div className="large-icon">🎫</div>

                  <h2>Book with VAAYU AI</h2>

                  <p className="muted">
                    Our assistant will guide you through flight
                    selection, passenger details and the booking process.
                  </p>

                  <ol className="steps">
                    <li>Choose your flight</li>
                    <li>Enter passenger details</li>
                    <li>Complete the payment steps</li>
                    <li>Receive your booking PNR</li>
                  </ol>

                  <button
                    className="button primary full"
                    onClick={() =>
                      sendChat("I want to book a flight.")
                    }
                  >
                    Start Booking
                  </button>

                </section>

                <ChatBox
                  messages={messages}
                  text={chatText}
                  setText={setChatText}
                  busy={chatBusy}
                  onSend={sendChat}
                />

              </div>
            )}

            {/* BOOKING HISTORY PAGE */}

            {page === "history" && (
              <div className="two-column">

                <section className="panel">

                  <div className="large-icon">🧳</div>

                  <h2>Find your booking</h2>

                  <p className="muted">
                    Enter the PNR shown in your confirmation email.
                  </p>

                  <form
                    className="stack-form"
                    onSubmit={lookupBooking}
                  >

                    <div className="field">

                      <label htmlFor="pnr">
                        BOOKING REFERENCE / PNR
                      </label>

                      <input
                        id="pnr"
                        value={pnr}
                        onChange={(e) =>
                          setPnr(e.target.value.toUpperCase())
                        }
                        placeholder="Enter your PNR"
                        required
                      />

                    </div>

                    <button
                      className="button primary"
                      type="submit"
                      disabled={checkingBooking}
                    >
                      {checkingBooking
                        ? "Checking..."
                        : "Find Booking"}
                    </button>

                  </form>

                  {bookingError && (
                    <p className="error">{bookingError}</p>
                  )}

                </section>

                <section className="panel booking-details">

                  {booking ? (
                    <>

                      <span className="eyebrow">
                        BOOKING DETAILS
                      </span>

                      <h2>PNR: {booking.pnr || pnr}</h2>

                      <p>
                        <b>Passenger:</b>{" "}
                        {booking.passenger_name ||
                          booking.name ||
                          booking.customer ||
                          "Not available"}
                      </p>

                      <p>
                        <b>Flight:</b>{" "}
                        {booking.flight_number ||
                          booking.flight ||
                          "Not available"}
                      </p>

                      <p>
                        <b>From:</b>{" "}
                        {booking.origin ||
                          booking.from ||
                          "Not available"}
                      </p>

                      <p>
                        <b>To:</b>{" "}
                        {booking.destination ||
                          booking.to ||
                          "Not available"}
                      </p>

                      <p>
                        <b>Status:</b>{" "}
                        {booking.status ||
                          booking.booking_status ||
                          "Not available"}
                      </p>

                    </>
                  ) : (
                    <div className="empty-state">

                      <span>🎟️</span>

                      <h3>Your booking will appear here</h3>

                      <p>
                        Search with your PNR to view its details.
                      </p>

                    </div>
                  )}

                </section>

              </div>
            )}

            {/* MY TICKETS PAGE */}

            {page === "tickets" && (
              <>
                <section className="panel tickets-search-panel">
                  <form
                    className="tickets-search-form"
                    onSubmit={(event) => {
                      event.preventDefault();
                      loadMyTickets();
                    }}
                  >
                    <div className="field">
                      <label htmlFor="ticket-email">BOOKING EMAIL ADDRESS</label>
                      <input
                        id="ticket-email"
                        type="email"
                        value={ticketEmail}
                        onChange={(event) => setTicketEmail(event.target.value)}
                        placeholder="Enter the email used for booking"
                        required
                      />
                    </div>

                    <div className="field">
                      <label htmlFor="ticket-phone">BOOKING PHONE NUMBER</label>
                      <input
                        id="ticket-phone"
                        type="tel"
                        value={ticketPhone}
                        onChange={(event) => setTicketPhone(event.target.value)}
                        placeholder="Enter the phone used for booking"
                        required
                      />
                    </div>

                    <button className="button primary" type="submit" disabled={ticketsLoading}>
                      {ticketsLoading ? "Finding Tickets..." : "Find My Tickets"}
                    </button>
                  </form>

                  {ticketsError && <p className="error" role="alert">{ticketsError}</p>}
                </section>

                {tickets.length > 0 && (
                  <section className="tickets-results">
                    <div className="results-heading">
                      <div>
                        <span className="eyebrow">YOUR RESERVATIONS</span>
                        <h2>My Flight Tickets</h2>
                      </div>
                      <span className="flight-count">{tickets.length} ticket{tickets.length === 1 ? "" : "s"}</span>
                    </div>

                    {tickets.map((ticket) => {
                      const status = ticket.booking_status || "Confirmed";
                      const statusClass = status.toLowerCase() === "cancelled"
                        ? "ticket-status-cancelled"
                        : "ticket-status-confirmed";

                      return (
                        <article className="ticket-card" id={`ticket-${ticket.booking_id}`} key={ticket.booking_id}>
                          <div className="ticket-header">
                            <div className="ticket-brand">
                              <span className="ticket-plane">✈</span>
                              <span>VAAYU AIRLINES</span>
                            </div>
                            <span className={`ticket-status ${statusClass}`}>{status}</span>
                          </div>

                          <div className="ticket-route">
                            <div>
                              <span className="ticket-label">FROM</span>
                              <h2>{ticket.origin || "Not available"}</h2>
                            </div>
                            <span className="ticket-route-symbol">✈ →</span>
                            <div className="ticket-destination">
                              <span className="ticket-label">TO</span>
                              <h2>{ticket.destination || "Not available"}</h2>
                            </div>
                          </div>

                          <div className="ticket-divider" />

                          <div className="ticket-grid">
                            <div className="ticket-field">
                              <span className="ticket-label">PASSENGER</span>
                              <strong className="ticket-value">{ticket.passenger_name || "Not available"}</strong>
                            </div>
                            <div className="ticket-field">
                              <span className="ticket-label">PNR</span>
                              <strong className="ticket-value ticket-pnr">{ticket.pnr || "Not available"}</strong>
                            </div>
                            <div className="ticket-field">
                              <span className="ticket-label">FLIGHT NUMBER</span>
                              <strong className="ticket-value">{ticket.flight_number || "Not available"}</strong>
                            </div>
                            <div className="ticket-field">
                              <span className="ticket-label">TRAVEL DATE</span>
                              <strong className="ticket-value">
                                {ticket.departure_time
                                  ? new Date(ticket.departure_time).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" })
                                  : "Not available"}
                              </strong>
                            </div>
                            <div className="ticket-field">
                              <span className="ticket-label">DEPARTURE</span>
                              <strong className="ticket-value">{ticket.departure_time ? formatTime(ticket.departure_time) : "Not available"}</strong>
                            </div>
                            <div className="ticket-field">
                              <span className="ticket-label">ARRIVAL</span>
                              <strong className="ticket-value">{ticket.arrival_time ? formatTime(ticket.arrival_time) : "Not available"}</strong>
                            </div>
                          </div>

                          <div className="ticket-divider" />

                          <div className="ticket-footer">
                            <span>Booking confirmation · VAAYU AIRLINES</span>
                            <span className="ticket-stamp">VAAYU TICKET</span>
                          </div>

                          <div className="ticket-actions no-print">
                            <button className="button primary" type="button" onClick={() => printTicket(ticket.booking_id)}>
                              Print / Download Ticket
                            </button>
                          </div>
                        </article>
                      );
                    })}
                  </section>
                )}

                {ticketsSearched && tickets.length === 0 && !ticketsLoading && (
                  <section className="panel empty-state">
                    <span>🎟️</span>
                    <h3>No tickets found</h3>
                    <p>Check that you entered the same email address and phone number used when booking.</p>
                  </section>
                )}
              </>
            )}

            {/* DESTINATIONS PAGE */}

            {page === "destinations" && (
              <div className="destination-grid all-destinations">

                {destinations.map((place) => (
                  <button
                    className="destination-card"
                    key={place.name}
                    onClick={() =>
                      chooseDestination(place.name)
                    }
                  >
                    <span className="destination-emoji">
                      {place.emoji}
                    </span>

                    <strong>{place.name}</strong>

                    <small>{place.detail}</small>

                    <span className="text-button">
                      Search flights →
                    </span>
                  </button>
                ))}

              </div>
            )}

            {/* AI ASSISTANT PAGE */}

            {page === "assistant" && (
              <div className="assistant-wrap">

                <ChatBox
                  messages={messages}
                  text={chatText}
                  setText={setChatText}
                  busy={chatBusy}
                  onSend={sendChat}
                />

              </div>
            )}

          </section>
        )}

      </main>

      {/* FOOTER */}

      <footer className="footer">

        <div className="footer-brand">

          <img
            src="/vaayu-logo.png"
            alt="VAAYU Logo"
          />

          <span>VAAYU AIRLINES</span>

        </div>

        <span>
          Making every journey simple and comfortable.
        </span>

        <small>
          © {new Date().getFullYear()} VAAYU AIRLINES
        </small>

      </footer>

    </div>
  );
}

// ==========================================
// CHAT BOX COMPONENT
// ==========================================

function ChatBox({
  messages,
  text,
  setText,
  busy,
  onSend,
}) {
  return (
    <section className="panel chat-panel">

      <div className="chat-heading">

        <span className="chat-icon">✦</span>

        <div>
          <strong>VAAYU AI Assistant</strong>
          <small>Here to help with your journey</small>
        </div>

      </div>

      <div className="chat-messages">

        {messages.map((message, index) => (
          <div
            key={index}
            className={`chat-message ${message.role}`}
          >
            {message.text}
          </div>
        ))}

        {busy && (
          <div className="chat-message assistant">
            VAAYU AI is typing...
          </div>
        )}

      </div>

      <div className="suggestions">

        <button
          type="button"
          onClick={() =>
            onSend("Search flights from Hyderabad to Mumbai")
          }
        >
          Search flights
        </button>

        <button
          type="button"
          onClick={() =>
            onSend("I want to book a flight")
          }
        >
          Book a flight
        </button>

        <button
          type="button"
          onClick={() =>
            onSend("How can I check my booking?")
          }
        >
          Check booking
        </button>

      </div>

      <form
        className="chat-input"
        onSubmit={(event) => {
          event.preventDefault();
          onSend();
        }}
      >

        <input
          value={text}
          onChange={(event) =>
            setText(event.target.value)
          }
          placeholder="Type your message..."
          disabled={busy}
        />

        <button
          type="submit"
          disabled={!text.trim() || busy}
        >
          Send
        </button>

      </form>

    </section>
  );
}
