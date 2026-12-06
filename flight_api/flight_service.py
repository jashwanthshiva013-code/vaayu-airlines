
import os
import re
import requests
import airportsdata

from dotenv import load_dotenv
from rapidfuzz import process, fuzz
from autocorrect import Speller


# ============================================================
# ENVIRONMENT VARIABLES
# ============================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(os.path.join(BASE_DIR, ".env"))

FLIGHT_API_KEY = os.getenv("FLIGHT_API_KEY")

FLIGHT_API_URL = os.getenv(
    "FLIGHT_API_URL",
    "https://api.aviationstack.com/v1/flights"
)


# ============================================================
# INITIALIZE SPELL CHECKER
# ============================================================

spell = Speller(lang="en")


# ============================================================
# LOAD WORLDWIDE AIRPORT DATABASE
# ============================================================

AIRPORT_DATABASE = airportsdata.load("IATA")

print(f"Loaded {len(AIRPORT_DATABASE)} airports.")


# ============================================================
# CITY ALIASES
# ============================================================

AIRPORT_CODES = {

    # INDIA
    "hyderabad": "HYD",
    "delhi": "DEL",
    "new delhi": "DEL",
    "mumbai": "BOM",
    "bombay": "BOM",
    "chennai": "MAA",
    "madras": "MAA",
    "bangalore": "BLR",
    "bengaluru": "BLR",
    "kolkata": "CCU",
    "calcutta": "CCU",
    "pune": "PNQ",
    "goa": "GOI",
    "ahmedabad": "AMD",
    "jaipur": "JAI",
    "lucknow": "LKO",
    "kochi": "COK",
    "cochin": "COK",
    "visakhapatnam": "VTZ",
    "vijayawada": "VGA",
    "tirupati": "TIR",
    "bhubaneswar": "BBI",
    "patna": "PAT",
    "indore": "IDR",
    "nagpur": "NAG",
    "surat": "STV",
    "varanasi": "VNS",
    "amritsar": "ATQ",
    "coimbatore": "CJB",
    "mangalore": "IXE",
    "madurai": "IXM",
    "trivandrum": "TRV",
    "thiruvananthapuram": "TRV",
    "guwahati": "GAU",
    "ranchi": "IXR",
    "raipur": "RPR",
    "jodhpur": "JDH",
    "udaipur": "UDR",
    "srinagar": "SXR",
    "leh": "IXL",
    "dehradun": "DED",

    # UAE
    "dubai": "DXB",
    "abu dhabi": "AUH",
    "sharjah": "SHJ",

    # UNITED KINGDOM
    "london": "LHR",
    "manchester": "MAN",
    "birmingham": "BHX",
    "glasgow": "GLA",
    "edinburgh": "EDI",

    # UNITED STATES
    "new york": "JFK",
    "los angeles": "LAX",
    "chicago": "ORD",
    "san francisco": "SFO",
    "washington": "IAD",
    "boston": "BOS",
    "miami": "MIA",
    "dallas": "DFW",
    "houston": "IAH",
    "seattle": "SEA",

    # ASIA
    "singapore": "SIN",
    "kuala lumpur": "KUL",
    "bangkok": "BKK",
    "tokyo": "HND",
    "hong kong": "HKG",
    "beijing": "PEK",
    "shanghai": "PVG",
    "colombo": "CMB",
    "male": "MLE",
    "dhaka": "DAC",
    "kathmandu": "KTM",

    # AUSTRALIA
    "sydney": "SYD",
    "melbourne": "MEL",
    "perth": "PER",
    "brisbane": "BNE",

    # EUROPE
    "paris": "CDG",
    "frankfurt": "FRA",
    "amsterdam": "AMS",
    "rome": "FCO",
    "madrid": "MAD",
    "zurich": "ZRH",
    "istanbul": "IST",

    # MIDDLE EAST
    "doha": "DOH",
    "riyadh": "RUH",
    "jeddah": "JED",
    "muscat": "MCT",
    "kuwait": "KWI",

    # CANADA
    "toronto": "YYZ",
    "vancouver": "YVR",
    "montreal": "YUL"
}


# ============================================================
# CLEAN LOCATION
# ============================================================

def clean_location(location):

    location = str(location).strip().casefold()

    location = re.sub(r"\s+", " ", location)

    return location


# ============================================================
# SPELLING CORRECTION
# ============================================================

def correct_city_spelling(location):

    location = clean_location(location)

    if location in AIRPORT_CODES:
        return location

    spelling_aliases = {

        "hydearabad": "hyderabad",
        "hyderbad": "hyderabad",
        "hydrabad": "hyderabad",
        "hydrebad": "hyderabad",

        "banglore": "bangalore",

        "chenai": "chennai",
        "chenni": "chennai",

        "mumabi": "mumbai",
        "mumbi": "mumbai",

        "vijaywada": "vijayawada",
        "visakapatnam": "visakhapatnam",

        "ahmdabad": "ahmedabad",
        "bhubneswar": "bhubaneswar",

        "singapor": "singapore",
        "kolkatta": "kolkata"
    }

    if location in spelling_aliases:

        corrected = spelling_aliases[location]

        print(
            f"Spelling correction: {location} -> {corrected}"
        )

        return corrected

    # Autocorrect

    autocorrected = clean_location(spell(location))

    if autocorrected in AIRPORT_CODES:
        return autocorrected

    # RapidFuzz

    city_names = list(AIRPORT_CODES.keys())

    match = process.extractOne(
        location,
        city_names,
        scorer=fuzz.ratio,
        score_cutoff=85
    )

    if match:

        print(
            f"Fuzzy correction: {location} -> {match[0]}"
        )

        return match[0]

    return location


# ============================================================
# GET AIRPORT DETAILS
# WORLDWIDE AUTOMATIC AIRPORT LOOKUP
# ============================================================

def get_airport_details(iata_code):

    if not iata_code:
        return {}

    code = str(iata_code).strip().upper()

    airport = AIRPORT_DATABASE.get(code)

    if not airport:

        return {
            "airport_name": "Airport information unavailable",
            "city": "",
            "country": "",
            "iata": code
        }

    return {

        "airport_name": (
            airport.get("name")
            or "Airport information unavailable"
        ),

        "city": airport.get("city") or "",

        "country": airport.get("country") or "",

        "iata": code
    }


# ============================================================
# GET AIRPORT CODE
# ============================================================

def get_airport_code(location):

    if not location:
        return None

    location = str(location).strip()

    if not location:
        return None

    # Extract IATA code from autocomplete label
    # Example: Hyderabad - Rajiv Gandhi International Airport (HYD)

    match = re.search(
        r"\(([A-Za-z]{3})\)\s*$",
        location
    )

    if match:

        code = match.group(1).upper()

        if code in AIRPORT_DATABASE:
            return code

    # Direct IATA code

    if re.fullmatch(r"[A-Za-z]{3}", location):

        code = location.upper()

        if code in AIRPORT_DATABASE:
            return code

    location_lower = clean_location(location)

    # Exact city mapping

    if location_lower in AIRPORT_CODES:

        code = AIRPORT_CODES[location_lower]

        if code in AIRPORT_DATABASE:
            return code

    # Worldwide airport database search

    for code, airport in AIRPORT_DATABASE.items():

        airport_city = clean_location(
            airport.get("city") or ""
        )

        airport_name = clean_location(
            airport.get("name") or ""
        )

        if location_lower == airport_city:
            return code

        if location_lower == airport_name:
            return code

    # Spelling correction

    corrected_city = correct_city_spelling(location_lower)

    if corrected_city in AIRPORT_CODES:

        code = AIRPORT_CODES[corrected_city]

        if code in AIRPORT_DATABASE:
            return code

    # Search corrected city worldwide

    for code, airport in AIRPORT_DATABASE.items():

        airport_city = clean_location(
            airport.get("city") or ""
        )

        airport_name = clean_location(
            airport.get("name") or ""
        )

        if corrected_city == airport_city:
            return code

        if corrected_city == airport_name:
            return code

    print(f"Airport not recognized: {location}")

    return None


# ============================================================
# SEARCH FLIGHTS
# ============================================================

def search_flights(origin, destination):

    if not FLIGHT_API_KEY:

        return {
            "error": "Flight API key is missing. Check your .env file."
        }

    # Resolve airport codes

    origin_iata = get_airport_code(origin)

    destination_iata = get_airport_code(destination)

    print("\n========== FLIGHT SEARCH ==========")

    print("Original Origin:", origin)

    print("Original Destination:", destination)

    print("Origin IATA:", origin_iata)

    print("Destination IATA:", destination_iata)

    if not origin_iata:

        return {
            "error": f"Origin airport not recognized: {origin}"
        }

    if not destination_iata:

        return {
            "error": f"Destination airport not recognized: {destination}"
        }

    if origin_iata == destination_iata:

        return {
            "error": "Origin and destination cannot be the same airport."
        }

    # Airport details

    origin_details = get_airport_details(origin_iata)

    destination_details = get_airport_details(destination_iata)

    # Aviationstack API parameters

    params = {

        "access_key": FLIGHT_API_KEY,

        "dep_iata": origin_iata,

        "arr_iata": destination_iata
    }

    try:

        response = requests.get(
            FLIGHT_API_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

    except requests.exceptions.Timeout:

        return {
            "error": "Flight API request timed out. Please try again."
        }

    except requests.exceptions.RequestException as error:

        print("Flight API connection error:", error)

        return {
            "error": "Unable to connect to the flight API."
        }

    except ValueError:

        return {
            "error": "Invalid response received from flight API."
        }

    # API error handling

    if "error" in result:

        api_error = result["error"]

        return {
            "error": api_error.get(
                "message",
                "Flight API returned an error."
            )
        }

    flight_data = result.get("data", [])

    if not flight_data:
        return []

    flights = []

    seen_flights = set()

    # ========================================================
    # PROCESS FLIGHT DATA
    # ========================================================

    for flight in flight_data:

        departure = flight.get("departure") or {}

        arrival = flight.get("arrival") or {}

        airline = flight.get("airline") or {}

        flight_info = flight.get("flight") or {}

        flight_number = (

            flight_info.get("iata")

            or flight_info.get("number")

            or "N/A"
        )

        departure_time = (

            departure.get("scheduled")

            or departure.get("estimated")

            or ""
        )

        arrival_time = (

            arrival.get("scheduled")

            or arrival.get("estimated")

            or ""
        )

        actual_origin = (

            departure.get("iata")

            or origin_iata
        )

        actual_destination = (

            arrival.get("iata")

            or destination_iata
        )

        # Check requested route

        if actual_origin != origin_iata:
            continue

        if actual_destination != destination_iata:
            continue

        # Duplicate filtering

        unique_key = (

            flight_number,

            departure_time,

            arrival_time,

            actual_origin,

            actual_destination
        )

        if unique_key in seen_flights:
            continue

        seen_flights.add(unique_key)

        # Get actual airport information

        departure_airport = get_airport_details(
            actual_origin
        )

        arrival_airport = get_airport_details(
            actual_destination
        )

        # Build flight response

        flight_details = {

            "flight_number": flight_number,

            "airline": (
                airline.get("name")
                or "Unknown Airline"
            ),

            "status": (
                flight.get("flight_status")
                or "Unknown"
            ),

            # AIRPORT NAMES

            "origin": departure_airport["airport_name"],

            "destination": arrival_airport["airport_name"],

            "origin_airport": departure_airport["airport_name"],

            "destination_airport": arrival_airport["airport_name"],

            # IATA CODES

            "origin_iata": actual_origin,

            "destination_iata": actual_destination,

            # CITY DETAILS

            "origin_city": departure_airport["city"],

            "destination_city": arrival_airport["city"],

            # COUNTRY DETAILS

            "origin_country": departure_airport["country"],

            "destination_country": arrival_airport["country"],

            # FLIGHT TIMES

            "departure_time": departure_time,

            "arrival_time": arrival_time,

            # TERMINAL

            "departure_terminal": departure.get("terminal"),

            "arrival_terminal": arrival.get("terminal"),

            # GATE

            "departure_gate": departure.get("gate"),

            "arrival_gate": arrival.get("gate"),

            # DELAY

            "departure_delay": departure.get("delay"),

            "arrival_delay": arrival.get("delay")
        }

        flights.append(flight_details)

    # Sort flights by departure time

    flights.sort(
        key=lambda item: item["departure_time"] or "9999"
    )

    print("\nUnique flights found:", len(flights))

    return flights[:20]


# ============================================================
# TEST AIRPORT DATABASE
# ============================================================

if __name__ == "__main__":

    print("\n========== WORLDWIDE AIRPORT TEST ==========\n")

    test_codes = [

        "HYD",
        "GOI",
        "GOX",
        "DEL",
        "BOM",
        "BLR",
        "DXB",
        "LHR",
        "SIN",
        "JFK",
        "CDG",
        "SYD"
    ]

    for code in test_codes:

        details = get_airport_details(code)

        print(
            f"{code} -> "
            f"{details.get('airport_name')} | "
            f"{details.get('city')} | "
            f"{details.get('country')}"
        )

    print("\n========== CITY SEARCH TEST ==========\n")

    test_cities = [

        "Hyderabad",
        "Mumbai",
        "Delhi",
        "Goa",
        "Dubai",
        "London",
        "Singapore",
        "HYDEARABAD",
        "Banglore"
    ]

    for city in test_cities:

        code = get_airport_code(city)

        print(f"{city} -> {code}")

    print("\n========== FLIGHT SEARCH TEST ==========\n")

    flights = search_flights(
        "Hyderabad",
        "Goa"
    )

    if isinstance(flights, list):

        for flight in flights:

            print(
                flight["flight_number"],
                flight["origin_airport"],
                flight["origin_iata"],
                "->",
                flight["destination_airport"],
                flight["destination_iata"]
            )

    else:

        print(flights)
