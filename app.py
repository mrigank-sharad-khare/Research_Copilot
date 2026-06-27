"""
Research Copilot
AI-assisted M&A research demo: company profiling, transparent PE-fit
scoring, and investment thesis generation.

Independent demonstration project. Not affiliated with or endorsed by any
specific firm.
"""

import streamlit as st

from utils.llm import research_company, generate_thesis
from utils.scoring import compute_pe_fit
from utils.report import generate_pdf

st.set_page_config(page_title="Research Copilot", page_icon="🔎", layout="wide")

STATUS_ICON = {"pass": "✅", "warn": "⚠️", "fail": "❌", "unknown": "❔"}

if "result" not in st.session_state:
    st.session_state.result = None

# ---------------------------------------------------------------- Sidebar --
with st.sidebar:
    st.title("🔎 Research Copilot")
    st.caption("AI-Powered M&A Research Assistant — demo project")
    page = st.radio("Navigate", ["Home", "Research a Company", "Roadmap & Methodology"])
    st.divider()
    demo_mode = st.toggle(
        "Demo Mode (no API key needed)",
        value=True,
        help="Uses two cached, fictional example companies instead of calling the live API.",
    )
    st.caption(
        "Demo Mode uses illustrative, fictional companies so the app works "
        "instantly with no setup. Turn it off to research a real company "
        "live via Claude + web search (requires an Anthropic API key)."
    )

# ------------------------------------------------------------------ Home --
if page == "Home":
    st.header("Research Copilot")
    st.subheader("AI-powered M&A research assistant — demonstration project")
    st.write(
        "This is an independent portfolio project, not affiliated with any "
        "specific firm. It mirrors the kind of workflow a buy-side M&A "
        "research analyst runs: take a company, build a structured profile, "
        "screen it against an investment thesis, and produce a clean memo."
    )
    st.markdown("**Design principles this project is built around:**")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            "- **Grounded, not guessed.** Live research uses Claude's "
            "web-search tool, so facts come from retrieved sources, not "
            "model memory.\n"
            "- **Unverified is a valid answer.** Every field that can't be "
            "confirmed says so, instead of being filled in with a "
            "plausible-sounding guess."
        )
    with col2:
        st.markdown(
            "- **Explainable scoring.** The PE Fit score is computed by "
            "auditable Python rules from structured fields — not a single "
            "opaque AI-generated number.\n"
            "- **Verify before use.** Every report carries a disclaimer "
            "and a sources list, mirroring a real verification step."
        )
    st.info("Go to **Research a Company** in the sidebar to try it.")

# --------------------------------------------------------- Research page --
elif page == "Research a Company":
    st.header("Research a Company")
    if demo_mode:
        st.caption(
            "Demo Mode is on. Try typing **Midwest Mechanical Services** or "
            "**Heartland Industrial Coatings** — or type anything else to "
            "see a sample profile."
        )
    company_input = st.text_input("Company name or website", placeholder="e.g. Midwest Mechanical Services")
    run = st.button("Research", type="primary")

    if run and company_input.strip():
        with st.spinner("Researching..." if not demo_mode else "Loading demo profile..."):
            try:
                profile = research_company(company_input, demo=demo_mode)
                score = compute_pe_fit(profile)
                thesis = generate_thesis(profile, score, demo=demo_mode)
                st.session_state.result = {"profile": profile, "score": score, "thesis": thesis}
            except Exception as e:
                st.session_state.result = None
                st.error(f"Research failed: {e}")

    result = st.session_state.result
    if result:
        profile, score, thesis = result["profile"], result["score"], result["thesis"]

        if profile.get("note", "").startswith("DEMO") or demo_mode:
            st.warning(profile.get("note", "Demo data — illustrative, fictional company."))

        st.subheader(profile.get("company_name", "Unknown Company"))
        c1, c2, c3 = st.columns(3)
        c1.metric("Industry", profile.get("industry") or "Unverified")
        c2.metric("Headquarters", profile.get("headquarters") or "Unverified")
        c3.metric("Ownership", profile.get("ownership_type") or "Unverified")

        st.markdown("**Business Summary**")
        st.write(profile.get("business_summary") or "Unverified.")

        st.markdown("### PE Fit Scorecard")
        st.metric("Total Score", f"{score['total']} / {score['max']}")
        for c in score["criteria"]:
            st.write(f"{STATUS_ICON.get(c['status'], '❔')} **{c['name']}** ({c['points']} pts) — {c['note']}")

        st.markdown("### Investment Thesis")
        st.write(thesis)

        sources = profile.get("sources") or []
        if sources:
            st.markdown("### Sources")
            for s in sources:
                st.write(f"- [{s.get('title', 'Source')}]({s.get('url', '#')})")

        st.markdown("---")
        pdf_bytes = generate_pdf(profile, score, thesis)
        st.download_button(
            "📄 Export PDF Report",
            data=pdf_bytes,
            file_name=f"{profile.get('company_name', 'company').replace(' ', '_')}_research_memo.pdf",
            mime="application/pdf",
        )

# ------------------------------------------------------------- Roadmap ----
elif page == "Roadmap & Methodology":
    st.header("Roadmap & Methodology")
    st.markdown(
        "This demo intentionally covers a focused slice of a research "
        "workflow end-to-end (profile → score → thesis → memo) rather than "
        "a shallow pass at many features. Below is what a v2 would extend "
        "into, and why each piece is scoped the way it is."
    )
    st.markdown(
        """
**Built in this version**
- Grounded company profiling via Claude + live web search
- Transparent, rule-based PE fit scorecard
- AI-drafted investment thesis constrained to verified inputs
- One-click PDF research memo
- Demo Mode with cached fictional data for zero-setup evaluation

**Logical next steps**
- **Market Mapper** — run the same profiling step across a list of companies
  in a target niche to build a screened market map
- **Contact & CRM sync** — push qualified profiles into a CRM (e.g.
  Salesforce) and track verification status per contact field
- **Research Notebook** — persist past research sessions so an analyst can
  revisit and update profiles as new information surfaces
- **Confidence-weighted alerts** — flag any profile where too many fields
  are "unverified" before it's allowed to reach an origination team

**Why scope it this way**
A wide, shallow build (many tabs, little real logic) is easy to demo and
easy to see through. This version is narrower but every piece — the
grounding, the scoring, the verification flags — is real, working logic
that maps directly onto why research accuracy matters in this kind of work.
"""
    )

st.sidebar.markdown("---")
st.sidebar.caption("Independent demo project. Not affiliated with or endorsed by any specific firm.")
