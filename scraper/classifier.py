"""
Strict Mechanical Engineering relevance classifier, role categorizer,
location normalizer, and evidence-based eligibility extractor.

Design principle: Accuracy over volume. Never invent deadlines, CGPA,
graduation years, or eligibility rules that are not explicitly present
in the job posting text.
"""

import hashlib
import re
from datetime import datetime, date
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode


# ---------------------------------------------------------------------------
# Hard exclusions (non-mechanical / software / business roles)
# ---------------------------------------------------------------------------
HARD_EXCLUDE_TITLE_PATTERNS = [
    r"\bsoftware\b",
    r"\bfront[\s-]?end\b",
    r"\bback[\s-]?end\b",
    r"\bfull[\s-]?stack\b",
    r"\bweb developer\b",
    r"\bmobile developer\b",
    r"\bios developer\b",
    r"\bandroid developer\b",
    r"\bdevops\b",
    r"\bsre\b",
    r"\bsite reliability\b",
    r"\bcloud architect\b",
    r"\bcyber[\s-]?security\b",
    r"\binformation security\b",
    r"\bdata scientist\b",
    r"\bdata engineer\b",
    r"\bdata analyst\b",
    r"\bmachine learning\b",
    r"\bml engineer\b",
    r"\bai engineer\b",
    r"\bdeep learning\b",
    r"\bnlp\b",
    r"\bfirmware\b",
    r"\bembedded software\b",
    r"\bui/ux\b",
    r"\bux designer\b",
    r"\bgraphic designer\b",
    r"\bproduct designer\b",
    r"\baccountant\b",
    r"\bfinance\b",
    r"\bfinancial\b",
    r"\baudit\b",
    r"\btax\b",
    r"\bhr\b",
    r"\bhuman resources\b",
    r"\brecruiter\b",
    r"\btalent acquisition\b",
    r"\blegal\b",
    r"\bcounsel\b",
    r"\battorney\b",
    r"\bparalegal\b",
    r"\bmarketing\b",
    r"\bcommunications\b",
    r"\bsales representative\b",
    r"\baccount executive\b",
    r"\bbusiness development\b",
    r"\bcustomer success\b",
    r"\bcustodian\b",
    r"\bjanitor\b",
    r"\bsecurity guard\b",
    r"\bchef\b",
    r"\bcook\b",
    r"\bbarista\b",
    r"\bnurse\b",
    r"\bpharmacist\b",
    r"\bdriver\b",
    r"\breceptionist\b",
    r"\bexecutive assistant\b",
    r"\bpayroll\b",
    r"\bbuyer\b",
    r"\bprocurement\b",
    r"\bcivil engineer\b",
    r"\bstructural civil\b",
    r"\bchemical engineer\b",
    r"\bsap\b",
    r"\bworkday\b",
    r"\bsalesforce\b",
    r"\bnetwork engineer\b",
    r"\bhelp desk\b",
    r"\bit support\b",
]

# Strong positive Mechanical Engineering signals in title
STRONG_MECH_TITLE_PATTERNS = [
    r"\bmechanical\b",
    r"\bmech\s+eng",
    r"\bcad\b",
    r"\bcae\b",
    r"\bfea\b",
    r"\bcfd\b",
    r"\bcatia\b",
    r"\bsolidworks\b",
    r"\bansys\b",
    r"\bhvac\b",
    r"\bthermal\b",
    r"\bheat transfer\b",
    r"\bpropulsion\b",
    r"\bturbomachinery\b",
    r"\bturbine\b",
    r"\bpowertrain\b",
    r"\bchassis\b",
    r"\bsuspension\b",
    r"\bdrivetrain\b",
    r"\bautomotive engineer\b",
    r"\baerospace engineer\b",
    r"\bstructural engineer\b",
    r"\bairframe\b",
    r"\bmanufacturing engineer\b",
    r"\bproduction engineer\b",
    r"\bprocess engineer\b",
    r"\bquality engineer\b",
    r"\bindustrial engineer\b",
    r"\btooling\b",
    r"\bwelding engineer\b",
    r"\bmaintenance engineer\b",
    r"\breliability engineer\b",
    r"\bdesign engineer\b",
    r"\bpiping engineer\b",
    r"\brotating equipment\b",
    r"\bhydraulics\b",
    r"\bpneumatics\b",
    r"\bmechatronics\b",
    r"\brobotics.*engineer\b",
    r"\bhardware engineer\b",
    r"\bmaterials engineer\b",
    r"\bcomposite.*engineer\b",
    r"\badditive manufacturing\b",
    r"\bgraduate engineer trainee\b",
    r"\bgraduate engineering intern\b",
    r"\bgraduate trainee\b",
    r"\bgraduate apprentice\b",
    r"\bengineering trainee\b",
    r"\bget\s*[-–]\s*mech",
    r"\bvehicle\s+dynamics\b",
    r"\bnvh\b",
    r"\bfluid dynamics\b",
    r"\bthermodynamics\b",
    r"\bpackaging engineer\b",
    r"\bproject engineer\b",
    r"\bapplication engineer\b",
    r"\bfield service engineer\b",
    r"\btest engineer\b",
    r"\bvalidation engineer\b",
    r"\bhardware test\b",
    r"\bmechanical technician\b",
]

# Soft ambiguity guard: if title matches "design engineer" / "quality engineer" / "project engineer"
# / "test engineer" / "hardware engineer" / "r&d engineer" / "application engineer", check it's not
# strictly electrical/RF/ASIC/PCB/VLSI/civil unless mechanical is also mentioned.
NON_MECH_DOMAIN_GUARDS = [
    r"\basics?\b",
    r"\bvlsi\b",
    r"\bfpga\b",
    r"\brtl\b",
    r"\bpcb\b",
    r"\brf\b",
    r"\bantenna\b",
    r"\banalog\b",
    r"\bsilicon\b",
    r"\bsemiconductor\b",
    r"\bswitchgear\b",
    r"\bsubstation\b",
    r"\bhigh voltage\b",
    r"\bpower electronics\b",
    r"\bcontrol systems software\b",
    r"\belectrical design\b",
    r"\bscada\b",
    r"\bplc\b",
    r"\bdcs\b",
    r"\bhmi\b",
    r"\bcivil\b",
    r"\bgeotechnical\b",
    r"\barchitectural\b",
]

EXPLICIT_MECH_WORDS = re.compile(
    r"\b(mechanical|hvac|thermal|cad|cae|fea|cfd|solidworks|catia|creo|nx|auto\s?cad|"
    r"propulsion|powertrain|chassis|turbine|piping|tooling|welding|machining|cnc|"
    r"sheet\s?metal|injection\s?molding|casting|automotive|aerospace|airframe|"
    r"fluid|thermodynamics|rotating equipment|mechatronics|nvh|composite)\b",
    re.I,
)

# Seniority exclusions for eligibility classification
SENIOR_TITLE_RE = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|manager|director|vp|vice president|"
    r"head of|chief|architect|fellow|level\s*[345]|iii|iv|v\b|expert|master)\b",
    re.I,
)

ENTRY_TITLE_RE = re.compile(
    r"\b(intern|internship|co-?op|coop|graduate engineer trainee|\bget\b|"
    r"graduate trainee|graduate apprentice|apprentice|apprenticeship|"
    r"engineering trainee|trainee|fresher|fresh graduate|new grad|"
    r"early career|entry[\s-]?level|junior|jr\.?|associate|campus|university|"
    r"student|working student|werkstudent|thesis|pathway|rotation|rotational|"
    r"engineer\s*i\b|engineer\s*1\b)\b",
    re.I,
)

INTERN_TITLE_RE = re.compile(
    r"\b(intern|internship|co-?op|coop|working student|werkstudent|student trainee|summer trainee|winter intern)\b",
    re.I,
)

GET_TITLE_RE = re.compile(
    r"\b(graduate engineer trainee|\bget\b|graduate engineering|graduate trainee|"
    r"engineering trainee|graduate program|rotational program|early career program|edlp|edp)\b",
    re.I,
)

APPRENTICE_TITLE_RE = re.compile(
    r"\b(graduate apprentice|apprentice|apprenticeship|diploma apprentice|nat[s]? apprentice)\b",
    re.I,
)

INDIA_LOC_RE = re.compile(
    r"\b(india|bengaluru|bangalore|pune|chennai|hyderabad|mumbai|delhi|new delhi|"
    r"noida|gurgaon|gurugram|coimbatore|ahmedabad|vadodara|jamshedpur|kolkata|"
    r"nagpur|indore|jaipur|kochi|thiruvananthapuram|trivandrum|hosur|mysuru|"
    r"mysore|faridabad|ghaziabad|chakan|sanand|maharashtra|karnataka|tamil nadu|"
    r"telangana|gujarat|haryana|uttar pradesh|jharkhand|west bengal|kerala|"
    r"\bind\b)\b",
    re.I,
)

COUNTRY_PATTERNS = [
    (INDIA_LOC_RE, "India"),
    (re.compile(r"\b(united states|usa|\bus\b|california|texas|washington|michigan|ohio|arizona|colorado|florida|georgia|virginia|massachusetts|new york|illinois|indiana|pennsylvania|north carolina|south carolina|utah|nevada|alabama)\b", re.I), "United States"),
    (re.compile(r"\b(united kingdom|\buk\b|gbr|england|scotland|derby|bristol|filton|london|birmingham|manchester|sheffield|cambridge|oxford|middle wallop)\b", re.I), "United Kingdom"),
    (re.compile(r"\b(germany|deutschland|\bde\b|deu|stuttgart|munich|münchen|berlin|frankfurt|hamburg|renningen|abstatt|schwieberdingen|hanover|hannover|cologne|köln|düsseldorf|nuremberg|karlsruhe|feuerbach|gerlingen|reutlingen|erlangen)\b", re.I), "Germany"),
    (re.compile(r"\b(france|\bfr\b|fra|toulouse|paris|lyon|bordeaux|marseille|grenoble|nantes)\b", re.I), "France"),
    (re.compile(r"\b(canada|toronto|montreal|vancouver|ottawa|calgary|waterloo|mississauga)\b", re.I), "Canada"),
    (re.compile(r"\b(sweden|gothenburg|stockholm|malmö|västerås)\b", re.I), "Sweden"),
    (re.compile(r"\b(switzerland|zurich|zürich|geneva|baden|basel|bern)\b", re.I), "Switzerland"),
    (re.compile(r"\b(netherlands|holland|eindhoven|amsterdam|rotterdam|delft)\b", re.I), "Netherlands"),
    (re.compile(r"\b(italy|milan|turin|rome|bologna|modena)\b", re.I), "Italy"),
    (re.compile(r"\b(spain|madrid|barcelona|bilbao|seville)\b", re.I), "Spain"),
    (re.compile(r"\b(china|shanghai|beijing|changsha|suzhou|shenzhen|hangzhou|wuxi|chongqing)\b", re.I), "China"),
    (re.compile(r"\b(japan|tokyo|yokohama|nagoya|osaka|kobe|hitachi)\b", re.I), "Japan"),
    (re.compile(r"\b(singapore|malaysia|penang|kuala lumpur|vietnam|ho chi minh|thailand|bangkok)\b", re.I), "Southeast Asia"),
    (re.compile(r"\b(poland|wroclaw|krakow|warsaw|czech|prague|hungary|budapest|romania|timisoara|bucharest|austria|vienna|graz|linz|belgium|finland|norway|denmark|ireland)\b", re.I), "Europe"),
    (re.compile(r"\b(australia|sydney|melbourne|brisbane|perth|new zealand|auckland)\b", re.I), "Australia & NZ"),
    (re.compile(r"\b(uae|dubai|abu dhabi|saudi arabia|qatar|doha)\b", re.I), "Middle East"),
    (re.compile(r"\b(mexico|brazil|sao paulo|curitiba|campinas)\b", re.I), "Latin America"),
]


def strip_html(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    cleaned = re.sub(r"<br\s*/?>|</p>|</li>|</div>|</h[1-6]>", "\n", cleaned, flags=re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"&nbsp;", " ", cleaned)
    cleaned = re.sub(r"&amp;", "&", cleaned)
    cleaned = re.sub(r"&lt;", "<", cleaned)
    cleaned = re.sub(r"&gt;", ">", cleaned)
    cleaned = re.sub(r"&#39;|&rsquo;", "'", cleaned)
    cleaned = re.sub(r"&quot;|&ldquo;|&rdquo;", '"', cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def canonicalize_url(url: str) -> str:
    if not url:
        return ""
    try:
        p = urlparse(url.strip())
        # Strip tracking query parameters while keeping functional IDs
        keep_params = [
            (k, v)
            for k, v in parse_qsl(p.query, keep_blank_values=False)
            if not k.lower().startswith(("utm_", "ref", "gh_src", "source", "trk", "fbclid", "gclid"))
        ]
        return urlunparse((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), "", urlencode(sorted(keep_params)), ""))
    except Exception:
        return url.strip()


def compute_dedup_hash(company_slug: str, title: str, location: str, apply_url: str) -> str:
    norm_title = re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()
    norm_loc = re.sub(r"[^a-z0-9]+", " ", (location or "").lower()).strip()[:60]
    canon_url = canonicalize_url(apply_url)
    # Use company + normalized title + location primarily so same posting syndicated across URLs deduplicates
    key = f"{company_slug.lower()}|{norm_title}|{norm_loc}"
    if not norm_title:
        key = canon_url
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


def is_relevant_mechanical_job(title: str, description: str = "") -> Tuple[bool, int]:
    """Return (is_relevant, relevance_score 0-100)."""
    if not title or len(title.strip()) < 3:
        return False, 0

    t = title.strip()
    t_low = t.lower()

    # Check hard excludes first (unless "mechanical" explicitly appears in title)
    has_mech_in_title = bool(re.search(r"\bmechanical\b", t_low))
    if not has_mech_in_title:
        for pat in HARD_EXCLUDE_TITLE_PATTERNS:
            if re.search(pat, t_low):
                return False, 0

    # Score strong title matches
    matched_strong = 0
    for pat in STRONG_MECH_TITLE_PATTERNS:
        if re.search(pat, t_low):
            matched_strong += 1

    if matched_strong == 0:
        return False, 0

    # Guard against non-mechanical engineering titles sharing generic words ("Design Engineer", "Test Engineer")
    if not EXPLICIT_MECH_WORDS.search(t_low):
        for g in NON_MECH_DOMAIN_GUARDS:
            if re.search(g, t_low):
                return False, 0
        # If title is only generic (e.g. "Project Engineer" or "Quality Engineer"), verify mechanical or manufacturing context in description if description is available
        if description:
            desc_low = description[:3000].lower()
            if any(re.search(g, desc_low) for g in [r"\bmechanical engineering\b", r"\bcad\b", r"\bsolidworks\b", r"\bcatia\b", r"\bmanufacturing\b", r"\bproduction\b", r"\bautomotive\b", r"\baerospace\b", r"\bturbine\b", r"\bthermal\b", r"\bhvac\b", r"\bhardware\b", r"\bpiping\b", r"\bassembly\b", r"\bmachining\b"]):
                pass
            elif re.search(r"\b(software|java|python|react|aws|kubernetes|civil|pcb|vlsi|verilog|high voltage)\b", desc_low[:1000]):
                return False, 0

    score = 45 + min(matched_strong * 12, 30)
    if has_mech_in_title:
        score += 10
    if ENTRY_TITLE_RE.search(t_low):
        score += 15
    if SENIOR_TITLE_RE.search(t_low):
        score -= 25

    return True, max(10, min(score, 100))


def classify_role_and_tags(title: str, description: str, industry: str) -> Tuple[str, List[str]]:
    text = f"{title} {(description or '')[:600]}".lower()
    t = title.lower()
    tags = []

    if INTERN_TITLE_RE.search(t):
        tags.append("Internship")
    if GET_TITLE_RE.search(t) or APPRENTICE_TITLE_RE.search(t):
        tags.append("GET")
    if re.search(r"\b(cad|cae|fea|cfd|solidworks|catia|creo|ansys|nx|design engineer|mechanical design)\b", text):
        tags.append("Design & CAD")
    if re.search(r"\b(manufacturing|production|tooling|welding|machining|process engineer|industrial engineer|assembly)\b", text):
        tags.append("Manufacturing & Production")
    if re.search(r"\b(quality|validation|inspection|reliability|test engineer|nvh|six sigma)\b", text):
        tags.append("Quality & Testing")
    if re.search(r"\b(r&d|research|development|prototype)\b", t):
        tags.append("R&D")
    if re.search(r"\b(thermal|hvac|heat transfer|thermodynamics|fluid|cooling|refrigeration)\b", text):
        tags.append("Thermal & HVAC")
    if re.search(r"\b(maintenance|piping|rotating equipment|plant|project engineer|commissioning|field service)\b", t):
        tags.append("Maintenance & Project")
    if industry in ("Automotive", "Aerospace & Aviation") or re.search(r"\b(automotive|aerospace|propulsion|airframe|powertrain|chassis|vehicle|turbine|aircraft|spacecraft|rocket)\b", t):
        tags.append("Automotive & Aerospace")

    # Primary normalized role
    if INTERN_TITLE_RE.search(t):
        primary = "Internship"
    elif GET_TITLE_RE.search(t) or APPRENTICE_TITLE_RE.search(t):
        primary = "GET"
    elif re.search(r"\b(cad|cae|fea|cfd|design engineer|mechanical design)\b", t):
        primary = "Design & CAD"
    elif re.search(r"\b(manufacturing|production|process engineer|tooling|welding|industrial engineer)\b", t):
        primary = "Manufacturing & Production"
    elif re.search(r"\b(thermal|hvac|cooling|heat transfer)\b", t):
        primary = "Thermal & HVAC"
    elif re.search(r"\b(quality|reliability|test engineer|validation)\b", t):
        primary = "Quality & Testing"
    elif re.search(r"\b(r&d|research)\b", t):
        primary = "R&D"
    elif re.search(r"\b(maintenance|project engineer|piping|field service)\b", t):
        primary = "Maintenance & Project"
    elif re.search(r"\b(automotive|aerospace|propulsion|powertrain|chassis|airframe|vehicle)\b", t):
        primary = "Automotive & Aerospace"
    else:
        primary = "General Mechanical"

    return primary, sorted(set(tags))


def detect_job_type(title: str, raw_type: str = "", description: str = "") -> str:
    combined = f"{title} {raw_type}".lower()
    if INTERN_TITLE_RE.search(combined):
        return "Internship"
    if APPRENTICE_TITLE_RE.search(combined):
        return "Graduate Apprentice"
    if GET_TITLE_RE.search(combined):
        return "Graduate Engineer Trainee"
    if "co-op" in combined or "coop" in combined:
        return "Co-op"
    return "Full-Time"


def normalize_location(location: str) -> Tuple[str, bool]:
    if not location:
        return "Not specified", False
    for pat, country in COUNTRY_PATTERNS:
        if pat.search(location):
            return country, country == "India"
    return "International", False


def detect_work_mode(title: str, location: str, raw_mode: str = "") -> str:
    combined = f"{title} {location} {raw_mode}".lower()
    if "remote" in combined:
        return "Remote"
    if "hybrid" in combined:
        return "Hybrid"
    if "onsite" in combined or "on-site" in combined or "in-person" in combined:
        return "Onsite"
    return "Not specified"


def extract_experience_years(text: str) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    if not text:
        return None, None, None
    # Range: e.g., "0-2 years", "2 to 5 years of experience"
    m = re.search(r"\b(\d{1,2})\s*(?:[-–]|to)\s*(\d{1,2})\s*\+?\s*years?\b(?:\s+of)?(?:\s+relevant|\s+related|\s+experience|\s+engineering)?", text, re.I)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        if 0 <= lo <= hi <= 25:
            return lo, hi, f"{int(lo)}–{int(hi)} years"

    # Minimum: e.g., "3+ years", "minimum 5 years", "at least 2 years"
    m2 = re.search(r"(?:\bminimum(?:\s+of)?|\bat\s+least|\bmin\.?)\s*(\d{1,2})\s*\+?\s*years?\b", text, re.I)
    if m2:
        lo = float(m2.group(1))
        if 0 <= lo <= 25:
            return lo, None, f"{int(lo)}+ years"

    m3 = re.search(r"\b(\d{1,2})\+\s*years?(?:\s+of)?\s+(?:experience|exp|relevant|related|industry|work|engineering|hands-on|professional)\b", text, re.I)
    if m3:
        lo = float(m3.group(1))
        if 0 <= lo <= 25:
            return lo, None, f"{int(lo)}+ years"

    # Fresh grad / no experience
    if re.search(r"\b(no experience required|0 years|zero years|fresher|fresh graduate|new graduate)\b", text, re.I):
        return 0.0, 1.0, "0–1 years (Fresher)"

    return None, None, None


def extract_eligibility(title: str, description: str, raw_exp_level: str = "", job_type: str = "") -> Dict[str, Any]:
    """
    Strictly evidence-based eligibility parser.
    Never invents graduation years, CGPA, backlog rules, or deadlines.
    """
    clean_desc = strip_html(description or "")
    combined = f"{title}\n{raw_exp_level}\n{clean_desc}"
    reasons: List[str] = []

    # 1. Graduation years (only realistic recruiting range 2024-2029)
    grad_years_found = set()
    for m in re.finditer(r"(?:class of|batch|graduat(?:e|ing|ion)|pass[\s-]?out|degree in|completed in|between|expected).*?(202[4-9])", combined, re.I):
        grad_years_found.add(int(m.group(1)))
    for m in re.finditer(r"\b(202[5-8])\s*(?:graduat|batch|pass[\s-]?out|cohort|summer intern|spring intern|fall intern)", combined, re.I):
        grad_years_found.add(int(m.group(1)))
    # Catch standalone 2026/2027/2028 near intern/GET/trainee in title
    for m in re.finditer(r"\b(202[5-9])\b", title):
        grad_years_found.add(int(m.group(1)))
    graduation_years = sorted(grad_years_found)

    # 2. Degree requirement (require dots in B.E./M.E./B.S./M.S. so words 'be'/'me' never false-match)
    degree_req = None
    if re.search(r"\b(?:b\.?\s?tech|b\.\s?e\.?)\b", combined, re.I):
        if re.search(r"\b(?:m\.?\s?tech|m\.\s?e\.?|master'?s|m\.s\.|master of)\b", combined, re.I):
            degree_req = "B.Tech / B.E. or M.Tech / Master's"
        else:
            degree_req = "B.Tech / B.E."
    elif re.search(r"\b(?:bachelor'?s|b\.\s?s\.|b\.\s?sc\.?|bsme|undergraduate)\b", combined, re.I):
        if re.search(r"\b(?:master'?s|m\.\s?s\.|m\.\s?sc\.?|msme|m\.?\s?tech)\b", combined, re.I):
            degree_req = "Bachelor's or Master's"
        else:
            degree_req = "Bachelor's Degree"
    elif re.search(r"\b(?:phd|ph\.d\.?|doctorate)\b", combined, re.I) and not re.search(r"\b(?:bachelor|b\.?\s?tech|undergraduate)\b", combined, re.I):
        degree_req = "PhD / Doctorate"
    elif re.search(r"\bdiploma\b", combined, re.I):
        degree_req = "Diploma / Engineering"

    # 3. Branch requirement
    branch_matches = []
    for label, pat in [
        ("Mechanical", r"\bmechanical\b"),
        ("Aerospace", r"\baerospace|aeronautical\b"),
        ("Automotive", r"\bautomotive|automobile\b"),
        ("Mechatronics", r"\bmechatronics\b"),
        ("Production/Industrial", r"\b(production|industrial|manufacturing) engineering\b"),
    ]:
        if re.search(pat, combined, re.I):
            branch_matches.append(label)
    branch_req = ", ".join(branch_matches) if branch_matches else None

    # 4. CGPA / Percentage (only if explicitly stated)
    cgpa_match = (
        re.search(r"(?:cgpa|gpa|grade point)[^\d\n]{0,20}(\d(?:\.\d{1,2})?)(?:\s*/\s*(?:10|4\.0|4))?", combined, re.I)
        or re.search(r"\b(\d(?:\.\d{1,2})?)(?:\s*/\s*(?:10|4\.0|4))?\s*(?:cgpa|gpa)\b", combined, re.I)
    )
    pct_match = re.search(r"(?:minimum|min\.?|aggregate|at least)[^\d\n]{0,20}(\d{2}(?:\.\d+)?)\s*%", combined, re.I)
    min_cgpa_or_pct = None
    if cgpa_match:
        min_cgpa_or_pct = f"{cgpa_match.group(1)} CGPA/GPA"
    elif pct_match:
        min_cgpa_or_pct = f"{pct_match.group(1)}%"

    # 5. Backlog restriction (only if explicitly stated)
    backlog_restriction = None
    if re.search(r"\b(no (?:active |live |standing |current )?backlogs?|zero backlogs?|without any backlogs?)\b", combined, re.I):
        backlog_restriction = "No active backlogs"

    # 6. Internship duration (only if explicitly stated)
    internship_duration = None
    if job_type in ("Internship", "Co-op"):
        dur_m = re.search(r"\b(\d{1,2}\s*(?:[-–]\s*\d{1,2}\s*)?(?:months?|weeks?))\b(?:\s+internship|\s+duration|\s+program|\s+co-?op)?", combined, re.I)
        if dur_m:
            internship_duration = dur_m.group(1)

    # 7. Experience years
    exp_min, exp_max, exp_label = extract_experience_years(combined)
    if not exp_label and raw_exp_level:
        exp_label = raw_exp_level.strip()

    # 8. Expected joining date & application deadline (ONLY if explicitly present in text)
    joining_date = None
    join_m = re.search(r"(?:joining|start date|begins?|starts?)\s*[:\-]?\s*((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+202[6-8]|summer\s+202[6-8]|fall\s+202[6-8]|spring\s+202[6-8]|immediate(?:ly)?)", combined, re.I)
    if join_m:
        joining_date = join_m.group(1).strip().title()

    deadline = None
    dead_m = re.search(r"(?:apply by|deadline|closing date|applications? close|last date)[^\n]{0,25}(\d{4}-\d{2}-\d{2}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2},?\s+202[6-8]|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+202[6-8])", combined, re.I)
    if dead_m:
        raw_d = dead_m.group(1).replace(",", "")
        for fmt in ("%Y-%m-%d", "%B %d %Y", "%b %d %Y", "%d %B %Y", "%d %b %Y"):
            try:
                deadline = datetime.strptime(raw_d, fmt).date().isoformat()
                break
            except ValueError:
                pass

    # 9. Eligibility status decision (transparent & conservative!)
    is_senior_title = bool(SENIOR_TITLE_RE.search(title))
    is_entry_title = bool(ENTRY_TITLE_RE.search(title))
    raw_exp_low = (raw_exp_level or "").lower()
    is_entry_ats = any(k in raw_exp_low for k in ("entry", "intern", "student", "associate", "graduate", "no experience"))
    is_senior_ats = any(k in raw_exp_low for k in ("senior", "mid-senior", "director", "executive"))

    is_explicit_student_title = bool(INTERN_TITLE_RE.search(title) or GET_TITLE_RE.search(title) or APPRENTICE_TITLE_RE.search(title))
    status = "Eligibility not specified"

    if degree_req == "PhD / Doctorate":
        status = "Not eligible"
        reasons.append("Requires PhD / Doctorate.")
    elif is_senior_title and not is_explicit_student_title:
        status = "Not eligible"
        reasons.append("Title indicates senior, lead, or management level.")
    elif exp_min is not None and exp_min >= 3:
        status = "Not eligible"
        reasons.append(f"Requires {exp_label or f'{int(exp_min)}+ years'} experience.")
    elif is_senior_ats and exp_min is not None and exp_min >= 2:
        status = "Not eligible"
        reasons.append(f"ATS level '{raw_exp_level}' with {exp_label} required.")
    elif is_entry_title or job_type in ("Internship", "Graduate Engineer Trainee", "Graduate Apprentice", "Co-op"):
        if exp_min is not None and exp_min >= 2:
            status = "Potentially eligible"
            reasons.append(f"Entry-oriented title but lists {exp_label} experience.")
        else:
            status = "Eligible"
            reasons.append(f"Matched entry-level role type ({job_type}).")
            if 2027 in graduation_years or 2026 in graduation_years:
                reasons.append(f"Mentions target graduation year(s): {', '.join(str(y) for y in graduation_years)}.")
            if branch_req and "Mechanical" in branch_req:
                reasons.append("Explicitly references Mechanical Engineering.")
    elif (exp_min is not None and exp_min <= 1) or is_entry_ats:
        status = "Eligible"
        reasons.append(f"Explicitly accepts 0–1 years / entry-level ({exp_label or raw_exp_level}).")
    elif exp_min is not None and 1 < exp_min < 3:
        status = "Potentially eligible"
        reasons.append(f"States {exp_label} experience — freshers with strong internships may check details.")
    elif raw_exp_low == "not applicable" or (not exp_label and not degree_req and not graduation_years):
        status = "Eligibility not specified"
        reasons.append("Posting does not specify experience years or graduation batch in fetched summary.")
    else:
        status = "Potentially eligible"
        reasons.append("Mechanical engineering role without senior title or 3+ year requirement detected.")

    if not exp_label:
        exp_label = "Not specified"

    return {
        "experience_level": exp_label,
        "experience_years_min": exp_min,
        "experience_years_max": exp_max,
        "graduation_years": graduation_years,
        "degree_requirement": degree_req,
        "branch_requirement": branch_req,
        "min_cgpa_or_pct": min_cgpa_or_pct,
        "backlog_restriction": backlog_restriction,
        "internship_duration": internship_duration,
        "expected_joining_date": joining_date,
        "application_deadline": deadline,
        "eligibility_status": status,
        "eligibility_reasons": reasons,
    }


def make_summary(description: str, max_len: int = 240) -> str:
    clean = strip_html(description or "")
    clean = re.sub(r"\s+", " ", clean).strip()
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rsplit(" ", 1)[0] + "…"
