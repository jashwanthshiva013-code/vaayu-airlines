
import { useState, useEffect, useRef } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:5000";

function App() {
  // ============================================================
  // STATES
  // ============================================================

  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [date, setDate] = useState("");

  // Selected airport objects
  const [selectedOrigin, setSelectedOrigin] = useState(null);
  const [selectedDestination, setSelectedDestination] = useState(null);

  // Airport suggestions
  const [fromSuggestions, setFromSuggestions] = useState([]);
  const [toSuggestions, setToSuggestions] = useState([]);

  const [showFromSuggestions, setShowFromSuggestions] = useState(false);
  const [showToSuggestions, setShowToSuggestions] = useState(false);

  const [loadingFrom, setLoadingFrom] = useState(false);
  const [loadingTo, setLoadingTo] = useState(false);

  // Flights
  const [flights, setFlights] = useState([]);
  const [loadingFlights, setLoadingFlights] = useState(false);
  const [flightError, setFlightError] = useState("");

  // AI Chat
  const [showChat, setShowChat] = useState(false);
  const [message, setMessage] = useState("");
  const [chatMessages, setChatMessages] = useState([]);
  const [sendingMessage, setSendingMessage] = useState(false);

  const chatBodyRef = useRef(null);

  // ============================================================
  // AIRPORT AUTOCOMPLETE - FROM
  // ============================================================

  useEffect(() => {
    if (selectedOrigin || !from.trim()) {
      setFromSuggestions([]);
      setShowFromSuggestions(false);
      return;
    }

    const controller = new AbortController();

    const timer = setTimeout(async () => {
      try {
        setLoadingFrom(true);

        const response = await fetch(
          `${API_BASE}/api/airports?q=${encodeURIComponent(from.trim())}`,
          { signal: controller.signal }
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error("Unable to load origin airports.");
        }

        setFromSuggestions(Array.isArray(data) ? data : []);
        setShowFromSuggestions(true);
      } catch (error) {
        if (error.name !== "AbortError") {
          console.error("Origin autocomplete error:", error);
          setFromSuggestions([]);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoadingFrom(false);
        }
      }
    }, 250);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [from, selectedOrigin]);

  // ============================================================
  // AIRPORT AUTOCOMPLETE - TO
  // ============================================================

  useEffect(() => {
    if (selectedDestination || !to.trim()) {
      setToSuggestions([]);
      setShowToSuggestions(false);
      return;
    }

    const controller = new AbortController();

    const timer = setTimeout(async () => {
      try {
        setLoadingTo(true);

        const response = await fetch(
          `${API_BASE}/api/airports?q=${encodeURIComponent(to.trim())}`,
          { signal: controller.signal }
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error("Unable to load destination airports.");
        }

        setToSuggestions(Array.isArray(data) ? data : []);
        setShowToSuggestions(true);
      } catch (error) {
        if (error.name !== "AbortError") {
          console.error("Destination autocomplete error:", error);
          setToSuggestions([]);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoadingTo(false);
        }
      }
    }, 250);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [to, selectedDestination]);

  // ============================================================
  // SELECT AIRPORT
  // ============================================================

  const selectOrigin = (airport) => {
    setSelectedOrigin(airport);
    setFrom(`${airport.city || airport.name} (${airport.iata})`);
    setFromSuggestions([]);
    setShowFromSuggestions(false);
    setFlights([]);
    setFlightError("");
  };

  const selectDestination = (airport) => {
    setSelectedDestination(airport);
    setTo(`${airport.city || airport.name} (${airport.iata})`);
    setToSuggestions([]);
    setShowToSuggestions(false);
    setFlights([]);
    setFlightError("");
  };

  // ============================================================
  // AUTO SCROLL CHAT
  // ============================================================

  useEffect(() => {
    if (chatBodyRef.current) {
      chatBodyRef.current.scrollTop =
        chatBodyRef.current.scrollHeight;
    }
  }, [chatMessages, showChat]);

  // ============================================================
  // SWAP ORIGIN AND DESTINATION
  // ============================================================

  const swapLocations = () => {
    const oldFrom = from;
    const oldTo = to;

    const oldOrigin = selectedOrigin;
    const oldDestination = selectedDestination;

    setFrom(oldTo);
    setTo(oldFrom);

    setSelectedOrigin(oldDestination);
    setSelectedDestination(oldOrigin);

    setFromSuggestions([]);
    setToSuggestions([]);

    setShowFromSuggestions(false);
    setShowToSuggestions(false);

    setFlights([]);
    setFlightError("");
  };

  // ============================================================
  // SEARCH FLIGHTS
  // ============================================================

  const searchFlights = async () => {
    if (!from.trim() || !to.trim()) {
      alert("Please enter both origin and destination.");
      return;
    }

    const originCode = selectedOrigin?.iata || from.trim();
    const destinationCode =
      selectedDestination?.iata || to.trim();

    if (originCode.toUpperCase() === destinationCode.toUpperCase()) {
      alert("Origin and destination cannot be the same airport.");
      return;
    }

    if (!date) {
      alert("Please select your travel date.");
      return;
    }

    setShowFromSuggestions(false);
    setShowToSuggestions(false);

    setLoadingFlights(true);
    setFlights([]);
    setFlightError("");

    try {
      const params = new URLSearchParams({
        origin: originCode,
        destination: destinationCode,
        date: date,
      });

      const response = await fetch(
        `${API_BASE}/search-flights?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Flight search failed.");
      }

      if (!Array.isArray(data)) {
        throw new Error(data.error || "Invalid flight data received.");
      }

      console.log("Flights received from backend:", data);

      const matchingFlights = data.filter((flight) => {
        if (!flight.departure_time) {
          return false;
        }

        const departureDate = String(
          flight.departure_time
        ).slice(0, 10);

        return departureDate === date;
      });

      console.log(
        "Flights matching selected date:",
        matchingFlights
      );

      setFlights(matchingFlights);

      if (matchingFlights.length === 0) {
        setFlightError(
          `No flights were returned for ${from} to ${to} on ${date}.`
        );
      }
    } catch (error) {
      console.error("Flight search error:", error);

      setFlights([]);
      setFlightError(
        error.message || "Unable to connect to the airline server."
      );
    } finally {
      setLoadingFlights(false);
    }
  };

  // ============================================================
  // SEND MESSAGE TO AI
  // ============================================================

  const sendMessage = async (customMessage) => {
    const userMessage = (
      customMessage !== undefined ? customMessage : message
    ).trim();

    if (!userMessage || sendingMessage) {
      return;
    }

    setShowChat(true);
    setSendingMessage(true);

    setChatMessages((previous) => [
      ...previous,
      { sender: "user", text: userMessage },
    ]);

    setMessage("");

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: userMessage,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "AI server error.");
      }

      setChatMessages((previous) => [
        ...previous,
        {
          sender: "ai",
          text: data.reply || "Sorry, I could not understand that.",
        },
      ]);
    } catch (error) {
      console.error("AI assistant error:", error);

      setChatMessages((previous) => [
        ...previous,
        {
          sender: "ai",
          text: "Unable to connect to the AI assistant. Please try again.",
        },
      ]);
    } finally {
      setSendingMessage(false);
    }
  };

  // ============================================================
  // BOOK FLIGHT
  // ============================================================

  const bookFlight = (flight) => {
    const bookingMessage =
      `I want to book flight ${flight.flight_number} from ${from} to ${to}`;

    sendMessage(bookingMessage);
  };

  // ============================================================
  // FORMAT DATE AND TIME
  // ============================================================

  const formatDateTime = (value) => {
    if (!value) {
      return "Time unavailable";
    }

    const parsedDate = new Date(value);

    if (Number.isNaN(parsedDate.getTime())) {
      return value;
    }

    return parsedDate.toLocaleString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    });
  };

  // ============================================================
  // AIRPORT DISPLAY HELPERS
  // ============================================================

  const getAirportCode = (flight, type) => {
    if (type === "departure") {
      return (
        flight.origin_iata ||
        flight.origin_city ||
        flight.origin ||
        "Source unavailable"
      ).toUpperCase();
    }

    return (
      flight.destination_iata ||
      flight.destination_city ||
      flight.destination ||
      "Destination unavailable"
    ).toUpperCase();
  };

  const getAirportName = (flight, type) => {
    if (type === "departure") {
      return (
        flight.origin_airport ||
        flight.origin_airport_name ||
        "Airport information unavailable"
      );
    }

    return (
      flight.destination_airport ||
      flight.destination_airport_name ||
      "Airport information unavailable"
    );
  };

  const getAirportLocation = (flight, type) => {
    const city =
      type === "departure"
        ? flight.origin_city
        : flight.destination_city;

    const state =
      type === "departure"
        ? flight.origin_state
        : flight.destination_state;

    const country =
      type === "departure"
        ? flight.origin_country
        : flight.destination_country;

    return [city, state, country].filter(Boolean).join(", ");
  };

  // ============================================================
  // AIRPORT SUGGESTION DROPDOWN
  // ============================================================

  const renderAirportSuggestions = (
    suggestions,
    visible,
    loading,
    onSelect
  ) => {
    if (!visible) return null;

    return (
      <div className="airport-suggestions">
        {loading && (
          <div className="airport-suggestion-message">
            Searching airports...
          </div>
        )}

        {!loading && suggestions.length === 0 && (
          <div className="airport-suggestion-message">
            No matching airports found.
          </div>
        )}

        {!loading &&
          suggestions.map((airport, index) => (
            <button
              type="button"
              className="airport-suggestion-item"
              key={`${airport.iata}-${index}`}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => onSelect(airport)}
            >
              <span className="airport-suggestion-icon">✈</span>

              <span className="airport-suggestion-details">
                <strong>
                  {airport.city || airport.name} ({airport.iata})
                </strong>

                <small>{airport.name}</small>

                <small>
                  {[airport.state, airport.country]
                    .filter(Boolean)
                    .join(", ")}
                </small>
              </span>

              <span className="airport-suggestion-code">
                {airport.iata}
              </span>
            </button>
          ))}
      </div>
    );
  };

  // ============================================================
  // RETURN
  // ============================================================

  return (
    <div className="airline-app">

      {/* NAVBAR */}

      <nav className="navbar">
        <div className="logo">✈ VAAYU</div>

        <div className="nav-links">
          <a href="#home">Home</a>
          <a href="#flights">Flights</a>
          <a href="#book">Book</a>
          <a href="#booking">My Booking</a>

          <button
            type="button"
            className="nav-ai-button"
            onClick={() => setShowChat(true)}
          >
            ✨ AI
          </button>
        </div>
      </nav>

      {/* HERO SECTION */}

      <section className="hero" id="home">
        <div className="hero-content">
          <p className="hero-small">
            ✈ YOUR JOURNEY STARTS HERE
          </p>

          <h1>
            Welcome to
            <span> Your Airline</span>
          </h1>

          <p className="hero-description">
            Search, book and manage your flights
            with a smarter travel experience.
          </p>
        </div>

        {/* FLIGHT SEARCH CARD */}

        <div className="flight-search-card" id="book">
          <div className="search-title">
            <h2>Find Your Flight</h2>

            <p>
              Search available flights and start your journey.
            </p>
          </div>

          <div className="search-fields">

            {/* FROM */}

            <div className="input-group airport-input-group">
              <label htmlFor="origin">FROM</label>

              <input
                id="origin"
                type="text"
                value={from}
                autoComplete="off"
                onFocus={() => {
                  if (from.trim() && !selectedOrigin) {
                    setShowFromSuggestions(true);
                  }
                }}
                onChange={(e) => {
                  setFrom(e.target.value);
                  setSelectedOrigin(null);
                  setFlights([]);
                  setFlightError("");
                }}
                placeholder="Enter departure city"
              />

              {renderAirportSuggestions(
                fromSuggestions,
                showFromSuggestions,
                loadingFrom,
                selectOrigin
              )}
            </div>

            {/* SWAP */}

            <button
              type="button"
              className="swap"
              onClick={swapLocations}
              aria-label="Swap origin and destination"
              title="Swap locations"
            >
              ⇄
            </button>

            {/* TO */}

            <div className="input-group airport-input-group">
              <label htmlFor="destination">TO</label>

              <input
                id="destination"
                type="text"
                value={to}
                autoComplete="off"
                onFocus={() => {
                  if (to.trim() && !selectedDestination) {
                    setShowToSuggestions(true);
                  }
                }}
                onChange={(e) => {
                  setTo(e.target.value);
                  setSelectedDestination(null);
                  setFlights([]);
                  setFlightError("");
                }}
                placeholder="Enter destination city"
              />

              {renderAirportSuggestions(
                toSuggestions,
                showToSuggestions,
                loadingTo,
                selectDestination
              )}
            </div>

            {/* DATE */}

            <div className="input-group">
              <label htmlFor="travel-date">DATE</label>

              <input
                id="travel-date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                min={new Date().toISOString().split("T")[0]}
              />
            </div>
          </div>

          {/* SEARCH BUTTON */}

          <button
            type="button"
            className="search-button"
            onClick={searchFlights}
            disabled={loadingFlights}
          >
            {loadingFlights ? "Searching..." : "Search Flights →"}
          </button>
        </div>
      </section>

      {/* FLIGHT RESULTS */}

      <section className="flight-results-section" id="flights">

        {loadingFlights && (
          <div className="flight-results-message">
            <h2>Searching flights...</h2>

            <p>
              Finding available flights from{" "}
              <strong>{from}</strong> to{" "}
              <strong>{to}</strong>.
            </p>
          </div>
        )}

        {!loadingFlights && flights.length > 0 && (
          <div className="flight-results">
            <div className="results-header">
              <div>
                <p>AVAILABLE FLIGHTS</p>

                <h2>
                  {from.toUpperCase()} → {to.toUpperCase()}
                </h2>

                {date && <span>Travel date: {date}</span>}
              </div>

              <span>{flights.length} flights found</span>
            </div>

            <div className="flight-list">
              {flights.map((flight, index) => (
                <div
                  className="flight-card"
                  key={`${flight.flight_number || "flight"}-${index}`}
                >
                  <div className="flight-header">
                    <div className="flight-airline-info">
                      <h3>{flight.airline || "Unknown Airline"}</h3>

                      <span className="flight-number">
                        {flight.flight_number || "N/A"}
                      </span>
                    </div>

                    <span className="flight-status">
                      {flight.status || "Unknown"}
                    </span>
                  </div>

                  <div className="flight-route">

                    {/* DEPARTURE */}

                    <div className="airport-section">
                      <span className="section-label">DEPARTURE</span>

                      <h2>{getAirportCode(flight, "departure")}</h2>

                      <h4>{getAirportName(flight, "departure")}</h4>

                      <p>{getAirportLocation(flight, "departure")}</p>

                      <p>{formatDateTime(flight.departure_time)}</p>

                      {flight.departure_terminal && (
                        <small>
                          Terminal: {flight.departure_terminal}
                        </small>
                      )}

                      {flight.departure_gate && (
                        <small>Gate: {flight.departure_gate}</small>
                      )}
                    </div>

                    <div className="flight-arrow">
                      <span>✈</span>
                      <span>→</span>
                    </div>

                    {/* ARRIVAL */}

                    <div className="airport-section">
                      <span className="section-label">ARRIVAL</span>

                      <h2>{getAirportCode(flight, "arrival")}</h2>

                      <h4>{getAirportName(flight, "arrival")}</h4>

                      <p>{getAirportLocation(flight, "arrival")}</p>

                      <p>{formatDateTime(flight.arrival_time)}</p>

                      {flight.arrival_terminal && (
                        <small>
                          Terminal: {flight.arrival_terminal}
                        </small>
                      )}

                      {flight.arrival_gate && (
                        <small>Gate: {flight.arrival_gate}</small>
                      )}
                    </div>
                  </div>

                  {(flight.arrival_delay > 0 ||
                    flight.departure_delay > 0 ||
                    flight.delay > 0) && (
                    <div className="flight-delay">
                      {flight.arrival_delay > 0
                        ? `Arrival delay: ${flight.arrival_delay} minutes`
                        : flight.departure_delay > 0
                          ? `Departure delay: ${flight.departure_delay} minutes`
                          : `Delay: ${flight.delay} minutes`}
                    </div>
                  )}

                  <div className="flight-footer">
                    <button
                      type="button"
                      className="book-flight-btn"
                      onClick={() => bookFlight(flight)}
                    >
                      Book
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {!loadingFlights &&
          flights.length === 0 &&
          flightError && (
            <div className="flight-results-message">
              <h2>No flights found</h2>
              <p>{flightError}</p>
            </div>
          )}

        {!loadingFlights &&
          flights.length === 0 &&
          !flightError && (
            <div className="no-flight-results">
              <p>
                Enter your origin and destination above to search flights.
              </p>
            </div>
          )}
      </section>

      {/* AI ASSISTANT */}

      <section className="ai-section">
        <div className="ai-icon">✨</div>

        <h2>Your AI Travel Assistant</h2>

        <p>
          Ask about flights, baggage, refunds,
          cancellation, check-in and more.
        </p>

        <button
          type="button"
          className="ai-main-button"
          onClick={() => setShowChat(true)}
        >
          Open Assistant
        </button>
      </section>

      {/* POPULAR DESTINATIONS */}

      <section className="destinations">
        <div className="section-heading">
          <p>EXPLORE INDIA</p>
          <h2>Popular Destinations</h2>
        </div>

        <div className="destination-grid">
          <div className="destination-card">
            <div className="destination-image hyderabad">
              HYDERABAD
            </div>
            <div className="destination-info">
              <h3>Hyderabad</h3>
              <p>City of Pearls</p>
            </div>
          </div>

          <div className="destination-card">
            <div className="destination-image mumbai">
              MUMBAI
            </div>
            <div className="destination-info">
              <h3>Mumbai</h3>
              <p>City of Dreams</p>
            </div>
          </div>

          <div className="destination-card">
            <div className="destination-image delhi">
              DELHI
            </div>
            <div className="destination-info">
              <h3>Delhi</h3>
              <p>Heart of India</p>
            </div>
          </div>

          <div className="destination-card">
            <div className="destination-image goa">
              GOA
            </div>
            <div className="destination-info">
              <h3>Goa</h3>
              <p>Beach Paradise</p>
            </div>
          </div>
        </div>
      </section>

      {/* FOOTER */}

      <footer>
        <div className="footer-logo">✈ VAAYU</div>

        <p>Smart travel powered by AI.</p>

        <p className="copyright">
          © 2026 Airline. All rights reserved.
        </p>
      </footer>

      {/* AI CHAT WINDOW */}

      {showChat && (
        <div className="chat-overlay">
          <div className="chat-window">

            <div className="chat-header">
              <div>
                <strong>✨ AI Travel Assistant</strong>
                <span>Online</span>
              </div>

              <button
                type="button"
                aria-label="Close chat"
                onClick={() => setShowChat(false)}
              >
                ×
              </button>
            </div>

            <div className="chat-body" ref={chatBodyRef}>
              {chatMessages.length === 0 && (
                <div className="welcome-message">
                  <h3>Hello! 👋</h3>

                  <p>How can I help you today?</p>

                  <div className="quick-questions">
                    <button
                      type="button"
                      onClick={() =>
                        sendMessage("Find flights from Hyderabad to Delhi")
                      }
                    >
                      Find flights
                    </button>

                    <button
                      type="button"
                      onClick={() =>
                        sendMessage("What is the baggage policy?")
                      }
                    >
                      Baggage policy
                    </button>

                    <button
                      type="button"
                      onClick={() =>
                        sendMessage("What is the cancellation policy?")
                      }
                    >
                      Cancellation
                    </button>
                  </div>
                </div>
              )}

              {chatMessages.map((chat, index) => (
                <div
                  key={index}
                  className={
                    chat.sender === "user"
                      ? "message user-message"
                      : "message ai-message"
                  }
                >
                  {chat.text}
                </div>
              ))}

              {sendingMessage && (
                <div className="message ai-message">
                  Typing...
                </div>
              )}
            </div>

            <div className="chat-input-area">
              <input
                type="text"
                placeholder="Ask something..."
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") sendMessage();
                }}
              />

              <button
                type="button"
                onClick={() => sendMessage()}
                disabled={sendingMessage || !message.trim()}
              >
                ➤
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
