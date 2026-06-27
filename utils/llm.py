"""
LLM layer for Research Copilot.

Key design choice: company research calls Claude with the live web_search
tool turned on, so facts are grounded in retrieved sources rather than the
model's parametric memory. The model is instructed (see prompts.py) to
return "unverified" rather than guess when it can't find something.
"""

import json
import os
from pathlib import Path

import anthropic

MODEL = "claude-sonnet-4-6"
DEMO_DATA_PATH = Path(__file__).parent.parent / "sample_data" / "demo_companies.json"


def _get_api_key():
    """Pull the API key from Streamlit secrets if available, else env var."""
    try:
        import streamlit as st
        if "ANTHROPIC_API_KEY" in st.secrets:
            return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        pass
    return os.environ.get("ANTHROPIC_API_KEY")


def _client():
    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError(
            "No ANTHROPIC_API_KEY found. Add it to .streamlit/secrets.toml "
            "or set it as an environment variable, or use Demo Mode."
        )
    return anthropic.Anthropic(api_key=api_key)


def _extract_text(content_blocks):
    """Pull and concatenate all text blocks from a Claude response.content list."""
    return "".join(
        block.text for block in content_blocks if getattr(block, "type", None) == "text"
    )


def _parse_json_response(raw_text):
    """Defensively parse JSON, stripping accidental markdown fences."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return json.loads(cleaned.strip())


def load_demo_profile(company_input):
    """Look up a cached fictional demo profile by (case-insensitive) name."""
    with open(DEMO_DATA_PATH) as f:
        demo_data = json.load(f)
    key = company_input.strip().lower()
    if key in demo_data:
        return demo_data[key]
    # fall back to the first demo company if the user typed something else
    return next(iter(demo_data.values()))


def research_company(company_input, demo=False):
    """
    Research a company and return a structured profile dict.

    company_input: a company name or website the user typed in.
    demo: if True, skip the API entirely and return cached fictional data.
    """
    if demo:
        return load_demo_profile(company_input)

    from utils.prompts import RESEARCH_SYSTEM_PROMPT

    client = _client()
    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        system=RESEARCH_SYSTEM_PROMPT,
        tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}],
        messages=[
            {
                "role": "user",
                "content": f"Research this company and return the JSON profile: {company_input}",
            }
        ],
    )
    raw_text = _extract_text(response.content)
    profile = _parse_json_response(raw_text)
    profile["note"] = "Live research via Claude + web search. Verify before use."
    return profile


def generate_thesis(profile, score_breakdown, demo=False):
    """Generate the investment-thesis paragraph from a profile + scorecard."""
    if demo:
        name = profile.get("company_name", "This company")
        return (
            f"{name} operates in a fragmented, service-based industry with "
            f"recurring customer relationships and founder ownership. Based on "
            f"available information, it shows several characteristics often "
            f"attractive to lower middle-market private equity investors, "
            f"including essential, non-discretionary demand and potential for "
            f"geographic expansion. Several data points remain unverified and "
            f"would require direct diligence before this would support an "
            f"investment recommendation. (Demo mode - thesis generated from "
            f"cached illustrative data, not a live model call.)"
        )

    from utils.prompts import THESIS_SYSTEM_PROMPT

    client = _client()
    response = client.messages.create(
        model=MODEL,
        max_tokens=600,
        system=THESIS_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Company profile:\n{json.dumps(profile, indent=2)}\n\n"
                    f"PE fit scorecard:\n{json.dumps(score_breakdown, indent=2)}"
                ),
            }
        ],
    )
    return _extract_text(response.content).strip()
