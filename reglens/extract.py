"""Turn circular text into a structured compliance brief, with evidence for every item."""
from . import llm

MAX_CHARS = 60000   # long Master Directions are truncated; the brief notes this

PROMPT = """You are a regulatory compliance analyst at an Indian bank.
Read the RBI circular below and return ONLY a JSON object with these keys:

{{
  "circular_number": "the RBI/... reference number, or null",
  "date_of_issue": "YYYY-MM-DD or null",
  "title": "short title",
  "applies_to": ["each type of regulated entity it applies to, e.g. Commercial Banks, NBFCs, Payment System Operators"],
  "effective_date": "YYYY-MM-DD, 'with immediate effect', or null if not stated",
  "summary": "3 plain-English sentences a non-lawyer can understand",
  "key_changes": [{{"change": "what changes", "evidence": "exact quote from the circular"}}],
  "deadlines": [{{"what": "action or event", "date": "YYYY-MM-DD or description", "evidence": "exact quote"}}],
  "action_checklist": [{{"action": "concrete step the bank must take", "owner": "Compliance | Risk | IT | Operations | Treasury | Legal | Board/Management", "evidence": "exact quote"}}],
  "supersedes_or_amends": ["earlier circulars/directions it amends or repeals"]
}}

Rules:
- Use only information in the circular. If something is not stated, use null or an empty list. Never guess.
- Every "evidence" must be copied word for word from the circular (10 to 40 words).
- Keep the checklist practical: 3 to 8 items.

CIRCULAR:
\"\"\"{text}\"\"\"
"""


def extract(text: str) -> dict:
    truncated = len(text) > MAX_CHARS
    brief = llm.complete_json(PROMPT.format(text=text[:MAX_CHARS]))
    brief["truncated_input"] = truncated
    return brief
