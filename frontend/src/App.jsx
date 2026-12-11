
import React, { useRef, useState } from "react";
import "./App.css";

const API_BASE = "https://vaayu-airlines.onrender.com";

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

const calendarNavStyle = {
  minWidth: "30px", minHeight: "30px", border: "1px solid #e2e8f0", borderRadius: "7px",
  background: "#f8fafc", color: "#172033", cursor: "pointer", fontSize: "18px", lineHeight: 1
};

export default function App() {
  const [page, setPage] = useState("home");

  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [date, setDate] = useState("");
  const [dateInput, setDateInput] = useState("");
  const [calendarOpen, setCalendarOpen] = useState(false);
  const calendarTouchStartX = useRef(null);
  const calendarTouchStartY = useRef(null);
  const [calendarMonth, setCalendarMonth] = useState(() => {
    const today = new Date();
    return new Date(today.getFullYear(), today.getMonth(), 1);
  });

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
    const nestedFlight = flight?.flight;
    return (
      flight?.flight_number ||
      flight?.flight_iata ||
      (typeof nestedFlight === "object" ? nestedFlight?.iata || nestedFlight?.number : nestedFlight) ||
      flight?.number ||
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
    if (flight.is_demo === true || flight.is_demo === 1) {
      return "Demo Schedule";
    }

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

    // Keep the displayed date as DD-MM-YYYY, but always send ISO YYYY-MM-DD to Flask.
    const displayDateMatch = dateInput.trim().match(/^(\d{2})-(\d{2})-(\d{4})$/);
    const selectedDateISO = displayDateMatch
      ? `${displayDateMatch[3]}-${displayDateMatch[2]}-${displayDateMatch[1]}`
      : date;

    if (dateInput.trim() && !displayDateMatch && !/^\d{4}-\d{2}-\d{2}$/.test(date)) {
      setSearchError("Please select a valid travel date from the calendar.");
      return;
    }

    if (!fromCity || !toCity || !selectedDateISO) {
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

    const selectedDate = new Date(`${selectedDateISO}T00:00:00`);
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
        date: selectedDateISO,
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

      flightList = flightList.filter(
        (item) => item && typeof item === "object" && !Array.isArray(item)
      );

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

    const printWindow = window.open("", "_blank", "width=1100,height=800");
    if (!printWindow) {
      setTicketsError("Please allow pop-ups to print your ticket.");
      return;
    }

    const ticketMarkup = ticketElement.cloneNode(true);
    const actions = ticketMarkup.querySelector(".ticket-actions");
    if (actions) actions.remove();

    printWindow.document.write(`
      <!doctype html>
      <html>
        <head>
          <title>VAAYU AIRLINES Boarding Pass</title>
          <meta name="viewport" content="width=device-width, initial-scale=1" />
          <style>
            * { box-sizing: border-box; }
            body { margin: 0; padding: 28px; background: #f4e5cc; font-family: Arial, sans-serif; color: #172b4d; }
            .boarding-pass { position: relative; display: grid; grid-template-columns: minmax(0, 2.15fr) minmax(230px, .85fr); max-width: 1050px; margin: 20px auto; overflow: hidden; border: 1px solid #d6bd7a; border-radius: 22px; background: #fffdfa; box-shadow: 0 16px 40px rgba(73, 51, 18, .14); }
            .boarding-main { min-width: 0; padding: 28px 34px 22px; }
            .boarding-stub { min-width: 0; padding: 28px 24px 22px; border-left: 2px dashed #c7a85b; background: #fffefa; }
            .boarding-topline,.boarding-title-row,.boarding-passenger-row,.boarding-route,.boarding-details,.boarding-bottomline { display:flex; justify-content:space-between; gap:18px; }
            .boarding-topline { align-items:center; }
            .boarding-brand,.stub-brand { color:#a98a3e; font-weight:900; letter-spacing:.8px; }
            .ticket-plane,.stub-brand span { font-size:24px; }
            .ticket-status { padding:7px 13px; border-radius:30px; font-size:11px; font-weight:800; text-transform:uppercase; }
            .ticket-status-confirmed { color:#18764b; background:#e4f5e9; }
            .ticket-status-cancelled { color:#a52b2b; background:#fce8e8; }
            .boarding-title-row { align-items:center; margin:20px 0 22px; border-bottom:1px solid #dfd0a6; padding-bottom:14px; }
            .boarding-title-row h2 { margin:0; color:#b2944b; font: bold 30px Georgia,serif; letter-spacing:2px; }
            .boarding-kicker,.ticket-label,.boarding-bottomline,.stub-caption,.stub-info-grid span,.stub-route div span { color:#a18b53; font-size:10px; font-weight:700; letter-spacing:1px; }
            .boarding-passenger-row { align-items:end; margin-bottom:24px; }
            .boarding-field { display:grid; gap:6px; }
            .ticket-value { color:#1b2c4b; font-size:14px; font-weight:800; }
            .boarding-class { color:#ad914b; font: bold 22px Georgia,serif; }
            .boarding-route { align-items:center; gap:12px; padding:10px 0 24px; }
            .boarding-airport { display:grid; gap:7px; min-width:0; }
            .boarding-airport-to { text-align:right; }
            .boarding-city { color:#1b2c4b; font-size:clamp(23px,3vw,36px); font-weight:900; overflow-wrap:anywhere; }
            .boarding-code { color:#a78a43; font-size:12px; font-weight:800; letter-spacing:2px; }
            .boarding-flight-path { display:flex; align-items:center; flex:1; min-width:55px; color:#c5a451; }
            .boarding-route-dot { width:9px; height:9px; border-radius:50%; background:#c5a451; }
            .boarding-route-line { flex:1; border-top:2px dashed #c5a451; }
            .boarding-route-plane { padding:0 8px; font-size:26px; transform:rotate(0deg); }
            .boarding-details { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; border-top:1px solid #dfd0a6; padding:18px 0; }
            .boarding-detail { display:grid; gap:7px; min-width:0; }
            .boarding-detail strong { color:#1b2c4b; font-size:13px; overflow-wrap:anywhere; }
            .boarding-pnr { letter-spacing:2px; }
            .boarding-bottomline { justify-content:space-between; border-top:1px solid #dfd0a6; padding-top:14px; color:#8d8b83; font-size:9px; }
            .stub-brand { display:flex; align-items:center; gap:8px; font-size:13px; }
            .stub-caption { display:block; margin:25px 0 8px; }
            .stub-passenger { display:block; color:#1b2c4b; font-size:18px; text-transform:uppercase; }
            .stub-route { display:flex; justify-content:space-between; align-items:center; gap:8px; margin:24px 0; }
            .stub-route div { display:grid; gap:5px; }
            .stub-route div strong { color:#1b2c4b; font-size:23px; }
            .stub-plane { color:#c5a451; font-size:23px; }
            .stub-info-grid { display:grid; grid-template-columns:1fr 1fr; gap:16px 10px; }
            .stub-info-grid div { display:grid; gap:5px; min-width:0; }
            .stub-info-grid strong { color:#1b2c4b; font-size:12px; overflow-wrap:anywhere; }
            .ticket-barcode { height:48px; margin-top:25px; background:repeating-linear-gradient(90deg,#1c2e4d 0 3px,transparent 3px 6px,#1c2e4d 6px 8px,transparent 8px 12px,#1c2e4d 12px 17px,transparent 17px 20px); }
            .stub-number { display:block; margin-top:7px; text-align:center; color:#1c2e4d; font-size:10px; letter-spacing:2px; }
            @page { size: A4 landscape; margin: 10mm; }
            @media print { body { padding:0; background:#fff; -webkit-print-color-adjust:exact; print-color-adjust:exact; } .boarding-pass { margin:0 auto; box-shadow:none; break-inside:avoid; } }
            @media (max-width:700px) { body { padding:10px; } .boarding-pass { grid-template-columns:1fr; } .boarding-stub { border-left:0; border-top:2px dashed #c7a85b; } .boarding-details { grid-template-columns:1fr 1fr; } .boarding-title-row h2 { font-size:21px; } }
          </style>
        </head>
        <body>${ticketMarkup.outerHTML}</body>
      </html>
    `);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
  }

  // ==========================================
  // AI CHAT
  // ==========================================

  async function sendChat(message = chatText, selectedFlight = null) {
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
          selected_flight: selectedFlight,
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
    } catch (error) {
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
    setDateInput("");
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

                    <div className="field autocomplete-field" style={{ position: "relative" }}>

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

                      <button
                        type="button"
                        aria-label="Swap departure and destination cities"
                        title="Swap FROM and TO"
                        onClick={() => {
                          setOrigin(destination);
                          setDestination(origin);
                          setOriginSuggestions([]);
                          setDestinationSuggestions([]);
                          setFlights([]);
                          setSearchError("");
                        }}
                        style={{
                          position: "absolute",
                          right: "-37px",
                          top: "calc(50% + 18px)",
                          transform: "translateY(-50%)",
                          zIndex: 10,
                          width: "36px",
                          minWidth: "36px",
                          height: "36px",
                          borderRadius: "50%",
                          border: "1px solid #cbd5e1",
                          background: "#ffffff",
                          color: "#1769aa",
                          fontSize: "21px",
                          fontWeight: 700,
                          cursor: "pointer",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          boxShadow: "0 2px 8px rgba(15, 23, 42, 0.12)"
                        }}
                      >
                        ⇄
                      </button>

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

                    <div className="field autocomplete-field" style={{ marginLeft: "22px", minWidth: 0 }}>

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
                      <label htmlFor="travel-date">TRAVEL DATE</label>

                      <div style={{ position: "relative", width: "100%" }}>
                        <button
                          id="travel-date"
                          type="button"
                          onClick={() => setCalendarOpen((open) => !open)}
                          aria-haspopup="dialog"
                          aria-expanded={calendarOpen}
                          style={{
                            display: "flex", alignItems: "center", justifyContent: "space-between",
                            width: "100%", minHeight: "58px", padding: "0 16px",
                            border: "1px solid #cbd5e1", borderRadius: "10px", background: "#fff",
                            color: date ? "#172033" : "#64748b", cursor: "pointer", fontSize: "16px",
                            textAlign: "left"
                          }}
                        >
                          <span>{dateInput || "Click to select travel date"}</span>
                          <span aria-hidden="true" style={{ fontSize: "21px" }}>📅</span>
                        </button>

                        {calendarOpen && (() => {
                          const year = calendarMonth.getFullYear();
                          const month = calendarMonth.getMonth();
                          const firstWeekday = new Date(year, month, 1).getDay();
                          const daysInMonth = new Date(year, month + 1, 0).getDate();
                          const today = new Date();
                          today.setHours(0, 0, 0, 0);
                          const cells = [...Array(firstWeekday).fill(null), ...Array.from({ length: daysInMonth }, (_, i) => i + 1)];
                          while (cells.length % 7 !== 0) cells.push(null);
                          const monthLabel = calendarMonth.toLocaleDateString("en-IN", { month: "long", year: "numeric" });
                          const changeMonth = (amount) => setCalendarMonth(new Date(year, month + amount, 1));
                          const changeYear = (amount) => setCalendarMonth(new Date(year + amount, month, 1));

                          return (
                            <div role="dialog" aria-label="Choose travel date" style={{
                              position: "absolute", top: "calc(100% + 8px)", left: 0, zIndex: 9999,
                              width: "min(340px, 92vw)", padding: "14px", background: "#fff",
                              border: "1px solid #d7dee8", borderRadius: "14px",
                              boxShadow: "0 12px 32px rgba(15, 23, 42, 0.18)",
                              touchAction: "pan-y", userSelect: "none"
                            }}
                              onTouchStart={(event) => {
                                const touch = event.touches[0];
                                calendarTouchStartX.current = touch.clientX;
                                calendarTouchStartY.current = touch.clientY;
                              }}
                              onTouchEnd={(event) => {
                                if (calendarTouchStartX.current === null || calendarTouchStartY.current === null) return;
                                const touch = event.changedTouches[0];
                                const deltaX = touch.clientX - calendarTouchStartX.current;
                                const deltaY = touch.clientY - calendarTouchStartY.current;
                                if (Math.abs(deltaX) > 45 && Math.abs(deltaX) > Math.abs(deltaY) * 1.2) {
                                  setCalendarMonth((current) => new Date(current.getFullYear(), current.getMonth() + (deltaX < 0 ? 1 : -1), 1));
                                }
                                calendarTouchStartX.current = null;
                                calendarTouchStartY.current = null;
                              }}
                              onTouchCancel={() => {
                                calendarTouchStartX.current = null;
                                calendarTouchStartY.current = null;
                              }}
                            >
                              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "5px", marginBottom: "12px" }}>
                                <button type="button" onClick={() => changeYear(-1)} aria-label="Previous year" style={calendarNavStyle}>«</button>
                                <button type="button" onClick={() => changeMonth(-1)} aria-label="Previous month" style={calendarNavStyle}>‹</button>
                                <strong style={{ flex: 1, textAlign: "center", color: "#172033", fontSize: "15px" }}>{monthLabel}</strong>
                                <button type="button" onClick={() => changeMonth(1)} aria-label="Next month" style={calendarNavStyle}>›</button>
                                <button type="button" onClick={() => changeYear(1)} aria-label="Next year" style={calendarNavStyle}>»</button>
                              </div>
                              <div style={{ display: "grid", gridTemplateColumns: "repeat(7, 1fr)", gap: "4px", textAlign: "center" }}>
                                {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((day) => (
                                  <span key={day} style={{ padding: "6px 0", color: "#64748b", fontSize: "12px", fontWeight: 700 }}>{day}</span>
                                ))}
                                {cells.map((day, index) => {
                                  if (!day) return <span key={`blank-${index}`} />;
                                  const cellDate = new Date(year, month, day);
                                  const disabled = cellDate < today;
                                  const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
                                  const selected = date === iso;
                                  return (
                                    <button key={iso} type="button" disabled={disabled}
                                      onClick={() => {
                                        setDate(iso);
                                        setDateInput(`${String(day).padStart(2, "0")}-${String(month + 1).padStart(2, "0")}-${year}`);
                                        setCalendarOpen(false);
                                        setFlights([]);
                                        setSearchError("");
                                      }}
                                      style={{
                                        minHeight: "34px", border: selected ? "1px solid #2563eb" : "1px solid transparent",
                                        borderRadius: "8px", background: selected ? "#2563eb" : "transparent",
                                        color: selected ? "#fff" : disabled ? "#cbd5e1" : "#172033",
                                        cursor: disabled ? "not-allowed" : "pointer", fontWeight: selected ? 700 : 500
                                      }}
                                    >{day}</button>
                                  );
                                })}
                              </div>
                              <div style={{ display: "flex", justifyContent: "space-between", marginTop: "12px" }}>
                                <button type="button" onClick={() => { const now = new Date(); setCalendarMonth(new Date(now.getFullYear(), now.getMonth(), 1)); }} style={{ ...calendarNavStyle, padding: "6px 10px" }}>Today</button>
                                <button type="button" onClick={() => setCalendarOpen(false)} style={{ ...calendarNavStyle, padding: "6px 10px" }}>Close</button>
                              </div>
                            </div>
                          );
                        })()}
                      </div>
                      <input type="hidden" name="travel_date" value={date} required />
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
                          Travel date: {dateInput}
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

                          {flight.is_demo === true || flight.is_demo === 1 ? (
                            <div
                              role="note"
                              style={{
                                margin: "10px 0",
                                padding: "9px 12px",
                                borderRadius: "8px",
                                background: "#fff4d6",
                                color: "#7a4b00",
                                fontSize: "13px",
                                fontWeight: 700,
                              }}
                            >
                              DEMO FLIGHT — SIMULATED SCHEDULE ONLY. NOT REAL AIRLINE AVAILABILITY.
                            </div>
                          ) : null}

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
                              sendChat(flightMessage, flight);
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
                      const travelDate = ticket.departure_time
                        ? new Date(ticket.departure_time).toLocaleDateString("en-IN", {
                            day: "2-digit",
                            month: "short",
                            year: "numeric",
                          })
                        : "Not available";
                      const originCode = ticket.origin_iata || ticket.origin_code || "";
                      const destinationCode = ticket.destination_iata || ticket.destination_code || "";

                      return (
                        <article className="ticket-card boarding-pass" id={`ticket-${ticket.booking_id}`} key={ticket.booking_id}>
                          <div className="boarding-main">
                            <div className="boarding-topline">
                              <div className="ticket-brand boarding-brand">
                                <span className="ticket-plane">✈</span>
                                <span>VAAYU AIRLINES</span>
                              </div>
                              <span className={`ticket-status ${statusClass}`}>{status}</span>
                            </div>

                            <div className="boarding-title-row">
                              <span className="boarding-kicker">YOUR JOURNEY BEGINS HERE</span>
                              <h2>BOARDING PASS</h2>
                            </div>

                            <div className="boarding-passenger-row">
                              <div className="boarding-field">
                                <span className="ticket-label">PASSENGER</span>
                                <strong className="ticket-value">{ticket.passenger_name || "Not available"}</strong>
                              </div>
                              <div className="boarding-field">
                                <span className="ticket-label">TRAVEL DATE</span>
                                <strong className="ticket-value">{travelDate}</strong>
                              </div>
                              <div className="boarding-class">VAAYU CLASS</div>
                            </div>

                            <div className="boarding-route">
                              <div className="boarding-airport">
                                <span className="ticket-label">FROM</span>
                                <strong className="boarding-city">{ticket.origin || "Not available"}</strong>
                                {originCode && <span className="boarding-code">{originCode}</span>}
                              </div>
                              <div className="boarding-flight-path" aria-hidden="true">
                                <span className="boarding-route-dot" />
                                <span className="boarding-route-line" />
                                <span className="boarding-route-plane">✈</span>
                                <span className="boarding-route-line" />
                                <span className="boarding-route-dot" />
                              </div>
                              <div className="boarding-airport boarding-airport-to">
                                <span className="ticket-label">TO</span>
                                <strong className="boarding-city">{ticket.destination || "Not available"}</strong>
                                {destinationCode && <span className="boarding-code">{destinationCode}</span>}
                              </div>
                            </div>

                            <div className="boarding-details">
                              <div className="boarding-detail">
                                <span className="ticket-label">FLIGHT</span>
                                <strong>{ticket.flight_number || "Not available"}</strong>
                              </div>
                              <div className="boarding-detail">
                                <span className="ticket-label">PNR</span>
                                <strong className="boarding-pnr">{ticket.pnr || "Not available"}</strong>
                              </div>
                              <div className="boarding-detail">
                                <span className="ticket-label">DEPARTURE</span>
                                <strong>{ticket.departure_time ? formatTime(ticket.departure_time) : "Not available"}</strong>
                              </div>
                              <div className="boarding-detail">
                                <span className="ticket-label">ARRIVAL</span>
                                <strong>{ticket.arrival_time ? formatTime(ticket.arrival_time) : "Not available"}</strong>
                              </div>
                            </div>

                            <div className="boarding-bottomline">
                              <span>PLEASE KEEP THIS TICKET FOR YOUR JOURNEY</span>
                              <span>BOOKING ID · {ticket.booking_id || "—"}</span>
                            </div>
                          </div>

                          <aside className="boarding-stub">
                            <div className="stub-brand"><span>✈</span> VAAYU AIRLINES</div>
                            <span className="stub-caption">PASSENGER COPY</span>
                            <strong className="stub-passenger">{ticket.passenger_name || "Not available"}</strong>
                            <div className="stub-route">
                              <div><span>FROM</span><strong>{originCode || (ticket.origin || "N/A").slice(0, 3).toUpperCase()}</strong></div>
                              <span className="stub-plane">✈</span>
                              <div><span>TO</span><strong>{destinationCode || (ticket.destination || "N/A").slice(0, 3).toUpperCase()}</strong></div>
                            </div>
                            <div className="stub-info-grid">
                              <div><span>DATE</span><strong>{travelDate}</strong></div>
                              <div><span>FLIGHT</span><strong>{ticket.flight_number || "—"}</strong></div>
                              <div><span>PNR</span><strong>{ticket.pnr || "—"}</strong></div>
                              <div><span>STATUS</span><strong>{status}</strong></div>
                            </div>
                            <div className="ticket-barcode" aria-label="Decorative ticket barcode" />
                            <small className="stub-number">{ticket.pnr || ticket.booking_id || "VAAYU TICKET"}</small>
                          </aside>

                          <div className="ticket-actions no-print">
                            <button className="button primary boarding-print-button" type="button" onClick={() => printTicket(ticket.booking_id)}>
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
            className="footer-logo"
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
