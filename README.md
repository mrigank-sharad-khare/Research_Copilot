# Research Copilot

**AI-powered M&A research assistant — demonstration project**

> Independent portfolio project. Not affiliated with or endorsed by any
> specific firm. Built to demonstrate a research workflow, not as a
> finished commercial product.

## What it does

Given a company name, Research Copilot:
1. Researches it using Claude with the **live web-search tool** (not the
   model's memory) and returns a structured profile
2. Scores it against a **transparent, rule-based** private-equity-fit
   scorecard
3. Drafts a short investment-thesis paragraph constrained to the verified
   inputs
4. Exports a clean one-click **PDF research memo**

A **Demo Mode** toggle lets anyone try the full flow instantly on two
cached, fictional example companies — no API key required.

## Why it's built this way (the part worth explaining in an interview)

**1. Research is grounded, not guessed.**
The research call uses Claude's `web_search` tool and an explicit system
prompt instructing the model to mark anything it can't verify as
`"unverified"` rather than fill in a plausible-sounding guess (see
`utils/prompts.py`). This matters because the failure mode of "AI demo
that confidently states a wrong fact about a real company" is the
opposite of useful in a research context.

**2. The PE-fit score is computed by code, not by asking the AI for a
number.**
`utils/scoring.py` extracts structured signals from the profile (ownership
type, recurring-revenue confidence, market fragmentation language,
customer-concentration evidence, etc.) and applies documented point
weights. Every point on the scorecard traces back to a specific rule you
can point to and explain — there's no opaque "the model said 88/100."

**3. Missing data degrades to "unverified," not to a guess or a zero
penalty.**
If a field couldn't be confirmed, that criterion scores 0 and is flagged
`unknown` rather than being scored as if it failed. The model is never
incentivized to invent a fact just to make the scorecard look complete.

**4. Demo Mode uses fictional companies, on purpose.**
The cached examples (`sample_data/demo_companies.json`) are illustrative,
not real businesses — so the no-API-key demo path never risks presenting
unverified claims about an actual company as fact.

## Project structure

```
research-copilot/
├── app.py                       # Streamlit UI
├── requirements.txt
├── utils/
│   ├── llm.py                   # Anthropic API calls (research + thesis)
│   ├── scoring.py                # Deterministic PE-fit scoring rules
│   ├── prompts.py                 # System prompts (grounding + thesis style)
│   └── report.py                  # PDF generation (ReportLab)
├── sample_data/
│   └── demo_companies.json      # Fictional companies for Demo Mode
└── .streamlit/
    └── secrets.toml.example     # Where your API key goes (not committed)
```

## Running it locally

```bash
git clone <your-repo-url>
cd research-copilot
pip install -r requirements.txt

# Demo Mode works immediately with no key:
streamlit run app.py
```

To use live research (real companies, live web search):
1. Get an API key at https://console.anthropic.com/settings/keys
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
3. Paste your key in, then turn off "Demo Mode" in the sidebar

`secrets.toml` is in `.gitignore` — never commit a real key.

## Deploying (Streamlit Community Cloud)

1. Push this repo to GitHub
2. Go to https://share.streamlit.io, sign in with GitHub, and pick this repo
3. Set `app.py` as the entry point
4. Under **Advanced settings → Secrets**, paste:
   ```
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
5. Deploy. Demo Mode will work even without step 4 if you skip live
   research entirely.

## Roadmap

See the **Roadmap & Methodology** page inside the app for what a v2 would
add (market mapping across a niche, CRM sync, a persistent research
notebook) and why this version is scoped narrower on purpose: a few
pieces of real, auditable logic beat many shallow tabs.

## Tech stack

Python, Streamlit, the Anthropic API (Claude + web search tool), ReportLab.
