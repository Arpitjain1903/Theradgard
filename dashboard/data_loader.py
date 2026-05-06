import json
import random
import datetime
from pathlib import Path

# Load the base demo cases from the data file
DATA_FILE = Path(__file__).parent.parent / "data" / "synthetic_demo_cases.json"

DISTRICTS = [
    "Bengaluru Urban", "Tiruppur", "Chennai", "Coimbatore",
    "Mysuru", "Surat", "Ludhiana", "Faridabad", "Delhi",
    "Mumbai Suburban", "Pune", "Hyderabad", "Ahmedabad",
    "Jaipur", "Nagpur", "Indore", "Kolkata", "Patna",
    "Kanpur", "Lucknow",
]

DISTRICT_COORDS = {
    "Bengaluru Urban":  [12.9716,  77.5946],
    "Tiruppur":         [11.1085,  77.3411],
    "Chennai":          [13.0827,  80.2707],
    "Coimbatore":       [11.0168,  76.9558],
    "Mysuru":           [12.2958,  76.6394],
    "Surat":            [21.1702,  72.8311],
    "Ludhiana":         [30.9010,  75.8573],
    "Faridabad":        [28.4089,  77.3178],
    "Delhi":            [28.6139,  77.2090],
    "Mumbai Suburban":  [19.0760,  72.8777],
    "Pune":             [18.5204,  73.8567],
    "Hyderabad":        [17.3850,  78.4867],
    "Ahmedabad":        [23.0225,  72.5714],
    "Jaipur":           [26.9124,  75.7873],
    "Nagpur":           [21.1458,  79.0882],
    "Indore":           [22.7196,  75.8577],
    "Kolkata":          [22.5726,  88.3639],
    "Patna":            [25.5941,  85.1376],
    "Kanpur":           [26.4499,  80.3319],
    "Lucknow":          [26.8467,  80.9462],
}

STATUSES = ["PENDING_REVIEW", "UNDER_INVESTIGATION", "RESOLVED", "ESCALATED"]
SEVERITIES = ["HIGH", "MEDIUM", "LOW"]


def _random_timestamp(days_back: int) -> str:
    dt = datetime.datetime.utcnow() - datetime.timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def get_all_cases() -> list[dict]:
    """Return enriched demo cases with geo, status, severity, timestamp."""
    try:
        with open(DATA_FILE) as f:
            base_cases = json.load(f)
    except FileNotFoundError:
        base_cases = []

    # Use a fixed seed so district assignment is stable across reloads
    rng = random.Random(42)
    district_list = list(DISTRICT_COORDS.keys())

    enriched = []
    for i, case in enumerate(base_cases):
        district = district_list[i % len(district_list)]
        coords = DISTRICT_COORDS[district]
        enriched.append({
            "case_id":         case.get("id", f"TG-{i:04d}"),
            "category":        case.get("expected_category", "UNKNOWN"),
            "severity":        case.get("expected_severity", rng.choice(SEVERITIES)),
            "district":        district,
            "lat":             coords[0] + rng.uniform(-0.15, 0.15),
            "lon":             coords[1] + rng.uniform(-0.15, 0.15),
            "status":          STATUSES[i % len(STATUSES)],
            "timestamp":       _random_timestamp(60),
            "transcript":      case.get("transcript", ""),
            "language":        case.get("language", "hi"),
            "threat_detected": any(
                kw in case.get("transcript", "").lower()
                for kw in ["jaayegi", "jayegi", "dhamki", "nikal", "fire", "threaten"]
            ),
        })
    return enriched


def get_summary_stats(cases: list[dict]) -> dict:
    total = len(cases)
    by_category = {}
    by_severity = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    by_status = {}

    for c in cases:
        by_category[c["category"]] = by_category.get(c["category"], 0) + 1
        by_severity[c.get("severity", "LOW")] = by_severity.get(c.get("severity", "LOW"), 0) + 1
        by_status[c["status"]] = by_status.get(c["status"], 0) + 1

    return {
        "total": total,
        "by_category": by_category,
        "by_severity": by_severity,
        "by_status": by_status,
        "high_count": by_severity.get("HIGH", 0),
        "pending_count": by_status.get("PENDING_REVIEW", 0),
    }
