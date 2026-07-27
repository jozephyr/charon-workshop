#!/usr/bin/env python3
"""
Fairy Fair Agenda Builder
Generates a detailed fairy fair agenda in both Markdown and JSON.

Usage:
  python fairy_agenda_builder.py --output-prefix fairy_fair_agenda
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Dict, List, Any


@dataclass
class EventInput:
    event_name: str
    theme: str
    organizer: str
    contact_email: str
    contact_phone: str
    date: str
    timezone: str
    venue_name: str
    venue_address: str
    expected_attendance: int
    currency: str
    city_center_distance_miles: float
    airport_distance_miles: float
    train_station_distance_miles: float


class FairyAgendaBuilder:
    def __init__(self, event_input: EventInput):
        self.i = event_input

    def build(self) -> Dict[str, Any]:
        return {
            "event_basics": self._event_basics(),
            "goals": self._goals(),
            "audience_ticket_policy": self._audience_ticket_policy(),
            "pricing": self._pricing(),
            "travel_distance": self._travel_distance(),
            "zone_layout": self._zone_layout(),
            "detailed_schedule": self._detailed_schedule(),
            "activities": self._activities(),
            "resources_staffing": self._resources_staffing(),
            "vendor_operations": self._vendor_operations(),
            "communications": self._communications(),
            "safety_emergency": self._safety_emergency(),
            "cleaning_facilities": self._cleaning_facilities(),
            "budget": self._budget(),
            "risk_contingencies": self._risk_contingencies(),
            "post_event_deliverables": self._post_event_deliverables(),
            "attendee_summary": self._attendee_summary(),
        }

    def _event_basics(self) -> Dict[str, Any]:
        return {
            "event_name": self.i.event_name,
            "theme": self.i.theme,
            "organizer": self.i.organizer,
            "contact": {"email": self.i.contact_email, "phone": self.i.contact_phone},
            "date": self.i.date,
            "timezone": self.i.timezone,
            "venue": {"name": self.i.venue_name, "address": self.i.venue_address},
            "expected_attendance": self.i.expected_attendance,
            "document_version": "v1.0",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def _goals(self) -> Dict[str, Any]:
        return {
            "attendance_target": 1200,
            "revenue_target": 28000,
            "vendor_target": 42,
            "visitor_satisfaction_target": ">= 90% positive feedback",
            "safety_target": "0 major incidents",
        }

    def _audience_ticket_policy(self) -> Dict[str, Any]:
        return {
            "segments": ["Families", "Fantasy fans", "Local tourists", "Craft shoppers"],
            "age_rules": {
                "under_5": "free",
                "children_5_12": "paid child ticket",
                "age_13_plus": "general admission",
            },
            "reentry_policy": "Allowed with wristband and same-day stamp",
            "id_policy": "Photo ID required for vendor badge pickup and VIP check-in",
            "accessibility": "Wheelchair-access routes, quiet zone, priority seating near stage",
        }

    def _pricing(self) -> Dict[str, Any]:
        c = self.i.currency
        return {
            "ticket_tiers": [
                {"name": "General Admission (13+)", "online": f"{c}18", "gate": f"{c}22"},
                {"name": "Child (5-12)", "online": f"{c}10", "gate": f"{c}12"},
                {"name": "Under 5", "online": f"{c}0", "gate": f"{c}0"},
                {"name": "VIP Fairy Pass", "online": f"{c}45", "gate": f"{c}50"},
                {"name": "Family Bundle (2+2)", "online": f"{c}50", "gate": "N/A"},
            ],
            "vendor_fees": [
                {"type": "Craft booth 10x10", "fee": f"{c}85"},
                {"type": "Food booth 10x20", "fee": f"{c}150"},
            ],
            "add_ons": [
                {"item": "Face painting token", "price": f"{c}5"},
                {"item": "Fairy wings rental", "price": f"{c}8"},
                {"item": "Parking pass", "price": f"{c}7"},
            ],
            "refund_policy": "Full refund up to 7 days before event; 50% up to 48 hours; none after",
            "payment_methods": ["Card", "Cash", "Mobile pay"],
        }

    def _travel_distance(self) -> Dict[str, Any]:
        return {
            "distance_from_city_center_miles": self.i.city_center_distance_miles,
            "distance_from_airport_miles": self.i.airport_distance_miles,
            "distance_from_train_station_miles": self.i.train_station_distance_miles,
            "route_options": [
                {"route": "City Center -> Venue via Route 4", "eta_minutes": 22},
                {"route": "Airport -> Venue via Parkway", "eta_minutes": 37},
                {"route": "Train Station -> Venue via Main St", "eta_minutes": 18},
            ],
            "parking": {"lots": 2, "capacity_vehicles": 430, "overflow_shuttle": "Every 20 minutes"},
            "public_transit": "Bus lines 3A and 9 stop 0.2 miles from gate",
            "rideshare_dropoff": "East Gate marked lane",
        }

    def _zone_layout(self) -> Dict[str, Any]:
        return {
            "total_area_sqft": 98000,
            "zones": [
                {"name": "Entry & Check-in", "area_sqft": 8000, "capacity": 250},
                {"name": "Main Stage Glade", "area_sqft": 18000, "capacity": 420},
                {"name": "Craft Market Grove", "area_sqft": 22000, "capacity": 360},
                {"name": "Food Court Hollow", "area_sqft": 14000, "capacity": 220},
                {"name": "Kids Pixie Play Zone", "area_sqft": 12000, "capacity": 180},
                {"name": "Workshop Tents", "area_sqft": 10000, "capacity": 140},
                {"name": "Rest Meadow", "area_sqft": 9000, "capacity": 160},
                {"name": "First Aid & Security Hub", "area_sqft": 5000, "capacity": 40},
            ],
            "crowd_flow": "Clockwise one-way loop around stage core; crossing points staffed",
            "accessibility_paths": "All primary routes minimum 6 ft width; ramp grade 1:12",
            "emergency_lane": "12-ft clear lane along north perimeter",
        }

    def _detailed_schedule(self) -> List[Dict[str, str]]:
        tz = self.i.timezone
        return [
            {"time": f"07:00 {tz}", "block": "Site access opens for setup"},
            {"time": f"07:15 {tz}", "block": "Vendors load-in window A"},
            {"time": f"08:30 {tz}", "block": "Staff briefing and radio check"},
            {"time": f"09:00 {tz}", "block": "Check-in stations open"},
            {"time": f"09:30 {tz}", "block": "General gates open"},
            {"time": f"10:00 {tz}", "block": "Opening fairy procession"},
            {"time": f"10:30 {tz}", "block": "Main stage performance #1"},
            {"time": f"11:15 {tz}", "block": "Workshop: Wand Crafting"},
            {"time": f"12:00 {tz}", "block": "Lunch peak operations"},
            {"time": f"13:00 {tz}", "block": "Kids treasure hunt"},
            {"time": f"14:30 {tz}", "block": "Main stage performance #2"},
            {"time": f"15:30 {tz}", "block": "Costume parade"},
            {"time": f"16:15 {tz}", "block": "Final workshop + photo hour"},
            {"time": f"17:00 {tz}", "block": "Last entry cutoff"},
            {"time": f"17:30 {tz}", "block": "Closing ceremony"},
            {"time": f"18:00 {tz}", "block": "Vendor pack-down starts"},
            {"time": f"19:30 {tz}", "block": "Teardown complete and site sweep"},
        ]

    def _activities(self) -> List[Dict[str, Any]]:
        return [
            {"name": "Wand Crafting", "zone": "Workshop Tents", "capacity": 40, "host": "Art Lead", "duration_min": 45},
            {"name": "Pixie Treasure Hunt", "zone": "Kids Pixie Play Zone", "capacity": 80, "host": "Games Team", "duration_min": 50},
            {"name": "Fairy Dance Showcase", "zone": "Main Stage Glade", "capacity": 420, "host": "Stage Manager", "duration_min": 35},
            {"name": "Lantern Decorating", "zone": "Workshop Tents", "capacity": 36, "host": "Craft Crew", "duration_min": 40},
        ]

    def _resources_staffing(self) -> Dict[str, Any]:
        return {
            "staffing": [
                {"role": "Check-in Crew", "count": 8, "shift_a": "08:30-12:30", "shift_b": "12:00-16:00"},
                {"role": "Stage Crew", "count": 6, "shift_a": "09:00-13:00", "shift_b": "13:00-18:00"},
                {"role": "Vendor Support", "count": 5, "shift_a": "07:00-11:00", "shift_b": "11:00-15:00"},
                {"role": "Cleaning Team", "count": 6, "shift_a": "09:30-13:30", "shift_b": "13:00-19:30"},
                {"role": "Security", "count": 7, "shift_a": "09:00-13:30", "shift_b": "13:00-18:30"},
                {"role": "First Aid", "count": 3, "shift_a": "09:00-14:00", "shift_b": "14:00-19:00"},
            ],
            "equipment": [
                {"item": "Ticket scanners", "qty": 6},
                {"item": "Two-way radios", "qty": 18},
                {"item": "Folding tables", "qty": 40},
                {"item": "Chairs", "qty": 220},
                {"item": "Pop-up tents", "qty": 14},
                {"item": "Queue barriers", "qty": 60},
                {"item": "Portable lights", "qty": 12},
            ],
            "supplies": [
                {"item": "Wristbands", "qty": 1500},
                {"item": "Printed maps", "qty": 1300},
                {"item": "Sanitizer bottles", "qty": 50},
                {"item": "Trash liners", "qty": 300},
                {"item": "Water cases", "qty": 120},
            ],
        }

    def _vendor_operations(self) -> Dict[str, Any]:
        return {
            "vendor_count_target": 42,
            "load_in_windows": ["07:15-08:15", "08:15-09:00"],
            "load_out_window": "18:00-19:00",
            "power_access": "Food booths receive 20A circuits; craft booths shared strips",
            "compliance": "Food vendors require permit display and temp logs",
            "helpdesk_contact": "Vendor Ops Lead: +1-555-0118",
        }

    def _communications(self) -> Dict[str, Any]:
        return {
            "command_structure": [
                "Event Director",
                "Operations Lead",
                "Safety Lead",
                "Vendor Lead",
                "Guest Services Lead",
            ],
            "radio_channels": {
                "ch1": "Operations",
                "ch2": "Security/First Aid",
                "ch3": "Stage & Program",
                "ch4": "Vendor Support",
            },
            "public_announcements": [
                "09:25 gates opening reminder",
                "11:55 lunch traffic guidance",
                "16:45 last major activity call",
                "17:20 closing notice",
            ],
        }

    def _safety_emergency(self) -> Dict[str, Any]:
        return {
            "first_aid_station": "Northwest corner near Rest Meadow",
            "security_posts": 3,
            "emergency_exits": ["North Gate", "East Gate", "South Service Gate"],
            "assembly_points": ["Parking Lot A", "Overflow Shuttle Lot"],
            "weather_plan": {
                "trigger": "Sustained winds > 30 mph or lightning within 10 miles",
                "action": "Pause stage, move workshops to tents, direct guests to shelter points",
            },
            "power_outage_plan": "Backup generator powers check-in, first aid, and emergency lighting",
            "lost_child_protocol": "Code Starling announced to staff only; reunification at First Aid hub",
        }

    def _cleaning_facilities(self) -> Dict[str, Any]:
        return {
            "restrooms": {"portable_units": 24, "ada_units": 4},
            "cleaning_cadence_minutes": 45,
            "waste_stations": 18,
            "recycling_stations": 10,
            "final_deep_clean_window": "18:30-19:30",
        }

    def _budget(self) -> Dict[str, Any]:
        return {
            "revenue_forecast": {
                "tickets": 19800,
                "vendor_fees": 4300,
                "sponsorships": 3000,
                "add_ons": 2200,
                "total": 29300,
            },
            "expense_forecast": {
                "venue": 6500,
                "staffing": 7200,
                "equipment_rental": 3400,
                "permits_insurance": 2300,
                "marketing": 1800,
                "utilities_sanitation": 1600,
                "total": 22800,
            },
            "contingency_reserve": 2500,
            "projected_margin": 4000,
        }

    def _risk_contingencies(self) -> List[Dict[str, str]]:
        return [
            {"risk": "Heavy rain", "probability": "Medium", "impact": "High", "mitigation": "Move workshops indoors/tents; stage delay protocol"},
            {"risk": "Low attendance", "probability": "Low", "impact": "Medium", "mitigation": "Day-of social promotions + bundle upsell"},
            {"risk": "Power interruption", "probability": "Low", "impact": "High", "mitigation": "Generator failover + reduced-load mode"},
            {"risk": "Vendor no-show", "probability": "Medium", "impact": "Medium", "mitigation": "Standby local vendor list of 8"},
            {"risk": "Medical incident", "probability": "Low", "impact": "High", "mitigation": "First aid + EMS escalation path"},
        ]

    def _post_event_deliverables(self) -> List[str]:
        return [
            "Attendance report (within 24h)",
            "Revenue and expense reconciliation (within 48h)",
            "Safety incident log and summary (same day)",
            "Vendor settlement and feedback packet (within 72h)",
            "Postmortem review and improvements list (within 7 days)",
        ]

    def _attendee_summary(self) -> Dict[str, Any]:
        return {
            "highlights": ["Opening procession", "Main stage performances", "Treasure hunt", "Costume parade"],
            "gates_open": "09:30",
            "key_times": {
                "gates_open": "09:30",
                "opening_show": "10:00",
                "last_entry": "17:00",
                "closing": "17:30",
            },
            "quick_pricing": "Adult $18 online / $22 gate, Child $10 online / $12 gate, Under 5 free",
            "parking_note": "Use Lot A first; overflow shuttle every 20 minutes",
            "help_point": "First Aid & Info Hub near Rest Meadow",
        }


def to_markdown(agenda: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append(f"# {agenda['event_basics']['event_name']}")
    lines.append("")
    lines.append("## Event Basics")
    for k, v in agenda["event_basics"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Goals")
    for k, v in agenda["goals"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Audience & Ticket Policy")
    for k, v in agenda["audience_ticket_policy"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Pricing")
    lines.append("### Ticket Tiers")
    for row in agenda["pricing"]["ticket_tiers"]:
        lines.append(f"- {row['name']}: online {row['online']}, gate {row['gate']}")
    lines.append("### Vendor Fees")
    for row in agenda["pricing"]["vendor_fees"]:
        lines.append(f"- {row['type']}: {row['fee']}")
    lines.append("### Add-ons")
    for row in agenda["pricing"]["add_ons"]:
        lines.append(f"- {row['item']}: {row['price']}")
    lines.append(f"- **Refund Policy**: {agenda['pricing']['refund_policy']}")
    lines.append("")

    lines.append("## Travel & Distance")
    for k, v in agenda["travel_distance"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Zone Layout")
    lines.append(f"- **Total Area Sqft**: {agenda['zone_layout']['total_area_sqft']}")
    for zone in agenda["zone_layout"]["zones"]:
        lines.append(f"- {zone['name']}: {zone['area_sqft']} sqft, cap {zone['capacity']}")
    lines.append(f"- **Crowd Flow**: {agenda['zone_layout']['crowd_flow']}")
    lines.append("")

    lines.append("## Detailed Schedule")
    for block in agenda["detailed_schedule"]:
        lines.append(f"- {block['time']} — {block['block']}")
    lines.append("")

    lines.append("## Activities")
    for a in agenda["activities"]:
        lines.append(f"- {a['name']} ({a['zone']}), cap {a['capacity']}, {a['duration_min']} min, host: {a['host']}")
    lines.append("")

    lines.append("## Resources & Staffing")
    lines.append("### Staffing")
    for s in agenda["resources_staffing"]["staffing"]:
        lines.append(f"- {s['role']}: {s['count']} | {s['shift_a']} / {s['shift_b']}")
    lines.append("### Equipment")
    for e in agenda["resources_staffing"]["equipment"]:
        lines.append(f"- {e['item']}: {e['qty']}")
    lines.append("### Supplies")
    for s in agenda["resources_staffing"]["supplies"]:
        lines.append(f"- {s['item']}: {s['qty']}")
    lines.append("")

    lines.append("## Vendor Operations")
    for k, v in agenda["vendor_operations"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Communications")
    for k, v in agenda["communications"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Safety & Emergency")
    for k, v in agenda["safety_emergency"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Cleaning & Facilities")
    for k, v in agenda["cleaning_facilities"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Budget")
    for k, v in agenda["budget"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    lines.append("## Risks & Contingencies")
    for r in agenda["risk_contingencies"]:
        lines.append(f"- {r['risk']} | P:{r['probability']} I:{r['impact']} | {r['mitigation']}")
    lines.append("")

    lines.append("## Post-Event Deliverables")
    for d in agenda["post_event_deliverables"]:
        lines.append(f"- {d}")
    lines.append("")

    lines.append("## Attendee Summary")
    for k, v in agenda["attendee_summary"].items():
        lines.append(f"- **{k.replace('_', ' ').title()}**: {v}")
    lines.append("")

    return "\n".join(lines)


def default_input() -> EventInput:
    return EventInput(
        event_name="Fairy Fair Agenda Builder - Spring Moon Festival",
        theme="Enchanted Grove Celebration",
        organizer="Fairy Events Collective",
        contact_email="ops@fairyevents.example",
        contact_phone="+1-555-0107",
        date="2026-08-22",
        timezone="EDT",
        venue_name="Willow Park Fairgrounds",
        venue_address="145 Willow Lane, Briar Glen, NY",
        expected_attendance=1200,
        currency="$",
        city_center_distance_miles=7.4,
        airport_distance_miles=19.2,
        train_station_distance_miles=4.1,
    )


def event_input_from_args(args: argparse.Namespace) -> EventInput:
    defaults = default_input()
    return replace(
        defaults,
        event_name=args.event_name if args.event_name is not None else defaults.event_name,
        theme=args.theme if args.theme is not None else defaults.theme,
        organizer=args.organizer if args.organizer is not None else defaults.organizer,
        contact_email=args.contact_email if args.contact_email is not None else defaults.contact_email,
        contact_phone=args.contact_phone if args.contact_phone is not None else defaults.contact_phone,
        date=args.date if args.date is not None else defaults.date,
        timezone=args.timezone if args.timezone is not None else defaults.timezone,
        venue_name=args.venue_name if args.venue_name is not None else defaults.venue_name,
        venue_address=args.venue_address if args.venue_address is not None else defaults.venue_address,
        expected_attendance=args.attendance if args.attendance is not None else defaults.expected_attendance,
        currency=args.currency if args.currency is not None else defaults.currency,
        city_center_distance_miles=args.city_center_miles if args.city_center_miles is not None else defaults.city_center_distance_miles,
        airport_distance_miles=args.airport_miles if args.airport_miles is not None else defaults.airport_distance_miles,
        train_station_distance_miles=args.train_station_miles if args.train_station_miles is not None else defaults.train_station_distance_miles,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Fairy Fair Agenda in JSON and Markdown.")
    parser.add_argument("--output-prefix", default="fairy_fair_agenda", help="Output file prefix")
    parser.add_argument("--event-name", help="Event name")
    parser.add_argument("--theme", help="Theme/tagline")
    parser.add_argument("--organizer", help="Organizer name")
    parser.add_argument("--contact-email", help="Organizer contact email")
    parser.add_argument("--contact-phone", help="Organizer contact phone")
    parser.add_argument("--date", help="Event date (YYYY-MM-DD)")
    parser.add_argument("--timezone", help="Event timezone abbreviation, e.g. EDT")
    parser.add_argument("--venue-name", help="Venue name")
    parser.add_argument("--venue-address", help="Venue address")
    parser.add_argument("--attendance", type=int, help="Expected attendance")
    parser.add_argument("--currency", help="Currency symbol, e.g. $")
    parser.add_argument("--city-center-miles", type=float, help="Distance from city center in miles")
    parser.add_argument("--airport-miles", type=float, help="Distance from nearest airport in miles")
    parser.add_argument("--train-station-miles", type=float, help="Distance from train station in miles")
    args = parser.parse_args()

    event_input = event_input_from_args(args)
    agenda = FairyAgendaBuilder(event_input).build()

    json_path = f"{args.output_prefix}.json"
    md_path = f"{args.output_prefix}.md"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(agenda, f, indent=2)

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(to_markdown(agenda))

    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")


if __name__ == "__main__":
    main()
