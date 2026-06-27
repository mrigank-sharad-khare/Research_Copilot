"""
PE Fit scoring.

Deliberately NOT "ask the LLM for a score out of 100." The score is computed
by plain Python rules applied to the structured profile fields. This makes
every point explainable and auditable - you can point to the exact line of
code that produced any number, which matters when the output might inform a
real investment decision.

Each criterion is independent, capped, and degrades to "unknown" (0 points,
not a guessed penalty) when the underlying data wasn't verified - so the
score never gets inflated or deflated by something the research step
couldn't actually confirm.
"""

CRITERIA_WEIGHTS = {
    "ownership": 15,
    "essential_industry": 15,
    "recurring_revenue": 20,
    "fragmented_market": 15,
    "geographic_expansion": 10,
    "customer_concentration": 15,
    "capital_intensity": 10,
}

ESSENTIAL_KEYWORDS = [
    "maintenance", "infrastructure", "service", "industrial", "logistics",
    "compliance", "inspection", "utility", "healthcare", "waste",
    "distribution", "repair", "safety",
]

CAPITAL_LIGHT_KEYWORDS = ["service", "consulting", "software", "maintenance", "staffing"]
CAPITAL_HEAVY_KEYWORDS = ["manufacturing", "plant", "mill", "fabrication", "production facility"]


def _criterion(name, status, points, note):
    return {"name": name, "status": status, "points": points, "note": note}


def compute_pe_fit(profile: dict) -> dict:
    criteria = []
    total = 0

    # 1. Ownership structure
    ownership = (profile.get("ownership_type") or "").lower()
    w = CRITERIA_WEIGHTS["ownership"]
    if any(k in ownership for k in ["founder", "family", "privately"]):
        criteria.append(_criterion("Founder / Privately Owned", "pass", w, profile.get("ownership_type")))
        total += w
    elif ownership and ownership != "unverified":
        criteria.append(_criterion("Founder / Privately Owned", "warn", round(w * 0.4), f"Listed as: {profile.get('ownership_type')}"))
        total += round(w * 0.4)
    else:
        criteria.append(_criterion("Founder / Privately Owned", "unknown", 0, "Not verified - flag for manual research"))

    # 2. Essential / non-discretionary industry
    industry_text = " ".join(filter(None, [
        profile.get("industry") or "",
        profile.get("business_summary") or "",
    ])).lower()
    w = CRITERIA_WEIGHTS["essential_industry"]
    hits = [k for k in ESSENTIAL_KEYWORDS if k in industry_text]
    if hits:
        criteria.append(_criterion("Essential / Non-Discretionary Demand", "pass", w, f"Signals found: {', '.join(hits[:3])}"))
        total += w
    elif industry_text.strip():
        criteria.append(_criterion("Essential / Non-Discretionary Demand", "warn", round(w * 0.3), "No clear essential-service signals in description"))
        total += round(w * 0.3)
    else:
        criteria.append(_criterion("Essential / Non-Discretionary Demand", "unknown", 0, "Not verified - flag for manual research"))

    # 3. Recurring revenue
    rev = profile.get("recurring_revenue_evidence") or {}
    w = CRITERIA_WEIGHTS["recurring_revenue"]
    confidence = (rev.get("confidence") or "unverified").lower()
    if confidence.startswith("high"):
        criteria.append(_criterion("Recurring Revenue", "pass", w, rev.get("value")))
        total += w
    elif confidence.startswith("medium"):
        criteria.append(_criterion("Recurring Revenue", "pass", round(w * 0.7), rev.get("value")))
        total += round(w * 0.7)
    elif confidence.startswith("low"):
        criteria.append(_criterion("Recurring Revenue", "warn", round(w * 0.3), rev.get("value")))
        total += round(w * 0.3)
    else:
        criteria.append(_criterion("Recurring Revenue", "unknown", 0, "Not verified - flag for manual research"))

    # 4. Fragmented market
    frag_text = (profile.get("market_fragmentation_notes") or "").lower()
    w = CRITERIA_WEIGHTS["fragmented_market"]
    if "fragment" in frag_text:
        criteria.append(_criterion("Fragmented Market", "pass", w, profile.get("market_fragmentation_notes")))
        total += w
    elif frag_text.strip():
        criteria.append(_criterion("Fragmented Market", "warn", round(w * 0.3), profile.get("market_fragmentation_notes")))
        total += round(w * 0.3)
    else:
        criteria.append(_criterion("Fragmented Market", "unknown", 0, "Not verified - flag for manual research"))

    # 5. Geographic expansion potential
    geo = (profile.get("geographic_footprint") or "")
    w = CRITERIA_WEIGHTS["geographic_expansion"]
    if geo and geo.lower() != "unverified":
        single_region_signal = len(geo.split(",")) <= 2
        pts = w if single_region_signal else round(w * 0.6)
        status = "pass" if single_region_signal else "warn"
        criteria.append(_criterion("Geographic Expansion Potential", status, pts, geo))
        total += pts
    else:
        criteria.append(_criterion("Geographic Expansion Potential", "unknown", 0, "Not verified - flag for manual research"))

    # 6. Customer concentration risk (lower concentration = higher score)
    conc = profile.get("customer_concentration_risk") or {}
    conc_value = (conc.get("value") or "").lower()
    w = CRITERIA_WEIGHTS["customer_concentration"]
    if conc_value in ("low", "low-to-medium"):
        criteria.append(_criterion("Customer Concentration Risk (lower = better)", "pass", w, conc.get("evidence")))
        total += w
    elif conc_value == "medium":
        criteria.append(_criterion("Customer Concentration Risk (lower = better)", "warn", round(w * 0.5), conc.get("evidence")))
        total += round(w * 0.5)
    elif conc_value in ("high", "medium-to-high"):
        criteria.append(_criterion("Customer Concentration Risk (lower = better)", "fail", 0, conc.get("evidence")))
    else:
        criteria.append(_criterion("Customer Concentration Risk (lower = better)", "unknown", 0, "Not verified - flag for manual research"))

    # 7. Capital intensity (lighter = better for this strategy, generally)
    summary_text = (profile.get("business_summary") or "").lower()
    w = CRITERIA_WEIGHTS["capital_intensity"]
    if any(k in summary_text for k in CAPITAL_LIGHT_KEYWORDS) and not any(k in summary_text for k in CAPITAL_HEAVY_KEYWORDS):
        criteria.append(_criterion("Capital Intensity (lighter = better)", "pass", w, "Service-oriented model (lighter capital base)"))
        total += w
    elif any(k in summary_text for k in CAPITAL_HEAVY_KEYWORDS):
        criteria.append(_criterion("Capital Intensity (lighter = better)", "warn", round(w * 0.3), "Signals of capital-intensive operations"))
        total += round(w * 0.3)
    else:
        criteria.append(_criterion("Capital Intensity (lighter = better)", "unknown", 0, "Not verified - flag for manual research"))

    return {
        "total": total,
        "max": sum(CRITERIA_WEIGHTS.values()),
        "criteria": criteria,
    }
