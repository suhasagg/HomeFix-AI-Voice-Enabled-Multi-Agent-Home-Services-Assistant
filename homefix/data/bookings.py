"""Fictional booking snapshot — never represents current dispatch or availability."""
BOOKING_DATABASE = {
    "BKG-201": dict(service_id="SVC001", service_name="AC Cooling Diagnostic", customer_name="Demo customer A", email="maya@example.com", status="Technician En Route", price=499, booked_on="2026-11-20", scheduled="2026-11-21 10:00 IST", tracking_id="HF201TRK", technician="Tech A"),
    "BKG-202": dict(service_id="SVC002", service_name="Emergency Plumbing Visit", customer_name="Demo customer B", email="ravi@example.com", status="Confirmed", price=799, booked_on="2026-11-20", scheduled="2026-11-21 14:00 IST", tracking_id="HF202TRK", technician="Unassigned"),
    "BKG-203": dict(service_id="SVC003", service_name="Electrical Safety Inspection", customer_name="Demo customer C", email="neha@example.com", status="Technician Assigned", price=699, booked_on="2026-11-20", scheduled="2026-11-21 16:00 IST", tracking_id="HF203TRK", technician="Tech C"),
    "BKG-204": dict(service_id="SVC004", service_name="Washing Machine Diagnostic", customer_name="Demo customer D", email="amit@example.com", status="Completed", price=549, booked_on="2026-11-19", scheduled="2026-11-20 11:00 IST", tracking_id="HF204TRK", technician="Tech D"),
    "BKG-205": dict(service_id="SVC006", service_name="Water Purifier Service", customer_name="Demo customer E", email="ira@example.com", status="Cancelled", price=449, booked_on="2026-11-19", scheduled="2026-11-20 15:00 IST", tracking_id="HF205TRK", technician="Unassigned"),
}
SERVICE_POLICIES = """Illustrative HomeFix policies (not actual commercial terms).
APPOINTMENT OPTIONS: scheduled visit; same-day slots subject to confirmation; emergency plumbing assessment subject to coverage. Prices are visit charges only; parts require a separate approved quote.
CANCELLATION & REFUND: Confirmed before assignment: 100% of visit fee, 1-2 business days. Technician assigned but not en route: 80%, 2-3 business days. En route: 50%, 2-3 business days. Completed: review by human support, no automatic refund. Cancelled: check the original cancellation status with support.
ESCALATION: contact human service support for complaints, refunds, disputes and rescheduling. This assistant does not change bookings, charge money or dispatch technicians.
SAFETY: for active electrical fire, gas smell or immediate danger, leave the affected area and contact local emergency services or a qualified professional. Do not attempt live electrical or gas repair."""
