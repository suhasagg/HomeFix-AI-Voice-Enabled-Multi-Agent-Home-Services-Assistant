"""Read-only fixture lookup. Identifiers are not proof of real-world authorization."""
import re
from homefix.data.bookings import BOOKING_DATABASE, SERVICE_POLICIES

IDENTIFIERS = (re.compile(r"\bBKG-\d+\b", re.I), re.compile(r"\bHF\d+TRK\b", re.I),
               re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"))

def extract_identifier(text):
    for pattern in IDENTIFIERS:
        match = pattern.search(text)
        if match: return match.group()
    return None

def find_booking(key: str):
    key = key.strip().casefold()
    for bid, record in BOOKING_DATABASE.items():
        if key in (bid.casefold(), record['tracking_id'].casefold(), record['email'].casefold()):
            return bid, dict(record)
    return None, None

def format_booking(bid, booking):
    # Do not expose the customer's email or name, even in the demo.
    return (f"Booking {bid}: {booking['service_name']}. Status: {booking['status']}. "
            f"Visit fee: INR {booking['price']}. Scheduled slot: {booking['scheduled']}. "
            f"Technician: {booking['technician']}. Tracking ID: {booking['tracking_id']}. "
            "This is a synthetic booking snapshot, not a live dispatch update.")

def get_booking_status(lookup_key: str) -> str:
    """Look up a demo booking by booking ID, tracking ID or email."""
    bid, booking = find_booking(lookup_key)
    return format_booking(bid, booking) if booking else "No booking found. Please double-check your booking ID, tracking ID or demo email."

def get_service_policy():
    return SERVICE_POLICIES

def get_booking_tools(allowed_key: str | None):
    from langchain_core.tools import tool
    @tool
    def get_booking_status(lookup_key: str) -> str:
        """Read booking status using the exact lookup key supplied by the user. Cannot change bookings."""
        if allowed_key is None or lookup_key.strip().casefold() != allowed_key.strip().casefold():
            return "Lookup denied: use only the identifier supplied for this request."
        return globals()['get_booking_status'](lookup_key)
    @tool
    def get_service_policy() -> str:
        """Read appointment, cancellation, refund and escalation policy. No customer identifier required."""
        return SERVICE_POLICIES
    return [get_booking_status, get_service_policy]
