
import io
import os
import requests

from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.graphics.barcode import code128

NAVY = colors.HexColor("#18243A")
GOLD = colors.HexColor("#B58A3A")
CREAM = colors.HexColor("#FFFDFA")
PALE_GOLD = colors.HexColor("#F3E9D5")
MUTED = colors.HexColor("#8B806D")
GREEN = colors.HexColor("#247344")



def _safe(value, fallback="Not provided"):
    value = str(value).strip() if value is not None else ""
    return value or fallback


def _parse_datetime(value):
    """Parse ISO timestamps and common date/time strings."""
    if not value:
        return None
    raw = str(value).strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        # The VAAYU schedule timestamps are stored in UTC; display in India time.
        if parsed.tzinfo is not None:
            from datetime import timezone, timedelta
            parsed = parsed.astimezone(timezone(timedelta(hours=5, minutes=30)))
        return parsed
    except (ValueError, TypeError):
        pass

    for fmt in ("%d %b %Y, %I:%M %p", "%d %b %Y %I:%M %p",
                "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def get_travel_date(booking):
    raw = (booking.get("travel_date") or booking.get("departure_date")
           or booking.get("departure_time"))
    if not raw:
        return "Not provided"
    parsed = _parse_datetime(raw)
    if parsed:
        return parsed.strftime("%d %b %Y")
    return str(raw).strip()


def _display_datetime(value):
    parsed = _parse_datetime(value)
    if parsed:
        return parsed.strftime("%d %b %Y, %I:%M %p").replace("AM", "am").replace("PM", "pm")
    return _safe(value)


def generate_ticket_pdf(booking):
    """Generate the VAAYU landscape boarding pass with a rounded passenger stub."""
    buffer = io.BytesIO()
    # Compact custom page matching the supplied wide ticket preview (about 2.51:1).
    # This avoids A4 whitespace and keeps the ticket's intended proportions.
    page_w = 360 * mm
    page_h = 143.4 * mm
    c = canvas.Canvas(buffer, pagesize=(page_w, page_h))
    pnr = _safe(booking.get("pnr"))
    c.setTitle(f"VAAYU AIRLINES Boarding Pass {pnr}")
    c.setAuthor("VAAYU AIRLINES")

    passenger = _safe(booking.get("passenger_name") or booking.get("name"))
    flight = _safe(booking.get("flight_number"))
    origin = _safe(booking.get("origin"))
    destination = _safe(booking.get("destination"))
    travel_date = get_travel_date(booking)
    departure = _display_datetime(booking.get("departure_time"))
    arrival = _display_datetime(booking.get("arrival_time"))
    status = _safe(booking.get("booking_status") or booking.get("status"), "Confirmed")

    # Page and ticket dimensions: landscape A4, with a 70/30 ticket split.
    margin_x, margin_y = 2 * mm, 3 * mm
    x, y = margin_x, margin_y
    w, h = page_w - 2 * margin_x, page_h - 2 * margin_y
    stub_w = 107 * mm
    split_x = x + w - stub_w
    left = x + 10 * mm
    main_right = split_x - 10 * mm
    stub_left = split_x + 8 * mm
    stub_right = x + w - 8 * mm

    NAVY = colors.HexColor("#18243A")
    GOLD = colors.HexColor("#B58A3A")
    CREAM = colors.HexColor("#FFFDFA")
    PALE = colors.HexColor("#F3E9D5")
    MUTED = colors.HexColor("#8B806D")
    GREEN = colors.HexColor("#247344")
    RULE = colors.HexColor("#D8CBAE")

    def fit(value, px, py, max_width, font="Helvetica-Bold", size=10, min_size=6):
        value = _safe(value)
        while size > min_size and c.stringWidth(value, font, size) > max_width:
            size -= 0.5
        c.setFont(font, size)
        c.drawString(px, py, value)

    def label(text, px, py, size=7):
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Bold", size)
        c.drawString(px, py, text)

    def plane_icon(cx, cy, scale=1.0, color=GOLD):
        # Simple vector airplane icon (font-independent, prints reliably).
        c.saveState()
        c.translate(cx, cy)
        c.rotate(0)
        c.setFillColor(color)
        p = c.beginPath()
        p.moveTo(-8*scale, -1.2*scale)
        p.lineTo(-2.2*scale, -1.2*scale)
        p.lineTo(1.0*scale, -6.0*scale)
        p.lineTo(3.0*scale, -6.0*scale)
        p.lineTo(2.0*scale, -1.2*scale)
        p.lineTo(8.0*scale, -0.5*scale)
        p.lineTo(8.0*scale, 1.0*scale)
        p.lineTo(2.0*scale, 1.0*scale)
        p.lineTo(3.0*scale, 5.5*scale)
        p.lineTo(1.0*scale, 5.5*scale)
        p.lineTo(-2.2*scale, 1.0*scale)
        p.lineTo(-8.0*scale, 1.0*scale)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
        c.restoreState()

    # Outer rounded ticket and clipped cream/gold halves.
    c.setFillColor(colors.HexColor("#F2F5F9"))
    c.rect(0, 0, page_w, page_h, fill=1, stroke=0)
    c.setFillColor(CREAM)
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.0)
    c.roundRect(x, y, w, h, 16, fill=1, stroke=1)

    c.saveState()
    clip = c.beginPath()
    clip.roundRect(x, y, w, h, 16)
    c.clipPath(clip, stroke=0)
    c.setFillColor(PALE)
    c.rect(split_x, y, stub_w, h, fill=1, stroke=0)
    c.restoreState()

    c.setStrokeColor(GOLD)
    c.setLineWidth(1)
    c.setDash(4, 3)
    c.line(split_x, y + 1, split_x, y + h - 1)
    c.setDash()

    # Main header.
    plane_icon(left + 3, y + h - 18*mm, 0.9)
    c.setFillColor(GOLD)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(left + 9*mm, y + h - 19*mm, "VAAYU AIRLINES")

    status_text = status.upper()
    badge_w = max(28*mm, c.stringWidth(status_text, "Helvetica-Bold", 8) + 10*mm)
    badge_x = main_right - badge_w
    c.setFillColor(colors.HexColor("#E3F3E8"))
    c.roundRect(badge_x, y + h - 22*mm, badge_w, 9*mm, 4.5, fill=1, stroke=0)
    c.setFillColor(GREEN)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(badge_x + badge_w/2, y + h - 18.8*mm, status_text)

    c.setFillColor(MUTED)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(left, y + h - 33*mm, "YOUR JOURNEY BEGINS HERE")
    c.setFillColor(GOLD)
    c.setFont("Times-Bold", 27)
    c.drawRightString(main_right, y + h - 35*mm, "BOARDING PASS")
    c.setStrokeColor(RULE)
    c.setLineWidth(0.7)
    c.line(left, y + h - 40*mm, main_right, y + h - 40*mm)

    # Passenger / travel date / class.
    r1 = y + h - 57*mm
    label("PASSENGER", left, r1 + 6*mm)
    label("TRAVEL DATE", left + 67*mm, r1 + 6*mm)
    c.setFillColor(NAVY)
    fit(passenger, left, r1, 58*mm, size=11)
    fit(travel_date, left + 67*mm, r1, 48*mm, size=10)
    c.setFillColor(GOLD)
    c.setFont("Times-Bold", 16)
    c.drawRightString(main_right, r1, "VAAYU CLASS")

    # Route.
    route_label_y = y + h - 78*mm
    label("FROM", left, route_label_y)
    c.setFillColor(MUTED)
    c.setFont("Helvetica-Bold", 7)
    c.drawRightString(main_right, route_label_y, "TO")
    route_y = route_label_y - 14*mm
    c.setFillColor(NAVY)
    fit(origin.title(), left, route_y, 66*mm, size=23, min_size=12)
    fit(destination.title(), main_right - 66*mm, route_y, 66*mm, size=23, min_size=12)
    route_center = (left + main_right) / 2
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.1)
    c.setDash(3, 2)
    c.line(left + 61*mm, route_y + 5, route_center - 8*mm, route_y + 5)
    c.line(route_center + 8*mm, route_y + 5, main_right - 61*mm, route_y + 5)
    c.setDash()
    c.setFillColor(GOLD)
    c.circle(left + 61*mm, route_y + 5, 1.8, fill=1, stroke=0)
    c.circle(main_right - 61*mm, route_y + 5, 1.8, fill=1, stroke=0)
    plane_icon(route_center, route_y + 5, 1.0, GOLD)

    # Flight details row; long timestamps are formatted in local India time.
    info_top = route_y - 10*mm
    c.setStrokeColor(RULE)
    c.line(left, info_top, main_right, info_top)
    col_w = (main_right - left) / 4
    details = [
        ("FLIGHT", flight),
        ("PNR", pnr),
        ("DEPARTURE", departure),
        ("ARRIVAL", arrival),
    ]
    for idx, (heading, value) in enumerate(details):
        col_x = left + idx * col_w
        label(heading, col_x, info_top - 8*mm)
        c.setFillColor(NAVY)
        fit(value, col_x, info_top - 15*mm, col_w - 3*mm, size=8.5, min_size=6)

    bottom_rule = info_top - 22*mm
    c.setStrokeColor(RULE)
    c.line(left, bottom_rule, main_right, bottom_rule)
    c.setFillColor(MUTED)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawString(left, y + 10*mm, "PLEASE KEEP THIS TICKET FOR YOUR JOURNEY")
    c.drawRightString(main_right, y + 10*mm, f"BOOKING ID · {_safe(booking.get('booking_id'), '')}")

    # Passenger-copy stub.
    plane_icon(stub_left + 3, y + h - 18*mm, 0.9)
    c.setFillColor(GOLD)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(stub_left + 9*mm, y + h - 19*mm, "VAAYU AIRLINES")
    label("PASSENGER COPY", stub_left, y + h - 34*mm, 7)
    c.setFillColor(NAVY)
    fit(passenger, stub_left, y + h - 45*mm, stub_w - 17*mm, size=12)

    sr_y = y + h - 65*mm
    label("FROM", stub_left, sr_y + 9*mm)
    c.setFillColor(MUTED)
    c.setFont("Helvetica-Bold", 7)
    c.drawRightString(stub_right, sr_y + 9*mm, "TO")
    c.setFillColor(NAVY)
    fit(origin[:3].upper(), stub_left, sr_y, 25*mm, size=19)
    fit(destination[:3].upper(), stub_right - 25*mm, sr_y, 25*mm, size=19)
    plane_icon((stub_left + stub_right)/2, sr_y + 5, 0.85)

    stub_info_y = sr_y - 18*mm
    label("DATE", stub_left, stub_info_y + 8*mm)
    label("FLIGHT", stub_left + 34*mm, stub_info_y + 8*mm)
    c.setFillColor(NAVY)
    fit(travel_date, stub_left, stub_info_y, 30*mm, size=8)
    fit(flight, stub_left + 34*mm, stub_info_y, 24*mm, size=8)

    label("PNR", stub_left, stub_info_y - 10*mm)
    label("STATUS", stub_left + 34*mm, stub_info_y - 10*mm)
    c.setFillColor(NAVY)
    fit(pnr, stub_left, stub_info_y - 18*mm, 30*mm, size=9)
    c.setFillColor(GREEN if "confirm" in status.lower() else NAVY)
    fit(status.title(), stub_left + 34*mm, stub_info_y - 18*mm, 24*mm, size=8)

    # Barcode block, aligned like the reference passenger stub.
    barcode_y = stub_info_y - 45*mm
    try:
        barcode = code128.Code128(pnr, barHeight=14*mm, barWidth=1.4, barFillColor=NAVY)
        max_width = stub_w - 17*mm
        if barcode.width > max_width:
            barcode = code128.Code128(pnr, barHeight=14*mm, barWidth=1.0, barFillColor=NAVY)
        barcode.drawOn(c, stub_left, barcode_y)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7)
        c.drawCentredString((stub_left + stub_right)/2, barcode_y - 4*mm, pnr)
    except Exception:
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString((stub_left + stub_right)/2, barcode_y + 5*mm, pnr)

    c.save()
    return buffer.getvalue()

def send_booking_ticket_email(booking):
    """Generate the ticket PDF and send booking fields + PDF to the n8n webhook."""
    email = booking.get("email")
    if not email:
        return {"success": False, "message": "Passenger email is missing."}

    webhook_url = os.getenv(
        "N8N_BOOKING_EMAIL_WEBHOOK_URL",
        "https://vaaayu013.app.n8n.cloud/webhook/booking-email"
    )

    pdf_bytes = generate_ticket_pdf(booking)
    pnr = str(booking.get("pnr") or "BOOKING")

    form_data = {
        "email": str(email),
        "passenger_name": str(booking.get("passenger_name") or booking.get("name") or ""),
        "pnr": pnr,
        "flight_number": str(booking.get("flight_number") or ""),
        "origin": str(booking.get("origin") or ""),
        "destination": str(booking.get("destination") or ""),
        "booking_status": str(booking.get("booking_status") or booking.get("status") or "Confirmed"),
        "departure_time": str(booking.get("departure_time") or ""),
        "arrival_time": str(booking.get("arrival_time") or ""),
        "travel_date": get_travel_date(booking),
        "booking_id": str(booking.get("booking_id") or ""),
    }

    response = requests.post(
        webhook_url,
        data=form_data,
        files={
            "data": (
                f"VAAYU_AIRLINES_Ticket_{pnr}.pdf",
                pdf_bytes,
                "application/pdf"
            )
        },
        timeout=30
    )
    response.raise_for_status()
    return {"success": True, "status_code": response.status_code}
