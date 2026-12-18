"""Demo data: five made-up Ajax projects with everything filled in.

ELI5: Until the real connectors are switched on, the website needs something to
show. This file invents five believable projects - schedules, submittals, RFIs,
daily logs, deliveries, inspections, budgets and billing - using a fixed random
"seed" so the made-up data is the same every time. Dates are placed around
TODAY, so the demo always looks current.

Nothing here is real: every company, person and figure is fictional.

The schedule is not typed in by hand. We describe each activity's duration and
its links, then run the real CPM engine (services/cpm.py) three times:
  1. from the start date with planned durations  -> the BASELINE
  2. from the start date with "what really happened" durations -> actual progress up to today
  3. from today with progress applied -> the current FORECAST and float
so every date, float value and critical flag in the demo is genuinely computed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta

from sqlmodel import Session, select

from ..config import DEMO_EMAIL_DOMAIN
from ..models import (
    AHJ, RFI, Activity, ActivityLink, BillingPeriod, BudgetLine, ChangeOrder, Company, Contact, DailyLog, Delivery,
    Inspection, ManpowerEntry, Notification, Project, ProjectMember, Submittal, User, utcnow,
)
from ..security import hash_password
from .cpm import Link, Task, add_workdays, compute, to_index

DEMO_PASSWORD = "AjaxOS2026!"

# --------------------------------------------------------------------------- people

DEMO_USERS = [
    # email, name, title, role. The domain is DEMO_EMAIL_DOMAIN ("ajax.example"): reserved for examples, so a demo
    # account can never share an address with a real Ajax employee.
    (f"alex.morgan@{DEMO_EMAIL_DOMAIN}", "Alex Morgan", "Director of Operations", "admin"),
    (f"evelyn.carter@{DEMO_EMAIL_DOMAIN}", "Evelyn Carter", "Vice President, Operations", "executive"),
    (f"priya.shah@{DEMO_EMAIL_DOMAIN}", "Priya Shah", "Senior Project Manager", "project_manager"),
    (f"marcus.bell@{DEMO_EMAIL_DOMAIN}", "Marcus Bell", "General Superintendent", "superintendent"),
    (f"dana.ruiz@{DEMO_EMAIL_DOMAIN}", "Dana Ruiz", "Project Scheduler", "scheduler"),
    (f"sam.whitfield@{DEMO_EMAIL_DOMAIN}", "Sam Whitfield", "Project Engineer", "viewer"),
]

# Someone from outside the company (an owner's rep on one project): shows that CMiC data stays hidden
# from anyone without a company email, whatever their role.
DEMO_GUEST = ("jordan.lee@harborpoint-owner.example.com", "Jordan Lee", "Owner's Representative (outside company)", "viewer")

# Demo databases made before December 2026 used the company's real domain for the demo people. move_demo_emails
# renames them, so old browser previews and demo servers keep working.
LEGACY_DEMO_DOMAIN = "ajaxbuilding.com"


def demo_emails() -> set[str]:
    """Every address a demo account has ever had (today's and the legacy ones): the test for 'is this a demo person?'."""
    now = {e for e, *_ in DEMO_USERS} | {DEMO_GUEST[0]}
    return now | {e.replace(f"@{DEMO_EMAIL_DOMAIN}", f"@{LEGACY_DEMO_DOMAIN}") for e, *_ in DEMO_USERS}


def move_demo_emails(db: Session) -> int:
    """Rename demo accounts still on the legacy domain to DEMO_EMAIL_DOMAIN. Returns how many it renamed."""
    moved = 0
    for email, *_ in DEMO_USERS:
        old = email.replace(f"@{DEMO_EMAIL_DOMAIN}", f"@{LEGACY_DEMO_DOMAIN}")
        u = db.exec(select(User).where(User.email == old)).first()
        if u is not None and db.exec(select(User).where(User.email == email)).first() is None:
            u.email = email
            db.add(u)
            moved += 1
    db.commit()
    return moved


# trade -> (company, city)
TRADES = {
    "General Conditions": ("Ajax Building Company", "Tallahassee"),
    "Sitework": ("Coastal Earthworks", "Tampa"),
    "Site Utilities": ("Tri-State Underground", "Valdosta"),
    "Concrete": ("Keystone Concrete Constructors", "Orlando"),
    "Masonry": ("Heritage Masonry", "Jacksonville"),
    "Structural Steel": ("Ironbridge Steel Erectors", "Atlanta"),
    "Framing & Drywall": ("Summit Drywall & Framing", "Tampa"),
    "Waterproofing": ("Sealtight Waterproofing", "Savannah"),
    "Roofing": ("Apex Roofing Systems", "Mobile"),
    "Glazing": ("Clearview Glass & Glazing", "Charlotte"),
    "Doors & Hardware": ("Precision Door & Hardware", "Tallahassee"),
    "Painting": ("Brightline Painting", "Gainesville"),
    "Flooring": ("Tidewater Flooring", "Pensacola"),
    "Ceilings": ("Acoustic Interiors", "Atlanta"),
    "Casework": ("Oakmont Millwork", "Macon"),
    "Elevator": ("Vertex Elevator", "Charlotte"),
    "Fire Protection": ("Guardian Fire Protection", "Orlando"),
    "Plumbing": ("Riverside Plumbing", "Tampa"),
    "HVAC": ("Polar Mechanical", "Atlanta"),
    "Electrical": ("Brightwire Electric", "Tallahassee"),
    "Low Voltage": ("Netlink Systems", "Charlotte"),
    "Paving": ("Gulfstream Paving", "Pensacola"),
    "Landscaping": ("Greenscape Landscaping", "Tallahassee"),
}
DESIGN_FIRMS = [
    ("Meridian Architecture Group", "architect", "Architect"),
    ("Atlas Structural Engineers", "engineer", "Structural Engineer"),
    ("Current MEP Engineering", "engineer", "MEP Engineer"),
    ("Waypoint Civil", "engineer", "Civil Engineer"),
]
FIRST = ["Jordan", "Taylor", "Chris", "Morgan", "Casey", "Jamie", "Riley", "Avery", "Drew", "Quinn", "Reese", "Blake",
         "Cameron", "Logan", "Hayden", "Parker", "Rowan", "Skyler", "Emerson", "Finley"]
LAST = ["Hughes", "Patel", "Nguyen", "Brooks", "Foster", "Ramirez", "Coleman", "Price", "Bennett", "Ward", "Sanders",
        "Hayes", "Myers", "Long", "Ross", "Powell", "Jenkins", "Perry", "Russell", "Griffin"]

# --------------------------------------------------------------------------- building departments
# Portal links point to each jurisdiction's public permitting / inspection portal.
# Field teams can edit these on the AHJ Portals page.
AHJS = [
    # name, jurisdiction, inspection portal, phone (from each jurisdiction's own published pages, Dec 2026)
    ("City of Tampa Construction Services", "City of Tampa, FL", "https://aca-prod.accela.com/TAMPA/Default.aspx", ""),
    ("City of Tallahassee Building Inspection", "City of Tallahassee / Leon County, FL", "https://tlcgis.org/permitportal", "(850) 891-7001"),
    ("City of Atlanta Office of Buildings", "City of Atlanta, GA", "https://aca.accela.com/Atlanta_Ga", "(404) 330-6150"),
    ("Mecklenburg County Code Enforcement", "Charlotte / Mecklenburg County, NC", "https://aca-prod.accela.com/MECKLENBURG/Home.html", "(980) 314-2633"),
    ("City of Pensacola Building Inspections", "City of Pensacola, FL", "https://www.cityofpensacola.com", ""),
]

# --------------------------------------------------------------------------- projects


@dataclass
class ProjectSpec:
    """The recipe for one fictional demo project: number, name, client, sector, address, stage, value, start date and how
    far along it is."""
    number: str
    name: str
    client: str
    sector: str
    address: str
    city: str
    state: str
    value: int  # dollars
    start_offset: int  # calendar days from today (negative = started in the past)
    floors: int
    slip: float  # how much slower than planned the work really went (1.0 = on plan)
    cost_drift: float  # forecast cost over/under budget (0.03 = 3% over)
    bill_ratio: float  # billed / earned (below 1 = underbilled)
    hue: int
    ahj_index: int
    scale: float = 1.5  # stretches the template durations to this job's size
    stage: str = "Construction"
    members: list[str] = field(default_factory=list)


PROJECTS = [
    ProjectSpec("24-031", "Harbor Point Medical Office Building", "Bayside Health Partners", "Healthcare",
                "4100 Harbor Point Blvd", "Tampa", "FL", 48_600_000, -330, 4, 1.05, 0.012, 0.975, 212, 0, scale=1.5),
    ProjectSpec("24-047", "Seminole Ridge High School Addition", "Capital Region School Board", "K-12 Education",
                "2200 Ridgeway Dr", "Tallahassee", "FL", 62_300_000, -385, 3, 1.17, 0.021, 0.955, 198, 1, scale=1.65),
    ProjectSpec("25-008", "Peachtree Gateway Data Hall 2", "Northline Digital Infrastructure", "Mission Critical",
                "900 Gateway Pkwy", "Atlanta", "GA", 118_900_000, -270, 2, 1.09, 0.047, 0.94, 224, 2, scale=1.9),
    ProjectSpec("25-019", "Queens Crossing Senior Living", "Evergreen Senior Communities", "Senior Living",
                "1850 Queens Crossing Rd", "Charlotte", "NC", 36_400_000, -55, 4, 1.02, -0.004, 1.01, 205, 3, scale=1.45),
    ProjectSpec("23-112", "Gulf Breeze Public Safety Complex", "Emerald Coast Municipal Authority", "Government",
                "700 Bayfront Pkwy", "Pensacola", "FL", 29_700_000, -478, 2, 1.06, 0.008, 0.99, 218, 4, scale=1.62, stage="Closeout"),
]

# --------------------------------------------------------------------------- schedule template


@dataclass
class T:
    """One activity in the demo schedule template: key, name, WBS area, duration, trade and the activities it follows."""
    key: str
    name: str
    wbs: str
    dur: int
    trade: str = "General Conditions"
    preds: list = field(default_factory=list)  # keys, or (key, kind, lag)
    ms: bool = False


def schedule_template(floors: int) -> list[T]:
    """A typical mid-rise build, sequenced the way a scheduler would link it."""
    rows: list[T] = []
    add = rows.append
    lv = [f"Level {i}" for i in range(1, floors + 1)]
    tiers = lv[1:] + ["Roof"]  # elevated decks

    add(T("NTP", "Notice to Proceed", "Milestones", 0, ms=True))
    add(T("PERMIT", "Building Permit Issued", "Preconstruction", 0, preds=[("NTP", "FS", 20)], ms=True))
    add(T("BUYOUT", "Subcontract Buyout", "Preconstruction", 30, preds=["NTP"]))
    add(T("MOB", "Mobilize & Site Setup", "Sitework", 5, preds=["NTP"]))
    add(T("EROS", "Erosion Control & Clearing", "Sitework", 8, "Sitework", ["MOB"]))
    add(T("GRAD", "Mass Grading & Building Pad", "Sitework", 15, "Sitework", ["EROS"]))
    add(T("STORM", "Storm Drainage", "Sitework", 12, "Site Utilities", ["GRAD"]))
    add(T("UTIL", "Site Water & Sanitary", "Sitework", 10, "Site Utilities", [("GRAD", "SS", 5)]))
    add(T("FTG", "Excavate & Pour Footings", "Foundations", 15, "Concrete", ["GRAD", "PERMIT"]))
    add(T("USLAB", "Underslab Plumbing & Electrical", "Foundations", 10, "Plumbing", ["FTG"]))
    add(T("SOG", "Slab on Grade", "Foundations", 8, "Concrete", ["USLAB"]))
    prev = "FTG"
    for i, tier in enumerate(tiers):
        add(T(f"STL{i}", f"Steel Erection & Deck - {tier}", "Structure", 12, "Structural Steel", [prev] + (["BUYOUT"] if i == 0 else [])))
        prev = f"STL{i}"
        if tier != "Roof":
            add(T(f"SOD{i}", f"Slab on Deck - {tier}", "Structure", 6, "Concrete", [f"STL{i}"]))
    roof = f"STL{len(tiers) - 1}"
    add(T("GEAR", "Main Electrical Gear Set", "Building Systems", 5, "Electrical", ["SOG"]))
    add(T("EXTF", "Exterior Framing & Sheathing", "Envelope", 25, "Framing & Drywall", [roof]))
    add(T("AVB", "Air & Vapor Barrier", "Envelope", 15, "Waterproofing", [("EXTF", "SS", 10)]))
    add(T("ROOF", "Roofing", "Envelope", 20, "Roofing", [roof]))
    add(T("WIN", "Windows & Storefront", "Envelope", 20, "Glazing", ["AVB"]))
    add(T("CW", "Curtain Wall", "Envelope", 25, "Glazing", [("AVB", "SS", 5)]))
    add(T("VEN", "Masonry Veneer", "Envelope", 30, "Masonry", ["AVB"]))
    add(T("DRYIN", "Building Dried-In", "Milestones", 0, preds=["ROOF", "WIN", "CW"], ms=True))
    add(T("RTU", "Set Rooftop HVAC Units", "Building Systems", 5, "HVAC", ["ROOF"]))
    add(T("ELEV", "Elevator Installation", "Building Systems", 30, "Elevator", ["DRYIN"]))
    add(T("PWR", "Permanent Power Energized", "Milestones", 0, preds=["GEAR", ("DRYIN", "FS", 10)], ms=True))

    for i, level in enumerate(lv):
        slab = "SOG" if i == 0 else f"SOD{i - 1}"
        above = f"SOD{i}" if i < len(lv) - 1 else roof
        n = i + 1
        add(T(f"OH{n}", f"Overhead MEP Rough-In - {level}", f"Interiors / {level}", 15, "HVAC",
              [above] + ([(f"OH{n - 1}", "SS", 10)] if i else [])))
        add(T(f"FS{n}", f"Fire Sprinkler Rough-In - {level}", f"Interiors / {level}", 10, "Fire Protection", [(f"OH{n}", "SS", 5)]))
        add(T(f"FR{n}", f"Interior Framing - {level}", f"Interiors / {level}", 15, "Framing & Drywall",
              [slab, f"OH{n}"] + ([(f"FR{n - 1}", "SS", 10)] if i else [])))
        add(T(f"IW{n}", f"In-Wall MEP Rough-In - {level}", f"Interiors / {level}", 12, "Electrical", [f"FR{n}"]))
        add(T(f"IWI{n}", f"In-Wall Inspection - {level}", f"Interiors / {level}", 2, preds=[f"IW{n}", f"FS{n}"]))
        add(T(f"DW{n}", f"Drywall Hang & Finish - {level}", f"Interiors / {level}", 20, "Framing & Drywall",
              [f"IWI{n}", "DRYIN"] + ([(f"DW{n - 1}", "SS", 8)] if i else [])))
        add(T(f"CG{n}", f"Ceiling Grid - {level}", f"Interiors / {level}", 10, "Ceilings", [f"DW{n}"]))
        add(T(f"PT{n}", f"Paint - {level}", f"Interiors / {level}", 10, "Painting", [(f"DW{n}", "FS", 2)]))
        add(T(f"FL{n}", f"Flooring - {level}", f"Interiors / {level}", 10, "Flooring", [f"PT{n}"]))
        add(T(f"CW{n}", f"Doors, Hardware & Casework - {level}", f"Interiors / {level}", 12, "Casework", [f"PT{n}"]))
        add(T(f"TR{n}", f"MEP Trim-Out - {level}", f"Interiors / {level}", 10, "Electrical", [f"CG{n}", "PWR"]))

    last = len(lv)
    add(T("PAVE", "Paving & Curbs", "Sitework", 15, "Paving", ["STORM", "UTIL", "DRYIN", "VEN"]))  # scaffold down first
    add(T("LAND", "Landscaping & Site Finishes", "Sitework", 12, "Landscaping", ["PAVE"]))
    add(T("TAB", "HVAC Startup, Testing & Balancing", "Commissioning", 15, "HVAC", ["RTU", "PWR"] + [f"TR{n}" for n in range(1, last + 1)]))
    add(T("FA", "Fire Alarm Testing", "Commissioning", 5, "Low Voltage", [f"TR{n}" for n in range(1, last + 1)]))
    add(T("CX", "Functional Commissioning", "Commissioning", 15, preds=["TAB", "FA", "ELEV"]))
    add(T("FINALS", "Final Inspections (Building, MEP, Fire)", "Closeout", 10, preds=["CX", "LAND"] + [f"FL{n}" for n in range(1, last + 1)]
          + [f"CW{n}" for n in range(1, last + 1)]))
    add(T("CO", "Certificate of Occupancy", "Milestones", 0, preds=["FINALS"], ms=True))
    add(T("PUNCH", "Punch List", "Closeout", 15, preds=[("FINALS", "SS", 0)]))
    add(T("SC", "Substantial Completion", "Milestones", 0, preds=["CO", "PUNCH"], ms=True))
    add(T("CLOSE", "Closeout Documents & Training", "Closeout", 20, preds=["SC"]))
    add(T("FC", "Final Completion", "Milestones", 0, preds=["CLOSE"], ms=True))
    return rows


def _links(rows: list[T]) -> list[tuple[str, str, str, int]]:
    """The template's 'follows' lists turned into links (predecessor, successor, type, lag)."""
    out = []
    for r in rows:
        for p in r.preds:
            key, kind, lag = (p, "FS", 0) if isinstance(p, str) else p
            out.append((key, r.key, kind, lag))
    return out


# --------------------------------------------------------------------------- submittal catalogue
# (spec section, title, activity key it feeds, lead time in calendar days, kinds)
SUBMITTALS = [
    ("03 30 00 - Cast-in-Place Concrete", "Concrete Mix Designs", "FTG", 14, ["Product Data"]),
    ("03 20 00 - Concrete Reinforcing", "Reinforcing Steel", "FTG", 21, ["Shop Drawings"]),
    ("05 12 00 - Structural Steel Framing", "Structural Steel", "STL0", 70, ["Shop Drawings", "Calculations"]),
    ("05 31 00 - Steel Decking", "Steel Deck", "STL0", 45, ["Product Data", "Shop Drawings"]),
    ("05 50 00 - Metal Fabrications", "Stairs & Railings", "DRYIN", 50, ["Shop Drawings"]),
    ("07 27 26 - Fluid-Applied Membrane Air Barriers", "Air Barrier System", "AVB", 21, ["Product Data", "Mockups"]),
    ("07 54 23 - TPO Roofing", "TPO Roofing System", "ROOF", 30, ["Product Data", "Shop Drawings"]),
    ("07 92 00 - Joint Sealants", "Joint Sealants", "WIN", 14, ["Product Data", "Samples"]),
    ("04 20 00 - Unit Masonry", "Brick Veneer", "VEN", 45, ["Samples", "Product Data"]),
    ("08 41 13 - Aluminum-Framed Storefronts", "Storefront System", "WIN", 60, ["Shop Drawings", "Product Data"]),
    ("08 44 13 - Glazed Curtain Walls", "Curtain Wall System", "CW", 100, ["Shop Drawings", "Calculations", "Samples"]),
    ("08 11 13 - Hollow Metal Doors and Frames", "Hollow Metal Doors & Frames", "CW1", 56, ["Shop Drawings"]),
    ("08 71 00 - Door Hardware", "Door Hardware Schedule", "CW1", 63, ["Product Data"]),
    ("09 21 16 - Gypsum Board Assemblies", "Gypsum Board Assemblies", "FR1", 14, ["Product Data"]),
    ("09 51 13 - Acoustical Panel Ceilings", "Acoustical Ceilings", "CG1", 28, ["Product Data", "Samples"]),
    ("09 65 19 - Resilient Tile Flooring", "Resilient Flooring", "FL1", 35, ["Product Data", "Samples"]),
    ("09 91 23 - Interior Painting", "Paint Colors & Products", "PT1", 10, ["Samples"]),
    ("12 36 61 - Solid Surface Countertops", "Countertops", "CW1", 42, ["Shop Drawings", "Samples"]),
    ("14 21 00 - Machine Room-Less Elevators", "Elevators", "ELEV", 120, ["Shop Drawings", "Product Data"]),
    ("21 13 13 - Wet-Pipe Sprinkler Systems", "Fire Sprinkler Layout", "FS1", 30, ["Shop Drawings", "Calculations"]),
    ("22 11 16 - Domestic Water Piping", "Domestic Water Piping", "USLAB", 14, ["Product Data"]),
    ("22 40 00 - Plumbing Fixtures", "Plumbing Fixtures", "TR1", 45, ["Product Data"]),
    ("23 74 13 - Packaged Rooftop Air-Conditioning Units", "Rooftop Units", "RTU", 150, ["Product Data", "Shop Drawings"]),
    ("23 31 13 - Metal Ducts", "Ductwork Coordination", "OH1", 21, ["Shop Drawings"]),
    ("26 24 13 - Switchboards", "Main Switchboard", "GEAR", 180, ["Shop Drawings"]),
    ("26 51 00 - Interior Lighting", "Light Fixtures", "TR1", 56, ["Product Data"]),
    ("28 46 21 - Fire Alarm", "Fire Alarm System", "FA", 42, ["Shop Drawings", "Product Data"]),
    ("32 12 16 - Asphalt Paving", "Asphalt Mix Design", "PAVE", 10, ["Product Data"]),
    ("32 93 00 - Plants", "Landscape Plant Material", "LAND", 30, ["Samples"]),
]

SECTION_TRADE = {
    "03": "Concrete", "04": "Masonry", "05": "Structural Steel", "07": "Waterproofing", "08": "Glazing", "09": "Framing & Drywall",
    "12": "Casework", "14": "Elevator", "21": "Fire Protection", "22": "Plumbing", "23": "HVAC", "26": "Electrical",
    "28": "Low Voltage", "32": "Paving",
}

RFI_SUBJECTS = [
    ("Structural and architectural grid mismatch at Line C", "05 12 00", "S-201"),
    ("Slab depression depth at restrooms", "03 30 00", "S-101"),
    ("Curtain wall anchor embed spacing", "08 44 13", "A-501"),
    ("Door hardware set missing for Door 214", "08 71 00", "A-601"),
    ("Duct routing conflict with beam at corridor", "23 31 13", "M-201"),
    ("Sprinkler main clearance above corridor ceiling", "21 13 13", "FP-201"),
    ("Roof drain locations vs. joist layout", "22 14 00", "P-301"),
    ("Fire rating at shaft wall assembly", "09 21 16", "A-401"),
    ("Paint color schedule not issued", "09 91 23", "A-701"),
    ("Flooring transition detail at main lobby", "09 65 19", "A-702"),
    ("Working clearance at electrical room 108", "26 24 13", "E-101"),
    ("Footing elevation at A-1 differs from geotech report", "03 30 00", "S-001"),
    ("Lap splice length at grade beams", "03 20 00", "S-102"),
    ("Storefront head detail at entry canopy", "08 41 13", "A-502"),
    ("Masonry control joint spacing", "04 20 00", "A-301"),
    ("Elevator pit depth discrepancy", "14 21 00", "A-201"),
    ("RTU curb size vs. structural roof opening", "23 74 13", "S-301"),
    ("Generator pad size and location", "26 32 13", "E-001"),
    ("Site lighting pole base detail", "26 56 00", "E-002"),
    ("Below-grade wall waterproofing termination", "07 13 00", "A-302"),
    ("Ceiling height conflict in Corridor 2", "09 51 13", "A-801"),
    ("Specified plumbing fixture discontinued", "22 40 00", "P-401"),
    ("Countertop material substitution request", "12 36 61", "A-901"),
    ("Exterior signage blocking requirements", "10 14 00", "A-303"),
    ("Fire alarm device locations at atrium", "28 46 21", "FA-201"),
    ("Access control hardware coordination", "08 71 00", "T-101"),
    ("Low-voltage pathway sizing at IDF rooms", "27 05 28", "T-201"),
    ("Grease interceptor location", "22 13 00", "P-001"),
    ("Expansion joint cover at Level 2", "07 95 13", "A-503"),
    ("Stair handrail extension at landing", "05 52 13", "A-504"),
    ("ADA clearance at reception desk", "12 36 61", "A-902"),
    ("Window sill height in exam rooms", "08 51 13", "A-505"),
    ("Smoke damper access panel locations", "23 33 00", "M-301"),
    ("Roof hatch location and ladder", "07 72 00", "A-304"),
    ("Retaining wall drainage detail", "31 32 00", "C-501"),
    ("Exterior slab concrete mix", "03 30 00", "C-201"),
    ("Transformer pad clearances", "26 12 00", "E-003"),
    ("Data room cooling requirements", "23 81 26", "M-401"),
    ("Lightning protection scope", "26 41 00", "E-501"),
    ("Med gas zone valve box locations", "22 63 00", "P-501"),
]

MATERIALS = {
    "Concrete": ["Rebar bundles", "Ready-mix concrete (8 CY)", "Form lumber"],
    "Structural Steel": ["Steel beams & columns", "Metal deck bundles", "Joists"],
    "Framing & Drywall": ["Metal studs & track", "Gypsum board", "Exterior sheathing"],
    "Waterproofing": ["Air barrier membrane", "Flashing & sealants"],
    "Roofing": ["TPO membrane rolls", "Roof insulation"],
    "Glazing": ["Storefront frames", "Curtain wall units", "Insulated glass units"],
    "Masonry": ["Face brick pallets", "Mortar & masonry ties"],
    "HVAC": ["Ductwork", "Rooftop unit (crane pick)", "VAV boxes"],
    "Electrical": ["Conduit & wire", "Light fixtures", "Panelboards"],
    "Plumbing": ["Cast iron pipe", "Plumbing fixtures", "PEX & fittings"],
    "Fire Protection": ["Sprinkler pipe", "Sprinkler heads & fittings"],
    "Ceilings": ["Ceiling grid", "Acoustical tile"],
    "Painting": ["Paint & primer"],
    "Flooring": ["LVT cartons", "Carpet tile"],
    "Casework": ["Millwork & casework", "Countertops"],
    "Elevator": ["Elevator rails & cab"],
    "Paving": ["Asphalt (truckloads)"],
    "Landscaping": ["Trees & shrubs", "Sod"],
    "Sitework": ["Silt fence & stone"],
    "Site Utilities": ["Storm pipe & structures", "Water main & fittings"],
}

INSPECTIONS = [
    # activity key, inspection type, discipline
    ("FTG", "Footing / Foundation", "Building"),
    ("USLAB", "Underslab Plumbing", "Plumbing"),
    ("USLAB", "Underslab Electrical", "Electrical"),
    ("SOG", "Slab Pre-Pour", "Building"),
    ("EXTF", "Sheathing / Nailing", "Building"),
    ("ROOF", "Roofing In-Progress", "Building"),
    ("IWI1", "In-Wall Rough (Bldg/MEP) - Level 1", "Building"),
    ("IWI2", "In-Wall Rough (Bldg/MEP) - Level 2", "Building"),
    ("IWI3", "In-Wall Rough (Bldg/MEP) - Level 3", "Building"),
    ("IWI4", "In-Wall Rough (Bldg/MEP) - Level 4", "Building"),
    ("FS1", "Sprinkler Hydrostatic Test - Level 1", "Fire"),
    ("FS2", "Sprinkler Hydrostatic Test - Level 2", "Fire"),
    ("DW1", "Above-Ceiling - Level 1", "Building"),
    ("DW2", "Above-Ceiling - Level 2", "Building"),
    ("PWR", "Permanent Power Release", "Electrical"),
    ("ELEV", "Elevator State Inspection", "Building"),
    ("FA", "Fire Alarm Acceptance Test", "Fire"),
    ("FINALS", "Building Final", "Building"),
    ("FINALS", "Fire Marshal Final", "Fire"),
]

BUDGET = [
    # cost code, description, category, share of contract, schedule keys whose progress drives cost
    ("01-1000", "General Conditions", "GCs", 0.060, None),
    ("01-5000", "General Requirements", "GRs", 0.030, None),
    ("01-9000", "Insurance & Bonds", "Insurance", 0.016, None),
    ("02-4100", "Demolition & Site Clearing", "Trades", 0.010, ["EROS"]),
    ("31-2000", "Earthwork & Grading", "Trades", 0.040, ["GRAD"]),
    ("33-0000", "Site Utilities", "Trades", 0.030, ["STORM", "UTIL"]),
    ("03-3000", "Cast-in-Place Concrete", "Trades", 0.085, ["FTG", "SOG", "SOD"]),
    ("04-2000", "Masonry", "Trades", 0.030, ["VEN"]),
    ("05-1200", "Structural Steel & Deck", "Trades", 0.095, ["STL"]),
    ("06-1000", "Rough Carpentry", "Trades", 0.012, ["EXTF"]),
    ("07-0000", "Thermal & Moisture Protection", "Trades", 0.050, ["AVB", "ROOF"]),
    ("08-0000", "Openings & Glazing", "Trades", 0.070, ["WIN", "CW"]),
    ("09-2100", "Framing & Drywall", "Trades", 0.060, ["FR", "DW"]),
    ("09-0000", "Finishes (Ceilings, Paint, Flooring)", "Trades", 0.045, ["CG", "PT", "FL"]),
    ("10-0000", "Specialties", "Trades", 0.008, ["CW"]),
    ("12-3600", "Casework & Countertops", "Trades", 0.015, ["CW"]),
    ("14-2000", "Elevators", "Trades", 0.020, ["ELEV"]),
    ("21-0000", "Fire Suppression", "Trades", 0.020, ["FS"]),
    ("22-0000", "Plumbing", "Trades", 0.045, ["USLAB", "OH", "TR"]),
    ("23-0000", "HVAC", "Trades", 0.095, ["OH", "RTU", "TAB"]),
    ("26-0000", "Electrical", "Trades", 0.085, ["GEAR", "IW", "TR"]),
    ("27-0000", "Communications & Low Voltage", "Trades", 0.015, ["IW", "FA"]),
    ("32-1200", "Paving & Site Improvements", "Trades", 0.015, ["PAVE", "LAND"]),
    ("99-0100", "Contingency", "Contingency", 0.020, None),
    ("99-9000", "Fee", "Fee", 0.035, None),
]

CHANGE_REASONS = ["Owner request", "Design error/omission", "Unforeseen condition", "Value engineering", "Allowance reconciliation",
                  "Code requirement"]
CHANGE_TITLES = ["Additional data drops in exam rooms", "Revised lobby finishes", "Unsuitable soils at Building pad",
                 "Added generator receptacles", "Upgrade to impact-rated glazing at stair", "Credit for deleted canopy",
                 "Additional fire dampers per AHJ comment", "Relocated transformer pad", "Owner security camera package",
                 "Revised casework layout - Level 2", "Additional roof walkway pads", "Owner-added signage package",
                 "Rock removal at storm line", "Revised site lighting fixtures"]

WEATHER = ["Sunny", "Mostly sunny", "Partly cloudy", "Cloudy", "Light rain", "Scattered showers", "Thunderstorms"]


# --------------------------------------------------------------------------- helpers


def _month_ends(start: date, end: date) -> list[date]:
    """Every month-end from start's month up to (and including) the last one on/before end."""
    out, y, m = [], start.year, start.month
    while True:
        nxt = date(y + (m == 12), m % 12 + 1, 1)
        me = nxt - timedelta(days=1)
        if me > end:
            return out
        out.append(me)
        y, m = nxt.year, nxt.month


def _smoothstep(x: float) -> float:
    """An S-shaped 0..1 curve - the classic shape of cumulative construction cost."""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _person(rng: random.Random) -> str:
    """A made-up person's name for demo data."""
    return f"{rng.choice(FIRST)} {rng.choice(LAST)}"


def _phone(rng: random.Random) -> str:
    """A made-up 555 phone number for demo data."""
    return f"({rng.randint(200, 989)}) 555-{rng.randint(1000, 9999)}"


# --------------------------------------------------------------------------- the seeding


def seed_demo(db: Session, today: date | None = None) -> bool:
    """Fill an EMPTY database with demo data. Returns False (and does nothing) if users already exist."""
    if db.exec(select(User)).first():
        return False
    today = today or date.today()
    rng = random.Random(2026)

    users = {}
    for email, name, title, role in DEMO_USERS:
        u = User(email=email, name=name, title=title, role=role, password_hash=hash_password(DEMO_PASSWORD))
        db.add(u)
        users[role] = u

    companies: dict[str, Company] = {}
    for trade, (name, city) in TRADES.items():
        c = Company(name=name, kind="ajax" if trade == "General Conditions" else "subcontractor", trade=trade, city=city,
                    phone=_phone(rng), email=f"office@{name.lower().replace(' ', '').replace('&', '')[:18]}.example.com",
                    source="procore")
        db.add(c)
        companies[trade] = c
    for name, kind, trade in DESIGN_FIRMS:
        c = Company(name=name, kind=kind, trade=trade, city="Atlanta", phone=_phone(rng),
                    email=f"info@{name.lower().replace(' ', '')[:18]}.example.com", source="procore")
        db.add(c)
        companies[trade] = c
    db.flush()
    for c in companies.values():
        for title in (["Project Manager", "Superintendent"] if c.kind != "architect" else ["Project Architect", "Principal"]):
            nm = _person(rng)
            db.add(Contact(company_id=c.id, name=nm, title=title, phone=_phone(rng),
                           email=f"{nm.lower().replace(' ', '.')}@example.com", source="procore"))

    ahjs = []
    for name, juris, url, phone in AHJS:
        a = AHJ(name=name, jurisdiction=juris, portal_url=url, phone=phone,
                notes="Demo entry - confirm the exact inspection-request page for this jurisdiction.")
        db.add(a)
        ahjs.append(a)
    db.flush()

    for spec in PROJECTS:
        _seed_project(db, rng, spec, today, users, companies, ahjs)

    db.commit()
    return True


def _seed_project(db, rng, spec: ProjectSpec, today, users, companies, ahjs) -> None:
    """Build one complete demo project: schedule with CPM dates, submittals, RFIs, daily logs, deliveries, inspections,
    budget, change orders and billing months - all fictional, all consistent with each other."""
    start = today + timedelta(days=spec.start_offset)
    while start.weekday() >= 5:
        start += timedelta(days=1)
    p = Project(
        number=spec.number, name=spec.name, client=spec.client, sector=spec.sector, address=spec.address, city=spec.city,
        state=spec.state, stage=spec.stage, contract_value_cents=spec.value * 100, start_date=start,
        project_manager=users["project_manager"].name if spec.number in ("24-031", "25-019") else _person(rng),
        superintendent=users["superintendent"].name if spec.number in ("24-031", "24-047") else _person(rng),
        project_executive=users["executive"].name, scheduler=users["scheduler"].name, accent_hue=spec.hue,
        procore_project_id=None, p6_project_id=None, cmic_job_code=spec.number.replace("-", ""), source="ajaxos",
        timezone="America/New_York" if spec.state != "AL" else "America/Chicago",
    )
    db.add(p)
    db.flush()
    for role in ("project_manager", "superintendent", "scheduler", "viewer"):
        if role in ("project_manager", "superintendent") and getattr(p, role) != users[role].name:
            continue
        db.add(ProjectMember(project_id=p.id, user_id=users[role].id))

    # ---- schedule ------------------------------------------------------------------------
    rows = schedule_template(spec.floors)
    for r in rows:  # size the template to this job
        r.dur = round(r.dur * spec.scale)
    links = _links(rows)
    key_ids = {r.key: i for i, r in enumerate(rows, 1)}
    cpm_links = [Link(key_ids[a], key_ids[b], k, lag) for a, b, k, lag in links]

    baseline = compute([Task(key_ids[r.key], r.dur) for r in rows], cpm_links, start)
    contract_finish = baseline.finish + timedelta(days=7)  # a week of owner-agreed buffer
    p.contract_completion = contract_finish

    # "What really happened": each activity ran a little faster or slower than planned.
    real_dur = {}
    for r in rows:
        if r.dur == 0:
            real_dur[r.key] = 0
        else:
            real_dur[r.key] = max(1, round(r.dur * rng.uniform(0.92, spec.slip + 0.12)))
    actual = compute([Task(key_ids[r.key], real_dur[r.key]) for r in rows], cpm_links, start)

    acts: dict[str, Activity] = {}
    for n, r in enumerate(rows):
        b = baseline.tasks[key_ids[r.key]]
        a_run = actual.tasks[key_ids[r.key]]
        act = Activity(
            project_id=p.id, code=f"A{1000 + n * 10}", name=r.name, wbs=r.wbs, trade=r.trade,
            responsible=companies[r.trade].name, duration_days=r.dur, remaining_days=r.dur, is_milestone=r.ms,
            baseline_start=b.early_start, baseline_finish=b.early_finish, sort_order=n, source="p6", source_id=f"DEMO-{r.key}",
        )
        if a_run.early_finish < today or (r.ms and a_run.early_start <= today):
            act.actual_start, act.actual_finish = a_run.early_start, a_run.early_finish
            act.pct_complete, act.remaining_days = 100.0, 0
        elif a_run.early_start <= today:
            act.actual_start = a_run.early_start
            done = to_index(today) - to_index(a_run.early_start)
            total = max(real_dur[r.key], 1)
            act.pct_complete = round(min(95.0, done / total * 100), 0)
            act.remaining_days = max(1, total - done)
        db.add(act)
        acts[r.key] = act
    db.flush()
    for a, b, kind, lag in links:
        db.add(ActivityLink(project_id=p.id, predecessor_id=acts[a].id, successor_id=acts[b].id, kind=kind, lag_days=lag))
    db.flush()

    forecast = compute(
        [Task(acts[r.key].id, r.dur, acts[r.key].remaining_days, acts[r.key].actual_start, acts[r.key].actual_finish) for r in rows],
        [Link(acts[a].id, acts[b].id, k, lag) for a, b, k, lag in links],
        today, contract_finish,
    )
    for act in acts.values():
        res = forecast.tasks[act.id]
        act.early_start, act.early_finish = res.early_start, res.early_finish
        act.late_start, act.late_finish = res.late_start, res.late_finish
        act.total_float, act.is_critical = res.total_float, res.critical
        db.add(act)

    def act_start(key: str) -> date | None:
        """When a template activity starts (actual if it has started, otherwise planned)."""
        a = acts.get(key)
        return (a.actual_start or a.early_start) if a else None

    # ---- submittals -----------------------------------------------------------------------
    for section, title, key, lead, kinds in SUBMITTALS:
        act = acts.get(key) or acts.get(key.rstrip("0123456789") + "1")
        if act is None:
            continue
        trade = SECTION_TRADE.get(section[:2], "General Conditions")
        sub = companies[trade]
        need = (act.actual_start or act.early_start) - timedelta(days=5)
        for k_i, kind in enumerate(kinds, 1):
            submit_by = need - timedelta(days=lead + 21 + rng.randint(0, 10))
            s = Submittal(
                project_id=p.id, number=f"{section[:8]}-{k_i:03d}", spec_section=section, title=f"{title} - {kind}", kind=kind,
                responsible_company=sub.name, submit_by=submit_by, lead_time_days=lead, required_on_site=need,
                activity_id=act.id, source="procore", source_id=f"DEMO-{p.number}-{section[:8]}-{k_i}",
                description=f"{kind} for {title.lower()} per specification section {section}.",
            )
            if act.actual_start or submit_by < today - timedelta(days=35):
                s.sent_to_design = submit_by + timedelta(days=rng.randint(-3, 6))
                s.due_from_design = s.sent_to_design + timedelta(days=14)
                s.returned = s.due_from_design + timedelta(days=rng.randint(-4, 8))
                roll = rng.random()
                if s.returned > today:
                    s.returned = None
                    s.status, s.ball_in_court = "Submitted", "Meridian Architecture Group"
                elif roll < 0.12 and not act.actual_start:
                    s.status, s.ball_in_court, s.revision = "Revise & Resubmit", sub.name, 1
                else:
                    s.status = "Approved" if roll < 0.62 else "Approved as Noted"
                    s.ball_in_court = ""
                    if act.actual_finish:
                        s.status = "Closed"
            elif submit_by < today:
                if rng.random() < 0.55:
                    s.sent_to_design = submit_by + timedelta(days=rng.randint(0, 4))
                    if s.sent_to_design > today:
                        s.sent_to_design = today - timedelta(days=1)
                    s.due_from_design = s.sent_to_design + timedelta(days=14)
                    s.status, s.ball_in_court = "Submitted", "Meridian Architecture Group"
                else:
                    s.status, s.ball_in_court = "Open", sub.name  # overdue from the sub
            else:
                s.status, s.ball_in_court = ("Draft" if submit_by > today + timedelta(days=60) else "Open"), sub.name
            db.add(s)

    # ---- RFIs -----------------------------------------------------------------------------
    elapsed = max((today - start).days, 1)
    n_rfis = min(len(RFI_SUBJECTS), max(6, int(elapsed / 9)))
    subjects = rng.sample(RFI_SUBJECTS, n_rfis)
    created_days = sorted(rng.randint(5, max(6, elapsed)) for _ in subjects)
    for i, ((subject, sect, sheet), offset) in enumerate(zip(subjects, created_days), 1):
        created = start + timedelta(days=offset)
        if created > today:
            created = today
        due = created + timedelta(days=7)
        designer = rng.choice(["Meridian Architecture Group", "Atlas Structural Engineers", "Current MEP Engineering"])
        rfi = RFI(
            project_id=p.id, number=i, subject=subject, spec_section=sect, drawing_ref=sheet, created=created, due=due,
            created_by=p.project_manager, assignee=designer, location=rng.choice(["Level 1", "Level 2", "Roof", "Site", "Core", "Lobby"]),
            question=f"Please clarify: {subject.lower()}. Refer to {sheet} and specification section {sect}. "
                     f"Field conditions require direction before work proceeds in this area.",
            source="procore", source_id=f"DEMO-{p.number}-RFI-{i}",
        )
        age = (today - created).days
        if age > 12 and rng.random() < 0.88:
            rfi.status, rfi.closed = "Closed", created + timedelta(days=rng.randint(3, 12))
            rfi.answer = "Proceed as detailed in the attached sketch. No change to contract sum or time." if rng.random() < 0.7 \
                else "Revised detail issued; contractor to submit pricing for the change."
            rfi.ball_in_court = ""
        else:
            rfi.status = "Open"
            rfi.ball_in_court = designer if rng.random() < 0.75 else "Ajax Building Company"
        rfi.cost_impact = rng.choices(["No", "Yes", "TBD"], [6, 2, 2])[0]
        rfi.cost_impact_cents = rng.randint(15, 180) * 100_000 if rfi.cost_impact == "Yes" else 0
        rfi.schedule_impact = rng.choices(["No", "Yes", "TBD"], [7, 1, 2])[0]
        rfi.schedule_impact_days = rng.randint(1, 8) if rfi.schedule_impact == "Yes" else 0
        nearby = [a for a in acts.values() if a.early_start and abs((a.early_start - created).days) < 40 and not a.is_milestone]
        if nearby:
            rfi.activity_id = rng.choice(nearby).id
        db.add(rfi)

    # ---- daily logs, deliveries (only while the job is active) ------------------------------
    log_days = []
    d = today - timedelta(days=34)
    while d <= today:
        if d.weekday() < 5 and d >= start:
            log_days.append(d)
        d += timedelta(days=1)

    for day in log_days:
        working = [a for a in acts.values() if not a.is_milestone and a.actual_start and a.actual_start <= day
                   and (a.actual_finish is None or a.actual_finish >= day)]
        cond_am, cond_pm = rng.choice(WEATHER[:4]), rng.choice(WEATHER)
        hi = rng.randint(62, 78) if spec.state != "FL" else rng.randint(68, 82)
        log = DailyLog(
            project_id=p.id, log_date=day, created_by=p.superintendent,
            status="Draft" if day == today else "Submitted",
            weather={"am": cond_am, "pm": cond_pm, "high": hi, "low": hi - rng.randint(10, 18),
                     "precip": round(rng.uniform(0.05, 0.6), 2) if "rain" in cond_pm.lower() or "Thunder" in cond_pm else 0.0,
                     "wind": rng.randint(3, 16)},
            notes="\n".join(f"{a.responsible}: continued {a.name.lower()}." for a in working[:4]) or "Site secure. Housekeeping.",
            safety_notes=rng.choice(["Toolbox talk: ladder safety.", "Toolbox talk: heat illness prevention.", "No incidents.",
                                     "Toolbox talk: struck-by hazards around the hoist.", "Housekeeping walk with foremen.", "No incidents."]),
            delays="Afternoon storms stopped exterior work at 2:30 PM." if cond_pm == "Thunderstorms" else "",
            source="procore", source_id=f"DEMO-{p.number}-DL-{day}",
        )
        db.add(log)
        db.flush()
        db.add(ManpowerEntry(log_id=log.id, company="Ajax Building Company", trade="General Conditions",
                             workers=rng.randint(3, 6), hours=10, location="Site"))
        seen = set()
        for a in working:
            if a.responsible in seen or a.trade == "General Conditions":
                continue
            seen.add(a.responsible)
            db.add(ManpowerEntry(log_id=log.id, company=a.responsible, trade=a.trade, workers=rng.randint(3, 24),
                                 hours=rng.choice([8, 8, 10]), location=a.wbs.split("/")[-1].strip()))

    # Deliveries: a week back to two weeks ahead, tied to look-ahead activities.
    lookahead = [a for a in acts.values() if not a.is_milestone and a.trade in MATERIALS and a.early_start
                 and a.early_finish and a.early_finish >= today - timedelta(days=7) and a.early_start <= today + timedelta(days=21)]
    if lookahead:
        for offset in range(-7, 15):
            day = today + timedelta(days=offset)
            if day.weekday() >= 5:
                continue
            for _ in range(rng.randint(2, 5)):
                a = rng.choice(lookahead)
                gate = rng.choice(["Gate 1", "Gate 1", "Gate 2"])
                hour = rng.choice([6, 7, 7, 8, 9, 10, 11, 13, 14])
                dv = Delivery(
                    project_id=p.id, company=a.responsible, material=rng.choice(MATERIALS[a.trade]), gate=gate,
                    zone=rng.choice(["Laydown A", "Laydown B", "Hoist - North", "Roof (crane)"]), delivery_date=day,
                    slot_start=f"{hour:02d}:00", slot_end=f"{hour + 1:02d}:00", pallets=rng.randint(1, 14),
                    contact_name=_person(rng), contact_phone=_phone(rng), activity_id=a.id, source="ajaxos",
                )
                if offset < 0:
                    dv.status = "Arrived" if rng.random() < 0.9 else "No-show"
                elif offset == 0:
                    dv.status = "Arrived" if hour < 10 else "Approved"
                else:
                    roll = rng.random()
                    dv.status = "Approved" if roll < 0.82 else ("Needs review" if roll < 0.95 else "Rejected")
                    if dv.status == "Needs review":
                        dv.pallets = rng.randint(21, 30)
                        dv.flags = [{"code": "F02", "message": f"{dv.pallets} pallets is over 20; a project admin reviews it."}]
                db.add(dv)

    # ---- inspections ------------------------------------------------------------------------
    ahj = ahjs[spec.ahj_index]
    permit = f"BLD{start.year % 100}-{rng.randint(10000, 99999)}"
    for key, kind, disc in INSPECTIONS:
        a = acts.get(key)
        if a is None:
            continue
        ins = Inspection(project_id=p.id, ahj_id=ahj.id, permit_number=permit, inspection_type=kind, discipline=disc,
                         location=a.wbs.split("/")[-1].strip(), activity_id=a.id, source="ajaxos")
        when = a.actual_finish or a.early_finish
        if a.actual_finish:
            ins.requested_date = when - timedelta(days=2)
            ins.scheduled_date = when
            ins.status = rng.choices(["Passed", "Partial", "Failed"], [8, 1, 1])[0]
            ins.inspector = _person(rng)
            ins.result_notes = {"Passed": "Approved. OK to cover.", "Partial": "Partial approval - east wing only. Re-inspect west wing.",
                                "Failed": "Failed: firestopping incomplete at penetrations. Correct and re-call."}[ins.status]
            ins.confirmation = f"INSP-{rng.randint(100000, 999999)}"
            if ins.status == "Failed":  # the re-inspection that followed
                db.add(Inspection(project_id=p.id, ahj_id=ahj.id, permit_number=permit, inspection_type=f"{kind} (re-inspection)",
                                  discipline=disc, location=ins.location, activity_id=a.id, requested_date=when + timedelta(days=1),
                                  scheduled_date=when + timedelta(days=3), status="Passed", inspector=ins.inspector,
                                  result_notes="Corrections verified. Approved.", confirmation=f"INSP-{rng.randint(100000, 999999)}"))
        elif when and when <= today + timedelta(days=10):
            ins.requested_date = today - timedelta(days=rng.randint(0, 2))
            ins.scheduled_date = max(when, today + timedelta(days=1))
            while ins.scheduled_date.weekday() >= 5:
                ins.scheduled_date += timedelta(days=1)
            ins.status = "Scheduled" if rng.random() < 0.7 else "Requested"
            ins.time_window = rng.choice(["AM", "PM"])
            if ins.status == "Scheduled":
                ins.confirmation = f"INSP-{rng.randint(100000, 999999)}"
        elif when and when <= today + timedelta(days=45):
            ins.status = "Draft"
            ins.scheduled_date = when
        else:
            continue
        db.add(ins)

    # ---- money ------------------------------------------------------------------------------
    contract = spec.value * 100
    # Duration-weighted % complete for each schedule key family (e.g. all "DW" drywall rows).
    fam: dict[str, list[tuple[int, float]]] = {}
    for key, a in acts.items():
        if a.is_milestone:
            continue
        fam.setdefault(key.rstrip("0123456789"), []).append((a.duration_days, a.pct_complete))
    fam_pct = {k: (sum(d * pc for d, pc in v) / max(sum(d for d, _ in v), 1)) / 100 for k, v in fam.items()}
    total_dur = sum(a.duration_days for a in acts.values())
    overall = sum(a.duration_days * a.pct_complete for a in acts.values()) / max(total_dur, 1) / 100

    approved_co = 0
    n_co = rng.randint(5, 11)
    for i in range(1, n_co + 1):
        created = start + timedelta(days=rng.randint(30, max(31, (today - start).days)))
        if created > today:
            created = today - timedelta(days=rng.randint(1, 10))
        amount = rng.randint(-60, 380) * 100_000
        status = rng.choices(["Approved", "Pending", "Rejected"], [6, 3, 1])[0]
        co = ChangeOrder(project_id=p.id, number=f"PCO-{i:03d}", title=rng.choice(CHANGE_TITLES), status=status, amount_cents=amount,
                         schedule_days=rng.choice([0, 0, 0, 2, 5, 10]), created=created,
                         approved=created + timedelta(days=rng.randint(7, 30)) if status == "Approved" else None,
                         reason=rng.choice(CHANGE_REASONS), source="cmic")
        if co.approved and co.approved > today:
            co.approved = today
        if status == "Approved":
            approved_co += amount
        db.add(co)
    p.contract_value_cents = contract + approved_co

    for code, desc, cat, share, keys in BUDGET:
        original = round(contract * share / 100) * 100
        changes = round(approved_co * share / 100) * 100 if cat == "Trades" else 0
        revised = original + changes
        if keys:
            pct = sum(fam_pct.get(k, 0.0) for k in keys) / len(keys)
        elif cat in ("GCs", "GRs"):
            pct = min(1.0, (today - start).days / max((contract_finish - start).days, 1))
        else:
            pct = overall
        drift = 1 + spec.cost_drift + rng.uniform(-0.02, 0.03) if cat == "Trades" else 1 + spec.cost_drift / 2
        if cat == "Contingency":
            drift, pct = 1.0, 0.0
        committed = round(revised * (rng.uniform(0.94, 1.02) if keys and (pct > 0 or rng.random() < 0.8) else 0) / 100) * 100
        if cat in ("GCs", "GRs", "Insurance", "Fee"):
            committed = revised if cat == "Insurance" else round(revised * pct)
        cost = round(max(committed, revised) * pct * drift / 100) * 100
        projected = max(round(revised * drift / 100) * 100, cost)
        db.add(BudgetLine(project_id=p.id, cost_code=code, description=desc, category=cat, original_cents=original,
                          approved_changes_cents=changes, committed_cents=committed, cost_to_date_cents=cost,
                          projected_cents=projected, source="cmic"))

    # Month-end billing history: cost follows an S-curve up to today's % complete.
    months = _month_ends(start, today)
    dur_days = max((contract_finish - start).days, 1)
    for me in months:
        t = (me - start).days / dur_days
        planned = round(contract * _smoothstep(t))
        frac = (me - start).days / max((today - start).days, 1)
        cost = round(contract * (1 + spec.cost_drift) * overall * _smoothstep(min(frac, 1.0) * 0.5 + 0.5 * min(frac, 1.0)))
        billed = round(cost * (spec.bill_ratio + rng.uniform(-0.012, 0.012)))
        ar_paid = round(billed * rng.uniform(0.78, 0.9))
        ap_paid = round(cost * rng.uniform(0.78, 0.86))
        db.add(BillingPeriod(
            project_id=p.id, period_end=me, contract_value_cents=contract + (approved_co if me > start + timedelta(days=120) else 0),
            cost_to_date_cents=cost, billed_to_date_cents=billed, ar_paid_cents=ar_paid, ar_outstanding_cents=billed - ar_paid,
            ap_paid_voucher_cents=round(ap_paid * 0.86), ap_paid_non_voucher_cents=ap_paid - round(ap_paid * 0.86),
            ap_outstanding_cents=round(cost * rng.uniform(0.06, 0.11)), planned_cost_to_date_cents=planned, source="cmic",
        ))

    # ---- notifications for the people on this job -------------------------------------------
    pid = p.id
    if spec.number == "24-031":
        notes = [
            (users["project_manager"], "RFI 012 is now in your court", "Meridian answered - review and distribute.", f"#/p/{pid}/rfis", "info"),
            (users["project_manager"], "Submittal at risk: Rooftop Units", "Approval + lead time runs past the RTU set date.", f"#/p/{pid}/submittals", "warning"),
            (users["superintendent"], "Inspection scheduled tomorrow", "In-wall rough - confirm access with the inspector.", f"#/p/{pid}/inspections", "info"),
            (users["superintendent"], "Delivery needs review", "Curtain wall units: 26 pallets is over the 20-pallet limit.", f"#/p/{pid}/deliveries", "warning"),
            (users["scheduler"], "Schedule float dropped on Envelope", "Curtain Wall moved onto the critical path.", f"#/p/{pid}/schedule", "warning"),
            (users["executive"], "November status report is ready", "Generated from Procore, P6 and CMiC data.", f"#/p/{pid}/status_report", "success"),
            (users["admin"], "Procore connector in demo mode", "Add credentials on the Integrations page to go live.", "#/c/integrations", "info"),
        ]
        for u, title, body, link, kind in notes:
            db.add(Notification(user_id=u.id, project_id=pid, title=title, body=body, link=link, kind=kind,
                                created_at=datetime.combine(today, time(12, rng.randint(0, 59)), tzinfo=UTC)))


def ensure_demo_guest(db: Session) -> bool:
    """Add the outside-company demo account (and put it on the first project's team) if it isn't there yet.

    Runs on every demo start-up, so databases made before this account existed get it too.
    """
    email, name, title, role = DEMO_GUEST
    if db.exec(select(User).where(User.email == email)).first() is not None or db.exec(select(User)).first() is None:
        return False
    u = User(email=email, name=name, title=title, role=role, password_hash=hash_password(DEMO_PASSWORD))
    db.add(u)
    db.flush()
    first = db.exec(select(Project).order_by(Project.id)).first()
    if first is not None:
        db.add(ProjectMember(project_id=first.id, user_id=u.id))
    db.commit()
    return True

