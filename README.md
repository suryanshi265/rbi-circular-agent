# RegLens: an AI agent that turns RBI circulars into compliance checklists

Banks receive a steady stream of RBI circulars, and compliance teams spend hours reading each one to answer the same questions: *Does this apply to us? From when? What exactly do we have to do, and which team owns it?*

**RegLens** reads an RBI circular and produces a one-page brief and a compliance tracker:

- who it applies to, issue date and effective date
- a plain-English summary and what changes
- deadlines
- an **action checklist with an owner** (Compliance, Risk, IT, Operations, Treasury, Legal, Board)

**Built-in hallucination check:** for every change, deadline and action, the AI must quote the circular word for word. RegLens then checks that each quote really exists in the source text and flags any that don't, so a reviewer knows exactly what to double-check.

**Tools:** Python, LLM API (Google Gemini free tier, or Anthropic Claude), Requests, BeautifulSoup, pypdf, Pandas, pytest.

---

## How it works

```
RBI circular (web page or PDF)
   │  fetch.py   → clean text
   ▼
LLM extraction (extract.py)
   │  strict JSON: applies_to, dates, changes, deadlines, checklist + an exact quote for each item
   ▼
Grounding check (verify.py)
   │  is each quote really in the circular? (exact or near-exact match)
   ▼
Outputs (report.py)
      brief.md · brief.json · compliance_tracker.xlsx
```

## Evaluation

`eval/` holds **16 real RBI circulars from December 2026** (monetary policy rate changes, branch authorisation, concentration risk, FEMA regulations and RBI's *Guidance on Responsible Adoption of AI in the Financial Sector*), with an answer key of key facts read from each circular.

`evaluate.py` scores the agent on:

| Metric | What it checks |
|---|---|
| Circular number correct | exact reference number |
| Issue date correct | date of the circular |
| Effective date correct | date, "immediate" or "not stated" |
| Applies-to recall / precision | did it name the right types of entities? |
| Evidence quotes verified | % of quotes found word for word in the circular |

### Results

*Run `python run.py --list eval/circulars.csv` and then `python evaluate.py`, and paste the summary table here.*

---

## Setup

1. Get a free API key from **Google AI Studio** (aistudio.google.com, then "Get API key"). Copy the ID of a current **Flash** model from AI Studio's model list, because model names change often.
2. Install and set your key (Windows PowerShell shown):

```powershell
pip install -r requirements.txt
$env:GEMINI_API_KEY = "your-key"
$env:LLM_MODEL = "model-id-from-ai-studio"
```

To use Claude instead: `$env:LLM_PROVIDER = "anthropic"`, `$env:ANTHROPIC_API_KEY = "..."` and a Claude model ID.

## Usage

```bash
# one circular (web page link or a downloaded PDF)
python run.py "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13782"
python run.py circulars/my_circular.pdf

# the evaluation set, then score it
python run.py --list eval/circulars.csv
python evaluate.py

# tests (no API key needed: the AI call is replaced by a fake response)
pytest
```

RBI's website sometimes blocks automated requests. If that happens, download the circular PDF from the RBI page and pass the file path instead.

## Design choices

- **Evidence or it didn't happen:** every extracted item carries an exact quote, and unverified quotes are flagged in the brief and the tracker.
- **"Never guess" prompt:** if the circular doesn't state something, the agent must return null rather than invent it.
- **Temperature 0 and strict JSON output** for repeatable results; automatic retry with back-off for free-tier rate limits.
- **Human in the loop:** the output is a draft for a compliance officer to review, not a final legal interpretation.

## Limitations

- Very long Master Directions are cut to the first 60,000 characters (the brief says so when this happens).
- The grounding check proves a quote exists, not that the AI interpreted it correctly; that still needs human review.
- The answer key was prepared by reading each circular; the notes in `eval/gold_labels.csv` mark entries that need a second check.

## Project structure

```
rbi-circular-agent/
├── run.py              # summarise one or many circulars
├── evaluate.py         # score against the answer key
├── reglens/
│   ├── fetch.py        # RBI web page / PDF → text
│   ├── llm.py          # Gemini or Claude API client (JSON output, retries)
│   ├── extract.py      # the extraction prompt
│   ├── verify.py       # evidence quote check
│   └── report.py       # Markdown brief and Excel tracker
├── eval/               # 16 real circulars + answer key
└── tests/              # pytest (runs without an API key)
```

---
Suryanshi Arora · [LinkedIn](https://www.linkedin.com/in/suryanshi-arora-03b33b287) · [Portfolio](https://suryanshi265.github.io)
